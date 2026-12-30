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

# 29 Dec 2026: 250 messages sent by hand and none written down; Mervat's old ad text came back and was answered under our message
P = "01066666666"; wa = "2" + P
def batch(phones, **k): return server.handle_sent({"phones": phones, "text": TEXT, **k})
def again(w): server._last_text.clear(); return ask(w, AD if w in ("b1", "b6") else "تمام", wa)
rows.write_text("", encoding="utf-8")
old("b1", AD); ok("without a line the old ad text is answered: the bug", again("b1") != [])
old("b1", AD); r = batch([P, "+20 10 6666 6666", "123"]); ok("a batch is written down, each number once, a wrong one left out", r == (200, {"saved": 1}), r)
kept_file = rows.read_text(encoding="utf-8"); ok("no number in the file", P not in kept_file and P[1:] not in kept_file, kept_file)
was = memory.load("wa", "b1")["updated"]
ok("the old ad text after a batch: silence", again("b1") == [])
ok("the time of their last message has not moved", memory.load("wa", "b1")["updated"] == was)
ok("what they write next is answered, and he knows what we wrote", ask("b1", "اه", wa) != [] and TEXT in [t for w, t in memory.load("wa", "b1")["history"]])
old("b2", "تمام"); rows.write_text("", encoding="utf-8"); memory.log_outreach([P], TEXT, now=now - 200)
ok("a short old word: silence once", again("b2") == []); ok("the same word again is theirs", again("b2") != [])
old("b3", "تمام"); batch([P]); ok("another word first: answered", ask("b3", "عايز اعرف التفاصيل", wa) != [])
old("b4", "تمام"); memory.log_outreach([P], TEXT, now=now - 7 * 3600); rows.write_text(rows.read_text(encoding="utf-8").splitlines()[-1] + "\n", encoding="utf-8")
ok("six hours later nothing is owed", again("b4") != [])
old("b5", "تمام"); rows.write_text("", encoding="utf-8"); batch([P], sent=True); server.HAND_SECONDS, hs = 0, server.HAND_SECONDS
ok("a batch already sent: no echo waited for", again("b5") != [] and memory.outreach(wa) == TEXT); server.HAND_SECONDS = hs
old("b6", AD); c6 = memory.load("wa", "b6"); c6["state"]["who"] = memory.who(P); memory.save("wa", "b6", c6, now=now - 9000); batch([P]); wa = ""
ok("a hidden number is known from the one they gave us", again("b6") == [])
import threading, urllib.request, urllib.error
srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
def post(**h):
    q = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/sent", json.dumps({"phones": [P], "text": TEXT}).encode(), {"Content-Type": "application/json", **h})
    try: return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q).status
    except urllib.error.HTTPError as e: return e.code
ok("over HTTP: only with the page's header", (post(), post(**{"X-Rounds": "1"})) == (403, 200)); srv.shutdown()
full = ["معنديش عربية", "من المعادي للشروق", "بخرج 9 الصبح وبرجع 5", "كمل معايا", "أحمد علي", "15/3/1995", "ذكر", P, "موافق"]
for i, m in enumerate(full): engine.reply("wa", "s1", m, llm_factory=lambda h: None, register_fn=lambda row: "ok", now=now - 9000 + i * 20, check=lambda c, p: False, lead={"phone": "", "wa": ""})
ok("signed up in the chat: known from then on by the number's fingerprint", memory.load("wa", "s1", now=now)["state"].get("who") == memory.who(P) and P not in memory._conv_file("wa", "s1").read_text(encoding="utf-8"), memory.load("wa", "s1", now=now)["state"])
# 30 Dec 2026: a person with a username and no number signed up in the chat, and his «موافق» came back under our message
wa = ""; old("b7", "موافق"); rows.write_text("", encoding="utf-8"); ok("no batch out: a hidden person is answered", again("b7") != [])
def last(w, text): server._last_text.clear(); return ask(w, text, "")
old("b8", "موافق"); memory.log_outreach([P], TEXT, now=now - 200)
ok("a hidden person while a batch is out: their old word is the echo", last("b8", "موافق") == []); ok("once", last("b8", "موافق") != [])
old("b9", "موافق"); ok("and a new word is answered", last("b9", "عايز اعرف التفاصيل") != [])
rows.write_text("", encoding="utf-8"); memory.log_outreach(["01077777777"], TEXT, now=now - 200); old("b10", "تمام")
server._last_text.clear(); ok("someone whose number shows and is not in the batch is answered", ask("b10", "تمام", wa="201055555555") != [])
ok("bad requests are refused", all(server.handle_sent(b)[0] == 400 for b in ({}, {"phones": [], "text": "x"}, {"phones": ["0"] * 101, "text": "x"}, {"phones": [P], "text": " "}, {"phones": P, "text": "x"})))
# 30 Dec 2026: someone who had never written gets the batch message; its empty event took the one hello, and their first real answer arrived empty and got silence
engine.is_registered, server.LOST_WAIT, server.OURS_SECONDS = (lambda c, p: True), 0, 0
def empty(who, wa="201066660001"): return ask(who, "", wa=wa)
rows.write_text("", encoding="utf-8"); memory.log_outreach(["01066660001", "01066660002", "01066660003"], TEXT, now=time.time() - 60)
ok("our message to someone new: the hello is made (WhatsApp drops it)", empty("n1") != [])
ok("their first answer arrives empty: they get it now", empty("n1") != [])
ok("never a third time", empty("n1") == [])
server.OURS_SECONDS = 20; empty("n2", "201066660002"); ok("two events of the same message: one hello", empty("n2", "201066660002") == [])
server.OURS_SECONDS = 0; memory.log_outreach(["01066660002"], TEXT, now=time.time() + 1); ok("another message of ours after the hello: silence", empty("n2", "201066660002") == [])
empty("n3", "201066660003"); ok("their answer came with its words: answered as always", ask("n3", "للاسف انا اندرويد", "201066660003") != [])
ok("and an empty event after it stays silent", empty("n3", "201066660003") == [])
empty("n4", "201055550004"); ok("nobody wrote to them: one hello, as before", empty("n4", "201055550004") == [])
print("FAILS", fails); sys.exit(bool(fails))
