"""Something asked beside an answer, on the real model (chat of 30 Dec 2026). Costs a few calls; saves nothing. Made-up people.

  docker run --rm -v /opt/rounds-landing/ai-data:/keys:ro -v <this folder>:/bot -e HADI_KEY_FILE=/keys/anthropic.key python:3.12-alpine python -u /bot/live_also_check.py
"""
import os
import sys
import tempfile

os.environ["HADI_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine

TRIP = ["Hello! Can I get more info on this?", "بدور على مشوار", "دار مصر التجمع", "شارع جامعة الدول المهندسين", "8 صباحا"]
HERE, NAME, BIRTH = "تمام خلينى مع حضرتك", "منى حسن", "2/1/1990"
OTHER = "01122334455"
has = lambda *w: (lambda out: any(x in " ".join(out) for x in w))
CASES = [  # what they write, which of their messages is looked at, what its answer must have, what it must not have
    ("the price, chosen in the same breath", [HERE + " بس محتاجة اعرف الأسعار"], has("ما اتعلن"), has("تمام 👌")),
    ("a worry with no question mark", [HERE + " بس انا قلقانة من الناس اللي هروح معاهم"], has("بيراجع", "مراجع", "السيدات"), has("تمام 👌")),
    ("only chosen: no filler", ["كمل معايا هنا"], has("اسمك"), has("ما اتعلن", "بيراجع")),
    ("her name, and the price", [HERE, "منى حسن بس عايزة اعرف الاشتراك هيبقى كام"], has("ما اتعلن"), has("ذكر ولا")),
    ("the number she had registered with", [HERE, NAME, BIRTH, OTHER], has("وصل", "مسجّل", "مسجل"), has("صلّحتها", "اكتبي «موافقة»", "؟")),
    ("asked the price before, then found", [HERE + " بس محتاجة اعرف الأسعار", NAME, BIRTH, OTHER, "معنى كده ان الخدمة لم تبدأ"], has("آيفون", "الأيفون", "الايفون"), has("موافقة")),
]
bad = 0
for i, (what, words, must, mustnt) in enumerate(CASES):
    said, t = [], 1798609260
    for m in TRIP + words:
        t += 40
        r = engine.reply("wa", f"live{i}", m, register_fn=lambda p: "ok", check=lambda c, p: p == OTHER, lead={"wa": "+201012345678"}, now=t, name="Mona")
        said.append((m, r["replies"]))
    fine = must(said[-1][1]) and not mustnt(said[-1][1])
    bad += not fine
    print("OK  " if fine else "BAD ", what)
    for m, out in said[len(TRIP) - 1:]:
        print("   >", m, "\n     ", " // ".join(x.replace("\n", " ")[:230] for x in out))
print(len(CASES) - bad, "of", len(CASES))
