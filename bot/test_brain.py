import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brain import *
def talk(*msgs, llm=None, ch="wa"):
    st, log = new_state(), []
    for m in msgs:
        r, st = handle(m, st, ch, llm); log.append((m, r))
    return log, st
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
l, s = talk("السلام عليكم", "معايا عربية", "الشروق", "المعادي", "8 الصبح")
ok("owner flow", s["slots"] == {"role":"car_owner","from":"الشروق","to":"المعادي","time":"8 الصبح"} and "signup=1&src=hadi_wa" in l[-1][1][-2] and l[-1][1][-1] == FOLLOW, s)
ok("intro is just the name, once", sum("أنا هادي" in x for _, r in l for x in r) == 1 and not any("آلي" in x for _, r in l for x in r))
for t, a, b in [("بدور على مشوار من الشروق للتجمع الساعة 7", "الشروق", "لتجمع"), ("من مدينة بدر الى مدينة نصر", "مدينة بدر", "مدينة نصر"), ("عايز مشوار من مدينتي لمصر الجديدة", "مدينتي", "مصر الجديدة"), ("انا من العبور رايح المهندسين كل يوم", "العبور", "المهندسين"), ("من حلوان للمعادي", "حلوان", "لمعادي")]:
    l, s = talk(t); print("   ", t, "=>", s["slots"]); ok("route: " + t, s["slots"].get("from") == a and s["slots"].get("to","").replace("ال","",1) == b.replace("ل","",1).replace("ال","",1) if b.startswith("ل") else s["slots"].get("to") == b, s["slots"])
for t in ["الاشتراك بكام؟", "السعر كام"]:
    l, s = talk(t); j = " ".join(l[0][1]); ok("price never a number: " + t, "ما اتعلنش" in j and not MONEY.search(j), j)
for t, why in [("واحد بيهددني", "safety"), ("انتو نصابين", "complaint")]:
    l, s = talk(t, "طيب"); ok("handoff: " + t, s["handoff"] == why and l[1][1] == [], l)
l, s = talk("عندي 16 سنة ينفع؟"); ok("minor", s["stopped"] and "18" in l[0][1][-1], l)
l, s = talk("انا عندي 25 سنة"); ok("adult not blocked", not s["stopped"], l)
l, s = talk("وقف الرسايل", "الو"); ok("stop", l[1][1] == [], l)
l, s = talk("نسجل ازاى", ch="fb"); ok("form at once", "src=hadi_fb" in l[0][1][-1], l)
l, s = talk("ايه التفاصيل؟"); ok("faq then question", "نفس سكتك" in l[0][1][1] and l[0][1][-1] == ASK["role"], l)
l, s = talk("عايز اكلم حد", "هو التطبيق هينزل امتى"); ok("one request for a person: Hadi stays and answers", s["handoff"] is None and SAY_HERE in l[0][1] and "قريب" in l[1][1][0], l)
l, s = talk("عايز اكلم حد", "لا عايز اكلم حد", "الو"); ok("second request: handed over, then quiet", s["handoff"] == "asked for a person" and l[1][1] and l[2][1] == [], l)
l, s = talk("انت بوت؟", "عايز اكلم حد"); ok("offered a person, one request is enough", s["handoff"] == "asked for a person", l)
l, s = talk("قفسغ ثث", "ححح زز", "بكام"); ok("not understood never means silence", s["handoff"] is None and l[1][1] and "ما اتعلنش" in l[2][1][0], l)
U = lambda t, st: {"reply": "المعلومة دي مش عندي دلوقتي.", "handoff": False, "unknown": True}
l, s = talk("بيشتغل على هواوي؟", "طب والسعر؟", llm=U); ok("unknown answer: no handover, chat goes on", s["handoff"] is None and "مش عندي" in " ".join(l[0][1]) and "ما اتعلنش" in l[1][1][0], l)
l, s = talk("كلام", "طيب", llm=lambda t, st: {"reply": "x", "handoff": True, "reason": "شكوى"}); ok("model sees an escalation: handed over", s["handoff"] == "escalation" and l[1][1] == [], l)
seen = []
def twice(t, st): seen.append(st.get("blocked")); return "الاشتراك 99 جنيه" if len(seen) == 1 else "السعر لسه ما اتعلنش."
l, s = talk("كلام عام كده", llm=twice); ok("refused reply gets one retry with the reason", seen == [None, "price or number"] and "ما اتعلنش" in " ".join(l[0][1]) and "99" not in str(l), (seen, l))
l, s = talk("في تأمين؟", "يعني التأمين ده ايه؟", llm=lambda t, st: "التأمين الإجباري بتاع العربية نفسها."); ok("insurance again: Hadi's own words, no handover", s["handoff"] is None and "نفسها" in l[1][1][0], l)
l, s = talk("في تأمين؟", "يعني التأمين ده ايه؟"); ok("insurance again, model off: the approved line", s["handoff"] is None and SAY_INSURANCE in l[1][1], l)
bad = {"الاشتراك 50 جنيه":1,"السواق هييجي":1,"زي اوبر":1,"http://x.com":1,"كلم 01012345678":1,"أول 100 بياخدوا 3 شهور":1,"":1,"سجل على rounds-eg.com":0,"https://rounds-eg.com/?signup=1":0,"https://rounds-eg.com.evil.com":1,"ا"*500:1,"الاشتراك ٥٠ جنيه":1}
for t, b in bad.items(): ok("guard: " + t[:40], bool(guard(t)) == bool(b), guard(t))
l, s = talk("بتشتغلوا في اسكندرية يا باشا؟", llm=lambda t, st: "الاشتراك 99 جنيه بس"); ok("bad model reply blocked", "99" not in str(l) and s.get("blocked"), l)
def boom(t, st): raise RuntimeError
l, s = talk("بتشتغلوا في اسكندرية يا باشا؟", llm=boom); ok("model down still answers", len(l[0][1]) >= 2, l)
for _, a in FAQ: ok("faq passes guard", guard(a.replace("rounds-eg.com","rounds-eg.com")) is None, (guard(a), a))
# found by talking to it like a real person (22 Dec)
def slot(msgs, **want):
    l, s = talk(*msgs); ok("real: " + " / ".join(msgs), s["handoff"] is None and not s["stopped"] and all(s["slots"].get(k) == v for k, v in want.items()), s)
slot(["انا موظف في التجمع وعايز مشوار"], role="partner")
slot(["عندي 2 عربية"], role="car_owner"); ok("kids get the 18+ answer", "18" in talk("عندي 3 ولاد ومحتاج مشوار ليهم")[0][0][1][1]); ok("return time is not departure", not talk("من مدينتي للمعادي وراجعة الساعة 5")[1]["slots"].get("time")); slot(["عندي 3 ولاد ومحتاج مشوار ليهم"])
slot(["معايا عربية","الشروق","بكام؟","المعادي","9"], to="المعادي", time="9")
slot(["بدور على مشوار","انت بوت؟","الرحاب","وسط البلد"], **{"from":"الرحاب","to":"وسط البلد"})
slot(["معايا عربية وعايز شريك"], role="car_owner"); slot(["مش معايا عربية"], role="partner")
slot(["معايا عربية","مش عارف"], **{"from":None})
slot(["عايزة اروح من مدينتي للمعادي وراجعة الساعة 5"], to="المعادي")
slot(["بالنسبة لي بدور على مشوار"], role="partner"); slot(["ana 3andy 3arabya"], role="car_owner")
l, s = talk("بكام الاشتراك","طب تقريبا كام يعني"); ok("price asked twice", "ما اتعلنش" in l[1][1][0], l)
l, s = talk("عمري 17"); ok("minor by age word", s["stopped"], l)
l, s = talk("هل في application", "كده سجلت صح", "ممكن تشوف انا سجلت ولا لا"); ok("asks if the registration went through", s["handoff"] is None and "تم التسجيل" in l[2][1][0], l)
print("FAILS", fails); sys.exit(bool(fails))
