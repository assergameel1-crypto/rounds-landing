"""Customer Hadi: print recent conversations for a quality review.

  python3 qa_dump.py --hours 26

One block per conversation touched inside the window: channel, how it stands (handed off and why,
form sent, registered in chat), then the last messages in order (العميل = customer, هادي = Hadi).
No sender id is printed and every run of 7 or more digits is masked, so phone numbers do not leave
the server. The output is for the reviewer only: delete any file you save it to after reading.
"""
import argparse
import json
import re
import time

import memory

p = argparse.ArgumentParser()
p.add_argument("--hours", type=int, default=26)
a = p.parse_args()
mask = lambda t: re.sub(r"\d{7,}", "#######", str(t))
rows = []
for f in (memory.DATA / "conversations").glob("*.json"):
    try:
        conv = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue
    if time.time() - conv.get("updated", 0) <= a.hours * 3600 and conv.get("history"):
        rows.append(conv)
rows.sort(key=lambda c: c.get("updated", 0))
print(f"conversations in the last {a.hours}h: {len(rows)}")
for i, conv in enumerate(rows, 1):
    st = conv.get("state", {})
    print(f"\n=== {i} · last message {time.strftime('%Y-%m-%d %H:%M', time.gmtime(conv['updated']))} UTC"
          f" · handoff={st.get('handoff')} · stopped={st.get('stopped')} · form_sent={st.get('form_sent')}"
          f" · misses={st.get('misses')}")
    for who, t in conv["history"][-30:]:
        print(("العميل: " if who == "c" else "هادي: ") + mask(t).replace("\n", " ⏎ "))
