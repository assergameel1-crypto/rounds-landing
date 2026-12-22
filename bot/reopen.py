"""Customer Hadi: give a conversation back to Hadi after a handoff that should not have happened.

  python3 reopen.py --reason "model asked for the team" --minutes 240        (shows what would change)
  python3 reopen.py --reason "model asked for the team" --minutes 240 --yes

It clears the handoff flag only, for conversations handed off for exactly that reason and last
touched inside the window. Everything the person told Hadi stays. No sender id is printed.
"""
import argparse
import json
import os
import time

import memory

p = argparse.ArgumentParser()
p.add_argument("--reason", required=True)
p.add_argument("--minutes", type=int, required=True)
p.add_argument("--yes", action="store_true")
a = p.parse_args()
n = 0
for f in (memory.DATA / "conversations").glob("*.json"):
    try:
        conv = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue
    st = conv.get("state", {})
    if st.get("handoff") == a.reason and time.time() - conv.get("updated", 0) <= a.minutes * 60:
        n += 1
        if a.yes:
            st["handoff"], st["misses"] = None, 0
            st.pop("handoff_note", None)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(conv, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, f)
print(("reopened" if a.yes else "would reopen"), n)
