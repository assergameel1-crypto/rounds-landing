#!/usr/bin/env bash
# Run ON THE SERVER: prints the registrations as CSV (newest first).
#   /opt/rounds-landing/leads.sh > leads.csv
docker exec -i rounds-postgres-1 sh -c 'psql -q -U "$POSTGRES_USER" -d rounds_leads -c "\copy (select created_at at time zone '"'"'Africa/Cairo'"'"' as created_cairo, name, phone, birth_date, gender, role, from_place, to_place, language, source from api.leads order by created_at desc) to stdout with csv header"'
