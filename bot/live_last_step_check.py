"""The last sign-up step on the real model: corrections, questions and refusals in people's own words. Costs a few calls; saves nothing.

  docker run --rm -v /opt/rounds-landing/ai-data:/keys:ro -v <this folder>:/bot -e HADI_KEY_FILE=/keys/anthropic.key python:3.12-alpine python /bot/live_last_step_check.py
"""
import os
import sys
import tempfile

os.environ["HADI_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine

START = ["معنديش عربية، من المعادي للشروق", "بخرج 8 الصبح وبرجع 5 العصر", "كمل معايا هنا", "محمد سعيد", "5/10/2000"]
CASES = [
    ("bare no, then yes", ["لا", "ايوه", "موافقة"], "female"),
    ("a woman, in a sentence", ["لا يا عم انا واحدة ست اصلا", "موافقة"], "female"),
    ("another name", ["لا انا اسمي سمية مش محمد", "موافقة"], "female"),
    ("birth date", ["معلش التاريخ غلط، انا مواليد 7/3/1999", "موافق"], "male"),
    ("something is wrong", ["لا في حاجة مكتوبة غلط", "كاتبين ذكر وانا انثى", "موافقة"], "female"),
    ("a question first", ["ليه محتاجين موافقتي؟", "موافق"], "male"),
    ("refuses", ["لا مش عايز اسجل خلاص"], None),
]
bad = 0
for i, (what, words, want) in enumerate(CASES):
    saved, said, t = [], [], 1798362000
    for m in START + words:
        t += 40
        r = engine.reply("wa", f"live{i}", m, register_fn=lambda p: saved.append(p) or "ok", lead={"phone": "01012345678"}, now=t)
        said.append((m, r["replies"]))
    got = saved[0]["gender"] if saved else None
    fine = got == want and len(saved) <= 1
    bad += not fine
    print("OK  " if fine else "BAD ", what, "| saved:", [(p["name"], p["gender"], p["birth_date"]) for p in saved])
    for m, out in said[len(START) - 1:]:
        print("   >", m, "\n     ", " // ".join(x.replace("\n", " ")[:170] for x in out))
print(len(CASES) - bad, "of", len(CASES))
