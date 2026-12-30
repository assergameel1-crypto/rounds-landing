"""Customer Hadi: memory.

Two kinds, both plain files under HADI_DATA_DIR (never in git):

  conversations/<hash>.json   what this person already told Hadi (trip details, last messages), so he
                              does not ask twice. The file name is a hash of channel + sender, and a
                              conversation is forgotten RETENTION_DAYS after its last message.
  misses.jsonl                questions Hadi could not answer (the text only, no sender). The owner
                              reads them and writes an answer:  memory.py approve --id .. --answer ..
  learned.md                  approved answers. They join layer 2 for every later conversation.

Hadi cannot approve his own lessons: `approve` runs only from a real terminal (a person), the same
gate the company Hadi uses for behaviour rules. An approved answer must also pass brain.guard().
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from threading import Lock

import brain

DATA = Path(os.environ.get("HADI_DATA_DIR", "/data/hadi"))
RETENTION_DAYS = int(os.environ.get("HADI_RETENTION_DAYS", "30"))


def _conv_file(channel, sender):
    h = hashlib.sha256(f"{channel}:{sender}".encode()).hexdigest()[:32]
    return DATA / "conversations" / f"{h}.json"


def chat_ref(channel, sender):
    """The chat's file name: finds the chat again, and says nothing about who it is."""
    return _conv_file(channel, sender).stem


def chat_by_ref(ref):
    try:
        return [tuple(x) for x in json.loads((DATA / "conversations" / f"{ref}.json").read_text(encoding="utf-8")).get("history", [])] if ref else []
    except (OSError, ValueError):
        return []


def load(channel, sender, now=None):
    now = now or time.time()
    f = _conv_file(channel, sender)
    try:
        conv = json.loads(f.read_text(encoding="utf-8"))
        if now - conv.get("updated", 0) <= RETENTION_DAYS * 86400:
            conv["history"] = [tuple(x) for x in conv.get("history", [])]
            return conv
    except (OSError, ValueError):
        pass
    return {"state": brain.new_state(), "history": [], "updated": now}


def save(channel, sender, conv, now=None):
    conv["updated"] = now or time.time()
    f = _conv_file(channel, sender)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(conv, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)


def purge(now=None):
    """Delete conversations older than the retention period. Returns how many."""
    now, n = now or time.time(), 0
    for f in (DATA / "conversations").glob("*.json"):
        if now - f.stat().st_mtime > RETENTION_DAYS * 86400:
            f.unlink()
            n += 1
    return n


def log_miss(text, channel, now=None):
    text = " ".join(str(text or "").split())[:300]
    if not text:
        return None
    DATA.mkdir(parents=True, exist_ok=True)
    mid = hashlib.sha256(brain.fold(text).encode()).hexdigest()[:8]
    with (DATA / "misses.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"id": mid, "ts": int(now or time.time()), "channel": channel, "text": text}, ensure_ascii=False) + "\n")
    return mid


def log_campaign(ref, text, now=None):
    """A registered person's answer to "when do you leave and come back?": invite code + their words.
    times.py turns each line into two clock times and saves them on the registration."""
    DATA.mkdir(parents=True, exist_ok=True)
    with (DATA / "campaign.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": int(now or time.time()), "ref": ref, "text": " ".join(str(text or "").split())[:300]}, ensure_ascii=False) + "\n")


_camp = {"mtime": None, "rows": {}}


def who(phone):
    """A number as it is kept with a chat: never the number itself, its SHA-256."""
    return hashlib.sha256(phone.encode()).hexdigest() if phone else None


def local_phone(phone):
    """Any way the provider writes an Egyptian mobile -> 01xxxxxxxxx, or None."""
    d = re.sub(r"\D", "", str(phone or ""))
    d = d[2:] if d.startswith("0020") else d
    d = "0" + d[2:] if d.startswith("20") and len(d) == 12 else d
    return d if re.fullmatch(r"01[0125]\d{8}", d) else None


def campaign_lead(phone):
    """Who a phone number is in the leads campaign -> {"ref", "early", "matched"} or None.
    campaign_leads.json is written on the server by campaign_leads.sh from the registrations: one entry
    per person, keyed by the SHA-256 of their number (01xxxxxxxxx), so the file holds no names or numbers."""
    d = local_phone(phone)
    if not d:
        return None
    f = DATA / "campaign_leads.json"
    try:
        m = f.stat().st_mtime
        if _camp["mtime"] != m:
            _camp["rows"], _camp["mtime"] = json.loads(f.read_text(encoding="utf-8")), m
    except (OSError, ValueError):
        return None
    row = _camp["rows"].get(hashlib.sha256(d.encode()).hexdigest())
    return dict(row) if isinstance(row, dict) else None


def outreach(phone):
    """The last message we sent this number ourselves from the WhatsApp app -> its text, or None.
    outreach.jsonl: one line per message, {"k": SHA-256 of 01xxxxxxxxx, "at": seconds, "text": what we wrote}. No names, no numbers."""
    d = local_phone(phone)
    if not d:
        return None
    k, last = hashlib.sha256(d.encode()).hexdigest(), None
    try:
        for line in (DATA / "outreach.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line) if k in line else None
            if row and row.get("k") == k and row.get("text"):
                last = str(row["text"])
    except (OSError, ValueError):
        pass
    return last


_outreach_lock = Lock()


def log_outreach(phones, text, echo=True, now=None):
    """A batch about to be sent by hand from the WhatsApp app -> how many numbers were written to outreach.jsonl.
    `echo`: their old last word may still come back because of our message (see owed_echo); False for a batch already sent."""
    keys = list(dict.fromkeys(who(d) for d in map(local_phone, phones) if d))
    DATA.mkdir(parents=True, exist_ok=True)
    with _outreach_lock, (DATA / "outreach.jsonl").open("a", encoding="utf-8") as f:
        for k in keys:
            f.write(json.dumps({"k": k, "at": now or time.time(), "text": text, **({"echo": 1} if echo else {})}, ensure_ascii=False) + "\n")
    return len(keys)


ECHO_OWED = 6 * 3600  # seconds a batch written down in advance may take to be sent


def owed_echo(channel, sender, phone=None, now=None):
    """The batch line whose echo this chat has not had yet -> its time, or 0. One message of ours brings one echo, so it is spent once.
    A person with no number at all (a WhatsApp username) cannot be looked up: while a batch is out, they may be anyone in it."""
    now, conv = now or time.time(), load(channel, sender, now=now)
    keys, at = {who(local_phone(phone)), conv["state"].get("who")} - {None}, 0  # a hidden number is known from the one they gave us
    anyone = not keys
    try:
        for line in (DATA / "outreach.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line) if anyone or any(k in line for k in keys) else {}
            if row.get("echo") and (anyone or row.get("k") in keys) and now - ECHO_OWED < float(row.get("at") or 0) <= now:
                at = max(at, float(row["at"]))
    except (OSError, ValueError, TypeError):
        pass
    return at if at > conv.get("echo_spent", 0) else 0


def spend_echo(channel, sender, at):
    conv = load(channel, sender)
    conv["echo_spent"] = at
    save(channel, sender, conv, now=conv["updated"])  # they said nothing new: the time of their last message stays


def hand_sent_at(channel, sender, phone=None):
    """When we last wrote to this person ourselves from the WhatsApp app -> seconds, or 0. A person whose number is hidden
    is found by "c", the name of their chat file (memory._conv_file), instead of "k"."""
    d, keys, at = local_phone(phone), {_conv_file(channel, sender).stem}, 0
    if d:
        keys.add(hashlib.sha256(d.encode()).hexdigest())
    try:
        for line in (DATA / "outreach.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line) if any(k in line for k in keys) else {}
            if keys & {row.get("k"), row.get("c")}:
                at = max(at, float(row.get("at") or 0))
    except (OSError, ValueError, TypeError):
        pass
    return at


def misses():
    """Open questions, most asked first: [{id, text, count}]."""
    done, seen = set(), {}
    try:
        for line in (DATA / "learned.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("<!-- miss:"):
                done.add(line[10:18])
    except OSError:
        pass
    try:
        for line in (DATA / "misses.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["id"] not in done:
                seen.setdefault(row["id"], {"id": row["id"], "text": row["text"], "count": 0})["count"] += 1
    except (OSError, ValueError):
        pass
    return sorted(seen.values(), key=lambda r: -r["count"])


def approve(mid, answer, by, interactive=None):
    if interactive is None:
        interactive = sys.stdin.isatty()
    if not interactive:
        raise PermissionError("approve runs only from a real terminal, by a person")
    row = next((r for r in misses() if r["id"] == mid), None)
    if not row:
        raise KeyError(f"no open question with id {mid}")
    why = brain.guard(answer)
    if why:
        raise ValueError(f"answer rejected by the guard: {why}")
    with (DATA / "learned.md").open("a", encoding="utf-8") as f:
        f.write(f"<!-- miss:{mid} by:{by} on:{time.strftime('%Y-%m-%d')} -->\n- لو حد سأل: «{row['text']}» → {answer.strip()}\n")
    return row


def switched_off():
    return (DATA / "OFF").exists()


def _usage_file(now):
    return DATA / f"usage-{time.strftime('%Y-%m-%d', time.gmtime(now or time.time()))}.json"


def calls_today(now=None):
    try:
        return int(json.loads(_usage_file(now).read_text())["model_calls"])
    except (OSError, ValueError, KeyError):
        return 0


def count_call(now=None, n=1):
    DATA.mkdir(parents=True, exist_ok=True)
    _usage_file(now).write_text(json.dumps({"model_calls": calls_today(now) + n}))


def mark_once(name):
    """True the first time a name is marked (used to raise an alert once, not on every message)."""
    f = DATA / "marks" / name
    if f.exists():
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("1")
    return True


def learned_block():
    try:
        lines = (DATA / "learned.md").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    return "\n".join(x for x in lines if x.startswith("- "))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("misses")
    sub.add_parser("purge")
    a = sub.add_parser("approve")
    a.add_argument("--id", required=True)
    a.add_argument("--answer", required=True)
    a.add_argument("--by", required=True)
    args = ap.parse_args()
    if args.cmd == "misses":
        for r in misses():
            print(f"{r['id']}  x{r['count']}  {r['text']}")
    elif args.cmd == "purge":
        print(purge())
    else:
        print("approved:", approve(args.id, args.answer, args.by)["text"])
