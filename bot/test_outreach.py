"""A message sent from the WhatsApp app to someone registered: Hadi knows what we wrote when they answer (owner, 2026-12-25)."""
import hashlib, json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine, memory
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
T = 1_800_000_000
OLD, TEXT = "رسالة أقدم", "تسجيلك في راوندز وصل.\n\nالمشوار ده لسه زي ما هو؟"
key = lambda p: hashlib.sha256(p.encode()).hexdigest()
(memory.DATA / "outreach.jsonl").write_text("".join(json.dumps({"k": key("01099999999"), "at": T, "text": t}, ensure_ascii=False) + "\n" for t in (OLD, TEXT)), encoding="utf-8")
seen = []
def say(who, text, at, wa="201099999999", ch="wa"):
    return engine.reply(ch, who, text, llm_factory=lambda h: seen.append(list(h)) or None, now=T + at, lead={"phone": "", "wa": wa}, check=lambda c, p: True)
hist = lambda who, ch="wa": [t for w, t in memory.load(ch, who, now=T + 99)["history"] if w == "h"]
say("a", "أه", 1); h = memory.load("wa", "a", now=T + 2)["history"]
ok("our message comes before their answer", h[0] == ("h", TEXT) and h[1][0] == "c", h)
ok("known as registered, and not greeted as new", memory.load("wa", "a", now=T + 2)["state"]["registered"] and not any("أنا هادي" in t for t in hist("a")), hist("a"))
say("a", "تمام", 3); ok("added once", hist("a").count(TEXT) == 1)
say("b", "أه", 1, wa="201088888888"); ok("someone we did not write to: nothing added", TEXT not in hist("b"))
say("c", "أه", 1, ch="ig"); ok("whatsapp only", TEXT not in hist("c", "ig"))
(memory.DATA / "outreach.jsonl").write_text("broken\n" + key("01099999999") + "\n", encoding="utf-8")
ok("a broken file never stops a reply", isinstance(say("d", "أه", 1)["replies"], list))

# 26 Dec 2026: a message sent from the app fires the provider with the person's old «تمام», and Hadi took it for a yes to our question
import server, time
engine.is_registered = lambda c, p: False
now, rows = time.time(), memory.DATA / "outreach.jsonl"
def old(who, text): engine.reply("wa", who, text, llm_factory=lambda h: None, now=now - 9000, check=lambda c, p: False)
def ask(who, text, wa=""): return server.handle({"channel": "wa", "sender": who, "text": text, "lead": {"phone": "", "wa": wa}}, llm_factory=lambda h: None)[1]["replies"]
def wrote(at, **k): rows.write_text(json.dumps({**k, "at": at, "text": TEXT}, ensure_ascii=False) + "\n", encoding="utf-8")
stem = lambda who: memory._conv_file("wa", who).stem
old("e1", "تمام"); wrote(now, k=key("01077777777")); ok("their old word right after our message: silence", ask("e1", "تمام", "201077777777") == [])
ok("a new word is answered at once", ask("e1", "اه عايز اعرف التفاصيل", "201077777777") != [])
old("e2", "تمام"); wrote(now, c=stem("e2")); ok("a hidden number is found by its chat", ask("e2", "تمام") == [])
old("e3", "01012345678"); wrote(now, c=stem("e3")); ok("their last word was a number: silence too", ask("e3", "01012345678") == [])
old("e4", "تمام"); wrote(now - 200, c=stem("e4")); ok("the same word later is a real answer", ask("e4", "تمام") != [])
# 28 Dec 2026: their last message was sign-up data, kept masked, so the repeat was answered (2 of 27)
def masked(who, text, marked=True):
    old(who, "اهلا"); conv = memory.load("wa", who, now=now)
    conv["history"].append(("c", engine.REG_DATA))
    if marked: conv["state"]["last_mark"] = engine.mark(text)
    memory.save("wa", who, conv, now=now - 9000); wrote(now, c=stem(who))
masked("m1", "منى سعيد"); ok("sign-up data again after our message: silence", ask("m1", "منى سعيد") == [])
masked("m2", "منى سعيد"); ok("«كمّل» right after it is answered", ask("m2", "كمّل") != [])
masked("m3", "1/1/1990", marked=False); ok("an older chat with no mark: silence for the first seconds", ask("m3", "1/1/1990") == [])
masked("m4", "1/1/1990", marked=False); wrote(now - 40, c=stem("m4")); ok("and an answer after that", ask("m4", "كمّل") != [])
old("m5", "اهلا"); c5 = memory.load("wa", "m5", now=now); c5["state"]["reg"] = {"stage": "birth"}; memory.save("wa", "m5", c5, now=now - 9000)
old("m5", "3/4/1991"); saved = memory._conv_file("wa", "m5").read_text(encoding="utf-8")
ok("the real path keeps the mark, never the birth date", engine.mark("3/4/1991") in saved and "3/4/1991" not in saved, saved[-600:])
# 28 Dec 2026: the same person pressed the ad again on two later days and got no answer
rows.write_text("", encoding="utf-8")
AD, LADIES = "أهلاً، شفت فيديو راوندز وعايز أسجّل مشواري", "أهلا، عايزة أسجّل في راوند للسيدات بس، ومعنديش عربية"
for n, t in (("p1", AD), ("p2", LADIES)):
    old(n, t); ok("the ad pressed again hours later is answered", ask(n, t) != [], t)
    ok("its echo right after is not", ask(n, t) == [], t)
old("p3", "انا عايز اعرف تفاصيل المشوار"); ok("any other old text is still an echo", ask("p3", "انا عايز اعرف تفاصيل المشوار") == [])
old("p4", AD); wrote(now, c=stem("p4")); ok("the ad's text right after our own message: silence", ask("p4", AD) == [])
print("FAILS", fails); sys.exit(bool(fails))
