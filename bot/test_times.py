"""Times told in the chat reach the registration: nothing lost, nothing guessed, nothing applied twice."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["HADI_DATA_DIR"] = tempfile.mkdtemp()
import engine, memory, times
fails = 0
def ok(name, c, info=""):
    global fails
    if not c: fails += 1
    print(("ok   " if c else "FAIL ") + name, "" if c else info)
db = {"aaaaaa": {"from": "الشروق", "to": "التجمع", "depart": None, "return": None}, "bbbbbb": {"from": "بدر", "to": "المعادي", "depart": "07:00", "return": None}}
def call(name, a):
    row = db.get(a["p_ref"])
    if name == "lead_trip": return row and dict(row)
    if not row: return False
    row.update({k: v for k, v in {"depart": a["p_depart"], "return": a["p_return"]}.items() if v}, said=a["p_said"]); return True
asked = []
def reader(said, trip, earlier=()):
    asked.append((said, list(earlier)))
    return {"7:50 و 5": ("07:50", "17:00"), "من التجمع ٤": (None, "16:00")}.get(said, (None, None))
memory.log_campaign("aaaaaa", "7:50 و 5", now=1); memory.log_campaign("bbbbbb", "من التجمع ٤", now=2)
memory.log_campaign("bbbbbb", "شكرا 100", now=3); memory.log_campaign("zzzzzz", "8 و 4", now=4)
ok("counts", (n := times.apply(reader, call)) == {"saved": 2, "unclear": 1, "unknown": 1, "waiting": 0}, n)
ok("both times saved, minutes kept", (db["aaaaaa"]["depart"], db["aaaaaa"]["return"]) == ("07:50", "17:00"), db)
ok("only the way back said: the old departure stays", (db["bbbbbb"]["depart"], db["bbbbbb"]["return"]) == ("07:00", "16:00"), db)
ok("unreadable words are still shown to a person, after the first ones", db["bbbbbb"]["said"] == "من التجمع ٤ / شكرا 100", db)
ok("earlier words of the same person are given to the reader", ("شكرا 100", ["من التجمع ٤"]) in asked, asked)
k = len(asked); ok("a second round does nothing", times.apply(reader, call) == {"saved": 0, "unclear": 0, "unknown": 0, "waiting": 0} and len(asked) == k)
memory.log_campaign("aaaaaa", "لا 8 الصبح", now=5)
def down(name, a): raise OSError("down")
ok("database down: waits", times.apply(reader, down)["waiting"] == 1)
def noclaude(*a): raise RuntimeError("Claude 529")
ok("Claude down: waits, nothing changed", times.apply(noclaude, call)["waiting"] == 1 and db["aaaaaa"]["depart"] == "07:50")
ok("then applied when both are back", times.apply(lambda *a: ("08:00", None), call)["saved"] == 1 and (db["aaaaaa"]["depart"], db["aaaaaa"]["return"]) == ("08:00", "17:00"), db)
class R:
    def __init__(s, x): s.x = x
    def read(s): return json.dumps(s.x).encode()
    def __enter__(s): return s
    def __exit__(s, *a): return False
real = times.urllib.request.urlopen
times.urllib.request.urlopen = lambda req, timeout: R({"content": [{"type": "tool_use", "input": {"depart": "7 الصبح", "return": "25:00"}}]})
ok("a value that is not a clock time is never saved", times.read_times("x", {}, key="k") == (None, None))
times.urllib.request.urlopen = lambda req, timeout: R({"content": [{"type": "text", "text": "ازيك"}]})
ok("plain talk instead of the tool: nothing read", times.read_times("x", {}, key="k") == (None, None))
times.urllib.request.urlopen = real
print("FAILS", fails); sys.exit(1 if fails else 0)
