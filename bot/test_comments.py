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
ok("no private message is promised", "هبعتلك" not in C("عايز تفاصيل", m({"action": "reply", "reply": "هبعتلك التفاصيل في الخاص", "dm": True}))["text"])
ok("no date in public", "الشهر الجاي" not in C("هينزل امتى", m({"action": "reply", "reply": "الشهر الجاي", "dm": False}))["text"])
two = iter([{"action": "reply", "reply": "هبعتلك حالاً", "dm": True}, {"action": "reply", "reply": "ابعتلنا رسالة على الصفحة ونكمل.", "dm": True}])
ok("a refused public answer is written again", C("عايز تفاصيل", lambda t: next(two))["text"] == "ابعتلنا رسالة على الصفحة ونكمل.")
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

# the poller: reads comments from Meta, acts once on each new one
import comments_poller as P
P.PAGE, P.IG = "PG", ""
tmp2 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp2.name)
T0 = 1_800_000_000
iso = lambda t: __import__("time").strftime("%Y-%m-%dT%H:%M:%S+0000", __import__("time").gmtime(t))
def world(comments):
    calls = []
    def call(method, path, params=None, tok=None):
        calls.append((method, path, dict(params or {})))
        if method == "GET" and path.endswith("/published_posts"): return {"data": [{"id": "PG_1"}]}
        if method == "GET" and path.endswith("/comments"): return {"data": comments}
        return {"success": True}
    return call, calls
old = {"id": "c0", "message": "تفاصيل؟", "created_time": iso(T0 - 500), "from": {"id": "u0"}}
call, calls = world([old])
ok("off by default: nothing read", P.run_once(call, now=T0, mode="off") == [] and not calls)
ok("first run answers nothing old", P.run_once(call, now=T0, mode="live", llm_factory=fake({"action": "reply", "reply": "x", "dm": False})) == [] and not [c for c in calls if c[0] == "POST"])
new = [{"id": "c1", "message": "هل متوفر في المنصورة", "created_time": iso(T0 + 60), "from": {"id": "u1"}},
       {"id": "c2", "message": "حلوه الفكره", "created_time": iso(T0 + 61), "from": {"id": "u2"}},
       {"id": "c3", "message": "سجّل من rounds-eg.com", "created_time": iso(T0 + 62), "from": {"id": "PG"}},
       {"id": "c4", "message": "رد جوه ثريد", "created_time": iso(T0 + 63), "from": {"id": "u4"}, "parent": {"id": "c1"}},
       {"id": "c5", "message": "انتو نصابين", "created_time": iso(T0 + 64), "from": {"id": "u5"}}, old]
answer = lambda: (lambda text: {"action": "reply", "reply": "أيوه، راوندز لأي مكان في مصر.", "dm": True} if "المنصورة" in text else {"action": "like", "dm": False})
call, calls = world(new)
rows = P.run_once(call, now=T0 + 120, mode="dry", llm_factory=answer)
ok("dry run decides and posts nothing", [r["action"] for r in rows] == ["reply", "like", "handoff"] and not [c for c in calls if c[0] == "POST"], rows)
tmp3 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp3.name)
P.run_once(world([])[0], now=T0, mode="live")
call, calls = world(new)
rows = P.run_once(call, now=T0 + 120, mode="live", llm_factory=answer)
posts = [(c[1], c[2].get("message")) for c in calls if c[0] == "POST"]
ok("live: question answered and liked, kind word liked, abuse untouched", posts == [("c1/comments", "أيوه، راوندز لأي مكان في مصر."), ("c1/likes", None), ("c2/likes", None)], posts)
ok("the Page's own comment and thread replies are skipped", not any("c3" in p or "c4" in p for p, _ in posts))
ok("abuse goes to the team file", "تعليق" in (memory.DATA / "handoffs.jsonl").read_text(encoding="utf-8"))
call, calls = world(new)
ok("second pass does nothing twice", P.run_once(call, now=T0 + 240, mode="live", llm_factory=answer) == [] and not [c for c in calls if c[0] == "POST"])
def broken(method, path, params=None, tok=None):
    if method == "POST": raise RuntimeError("Graph 400 code=200")
    return world([{"id": "c9", "message": "بكام؟", "created_time": iso(T0 + 300), "from": {"id": "u9"}}])[0](method, path, params)
rows = P.run_once(broken, now=T0 + 360, mode="live", llm_factory=lambda: None)
ok("a refused post is logged, not raised, and not retried", rows and rows[0].get("error") and P.run_once(broken, now=T0 + 480, mode="live") == [], rows)
P.MAX_ACTIONS_PER_RUN = 2
many = [{"id": f"m{i}", "message": "حلوه الفكره", "created_time": iso(T0 + 600 + i), "from": {"id": f"x{i}"}} for i in range(5)]
call, calls = world(many)
ok("at most the set number of actions a pass, the rest next pass", len(P.run_once(call, now=T0 + 700, mode="live")) == 2 and len(P.run_once(call, now=T0 + 820, mode="live")) == 2)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "comments_poller.py"), encoding="utf-8").read()
ok("the token never appears in a URL", "access_token=" not in src and '"access_token":' not in src)
# a system-user token in the file: the Page's own token is fetched once and used for the calls after it
import tempfile
tf = tempfile.NamedTemporaryFile("w", suffix=".token", delete=False); tf.write("SYSTEM\n"); tf.close()
P.TOKEN_FILE, P.PAGE = tf.name, "PAGE1"
seen = []
real_graph = P.graph
def fake_graph(method, path, params=None, tok=None):
    seen.append((path, tok))
    return {"access_token": "PAGETOKEN"} if (params or {}).get("fields") == "access_token" else {}
P.graph = fake_graph
P._page.update(src="", tok="", kind="missing")
ok("system-user token is swapped for the Page token", P.token() == "PAGETOKEN" and P._page["kind"] == "page")
P.token()
ok("the swap is asked for once", len(seen) == 1 and seen[0] == ("PAGE1", "SYSTEM"))
def refusing(method, path, params=None, tok=None):
    raise RuntimeError("Graph 400")
P.graph = refusing
P._page.update(src="", tok="", kind="missing")
ok("if Meta refuses the swap, the saved token is used as it is", P.token() == "SYSTEM")
P.graph = real_graph
os.unlink(tf.name)

# Instagram: a reply and a like on the comment; a refused like does not undo the reply
tmp4 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp4.name)
P.PAGE, P.IG, P.MAX_ACTIONS_PER_RUN = "", "IG1", 10
def ig_world(refuse_like=False):
    calls = []
    def call(method, path, params=None, tok=None):
        calls.append((method, path, dict(params or {})))
        if method == "GET" and path.endswith("/media"): return {"data": [{"id": "M1"}]}
        if method == "GET": return {"data": [{"id": "i1", "text": "هل متوفر في المنصورة", "timestamp": iso(T0 + 60), "from": {"id": "v1"}},
                                             {"id": "i2", "text": "حلوه الفكره", "timestamp": iso(T0 + 61), "from": {"id": "v2"}}]}
        if refuse_like and path.endswith("/likes"): raise RuntimeError("Graph 403 code=10")
        return {"success": True}
    return call, calls
P.run_once(lambda *a, **k: {"data": []}, now=T0, mode="live")
call, calls = ig_world()
rows = P.run_once(call, now=T0 + 120, mode="live", llm_factory=answer)
posts = [(c[1], c[2].get("message") or c[2].get("comment_id")) for c in calls if c[0] == "POST"]
ok("instagram: reply, then a like on each comment", posts == [("i1/replies", "أيوه، راوندز لأي مكان في مصر."), ("IG1/likes", "i1"), ("IG1/likes", "i2")], posts)
tmp5 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp5.name)
P.run_once(lambda *a, **k: {"data": []}, now=T0, mode="live")
call, calls = ig_world(refuse_like=True)
rows = P.run_once(call, now=T0 + 120, mode="live", llm_factory=answer)
ok("instagram: a refused like leaves the reply counted as sent", rows[0]["action"] == "reply" and "error" not in rows[0] and rows[0].get("like_error") and rows[1].get("error"), rows)
# 25 Dec 2026: «تفاصيل أكثر» under an ad's own Facebook copy went unanswered: that post is on none of the Page's lists
tmp6 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp6.name)
P.PAGE, P.IG = "PG", ""
def ad_world():
    calls = []
    def call(method, path, params=None, tok=None):
        calls.append((method, path, dict(params or {})))
        if path.endswith("/published_posts"): return {"data": [{"id": "PG_1"}]}
        if path == "404/comments": raise RuntimeError("Graph 400 code=100")
        if method == "GET" and path == "777/comments": return {"data": [{"id": "777_1", "message": "تفاصيل اكثر", "created_time": iso(T0 + 60)}]}
        return {"data": []} if method == "GET" else {"success": True}
    return call, calls
P.run_once(lambda *a, **k: {"data": []}, now=T0, mode="live")
call, calls = ad_world(); ok("an ad nobody listed is not seen", P.run_once(call, now=T0 + 120, mode="live", llm_factory=answer) == [])
(Path(tmp6.name) / "ad_posts.txt").write_text("404 # removed ad\n777 # selfie WhatsApp\nnot-an-id\n", encoding="utf-8")
more = fake({"action": "reply", "reply": "راوندز بيوصّل ناس رايحين نفس السكة ببعض.", "dm": False})
call, calls = ad_world(); rows = P.run_once(call, now=T0 + 120, mode="live", llm_factory=more, limit=100)
ok("a listed ad is answered, and a removed one does not stop it", [r["action"] for r in rows] == ["reply"] and ("POST", "777_1/comments") in [(c[0], c[1]) for c in calls], (rows, calls))
ok("the deep pass asks for more posts", calls[0][2].get("limit") == 100, calls[0])
call, calls = ad_world(); ok("once only", P.run_once(call, now=T0 + 240, mode="live", llm_factory=answer) == [])
# 26 Dec 2026: a comment under an Instagram ad is only in /ordered_comments; one in both lists is handled once
P.PAGE, P.IG = "", "IG1"
def ig_ad_world(refuse=False):
    calls = []
    def call(method, path, params=None, tok=None):
        calls.append((method, path, dict(params or {})))
        both = {"id": "i1", "text": "متوفر في المنصورة؟", "timestamp": iso(T0 + 60), "from": {"id": "v1"}}
        if method == "GET" and path.endswith("/media"): return {"data": [{"id": "M1"}]}
        if path == "M1/comments": return {"data": [both]}
        if path == "M1/ordered_comments":
            if refuse: raise RuntimeError("Graph 400 code=100")
            return {"data": [dict(both), {"id": "i9", "text": "وفي المنصورة بكام؟", "timestamp": iso(T0 + 61), "from": {"id": "v9"}},
                             {"id": "i8", "text": "رد", "timestamp": iso(T0 + 62), "from": {"id": "v8"}, "parent_id": "i9"}]}
        return {"success": True}
    return call, calls
for refuse, want in ((False, ["i1/replies", "i9/replies"]), (True, ["i1/replies"])):
    tmp7 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp7.name)
    P.run_once(lambda *a, **k: {"data": []}, now=T0, mode="live")
    call, calls = ig_ad_world(refuse)
    P.run_once(call, now=T0 + 120, mode="live", llm_factory=lambda *a, **k: answer(*a, **k))
    got = [c[1] for c in calls if c[0] == "POST" and c[1].endswith("/replies")]
    ok("instagram ad comment " + ("list refused: plain ones still answered" if refuse else "answered, each once"), got == want, got)
# 27 Dec 2026 (owner): an insult is hidden at once; a complaint, an accusation or danger is not
m1 = lambda act: (lambda text: {"action": act, "dm": False})
ok("insult: hide, no text", brain.comment("ايه شغل الشحاتين ده", m1("hide")) == {"action": "hide", "text": "", "dm": False})
ok("insult with a word from the fixed list: the model may hide it", brain.comment("يا زباله", m1("hide"))["action"] == "hide")
ok("accusation stays with the team", brain.comment("انتو نصابين", m1("handoff"))["action"] == "handoff")
ok("fixed list: the model may never answer or like", [brain.comment("انتو نصابين", m1(a))["action"] for a in ("reply", "like", "none")] == ["handoff"] * 3)
ok("danger is never hidden", brain.comment("واحد اتحرش بيا", m1("hide"))["action"] == "handoff")
def rude(n, ch):
    calls = []
    def call(method, path, params=None, tok=None):
        calls.append((method, path, dict(params or {})))
        rows = [{"id": f"r{i}", "message": "شغل شحاتين", "text": "شغل شحاتين", "created_time": iso(T0 + 60 + i), "timestamp": iso(T0 + 60 + i)} for i in range(n)]
        if path.endswith("/published_posts") or path.endswith("/media"): return {"data": [{"id": "X1"}]}
        if method == "GET": return {"data": rows if path == "X1/comments" else []}
        return {"success": True}
    return call, calls
for ch, field in (("fb", "is_hidden"), ("ig", "hide")):
    tmp8 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp8.name)
    P.PAGE, P.IG = ("PG", "") if ch == "fb" else ("", "IG1")
    P.run_once(lambda *a, **k: {"data": []}, now=T0, mode="live")
    call, calls = rude(1, ch)
    P.run_once(call, now=T0 + 200, mode="live", llm_factory=lambda: m1("hide"))
    row = json.loads((memory.DATA / "handoffs.jsonl").read_text(encoding="utf-8"))
    ok(ch + ": hidden on the platform and noted for the block", [c for c in calls if c[0] == "POST"] == [("POST", "r0", {field: "true"})] and row["reason"] == "insult" and row["comment_id"] == "r0" and row["hidden"], (calls, row))
tmp9 = tempfile.TemporaryDirectory(); memory.DATA = Path(tmp9.name); P.PAGE, P.IG = "PG", ""; P.MAX_ACTIONS_PER_RUN, P.MAX_HIDDEN_PER_DAY = 50, 3
P.run_once(lambda *a, **k: {"data": []}, now=T0, mode="live")
call, calls = rude(5, "fb"); rows = P.run_once(call, now=T0 + 200, mode="live", llm_factory=lambda: m1("hide"))
ok("hiding has a daily limit", [r["action"] for r in rows] == ["hide"] * 3 + ["handoff"] * 2, rows)
print("FAILS", fails)
sys.exit(1 if fails else 0)
