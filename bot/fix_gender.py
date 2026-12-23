"""Customer Hadi: put right chats where a later word overruled the person's own answer to «ذكر ولا أنثى؟».

  python3 fix_gender.py          (shows how many)
  python3 fix_gender.py --yes

Reads the saved last messages of each chat; the answer that follows the question is final. Nothing about the
person is printed.
"""
import json
import os
import sys

import brain
import memory

n = seen = 0
for f in (memory.DATA / "conversations").glob("*.json"):
    try:
        conv = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue
    g, asked = None, False
    for who, text in conv.get("history", []):
        if who == "h":
            asked = "ذكر ولا أنثى" in text or "اكتب «ذكر»" in text or "اكتبي «ذكر»" in text
        elif asked:
            t = brain.fold(text)
            g = "m" if brain.MALE.search(t) else "f" if brain.FEMALE.search(t) else g
    if not g:
        continue
    seen += 1
    st = conv["state"]
    if st.get("gender") == g and st.get("gender_sure"):
        continue
    n += st.get("gender") != g
    if "--yes" in sys.argv:
        st["gender"], st["gender_said"], st["gender_sure"] = g, True, True
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(conv, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, f)
print(f"answered the question: {seen}, addressed wrongly: {n}" + (", fixed" if "--yes" in sys.argv else ""))
