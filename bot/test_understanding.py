"""Someone who answered is not asked again: times in words, answers pointed at, the same question twice (chat of 25 Dec 2026).
Every person and trip here is made up."""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory, times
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
ok("a slot refuses links, prices and phone numbers, and shortens the rest", [brain.slot_value(x, 80) for x in ("http://evil.com", "ب50 جنيه", "01000000009")] == [None] * 3 and len(brain.slot_value("ا" * 200, 80)) == 80)
long = "التجمع الخامس عند الجامعة الأمريكية جنب البوابة رقم 4 قدام المول"
log, st, _ = chat("l1", ["رايح " + long], [turn(reply="ومنين؟", role="partner", to=long)])
ok("a long place is kept as well", st["slots"]["to"] == long, st["slots"])
for x in [*brain.AGAIN.values(), brain.ASK_OUT]:
    ok("new lines pass the guard and read well to a woman", brain.guard(x) is None and brain.feminine(brain.feminine(x)) == brain.feminine(x) and "محتاجة" not in brain.feminine(x), brain.feminine(x))
prompt = engine.system_prompt()
ok("Claude is told: odd spellings, pointing, quotes do not reach him", all(w in prompt for w in ("سبعه الي ربع", "ريبلاي", "مش بتظهرلك")) and {"depart", "back"} <= set(engine.TOOL["input_schema"]["properties"]))
ok("the reader of the saved words knows the same spellings", "سبعه اللي ربع" in times.SYSTEM)
print("FAILS", fails)
sys.exit(1 if fails else 0)
