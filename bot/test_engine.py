import json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory
engine.CONTACT_AGAIN = float("inf")  # these tests read the answer itself; the numbers under it have their own: test_contact.py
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
ok("model reply goes out as he wrote it, no question glued on", r["replies"] == [brain.INTRO, "أهلاً بيك، منوّر."], r["replies"])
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
for m in ["واحد بيهددني", "وقف الرسايل"]:
    engine.reply("wa", "h" + m[:3], m, llm_factory=f)
ok("safety and opt-out never go to the model", not seen, seen)
# handoff event + lesson logged, without the sender
f, _ = fake({"reply": "مش متأكد", "handoff": True, "reason": "سؤال عن الشراكات"})
r = engine.reply("wa", "01012345678", "هل ينفع شركتنا تعمل شراكة معاكم؟", llm_factory=f)
ok("handoff event", r["events"] and r["events"][0]["type"] == "handoff" and r["events"][0]["note"] == "سؤال عن الشراكات", r["events"])
f, _ = fake({"reply": "مش عندي دلوقتي.", "handoff": False, "unknown": True})
r = engine.reply("wa", "unk1", "هل ينفع شركتنا تعمل شراكة معاكم؟", llm_factory=f)
ok("unknown question: answered, customer service is told, the chat is not handed over", r["replies"] and [e["type"] for e in r["events"]] == ["team"] and not r["state"]["handoff"] and "unknown" not in r["state"], r)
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
kept = [json.loads(x)["text"] for x in open(memory.DATA / "campaign.jsonl", encoding="utf-8")]
ok("campaign: a correction or a second time is kept as well", kept[-1] == "وبرجع 6 مش 5" and len(kept) == 2, kept)
ok("campaign: Claude is told we wrote first and that the time arrived", r2["state"].get("camp_lead") and r2["state"].get("camp") == "answered", r2["state"])
r = engine.reply("wa", "camp2", "٧ ونص", llm_factory=fake(None)[0], lead={"ref": "zzz999", "early": "", "matched": ""})
t = "\n".join(r["replies"])
ok("campaign: not early, no match yet -> no congratulations, both-get-a-month wording", r["replies"] == [engine.CAMP_NOTED, engine.CAMP_ALONE], t)
r = engine.reply("wa", "camp3", "السلام عليكم", llm_factory=fake(None)[0], lead=L)
ok("campaign: a greeting is not a time; they are still treated as registered", engine.CAMP_NOTED not in r["replies"] and r["state"]["form_sent"] and not r["menu"], r["replies"])
ok("campaign: a greeting is never met with silence, even with Claude down", bool(r["replies"]), r["replies"])
r = engine.reply("wa", "camp3b", "مين معايا؟", llm_factory=fake({"reply": "أنا هادي من راوندز.", "handoff": False, "step": "just_reply", "says_registered": False})[0], lead=L)
ok("campaign: he does not introduce himself twice (our message already did)", len(r["replies"]) == 1, r["replies"])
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

# Claude reads first, and he is told what the registrations say (owner, 2026-12-23: «ليه ردوده كده؟»)
def spy(answer):
    seen = []
    def factory(history):
        def turn(text, st): seen.append((text, dict(st, slots=dict(st["slots"])))); return answer(text, st) if callable(answer) else answer
        return turn
    return factory, seen
ME = {"phone": "+20 100 000 0009"}
looked = []
def there(c, p): looked.append(p); return True
f, seen = spy({"reply": "أيوه، تسجيلك وصل عندنا ومش محتاج تعمل حاجة تاني.", "handoff": False, "step": "just_reply", "says_registered": True})
r = engine.reply("wa", "reg1", "انا اورليدي سجلت علي اللينك", llm_factory=f, lead=ME, check=there)
ok("«I already registered on the link»: Claude answers, told she is registered; no link, no page links",
   len(seen) == 1 and seen[0][1]["reg_status"] is True and "signup=1" not in str(r["replies"]) and "facebook" not in str(r["replies"]) and not r["followup"] and not r["menu"], r)
r = engine.reply("wa", "reg1", "أهلاً، عايز أسجّل مشواري في راوندز", llm_factory=f, lead=ME, check=there)
ok("the ad button pressed by a registered person: read by Claude, no link; looked up once only", len(seen) == 2 and "signup=1" not in str(r["replies"]) and looked == ["01000000009"], (r["replies"], looked))
r = engine.reply("wa", "reg2", "عايز اسجل", llm_factory=lambda h: None, lead=ME, check=there)
ok("Claude down, registered: confirmed, never the link", r["replies"][-1] == brain.SAY_FOUND, r["replies"])
f, seen = spy({"reply": "معلش، مش لاقي تسجيل بالرقم ده. سجّلت برقم تاني؟", "handoff": False, "step": "talk", "says_registered": True})
r = engine.reply("wa", "reg3", "انا سجلت", llm_factory=f, lead=ME, check=lambda c, p: False)
ok("says so but not in the list: no false «it arrived», no canned thanks", seen and seen[0][1]["reg_status"] is False and r["replies"][-1].endswith("تاني؟") and brain.SAY_DONE not in r["replies"], r["replies"])
r = engine.reply("wa", "reg4", "انا سجلت", llm_factory=lambda h: (lambda t, s: None), lead=ME, check=lambda c, p: False)
ok("same, Claude fails: the neutral line", r["replies"][-1] == brain.SAY_REG_CHECK, r["replies"])
f, seen = spy({"reply": "تمام.", "handoff": False, "step": "talk"})
engine.reply("fb", "reg5", "كلام عادي مع هادي يعني", llm_factory=f, lead=None, check=lambda c, p: False)
ok("no number to look by: «unknown», never «not registered»", seen[0][1]["reg_status"] is None, seen)
engine.reply("wa", "reg6", "كلام عادي مع هادي يعني", llm_factory=f, lead=ME, check=lambda c, p: None)
ok("the look-up failed: «unknown»", seen[1][1]["reg_status"] is None, seen)
ok("the number itself is not saved with the chat", "01000000009" not in "".join(p.read_text(encoding="utf-8") for p in Path(tmp.name).rglob("conversations/*.json")))

# WhatsApp usernames: the provider shows no number, so a registered person we wrote to looks brand new (24 Dec)
import hashlib
(memory.DATA / "campaign_leads.json").write_text(json.dumps({hashlib.sha256(b"01000000459").hexdigest(): {"ref": "usr234", "early": True, "matched": True, "g": "m"}}), encoding="utf-8")
HID = {"phone": "", "wa": "@someone_90"}
def only459(c, p): return p == "01000000459" if p else (None if not c else False)
def times(): return [json.loads(x) for x in open(memory.DATA / "campaign.jsonl", encoding="utf-8")]
f, seen = spy({"reply": "تمام.", "handoff": False, "step": "talk"})
n = len(times())
r = engine.reply("wa", "hid1", "ميعاد الخروج: 7:00 ص\nميعاد الرجوع: 4:00 م", llm_factory=f, lead=HID, check=only459)
ok("hidden number, opens with the times: asked which number they registered with, nothing claimed", r["replies"] == [engine.ASK_NUMBER] and not seen and len(times()) == n, r)
r = engine.reply("wa", "hid1", "٠١٠٠ ٠٠٠ ٠٤٥٩", llm_factory=f, lead=HID, check=only459)
ok("...the number finds him: his first message is saved with his code", r["replies"] == [engine.CAMP_NOTED, engine.CAMP_MATCHED] and times()[-1]["ref"] == "usr234" and "7:00" in times()[-1]["text"] and "4:00" in times()[-1]["text"], (r["replies"], times()[-1]))
r = engine.reply("wa", "hid1", "شكرا", llm_factory=f, lead=HID, check=only459)
ok("...and he stays registered from then on", seen and seen[-1][1]["reg_status"] is True and r["replies"][-1] == "تمام.", r["replies"])
r = engine.reply("wa", "hid2", "الخروج 7 والرجوع 4 ورقمي 01000000459", llm_factory=f, lead=HID, check=only459)
ok("times and number in one message: one answer, the number is not saved with the times", r["replies"][0] == engine.CAMP_NOTED and "459" not in times()[-1]["text"], (r["replies"], times()[-1]))
k = len(seen)
r = engine.reply("wa", "hid3", "عايز مشوار من بدر للمعادي 7 الصبح", llm_factory=f, lead=HID, check=only459)
ok("hidden number but a new person describing a trip: normal Hadi", r["replies"] != [engine.ASK_NUMBER] and "سجّلت ميعادك" not in str(r["replies"]), r["replies"])
engine.reply("wa", "hid4", "انا سجلت قبل كده", llm_factory=f, lead=HID, check=only459)
ok("hidden number: Claude is told so", seen[-1][1].get("hidden") and seen[-1][1]["reg_status"] is None, seen[-1])
r = engine.reply("wa", "hid4", "برقم 01000000111", llm_factory=f, lead=HID, check=only459)
ok("a number that is not in the list: «not registered» is told to Claude, no «noted»", seen[-1][1]["reg_status"] is False and engine.CAMP_NOTED not in r["replies"], (seen[-1], r["replies"]))
for i in range(5): engine.reply("wa", "hid4", "طب 0100000011%d" % i, now=5e9 + 60 * i, llm_factory=f, lead=HID, check=only459)
r = engine.reply("wa", "hid4", "01000000459", now=5e9 + 400, llm_factory=f, lead=HID, check=only459)
ok("no more than three numbers are looked up in one chat", r["state"]["reg_status"] is not True, r["state"])
f2, seen2 = spy({"reply": "تمام كده.", "handoff": False, "step": "just_reply"})
engine.reply("wa", "oth1", "اه برقم تاني 01000000459", llm_factory=f2, lead=ME, check=only459)
ok("visible number, registered with another one: the number they write is looked up too", seen2[-1][1]["reg_status"] is True, seen2)
ok("a written number is not saved with the chat", not any(x in "".join(p.read_text(encoding="utf-8") for p in memory.DATA.rglob("conversations/*.json")) for x in ("01000000459", "01000000111")))
clock = [4e9]
def chat(who, *msgs, llm=None, lead=ME, saved=None):
    for m in msgs:
        clock[0] += 20
        r = engine.reply("wa", who, m, now=clock[0], llm_factory=(lambda h: llm) if llm else (lambda h: None), lead=lead, check=lambda c, p: False,
                         register_fn=lambda p: (saved.append(p) if saved is not None else None) or "ok")
    return r
trip = ["بدور على مشوار", "حلوان", "المعادي", "8 الصبح"]
def says(step, reply="تمام.", **k): return lambda t, s: dict({"reply": reply, "handoff": False, "step": step}, **k)
chat("st1", *trip); r = chat("st1", "انا مش فاضي للفورم ده، ما تعملها انت", llm=says("register_here"))
ok("«you do it»: the registration starts here", r["replies"] == [brain.REG_ASK["name"]], r["replies"])
r = chat("st1", "طب ليه محتاجين اسمي", llm=says("talk", "عشان نعرف نكلمك لما التطبيق ينزل."))
ok("a doubt in the middle is answered, not saved as a name", r["replies"] == ["عشان نعرف نكلمك لما التطبيق ينزل.", brain.REG_ASK["name"]] and r["state"]["reg"]["stage"] == "name", r["replies"])
r = chat("st1", "معلش كنت مشغولة طيب انا منى سعيد", llm=says("talk", "ولا يهمك.", answer="منى سعيد"))
ok("the name inside a longer message is taken", r["state"]["reg"].get("name") == "منى سعيد" and r["state"]["reg"]["stage"] == "birth", r["state"])
saved = []
r = chat("st1", "15 مارس 1995", llm=says("talk"), saved=saved)
ok("a month by name is a full answer; her name and this chat's number fill the rest, without Claude", r["state"]["reg"]["stage"] == "consent" and "«أنثى» برقم الواتساب ده" in r["replies"][0] and brain.feminine(brain.CONSENT_SHOWN) in r["replies"][0], r["replies"])
r = chat("st1", "اه بس مش عايزة رسايل كتير", llm=says("talk", "أكيد.", answer="موافق"), saved=saved)
ok("consent is never taken from Claude's reading", not saved and r["state"]["reg"]["stage"] == "consent", (saved, r["replies"]))
r = chat("st1", "موافقة", saved=saved)
ok("saved once, with this chat's number and the right date", len(saved) == 1 and saved[0]["phone"] == "01000000009" and saved[0]["birth_date"] == "1995-03-15" and r["state"]["reg_status"] is True, saved)
chat("st2", *trip); r = chat("st2", "لا انا هعملها", llm=says("send_link", "براحتك."))
ok("he will do it himself: the link, once", sum("signup=1" in x for x in r["replies"]) == 1 and r["followup"], r["replies"])
chat("st3", *trip); a, b = chat("st3", "طب ثواني كده", llm=says("talk", "خد راحتك.")), chat("st3", "رجعتلك اهو", llm=says("talk", "أهلاً بيك تاني."))
ok("the choice question is put again once at most", a["replies"][-1] == brain.CHOICE_Q and brain.CHOICE_Q not in b["replies"], (a["replies"], b["replies"]))
r = chat("st4", "شكرا يا هادي على وقتك والله", llm=says("just_reply", "تحت أمرك."))
ok("a goodbye is not answered with a sign-up question", r["replies"][-1] == "تحت أمرك.", r["replies"])
r = chat("st5", "زهقت من المواصلات كل يوم بجد", llm=says("talk", "حقك، دي حاجة مرهقة فعلاً."))
ok("fed up with commuting: not a complaint about us, Hadi stays", not r["state"]["handoff"], r)
r = chat("st6", "انتو نصابين", llm=lambda t, s: {"reply": "x", "handoff": True, "step": "talk"})
ok("a real accusation still goes to the team", r["state"]["handoff"] == "complaint" and r["events"], r)
r = chat("st7", "مفيش حد كلمني", llm=says("just_reply", "حقك علينا."))
ok("«nobody called me» is not a request for a person", not r["state"].get("human_asks") and r["replies"][-1] == "حقك علينا.", r["replies"])
p = engine.system_prompt()
ok("the prompt no longer says he cannot see registrations", "مش شايف التسجيلات" not in p and "مسجّل عندنا" in p)

# The site's last screen sends people here with their registration code (owner, 2026-12-24: more people on WhatsApp)
def site(sender, text, trip, now=None):
    calls = []
    r = engine.reply("wa", sender, text, llm_factory=lambda h: (lambda t, s: calls.append(t) or {"reply": "تمام.", "handoff": False, "step": "just_reply"}),
                     lead={"phone": "", "wa": ""}, check=lambda c, p: False, trip_of=lambda ref: trip, now=now)
    return r, calls
HELLO, T0 = "أهلاً، أنا سجّلت في راوندز. كود التسجيل: k7m2pq", 1798200000
logged = lambda: [json.loads(x) for x in (memory.DATA / "campaign.jsonl").read_text(encoding="utf-8").splitlines()] if (memory.DATA / "campaign.jsonl").exists() else []
FULL = {"from": "الشروق", "to": "المعادي", "depart": "07:00", "return": "16:00"}
r, calls = site("site1", HELLO, FULL, T0)
ok("code from the site, nothing missing: one short message, no sign-up, no model call", r["replies"] == [engine.SITE_HELLO + "\n" + engine.SITE_FULL] and not calls and not r["menu"] and r["state"]["registered"], (r["replies"], calls))
ok("the trip is never read back: the code is in links people pass around", "المعادي" not in r["replies"][0] and "7" not in r["replies"][0].replace(brain.APP_IOS, ""), r["replies"])
r, calls = site("site2", HELLO, dict(FULL, depart=None, **{"return": None}), T0)
ok("both times missing: asked for together", r["replies"][0].endswith(engine.SITE_BOTH), r["replies"])
n = len(logged()); r, calls = site("site2", "8 الصبح", None, T0 + 70)
ok("only one came: kept, and the way back is asked once", logged()[-1]["ref"] == "k7m2pq" and len(logged()) == n + 1 and r["replies"] == [brain.ASK_BACK] and not calls, r["replies"])
r, calls = site("site2", "5 العصر", None, T0 + 140)
ok("then the way back is kept too", len(logged()) == n + 2 and r["replies"] == [engine.CAMP_NOTED] and not r["state"].get("back_ref"), r["replies"])
r, _ = site("site3", HELLO, dict(FULL, depart=None, **{"return": None}), T0); n = len(logged()); r, calls = site("site3", "7 الصبح و 4 العصر", None, T0 + 70)
ok("both in one answer: noted, nothing more asked", len(logged()) == n + 1 and r["replies"] == [engine.CAMP_NOTED] and not calls, r["replies"])
r, _ = site("site4", HELLO, dict(FULL, **{"return": None}), T0)
ok("only the way back missing", r["replies"][0].endswith(engine.SITE_RETURN), r["replies"])
r, _ = site("site5", HELLO, dict(FULL, depart=None), T0)
ok("only the leave time missing", r["replies"][0].endswith(engine.SITE_DEPART), r["replies"])
r, calls = site("site6", HELLO, None, T0)
ok("a code we cannot find is not treated as known: the usual conversation goes on", not any(engine.SITE_HELLO in x for x in r["replies"]) and r["replies"], r["replies"])
r, _ = site("site7", "Hi, I signed up for Rounds. Registration code: K7M2PQ", FULL, T0)
ok("the English message works", engine.SITE_HELLO in r["replies"][0], r["replies"])
ok("her wording", all(brain.feminine(brain.feminine(x)) == brain.feminine(x) for x in (engine.SITE_BOTH, engine.SITE_RETURN, engine.SITE_DEPART, engine.SITE_FULL)) and "بتخرجي" in brain.feminine(engine.SITE_BOTH), brain.feminine(engine.SITE_BOTH))
ok("no banned words in the new lines", not any(brain.BAD.search(brain.fold(x)) for x in (engine.SITE_HELLO, engine.SITE_BOTH, engine.SITE_FULL)))

print("FAILS", fails); sys.exit(bool(fails))
