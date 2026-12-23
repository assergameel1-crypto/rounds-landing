import json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
def fake(answer):
    seen = []
    def factory(history):
        def turn(text, st): seen.append((text, list(history), dict(st["slots"]))); return answer(text, st) if callable(answer) else answer
        return turn
    return factory, seen

# the model writes the reply; code adds the next question only if the model asked none
f, seen = fake({"reply": "أهلاً بيك، منوّر.", "handoff": False})
r = engine.reply("wa", "a1", "ازيك يا هادي عامل ايه", llm_factory=f)
ok("model reply used + code asks next", r["replies"] == [brain.INTRO, "أهلاً بيك، منوّر.", brain.ASK["role"]], r["replies"])
f, _ = fake({"reply": "تمام يا فندم. مشوارك بيبدأ منين؟", "role": "car_owner", "handoff": False})
r = engine.reply("wa", "a1", "انا اللي بسوق كل يوم لوحدي", llm_factory=f)
ok("model fills role, asks itself, no double question", r["state"]["slots"]["role"] == "car_owner" and len(r["replies"]) == 1, r["replies"])
# memory: the next turn sees the earlier messages and what is known
f, seen = fake({"reply": "حلو. ورايح فين؟", "from": "الشروق", "handoff": False})
r = engine.reply("wa", "a1", "ساكن في الشروق والله", llm_factory=f)
ok("history reaches the model", any("بسوق" in t for _, t in seen[0][1]) and seen[0][2].get("role") == "car_owner", seen)
ok("conversation is separate per sender", engine.reply("wa", "b2", "هاي", llm_factory=fake(None)[0])["replies"][0] == brain.INTRO)
# all details known -> the code (not the model) sends the link
f, _ = fake({"reply": "تمام، ظبطنا.", "to": "المعادي", "time": "8 الصبح", "handoff": False})
r = engine.reply("wa", "a1", "المعادي وبنزل 8 الصبح", llm_factory=f)
ok("code closes with the link, then the follow-us line", r["state"]["form_sent"] and len(r["replies"]) == 2 and "signup=1&src=hadi_wa" in r["replies"][0] and r["replies"][1] == brain.FOLLOW, r["replies"])
r2 = engine.reply("wa", "intro1", "ازيك", llm_factory=fake({"reply": "أهلاً، أنا هادي من راوندز. معاك عربية؟", "handoff": False})[0])
ok("one introduction only", sum("هادي" in x for x in r2["replies"]) == 1, r2["replies"])
# guard on the model
for bad in ["الاشتراك 99 جنيه", "السواق هيكلمك", "ادخل على http://evil.com", "أول 100 بياخدوا 3 شهور ببلاش"]:
    f, _ = fake({"reply": bad, "handoff": False})
    r = engine.reply("wa", "g" + bad[:4], "سؤال غريب شوية عن الخدمة", llm_factory=f)
    ok("blocked model reply never sent: " + bad, bad not in r["replies"] and r["state"].get("blocked"), r["replies"])
f, _ = fake({"reply": "x", "from": "http://evil.com", "role": "admin", "handoff": False})
r = engine.reply("wa", "g9", "كلام", llm_factory=f)
ok("bad slot values from the model dropped", not r["state"]["slots"], r["state"]["slots"])
# hard rules never reach the model
f, seen = fake({"reply": "السعر 50", "handoff": False})
for m in ["بكام الاشتراك", "واحد بيهددني"]:
    engine.reply("wa", "h" + m[:3], m, llm_factory=f)
ok("price and safety never go to the model", not seen, seen)
# handoff event + lesson logged, without the sender
f, _ = fake({"reply": "مش متأكد", "handoff": True, "reason": "سؤال عن الشراكات"})
r = engine.reply("wa", "01012345678", "هل ينفع شركتنا تعمل شراكة معاكم؟", llm_factory=f)
ok("handoff event", r["events"] and r["events"][0]["type"] == "handoff" and r["events"][0]["note"] == "سؤال عن الشراكات", r["events"])
f, _ = fake({"reply": "مش عندي دلوقتي.", "handoff": False, "unknown": True})
r = engine.reply("wa", "unk1", "هل ينفع شركتنا تعمل شراكة معاكم؟", llm_factory=f)
ok("unknown question: answered, no handoff event", r["replies"] and not r["events"] and not r["state"]["handoff"] and "unknown" not in r["state"], r)
m = [x for x in memory.misses() if "شراكة" in x["text"]]
ok("miss logged", len(m) == 1 and "شراكة" in m[0]["text"], m)
ok("no sender id on disk in clear", "01012345678" not in "".join(p.read_text(encoding="utf-8") + p.name for p in Path(tmp.name).rglob("*") if p.is_file()))
# learning: only a person can approve, and the guard applies
try: memory.approve(m[0]["id"], "هنرد عليك بخصوص الشراكات.", "asser", interactive=False); ok("bot cannot approve", False)
except PermissionError: ok("bot cannot approve", True)
try: memory.approve(m[0]["id"], "الشراكة بـ 20 جنيه", "asser", interactive=True); ok("approved answer must pass the guard", False)
except ValueError: ok("approved answer must pass the guard", True)
memory.approve(m[0]["id"], "طلبات الشراكة بتتبعت على info@rounds-eg.com.", "asser", interactive=True)
ok("lesson joins the prompt and leaves the queue", "طلبات الشراكة" in engine.system_prompt() and not [x for x in memory.misses() if "شراكة" in x["text"]])
p = engine.system_prompt()
ok("prompt holds the 3 layers in order", 0 <= p.find("الطبقة 1") < p.find("الطبقة 2") < p.find("مراجعة صامتة"), "")
# retention
memory.RETENTION_DAYS = 30
r = engine.reply("wa", "old", "معايا عربية", llm_factory=fake(None)[0], now=time.time() - 40 * 86400)
r = engine.reply("wa", "old", "هاي", llm_factory=fake(None)[0])
ok("old conversation forgotten", r["replies"][0] == brain.INTRO and not r["state"]["slots"], r)
# cost and abuse limits
engine.MAX_MODEL_TURNS_PER_CHAT_PER_DAY = 3
f, seen = fake({"reply": "تمام.", "handoff": False})
for i in range(6): r = engine.reply("wa", "joker", f"قولي نكتة رقم {i} يا هادي بقى", llm_factory=f, now=1e9 + i * 20)
caps = []
for i in range(6, 9): caps.append(engine.reply("wa", "joker", f"نكتة {i}", llm_factory=f, now=1e9 + i * 20))
r4 = engine.reply("wa", "joker", "عايز اكلم حد", llm_factory=f, now=1e9 + 200)
ok("per-chat daily cap: model stops, told once, no team alert for a joker, a person can still be asked for",
   len(seen) == 3 and sum(engine.CAP_MESSAGE in o["replies"] for o in caps) <= 1 and not any(o["events"] for o in caps) and r4["state"]["handoff"] == "asked for a person", (len(seen), [o["replies"] for o in caps]))
ok("cap message passes the guard", brain.guard(engine.CAP_MESSAGE) is None)
engine.MAX_MODEL_TURNS_PER_CHAT_PER_DAY = 30
f, seen = fake({"reply": "تمام.", "handoff": False})
outs = [engine.reply("wa", "flood", "هههه كلام كتير اوي", llm_factory=f, now=2e9 + i) for i in range(12)]
ok("flood: silent after 8 messages in a minute", all(not o["replies"] for o in outs[8:]) and len(seen) <= 8, [len(o["replies"]) for o in outs])
engine.MAX_MODEL_CALLS_PER_DAY = 2
f, seen = fake({"reply": "تمام.", "handoff": False})
evs = []
for i in range(4): evs += engine.reply("wa", f"d{i}", "كلام عام عن الخدمة شوية", llm_factory=f, now=3e9 + i)["events"]
ok("global daily cap: model stops, alert raised once", len(seen) == 2 and sum(e["type"] == "daily_cap_reached" for e in evs) == 1, (len(seen), evs))
engine.MAX_MODEL_CALLS_PER_DAY = 2000
(memory.DATA / "OFF").write_text("")
ok("kill switch: no replies at all", engine.reply("wa", "k1", "السلام عليكم", llm_factory=fake(None)[0])["replies"] == [])
(memory.DATA / "OFF").unlink()
# handoff summary for the person taking over
engine.reply("fb", "sum1", "معايا عربية", llm_factory=fake(None)[0]); engine.reply("fb", "sum1", "الشروق", llm_factory=fake(None)[0])
engine.reply("fb", "sum1", "عايز اكلم حد", llm_factory=fake(None)[0]); r = engine.reply("fb", "sum1", "لا عايز اكلم حد", llm_factory=fake(None)[0])
sm = r["events"][0]["summary"]
ok("handoff summary: 3 lines with channel, role, trip, reason, last messages", len(sm) == 3 and "ماسنجر" in sm[0] and "صاحب عربية" in sm[0] and "الشروق" in sm[0] and "طلب يكلم حد" in sm[1] and "عايز اكلم حد" in sm[1] and "أنا معاك" in sm[2], sm)
# leads campaign: a registered person answers with their times
L = {"ref": "abc234", "early": "1", "matched": "1"}
f, seen = fake({"reply": "تمام.", "handoff": False})
r = engine.reply("wa", "camp1", "بخرج 7 الصبح وبرجع 5", llm_factory=f, lead=L)
t = "\n".join(r["replies"])
ok("campaign: time answer gets the fixed replies, no model call", len(seen) == 0 and engine.CAMP_NOTED in r["replies"] and engine.CAMP_MATCHED in r["replies"] and len(r["replies"]) == 2 and "http" not in "\n".join(r["replies"]), r["replies"])
ok("campaign: the reply is short: no link, no congratulation, no emoji (they are in the first message)", "http" not in t and "مبروك" not in t and "👌" not in t and "🎉" not in t, t)
ok("campaign: no intro, no sign-up questions", brain.INTRO not in r["replies"] and r["state"]["form_sent"] and not r["menu"])
rows = [json.loads(x) for x in open(memory.DATA / "campaign.jsonl", encoding="utf-8")]
ok("campaign: answer logged with the code and their words only", rows == [{"ts": rows[0]["ts"], "ref": "abc234", "text": "بخرج 7 الصبح وبرجع 5"}], rows)
r2 = engine.reply("wa", "camp1", "وبرجع 6 مش 5", llm_factory=f, lead=L)
ok("campaign: said once per chat", engine.CAMP_NOTED not in r2["replies"], r2["replies"])
r = engine.reply("wa", "camp2", "٧ ونص", llm_factory=fake(None)[0], lead={"ref": "zzz999", "early": "", "matched": ""})
t = "\n".join(r["replies"])
ok("campaign: not early, no match yet -> no congratulations, both-get-a-month wording", r["replies"] == [engine.CAMP_NOTED, engine.CAMP_ALONE], t)
r = engine.reply("wa", "camp3", "السلام عليكم", llm_factory=fake(None)[0], lead=L)
ok("campaign: a greeting is not a time; they are still treated as registered", engine.CAMP_NOTED not in r["replies"] and r["state"]["form_sent"] and not r["menu"], r["replies"])
r = engine.reply("wa", "camp3", "سبعة الصبح", llm_factory=fake(None)[0], lead=L)
ok("campaign: the time can come in a later message, in words", engine.CAMP_NOTED in r["replies"], r["replies"])
r = engine.reply("wa", "camp4", "عايز اكلم حد الساعة 7", llm_factory=fake(None)[0], lead=L)
ok("campaign: asking for a person is answered as that, not as a trip time", brain.SAY_HERE in r["replies"] and engine.CAMP_NOTED not in r["replies"], r["replies"])
r = engine.reply("wa", "camp5", "التطبيق هينزل 7 ولا 8؟", llm_factory=fake(None)[0], lead=L)
ok("campaign: a question is answered as a question", engine.CAMP_NOTED not in r["replies"], r["replies"])
r = engine.reply("wa", "camp6", "بخرج 7", llm_factory=fake(None)[0], lead={"ref": "BAD CODE!", "early": "1"})
ok("campaign: a bad code means no campaign reply", engine.CAMP_NOTED not in r["replies"], r["replies"])
r = engine.reply("wa", "camp7", "بخرج 7", llm_factory=fake(None)[0], lead="{{rounds_ref}}")
ok("campaign: junk instead of lead is ignored", engine.CAMP_NOTED not in r["replies"], r["replies"])
import hashlib
(memory.DATA / "campaign_leads.json").write_text(json.dumps({hashlib.sha256(b"01000000001").hexdigest(): {"ref": "pho234", "early": True, "matched": False}}), encoding="utf-8")
for i, ph in enumerate(["+201000000001", "201000000001", "01000000001", "00201000000001", "+20 100 000 0001"]):
    r = engine.reply("wa", f"ph{i}", "بخرج 8", llm_factory=fake(None)[0], lead={"phone": ph})
    ok(f"campaign: number {ph!r} is recognised", r["events"] == [{"type": "campaign_answer"}] and engine.CAMP_ALONE in r["replies"], r["replies"])
for i, ph in enumerate(["+201000000009", "", "{{phone}}", "12345", None]):
    r = engine.reply("wa", f"un{i}", "بخرج 8", llm_factory=fake(None)[0], lead={"phone": ph})
    ok(f"campaign: number {ph!r} not in the list -> normal Hadi", engine.CAMP_NOTED not in r["replies"], r["replies"])
ok("campaign: fixed lines never use the banned words", not any(brain.BAD.search(brain.fold(x)) for x in (engine.CAMP_NOTED, engine.CAMP_MATCHED, engine.CAMP_ALONE, engine.CAMP_EARLY, engine.CAMP_INVITE, engine.CAMP_INVITE_EARLY)))
# who Hadi is talking to (owner, 2026-12-22): from the registration, or a clear first name
r = engine.reply("wa", "campF", "بخرج 7 الصبح وبرجع 5", llm_factory=f, lead={"ref": "fem234", "early": "1", "matched": "0", "g": "f"})
t = "\n".join(r["replies"])
ok("campaign: a registered woman is answered in the feminine", "هتبقي من أول" in t, t)
r = engine.reply("wa", "campM", "بخرج 7 الصبح وبرجع 5", llm_factory=f, lead={"ref": "mal234", "early": "1", "matched": "0", "g": "m"})
ok("campaign: a registered man keeps the usual wording", "هتبقى من أول" in "\n".join(r["replies"]), r["replies"])
r = engine.reply("wa", "nameF", "السلام عليكم", llm_factory=None, name="Mariam Ali")
ok("first name hint reaches the wording", "بيكي" in r["replies"][0], r["replies"])
r = engine.reply("wa", "nameU", "السلام عليكم", llm_factory=None, name="Orange 5500")
ok("unclear name changes nothing", r["replies"][0] == brain.INTRO, r["replies"])

print("FAILS", fails); sys.exit(bool(fails))
