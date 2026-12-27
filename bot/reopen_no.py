"""Customer Hadi: give back a registration dropped by a bare «لا» at the last step (27 Dec 2026: her «لا» was about «ذكر»).

  python3 reopen_no.py                   (which chats: the link code of each, and what we had written)
  python3 reopen_no.py CODE f --yes      (opens that chat again, as a woman, or m as a man; name and birth date typed on the next two lines)

With the two lines left empty the chat is opened at «اسمك إيه؟» instead of the last step. The details are never in the saved
messages, so they come from the person's own chat. Nobody is messaged, and no name or number is printed.
"""
import json
import os
import sys

import brain
import memory

code, g = (sys.argv[1:] + ["", ""])[:2]
name = birth = None
if "--yes" in sys.argv:
    name, birth = brain.read_name(input("name: ")), brain.read_birth(brain.fold(input("birth: ")))
for f in (memory.DATA / "conversations").glob("*.json"):
    try:
        conv = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue
    h, st = conv.get("history", []), conv.get("state", {})
    at = next((i for i in range(len(h) - 1, 1, -1) if h[i][0] == "h" and "من غير موافقتك مش هسج" in h[i][1]), None)
    if at is None or st.get("registered") or st.get("handoff") or st.get("stopped"):
        continue
    if not brain.BARE_NO.search(brain.fold(h[at - 1][1])) or "هسجّلك" not in h[at - 2][1]:
        continue
    print(st.get("code"), "wrote", "ذكر" if "«ذكر»" in h[at - 2][1] else "أنثى" if "«أنثى»" in h[at - 2][1] else "-", "| open now:", bool(st.get("reg")), "| trip kept:", all(st["slots"].get(k) for k in brain.ORDER))
    if "--yes" in sys.argv and st.get("code") == code and g in ("f", "m"):
        st["gender"], st["gender_said"], st["gender_sure"], st["form_sent"] = g, True, not (name and birth), False
        st["reg"] = {"stage": "consent", "name": name, "birth": birth, "gender": {"f": "female", "m": "male"}[g], "tries": 0, "filled": ["gender", "phone"]} if name and birth else {"stage": "name"}
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(conv, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, f)
        print("   opened again at", st["reg"]["stage"])
