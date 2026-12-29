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
alerts.pump(T + 60, out_); ok("once each, and the number is not kept", len(sent) == 2 and alerts.rows()[0]["who"] == "-", alerts.rows())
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
server.ALLOW.clear()
ok("«تم الاستلام» from one of us is not answered", server.handle({"channel": "wa", "sender": "11", "text": "تم الاستلام"})[1]["replies"] == [])
print("FAILS", fails); sys.exit(bool(fails))
