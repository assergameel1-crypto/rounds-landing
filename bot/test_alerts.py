"""Who in the team is told, and when (owner, 29 Dec 2026): technical -> Essam and Asser, customer service -> Younes."""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alerts, brain, engine, memory, server
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name); engine.CONTACT_AGAIN = float("inf")
T = 1_800_000_000
def turn(reply="تمام.", **kw): return lambda history: (lambda t, st: dict({"reply": reply, "handoff": False, "step": "just_reply", "says_registered": False}, **kw))
def say(who, text, at=T, llm=None, lead={"wa": "201011112222"}, name="يوسف", found=True, ch="wa"):
    return engine.reply(ch, who, text, llm_factory=llm or turn(), now=at, lead=lead, name=name, check=lambda c, p: found)
def fresh(): alerts.write([])
kinds = lambda: [r["kind"] for r in alerts.rows()]

NOTE = "بيبحث من الشروق لمصر الجديدة وبيظهرله إن النقطتين أقل من 50 متر"
fresh(); say("y", "هو كاتب لا يمكن ان تكون نقطه الانطلاق و الوجهة اقل من ٥٠ متر", llm=turn(team="tech", team_note=NOTE)); r = alerts.rows()
ok("a fault in the app is technical", kinds() == ["tech"] and r[0]["issue"] == NOTE and "01011112222" in r[0]["who"] and "يوسف" in r[0]["who"] and "٥٠" in r[0]["said"], r)
say("y", "انا عامل الاولى الشروق والتانيه مصر الجديده", T + 60, turn(team="tech", team_note=NOTE)); ok("the same matter is not sent twice", kinds() == ["tech"], alerts.rows())
say("y", "وكمان كود التأكيد مش بيوصل", T + 90, turn(team="tech", team_note="كود التأكيد مش بيوصله")); ok("a new one is", kinds() == ["tech", "tech"], alerts.rows())
say("y", "لسه نفس المشكلة", T + 7 * 3600, turn(team="tech", team_note="كود التأكيد مش بيوصله")); ok("and the same one again after hours", len(kinds()) == 3, alerts.rows())
fresh(); say("q", "ينفع ادفع بفودافون كاش", llm=turn(unknown=True)); ok("a question with no answer goes to customer service, marked or not", kinds() == ["care"], alerts.rows())
fresh(); say("a", "الاشتراك بكام", llm=turn("سعر الاشتراك لسه ما اتعلنش.")); say("a", "شكرا", T + 60); ok("what Hadi answers himself bothers nobody", kinds() == [], alerts.rows())
fresh(); say("c", "انا متضايق منكم", llm=turn(handoff=True, reason="متضايق من التأخير")); ok("a complaint goes to customer service", kinds() == ["care"] and "التأخير" in alerts.rows()[0]["issue"], alerts.rows())
fresh(); say("d", "الحقوني انا في خطر"); ok("danger goes out as danger", kinds() == ["danger"], alerts.rows())
fresh(); say("h", "التطبيق واقف", lead={"wa": ""}, found=None, llm=turn(team="tech", team_note="التطبيق واقف")); ok("a hidden number is said to be hidden", "مخفي" in alerts.rows()[0]["who"], alerts.rows())
say("h", "01099998888", T + 60, lead={"wa": ""}, found=False); ok("the number, once written, follows", len(kinds()) == 2 and "01099998888" in alerts.rows()[1]["who"] and alerts.rows()[1]["issue"] == "التطبيق واقف", alerts.rows())
say("h", "تمام", T + 120, lead={"wa": ""}, found=None); ok("once", len(kinds()) == 2, alerts.rows())
seen = []
def lies(history): return lambda t, st: seen.append(st.get("blocked")) or {"reply": "وصّلت المشكلة للفريق التقني." if len(seen) == 1 else "ممكن تقولي بيظهرلك إيه؟", "handoff": False, "step": "just_reply", "says_registered": False}
fresh(); out = say("l", "في مشكلة", llm=lies); ok("he cannot say the team was told when nobody is", seen == [None, "nobody told"] and "للفريق" not in str(out["replies"]) and not kinds(), (seen, out["replies"]))
ok("and may when it is", "وصّلت" in str(say("l2", "التطبيق بيقفل", llm=turn("وصّلت المشكلة للفريق التقني.", team="tech", team_note="بيقفل"))["replies"]))
got = {}
real = engine.urllib.request.urlopen
class Res:
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def read(s): return json.dumps({"content": [{"type": "tool_use", "input": {"reply": "تمام."}}]}).encode()
def catch(req, timeout=0): got["body"] = json.loads(req.data); return Res()
engine.urllib.request.urlopen = catch
engine.make_llm("k", [])("تمام", dict(brain.new_state(), told_team={"tech": {"at": T, "note": "بيقفل", "phone": True}}))
engine.urllib.request.urlopen = real
ok("Claude is told what the team knows already", "الفريق عنده خبر" in got["body"]["messages"][0]["content"] and "بيقفل" in got["body"]["messages"][0]["content"])

# ---- his words: only the message the alert is about (owner, 29 Dec 2026) ----
OLD = [("c", "دينتي"), ("h", "تمام"), ("c", "اي مكان بين الشروق وبدر ومدينتي مفيش مشكلة")]
W1 = "عربيتي اسبرانزا 620 2007 ومش لاقي اضافة اسبرانزا في الاختيارات"
ok("a clear message goes alone", engine.his_words(OLD, W1) == f"«{W1}»", engine.his_words(OLD, W1))
ok("a very short one brings the one before it", engine.his_words([("c", "الكود مش بيوصلني خالص")], "برضه") == "«الكود مش بيوصلني خالص» «برضه»")
ok("a long one is cut and still closed", engine.his_words([], "ك" * 500).endswith("»") and len(engine.his_words([], "ك" * 500)) <= 200)
ok("no words at all", engine.his_words([], "") == "")

# ---- photos and voice notes ----
server.ALLOW.clear(); server.engine.is_registered = lambda c, p: True
def file(who, url): return server.handle({"channel": "wa", "sender": who, "text": url, "lead": {"wa": "201011112222"}, "name": "يوسف"}, llm_factory=turn("معلش، اكتبلي اللي عايزه."))[1]
P, V = "https://files.test/a/photo_1.jpg", "https://files.test/a/voice.ogg"
fresh(); r = file("m", P); x = alerts.rows()
ok("a photo goes to customer service at once, as a link, and Hadi still answers", kinds() == ["care"] and P in x[0]["said"] and r["replies"], (x, r))
file("m", P); ok("the same one again is not sent again", len(kinds()) == 1, alerts.rows())
file("m", V); ok("a voice note a second later is, although Hadi stays quiet", len(kinds()) == 2 and V in alerts.rows()[1]["said"], alerts.rows())
import time as _t
say("m", "بيقولي النقطتين اقل من 50 متر", _t.time(), turn(team="tech", team_note=NOTE)); x = alerts.rows()[-1]
ok("it is a fault after all: Essam and Asser get the photo and the voice note with it", x["kind"] == "tech" and P in x["said"] and V in x["said"] and "50 متر" in x["said"], x)
file("m", P.replace("_1", "_2")); x = alerts.rows()[-1]; ok("a photo after that goes to them, with what it is about", x["kind"] == "tech" and "_2" in x["said"] and P not in x["said"] and x["issue"].startswith(NOTE), x)
n = len(kinds()); [file("m", P.replace("_1", f"_{i}")) for i in range(3, 12)]; ok("not more than five a day from one chat", len(kinds()) == n + 2, len(kinds()) - n)
fresh(); file("s", "https://files.test/a/s.webp"); file("s", "https://www.instagram.com/reel/AAA/"); ok("a sticker or a shared post is not forwarded", kinds() == [], alerts.rows())
long = "https://lookaside.test/?" + "x" * 600; ok("a link that does not fit is counted, never cut", alerts.with_media([P, long], "كلام") == P + " (+1 في المحادثة) | كلام", alerts.with_media([P, long], "كلام"))
ok("the whole message stays inside the template", len(alerts.with_media([P.replace("_1", "_" + "y" * 90)] * 5, "ك" * 400)) <= alerts.SAID)

# ---- photos he can read ----
import base64, io, photos
JPG, asked = b"\xff\xd8\xff\xe0" + b"0" * 50, []
photos.fetch = lambda url: JPG
W = "https://manychatuserdomainold.com/1/wa/1/12/29/{}.jpeg"
def eyes(**kw):  # Claude, with the photo in front of him
    def factory(history):
        def t(text, st, look=None):
            asked.append((text, look)); return dict({"reply": "شايفها، ثانية واحدة.", "handoff": False, "step": "talk", "says_registered": False}, **kw)
        return t
    return factory
def photo(who, n, llm=None, ch="wa", url=None): return server.handle({"channel": ch, "sender": who, "text": url or W.format(n), "lead": {"wa": "201011112222"}, "name": "يوسف"}, llm_factory=llm or eyes())[1]
SEEN = "شاشة البحث وفيها: نقطة الانطلاق والوجهة ضمن مسافة أقل من 50 متراً"
fresh(); r = photo("p1", "a", eyes(team="tech", team_note="رسالة: أقل من 50 متراً", seen=SEEN)); x = alerts.rows()
ok("a screenshot of a fault goes straight to Essam and Asser, with the photo", kinds() == ["tech"] and W.format("a") in x[0]["said"] and "50 متراً" in x[0]["issue"] and r["replies"], (x, r))
ok("Claude was given the photo itself", asked[-1] == (engine.PHOTO, ("image/jpeg", base64.b64encode(JPG).decode())), asked[-1][0])
hist = memory.load("wa", "p1")
ok("the chat keeps what was in it, not the photo", SEEN in hist["history"][0][1] and "look" not in json.dumps(hist) and base64.b64encode(JPG).decode() not in json.dumps(hist), hist["history"])
r = photo("p1", "b", eyes(team="tech", team_note="خريطة فاضية", seen="خريطة")); ok("a second one sent with it: read, forwarded, and not answered twice", len(kinds()) == 2 and W.format("b") in alerts.rows()[1]["said"] and not r["replies"], (alerts.rows(), r))
server._last_media["wa:p1"] -= server.PHOTOS_TOGETHER + 1; r = photo("p1", "c", eyes(seen="شاشة رحلاتي")); ok("a minute later it is a message like any other", r["replies"] and len(kinds()) == 2, r)
n = len(asked); r = photo("p1", "c"); ok("the same photo repeated by the provider: nothing", len(asked) == n and not r["replies"], r)
fresh(); photo("p2", "a", eyes(seen="شاشة الاشتراك")); ok("a photo with a question he answered bothers nobody", kinds() == [], alerts.rows())
fresh(); photo("p3", "a", eyes(unknown=True, seen="ورقة")); ok("one he has no answer to goes to Younes", kinds() == ["care"], alerts.rows())
fresh(); photo("p4", "a", eyes(handoff=True, seen="عربية بعد حادثة", team_note="عمل حادثة")); ok("danger in a photo goes to all three", kinds() == ["danger"], alerts.rows())
fresh(); photo("p5", "a", eyes(seen="رقمه 01099998888")); ok("a number seen in a photo is not kept", "01099998888" not in json.dumps(memory.load("wa", "p5")["history"]))
def broken(history):
    def t(text, st, look=None): raise RuntimeError("Claude 529")
    return t
fresh(); r = photo("p6", "a", broken); ok("Claude is down: Younes gets it unread, and the customer is answered", kinds() == ["care"] and W.format("a") in alerts.rows()[0]["said"] and r["replies"], (alerts.rows(), r))
photos.fetch = lambda url: (_ for _ in ()).throw(OSError("timeout")); fresh(); r = photo("p7", "a"); ok("the photo does not open: the same", kinds() == ["care"] and r["replies"] and asked[-1] == (engine.FILE, None), (alerts.rows(), asked[-1][0]))
photos.fetch = lambda url: b"<html>login</html>"; ok("a page is not a photo", photos.read(W.format("z")) is None)
photos.fetch = lambda url: b"\xff\xd8\xff" + b"0" * photos.MAX_BYTES; ok("a very large file is not opened", photos.read(W.format("z")) is None)
tried = []; photos.fetch = lambda url: tried.append(url) or JPG
bad = ["https://evil.test/x.jpg", "https://manychatuserdomainold.com.evil.test/x.jpg", "http://manychatuserdomainold.com/x.jpg", "https://manychatuserdomainevil.com/x.jpg", "https://evil.test/https://lookaside.fbsbx.com/x.jpg", "https://169.254.169.254/x.jpg", "https://manychatuserdomainold.com@evil.test/x.jpg"]
ok("an address somebody typed is never opened", all(photos.read(u) is None for u in bad) and not tried, tried)
fresh(); photo("p8", 0, url=bad[0]); ok("it is passed on with a warning", kinds() == ["care"] and "بحذر" in alerts.rows()[0]["issue"], alerts.rows())
fresh(); photo("p9", 0, url=W.format("v").replace(".jpeg", ".ogg")); ok("a voice note is not opened, it goes to Younes", not tried and kinds() == ["care"] and "فويس" in alerts.rows()[0]["issue"], (tried, alerts.rows()))
fresh(); photo("i1", 0, eyes(team="tech", team_note="خطأ", seen="خطأ"), ch="ig", url="https://lookaside.fbsbx.com/ig_messaging_cdn/?asset_id=1&signature=x"); ok("Instagram: an address with no file type is opened to see", kinds() == ["tech"] and tried, alerts.rows())
try: photos._SameHouse().redirect_request(None, None, 302, "", {}, "https://evil.test/x.jpg"); moved = True
except engine.urllib.error.URLError: moved = False
ok("a redirect to another address is refused", not moved)
conv = memory.load("wa", "p10"); conv["state"]["handoff"] = "asked for a person"; memory.save("wa", "p10", conv)
fresh(); r = photo("p10", "a"); ok("a person has the chat: the photo still goes to them, Hadi stays quiet", kinds() == ["care"] and not r["replies"], (alerts.rows(), r))
conv = memory.load("wa", "p11"); conv["state"]["muted"] = True; memory.save("wa", "p11", conv)
fresh(); tried.clear(); r = photo("p11", "a"); ok("a muted chat: not opened, not forwarded", not tried and kinds() == [] and not r["replies"], (tried, alerts.rows()))
engine.urllib.request.urlopen = catch; engine.make_llm("k", [])(engine.PHOTO, brain.new_state(), ("image/png", "QUJD")); engine.urllib.request.urlopen = real
c = got["body"]["messages"][0]["content"]
ok("what is sent to Claude: the image, then the words", c[0] == {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "QUJD"}} and c[1]["type"] == "text" and "وانت شايفها" in c[1]["text"], c)

# ---- sending ----
sent = []
out_ = lambda p, r: sent.append((p, r["kind"]))
fresh(); alerts.add("tech", "x", "y", "z", now=T)
ok("not set up: nothing goes, nothing is lost", alerts.pump(T, out_) == 0 and not sent and kinds() == ["tech"])
ok("not set up: he is not told to promise it", "وصّلت المشكلة للفريق التقني" not in engine.system_prompt())
keyf = Path(tmp.name) / "k"; keyf.write_text("1:abc")
os.environ.update(HADI_TEAM_TECH="11, 12", HADI_TEAM_CARE="21", HADI_ALERT_FLOW="content1", HADI_ALERT_KEY_FILE=str(keyf))
ok("set up: he says so to the customer", "وصّلت المشكلة للفريق التقني" in engine.system_prompt())
alerts.pump(T, out_); ok("technical: Essam and Asser", sent == [("11", "tech"), ("12", "tech")], sent)
alerts.pump(T + 60, out_); ok("once each", len(sent) == 2, sent)
sent.clear(); alerts.add("care", "x", "س", "z", now=T + 100); alerts.pump(T + 100, out_); ok("customer service: Younes alone", sent == [("21", "care")], sent)
sent.clear(); alerts.add("danger", "x", "خ", "z", now=T + 200); alerts.pump(T + 200, out_); ok("danger: all three", sorted(p for p, _ in sent) == ["11", "12", "21"], sent)
sent.clear(); alerts.add("care", "x", "1", "z", now=T + 300); alerts.add("care", "x", "2", "z", now=T + 300)
alerts.pump(T + 300, out_); one = len(sent); alerts.pump(T + 320, out_); ok("two at once to one person go apart, so one does not overwrite the other", (one, len(sent)) == (1, 2), (one, sent))
def down(p, r): raise RuntimeError("provider 500")
sent.clear(); alerts.add("care", "x", "3", "z", now=T + 400); alerts.pump(T + 400, down); alerts.pump(T + 420, out_); mid = len(sent); alerts.pump(T + 600, out_)
ok("the provider was down: tried again later", (mid, len(sent)) == (0, 1), (mid, sent))
sent.clear(); alerts.add("care", "x", "4", "z", now=T + 700); alerts.pump(T + 700 + 2 * 86400, out_); ok("two days late is not news", not sent, sent)
calls = []; keep = alerts.call; alerts.call = lambda p, b: calls.append((p, b)); alerts.send("11", alerts.add("tech", "يوسف\n010", "سطر\nتاني", "", now=T)); alerts.call = keep
f = {x["field_name"]: x["field_value"] for x in calls[0][1]["fields"]}
ok("fields first, then the automation; no line breaks and nothing empty", [c[0] for c in calls] == ["/subscriber/setCustomFields", "/sending/sendFlow"] and calls[1][1] == {"subscriber_id": 11, "flow_ns": "content1"} and all(v and "\n" not in v for v in f.values()), calls)

# ---- one of the team writes back ----
N = _t.time(); alerts._last.clear()
fresh(); say("cust", "الخريطة فاضية", N, turn("وصّلت المشكلة للفريق التقني.", team="tech", team_note="الخريطة فاضية معاه")); alerts.pump(N + 60, lambda p, r: None); row = alerts.rows()[0]
ok("once sent, the name stays and the number does not", row["who"] == "يوسف" and "01011112222" not in json.dumps(row), row)
heard = []
def says(about, reply): return lambda content: heard.append(content) or {"about": about, "reply": reply}
before = len(alerts.rows()); out = engine.reply("wa", "11", "ده مين وايه المشكلة", llm_factory=turn(), now=N + 90, ask=says("alert", "يوسف، الخريطة بتطلعله فاضية."))
ok("Essam asks about an alert: answered as a colleague, no hello, no customer-service numbers", out["replies"] == ["يوسف، الخريطة بتطلعله فاضية."] and not out["events"], out)
ok("Hadi has the alert and the customer's own chat in front of him", "الخريطة فاضية معاه" in heard[0] and "العميل: الخريطة فاضية" in heard[0] and "ده مين" in heard[0], heard[0])
ok("nobody is told, and no customer chat is opened for him", len(alerts.rows()) == before and memory.load("wa", "11")["history"] == [], alerts.rows())
out = engine.reply("wa", "11", "تمام هشوفها", now=N + 120, ask=says("alert", None)); ok("«هشوفها» needs no answer", out["replies"] == [] and "ده مين" in heard[-1], out)
out = engine.reply("wa", "11", "العميل في خطر؟", now=N + 130, ask=says("alert", "لا، دي مشكلة خريطة بس.")); ok("a word like danger from him is a question, not a report", out["replies"] and len(alerts.rows()) == before, out)
out = engine.reply("wa", "12", "التطبيق بيقفل معايا", llm_factory=turn(team="tech", team_note="بيقفل"), now=N + 140, ask=says("customer", None), lead={"wa": "201286049999"}, check=lambda c, p: True); ok("Asser tries him as a customer: treated as one", out["replies"] and len(alerts.rows()) == before + 1, out)
def off(content): raise RuntimeError("Claude 529")
ok("Claude is down: as before", engine.reply("wa", "11", "مين ده", llm_factory=turn(), now=N + 150, ask=off, check=lambda c, p: True)["replies"])
n = len(heard); engine.reply("wa", "21", "صباح الخير", llm_factory=turn(), now=N + 160, ask=says("alert", "x"), check=lambda c, p: True); engine.reply("wa", "cust", "شكرا", llm_factory=turn(), now=N + 170, ask=says("alert", "x"), check=lambda c, p: True)
engine.reply("wa", "11", "صباح الخير", llm_factory=turn(), now=N + 3 * 86400, ask=says("alert", "x"), check=lambda c, p: True); ok("one of us with no recent alert, and a customer: the usual way", len(heard) == n, heard[n:])
engine.urllib.request.urlopen = catch; engine.make_colleague_llm("k")("اهلا"); engine.urllib.request.urlopen = real
ok("the request is well formed", got["body"]["tools"][0]["name"] == "hadi_colleague" and got["body"]["messages"][0]["content"] == "اهلا", got["body"])
fresh()

server.ALLOW.clear()
ok("«تم الاستلام» from one of us is not answered", server.handle({"channel": "wa", "sender": "11", "text": "تم الاستلام"})[1]["replies"] == [])
print("FAILS", fails); sys.exit(bool(fails))
