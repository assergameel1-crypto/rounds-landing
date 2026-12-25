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

real, engine.is_registered = engine.is_registered, lambda c, p: False
import time
engine.reply("wa", "z", "بدور على مشوار", llm_factory=lambda h: None, now=time.time() - 3600, check=lambda c, p: False)
nudge.prepare(23, writer(TEXT))
code, out = server.handle_followup({"channel": "wa", "sender": "z", "lead": WA, "round": "nudge"})
ok("through the provider's door", code == 200 and out["send"] == "1" and out["text"] == TEXT, out)
engine.is_registered = real
print("FAILED" if fails else "all passed", fails or ""); sys.exit(bool(fails))
