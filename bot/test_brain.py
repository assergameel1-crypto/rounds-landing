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
l, s = talk("بيشتغل على هواوي؟", "طب والسعر؟", llm=U); ok("unknown answer: no handover, chat goes on", s["handoff"] is None and "مش عندي" in " ".join(l[0][1]) and l[1][1], l)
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
# owner, 2026-12-23: «أنا سجلت اللينك ومفيش حد تواصل معايا» got the thank-you line. Claude must read such messages.
got = []
def reader(t, st): got.append((t, list(st.get("approved") or []), st.get("registered"), st.get("repeat"))); return {"reply": "حقك علينا، ومتقلقش خالص. أول ما التطبيق ينزل هنتواصل معاك على طول.", "handoff": False}
W = "أنا سجلت اللينك ومفيش حد تواصل معايا"
l, s = talk("بدور على مشوار", "من حلوان للمعادي", "4", W, llm=lambda t, st: reader(t, st) if t == W else {"reply": "تمام", "handoff": False}); r = l[-1][1]
ok("registered and waiting: Claude answers, no canned thanks, no links", r == ["حقك علينا، ومتقلقش خالص. أول ما التطبيق ينزل هنتواصل معاك على طول."] and got[-1][1] == [SAY_WAITING] and got[-1][2], (r, got))
l, s = talk(W); ok("same, Claude down: the owner's words", l[0][1][-1] == SAY_WAITING and s["handoff"] is None and "facebook" not in str(l), l)
for t, bad_ in [("تابعنا: facebook.com/rounds.egypt", 0), ("https://tiktok.com/@rounds.egypt", 0), ("facebook.com/rounds.egypt.evil", 1), ("facebook.com/someone", 1)]: ok("our pages only: " + t, bool(guard(t)) == bool(bad_), guard(t))
l, s = talk("انا مسجلة ومحدش كلمني"); ok("same, to a woman", "متقلقيش" in l[0][1][-1] and "معاكي" in l[0][1][-1], l)
l, s = talk("أنا سجلت"); ok("just «I registered», Claude down: the short thanks", SAY_DONE in l[0][1], l)
# owner, 29 Dec 2026: the seat amount in the app is the car owner's own number, for one trip. It is not our price.
for t in ["سعر الكرسي ده لليوم ولا للشهر؟", "هو الكرسي بكام؟", "احط سعر كام للكرسي؟"]:
    l, s = talk(t); ok("seat amount, Claude down: " + t, SAY_SEAT in l[0][1] and SAY_PRICE not in str(l), l)
    got.clear(); l, s = talk(t, llm=reader); ok("seat amount, Claude is told what it is: " + t, got[-1][1] == [SAY_SEAT], got)
for t in ["الاشتراك بكام للكرسي؟", "الاشتراك بكام؟"]: got.clear(); l, s = talk(t, llm=reader); ok("the subscription is still the subscription: " + t, got[-1][1] == [SAY_PRICE], got)
l, s = talk("معايا عربية فيها 3 كراسي"); ok("seats with no money asked: no line about money", SAY_SEAT not in str(l), l)
ok("under a post too", comment("سعر الكرسي لليوم ولا الشهر؟")["text"] == SAY_SEAT and not comment_guard(SAY_SEAT), comment("سعر الكرسي لليوم ولا الشهر؟"))
# owner, 2026-12-24: «مش عايز ردود جاهزة». With Claude there, no approved line goes out by itself, however short the question.
for t in ["بكام؟", "التطبيق هينزل امتى؟", "في تأمين؟", "انتو مين؟", "في عروض؟", "عايز اكلم حد", "انت بوت؟", "أنا سجلت", "عندي سؤال", "سجلت ولا لا؟"]:
    got.clear(); l, s = talk(t, llm=reader); ok("Claude writes it: " + t, got and "متقلقش خالص" in " ".join(l[0][1]) and not any(x in l[0][1] for x in (SAY_PRICE, SAY_LAUNCH, SAY_INSURANCE, SAY_COMPANY, SAY_OFFERS, SAY_HERE, SAY_DONE, SAY_REG_CHECK)), l)
for q, a in [("بكام؟", "حوالي 99 في الشهر"), ("بكام؟", "تقريباً ميه وخمسين"), ("هينزل امتى؟", "الشهر الجاي إن شاء الله"), ("هينزل امتى؟", "يوم 5 يناير"), ("كلام عام كده", "بخمسين جنيه بس"), ("لو حصلت حادثة مين يدفع؟", "اللي بيغطي هنا تأمين العربية")]:
    l, s = talk(q, llm=lambda t, st: a); ok("the rail stops: " + a, a not in str(l) and s.get("blocked"), l)
calls = []
def busy_once(t, st):
    calls.append(1)
    if len(calls) == 1: raise RuntimeError("Claude 529")
    return "اتفضل، أنا معاك."
l, s = talk("كلام عام كده", llm=busy_once); ok("refused once for being busy: asked again, no fixed line", "اتفضل، أنا معاك." in l[0][1], l)
l, s = talk("سجلت", "طب هتكلموني امتى؟", llm=reader); ok("when will you call me: not read as asking for a person", s["handoff"] is None and not s.get("human_asks") and got[-1][2], (l, got[-1]))
got.clear(); l, s = talk("انا رايح مدينة نصر كل يوم بس خايف ادفع كتير هو السعر هيبقى كام تقريبا", llm=reader); ok("a longer message with a price in it is read whole, price line as the source", got and got[-1][1] == [SAY_PRICE], (l, got))
got.clear(); l, s = talk("بكام؟", "بكام؟", llm=reader); ok("the same question again: Claude is told he said it before", SAY_PRICE not in l[1][1] and not got[0][3] and got[-1][3], (l, got))
l, s = talk("بدور على مشوار من الشروق للتجمع الساعة 7 هو في ناس مسجلة على السكة دي؟", llm=lambda t, st: {"reply": "لسه مش عندي العدد بالظبط. مشوارك منين؟", "handoff": False}); ok("trip complete with a question: the question is answered first", any("مش عندي العدد" in x and "منين" not in x for x in l[0][1]) and s["form_sent"], l)
l, s = talk("التسجيل مش راضي يكمل معايا", llm=lambda t, st: {"reply": "معلش، جرّب تفتحه من هنا تاني.", "handoff": False, "step": "send_link"}); ok("a sign-up problem is understood, link comes with the answer", "معلش" in " ".join(l[0][1]) and "signup=1" in l[0][1][-1], l)
for t in ["بلّغت الفريق وهيردوا عليك", "هنكلمك بكره إن شاء الله", "هنتواصل معاك خلال يومين"]: ok("guard: " + t, guard(t) == "promise", guard(t))
ok("the app's link passes, another app's does not", guard(LIVE) is None and guard("https://apps.apple.com/eg/app/id1") == "foreign link" and guard(APP_IOS + "/x") == "foreign link")
ok("the link for a store outside Egypt passes, and its digits are not a date", guard("حمّله من هنا: " + APP_ANY) is None and guard(APP_ANY + "1") == "foreign link" and topic_guard("حمّله من هنا: " + APP_ANY, [SAY_LAUNCH]) is None)
ok("the link's digits are not a date; a date for Android still is", topic_guard(LIVE, [SAY_LAUNCH]) is None and topic_guard(LIVE + " يوم 5", [SAY_LAUNCH]) == "date" and topic_guard("أندرويد الشهر الجاي", [SAY_LAUNCH]) == "date")
ok("to a woman the link is untouched", APP_IOS in feminine(LIVE) and "حمّليه" in feminine(LIVE), feminine(LIVE))
for t in ["أول ما التطبيق ينزل هنتواصل معاك على طول.", SAY_WAITING]: ok("guard lets it: " + t[:30], guard(t) is None, guard(t))
print("FAILS", fails); sys.exit(bool(fails))
