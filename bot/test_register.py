"""Chat registration: the person chooses the chat or the form; nothing is saved before «موافق»."""
import sys, os, re, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["HADI_DATA_DIR"] = tempfile.mkdtemp()
import brain
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
def run(msgs, result="ok"):
    saved, st, log = [], brain.new_state(), []
    def reg(p):
        saved.append(p); return result
    for m in msgs:
        out, st = brain.handle(m, st, "wa", None, reg)
        log.append(out)
    return saved, st, log
trip = ["معنديش عربية", "من المعادي للشروق", "9 الصبح"]
saved, st, log = run(trip)
ok("trip known: the choice with no recap of the trip, no link yet", log[-1] == ["تمام 👌 " + brain.CHOICE_Q] and "المعادي" not in log[-1][0] and not any("signup=1" in x for x in log[-1]) and not saved, log[-1])
saved, st, log = run(trip + ["هسجل بنفسي"])
ok("chooses the form: link + follow, nothing saved", "signup=1&src=hadi_wa" in log[-1][0] and log[-1][-1] == brain.FOLLOW and not saved and st["form_sent"], log[-1])
full = trip + ["كمل معايا", "نور علي", "15/3/1995", "ذكر", "01012345678"]  # «نور» is a man or a woman: asked
saved, st, log = run(full)
# since 30 Dec 2026 «تمام 👌» does not open two messages in a row (brain.one_ok): the choice before it opened with it, so the name question comes bare
steps = [brain.REG_ASK[k] for k in brain.REG_ORDER]; steps[0] = steps[0][len(brain.OK):]
ok("asks name, birth, gender, phone, consent in order", [l[-1] for l in log[3:]] == steps and steps[0] == "اسمك إيه؟", [l[-1] for l in log[3:]])
ok("nothing saved before consent", not saved)
saved, st, log = run(full + ["موافق"])
p = saved[0] if saved else {}
ok("saved once with the form's fields", len(saved) == 1 and p["name"] == "نور علي" and p["phone"] == "01012345678" and p["birth_date"] == "1995-03-15" and p["gender"] == "male" and p["role"] == "partner" and p["from_place"] == "المعادي" and p["to_place"] == "الشروق" and p["depart_time"] == "09:00" and p["consent"] and p["source"] == "hadi_wa", p)
ok("confirmation + follow, data dropped from state", log[-1][0].startswith("تم تسجيلك") and log[-1][1:] == [brain.FOLLOW, brain.ASK_BACK] and st["reg"] is None and st["form_sent"], (log[-1], st))
saved, st, log = run(full + ["لا"])
ok("refuses consent: nothing saved", not saved and st["reg"] is None, log[-1])
saved, st, log = run(full + ["موافق"], result="dup")
ok("already registered", "قبل كده" in log[-1][0])
saved, st, log = run(full + ["موافق"], result="fail")
ok("save failed: says so and gives the form", "signup=1" in log[-1][0] and "تم تسجيلك" not in log[-1][0])
saved, st, log = run(trip + ["كمل معايا", "أحمد علي", "15/3/2015"])
ok("under 18: stops, nothing saved", not saved and st["stopped"] and "18" in log[-1][0], log[-1])
saved, st, log = run(trip + ["كمل معايا", "أحمد علي", "15/3/1995", "966579542930", "12345"])
ok("non-Egyptian number twice: falls back to the form", "signup=1" in log[-1][0] and not saved, log[-1])
saved, st, log = run(trip + ["كمل معايا", "الاشتراك بكام؟"])
ok("question mid-way: answered, then the same step again (no «تمام 👌» under an answer, 30 Dec)", log[-1] == [brain.SAY_PRICE, brain.REG_ASK["name"][len(brain.OK):]], log[-1])
saved, st, log = run(trip + ["كمل معايا", "أحمد علي", "15/3/1995", "+20 101 234 5678"])
ok("phone with country code accepted", st["reg"]["stage"] == "consent" and brain.CONSENT_SHOWN in log[-1][-1], log[-1])
ok("times", [brain.depart_hour(x) for x in ["9 الصبح", "9 ونص الصبح", "5 العصر", "8", "12 الضهر", "17"]] == ["09:00", "09:00", "17:00", None, "12:00", "17:00"], [brain.depart_hour(x) for x in ["9 الصبح", "9 ونص الصبح", "5 العصر", "8", "12 الضهر", "17"]])
# engine: private answers are not kept in the saved conversation
import engine, memory
for m in full:
    r = engine.reply("wa", "p1", m, llm_factory=lambda h: None, register_fn=lambda p: "ok")
conv = memory.load("wa", "p1")
texts = [t for who, t in conv["history"] if who == "c"]
ok("name, birth date and phone are not stored in history", not any(x in " ".join(texts) for x in ["أحمد", "1995", "0101234"]), texts)
# "whichever" at the choice (owner, 2026-12-22: a real chat got the same question twice)
for word in ["اي حاجه", "أي حاجة", "اللي تشوفه", "براحتك", "مش فارقة", "الأسهل"]:
    saved, st, log = run(trip + [word])
    ok(f"no preference «{word}»: carries on in the chat, question not repeated", "اسمك" in log[-1][-1] and brain.CHOICE_Q not in log[-1] and len(log[-1]) == 1 and st["reg"]["stage"] == "name" and not saved, log[-1])
saved, st, log = run(trip + ["اي حاجه", "منى سعيد"])
ok("after «اي حاجه» the name is taken and birth is asked, in her wording", log[-1] == [brain.feminine(brain.REG_ASK["birth"])], log[-1])
saved, st, log = run(trip + ["هممم", "طيب"])
ok("second unclear answer at the choice: carries on in the chat", "اسمك" in log[-1][-1] and brain.CHOICE_Q not in log[-1], log[-1])
saved, st, log = run(trip + ["ايه الأسهل؟"])
ok("a question at the choice is not taken as an answer", st["reg"]["stage"] == "choice", log[-1])

# Who Hadi is talking to (owner, 2026-12-22)
def runn(msgs, name=None):
    st, log = brain.new_state(), []
    for m in msgs:
        out, st = brain.handle(m, st, "wa", None, lambda p: "ok", name=name)
        log.append(out)
    return st, log
st, log = runn(["السلام عليكم"])
ok("unknown: wording unchanged", log[-1][0] == brain.INTRO and brain.ASK["role"] in log[-1], log[-1])
st, log = runn(["انا عايزة اسجل"])
ok("says «عايزة»: feminine from that reply on", st["gender"] == "f" and "بيكي" in log[-1][0] and "سجّلي" in "\n".join(log[-1]), log[-1])
st, log = runn(["معنديش عربية", "من المعادي للشروق", "9 الصبح"], name="Mira 🌻")
ok("name hint «Mira»: feminine questions", st["gender"] == "f" and "تحبي تكمّلي" in log[-1][-1] and "بتخرجي" in log[1][-1] and "بترجعي" in log[1][-1], log)
st, log = runn(["انا عايز اسجل"], name="Mira")
ok("their own words beat the name", st["gender"] == "m" and "بيكي" not in "\n".join(log[-1]), log[-1])
st, log = runn(["السلام عليكم"], name="Project Managment")
ok("unclear name: stays unknown", not st.get("gender") and log[-1][0] == brain.INTRO, log[-1])
st, log = runn(["مراتي رايحة الشغل كل يوم"])
ok("talking about someone else is not their own gender", not st.get("gender"), st.get("gender"))
st, log = runn(["محتاجه مشوار", "من المعادي للشروق", "9 الصبح", "كمل معايا", "منى سعيد", "15/3/1995"])
ok("gender already shown: «ذكر ولا أنثى؟» is not asked, phone is next", log[-1] == [brain.REG_ASK["phone"]] and st["reg"]["gender"] == "female", log[-1])
st, log = runn(["معنديش عربية", "من المعادي للشروق", "9 الصبح", "كمل معايا", "منى سعيد", "15/3/1995"], name="Mona")
ok("a clear name is enough: «ذكر ولا أنثى؟» is not asked", log[-1] == [brain.REG_ASK["phone"]] and st["reg"]["gender"] == "female", log[-1])
trip_m = ["معنديش عربية", "من المعادي للشروق", "9 الصبح", "كمل معايا"]
FEM_LEFT = ("معاكي", "تابعينا", "شاركي", "بيكي", "سجّلي")
st, log = runn(trip_m + ["احمد سمير", "١٥-٣-١٩٩٠", "ذكر", "01012345678", "موافقه"])  # invented details; the order of answers is what matters
end = "\n".join(log[-1])
ok("a man who writes «موافقه» stays a man", st["gender"] == "m" and "معاك أندرويد" in end and not any(w in end for w in FEM_LEFT), log[-1])
ok("confirmed by his first name", "تم تسجيلك يا احمد ✅" in end, log[-1])
st, log = runn(trip_m + ["احمد سمير", "15/3/1990", "01012345678", "موافقه", "طيب والعربيه رايحه فين", "انا محتاجه اعرف"])
ok("nothing after the registration turns him into a woman", st["gender"] == "m", st)
st, log = runn(trip_m + ["منى سعيد", "15/3/1995", "01012345678", "موافق"])
ok("a woman who writes «موافق» stays a woman", st["gender"] == "f" and "معاكي" in "\n".join(log[-1]) and "يا منى" in log[-1][0], log[-1])
st, log = runn(["السلام عليكم", "العربيه رايحه فين"], name="Ahmed Samir")
ok("a word about the road does not overrule a clear name", st["gender"] == "m", st["gender"])
st, log = runn(["عايزه اسجل"], name="Ahmed Samir")
ok("a woman on her husband's phone is heard", st["gender"] == "f", st["gender"])
st, log = runn(["العربيه رايحه فين", "معنديش عربية", "من المعادي للشروق", "9 الصبح", "كمل معايا", "احمد سمير", "15/3/1990"])
ok("words and typed name disagree: the question is asked, never guessed", log[-1] == [brain.REG_ASK["gender"]], log[-1])
ok("no first name for unclear or compound names", [brain.first_name(x) for x in ("عبد الرحمن محمد", "نور علي", "Ahmed", None)] == [""] * 4)
for x in [brain.INTRO, *brain.ASK.values(), brain.CHOICE_Q, *brain.REG_ASK.values(), brain.FOLLOW, brain.SAY_LAUNCH]:
    y = brain.feminine(x)
    ok("feminine wording is stable when applied twice", brain.feminine(y) == y and "ييي" not in y and "يي " not in y, y)
ok("links are never changed by the feminine wording", "https://rounds-eg.com/?signup=1&src=hadi_wa" in brain.feminine(brain.link_line("wa")))
ok("feminine lines never use the banned words", not any(brain.BAD.search(brain.fold(brain.feminine(x))) for x in [brain.INTRO, *brain.ASK.values(), brain.CHOICE_Q, brain.FOLLOW]))

# Owner, 2026-12-24, on a real chat: the ad button got the link alone, «ليه مش بيخيّره يسجّل معاه؟»
AD = "أهلاً، شفت فيديو راوندز وعايز أسجّل مشواري"
says = lambda **k: (lambda t, st: {"handoff": False, "says_registered": False, "step": "talk", "reply": "تمام.", **k})
def adrun(msgs, llm):
    st, log, saved = brain.new_state(), [], []
    for m in msgs:
        out, st = brain.handle(m, st, "wa", llm, lambda p: saved.append(p) or "ok")
        log.append(out)
    return st, log, saved
st, log, _ = adrun([AD], says())
ok("the ad button: the link and the offer to sign up here, in one message", len(log[0]) == 2 and "signup=1&src=hadi_wa" in log[0][1] and log[0][1].endswith(brain.OFFER_START + ". " + brain.ASK["role"]) and st["form_sent"], log[0])
for yes in ["اه", "سجلني", "هنا", "نبدأ", "ياريت", "معاك"]:
    st, log, _ = adrun([AD, yes], says())
    ok(f"«{yes}»: signs up here, the first question in other words", log[1] == [brain.AGAIN["role"]] and not st.get("link_at"), log[1])
st, log, saved = adrun([AD, "اه", "معنديش عربية", "من المعادي للشروق", "9 الصبح", "أحمد علي", "15/3/1995", "01012345678", "موافق"], None)
ok("then all the way to a saved registration, never asked «chat or link?» again", len(saved) == 1 and not any(brain.CHOICE_Q in x for l in log for x in l) and "تم تسجيلك" in log[-1][0], (saved, log[-1]))
st, log, _ = adrun([AD, "تمام"], says(step="just_reply", reply="بالتوفيق 👌"))
ok("«تمام» after the link is left for Claude to read", log[1] == ["بالتوفيق 👌"], log[1])
st, log, _ = adrun([AD, "هسجل من اللينك", "اه"], says(step="just_reply", reply="تمام 👌"))
ok("chose the link: a later «اه» does not start a sign-up", log[2] == ["تمام 👌"], log[2])
st, log, _ = adrun([AD, "من الشروق للمعادي 8 الصبح"], says(step="register_here", **{"from": "الشروق", "to": "المعادي", "time": "8 الصبح"}))
ok("gives the trip instead: signed up here, only what is missing is asked", log[1] == [brain.AGAIN["role"]], log[1])
st, log, _ = adrun(["ابعتلي اللينك"], says(step="send_link", reply="اتفضل."))
ok("asked for the link itself: the link alone", brain.OFFER_START not in log[0][-1] and "signup=1" in log[0][-1], log[0])
st, log, _ = adrun(["عايز اسجل"], says(step="send_link", reply="أكيد."))
ok("wants to sign up, in their own words: both ways", log[0][-1].endswith(brain.ASK["role"]) and brain.OFFER_START in log[0][-1], log[0])
ok("the offer reads the same to a man and a woman", brain.feminine(brain.OFFER_HERE) == brain.OFFER_HERE)

# Both times (owner, 2026-12-24): the words are kept for times.py, and the way back is asked for once, after saving
both = ["معنديش عربية", "من المعادي للشروق", "بخرج 9 الصبح وبرجع 5", "كمل معايا", "أحمد علي", "15/3/1995", "ذكر", "01012345678", "موافق"]
saved, st, log = run(both)
ok("both times in one answer: kept with the new code, not asked again", st.get("times_out") == [saved[0]["ref_code"], "بخرج 9 الصبح وبرجع 5"] and brain.ASK_BACK not in log[-1] and not st.get("back_ref"), (st, log[-1]))
def lines(): return [json.loads(x) for x in open(memory.DATA / "campaign.jsonl", encoding="utf-8")]
import json
got = {}
def keep(p): got.update(p); return "ok"
T0 = 1_800_000_000
for i, m in enumerate(full + ["موافق"]): r = engine.reply("wa", "bk1", m, llm_factory=lambda h: None, register_fn=keep, now=T0 + i * 20)
ok("only the way out was said: saved, then asked for the way back", r["replies"][-1] == brain.ASK_BACK and lines()[-1]["ref"] == got["ref_code"] and lines()[-1]["text"] == "9 الصبح", r["replies"])
r = engine.reply("wa", "bk1", "5 العصر", llm_factory=lambda h: None, register_fn=keep, now=T0 + 300)
ok("the way back is kept under the same code, with a short answer", r["replies"] == [engine.CAMP_NOTED] and lines()[-1] | {"ts": 0} == {"ts": 0, "ref": got["ref_code"], "text": "5 العصر"}, (r["replies"], lines()[-1]))
n = len(lines()); engine.reply("wa", "bk1", "5 العصر برضه", llm_factory=lambda h: None, register_fn=keep, now=T0 + 400)
ok("asked and answered once only", len(lines()) == n)

# Owner, 2026-12-24, on a real chat: «رحاب» was asked «ذكر ولا أنثى؟» twice, then for the number she writes from. «مش عاوزين غباوة»
def own(msgs, channel="wa", phone="01012345678"):
    st, log, saved = brain.new_state(), [], []
    for m in msgs:
        st["own_phone"] = phone
        out, st = brain.handle(m, st, channel, None, lambda p: saved.append(p) or "ok")
        log.append(out)
    return st, log, saved
start = trip + ["كمل معايا"]
st, log, saved = own(start + ["رحاب سعيد", "22/04/1980"])
last = log[-1][-1]
ok("clear name on WhatsApp: name, birth date, then the last step", st["reg"]["stage"] == "consent" and not any(brain.REG_ASK[k] in x for l in log for x in l for k in ("gender", "phone")), log[-2:])
ok("the last step says what was filled in, in her wording, and still asks for consent", "هسجّلك «أنثى» برقم الواتساب ده" in last and "اكتبيلي الصح" in last and brain.feminine(brain.CONSENT_SHOWN) in last and "privacy" in last and "terms" in last, last)
ok("neither her name nor her number is in that line", "رحاب" not in last and "0101" not in last, last)
ok("nothing is saved before consent", not saved)
st, log, saved = own(start + ["رحاب سعيد", "22/04/1980", "موافقة"])
ok("saved with both", len(saved) == 1 and saved[0]["gender"] == "female" and saved[0]["phone"] == "01012345678", saved)
for word in ["لا ذكر", "ذكر", "انا راجل"]:
    st, log, saved = own(start + ["رحاب سعيد", "22/04/1980", word, "موافق"])
    ok(f"«{word}» at the last step puts it right, it is not a refusal", len(saved) == 1 and saved[0]["gender"] == "male" and "صلّحتها" in log[-2][0] and "«أنثى»" not in log[-2][1], (log[-2], saved))
st, log, saved = own(start + ["رحاب سعيد", "22/04/1980", "01112345678", "موافقة"])
ok("another number written at the last step is the one saved", saved and saved[0]["phone"] == "01112345678" and "الواتساب ده" not in log[-2][1], (log[-2], saved))
st, log, saved = own(start + ["رحاب سعيد", "22/04/1980", "لا رقم تاني", "01112345678", "موافقة"])
ok("«another number»: asked for it, then saved with it", log[-3] == [brain.REG_ASK["phone"]] and saved and saved[0]["phone"] == "01112345678", (log[-3:], saved))
# Owner, 2026-12-27, on a real chat: «هسجّلك «ذكر»» was said to a woman; her «لا» was about that word, and Hadi dropped the registration.
him = start + ["محمد سعيد", "22/04/1980"]  # the name says a man; the person writing is a woman
st, log, saved = own(him + ["لا"])
ok("a bare «لا» at the last step is asked about, not taken as a refusal", not saved and st["reg"] and "«ذكر» غلط" in log[-1][0] and "مش هسجّلك" not in log[-1][0], log[-1])
for word in ["انثى", "ايوه", "اه غلط", "انا بنت", "أنا ست", "لا انا بنت مش ولد"]:
    st, log, saved = own(him + ["لا", word, "موافقة"])
    ok(f"then «{word}»: put right, and saved as a woman", len(saved) == 1 and saved[0]["gender"] == "female" and "صلّحتها" in log[-2][0] and "«ذكر»" not in log[-2][1] and "اكتبي" in log[-2][1], (log[-2], saved))
for word in ["مش ذكر", "لا مش ذكر", "لا انا ست", "انا مش راجل", "لا انا بنت مش ولد", "انسة", "النوع غلط انا انثى"]:
    st, log, saved = own(him + [word, "موافقة"])
    ok(f"«{word}» straight away: put right", len(saved) == 1 and saved[0]["gender"] == "female" and "صلّحتها" in log[-2][0], (log[-2], saved))
for words in (["لا", "لا"], ["لا", "مش موافقة"], ["مش موافق"], ["لا شكرا"], ["لا مش عايز"], ["لا مش موافقة"]):
    st, log, saved = own(him + words)
    ok(f"{words}: a refusal, nothing saved", not saved and st["reg"] is None and "مش هسجّلك" in log[-1][0], log[-1])
st, log, saved = own(him + ["لا", "موافق"])
ok("«لا», then a clear «موافق»: saved as it was", len(saved) == 1 and saved[0]["gender"] == "male", saved)
st, log, saved = own(him + ["لا", "ايوه"])
ok("«ايوه» to that question never counts as consent", not saved and st["reg"]["stage"] == "consent", (saved, st["reg"]))
st, log, saved = own(start + ["نور سعيد", "22/04/1980", "انثى", "لا"])
ok("only the number was ours: the question is about the number", "الرقم غلط" in log[-1][0] and not saved, log[-1])
st, log, saved = own(start + ["نور سعيد", "22/04/1980", "انثى", "لا", "ايوه", "01112345678", "موافقة"])
ok("and the right number is taken", saved and saved[0]["phone"] == "01112345678", (log[-3:], saved))
st, log, saved = own(start + ["نور سعيد", "22/04/1980", "انثى", "01012345678", "لا"], phone=None)
ok("nothing filled in by us: «لا» is a refusal", not saved and st["reg"] is None, log[-1])


def fixing(words, fix, after="موافقة"):  # Claude read the correction out of a sentence
    st, log, saved = brain.new_state(), [], []
    for m in him + [words] + ([after] if after else []):
        st["own_phone"] = "01012345678"
        llm = (lambda t, s: {"reply": "معلش، هصلّحها.", "handoff": False, "step": "talk", "says_registered": False, "fix": fix}) if m == words else None
        out, st = brain.handle(m, st, "wa", llm, lambda p: saved.append(p) or "ok")
        log.append(out)
    return st, log, saved
st, log, saved = fixing("لا انا سميه مش محمد", {"name": "سمية سعيد", "gender": None})
ok("«لا انا سميه»: her name, and the gender that came from the wrong name", len(saved) == 1 and saved[0]["name"] == "سمية سعيد" and saved[0]["gender"] == "female" and "صلّحتها" in log[-2][0], (log[-2], saved))
# QA 28 Dec 2026: we wrote «ذكر», he answered «ذكر», and was told «صلّحتها» with the whole step again
saved, st, log = run(trip + ["كمل معايا", "أحمد علي", "15/3/1995", "01012345678", "ذكر", "موافق"])
ok("he says back what is already written: agreed, nothing was «put right»", "صلّحتها" not in " ".join(log[-2]) and "موافق" in log[-2][-1] and len(log[-2]) == 1 and len(saved) == 1 and saved[0]["gender"] == "male", (log[-2], saved))
st, log, saved = fixing("لا التاريخ غلط ده 5/10/2000", {"birth": "5/10/2000"})
ok("a wrong birth date is put right", saved and saved[0]["birth_date"] == "2000-10-05", (log[-2], saved))
st, log, saved = fixing("لا في حاجة مش مظبوطة", {}, after=None)
ok("something is wrong but not what: Claude's reply goes out, the registration stays open, nothing is saved", not saved and st["reg"]["stage"] == "consent", log[-1])
st, log, saved = fixing("معلش التاريخ 5/10/2015", {"birth": "5/10/2015"}, after=None)
ok("a corrected date under 18 stops there", not saved and st["stopped"], log[-1])
for said, name in [("سميّة محمد", "سمية محمد"), ("م/ سمية", "م سمية"), ("انا اسمي سمية احمد", "سمية احمد"), ("مدام سمية", "مدام سمية")]:
    ok(f"«{said}» is a name, and a woman's", brain.read_name(said) == name and brain.name_gender(name) == "f", (brain.read_name(said), brain.name_gender(name)))
st, log, saved = own(start + ["نور سعيد", "22/04/1980"])
ok("a name both carry is still asked", log[-1] == [brain.REG_ASK["gender"]], log[-1])
st, log, saved = own(start + ["رحاب سعيد", "22/04/1980"], phone=None)
ok("no number shown: the number is asked, nothing else", log[-1] == [brain.REG_ASK["phone"]], log[-1])
st, log, saved = own(start + ["رحاب سعيد", "22/04/1980"], channel="fb")
ok("outside WhatsApp the number is asked", log[-1] == [brain.REG_ASK["phone"]], log[-1])
st, log, saved = own(["انا عايزه مشوار"] + trip + ["كمل معايا", "سعيد حسن", "22/04/1980"])
ok("her words and the name disagree: asked, never guessed", log[-1] == [brain.REG_ASK["gender"]], log[-1])
ok("a title before the name is skipped", [brain.name_gender(x) for x in ("د احمد علي", "Eng. Mona Ali", "د", "دكتور")] == ["m", "f", None, None])
ok("no name is on both lists", not brain.FEM_NAMES & brain.MASC_NAMES, brain.FEM_NAMES & brain.MASC_NAMES)
ok("the new line is stable in the feminine", brain.feminine(last) == last)
for said in ["لا مفيش مواعيد منتظمة", "مش ثابتة", "مواعيدي مختلفة كل يوم", "حسب الشيفت"]:
    st, log, saved = brain.new_state(), [], []
    for m in ["معنديش عربية", "من المعادي للشروق", said, "كمل معايا", "رحاب سعيد", "22/04/1980", "موافقة"]:
        st["own_phone"] = "01012345678"
        out, st = brain.handle(m, st, "wa", says(time="متغيّر") if m == said else None, lambda p: saved.append(p) or "ok")
        log.append(out)
    ok(f"«{said}»: not asked when she comes back", len(saved) == 1 and not any("بترجع" in x for x in log[-1]), log[-1])
ok("a leave time alone: the way back is still asked", not brain.no_fixed_times("8 الصبح") and not brain.no_fixed_times("حسب اليوم بس غالبا 8"))

# The consent kept with each registration names the version of the policy the person was shown (24 Dec: Hadi still wrote an older one).
site = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
if os.path.isdir(site):
    MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
    # Each page carries its own «آخر تحديث» (30 Dec 2026: the privacy page changed and the terms did not). The version kept with a consent
    # is the newer of the two dates, and the same one the website form keeps (site/main.js).
    pages = [open(os.path.join(site, x, "index.html"), encoding="utf-8").read() for x in ("privacy", "terms")]
    dates = [re.search(r"آخر تحديث: (\d{1,2}) (\S+) (\d{4})", x) for x in pages]
    shown = [f"{m.group(3)}-{MONTHS.index(m.group(2)) + 1:02d}-{int(m.group(1)):02d}" for m in dates if m and m.group(2) in MONTHS]
    ok("the policy version kept with a consent is the published one", len(shown) == 2 and brain.POLICY_VERSION == max(shown) and f"POLICY_VERSION = '{brain.POLICY_VERSION}'" in open(os.path.join(site, "main.js"), encoding="utf-8").read(), (brain.POLICY_VERSION, shown))
# 27 Dec 2026, the same real chat: the WhatsApp name was a woman's and the name typed a man's. Hadi wrote «ذكر» on his own.
def from_profile(profile, msgs):
    st, log, saved = brain.new_state(), [], []
    for m in msgs:
        st["own_phone"] = "01012345678"
        out, st = brain.handle(m, st, "wa", None, lambda p: saved.append(p) or "ok", name=profile)
        log.append(out)
    return st, log, saved
st, log, saved = from_profile("Sumaya", him)
ok("the profile name and the typed name disagree: asked", log[-1] == [brain.REG_ASK["gender"]], log[-1])
st, log, saved = from_profile("Sumaya", him + ["انثى", "موافقة"])
ok("and her answer is what is saved", saved and saved[0]["gender"] == "female", saved)
st, log, saved = from_profile("Mohamed Ali", him)
ok("they agree: not asked", st["reg"]["stage"] == "consent", log[-1])
st, log, saved = from_profile("🌸", him)
ok("a profile name that says nothing changes nothing", st["reg"]["stage"] == "consent", log[-1])
print("FAILS", fails)
