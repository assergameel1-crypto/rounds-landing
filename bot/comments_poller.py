"""Hadi on public comments (container rounds-landing-hadi-comments).

The messaging provider can only post one fixed public reply under every comment, so the comments are read
straight from Meta instead: every two minutes this looks at the newest comments on the Rounds Facebook Page
(and Instagram account, when its id is set), asks engine.comment() what to do with each new one, and does
it: a short public answer, a like, or nothing. Complaints are never answered in public; they are written to
handoffs.jsonl for the team. A plain insult is hidden at once (owner, 2026-12-27) and written there too with the
comment's id: Meta does not tell us who wrote it, so the block and the deletion are done by hand on the Page.

    HADI_COMMENTS_MODE   off (default) | dry | live      dry decides and logs but posts nothing
    HADI_FB_PAGE_ID      the Page id
    HADI_IG_USER_ID      the Instagram professional account id (optional)
    HADI_META_TOKEN_FILE a Page or system-user token, read from a file and never logged (/keys/meta_page.token)

Only comments written after this first started are handled: nothing old is answered in bulk. Standard
library only. Limits: at most MAX_ACTIONS_PER_RUN public actions a run and MAX_REPLIES_PER_DAY replies a day.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine  # noqa: E402
import memory  # noqa: E402

GRAPH = os.environ.get("HADI_GRAPH_URL", "https://graph.facebook.com/v24.0").rstrip("/")
MODE = os.environ.get("HADI_COMMENTS_MODE", "off").strip().lower()
PAGE = os.environ.get("HADI_FB_PAGE_ID", "").strip()
IG = os.environ.get("HADI_IG_USER_ID", "").strip()
TOKEN_FILE = os.environ.get("HADI_META_TOKEN_FILE", "/keys/meta_page.token")
EVERY = int(os.environ.get("HADI_COMMENTS_EVERY", "120"))
POSTS = int(os.environ.get("HADI_COMMENTS_POSTS", "15"))  # how many of the newest posts are watched in every pass
ALL_POSTS, DEEP_EVERY = 100, 15  # with five to seven posts a day, older ones are looked at too: every 15th pass (half an hour)
MAX_ACTIONS_PER_RUN = int(os.environ.get("HADI_COMMENTS_MAX_PER_RUN", "10"))
MAX_REPLIES_PER_DAY = int(os.environ.get("HADI_COMMENTS_MAX_REPLIES_PER_DAY", "150"))
MAX_HIDDEN_PER_DAY = 15  # more insults than this in a day is unusual: the rest wait for the team
OWN_MARKS = ("rounds-eg.com", "جبريا للتكنولوجيا")  # our own link and credit comments are never answered


def file_token():
    try:
        return Path(TOKEN_FILE).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


_page = {"src": "", "tok": "", "kind": "missing"}


def token():
    """The token for Graph calls. The file may hold the Page's own token or a system-user token. With a
    system-user token, Meta only lets the Page be read and answered with the Page's token, so that one is
    asked for once and kept in memory only (never written, never logged)."""
    raw = file_token()
    if not raw or not PAGE:
        return raw
    if _page["src"] != raw:
        _page.update(src=raw, tok=raw, kind="as saved")
        try:
            got = graph("GET", PAGE, {"fields": "access_token"}, tok=raw).get("access_token")
            if got:
                _page.update(tok=got, kind="page")
        except Exception:
            pass
    return _page["tok"]


def check(call=None):
    """Read-only self test: what the saved token can see. Prints counts and ids only, no token, no comment text."""
    call = call or graph
    out = {"token": "set" if token() else "missing", "kind": _page["kind"]}
    try:
        info = call("GET", PAGE, {"fields": "id,instagram_business_account"})
        out["page"] = "ok"
        out["instagram_id"] = (info.get("instagram_business_account") or {}).get("id", "")
    except Exception as e:
        out["page"] = str(e)[:120]
    try:
        granted = [p.get("permission") for p in call("GET", "me/permissions", tok=file_token()).get("data", []) if p.get("status") == "granted"]
        out["ig_like_permission"] = "instagram_manage_engagement" in granted
        out["permissions"] = sorted(granted)
    except Exception as e:
        out["ig_like_permission"] = str(e)[:120]
    try:
        out["fb_comments_seen"] = len(fb_comments(call))
    except Exception as e:
        out["fb_comments_seen"] = str(e)[:120]
    ig = IG or out.get("instagram_id")
    if ig:
        try:
            globals()["IG"] = ig
            out["ig_comments_seen"] = len(ig_comments(call))
        except Exception as e:
            out["ig_comments_seen"] = str(e)[:120]
    return out


def graph(method, path, params=None, tok=None):
    """One Graph API call. Returns the decoded JSON. The token goes in the header, never in a URL or a log."""
    q = urllib.parse.urlencode(params or {})
    url = f"{GRAPH}/{path.lstrip('/')}" + (f"?{q}" if method == "GET" and q else "")
    req = urllib.request.Request(url, data=q.encode() if method == "POST" else None, method=method,
                                 headers={"Authorization": f"Bearer {tok or token()}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            return json.loads(res.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read()).get("error", {})
        except Exception:
            err = {}
        raise RuntimeError(f"Graph {e.code} code={err.get('code')} subcode={err.get('error_subcode')} type={err.get('type')}") from None


def state_file():
    return Path(memory.DATA) / "comments_state.json"


def load_state(now):
    try:
        st = json.loads(state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    st.setdefault("since", int(now))  # first start: only comments from now on
    st.setdefault("seen", {})
    st.setdefault("day", "")
    st.setdefault("replies_today", 0)
    return st


def save_state(st, now):
    st["seen"] = {k: v for k, v in st["seen"].items() if now - v < 14 * 86400}
    memory.DATA.mkdir(parents=True, exist_ok=True)
    tmp = state_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(st), encoding="utf-8")
    tmp.replace(state_file())


def stamp(s):
    """Meta's time text -> seconds. Unknown -> 0 (treated as old, so never answered by mistake)."""
    try:
        s = str(s).replace("+0000", "+00:00").replace("Z", "+00:00")
        import datetime
        return int(datetime.datetime.fromisoformat(s).timestamp())
    except Exception:
        return 0


def ad_posts():
    """Facebook copies of ads, one id a line in ad_posts.txt («#» starts a note). An ad made from an Instagram post lives on
    Facebook as a separate post that is on none of the Page's lists, and our access may not ask for the list of ads
    (25 Dec 2026: two questions under the best ad went unanswered). The id is the video id in the ad post's own link."""
    try:
        lines = (Path(memory.DATA) / "ad_posts.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    ids = [line.split("#")[0].strip() for line in lines]
    return [i for i in dict.fromkeys(ids) if i.replace("_", "").isdigit()]


def fb_comments(call, limit=None):
    """Newest first-level comments on the newest Page posts and on the listed ads: [{"id","text","at","author","channel"}]."""
    out = []
    posts = call("GET", f"{PAGE}/published_posts", {"fields": "id", "limit": limit or POSTS}).get("data", [])
    known = {p["id"] for p in posts}
    ads = [i for i in ad_posts() if i not in known]
    for pid in [p["id"] for p in posts] + ads:
        try:
            rows = call("GET", f"{pid}/comments", {"fields": "id,message,created_time,from{id},parent{id}", "filter": "stream",
                                                   "order": "reverse_chronological", "limit": 50}).get("data", [])
        except Exception as e:
            if pid not in ads:
                raise
            print("hadi comments: ad post not readable", pid, str(e)[:80], flush=True)  # a removed ad must not stop the rest
            continue
        for c in rows:
            if c.get("parent") or (c.get("from") or {}).get("id") == PAGE:
                continue  # a reply inside a thread, or the Page's own comment
            out.append({"id": c["id"], "text": c.get("message") or "", "at": stamp(c.get("created_time")),
                        "author": (c.get("from") or {}).get("id") or c["id"], "channel": "fb"})
    return out


def ig_comments(call, limit=None):
    """Two lists per post: /comments leaves out what people write under an ad that uses the post, /ordered_comments has it."""
    out = []
    media = call("GET", f"{IG}/media", {"fields": "id", "limit": limit or POSTS}).get("data", [])
    for m in media:
        ask = {"fields": "id,text,timestamp,from{id},parent_id", "limit": 50}
        rows = {c["id"]: c for c in call("GET", f"{m['id']}/comments", ask).get("data", [])}
        try:
            for c in call("GET", f"{m['id']}/ordered_comments", ask).get("data", []):
                rows.setdefault(c["id"], c)
        except Exception as e:  # the plain comments are still answered without it
            print("hadi comments: ad comments not read:", str(e)[:120], flush=True)
        for c in rows.values():
            if c.get("parent_id") or (c.get("from") or {}).get("id") == IG:
                continue
            out.append({"id": c["id"], "text": c.get("text") or "", "at": stamp(c.get("timestamp")),
                        "author": (c.get("from") or {}).get("id") or c["id"], "channel": "ig"})
    return out


def act(call, c, decision):
    """Carry out one decision. A reply also gets a like. Returns "" or why the like on a reply did not go
    through (the reply itself is already posted then, so that is not treated as a failed comment)."""
    fb = c["channel"] == "fb"
    like = (lambda: call("POST", f"{c['id']}/likes")) if fb else (lambda: call("POST", f"{IG}/likes", {"comment_id": c["id"]}))
    if decision["action"] == "hide":
        call("POST", c["id"], {"is_hidden": "true"} if fb else {"hide": "true"})
        return ""
    if decision["action"] == "like":
        like()
        return ""
    if decision["action"] == "reply":
        call("POST", f"{c['id']}/comments" if fb else f"{c['id']}/replies", {"message": decision["text"]})
        try:
            like()
        except Exception as e:
            return str(e)[:120]
    return ""


def log(row):
    memory.DATA.mkdir(parents=True, exist_ok=True)
    with (Path(memory.DATA) / "comments.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_once(call=graph, now=None, mode=None, llm_factory=None, limit=None):
    """One pass. Returns the list of what was decided, for the tests and the log."""
    now, mode = now or time.time(), mode or MODE
    if mode not in ("dry", "live") or memory.switched_off():
        return []
    st = load_state(now)
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    if st["day"] != day:
        st["day"], st["replies_today"], st["hidden_today"] = day, 0, 0
    found = (fb_comments(call, limit) if PAGE else []) + (ig_comments(call, limit) if IG else [])
    fresh = sorted((c for c in found if c["id"] not in st["seen"] and c["at"] >= st["since"]), key=lambda c: c["at"])
    done, actions = [], 0
    for c in fresh:
        if actions >= MAX_ACTIONS_PER_RUN:
            break  # the rest wait for the next pass
        st["seen"][c["id"]] = now
        text = c["text"].strip()
        if not text or any(m in text for m in OWN_MARKS):
            continue
        d = engine.comment(c["channel"], "c-" + str(c["author"])[:60], text, llm_factory=llm_factory, now=now)
        d = dict(d, dm=False, dm_text="")  # the private follow-up belongs to the messaging provider, not to this
        if d["action"] == "reply" and st["replies_today"] >= MAX_REPLIES_PER_DAY:
            d = dict(d, action="none", text="", capped=True)
        if d["action"] == "hide" and st.get("hidden_today", 0) >= MAX_HIDDEN_PER_DAY:  # something is off: the team looks first
            d = dict(d, action="handoff", capped=True)
        error, like_error = "", ""
        if mode == "live" and d["action"] in ("reply", "like", "hide"):
            try:
                like_error = act(call, c, d)
            except Exception as e:  # one failed comment must not stop the rest
                error = str(e)[:120]
        if d["action"] in ("reply", "like", "hide"):
            actions += 1
            st["hidden_today"] = st.get("hidden_today", 0) + (d["action"] == "hide" and not error)
            st["replies_today"] += d["action"] == "reply" and not error
        for ev in d.get("events", []):
            if ev.get("type") == "handoff":
                with (Path(memory.DATA) / "handoffs.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now)), "channel": c["channel"],
                                        "reason": ev.get("reason"), "summary": ev.get("summary"),
                                        "comment_id": c["id"], "hidden": d["action"] == "hide" and mode == "live" and not error}, ensure_ascii=False) + "\n")
        row = {"at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now)), "channel": c["channel"], "mode": mode,
               "comment": text[:300], "action": d["action"], "reply": d["text"]}
        if error:
            row["error"] = error
        if like_error:
            row["like_error"] = like_error
        log(row)
        done.append(row)
    save_state(st, now)
    return done


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        print(json.dumps(check(), ensure_ascii=False))
        sys.exit(0)
    print(f"hadi comments: mode={MODE} page={'set' if PAGE else 'missing'} instagram={'set' if IG else 'off'} "
          f"token={'set' if token() else 'missing'}", flush=True)
    turn = 0
    while True:
        if MODE in ("dry", "live") and token() and (PAGE or IG):
            try:
                n = run_once(limit=ALL_POSTS if turn % DEEP_EVERY == 0 else None)
                if n:
                    print(f"hadi comments: {len(n)} handled", flush=True)
            except Exception as e:
                print("hadi comments error:", str(e)[:160], flush=True)
        turn += 1
        time.sleep(EVERY)
