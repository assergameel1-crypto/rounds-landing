#!/usr/bin/env python3
"""Hadi tells the right person in the team, on WhatsApp (owner, 29 Dec 2026).

  tech  something in the app or the website does not work        -> HADI_TEAM_TECH (Essam and Asser)
  care  a question Hadi has no answer to, a complaint, a request
        for a person, anything somebody has to do               -> HADI_TEAM_CARE (Younes)
  danger goes to both HADI_TEAM_CARE and HADI_TEAM_TECH

Claude decides which one (the `team` field of hadi_reply). What Hadi can answer himself is answered, and nobody is told.

A message to someone who has not written to us in the last 24 hours must be a template approved by WhatsApp. So the alert goes out
through one automation at the provider (HADI_ALERT_FLOW) that sends the template, with the words in four contact fields.

Settings in hadi.env. While one of them is missing, nothing is sent, nothing is promised to the customer, and the alerts wait in the file:
  HADI_TEAM_TECH, HADI_TEAM_CARE   the provider's contact ids, separated by commas
  HADI_ALERT_FLOW                  the automation's id (flow_ns)
  HADI_ALERT_KEY_FILE              the provider's API key (default /keys/manychat.key)

  alerts.py status | list | test tech|care
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import memory

API = "https://api.manychat.com/fb"
KINDS = {"tech": "مشكلة تقنية", "care": "خدمة عملاء", "danger": "بلاغ خطر، محتاج رد حالاً"}
FIELDS = ("alert_kind", "alert_who", "alert_issue", "alert_said")
AGAIN = 6 * 3600      # the same chat and the same team: one alert, unless Claude says it is a new matter
GAP = 15              # seconds between two alerts to one person: the automation reads the fields after the call returns
EVERY = 10
GIVE_UP = 24 * 3600   # an alert older than this is of no use as news. It stays in the file
MAX_PER_DAY = int(os.environ.get("HADI_MAX_ALERTS_PER_DAY", "150"))
_lock = threading.Lock()


def ids(name):
    return [x.strip() for x in os.environ.get(name, "").split(",") if x.strip().isdigit()]


def people(kind):
    tech, care = ids("HADI_TEAM_TECH"), ids("HADI_TEAM_CARE")
    return tech if kind == "tech" else care if kind == "care" else list(dict.fromkeys(care + tech))


def key():
    try:
        with open(os.environ.get("HADI_ALERT_KEY_FILE", "/keys/manychat.key"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def ready():
    return bool(ids("HADI_TEAM_TECH") and ids("HADI_TEAM_CARE") and os.environ.get("HADI_ALERT_FLOW", "").strip() and key())


def is_team(sender):
    return str(sender) in ids("HADI_TEAM_TECH") + ids("HADI_TEAM_CARE")


def one_line(s, n):
    """A template refuses line breaks, tabs and an empty value."""
    return " ".join(str(s or "").split())[:n].strip() or "-"


SAID = 500  # the whole template may hold 1,024 characters


def with_media(links, words):
    """The customer's words, after the links to what he sent. A link is never cut: one that does not fit is counted instead."""
    words = one_line(words, 200)
    out, room = [], SAID - len(words) - 40
    for u in links:
        if len(u) + 1 <= room:
            out.append(u)
            room -= len(u) + 1
    left = len(links) - len(out)
    head = " ".join(out + ([f"(+{left} في المحادثة)"] if left else []))
    return f"{head} | {words}" if head and words != "-" else head or words


def told(person, now):
    """The alerts this person got in the last two days, the newest first."""
    return [r for r in reversed(rows()) if str(person) in r["done"] and now - r["at"] < 2 * 86400]


def queue_file():
    return memory.DATA / "alerts.jsonl"


def rows():
    try:
        return [json.loads(x) for x in queue_file().read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def write(all_rows):
    f = queue_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in all_rows), encoding="utf-8")
    os.replace(tmp, f)


def add(kind, who, issue, said, now=None, chat=None):
    """Kept in the file first, so a restart or the provider being down loses nothing. Old lines leave with the chats (RETENTION_DAYS)."""
    now = now or time.time()
    row = {"id": os.urandom(6).hex(), "at": int(now), "kind": kind, "who": one_line(who, 120), "issue": one_line(issue, 250), "said": one_line(said, SAID), "chat": chat, "done": [], "tries": 0}
    with _lock:
        write([r for r in rows() if now - r["at"] < memory.RETENTION_DAYS * 86400] + [row])
    return row


def call(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body, ensure_ascii=False).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            ok = json.loads(res.read()).get("status") == "success"
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"provider {e.code}") from None  # never the body: it can echo the request
    if not ok:
        raise RuntimeError("provider refused")


def send(person, row):
    values = (KINDS[row["kind"]], row["who"], row["issue"], row["said"])
    call("/subscriber/setCustomFields", {"subscriber_id": int(person), "fields": [{"field_name": n, "field_value": v} for n, v in zip(FIELDS, values)]})
    call("/sending/sendFlow", {"subscriber_id": int(person), "flow_ns": os.environ["HADI_ALERT_FLOW"].strip()})


_last = {}  # person -> when the last alert went to them


def pump(now=None, sender=send):
    """Send what is waiting. -> how many went out."""
    now, n = now or time.time(), 0
    if not ready() or memory.switched_off():
        return 0
    today = sum(len(r["done"]) for r in rows() if now - r["at"] < 86400)
    for r in rows():
        left = [p for p in people(r["kind"]) if p not in r["done"]]
        if not left or now - r["at"] > GIVE_UP or now < r.get("wait", 0):
            continue
        for p in left:
            if today + n >= MAX_PER_DAY and r["kind"] != "danger":
                return n
            if now - _last.get(p, 0) < GAP:
                continue
            _last[p] = now
            try:
                sender(p, r)
                r["done"].append(p)
                n += 1
            except Exception as e:
                r["tries"] += 1
                r["wait"] = now + min(3600, 60 * 2 ** min(r["tries"], 6))
                print("alerts:", type(e).__name__, str(e)[:60], flush=True)
        if not set(people(r["kind"])) - set(r["done"]):
            r["who"] = r["who"].split("،")[0]  # delivered: the name stays, the number is not kept here
        with _lock:  # something may have been added meanwhile: only this line changes
            write([r if x["id"] == r["id"] else x for x in rows()])
    return n


def forever():
    while True:
        try:
            pump()
        except Exception as e:
            print("alerts:", type(e).__name__, flush=True)
        time.sleep(EVERY)


def main():
    do = sys.argv[1] if len(sys.argv) > 1 else "status"
    if do == "test" and sys.argv[2:3] and sys.argv[2] in ("tech", "care"):
        add(sys.argv[2], "تجربة من هادي", "دي رسالة تجربة، مفيش عميل محتاج حاجة", "تجربة")
        return print("queued: the running Hadi sends it within a few seconds")
    waiting = [r for r in rows() if set(people(r["kind"])) - set(r["done"])]
    print(f"ready: {ready()} | tech: {len(ids('HADI_TEAM_TECH'))} | care: {len(ids('HADI_TEAM_CARE'))} | kept: {len(rows())} | waiting: {len(waiting)}")
    if do == "list":
        for r in rows()[-20:]:
            print(time.strftime("%d/%m %H:%M", time.gmtime(r["at"])), r["kind"], "|", r["issue"], "| sent to", len(r["done"]), "of", len(people(r["kind"])))


if __name__ == "__main__":
    main()
