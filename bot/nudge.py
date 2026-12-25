"""Customer Hadi: the reviewed round. Every day the same message goes out by itself (engine.nudge); this is for a round a
person reads first: prepare one message for each person who wrote to us on WhatsApp and did not finish signing up.

  python3 nudge.py prepare --hours 23     Hadi reads every unfinished chat and writes its message (nothing is sent)
  python3 nudge.py show                   the prepared messages, with the person's last words (long numbers masked)
  python3 nudge.py drop --id 3f2a91c4     take one out
  python3 nudge.py clear                  take all of them out

Sending is the provider's job: it posts {"round": "nudge", ...} to /followup for each contact, and engine.nudge gives the
prepared text once, only if they are still not registered and wrote nothing new in between.
"""
import argparse
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import engine
import memory

mask = lambda t: re.sub(r"[\d٠-٩]{7,}", "#######", str(t)).replace("\n", " / ")


def chats():
    for f in sorted((memory.DATA / "conversations").glob("*.json")):
        try:
            yield f, json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue


def write(f, conv):
    """Saved without touching when the chat was last active: that is what the 30 days and «wrote again» are counted from."""
    at = f.stat()
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(conv, ensure_ascii=False), encoding="utf-8")
    os.utime(tmp, (at.st_atime, at.st_mtime))
    os.replace(tmp, f)


def other_channel(conv):
    said = " ".join(t for who, t in conv.get("history", []) if who == "h")
    return bool(re.search(r"src=hadi_(?:fb|ig|tt)", said))


def prepare(hours, llm_factory=None, now=None, since=0.0):
    """Write a text for every unfinished chat whose last message is between `since` and `hours` old and has no text yet."""
    now = now or time.time()
    age = lambda c: now - max(c.get("stamps") or [c.get("updated", 0)])
    todo = [(f, c) for f, c in chats() if engine.nudge_open(c.get("state", {}), c.get("history", [])) and not other_channel(c)
            and (c.get("nudge") or {}).get("for") != c.get("updated") and now - c.get("updated", 0) >= engine.NUDGE_QUIET
            and since * 3600 <= age(c) <= hours * 3600 and now - c.get("nudged", 0) >= engine.NUDGE_AGAIN]
    count = {"ready": 0, "left alone": 0, "no text": 0, "wrote meanwhile": 0}

    def one(item):
        f, conv = item
        return f, conv.get("updated"), engine.nudge_text(conv["state"], [tuple(x) for x in conv["history"]], llm_factory)

    with ThreadPoolExecutor(4) as pool:
        for f, seen, text in pool.map(one, todo):
            conv = json.loads(f.read_text(encoding="utf-8"))
            if conv.get("updated") != seen:
                count["wrote meanwhile"] += 1
                continue
            conv.pop("nudge", None)
            if text is not None:  # None = the model gave nothing usable: tried again in the next pass
                conv["nudge"] = {"text": text, "for": seen}  # "" = leave them, remembered until they write again
            write(f, conv)
            count["ready" if text else "left alone" if text == "" else "no text"] += 1
    if todo and not llm_factory:
        memory.count_call(now, len(todo))
    return count


EVERY = 10 * 60


def forever():
    """The provider asks for everyone who waited overnight in the same second, at 9:00, and gives up after ten seconds.
    So each text is written ahead, from ten hours after the person's last message, and is ready when it is asked for."""
    while True:
        try:
            if engine.read_key() and not memory.switched_off() and memory.calls_today() < engine.MAX_MODEL_CALLS_PER_DAY:
                n = prepare(engine.NUDGE_MAX / 3600, since=10)
                if any(n.values()):
                    print("nudge:", json.dumps(n), flush=True)
        except Exception as e:
            print("nudge:", type(e).__name__, flush=True)
        time.sleep(EVERY)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("do", choices=["prepare", "show", "drop", "clear"])
    p.add_argument("--hours", type=float, default=23)
    p.add_argument("--id", default="")
    a = p.parse_args()
    if a.do == "prepare":
        return print(prepare(a.hours))
    n = 0
    for f, conv in chats():
        if not (conv.get("nudge") or {}).get("text") or (a.do == "drop" and (len(a.id) < 6 or not f.stem.startswith(a.id))):
            continue
        n += 1
        if a.do == "show":
            last = next((t for who, t in reversed(conv["history"]) if who == "c"), "")
            print(f"[{f.stem[:8]}] {mask(last)[:90]}\n   => {mask(conv['nudge']['text'])}")
        else:
            conv["nudge"]["text"] = ""  # taken out by a person: the automatic reminder leaves them too
            write(f, conv)
    print(a.do, n)


if __name__ == "__main__":
    main()
