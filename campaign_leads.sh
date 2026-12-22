#!/usr/bin/env bash
# Run ON THE SERVER from /opt/rounds-landing. Writes hadi-data/campaign_leads.json for Hadi's leads
# campaign: one entry per registered person, keyed by the SHA-256 of their number, holding only their
# invite code, two flags and m/f for the wording. No names, no numbers. Prints the count only. Safe to run again.
#   early   = among the first 100 car owners or the first 100 partners, by registration time
#   matched = someone with the other role registered the same from/to (exact text)
# A registration whose note starts with «تجريبي» (a test by the team) is left out of everything:
# it takes no first-100 place, matches nobody and gets no campaign reply.
set -euo pipefail
cd "$(dirname "$0")"
OUT=hadi-data/campaign_leads.json
docker exec -i rounds-postgres-1 sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d rounds_leads -At' > "$OUT.new" <<'SQL'
with r as (
  select l.*, row_number() over (partition by role order by created_at) as rk,
         exists (select 1 from api.leads o where o.role <> l.role and o.from_place = l.from_place and o.to_place = l.to_place
                 and coalesce(o.notes, '') not like 'تجريبي%') as matched
  from api.leads l where ref_code is not null and coalesce(l.notes, '') not like 'تجريبي%'
)
select coalesce(json_object_agg(encode(sha256(convert_to(phone, 'UTF8')), 'hex'),
       json_build_object('ref', ref_code, 'early', rk <= 100, 'matched', matched, 'g', case gender when 'female' then 'f' when 'male' then 'm' end)), '{}'::json) from r;
SQL
python3 - "$OUT.new" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
print("people:", len(d), "| first 100:", sum(v["early"] for v in d.values()), "| with someone on their route:", sum(v["matched"] for v in d.values()))
PY
chmod 644 "$OUT.new"; mv "$OUT.new" "$OUT"
