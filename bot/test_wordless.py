"""26 Dec 2026: someone sent us our own reel on Instagram with no words and heard nothing. A post, photo, video or voice note with no
words is answered by Claude, on every channel, never with a ready-made line. Run: python bot/test_wordless.py"""
import json, os, tempfile
tmp = tempfile.TemporaryDirectory(); os.environ.update(HADI_DATA_DIR=tmp.name, HADI_KEY_FILE=tmp.name + "/none")
import brain, engine, memory, server
engine.CONTACT_AGAIN = float("inf")  # these tests read the answer itself; the numbers under it have their own: test_contact.py
bad = 0
def ok(name, cond, got=""):
    global bad
    bad += not cond
    print("ok  " if cond else "FAIL", name, "" if cond else got)
def writer(*replies):
    seen, left = [], list(replies)
    def factory(history):
        def turn(text, st):
            seen.append((text, dict(st), list(history))); return {"reply": left.pop(0) if len(left) > 1 else left[0], "handoff": False, "step": "talk", "says_registered": False}
        return turn
    return factory, seen
def kept(channel, sender): return memory.load(channel, sender)
CDN, IGPOST = "https://lookaside.fbsbx.com/ig_messaging_cdn/?asset_id=1&signature=x", "https://www.instagram.com/reel/AAA/"
OPEN = "أهلاً بيك في راوندز. معاك عربية وعايز تشارك مشوارك، ولا بتدوّر على مشوار؟"

# Instagram: the provider starts no automation for a shared post; its «New contact» rule tells us a minute later
f, seen = writer(OPEN)
new = {"channel": "ig", "sender": "s1", "text": None, "event": "new_contact", "name": "Nour"}
code, r = server.handle(new, llm_factory=f)
ok("Instagram, a new contact who wrote nothing: Claude opens the chat", code == 200 and OPEN in r["text"] and seen and seen[0][0] == engine.SHARED and not r["handoff"], r)
ok("...he introduces himself once, and the three buttons come with it", r["replies"][0] == brain.INTRO and r["menu"] == "1", r)
ok("the same event again: silent", server.handle(new, llm_factory=f)[1]["text"] == "" and len(seen) == 1)
g, seen2 = writer("تمام، مشوارك بيبدأ منين؟")
server.handle({"channel": "ig", "sender": "s2", "text": "السلام عليكم"}, llm_factory=g); k = len(seen2)
ok("Instagram, a new contact who did write: answered once only", server.handle({**new, "sender": "s2"}, llm_factory=g)[1]["text"] == "" and len(seen2) == k)
ok("Instagram, an empty event that is not a new contact: silent", server.handle({**new, "sender": "s3", "event": ""}, llm_factory=f)[1]["text"] == "")
ok("WhatsApp never uses that rule (we create contacts there ourselves)", server.handle({**new, "channel": "wa", "sender": "s4"}, llm_factory=f)[1]["text"] == "")
r = server.handle({**new, "channel": "fb", "sender": "s5"}, llm_factory=f)[1]
ok("Messenger: the same rule works", OPEN in r["text"], r)

# a bare link: what the provider hands us for a file (every channel), or a post pasted alone
for ch in ("wa", "fb", "ig"):
    f, seen = writer("مش بقدر أفتح الملفات هنا، اكتبلي اللي عايزه وأنا معاك.")
    r = server.handle({"channel": ch, "sender": "f1", "text": CDN}, llm_factory=f)[1]
    ok(f"{ch}: a file with no words is answered in Claude's words", "اكتبلي" in r["text"] and seen[0][0] == engine.FILE, r)
    f, seen = writer(OPEN)
    r = server.handle({"channel": ch, "sender": "f2", "text": IGPOST}, llm_factory=f)[1]
    ok(f"{ch}: a post pasted alone is a share, not a file", OPEN in r["text"] and seen[0][0] == engine.SHARED, r)
ok("the link itself is not kept, what happened is", kept("ig", "f2")["history"][0] == ("c", engine.SHARED) or list(kept("ig", "f2")["history"][0]) == ["c", engine.SHARED], kept("ig", "f2")["history"])

# in the middle of signing up, a voice note is not taken for the answer
f, seen = writer("مش بقدر أسمع ريكوردات هنا، اكتبلي اسمك.")
conv = memory.load("wa", "g1"); conv["state"].update(greeted=True, reg={"stage": "name"}, slots={"role": "partner", "from": "الشروق", "to": "المعادي", "time": "7"}); conv["history"] = [("h", "اسمك إيه؟")]
memory.save("wa", "g1", conv)
r = server.handle({"channel": "wa", "sender": "g1", "text": CDN}, llm_factory=f)[1]
ok("a voice note instead of the name: the sign-up stays where it was, no buttons", kept("wa", "g1")["state"]["reg"] == {"stage": "name"} and "اسمك" in r["text"] and r["menu"] == "0" and brain.INTRO not in r["replies"], r)

# the rails hold here too
f, seen = writer("الاشتراك بـ 200 جنيه بس.", OPEN)
r = server.handle({"channel": "ig", "sender": "h1", "text": IGPOST}, llm_factory=f)[1]
ok("a refused reply is written again, with the reason", len(seen) == 2 and seen[1][1].get("blocked") and "200" not in r["text"] and OPEN in r["text"], r)
f, seen = writer("الاشتراك بـ 200 جنيه بس.")
r = server.handle({"channel": "ig", "sender": "h2", "text": IGPOST}, llm_factory=f)[1]
ok("refused twice: the owner's hello, never silence", r["text"] == engine.LOST_HELLO, r)
f, seen = writer("مش بقدر أفتح الملفات هنا.")
conv = memory.load("wa", "h3"); conv["state"].update(greeted=True, handoff="complaint"); conv["history"] = [("h", "حد هيكلمك")]; memory.save("wa", "h3", conv)
ok("a chat a person took over: silent", server.handle({"channel": "wa", "sender": "h3", "text": CDN}, llm_factory=f)[1]["text"] == "" and not seen)
ok("a sticker: still silent", server.handle({"channel": "wa", "sender": "h4", "text": "https://x.test/original_1.webp"}, llm_factory=f)[1]["text"] == "" and not seen)
server.ALLOW = {"me"}
ok("test mode: nobody else is answered", server.handle({**new, "sender": "h5"}, llm_factory=f)[1]["text"] == "")
server.ALLOW = set()

# what Claude is told
bodies = []
class Res:
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def read(self): return json.dumps({"content": [{"type": "tool_use", "input": {"reply": OPEN}}]}).encode()
keep = engine.urllib.request.urlopen; engine.urllib.request.urlopen = lambda req, timeout=0: (bodies.append(json.loads(req.data)), Res())[1]
engine.make_llm("k", [])(engine.SHARED, brain.new_state() if hasattr(brain, "new_state") else memory.load("ig", "zz")["state"])
engine.urllib.request.urlopen = keep
ok("Claude is told what happened and not to guess what the post says", engine.WORDLESS[engine.SHARED] in bodies[0]["messages"][0]["content"].replace("\\", ""), bodies[0]["messages"][0]["content"][:600])
print("FAILS", bad)
