"""Checks for server.py: auth, validation, test mode, replies and handoff log. Run: python bot/test_server.py"""
import json, os, sys, tempfile, threading, urllib.request, urllib.error
d = tempfile.mkdtemp(); os.environ.update(HADI_DATA_DIR=d, HADI_TOKEN="test-secret", HADI_KEY_FILE=d + "/none", HADI_PORT="0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine, server
engine.CONTACT_AGAIN = float("inf")  # these tests read the answer itself; the numbers under it have their own: test_contact.py
from http.server import ThreadingHTTPServer
fails = 0
def ok(name, cond, extra=""):
    global fails
    if not cond: fails += 1
    print(("ok   " if cond else "FAIL ") + name, extra if not cond else "")
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
def call(body, token="test-secret", path="/reply", raw=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=raw if raw is not None else json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **({"X-Hadi-Token": token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
m = {"channel": "wa", "sender": "c1", "text": "السلام عليكم"}
ok("no token refused", call(m, token=None)[0] == 401)
ok("wrong token refused", call(m, token="nope")[0] == 401)
ok("bad channel refused", call({**m, "channel": "sms"})[0] == 400)
ok("missing sender refused", call({**m, "sender": ""})[0] == 400)
ok("not json refused", call(None, raw=b"hello")[0] == 400)
ok("huge body refused", call({**m, "text": "a" * 9000})[0] == 400)
ok("other path 404", call(m, path="/x")[0] == 404)
c, r = call(m)
ok("greeting answered", c == 200 and "أنا هادي" in r["text"] and len(r["replies"]) == 2 and r["handoff"] is False, r)
ok("replies joined by blank line", r["text"] == "\n\n".join(r["replies"]))
c, r = call({**m, "text": "   "})
ok("empty text gives empty reply", c == 200 and r["text"] == "")
call({**m, "text": "عايز اكلم حد"}); c, r = call({**m, "text": "لا عايز اكلم حد"})
ok("handoff flagged", r["handoff"] is True, r)
rows = [json.loads(x) for x in open(d + "/handoffs.jsonl", encoding="utf-8")]
ok("handoff logged with 3-line summary, no sender id", len(rows) == 1 and len(rows[0]["summary"]) == 3 and "sender" not in rows[0], rows)
c, r = call({"channel": "wa", "sender": "lead1", "text": "بخرج 7 وبرجع 5", "lead": {"ref": "abc234", "early": "1", "matched": ""}})
ok("campaign answer over HTTP: noted, no link and no repeated congratulation, no buttons", c == 200 and "سجّلت ميعادك" in r["text"] and "مبروك" not in r["text"] and "http" not in r["text"] and r["menu"] == "0" and r["handoff"] is False, r)
c, r = call({"channel": "wa", "sender": "lead2", "text": "بخرج 7 وبرجع 5", "lead": {"ref": "", "early": "", "matched": ""}})
ok("empty lead fields (a contact we did not import): normal Hadi", c == 200 and "سجّلت ميعادك" not in r["text"], r)
two = {"channel": "wa", "sender": "lead3", "text": "ميعاد الخروج: 8:00 ص\nميعاد الرجوع: 4:00 م", "lead": {"ref": "abd234", "early": "0", "matched": "1"}, "name": "كابتن \"تجربة\""}
c, r = call(two)
ok("campaign answer on two lines (24 Dec): noted, no link, no sign-up question", c == 200 and "سجّلت ميعادك" in r["text"] and "http" not in r["text"] and "؟" not in r["text"], r)
kept = [json.loads(x) for x in open(d + "/campaign.jsonl", encoding="utf-8")][-1]
ok("both times are saved with the person's code", kept["ref"] == "abd234" and "8:00" in kept["text"] and "4:00" in kept["text"], kept)
raw = json.dumps({**two, "sender": "lead4", "name": ""}, ensure_ascii=False).replace("\\n", "\n").encode()
c, r = call(None, raw=raw)
ok("the same message with its line break not encoded is understood too", b"\n" in raw and c == 200 and "سجّلت ميعادك" in r["text"], r)
# 24 Dec, a real customer: the first message from an ad reached the provider with no text, and nobody answered her.
import time
server.LOST_WAIT = 0.3
HELLO = server.engine.LOST_HELLO
for i, empty in enumerate((None, "", "{{last_input_text}}")):
    c, r = call({**m, "sender": f"nul{i}", "text": empty})
    ok(f"a first message that arrives empty ({empty!r}): Hadi opens the chat", c == 200 and r["text"] == HELLO and r["menu"] == "0" and not r["handoff"], r)
ok("a second empty event in that chat: silent", call({**m, "sender": "nul0", "text": None})[1]["text"] == "")
r = call({**m, "sender": "nul0", "text": "من الشروق للمعادي الساعة 8"})[1]
ok("the answer to that hello is understood, and he does not introduce himself again", r["text"] and "أنا هادي" not in r["text"] and "منين" not in r["text"], r)
ok("a woman's name: the hello speaks to a woman", "قوليلي رايحة منين" in call({**m, "sender": "nul5", "text": None, "name": "Mona"})[1]["text"])
box = {}
th = threading.Thread(target=lambda: box.update(call({**m, "sender": "nul6", "text": None})[1])); th.start(); time.sleep(0.1)
r = call({**m, "sender": "nul6"})[1]; th.join()
ok("the text follows a moment later: answered once, by the normal greeting only", "أنا هادي" in r["text"] and box["text"] == "", (r, box))
call({**m, "sender": "old1"}); ok("a message we send in a running chat (no customer text): silent", call({**m, "sender": "old1", "text": "{{last_input_text}}"})[1]["text"] == "")
ok("Messenger and Instagram: an empty event stays silent", call({**m, "channel": "ig", "sender": "nul7", "text": None})[1]["text"] == "")
keep, server.engine.is_registered = server.engine.is_registered, lambda c, p: p == "01099999999"
r = call({**m, "sender": "nul8", "text": None, "lead": {"phone": "", "wa": "201099999999"}})[1]
ok("already registered: told so, not asked for the trip", "تسجيلك وصل" in r["text"] and "منين" not in r["text"], r)
server.engine.is_registered = keep
server.ALLOW = {"me"}; ok("test mode: an empty first message from others stays silent", call({**m, "sender": "nul9", "text": None})[1]["text"] == ""); server.ALLOW = set()
long = {**m, "sender": "own2", "text": "التطبيق بيشتغل ازاي بالظبط"}
ok("first time answered", call(long)[1]["text"] != "")
ok("same long text again (we replied from the app): silent", call(long)[1]["text"] == "")
server._last_text.clear()
ok("the same long text after a restart: still silent", call(long)[1]["text"] == "")
short = {**m, "sender": "own3", "text": "تمام"}
call(short); ok("the same short text seconds later (the app's greeting echo): silent", call(short)[1]["text"] == "")
k = "wa:own3"; server._last_text[k] = (server._last_text[k][0], server._last_text[k][1] - 300)
ok("the same short text minutes later is a real message: answered", call(short)[1]["text"] != "")
st = "https://manybot-files.s3.eu-central-1.amazonaws.com/1/wa/2026/12/22/original_ab12.webp"
ok("a sticker (bare .webp link): silent, no handoff", call({**m, "sender": "med1", "text": st})[1] == {"text": "", "replies": [], "handoff": False, "menu": "0", "followup": "0"})
ok("emoji only: silent", call({**m, "sender": "med1", "text": "👍🙏"})[1]["text"] == "")
ph = st.replace(".webp", ".jpg")
r = call({**m, "sender": "med2", "text": ph})[1]  # what Claude writes about it: test_wordless.py. Here there is no key, so Claude is down
ok("a photo or voice note opens the chat, Claude down: the owner's hello, no handoff", r["text"] == HELLO and not r["handoff"] and r["menu"] == "1", r)
call({**m, "sender": "med4"}); r = call({**m, "sender": "med4", "text": ph})[1]
ok("the same in a running chat, Claude down: the plain line", r["text"] == server.engine.NO_MEDIA and not r["handoff"], r)
ok("more files right after: silent", call({**m, "sender": "med2", "text": ph.replace("ab12", "cd34")})[1]["text"] == "")
ok("a link inside a sentence still goes to Hadi", call({**m, "sender": "med3", "text": "ده اللينك " + ph + " شوفه"})[1]["text"] != "")
gr = call({**m, "sender": "menu1", "text": "السلام عليكم"})[1]
ok("first greeting: the opening buttons are asked for", gr["menu"] == "1" and "هادي" in gr["text"], gr)
b = call({**m, "sender": "menu1", "text": "معايا عربية"})[1]
ok("a button's text is understood and the buttons are not shown again", b["menu"] == "0" and "منين" in b["text"], b)
call({**m, "sender": "menu2", "text": "السلام عليكم"})
fw = call({**m, "sender": "menu4", "text": "السلام عليكم، انا محتاجة اعرف التفاصيل"})[1]
ok("a woman gets the opening buttons too", fw["menu"] == "1" and "بيكي" in fw["text"], fw)
q = call({**m, "sender": "menu2", "text": "عندي سؤال"})[1]
ok("the question button: invites the question, no handoff, no buttons", q["text"] == "اتفضل، اسأل وأنا معاك." and not q["handoff"] and q["menu"] == "0", q)
said = call({**m, "sender": "menu3", "text": "انا معايا عربية ورايح من مدينة نصر للتجمع"})[1]
ok("someone who already said what they want gets no buttons", said["menu"] == "0", said)
server.PAIR = "hadi-test-1"
ok("the pairing code starts a tester's chat from zero", call({**m, "sender": "menu1", "text": "hadi-test-1"})[1]["text"] == server.PAIRED)
again = call({**m, "sender": "menu1", "text": "السلام عليكم"})[1]
ok("after that the first greeting and its buttons come again", again["menu"] == "1" and "هادي" in again["text"], again)
ok("every button fits WhatsApp's 20 characters", all(len(x) <= 20 for x in server.engine.brain.MENU))
server.ALLOW = {"me"}
ok("test mode: others get nothing", call({**m, "sender": "c2"})[1]["text"] == "")
ok("test mode: allowed contact answered", "هادي" in call({**m, "sender": "me"})[1]["text"])
server.PAIR = "hadi-test-1"
ok("wrong pairing text: still silent", call({**m, "channel": "ig", "sender": "t1", "text": "hadi-test-2"})[1]["text"] == "")
ok("pairing code lets a tester in", call({**m, "channel": "ig", "sender": "t1", "text": "Hadi-Test-1"})[1]["text"] == server.PAIRED)
ok("paired tester is answered after that", "هادي" in call({**m, "channel": "ig", "sender": "t1"})[1]["text"])
ok("tester saved to file", "t1" in open(d + "/testers.txt").read())
server.PAIR = ""
server.OPEN = {"fb"}
ok("open channel answers everyone", call({**m, "channel": "fb", "sender": "x9"})[1]["text"] != "")
ok("the other channels stay in test mode", call({**m, "channel": "wa", "sender": "x9"})[1]["text"] == "")
server.OPEN = set()
server.ALLOW = set(); server.TOKEN = ""
ok("no secret configured refuses all", call(m, token="")[0] == 401)
print("FAILS", fails)
