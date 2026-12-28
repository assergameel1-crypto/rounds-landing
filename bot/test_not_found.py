"""26 Dec 2026: the number a person says they registered with. Every number they write is looked up, and «not there» is not forgotten."""
import os, tempfile
tmp = tempfile.TemporaryDirectory(); os.environ["HADI_DATA_DIR"] = tmp.name
import brain, engine, memory
bad = 0
def ok(name, cond, got=""):
    global bad
    bad += not cond
    print("ok  " if cond else "FAIL", name, "" if cond else got)
HID, ME = {"phone": "", "wa": "@someone_1"}, {"phone": "", "wa": "201000000009"}
def only(*yes): return lambda c, p: (p in yes) if p else None
def says(*replies, **more):
    seen, left = [], list(replies)
    def turn(text, st):
        seen.append(dict(st)); return dict({"reply": left.pop(0) if len(left) > 1 else left[0], "handoff": False, "step": "just_reply", "says_registered": True}, **more)
    return (lambda h: turn), seen
f, seen = says("تمام كده.")
r = engine.reply("wa", "a", "01000000111\nاو\n 01000000222", llm_factory=f, lead=HID, check=only("01000000222"))
ok("two numbers, the second is the registered one: found", r["state"]["reg_status"] is True, r["state"])
r = engine.reply("wa", "b", "سجلت برقم 01000000111", llm_factory=f, lead=ME, check=only("01000000009"))
ok("the number they write is not there, the one they write from is: found", r["state"]["reg_status"] is True, r["state"])
FALSE = "حلو، يبقى طالما ظهرتلك الشاشة دي تسجيلك وصل. وأول ما التطبيق ينزل هنتواصل معاك."
TRUE = "بصراحة مش ظاهر عندنا بالرقم ده. تحب أسجّلك أنا هنا؟"
f, seen = says("مش لاقيه بالرقم ده.")
engine.reply("wa", "c", "انا سجلت", llm_factory=f, lead=HID, check=only())
ok("hidden number, nothing written yet: unknown", seen[-1]["reg_status"] is None)
r = engine.reply("wa", "c", "01000000111", llm_factory=f, lead=HID, check=only())
ok("looked up and absent: no longer counted as registered", r["state"]["reg_status"] is False and not r["state"]["registered"], r["state"])
f, seen = says(FALSE, TRUE)
r = engine.reply("wa", "c", "تمام", llm_factory=f, lead=HID, check=only())
ok("the next message, no number in it: still «not there», the false «it arrived» is refused, the true one goes", len(seen) == 2 and seen[1].get("blocked") == "not registered" and r["replies"][-1] == TRUE, r["replies"])
f, seen = says(FALSE)
r = engine.reply("wa", "c", "ماشي", llm_factory=f, lead=HID, check=only())
ok("said twice: it never goes out", FALSE not in r["replies"], r["replies"])
f, seen = says("تمام، نبدأ.", step="register_here", says_registered=False)
r = engine.reply("wa", "c", "اه سجلني", llm_factory=f, lead=HID, check=only(), register_fn=lambda row: "ok")
ok("he agrees: the sign-up starts here", r["state"]["asked"] == "role" and "signup=1" not in str(r["replies"]), r)
f, seen = says("مش ظاهر عندنا بالرقم ده."); engine.reply("wa", "e", "01000000111", llm_factory=f, lead=HID, check=only())
f, seen = says("تمام، من عيوني.", step="register_here", says_registered=True)
r = engine.reply("wa", "e", "طب تمام سجلني", llm_factory=f, lead=HID, check=only(), register_fn=lambda row: "ok")
ok("same, still marked «says he registered»: it starts, never a dead end", r["state"]["asked"] == "role", r)
f, seen = says("تمام كده.")
engine.reply("wa", "d", "01000000111", llm_factory=f, lead=HID, check=lambda c, p: None)
ok("the look-up failed: unknown, not absent", seen[-1]["reg_status"] is None)
no, yes = {"reg_status": False}, {"reg_status": True}
for t in ["تسجيلك وصل عندنا.", "أيوه تسجيلك موجود.", "تسلم على تعبك، تسجيلك واصل عندنا ومتأكدين منه.", "لقيته، تسجيلك وصل عندنا.", "إنت مسجّل عندنا."]:
    ok("refused when absent: " + t, brain.false_arrival(t, no) and not brain.false_arrival(t, yes) and not brain.false_arrival(t, {}))
for t in [brain.SAY_REG_CHECK, TRUE, "تسجيلك مش موجود بالرقم ده.", "مالقيتش تسجيلك بالرقم ده.", "عشان تسجيلك يوصل محتاج دقيقة.", "إنت مسجّل برقم تاني؟", "مش لاقي تسجيلك. سجّلت برقم تاني؟"]:
    ok("allowed: " + t, not brain.false_arrival(t, no), brain.false_arrival(t, no))
# 28 Dec 2026: offered the sign-up, he registered on the site and we found him; his «تمام» was taken as a yes and he was asked his name
f, seen = says("تمام، تسجيلك عندنا.")
engine.reply("wa", "z", "01000000111", llm_factory=f, lead=HID, check=lambda c, p: True)
c = memory.load("wa", "z"); c["state"]["offer"] = True; c["state"]["slots"] = {"role": "car_owner", "from": "اوسيم", "to": "مكرم عبيد", "time": "6"}; memory.save("wa", "z", c)
f, seen = says("العفو، أنا معاك.")
r = engine.reply("wa", "z", "تمام", llm_factory=f, lead=HID, check=lambda c, p: True, register_fn=lambda row: "ok")
ok("registered and found: «تمام» never starts the sign-up again", not r["state"].get("reg") and "اسمك" not in str(r["replies"]), r["replies"])
print("FAILS", bad)
