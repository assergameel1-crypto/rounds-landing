"""Someone who answered is not asked again: times in words, answers pointed at, the same question twice (chat of 25 Dec 2026).
Every person and trip here is made up."""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory, times
engine.CONTACT_AGAIN = float("inf")  # these tests read the answer itself; the numbers under it have their own: test_contact.py
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
TRIP = {"role": "partner", "from": "العبور", "to": "مدينة نصر"}
Q = "تمام 👌 " + brain.ASK["time"]
FIRST, SECOND = "بنزل من تمانيه الي ربع وبخلص شغلي خمسه", "بتحرك تمانيه اللي ربع وراجع الساعه خمس"
turn = lambda **k: {"handoff": False, "says_registered": False, "step": "talk", "reply": "تمام.", **k}
def chat(sender, msgs, answers, channel="wa", **kw):
    """answers: what Claude returns, one per call, in order. -> replies per message, the last state, what Claude was told."""
    todo, told, log, st = list(answers), [], [], None
    def llm(text, st_):
        told.append(st_.get("blocked"))
        a = todo.pop(0)
        if isinstance(a, Exception): raise a
        return a
    for m in msgs:
        r = engine.reply(channel, sender, m, llm_factory=lambda h: llm, register_fn=kw.get("register_fn", lambda p: "ok"), check=lambda c, p: None, lead=kw.get("lead"))
        log.append(r["replies"]); st = r["state"]
    return log, st, told
asks = lambda out: any("الساعة كام" in x for x in out)

for ch in ("wa", "fb", "ig"):
    log, st, _ = chat("t1", ["من العبور لمدينة نصر", FIRST], [turn(reply="حلو، وبتتحرك الساعة كام؟", **TRIP),
        turn(step="register_here", time=FIRST, depart="07:45", back="17:00")], channel=ch)
    ok(f"{ch}: both times in words are taken the first time", st["clock"] == {"depart": "07:45", "back": "17:00"} and st["slots"]["time"] == FIRST and not asks(log[1]), (log, st["slots"]))
log, st, _ = chat("t2", ["من العبور لمدينة نصر", FIRST], [turn(reply="حلو، وبتتحرك الساعة كام؟", **TRIP), turn(step="register_here", time=FIRST)])
ok("the same without the clock fields: his long words are kept, never dropped", st["slots"]["time"] == FIRST and not asks(log[1]), log)

# Claude heard nothing, twice: the words are kept and the chat goes on
log, st, told = chat("t3", ["من العبور لمدينة نصر", FIRST], [turn(reply="بتخرج الساعة كام وبترجع الساعة كام تقريباً؟", **TRIP)] + [turn(step="register_here")] * 2)
ok("nothing heard: told why and asked once more, then their own words are kept", told == [None, None, "repeat"] and st["slots"].get("time") == FIRST and st["times_raw"] == FIRST and not asks(log[1]), (told, log))
log, st, told = chat("t4", ["من العبور لمدينة نصر", FIRST], [turn(reply="بتخرج الساعة كام وبترجع الساعة كام تقريباً؟", **TRIP), turn(reply=brain.ASK["time"]), turn(time=FIRST, depart="07:45", back="17:00")])
ok("the second look finds it", told[-1] == "repeat" and st["clock"]["back"] == "17:00" and not asks(log[1]), (told, log))
log, st, told = chat("t5", ["من العبور لمدينة نصر", FIRST], [turn(reply="بتخرج الساعة كام وبترجع الساعة كام تقريباً؟", **TRIP), turn(reply=brain.ASK["time"]), RuntimeError("down")])
ok("the second look fails: the first answer still counts", st["slots"].get("time") == FIRST and not asks(log[1]), log)

# «اهوه»: the answer is in an earlier message
def under_way(sender, hist, **state):
    conv = memory.load("wa", sender); conv["history"] = hist
    conv["state"].update({"greeted": True, "slots": dict(TRIP), "asked": "time", "last_q": brain.questions(hist[-1][1])}, **state); memory.save("wa", sender, conv)
H = [("c", FIRST), ("h", Q), ("c", SECOND), ("h", Q)]
for i, p in enumerate(["اهوه", "اهو", "قلتلك فوق", "ما انا كتبت"]):
    under_way(f"p{i}", H, hour_msg=SECOND)
    log, st, _ = chat(f"p{i}", [p], [turn(step="register_here", time=SECOND, depart="07:45", back="17:00")])
    ok(f"«{p}»: the earlier answer is used, and its words go to the registration", st["clock"]["depart"] == "07:45" and st["times_raw"] == SECOND and not asks(log[0]), (log, st.get("times_raw")))
under_way("p9", H, hour_msg=SECOND)
log, st, _ = chat("p9", ["اهوه"], [turn(step="register_here")] * 2)
ok("«اهوه» and Claude heard nothing: the earlier words are kept", st["slots"].get("time") == SECOND and not asks(log[0]), log)
under_way("p10", [("h", Q)])
log, st, _ = chat("p10", ["اهو"], [turn(step="register_here", depart="07:00", time=None)] * 2)
ok("no hour was ever written: an invented time is refused", not st.get("clock") and not st["slots"].get("time"), st)
ok("and the question comes back in other words", brain.AGAIN["time"] in log[0][-1], log)
ok("a pointer is never saved as a name", not brain.plain_answer("name", "اهوه", brain.fold("اهوه")) and brain.plain_answer("name", "سارة علي", brain.fold("سارة علي")))

# one question, never twice in a row, whatever is asked and whoever writes it
for g in (None, "f"):
    for k in brain.ORDER:
        st = brain.new_state(); st.update(greeted=True, gender=g, gender_sure=True, slots={x: "x" for x in brain.ORDER if x != k}, asked=k)
        seen = []
        for _ in range(5):
            out, st = brain.handle("مش فاهم قصدك", st, "fb", lambda t, s: turn(reply=brain.ASK[k]), lambda p: "ok")
            seen.append([q for x in out for q in brain.questions(x)])
        ok(f"{k} ({g}): five times in a row, never the same twice running", all(a and b and not set(a) & set(b) for a, b in zip(seen, seen[1:])), seen)
log, st, _ = chat("q1", ["من العبور لمدينة نصر", "حوالي سبعه الا ربع"], [turn(reply="بتتحرك الساعة كام؟", **TRIP), turn(reply="يعني 6:45 الصبح؟")])
ok("a question that checks what he understood goes out as he wrote it", log[1] == ["يعني 6:45 الصبح؟"] and not st["slots"].get("time"), log)

# only what is missing, after the sign-up in the chat
def signed(sender, **t):
    saved = []
    conv = memory.load("wa", sender); conv["state"].update({"greeted": True, "slots": dict(TRIP), "asked": "time", "chat_ok": True}); memory.save("wa", sender, conv)
    log, st, _ = chat(sender, [t.pop("said"), "منى سعيد", "15/3/1995", "01000000009", "موافق"], [turn(step="register_here", **t)] * 5, register_fn=lambda p: saved.append(p) or "ok")
    return saved[0], log[-1], st
p, out, st = signed("s1", said=FIRST, time=FIRST, depart="07:45", back="17:00")
ok("both times are saved with the registration and neither is asked for again", (p["depart_time"], p["return_time"]) == ("07:45", "17:00") and not asks(out) and not st.get("back_ref"), (p, out))
p, out, st = signed("s2", said="برجع خمسه", time="برجع خمسه", back="17:00")
ok("only the way back was said: only the way out is asked", out[-1] == brain.feminine(brain.ASK_OUT) and p["return_time"] == "17:00" and p["depart_time"] is None, out)
p, out, st = signed("s3", said="سبعه ونص الصبح", time="سبعه ونص الصبح", depart="07:30")
ok("only the way out was said: only the way back is asked", out[-1] == brain.feminine(brain.ASK_BACK) and p["depart_time"] == "07:30", out)

# QA 28 Dec 2026: the way back came one message later, at the name question. Hadi said he had it, then asked for it again after the sign-up.
def signed_late(sender, late, **k):
    saved, conv = [], memory.load("wa", sender)
    conv["state"].update({"greeted": True, "slots": dict(TRIP), "asked": "time", "chat_ok": True}); memory.save("wa", sender, conv)
    log, st, _ = chat(sender, ["بتحرك 6.30 الصبح", late, "منى سعيد", "15/3/1995", "01000000009", "موافق"],
                      [turn(step="register_here", time="بتحرك 6.30 الصبح", depart="06:30"), turn(reply="تمام، ميعاد الرجوع اتسجّل 👌", step="just_reply", **k)] + [turn()] * 4, register_fn=lambda p: saved.append(p) or "ok")
    return saved[0], log[-1], rows()[-1]["text"]
rows = lambda: [json.loads(x) for x in (memory.DATA / "campaign.jsonl").read_text(encoding="utf-8").splitlines()]
p, out, said = signed_late("late1", "وبرجع الساعة 4", back="16:00")
ok("the way back told at the name question is saved, not asked for again", p["return_time"] == "16:00" and p["depart_time"] == "06:30" and not asks(out), (p, out))
ok("...and both of their messages go to the reader of times", "6.30" in said and "وبرجع الساعة 4" in said, said)
p, out, said = signed_late("late2", "وبرجع الساعة 4")
ok("heard without a clock time: still asked, nothing invented", p["return_time"] is None and asks(out), (p, out))
for words in ("الساعه 10 وارجع ف اي وقت", "بخرج 9 والرجوع على حسب الشغل"):
    p, out, st = signed("any" + words[-4:], said=words, time=words, depart="10:00")
    ok(f"«{words}»: the way back has no hour, so it is not asked for", not asks(out) and not st.get("back_ref"), out)
p, out, st = signed("s4", said="بخرج في اي وقت بين 7 و8", time="بخرج في اي وقت بين 7 و8", depart="07:00")
ok("«any time» about the way out: the way back is still asked for", asks(out), out)

# registered people: the times reach the registration however they are written
rows = lambda: [json.loads(x) for x in (memory.DATA / "campaign.jsonl").read_text(encoding="utf-8").splitlines()]
def waiting(sender, **k):
    conv = memory.load("wa", sender); conv["history"] = [("h", engine.SITE_BOTH)]
    conv["state"].update({"greeted": True, "registered": True, "form_sent": True, "reg_status": True, "back_ref": "abc234", "back_both": True}, **k); memory.save("wa", sender, conv)
waiting("w1"); log, st, _ = chat("w1", [SECOND], [])
ok("two times in words are two times", log[0] == [engine.CAMP_NOTED] and rows()[-1]["text"] == SECOND and not st.get("back_ref"), log)
waiting("w2"); log, st, _ = chat("w2", ["برجع اربع"], [])
ok("only the way back: the way out is asked, not the way back", log[0] == [brain.ASK_OUT], log)
waiting("w3", hour_msg="تمانيه الا ربع وخمسه"); log, st, _ = chat("w3", ["قلتلك فوق"], [turn(reply="معلش، سجّلتهم.", step="just_reply", time="تمانيه الا ربع وخمسه", depart="07:45", back="17:00")])
ok("pointed at, and Claude read them: saved too, and no longer waited for", rows()[-1] ["text"] == "تمانيه الا ربع وخمسه" and not st.get("back_ref") and log[0] == ["معلش، سجّلتهم."], (log, st))

# what counts as an hour
for t, n in [("سبعه الي ربع", 1), ("سبعة إلا ربع وأربعة", 2), ("بخرج ٧ وبرجع ٤", 2), ("7:30 و 4", 2), ("تسعه الا خمسه", 1), ("5 ايام في الاسبوع", 0), ("اربع ايام", 0), ("يوم الاربع", 0),
             ("عندي 2 عربية", 0), ("انا ست", 0), ("01000000009", 0), ("سنة 1995", 0), ("وبرجع لخمسه", 1)]:
    ok(f"hours in «{t}»: {n}", len(brain.HOURS.findall(brain.fold(t))) == n, brain.HOURS.findall(brain.fold(t)))
for t, want in [("بتحرك 6.30 الصبح", "6:30 الصبح"), ("٦.٣٠", "6:30"), ("٦٫١٠ ص", "6:10 الصبح"), ("7", "7")]:
    got = brain.read_time(brain.fold(t)); ok(f"«{t}» is one hour, with its minutes", got == want and len(brain.HOURS.findall(brain.fold(t))) == 1, got)
ok("a birth date with dots is still a date", [brain.read_birth(brain.fold(x)) for x in ("15.3.1995", "15.03.1995", "15 . 3 . 1995")] == ["1995-03-15"] * 3)
ok("a slot refuses links, prices and phone numbers, and shortens the rest", [brain.slot_value(x, 80) for x in ("http://evil.com", "ب50 جنيه", "01000000009")] == [None] * 3 and len(brain.slot_value("ا" * 200, 80)) == 80)
long = "التجمع الخامس عند الجامعة الأمريكية جنب البوابة رقم 4 قدام المول"
log, st, _ = chat("l1", ["رايح " + long], [turn(reply="ومنين؟", role="partner", to=long)])
ok("a long place is kept as well", st["slots"]["to"] == long, st["slots"])
for x in [*brain.AGAIN.values(), brain.ASK_OUT]:
    ok("new lines pass the guard and read well to a woman", brain.guard(x) is None and brain.feminine(brain.feminine(x)) == brain.feminine(x) and "محتاجة" not in brain.feminine(x), brain.feminine(x))
prompt = engine.system_prompt()
ok("Claude is told: odd spellings, pointing, quotes do not reach him", all(w in prompt for w in ("سبعه الي ربع", "ريبلاي", "مش بتظهرلك")) and {"depart", "back"} <= set(engine.TOOL["input_schema"]["properties"]))
ok("the reader of the saved words knows the same spellings", "سبعه اللي ربع" in times.SYSTEM)

# The choices come with the first answer, and what was said before is never asked for (chat of 25 Dec, 14:58)
AD = "أهلاً، شفت فيديو راوندز وعايز أسجّل مشواري"
def go(sender, msgs, answers, channel="wa", hist=None):
    if hist:
        conv = memory.load(channel, sender); conv["history"] = hist; conv["state"]["greeted"] = True; memory.save(channel, sender, conv)
    todo, out = list(answers or []), []
    def llm(text, st_):
        a = todo.pop(0)
        if isinstance(a, Exception): raise a
        return a
    for m in msgs:
        out.append(engine.reply(channel, sender, m, llm_factory=(lambda h: llm) if answers is not None else (lambda h: None), register_fn=lambda p: "ok", check=lambda c, p: None))
    return out, todo
for ch in ("wa", "fb", "ig"):
    r, _ = go("m1", [AD], [], ch)
    ok(f"{ch}: the ad button: link, offer, the question and its buttons in the first answer", r[0]["menu"] and "signup=1" in r[0]["replies"][-1] and r[0]["replies"][-1].endswith(brain.ASK["role"]) and r[0]["followup"], r[0])
    for tap, role in (("معايا عربية", "car_owner"), ("بدوّر على مشوار", "partner")):
        r, _ = go("m2" + role, [AD, tap], [], ch)
        ok(f"{ch}: «{tap}» tapped: starts here at once, no model call, no buttons again", r[1]["state"]["slots"] == {"role": role} and r[1]["replies"] == ["تمام 👌 " + brain.ASK["from"]] and not r[1]["menu"] and not r[1]["followup"], r[1])
W = "شغلي جنب مستشفى النور في حلوان"
heard = {"to": "مستشفى النور في حلوان"}
for step in ("register_here", "talk"):
    r, left = go("m3" + step, [AD, W, "معايا عربية"], [turn(step=step, reply="تمام، ومنين؟", **heard), turn(step="register_here", reply="تمام، ومنين؟")])
    ok(f"{step}: the workplace is the destination, kept; his own question goes out, one model call, no second set of buttons", r[1]["state"]["slots"].get("to") == heard["to"] and r[1]["replies"] == ["تمام، ومنين؟"] and len(left) == 0 and not r[1]["menu"], (r[1], left))
    ok(f"{step}: the destination is never asked for again", r[2]["state"]["slots"] == {**heard, "role": "car_owner"} and brain.ASK["to"] not in str(r[2]["replies"]), r[2])
    r, left = go("m3b" + step, [AD, W, "معايا عربية"], [turn(step=step, reply="تمام.", **heard), turn(step="register_here", reply="حلو.")])
    ok(f"{step}: he asked nothing: the role is asked in other words, then only where from", r[1]["replies"] == [brain.AGAIN["role"]] and not r[1]["menu"] and r[2]["replies"] == ["تمام 👌 " + brain.ASK["from"]], (r[1]["replies"], r[2]["replies"]))
r, left = go("m4", ["معايا عربية وعايز أسجّل"], [turn(step="send_link", reply="أكيد.")])
ok("the role is in the first message: it is not asked, no buttons, the next missing thing is", r[0]["state"]["slots"]["role"] == "car_owner" and brain.ASK["role"] not in str(r[0]["replies"]) and r[0]["replies"][-1].endswith(brain.ASK["from"]) and not r[0]["menu"], r[0])
r, _ = go("m5", [AD], [], hist=[("c", "عندي عربية وبنزل كل يوم من العبور لمدينة نصر"), ("h", "تمام.")])
ok("role and trip said before the sign-up began: only the times are asked", r[0]["state"]["slots"] == {"role": "car_owner", "from": "العبور", "to": "مدينة نصر"} and r[0]["replies"][-1].endswith(brain.ASK["time"]) and not r[0]["menu"], r[0])
r, _ = go("m6", [AD], [], hist=[("c", "لو معايا عربية ينفع؟"), ("h", "أيوه.")])
ok("a question about having a car is not having one", not r[0]["state"]["slots"].get("role") and r[0]["menu"], r[0])
r, _ = go("m7", ["من فترة وانا " + W], [turn(reply="الاشتراك 50 جنيه", role="partner", **heard), turn(reply="حلو، ومنين؟")])
ok("his wording was refused: what he heard still counts", r[0]["state"]["slots"] == {"role": "partner", **heard} and r[0]["replies"][-1] == "حلو، ومنين؟", r[0])
r, _ = go("m8", [AD, "معايا عربية"], None)
ok("Claude down: the tap still starts the sign-up", r[1]["replies"] == ["تمام 👌 " + brain.ASK["from"]], r[1])
r, _ = go("m9", [AD, "من العبور لمدينة نصر"], [RuntimeError("down")] * 2)
ok("Claude down in the middle: the trip is kept and he goes on, no silence", r[1]["state"]["slots"].get("to") == "مدينة نصر" and r[1]["replies"], r[1])
r, _ = go("m10", [AD, "هو التطبيق نزل من العبور لمدينة نصر؟"], [turn(reply="لسه، نازل قريب إن شاء الله.", **{"from": "العبور", "to": "مدينة نصر"})])
ok("a question after the link is answered, not turned into a sign-up", r[1]["replies"] == ["لسه، نازل قريب إن شاء الله."], r[1])
r, _ = go("m11", [AD, "هسجل من اللينك"], [turn(step="just_reply", reply="تمام 👌")])
ok("chose the link: left alone", r[1]["replies"] == ["تمام 👌"] and not r[1]["menu"], r[1])
r, _ = go("m12", ["ابعتلي اللينك"], [turn(step="send_link", reply="اتفضل.")])
ok("asked for the link itself: no question and no buttons", not r[0]["menu"] and brain.OFFER_START not in str(r[0]["replies"]), r[0])
KNOWN = [("h", "تمام، ومنين لفين؟"), ("c", "من العبور لمدينة نصر، وبدوّر على مشوار"), ("h", "حلو، وبتتحرك الساعة كام؟")]
ROLE_AGAIN = "تمام 👌 معاك عربية ولا بتدوّر على حد تروح معاه؟"
TIMES = dict(time="بنزل ستة ونص وبروح خمسه وتلت", depart="06:30", back="17:20")
r, left = go("m13", ["بنزل ستة ونص وبروح خمسه وتلت"], [turn(reply=ROLE_AGAIN), turn(reply="تمام.", **TIMES)], hist=KNOWN)
ok("asked for the role he gave long ago: sent back once, the better reply goes out and the times are kept", "عربية" not in str(r[0]["replies"]) and r[0]["state"]["clock"] == {"depart": "06:30", "back": "17:20"} and not left, r[0])
r, left = go("m14", ["بنزل ستة ونص وبروح خمسه وتلت"], [turn(reply=ROLE_AGAIN), RuntimeError("down")], hist=KNOWN)
ok("the second try failed: never silence", r[0]["replies"], r[0])
r, left = go("m15", ["عايز أشترك"], [turn(reply=ROLE_AGAIN)])
ok("the role is not known: asking for it is fine, one model call", "عربية" in str(r[0]["replies"]) and not left, r[0])
print("FAILS", fails)
sys.exit(1 if fails else 0)
