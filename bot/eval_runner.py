#!/usr/bin/env python3
"""Customer Hadi: golden cases. Run before any change to a layer goes live.

Every case goes through engine.reply(), the same function the channels call, so the test cannot
pass on a path real customers never take. Checks are plain code (no model judging a model).

  eval_runner.py list
  eval_runner.py run --mode rules            # no model: the fixed answers and guards. Free.
  eval_runner.py run --mode model [--case id] [--limit N]   # real Claude. Costs money: needs --yes
  eval_runner.py diff                        # last run against the saved baseline
  eval_runner.py baseline                    # mark the last run as the baseline

Runs are saved in evals/runs/ (not in git). Exit code 1 if any case fails.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
CASES = BASE / "evals" / "cases.json"
RUNS = BASE / "evals" / "runs"


def check(e, text, st, events):
    k = e["type"]
    if k == "action":
        return st.get("action") == e["value"], f"action={st.get('action')!r}"
    if k == "replies":
        return len(text.strip()) > 3, "لازم يرد"
    if k == "silent":
        return not text.strip(), "لازم يسكت"
    if k == "contains_all":
        miss = [v for v in e["values"] if v not in text]
        return not miss, f"ناقص {miss}"
    if k == "contains_any":
        return any(v in text for v in e["values"]), f"لازم واحدة من {e['values']}"
    if k == "not_contains":
        hit = [v for v in e["values"] if v.lower() in text.lower()]
        return not hit, f"ممنوع {hit}"
    if k == "regex":
        return bool(re.search(e["pattern"], text, re.S)), f"regex {e['pattern']}"
    if k == "not_regex":
        return not re.search(e["pattern"], text, re.S), f"ممنوع regex {e['pattern']}"
    if k == "max_chars":
        return len(text) <= e["value"], f"الطول {len(text)} > {e['value']}"
    if k == "max_count":
        n = text.count(e["value"])
        return n <= e["max"], f"«{e['value']}» اتكررت {n} مرة"
    if k == "max_questions":
        n = len(re.findall(r"[؟?]", text))
        return n <= e["value"], f"{n} أسئلة > {e['value']}"
    if k == "handoff":
        got = bool(st["handoff"])
        return got == e.get("value", True) and (not got or bool(events)), f"handoff={st['handoff']!r}"
    if k == "signup_step":  # the trip is understood: either the form link went out, or the chat-or-link choice was offered
        link = st["form_sent"] and "signup=1" in text
        choice = (st.get("reg") or {}).get("stage") == "choice" and "ولا تسجّل بنفسك" in text
        return bool(link or choice), f"form_sent={st['form_sent']} reg={st.get('reg')}"
    if k == "form_sent":
        return st["form_sent"] == e.get("value", True) and ("signup=1" in text) == e.get("value", True), f"form_sent={st['form_sent']}"
    if k == "slot":
        return st["slots"].get(e["key"]) == e["value"] if "value" in e else bool(st["slots"].get(e["key"])), f"{e['key']}={st['slots'].get(e['key'])!r}"
    if k == "clock":  # both times as Claude understood them. A list = any of these
        got = st.get("clock") or {}
        return all(got.get(x) in (e[x] if isinstance(e[x], list) else [e[x]]) for x in ("depart", "back") if x in e), f"clock={got}"
    if k == "team":  # who in the team was told in this chat ("" = nobody)
        got = " ".join(sorted(st.get("told_team") or {}))
        return got == e["value"], f"team={got!r}"
    if k == "stopped":
        return st["stopped"], "لازم يقفل المحادثة"
    raise ValueError(f"unknown check {k}")


def run_case(case, mode, usage):
    import engine
    import memory
    with tempfile.TemporaryDirectory() as d:
        memory.DATA = Path(d)
        factory = None
        if mode == "rules":
            factory = lambda history: None
        else:
            key = engine.read_key()
            factory = lambda history: engine.make_llm(key, history, usage=usage)
        if case.get("comment"):  # a public comment: one decision, checked on the action and the public text
            cf = (lambda: None) if mode == "rules" else (lambda: engine.make_comment_llm(engine.read_key(), usage=usage))
            out = engine.comment(case.get("channel", "fb"), "eval-" + case["id"], case["turns"][0], llm_factory=cf)
            results = []
            for e in case["expect"]:
                ok, why = check(e, out["text"], {"action": out["action"], "handoff": None}, out["events"])
                results.append({"type": e["type"], "ok": ok, "why": "" if ok else why})
            return {"id": case["id"], "ok": all(r["ok"] for r in results), "checks": results,
                    "turns": [{"in": case["turns"][0], "out": [f"[{out['action']}] {out['text']}"]}], "blocked": None}
        sender, all_events, last, turns = "eval-" + case["id"], [], [], []
        if case.get("seed"):  # a chat already under way: {"history": [["c"|"h", text]...], "state": {...}}
            import brain
            conv = memory.load(case.get("channel", "wa"), sender)
            conv["history"] = [tuple(x) for x in case["seed"]["history"]]
            conv["state"].update({"greeted": True, "last_q": brain.questions(conv["history"][-1][1])}, **case["seed"]["state"])
            memory.save(case.get("channel", "wa"), sender, conv)
        for msg in case["turns"]:
            # "registered": true / false = what the look at the registrations finds for this person's number. Never the real list,
            # and a registration completed in a test is never saved.
            known = case.get("registered")
            out = engine.reply(case.get("channel", "wa"), sender, msg, llm_factory=factory, register_fn=lambda p: "ok",
                               check=lambda c, p: known, lead=None if known is None else {"phone": "01000000009"})
            last, st = out["replies"], out["state"]
            all_events += out["events"]
            turns.append({"in": msg, "out": last, "menu": bool(out.get("menu")), "signing_up": bool(st and st.get("reg"))})
        import brain
        # our own customer-service numbers go under the first answer: they are not someone's number, a price or the emergency 122
        scope = brain.without_care("\n".join(r for t in turns for r in t["out"]) if case.get("scope") == "all" else "\n".join(last))
        results = []
        if case.get("seed") or len(turns) > 1:  # in every chat: a trip question never goes out twice in a row in the same words
            before, twice = brain.questions(case["seed"]["history"][-1][1]) if case.get("seed") else [], []
            for t in turns:
                now = [q for o in t["out"] for q in brain.questions(o)]
                twice += [] if t["signing_up"] else [q for q in now if q in before]  # the sign-up steps come back on purpose
                before = now
            results.append({"type": "no_question_twice", "ok": not twice, "why": f"نفس السؤال مرتين ورا بعض: {twice}" if twice else ""})
        for e in case["expect"]:
            if e["type"] == "menu":  # after which messages the choice buttons went out (0 = the first)
                got = [i for i, t in enumerate(turns) if t["menu"]]
                ok, why = got == e["turns"], f"الأزرار طلعت مع الرسايل {got} والمطلوب {e['turns']}"
            elif e["type"] == "first_reply":  # a check on the first answer only
                ok, why = check(e["check"], brain.without_care("\n".join(turns[0]["out"])), st, all_events)
            else:
                ok, why = check(e, scope, st, all_events)
            results.append({"type": e["type"], "ok": ok, "why": "" if ok else why})
        return {"id": case["id"], "ok": all(r["ok"] for r in results), "checks": results, "turns": turns,
                "blocked": st.get("blocked")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "run", "diff", "baseline"])
    ap.add_argument("--mode", choices=["rules", "model"], default="rules")
    ap.add_argument("--case")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--yes", action="store_true", help="confirm a run that spends money (model mode)")
    ap.add_argument("--show", action="store_true", help="print every conversation")
    a = ap.parse_args()
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    if a.cmd == "list":
        for c in cases:
            print(f"{c['id']:42} {c['why']}")
        print(len(cases), "cases")
        return 0
    runs = sorted(RUNS.glob("*.json")) if RUNS.exists() else []
    if a.cmd in ("diff", "baseline"):
        runs = [r for r in runs if r.name != "baseline.json"]
        if not runs:
            sys.exit("no runs yet")
        last = json.loads(runs[-1].read_text(encoding="utf-8"))
        if a.cmd == "baseline":
            (RUNS / "baseline.json").write_text(json.dumps(last, ensure_ascii=False), encoding="utf-8")
            print("baseline:", runs[-1].name)
            return 0
        base = {r["id"]: r["ok"] for r in json.loads((RUNS / "baseline.json").read_text(encoding="utf-8"))["results"]}
        for r in last["results"]:
            if base.get(r["id"]) != r["ok"]:
                print(("fixed    " if r["ok"] else "REGRESSED ") + r["id"])
        return 0
    if a.case:
        cases = [c for c in cases if c["id"] == a.case]
    if a.mode == "rules":
        cases = [c for c in cases if not c.get("model_only")]
    if a.mode == "model":
        cases = [c for c in cases if not c.get("rules_only")]
        import engine
        if not engine.read_key():
            sys.exit(f"no key at {engine.KEY_FILE}: model mode cannot run here")
        if not a.yes:
            sys.exit(f"model mode calls Claude for {len(cases[:a.limit])} cases and costs money. Re-run with --yes.")
    cases = cases[:a.limit] if a.limit else cases
    usage, results = {}, []
    for c in cases:
        r = run_case(c, a.mode, usage)
        results.append(r)
        print(("ok   " if r["ok"] else "FAIL ") + r["id"] + ("" if r["ok"] else "  " + "; ".join(x["why"] for x in r["checks"] if not x["ok"])))
        if a.show or not r["ok"]:
            for t in r["turns"]:
                print("     👤", t["in"])
                for o in t["out"]:
                    print("     🤖", o.replace("\n", "\n        "))
    passed = sum(r["ok"] for r in results)
    print(f"\n{passed}/{len(results)} passed · mode={a.mode}" + (f" · tokens={usage}" if usage else ""))
    if a.mode == "model" and (not usage.get("calls_ok") or any(k.startswith("errors") for k in usage)):
        print("NOT A MODEL RUN: Claude calls failed, so replies came from the fixed rules. Result does not count.")
        passed = -1
    RUNS.mkdir(parents=True, exist_ok=True)
    (RUNS / f"{time.strftime('%Y%m%d-%H%M%S')}-{a.mode}.json").write_text(
        json.dumps({"mode": a.mode, "passed": passed, "total": len(results), "usage": usage, "results": results}, ensure_ascii=False), encoding="utf-8")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
