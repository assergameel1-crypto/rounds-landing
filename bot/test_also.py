"""What someone asks beside their answer is answered, and a registration found half way ends the sign-up (chat of 30 Dec 2026).
Every person, number and trip here is made up."""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain, engine, memory
engine.CONTACT_AGAIN = float("inf")
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
tmp = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp.name)
turn = lambda **k: {"handoff": False, "says_registered": False, "step": "talk", "reply": "تمام.", **k}
OWN, OTHER = "01012345678", "01122334455"
TRIP = {"role": "partner", "from": "التجمع", "to": "المهندسين", "time": "8 صباحا"}
PRICE = "سعر الاشتراك لسه ما اتعلنش، والبحث وإرسال الطلب مجاناً."

def at(sender, stage, **reg):
    conv = memory.load("wa", sender); conv["history"] = [("h", brain.CHOICE_Q)]
    conv["state"].update({"greeted": True, "slots": dict(TRIP), "gender": "f", "gender_said": True, "reg": {"stage": stage, "tries": 0, **reg}}); memory.save("wa", sender, conv)
def say(sender, text, llm=None, found=(), saved=None):
    def factory(h):
        return (lambda t, s: llm) if llm else (lambda t, s: (_ for _ in ()).throw(RuntimeError("down")))
    return engine.reply("wa", sender, text, llm_factory=factory, register_fn=lambda p: (saved.append(p) if saved is not None else None) or "ok",
                        check=lambda c, p: p in found, lead={"phone": OWN})

# «تمام خليني معاك بس محتاجة اعرف الأسعار»: chosen, and asked, with no question mark
at("a", "choice"); r = say("a", "تمام خليني مع حضرتك بس محتاجة اعرف الأسعار", turn(step="register_here", reply=PRICE))
ok("the price is answered, then the name is asked", r["replies"] == [PRICE, "اسمك إيه؟"] and r["state"]["reg"]["stage"] == "name", r["replies"])
at("b", "choice"); r = say("b", "ماشي كمل معايا بس قلقانة من الناس اللي هروح معاهم", turn(step="register_here", also=True, reply="حقك تقلقي. الفريق بيراجع هوية صاحب العربية."))
ok("a worry no rule knows: Claude marks it, and it is answered", r["replies"][0].startswith("حقك تقلقي") and r["replies"][-1] == "اسمك إيه؟", r["replies"])
at("c", "choice"); r = say("c", "كمل معايا احسن يا هادي بقى", turn(step="register_here", also=False, reply="تمام."))
ok("nothing asked: the name at once, no filler", len(r["replies"]) == 1 and "اسمك" in r["replies"][0], r["replies"])
at("d", "name"); r = say("d", "انا منى حسن بس عايزة اعرف الاشتراك بكام", turn(answer="منى حسن", also=True, reply=PRICE))
ok("the name inside a question about the price: both are taken", r["replies"][0] == PRICE and "ميلادك" in r["replies"][-1], r["replies"])

# the number she writes at the last step is already registered
REG = dict(name="منى حسن", birth="1990-01-02", gender="female", phone=OWN, filled=["phone"])
saved = []; at("e", "consent", **REG); FOUND = "تسجيلك وصل عندنا فعلاً، حقك عليا إني سألتك تاني."
r = say("e", OTHER, turn(step="just_reply", reply=FOUND), found=(OTHER,), saved=saved)
ok("found by the number: told so, not asked to agree again", r["replies"] == [FOUND] and not r["state"].get("reg") and r["state"]["registered"] and not saved, r["replies"])
ok("the number is not kept in the chat", OTHER not in str(memory.load("wa", "e")["history"]), memory.load("wa", "e")["history"])
at("f", "consent", **REG); r = say("f", OTHER, None, found=(OTHER,))
ok("the same with Claude down", r["replies"] == [brain.address([brain.SAY_FOUND], r["state"])[0]], r["replies"])
saved = []; at("g", "consent", **REG); r = say("g", OTHER, None, saved=saved)
ok("a number that is not registered: put right, and asked to agree", "صلّحتها" in r["replies"][0] and "موافقة" in r["replies"][-1], r["replies"])
r = say("g", "موافقة", None, saved=saved); ok("and saved with that number", len(saved) == 1 and saved[0]["phone"] == OTHER, saved)
at("h", "name"); r = say("h", "منى حسن", turn(step="just_reply", reply=FOUND), found=(OWN,))
ok("registered meanwhile from the link: her name is not kept in the chat", r["replies"] == [FOUND] and "منى" not in str(memory.load("wa", "h")["history"]), memory.load("wa", "h")["history"])

# «تمام 👌» opens one message, not three in a row
st = {}; ok("the opener goes out once", brain.one_ok(["تمام 👌 بتخرجي امتى؟"], st) == ["تمام 👌 بتخرجي امتى؟"] and brain.one_ok(["تمام 👌 اسمك إيه؟"], st) == ["اسمك إيه؟"] and brain.one_ok(["تمام 👌 كملي"], st) == ["تمام 👌 كملي"], st)
print("FAILS", fails)
sys.exit(1 if fails else 0)
