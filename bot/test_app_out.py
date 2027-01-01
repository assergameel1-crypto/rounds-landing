"""1 Jan 2027, a real chat: someone who only wanted to follow the idea was told «التطبيق نازل قريب جداً». The app has been out on the
iPhone since 29 Dec (BUSINESS.md); «قريب» is true of Android only. A reply that says the app is still to come, and names neither
phone, is written again once with the reason. The words stay Claude's own."""
import os, tempfile
tmp = tempfile.TemporaryDirectory(); os.environ["HADI_DATA_DIR"] = tmp.name
import brain, engine
bad = 0
def ok(name, cond, got=""):
    global bad
    bad += not cond
    print("ok  " if cond else "FAIL", name, "" if cond else got)
def says(*replies):
    seen, left = [], list(replies)
    def turn(text, st):
        seen.append(dict(st)); return {"reply": left.pop(0) if len(left) > 1 else left[0], "handoff": False, "step": "just_reply", "says_registered": False}
    return (lambda h: turn), seen
SOON = "تنوّرنا 🙌 التطبيق نازل قريب جداً، وكل جديد هتلاقيه على صفحاتنا."
RIGHT = "تنوّرنا 🙌 التطبيق نزل على الآيفون، وعلى أندرويد قريب جداً."

for t in (SOON, "التطبيق هينزل قريب إن شاء الله وهنبلغك.", "البرنامج هينزل قريباً.", "الأبلكيشن لسه هينزل قريب.", "التطبيق قريب جداً هينزل."):
    ok("refused: " + t, brain.app_soon(t) == "app soon", brain.app_soon(t))
for t in (RIGHT, brain.LIVE, brain.feminine(brain.LIVE), "نسخة الأندرويد نازلة قريب جداً وهنبلغك أول ما تنزل.", "أول ما ينزل على أندرويد هنبلغك، وتدخل بنفس رقمك.",
          "التطبيق نزل على الآيفون: " + brain.APP_IOS + " وعلى أندرويد قريب جداً إن شاء الله.", "العفو، تحت أمرك في أي وقت.", "مشوارك قريب من ناس كتير، والتطبيق هيوريك.",
          "هنبلغك قريب إن شاء الله."):
    ok("let through: " + t[:50], brain.app_soon(t) is None, brain.app_soon(t))
ok("they said which phone: «هينزل قريب» is about theirs", brain.app_soon("ولا يهمك، التطبيق هينزل قريب جداً وهنبلغك.", "معايه اندرويد") is None)
ok("a misspelt «اندرويت» too", brain.app_soon("التطبيق هينزل قريب جداً وهنبلغك.", "انا اندرويت") is None)
ok("an empty reply is not this rail's business", brain.app_soon("") is None and brain.app_soon(None) is None)
ok("the reason is one the model is told in words", "app soon" in engine.BLOCKED and "الآيفون" in engine.BLOCKED["app soon"])

for ch in ("wa", "fb", "ig"):
    for who, first in (("m", "حبيت اتابع الفكره"), ("f", "انا حابه اتابع الفكره")):
        f, seen = says(SOON, RIGHT)
        r = engine.reply(ch, ch + who, first, llm_factory=f, check=lambda c, p: False)
        ok(f"{ch} {who}: written again with the reason, and the right one goes", len(seen) == 2 and seen[1].get("blocked") == "app soon" and RIGHT in r["replies"] and SOON not in r["replies"], r["replies"])
f, seen = says(SOON)
r = engine.reply("wa", "twice", "حبيت اتابع الفكره", llm_factory=f, check=lambda c, p: False)
ok("said twice: it never goes out, and they still get an answer", SOON not in r["replies"] and r["replies"], r["replies"])
f, seen = says("ولا يهمك، التطبيق هينزل قريب جداً وهنبلغك.")
r = engine.reply("wa", "android", "معايه اندرويد", llm_factory=f, check=lambda c, p: False)
ok("an Android owner is answered at once, no second call", len(seen) == 1 and any("هينزل قريب" in x for x in r["replies"]), r["replies"])
f, seen = says(SOON, RIGHT)
r = engine.wordless("wa", "photo", engine.FILE, llm_factory=f)
ok("a message with no words: the same rail", SOON not in r["replies"] and RIGHT in r["replies"], r["replies"])
ok("a public comment: the same rail", brain.comment_guard("التطبيق نازل قريب جداً، تابعنا.") == "app soon" and brain.comment_guard("نزل على الآيفون، وعلى أندرويد قريب جداً.") is None)
print("FAILS", bad); raise SystemExit(bool(bad))
