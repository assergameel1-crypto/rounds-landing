import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory, server
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
fake = lambda ans: (lambda: (lambda text: ans))

# no echo of what the person said (owner, 23 Dec)
T = brain.trim_echo
ok("echo sentence dropped, question kept plain", T("تمام، رايح المعادي. هتروح المعادي من فين؟", {"to": "المعادي"}, "from") == "تمام، " + brain.ASK["from"])
ok("recap before the time question dropped", T("يبقى من الشروق للمعادي. بتتحرك الساعة كام تقريباً؟", {"from": "الشروق", "to": "المعادي"}, "time") == "بتتحرك الساعة كام تقريباً؟")
ok("an answer that names a place is left alone", T("أيوه، راوندز لأي مكان في مصر. مشوارك بيبدأ منين؟", {"to": "المنصورة"}, "from").startswith("أيوه"))
ok("nothing known: untouched", T("تمام. ورايح فين؟", {}, "to") == "تمام. ورايح فين؟")
f = lambda history: (lambda text, st: {"reply": "تمام، يبقى رايح المعادي. هتروح المعادي منين؟", "to": "المعادي", "handoff": False})
engine.reply("wa", "e1", "معايا عربية", llm_factory=lambda h: (lambda t, s: {"reply": "حلو. ورايح فين؟", "role": "car_owner", "handoff": False}))
r = engine.reply("wa", "e1", "رايح المعادي", llm_factory=f)
ok("model echo never reaches the person", "المعادي" not in " ".join(r["replies"]) and r["replies"][-1].endswith(brain.ASK["from"]), r["replies"])
f = lambda history: (lambda text, st: {"reply": "أيوه، المعادي من الأماكن اللي عليها ناس. مشوارك بيبدأ منين؟", "to": "المعادي", "handoff": False})
r = engine.reply("wa", "e2", "هو فيه حد رايح المعادي؟", llm_factory=f)
ok("their own question keeps the place in the answer", "المعادي" in " ".join(r["replies"]), r["replies"])

# public comments
C = brain.comment
ok("emoji only: like", C("😂")["action"] == "like")
ok("contest guess: like, no reply", C("٢٥٠ ج") == {"action": "like", "text": "", "dm": False})
ok("abuse: team, nothing public", C("انتو نصابين")["action"] == "handoff" and not C("انتو نصابين")["text"])
ok("danger: team", C("واحد اتحرش بيا")["action"] == "handoff")
ok("model down: price question still answered", C("بكام الاشتراك؟")["text"] == brain.SAY_PRICE)
ok("model down: kind word liked", C("فكرة حلوة جدا")["action"] == "like")
ok("model down: unknown left alone", C("منشن يا جماعة")["action"] == "none")
m = lambda a: (lambda text: a)
ok("model reply used", C("هل متوفر في المنصورة", m({"action": "reply", "reply": "أيوه، راوندز لأي مشوار يومي في أي مكان في مصر.", "dm": True})) == {"action": "reply", "text": "أيوه، راوندز لأي مشوار يومي في أي مكان في مصر.", "dm": True})
ok("model like", C("ربنا يوفقكم", m({"action": "like", "dm": False}))["action"] == "like")
ok("model reply with a price is blocked", C("الاشتراك كام", m({"action": "reply", "reply": "هيبقى 200 جنيه", "dm": False}))["text"] == brain.SAY_PRICE)
ok("model reply naming another app is blocked", C("ايه الفرق", m({"action": "reply", "reply": "أحسن من اوبر", "dm": False}))["action"] != "reply" or "اوبر" not in C("ايه الفرق", m({"action": "reply", "reply": "أحسن من اوبر", "dm": False}))["text"])
ok("model reply with a foreign link is blocked", "bit.ly" not in C("تفاصيل", m({"action": "reply", "reply": "ادخل bit.ly/x", "dm": False}))["text"])
ok("too long is blocked", len(C("تفاصيل", m({"action": "reply", "reply": "كلام " * 100, "dm": False}))["text"]) <= brain.COMMENT_MAX)
ok("rules beat the model on abuse", C("يا نصابين", m({"action": "reply", "reply": "أهلاً", "dm": False}))["action"] == "handoff")
ok("model crash falls back", C("بكام", lambda t: 1 / 0)["text"] == brain.SAY_PRICE)

r = engine.comment("fb", "c1", "عايز اسجل ازاي", llm_factory=fake({"action": "reply", "reply": "سجّل من rounds-eg.com وبتاخد دقيقة.", "dm": True}))
ok("interested: reply + private greeting", r["action"] == "reply" and r["dm"] and "هادي" in r["dm_text"], r)
r2 = engine.reply("fb", "c1", "بدور على مشوار", llm_factory=lambda h: None)
ok("no second introduction after the private greeting", brain.INTRO not in r2["replies"], r2["replies"])
r = engine.comment("fb", "c1", "طيب وبعدين", llm_factory=fake({"action": "reply", "reply": "ابعتلنا رسالة ونكمل.", "dm": True}))
ok("private greeting goes once", not r["dm"], r)
r = engine.comment("ig", "c2", "شكوى منكم", llm_factory=fake({"action": "reply", "reply": "x", "dm": False}))
ok("complaint: handoff event, no text", r["action"] == "handoff" and r["events"] and not r["text"], r)
(memory.DATA / "OFF").write_text("")
ok("kill switch silences comments", engine.comment("fb", "c3", "تفاصيل", llm_factory=fake({"action": "reply", "reply": "x", "dm": False}))["action"] == "none")
(memory.DATA / "OFF").unlink()

H = lambda body, ans=None: server.handle_comment(body, llm_factory=fake(ans) if ans else (lambda: None))
code, out = H({"channel": "fb", "sender": "s1", "text": "هل متوفر في المنصورة"}, {"action": "reply", "reply": "أيوه، راوندز لأي مكان في مصر.", "dm": False})
ok("http: reply flags are 1/0 strings", code == 200 and out["reply"] == "1" and out["like"] == "1" and out["dm"] == "0" and out["text"], out)
code, out = H({"channel": "fb", "sender": "s1", "text": "هل متوفر في المنصورة"}, {"action": "reply", "reply": "أيوه", "dm": False})
ok("http: the same comment delivered twice is answered once", out["reply"] == "0" and out["like"] == "0", out)
code, out = H({"channel": "fb", "sender": "s2", "text": "حلوه الفكره"})
ok("http: kind word -> like only", out["like"] == "1" and out["reply"] == "0" and out["text"] == "", out)
code, out = H({"channel": "fb", "sender": "s3", "text": "حرامية"})
ok("http: abuse -> nothing public, logged for the team", out["like"] == "0" and out["reply"] == "0" and (memory.DATA / "handoffs.jsonl").exists(), out)
ok("http: whatsapp is not a comment channel", H({"channel": "wa", "sender": "s4", "text": "x"})[0] == 400)
ok("http: placeholder text ignored", H({"channel": "fb", "sender": "s5", "text": "{{last_input}}"})[1]["like"] == "0")
rows = [json.loads(x) for x in open(memory.DATA / "comments.jsonl", encoding="utf-8")]
ok("comments log has no sender id", rows and all("sender" not in x for x in rows), rows[:1])
print("FAILS", fails)
sys.exit(1 if fails else 0)
