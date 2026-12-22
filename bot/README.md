# Hadi for Rounds customers

Same template as the company Hadi (repo hadi-ameen), with customer-service content. Not connected to
any channel yet.

| Part | File | Change it when |
|---|---|---|
| Layer 1: persona | `PERSONA.md` | his voice should change |
| Layer 2: business | `BUSINESS.md` (+ approved lessons in the data folder) | a fact about Rounds changes |
| Layer 3: logic | `brain.py` | a rule changes: safety, handoff, price, age, links, sign-up |
| Self-review | `REFLECTION.md` | he repeats a mistake |
| Engine | `engine.py` | never for content |
| Memory and learning | `memory.py` | retention or the approval gate changes |
| Evals | `evals/cases.json`, `eval_runner.py` | every real mistake becomes a new case |

Before any change goes live:

    python3 bot/test_brain.py && python3 bot/test_engine.py
    python3 bot/eval_runner.py run --mode rules
    python3 bot/eval_runner.py run --mode model --yes     # on the server, where the key is

Status 2026-12-22: all three pass in rules mode. Model mode has never been run: there is no key outside
the server. Open: who gets the handoff alert and how; conversation retention (30 days is a placeholder,
not a decision); channel adapters.
