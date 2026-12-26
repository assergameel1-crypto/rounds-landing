"""One message to someone who wrote on WhatsApp and did not finish signing up (owner, 2026-12-25)."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory, nudge, server
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
T, M = 1_800_000_000, 60
saved = []
def say(who, text, at, ch="wa"): return engine.reply(ch, who, text, llm_factory=lambda h: None, now=T + at * M, register_fn=lambda p: saved.append(p) or "ok", check=lambda c, p: False)
WA = {"phone": "", "wa": "201099999999"}
def send(who, at, found=False, ch="wa"): return engine.nudge(ch, who, lead=WA, now=T + at * M, check=lambda c, p: found)
TEXT = "سكتك من الشروق للمعادي عندنا. نكمّل تسجيلك هنا؟"
writer = lambda text, go=True: (lambda history: (lambda: {"send": go, "text": text}))
def prep(at, text=TEXT, go=True): return nudge.prepare(23, writer(text, go), now=T + at * M)

for i, t in enumerate(["بدور على مشوار", "الشروق", "المعادي", "الساعة 8 وارجع 4"]): say("a", t, i * 0.3)
ok("nothing prepared: nothing sent", send("a", 60) == "")
ok("one message prepared", prep(60)["ready"] == 1)
ok("sent once", send("a", 61) == TEXT and send("a", 62) == "")
r = say("a", "اه", 63); ok("yes: straight to the name", r["replies"] == [brain.REG_ASK["name"]], r["replies"])
ok("no second one within the week", prep(120)["ready"] == 0)

say("b", "بدور على مشوار", 0); prep(30); say("b", "الشروق", 31); ok("wrote again after it was prepared: not sent", send("b", 45) == "")
say("c", "بدور على مشوار", 0); prep(60); ok("registered meanwhile: silence, and remembered", send("c", 61, found=True) == "" and memory.load("wa", "c", now=T + 62 * M)["state"]["registered"])
say("d", "بدور على مشوار", 0); prep(60); ok("could not check: silence", send("d", 61, found=None) == "")
say("e", "بدور على مشوار", 0); say("e", "وقف الرسايل", 1); prep(60); ok("asked us to stop: never", send("e", 61) == "")
say("f", "انتو نصابين", 0); prep(60); ok("with the team: never", send("f", 61) == "")
say("g", "بدور على مشوار", 0); prep(5); ok("talking right now: left alone", send("g", 6) == "")
say("h", "نسجل ازاي", 0, "ig"); prep(60); ok("instagram is not part of this round", send("h", 61, ch="ig") == "")
say("i", "بدور على مشوار", 0); ok("Hadi judges it closed: nothing", prep(60, go=False)["ready"] == 0 and send("i", 61) == "")
say("j", "بدور على مشوار", 0); ok("a link or a refused line never goes out", prep(60, "سجل من هنا https://x.co")["ready"] == 0)
say("k", "بدور على مشوار", 0); prep(26 * 60); ok("past the free day: not prepared", send("k", 26 * 60 + 1) == "")

for i, t in enumerate(["بدور على مشوار", "الشروق", "المعادي", "الساعة 8 وارجع 4", "اه سجلني انت هنا", "محمد علي"]): say("s", t, i)
st = memory.load("wa", "s", now=T + 9 * M)["state"]; ok("stopped at the birth date: that is what the message must ask", "تاريخ" in engine.nudge_ask(st), st.get("reg"))
prep(60); send("s", 61); r = say("s", "15/3/1995", 62); st = memory.load("wa", "s", now=T + 63 * M)["state"]
ok("the answer carries the sign-up on from there", st["reg"] and st["reg"].get("birth") and st["reg"]["stage"] != "birth", (r["replies"], st["reg"]))

say("hid", "بدور على مشوار", 0); prep(60)
ok("a hidden number and no link yet: nothing to look by, the message still goes", engine.nudge("wa", "hid", lead={"phone": "", "wa": ""}, now=T + 61 * M, check=lambda c, p: None) == TEXT)
H = 60
def auto(who, at, found=False, go=True): return engine.nudge("wa", who, lead=WA, now=T + at * M, check=lambda c, p: found, llm_factory=writer(TEXT, go))
say("t", "بدور على مشوار", 0); ok("by itself: not after ten minutes", auto("t", 15) == "")
say("t", "الشروق", 5 * H); ok("they wrote later: the first wait says nothing", auto("t", 12 * H) == "")
ok("twelve hours after their last word: one message", auto("t", 17 * H) == TEXT and auto("t", 18 * H) == "")
r = say("t", "تمام", 19 * H); ok("yes carries on with what is missing", "فين" in " ".join(r["replies"]) or "منطقة" in " ".join(r["replies"]), r["replies"])
say("u", "بدور على مشوار", 0); ok("past the free window: nothing", auto("u", 24 * H) == "")
say("v", "بدور على مشوار", 0); ok("registered: nothing", auto("v", 12 * H, found=True) == "")
say("w", "بدور على مشوار", 0); ok("he judges it closed: nothing, and not asked again", auto("w", 12 * H, go=False) == "" and auto("w", 13 * H) == "")
say("x", "بدور على مشوار", 0); prep(60, go=False); ok("left alone in the reviewed round: left alone by the clock too", auto("x", 12 * H) == "")

say("y", "بدور على مشوار", 0)
early = lambda at, text=TEXT, go=True: nudge.prepare(23.5, writer(text, go), now=T + at * M, since=10)
ok("written ahead only from ten hours on", early(5 * H)["ready"] == 0 and early(10 * H + 5)["ready"] >= 1)
ok("not written twice for the same chat", early(10 * H + 15)["ready"] == 0)
ok("given out as written, without the model", engine.nudge("wa", "y", lead=WA, now=T + 13 * H * M, check=lambda c, p: False, llm_factory=lambda h: 1 / 0) == TEXT)
say("z1", "بدور على مشوار", 0); nudge.prepare(23.5, lambda h: (lambda: 1 / 0), now=T + 11 * H * M, since=10); ok("model down: tried again in the next pass", early(11 * H + 10)["ready"] == 1)

real, engine.is_registered = engine.is_registered, lambda c, p: False
import time
engine.reply("wa", "z", "بدور على مشوار", llm_factory=lambda h: None, now=time.time() - 3600, check=lambda c, p: False)
nudge.prepare(23, writer(TEXT))
code, out = server.handle_followup({"channel": "wa", "sender": "z", "lead": WA, "round": "nudge"})
ok("through the provider's door", code == 200 and out["send"] == "1" and out["text"] == TEXT, out)

# 26 Dec 2026: nine waits of one person ended together at 9:00 and the same text went out nine times, because the
# provider keeps the answer in one field per person. The provider's side, as it works there:
from threading import Thread
def provider(who, gaps):
    field, sent = {}, []
    def run(gap):
        time.sleep(gap)
        out = server.handle_followup({"channel": "wa", "sender": who, "lead": WA, "round": "nudge"})[1]
        if out["text"]: field["t"] = out["text"]  # an empty value does not overwrite
        time.sleep(0.4)
        if field.get("t"):
            sent.append(field["t"]); time.sleep(1.0); field.pop("t", None)
    ts = [Thread(target=run, args=(g,)) for g in gaps]; [t.start() for t in ts]; [t.join() for t in ts]
    return sent
def ready(who):
    engine.reply("wa", who, "بدور على مشوار", llm_factory=lambda h: None, now=time.time() - 3600, check=lambda c, p: False); nudge.prepare(23, writer(TEXT))
ready("n1"); got = provider("n1", [i * 0.03 for i in range(9)]); ok("nine waits ending together: one message", got == [TEXT], len(got))
ready("n2"); got = provider("n2", [0, 0.8, 1.9, 3.5, 5.5, 6.5, 9]); ok("spread over some seconds: still one", got == [TEXT], len(got))
engine.is_registered = real
print("FAILED" if fails else "all passed", fails or ""); sys.exit(bool(fails))
