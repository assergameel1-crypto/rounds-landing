"""26 Dec 2026: what happens on WhatsApp reaches the registration: who wrote, whom we answered, and what they say changed."""
import hashlib, os, tempfile
tmp = tempfile.TemporaryDirectory(); os.environ["HADI_DATA_DIR"] = tmp.name; os.environ["HADI_TEST_OPEN"] = "1"
import engine, memory, server, wa_status
server.ALLOW.clear()
bad = 0
def ok(name, cond, got=""):
    global bad
    bad += not cond
    print("ok  " if cond else "FAIL", name, "" if cond else got)
rows = []
real = wa_status.note
wa_status.note = lambda who=None, code=None, **k: rows.append(dict(who=who, code=code, **k)) if (who or code) and any(k.values()) else None
H = lambda p: hashlib.sha256(p.encode()).hexdigest()
MINE, OTHER = "01000000009", "01000000222"
def turn(**k): return lambda h: (lambda t, s: dict({"reply": "تمام، التعديل وصل.", "handoff": False, "step": "just_reply", "says_registered": False}, **k))
def say(who, text, lead, registered=(), llm=turn(), channel="wa"):
    rows.clear(); engine.is_registered = lambda c, p: p in registered if p else None
    server.handle({"channel": channel, "sender": who, "text": text, "lead": lead}, llm_factory=llm); return rows[-1] if rows else None
ME, HID = {"phone": "", "wa": "201000000009"}, {"phone": "", "wa": "@someone_1"}
r = say("a", "أهلا يا هادي ازيك", ME, {MINE})
ok("a registered person writes: marked by the hash of his number, both ways, no words", r and r["who"] == H(MINE) and r["wrote"] and r["answered"] and not r["said"], r)
r = say("a", "بقيت بروح المعادي مش التجمع", ME, {MINE}, turn(change="بقى بيروح المعادي بدل التجمع"))
ok("says his trip changed: his words go with it", r["said"] == "بقى بيروح المعادي بدل التجمع", r)
r = say("a", "شكرا جدا يا هادي", ME, {MINE}); ok("...once only", not r["said"], r)
r = say("b", "انا مسجل برقم 01000000222", HID, {OTHER}); ok("hidden number: marked by the number he wrote", r and r["who"] == H(OTHER), r)
r = say("b", "عايز اغير مشواري للعبور", HID, {OTHER}, turn(change="عايز يغير المشوار للعبور")); ok("...and still known in the next message", r and r["who"] == H(OTHER) and r["said"], r)
NEW = "01000000333"  # QA 28 Dec 2026: he sent another number to be reached on, was told it had arrived, and the team never got the number
r = say("n", "وعندي رقم تاني " + NEW, ME, {MINE}, turn(reply="تحب نخلي التواصل على الرقم اللي بعته بداله؟")); r = say("n", "رقمي ده احسن " + NEW, ME, {MINE}, turn(reply="تحب نخلي التواصل على الرقم ده؟"))
ok("a registered person writes another number: the number goes onto the registration", r and r["said"] and NEW in r["said"], r)
r = say("n", "اه ياريت كده", ME, {MINE}, turn(change="عايز التواصل على الرقم اللي بعته بدل رقمه"))
ok("...and his «yes» after it does not write over the number", r and not r["said"], r)
r = say("n", "وبقيت بروح العبور", ME, {MINE}, turn(change="بقى بيروح العبور")); ok("...while another change does go on", r["said"] == "بقى بيروح العبور", r)
r = say("m", "رقمي " + MINE + " صح؟", ME, {MINE}); ok("his own number is no change", r and not r["said"], r)
r = say("c", "عندي مشوار كل يوم عايز اعرف التفاصيل", ME, (), turn(change="اي كلام")); ok("not registered: a «change» is not kept", r and not r["said"], r)
r = say("d", "انتو مين بالظبط يا جماعة", HID); ok("hidden and unknown: nobody to mark", r is None, r)
r = say("e", "انتو مين بالظبط يا جماعة", {"phone": ""}, channel="fb"); ok("Messenger is not WhatsApp", r is None, r)
files = "".join(p.read_text(encoding="utf-8") for p in memory.DATA.rglob("*.json"))
ok("no number is saved with a chat", MINE not in files and OTHER not in files and NEW not in files)
got = []
real("w", None, wrote=True, sender=got.append).join()
ok("the row that is sent", got == [{"p_who": "w", "p_code": None, "p_in": True, "p_out": False, "p_said": None}], got)
ok("nothing to say: nothing is sent", real(None, None, wrote=True) is None and real("w") is None)
os.environ["HADI_LEADS_URL"] = "http://127.0.0.1:9/leads"; ok("the database is down: no error reaches the chat", wa_status.send({"p_who": "w"}) is False)
print("FAILS", bad)
