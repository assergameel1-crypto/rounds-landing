#!/usr/bin/env bash
# Run once ON THE SERVER from /opt/rounds-landing, after db/schema.sql: fills wa_in_at / wa_out_at from what is already known.
# Only empty fields are filled, so it is safe to run again. Prints counts only.
#   $1 (optional) = a file of invite codes, one per line, of the people the 25 Dec message went to
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - "${1:-}" <<'PY' | docker exec -i rounds-postgres-1 sh -c 'psql -qAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d rounds_leads'
import json, re, sys
out = ["begin;",
       # registered by Hadi inside a WhatsApp chat: they wrote and he answered
       "update api.leads set wa_in_at = created_at, wa_out_at = coalesce(wa_out_at, created_at) where source like 'hadi_wa%' and wa_in_at is null;"]
last = {}
for line in open("hadi-data/campaign.jsonl", encoding="utf-8"):
    d = json.loads(line)
    if re.fullmatch(r"[a-z0-9]{6}", str(d.get("ref"))):
        last[d["ref"]] = max(int(d["ts"]), last.get(d["ref"], 0))
for ref, ts in last.items():
    out.append(f"update api.leads set wa_in_at = greatest(wa_in_at, to_timestamp({ts})), wa_out_at = greatest(wa_out_at, to_timestamp({ts})) where ref_code = '{ref}';")
if sys.argv[1]:
    refs = [r for r in open(sys.argv[1]).read().split() if re.fullmatch(r"[a-z0-9]{6}", r)]
    out.append("update api.leads set wa_out_at = timestamptz '2026-12-25 10:11+02' where wa_out_at is null and ref_code in (" + ",".join(f"'{r}'" for r in refs) + ");")
out += ["commit;", "select 'wrote to us', count(wa_in_at), '| we wrote', count(wa_out_at), '| all', count(*) from api.leads;"]
print("\n".join(out))
PY
