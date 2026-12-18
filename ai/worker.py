"""Rounds registrations: Claude analysis worker (container rounds-landing-ai).

Reads where people start and go, when, their role and gender through PostgREST as role leads_ai
(the database grants that role nothing else: no names, phones, birth dates or notes), asks Claude to
put each typed place into an area and a zone, computes the numbers itself, and asks Claude for a
short Arabic report about those numbers. Results go to api.place_ai and api.ai_reports, which the
registrations page reads.

Standard library only. The Anthropic key is pasted by the owner on the page and kept in
/data/anthropic.key (mode 600); it is never logged and never sent back (only its last 4 characters).
"""
import json
import os
import re
import threading
import time
import traceback
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PGRST = os.environ.get("AI_PGRST_URL", "http://rounds-landing-postgrest:3000").rstrip("/")
PGRST_TOKEN = os.environ.get("AI_PGRST_TOKEN", "")
ANTHROPIC = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
DATA = os.environ.get("AI_DATA_DIR", "/data")
KEY_FILE = os.path.join(DATA, "anthropic.key")
STATE_FILE = os.path.join(DATA, "state.json")
ENABLED = os.environ.get("AI_ENABLED", "1") not in ("0", "false", "no", "")
PORT = int(os.environ.get("AI_PORT", "8080"))
DAILY_HOUR_UTC = int(os.environ.get("AI_DAILY_HOUR_UTC", "5"))

MODEL_PLACES = "claude-haiku-5-5"
MODEL_REPORT = "claude-sonnet-5-5"
PRICES = {MODEL_PLACES: (0.10, 0.50), MODEL_REPORT: (2.0, 10.0)}  # USD per million tokens (in, out)
BATCH = 120

# Same area names as site/leads/places.js, so the page and the report speak the same language.
AREAS = [
    "الشروق", "مدينة بدر", "مدينتي", "الرحاب", "حدائق العاصمة", "العاصمة الإدارية", "المستقبل", "العبور",
    "التجمع", "القرية الذكية", "مدينة نصر", "مصر الجديدة", "السلام", "عين شمس والقبة والعباسية",
    "المعادي والبساتين", "حلوان و15 مايو", "وسط البلد والزمالك", "الجيزة", "أكتوبر وزايد",
    "شبرا والقليوبية", "محافظات تانية", "القاهرة من غير تحديد",
]
UNCLEAR = "غير واضح"
ZONES = {
    "شرق القاهرة الجديدة": "الشروق، بدر، مدينتي، الرحاب، المستقبل، العبور، العاصمة الإدارية، حدائق العاصمة",
    "القاهرة الجديدة والتجمع": "التجمع الأول والخامس والتالت، القطامية",
    "شرق القاهرة": "مدينة نصر، مصر الجديدة، السلام، عين شمس، النزهة",
    "وسط القاهرة": "وسط البلد، الزمالك، العباسية، المنيل",
    "جنوب القاهرة": "المعادي، حلوان، البساتين، 15 مايو",
    "غرب القاهرة والجيزة": "الجيزة، أكتوبر، زايد، القرية الذكية، الهرم، فيصل",
    "شمال القاهرة والقليوبية": "شبرا، القليوبية، بنها",
    "محافظات تانية": "أي محافظة برة القاهرة الكبرى",
    UNCLEAR: "مش مفهوم أو مش مكان",
}

lock = threading.Lock()
state = {"running": False, "last_error": None, "last_report_at": None, "last_run_day": None}


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state.update({k: v for k, v in json.load(f).items() if k != "running"})
    except (OSError, ValueError):
        pass


def save_state():
    try:
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in state.items() if k != "running"}, f, ensure_ascii=False)
        os.replace(tmp, STATE_FILE)
    except OSError as e:
        log(f"state not saved: {e}")


# ---------------- key ----------------
def read_key():
    try:
        with open(KEY_FILE, encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def valid_key_shape(k):
    return isinstance(k, str) and k.startswith("sk-ant-") and 20 <= len(k) <= 300 and re.fullmatch(r"[A-Za-z0-9_\-]+", k)


def write_key(k):
    os.makedirs(DATA, exist_ok=True)
    tmp = KEY_FILE + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(k)
    os.replace(tmp, KEY_FILE)
    os.chmod(KEY_FILE, 0o600)


# ---------------- HTTP helpers ----------------
def http_json(method, url, headers=None, body=None, timeout=30):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()[:2000]
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw.decode("utf-8", "replace")}


def pg(method, path, body=None, prefer=None):
    h = {"Authorization": f"Bearer {PGRST_TOKEN}", "Accept": "application/json"}
    if prefer:
        h["Prefer"] = prefer
    code, out = http_json(method, f"{PGRST}/{path}", h, body, timeout=30)
    if code >= 300:
        raise RuntimeError(f"PostgREST {method} {path.split('?')[0]}: {code} {str(out)[:200]}")
    return out


def claude(key, model, system, user, max_tokens):
    h = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    body = {"model": model, "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": user}]}
    code, out = http_json("POST", f"{ANTHROPIC}/v1/messages", h, body, timeout=180)
    if code >= 300:
        err = (out or {}).get("error", {}) if isinstance(out, dict) else {}
        raise RuntimeError(f"Claude {model}: {code} {err.get('type', '')} {err.get('message', '')[:200]}".strip())
    text = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
    u = out.get("usage", {}) or {}
    pin, pout = PRICES.get(model, (0, 0))
    cost = (u.get("input_tokens", 0) * pin + u.get("output_tokens", 0) * pout) / 1_000_000
    return text, cost


# ---------------- places ----------------
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def norm_place(s):
    s = str(s or "").translate(_AR_DIGITS)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:120]


def parse_json_block(text):
    """Return the first JSON array/object found in text (Claude may wrap it in prose or ```)."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    pairs = sorted((("[", "]"), ("{", "}")), key=lambda p: (t.find(p[0]) == -1, t.find(p[0])))
    for opener, closer in pairs:
        i, j = t.find(opener), t.rfind(closer)
        if i != -1 and j > i:
            try:
                return json.loads(t[i:j + 1])
            except ValueError:
                continue
    raise ValueError("no JSON in reply")


def clean_items(items, asked):
    """Keep only well-formed answers for places we asked about."""
    out = {}
    if isinstance(items, dict):
        items = items.get("places") or items.get("items") or []
    if not isinstance(items, list):
        return out
    asked = set(asked)
    for it in items:
        if not isinstance(it, dict):
            continue
        place = norm_place(it.get("place"))
        area = str(it.get("area") or "").strip()[:60]
        zone = str(it.get("zone") or "").strip()
        try:
            conf = float(it.get("confidence", 0))
        except (TypeError, ValueError):
            conf = 0.0
        if place not in asked or not area:
            continue
        if zone not in ZONES:
            zone = UNCLEAR
        out[place] = {"place": place, "area": area, "zone": zone, "confidence": max(0.0, min(1.0, conf))}
    return out


PLACES_SYSTEM = (
    "You classify free-text places typed by people in Cairo, Egypt (Arabic, English or mixed, often misspelled) "
    "for a commuting service. For each place return: area = exactly one of the canonical area names given, or a "
    f"short Arabic name of a real Egyptian area if it clearly is not in the list, or \"{UNCLEAR}\" if you cannot tell; "
    "zone = exactly one of the zone names given; confidence = 0 to 1. Do not guess: when unsure use "
    f"\"{UNCLEAR}\" with low confidence. Reply with a JSON array only, one object per place, keeping each "
    "place string exactly as given: [{\"place\":..., \"area\":..., \"zone\":..., \"confidence\":...}]."
)


def classify(key, places):
    found, cost = {}, 0.0
    zones = "\n".join(f"- {z}: {d}" for z, d in ZONES.items())
    for i in range(0, len(places), BATCH):
        chunk = places[i:i + BATCH]
        user = ("Canonical areas:\n" + "\n".join(f"- {a}" for a in AREAS) + "\n\nZones:\n" + zones +
                "\n\nPlaces (JSON):\n" + json.dumps(chunk, ensure_ascii=False))
        text, c = claude(key, MODEL_PLACES, PLACES_SYSTEM, user, max_tokens=8000)
        cost += c
        try:
            found.update(clean_items(parse_json_block(text), chunk))
        except ValueError as e:
            log(f"places batch {i // BATCH + 1}: {e}")
    return found, cost


# ---------------- numbers ----------------
def hour_of(t):
    m = re.match(r"^(\d{2}):00$", str(t or ""))
    return int(m.group(1)) if m else None


def compute_stats(leads, place_map, today=None):
    """All numbers come from here; the report model only writes about them."""
    today = today or datetime.now(timezone(timedelta(hours=2))).date()
    area = lambda p: place_map.get(norm_place(p), {}).get("area", UNCLEAR)
    zone = lambda p: place_map.get(norm_place(p), {}).get("zone", UNCLEAR)
    role_ar = {"car_owner": "owners", "partner": "partners"}

    totals = Counter(role_ar.get(x.get("role"), "other") for x in leads)
    gender = Counter(x.get("gender") or "unknown" for x in leads)
    by_area = defaultdict(lambda: {"owners": 0, "partners": 0})
    by_zone = defaultdict(lambda: {"owners": 0, "partners": 0})
    corr = defaultdict(lambda: {"owners": 0, "partners": 0, "owner_hours": Counter(), "partner_hours": Counter()})
    zone_corr = defaultdict(lambda: {"owners": 0, "partners": 0})
    days = Counter()
    for x in leads:
        r = role_ar.get(x.get("role"))
        if not r:
            continue
        fa, ta = area(x.get("from_place")), area(x.get("to_place"))
        by_area[fa][r] += 1
        by_zone[zone(x.get("from_place"))][r] += 1
        zone_corr[f"{zone(x.get('from_place'))} ← {zone(x.get('to_place'))}"][r] += 1
        if fa != UNCLEAR and ta != UNCLEAR:
            c = corr[f"{fa} ← {ta}"]
            c[r] += 1
            h = hour_of(x.get("depart_time"))
            if h is not None:
                c["owner_hours" if r == "owners" else "partner_hours"][h] += 1
        try:
            d = datetime.fromisoformat(str(x.get("created_at")).replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=2))).date()
            days[d.isoformat()] += 1
        except ValueError:
            pass

    corridors = []
    for k, c in corr.items():
        # partners who leave within one hour of at least one car owner on the same corridor
        timed = sum(n for h, n in c["partner_hours"].items() if any(abs(h - oh) <= 1 for oh in c["owner_hours"]))
        corridors.append({
            "corridor": k, "owners": c["owners"], "partners": c["partners"],
            "owner_depart_hours": dict(sorted(c["owner_hours"].items())),
            "partner_depart_hours": dict(sorted(c["partner_hours"].items())),
            "partners_within_1h_of_an_owner": timed,
        })
    corridors.sort(key=lambda c: (-min(c["owners"], c["partners"]), -(c["owners"] + c["partners"])))
    both = [c for c in corridors if c["owners"] and c["partners"]]
    last7 = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    unclear = sum(1 for x in leads if area(x.get("from_place")) == UNCLEAR or area(x.get("to_place")) == UNCLEAR)
    top = lambda d: dict(sorted(d.items(), key=lambda kv: -(kv[1]["owners"] + kv[1]["partners"]))[:20])
    return {
        "as_of_cairo_date": today.isoformat(),
        "total": len(leads), "owners": totals["owners"], "partners": totals["partners"],
        "gender": dict(gender),
        "targets": {"owners": 1000, "partners": 2000},
        "by_from_area": top(by_area), "by_from_zone": top(by_zone), "zone_corridors": top(zone_corr),
        "corridors_top": corridors[:25],
        "corridors_with_both_sides": len(both),
        "partners_within_1h_of_an_owner_total": sum(c["partners_within_1h_of_an_owner"] for c in corridors),
        "owners_without_any_partner_on_corridor": sum(c["owners"] for c in corridors if not c["partners"]),
        "partners_without_any_owner_on_corridor": sum(c["partners"] for c in corridors if not c["owners"]),
        "last_7_days": {d: days.get(d, 0) for d in last7},
        "registrations_with_unclear_place": unclear,
    }


REPORT_SYSTEM = (
    "أنت محلل بيانات لراوندز (منتج من جبريا للتكنولوجيا): تطبيق بيوصّل الناس اللي رايحين نفس السكة كل يوم ببعض "
    "علشان يشاركوا المشوار ويقسموا التكلفة. اكتب تقرير قصير بالعامية المصرية البسيطة لصاحب الشركة.\n"
    "قواعد إلزامية:\n"
    "- استخدم الأرقام اللي في البيانات بس. ممنوع تخترع أي رقم أو نسبة أو اسم أو منطقة مش موجودة.\n"
    "- لو رقم مش موجود، قول إنه مش موجود بدل ما تخمّن.\n"
    "- ممنوع كلمة سواق أو راكب: قول صاحب العربية وشريك المشوار. ممنوع كلمة كاربول.\n"
    "- العناوين في سطر لوحدها بتبدأ بـ «## »، والنقط بتبدأ بـ «- ». من غير جداول ولا Markdown تاني.\n"
    "- الأقسام بالترتيب: ## الصورة العامة، ## أقوى الخطوط، ## خطوط ناقصها شركاء مشوار، ## خطوط ناقصها عربيات، "
    "## مناطق نستهدفها في الإعلانات، ## راوندات ممكن نبدأ بيها.\n"
    "- في «راوندات ممكن نبدأ بيها» استخدم partners_within_1h_of_an_owner والساعات بس، من غير أسماء ناس.\n"
    "- الطول: أقل من 350 كلمة."
)


def run_analysis(trigger="manual"):
    key = read_key()
    if not key:
        raise RuntimeError("مفيش مفتاح Claude API")
    leads = pg("GET", "leads?select=role,gender,from_place,to_place,depart_time,return_time,created_at") or []
    known = {r["place"]: r for r in (pg("GET", "place_ai?select=place,area,zone,confidence") or [])}
    wanted = sorted({norm_place(p) for x in leads for p in (x.get("from_place"), x.get("to_place")) if norm_place(p)})
    new = [p for p in wanted if p not in known]
    cost = 0.0
    if new:
        found, cost = classify(key, new)
        rows = [{**v, "model": MODEL_PLACES, "updated_at": datetime.now(timezone.utc).isoformat()} for v in found.values()]
        for i in range(0, len(rows), 500):
            pg("POST", "place_ai?on_conflict=place", rows[i:i + 500], prefer="resolution=merge-duplicates,return=minimal")
        known.update(found)
        log(f"places: {len(new)} new, {len(found)} classified")
    stats = compute_stats(leads, known)
    text, c2 = claude(key, MODEL_REPORT, REPORT_SYSTEM, "البيانات (JSON):\n" + json.dumps(stats, ensure_ascii=False), max_tokens=3000)
    cost += c2
    body = text.strip()[:20000] or "مفيش تقرير."
    pg("POST", "ai_reports", {"model": f"{MODEL_PLACES} + {MODEL_REPORT}", "body": body, "stats": stats,
                              "cost_usd": round(cost, 4), "trigger": trigger}, prefer="return=minimal")
    log(f"report saved ({trigger}), cost ${cost:.4f}")


def start_run(trigger):
    with lock:
        if state["running"]:
            return False
        state["running"] = True

    def work():
        try:
            run_analysis(trigger)
            state["last_error"] = None
            state["last_report_at"] = datetime.now(timezone.utc).isoformat()
        except Exception as e:  # never let the server die
            state["last_error"] = str(e)[:300]
            log("run failed: " + state["last_error"])
            traceback.print_exc()
        finally:
            state["running"] = False
            save_state()
    threading.Thread(target=work, daemon=True).start()
    return True


def daily_loop():
    while True:
        try:
            now = datetime.now(timezone.utc)
            day = now.date().isoformat()
            if ENABLED and read_key() and now.hour >= DAILY_HOUR_UTC and state.get("last_run_day") != day:
                state["last_run_day"] = day
                save_state()
                start_run("daily")
        except Exception as e:
            log(f"daily loop: {e}")
        time.sleep(300)


# ---------------- HTTP server ----------------
class H(BaseHTTPRequestHandler):
    server_version = "rounds-ai"

    def log_message(self, fmt, *args):  # no request logging (bodies may hold the key)
        pass

    def send(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def status(self):
        k = read_key()
        return {"has_key": bool(k), "key_hint": ("…" + k[-4:]) if k else None, "enabled": ENABLED,
                "running": state["running"], "last_report_at": state.get("last_report_at"),
                "last_error": state.get("last_error"), "models": [MODEL_PLACES, MODEL_REPORT]}

    def guarded(self):
        if self.headers.get("X-Rounds") != "1":
            self.send(403, {"error": "forbidden"})
            return False
        return True

    def do_GET(self):
        if self.path.split("?")[0] == "/status":
            return self.send(200, self.status())
        self.send(404, {"error": "not found"})

    def do_DELETE(self):
        if not self.guarded():
            return
        if self.path == "/key":
            try:
                os.remove(KEY_FILE)
            except FileNotFoundError:
                pass
            return self.send(200, self.status())
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.guarded():
            return
        path = self.path.split("?")[0]
        if path == "/key":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(min(n, 2048)) or b"{}")
            except ValueError:
                return self.send(400, {"error": "bad json"})
            k = str(body.get("key", "")).strip()
            if not valid_key_shape(k):
                return self.send(400, {"error": "المفتاح لازم يبدأ بـ sk-ant-"})
            # cheap check: one tiny request; a wrong key is refused before it is saved
            try:
                claude(k, MODEL_PLACES, "Reply with OK.", "OK?", max_tokens=5)
            except Exception as e:
                msg = str(e)
                if " 401 " in msg or "authentication" in msg:
                    return self.send(400, {"error": "المفتاح مرفوض من Claude"})
                log("key check skipped: " + msg[:120])
            write_key(k)
            return self.send(200, self.status())
        if path == "/run":
            if not ENABLED:
                return self.send(409, {"error": "التحليل متوقف (AI_ENABLED=0)"})
            if not read_key():
                return self.send(409, {"error": "حط مفتاح Claude API الأول"})
            if not start_run("manual"):
                return self.send(409, {"error": "فيه تحليل شغال دلوقتي"})
            return self.send(202, self.status())
        self.send(404, {"error": "not found"})


def main():
    os.makedirs(DATA, exist_ok=True)
    load_state()
    if not PGRST_TOKEN:
        log("warning: AI_PGRST_TOKEN is empty")
    threading.Thread(target=daily_loop, daemon=True).start()
    log(f"listening on :{PORT} (enabled={ENABLED})")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()


if __name__ == "__main__":
    main()
