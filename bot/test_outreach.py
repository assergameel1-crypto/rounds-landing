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
print("FAILS", fails); sys.exit(bool(fails))
