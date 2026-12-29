"""The one reminder ten minutes after the form link, when no registration came from it (owner, 2026-12-23)."""
import os, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory, server
engine.CONTACT_AGAIN = float("inf")  # these tests read the answer itself; the numbers under it have their own: test_contact.py
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
no_model, T, M = (lambda h: None), 1_800_000_000, 60
saved = []
def reg(p): saved.append(p); return "ok"
def say(who, text, at, ch="wa", check=None, **k): return engine.reply(ch, who, text, llm_factory=no_model, now=T + at * M, register_fn=reg, check=check or (lambda c, p: False), **k)
WA = {"phone": "", "wa": "201099999999"}  # what Manychat really sends: its own Phone field is empty for people who just write to us
def later(who, at, found=False, ch="wa", lead=WA, **k): return engine.followup(ch, who, now=T + at * M, lead=lead, check=lambda c, p: found, **k)
def to_choice(who, ch="wa"):
    for i, t in enumerate(["بدور على مشوار", "الشروق", "المعادي", "الساعة 8"]): r = say(who, t, i * 0.3, ch)
    return r

r = to_choice("a"); ok("choice offered first, no wait yet", brain.CHOICE_Q in r["replies"][-1] and not r["followup"], r)
r = say("a", "لا هسجل بنفسي", 2); link = re.search(r"src=hadi_wa_([a-z0-9]{8})(?!\w)", " ".join(r["replies"]))
ok("the link carries this chat's own code, and the wait starts", link and r["followup"], r["replies"])
ok("too early: nothing", later("a", 5) == "")
t = later("a", 12); ok("ten minutes, not registered: one reminder", t == brain.SAY_NOT_YET, t)
ok("never twice", later("a", 30) == "")
r = say("a", "اه", 31); ok("yes: goes straight to the name", r["replies"] == [brain.REG_ASK["name"]], r["replies"])
for i, x in enumerate(["محمد علي", "15/3/1995", "ذكر", "01012345678", "موافق"]): r = say("a", x, 32 + i)
ok("registered in the chat with the trip they gave earlier", len(saved) == 1 and saved[0]["from_place"] == "الشروق" and "تم تسجيلك" in r["replies"][0], (saved, r["replies"]))
ok("after registering: no wait", not r["followup"] and later("a", 60) == "")

to_choice("b"); say("b", "ابعت اللينك", 2); ok("registered from the link: silence", later("b", 12, found=True) == "" and memory.load("wa", "b", now=T + 13 * M)["state"]["registered"])
to_choice("c"); say("c", "ابعت اللينك", 2); r = say("c", "تمام شكرا", 9)
ok("still writing: the earlier wait says nothing, the last one does", r["followup"] and later("c", 12) == "" and later("c", 19) == brain.SAY_NOT_YET)
to_choice("d"); say("d", "ابعت اللينك", 2); say("d", "هسجل بعدين", 3); ok("said later: no reminder", later("d", 13) == "")
to_choice("e"); say("e", "مش عايز هنا هسجل بنفسي", 2); ok("«not here, I will do it myself» still gets the reminder", later("e", 12) == brain.SAY_NOT_YET)
to_choice("f"); say("f", "ابعت اللينك", 2); ok("could not check: say nothing", engine.followup("wa", "f", now=T + 12 * M, check=lambda c, p: None) == "")
to_choice("g"); say("g", "ابعت اللينك", 2); r = say("g", "انا سجلت", 5); ok("says they registered: no wait", not r["followup"] and later("g", 15) == "", r)
to_choice("h"); say("h", "ابعت اللينك", 2); say("h", "انتو نصابين", 4); ok("handed to the team: no reminder", later("h", 14) == "")
to_choice("i"); say("i", "ابعت اللينك", 2); say("i", "وقف الرسايل", 4); ok("asked us to stop: no reminder", later("i", 14) == "")
to_choice("j"); say("j", "ابعت اللينك", 2); ok("a day later: too late", later("j", 24 * 60) == "")
r = say("k", "نسجل ازاي", 0, "ig"); ok("instagram: link asked first thing, code added", r["followup"] and "src=hadi_ig_" in r["replies"][-1], r["replies"])
later("k", 10, ch="ig"); r = say("k", "ياريت", 11, "ig"); ok("yes without a trip: asks for the trip first, not in the same words", r["replies"] == [brain.AGAIN["role"]], r["replies"])
for i, x in enumerate(["معايا عربية", "بدر", "التجمع", "7"]): r = say("k", x, 12 + i, "ig")
ok("trip complete: straight to the name, the choice is not asked again", r["replies"] == [brain.REG_ASK["name"]], r["replies"])
r = say("l", "نسجل ازاي", 0, "fb"); later("l", 10, ch="fb"); r = say("l", "اللينك مش بيفتح", 11, "fb"); ok("a reason instead of yes: answered, not pushed into the form", brain.REG_ASK["name"] not in r["replies"], r["replies"])
seen = []
to_choice("m"); say("m", "ابعت اللينك", 2); engine.followup("wa", "m", lead={"phone": "+20 101 234 5678"}, now=T + 12 * M, check=lambda c, p: seen.append((c, p)) or True)
ok("whatsapp: the chat's own number is checked too", seen and seen[0][1] == "01012345678" and len(seen[0][0]) == 8, seen)
r = say("n", "ممكن تشوف انا سجلت ولا لا", 0, check=lambda c, p: True); ok("«did it go through?»: looked up and confirmed", brain.SAY_FOUND in r["replies"], r["replies"])
r = say("o", "ممكن تشوف انا سجلت ولا لا", 0); ok("not found: the screen line, never «you did not»", brain.SAY_REG_CHECK in r["replies"], r["replies"])
ok("feminine wording", "تحبي" in brain.address([brain.SAY_NOT_YET], {"gender": "f"})[0], brain.address([brain.SAY_NOT_YET], {"gender": "f"}))
ok("the reminder passes the guard", brain.guard(brain.SAY_NOT_YET) is None and brain.guard(brain.SAY_FOUND) is None)

# Real chat, 2026-12-23: registered from an ad with the same number, wrote on WhatsApp, was told her registration had not arrived.
AD = lambda c, p: p == "01099999999"  # in the registrations under this number, not under this chat's link
to_choice("p"); say("p", "ابعت اللينك", 2); ok("registered from an ad: found by the WhatsApp number, no reminder", engine.followup("wa", "p", lead=WA, now=T + 12 * M, check=AD) == "")
to_choice("q"); say("q", "ابعت اللينك", 2); ok("whatsapp without a number: we do not know, so nothing is said", later("q", 12, lead={"phone": ""}) == "")
r = say("r", "انا سجلت ولا لسه؟", 0, check=AD, lead=WA, name="Mona"); ok("asks if she is in: found by the WhatsApp number", brain.feminine(brain.SAY_FOUND) in r["replies"], r["replies"])
r = say("s", "السلام عليكم", 0, check=AD, lead=WA); ok("registered from the first message on", r["state"].get("reg_status") is True and not r["menu"], (r["replies"], r["state"]))
r = say("u", "بدور على مشوار", 0, check=AD, lead=WA); ok("registered: no trip questions, no link", brain.ASK["from"] not in " ".join(r["replies"]) and "signup=1" not in " ".join(r["replies"]), r["replies"])
ok("the campaign answer still needs Manychat's own Phone field", engine.clean_lead(WA) is None)
# One message, one gender: no masculine word may survive in a line sent to a woman.
MASC = re.compile(r"خد بالك|(?<!\w)(?:تحب|تسجّل بنفسك|تعمل حاجة|قولّي|اكتبلي|اكتب|محتاج|موافق|معاك|تقدر|متقلقش|لسه عايز|لو سجّلت)(?!\w)")
lines = [v for v in vars(brain).values() if isinstance(v, str) and "\u0621" <= v[:1] <= "\u064a"] + list(brain.REG_ASK.values()) + list(brain.ASK.values()) + [a for _, a in brain.FAQ] + [engine.CAP_MESSAGE, engine.COMMENT_DM, server.engine.NO_MEDIA]
left = [(m.group(0), brain.feminine(x)[:70]) for x in lines for m in [MASC.search(brain.feminine(x))] if m]
ok(f"no masculine word left in {len(lines)} fixed lines sent to a woman", not left, left)
# Owner, 2026-12-24: no ready-made replies. A father who had just said he would ask his daughter first got the fixed line ten minutes later.
def quiet_chat(who, last, turn):
    to_choice(who); say(who, "ابعت اللينك", 2); say(who, last, 3)
    return later(who, 14, llm_factory=lambda h: (lambda: turn) if not isinstance(turn, Exception) else (lambda: (_ for _ in ()).throw(turn)))
ok("the chat is closed: Hadi says nothing", quiet_chat("v", "هعرض الموضوع على بنتي الأول", {"send": False, "text": None}) == "" and later("v", 40) == "")
ok("his own words go out", quiet_chat("w", "بحاول افتحه", {"send": True, "text": "اللينك فتح معاك؟ لو لأ أسجّلك أنا هنا."}) == "اللينك فتح معاك؟ لو لأ أسجّلك أنا هنا.")
r = say("w", "اه", 15); ok("yes to his own words starts the sign-up", r["replies"] == [brain.REG_ASK["name"]], r["replies"])
ok("a price in it is refused: the fixed line", quiet_chat("x", "طيب", {"send": True, "text": "سجّل، الاشتراك 50 جنيه"}) == brain.SAY_NOT_YET)
ok("Claude down: the fixed line", quiet_chat("y", "طيب", RuntimeError("Claude 529")) == brain.SAY_NOT_YET)
server.OPEN = {"wa"}
c, r = server.handle_followup({"channel": "wa", "sender": "zz"}); ok("http: unknown chat gives an explicit no", c == 200 and r == {"send": "0", "text": "", "menu": "0", "followup": "0"}, r)
ok("http: bad channel refused", server.handle_followup({"channel": "x", "sender": "zz"})[0] == 400)
ok("every reply carries the flag", server.handle({"channel": "wa", "sender": "zz", "text": ""})[1]["followup"] == "0")
print("FAILS", fails); sys.exit(bool(fails))
