"""The customer-service numbers under Hadi's first answer (owner, 29 Dec 2026)."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
T, DAY = 1_800_000_000, 86400
def say(text): return lambda history: (lambda t, st: {"reply": text, "handoff": False, "step": "just_reply", "says_registered": False})
def send(who, text, at, llm="تحت أمرك.", ch="wa", found=False, **kw): return engine.reply(ch, who, text, llm_factory=say(llm), now=at, check=lambda c, p: found, **kw)
has = lambda r: sum(brain.CARE_CALL in x and brain.CARE_WA in x for x in r["replies"])

ok("the owner's two numbers", (brain.CARE_WA, brain.CARE_CALL) == ("01278301122", "01215559235"))
for ch in ("wa", "fb", "ig"):
    r = send("a", "ازيك", T, ch=ch); ok(ch + ": under the first answer, after it", has(r) == 1 and r["replies"][-1] == brain.CONTACT and "تحت أمرك." in r["replies"], r["replies"])
r = send("a", "تمام", T + 100); ok("not under the next line too", has(r) == 0 and r["replies"], r["replies"])
r = send("a", "صباح الخير", T + 3 * DAY); ok("nor three days later", has(r) == 0 and r["replies"], r["replies"])
r = send("a", "صباح الخير", T + 8 * DAY); ok("again in a chat still going a week later", has(r) == 1, r["replies"])
r = send("old", "شكرا", T, found=True); ok("someone already registered gets them too", has(r) == 1, r["replies"])
h = memory.load("wa", "old", now=T)["history"]; ok("kept with the answer it went out with", h[-1][0] == "h" and h[-1][1].startswith("تحت أمرك.") and brain.CARE_CALL in h[-1][1], h)

r = send("ask", "ممكن رقم خدمة عملاء اتصل بيه", T, llm=f"أكيد، اتصال {brain.CARE_CALL} أو واتساب {brain.CARE_WA}."); ok("asked for: Hadi writes them himself, once", has(r) == 1 and brain.CONTACT not in r["replies"], r["replies"])
r = send("ask", "شكرا", T + 60); ok("and they are not added after that", has(r) == 0, r["replies"])
r = send("price", "بكام الاشتراك", T, llm=f"سعر الاشتراك لسه ما اتعلنش. ولو عايز تكلمنا: {brain.CARE_CALL}."); ok("our number in a price answer is not taken for a price", any("ما اتعلنش" in x and brain.CARE_CALL in x for x in r["replies"]), r["replies"])
r = send("woman", "انا عايزه اعرف", T, llm="اتفضلي."); ok("a woman is addressed as one", "تقدري" in r["replies"][-1] and has(r) == 1, r["replies"])

r = send("stop", "وقف الرسايل", T); ok("not after an opt-out", has(r) == 0 and r["replies"], r["replies"])
r = send("danger", "الحقوني انا في خطر", T); ok("not under the emergency number", has(r) == 0 and "122" in str(r["replies"]), r["replies"])
r = engine.reply("wa", "down", "هاي", llm_factory=lambda h: None, now=T, check=lambda c, p: False); ok("Claude down: they still go", has(r) == 1, r["replies"])
r = engine.wordless("wa", "photo", engine.FILE, llm_factory=say("معلش، اكتبلي."), now=T); ok("a photo with no words: they go too", has(r) == 1, r["replies"])

memory.save("wa", "reg", {"state": dict(brain.new_state(), greeted=True, form_sent=True, slots={"role": "partner", "from": "الشروق", "to": "المعادي", "time": "8"}, reg={"stage": "birth", "name": "منى احمد"}), "history": [("h", "تاريخ ميلادك؟")]}, now=T)
r = engine.reply("wa", "reg", "مش فاكر", llm_factory=lambda h: None, now=T + 5, check=lambda c, p: False); ok("not in the middle of the sign-up steps", has(r) == 0 and r["replies"] and r["state"]["reg"]["stage"] == "birth", r)

ok("the rails let our two numbers through", brain.guard(f"كلمنا على {brain.CARE_CALL} أو {brain.CARE_WA}") is None)
for t in ("كلمه على 01012345678", f"{brain.CARE_CALL} أو 01112345678", brain.CARE_CALL + "9"): ok("and no other: " + t, brain.guard(t) == "phone number", brain.guard(t))
seen = []
engine.reply("wa", "quote", f"كلمت {brain.CARE_WA} ومحدش رد", llm_factory=say("حقك علينا."), now=T, check=lambda c, p: seen.append(p) or False)
ok("our own number in their message is not looked up as theirs", brain.CARE_WA not in seen, seen)
# 30 Dec 2026: a message we sent by hand from the app ended with the two numbers, and Hadi's first answer under it gave them again
import hashlib, json
def wrote(phone, text):
    with (memory.DATA / "outreach.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"k": hashlib.sha256(phone.encode()).hexdigest(), "at": T, "text": text}, ensure_ascii=False) + "\n")
wrote("01099999999", "معاك هادي من راوندز.\n\nالتطبيق نزل على الآيفون.\n" + brain.CONTACT); wrote("01088888888", "تسجيلك في راوندز وصل.")
for who, wa in (("b1", "201099999999"), ("b2", "201088888888")):
    lead = {"phone": "", "wa": wa}
    r = send(who, "انا اندرويد", T + 60, found=True, lead=lead)
    if who == "b2": ok("our message had no numbers: they go under the answer", has(r) == 1, r["replies"]); continue
    ok("our own message just gave the numbers: not again under the answer", has(r) == 0 and r["replies"] == ["تحت أمرك."], r["replies"])
    r = send(who, "تمام", T + 120, found=True, lead=lead); ok("nor under the next one", has(r) == 0 and r["replies"], r["replies"])
    r = send(who, "صباح الخير", T + 60 + 8 * DAY, found=True, lead=lead); ok("a week later they come as usual", has(r) == 1, r["replies"])
r = send("b3", "ازيك", T, ch="ig", lead={"phone": "", "wa": "201099999999"}); ok("another channel is not the chat we wrote in", has(r) == 1, r["replies"])
print("FAILS", fails); sys.exit(bool(fails))
