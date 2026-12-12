#!/usr/bin/env bash
# Run ON THE SERVER as root from /opt/rounds-landing. Safe to run again.
#  1. creates the rounds_leads database and its two roles (first run makes a random password)
#  2. starts the landing containers (Compose project rounds-landing)
#  3. adds rounds-eg.com and www.rounds-eg.com to the main Rounds Nginx; restores the old
#     Nginx config if the new one does not pass `nginx -t`
set -euo pipefail
cd "$(dirname "$0")"
LAND=/opt/rounds-landing
DEPLOY=/opt/rounds/app/deploy
SITES=/opt/rounds/config/sites
PG=rounds-postgres-1

docker inspect "$PG" >/dev/null
docker network inspect rounds_default >/dev/null

# 1. database
if [ ! -f "$LAND/secrets.env" ]; then
  PW="$(openssl rand -hex 24)"
  umask 077
  printf 'PGRST_DB_URI=postgres://leads_authenticator:%s@postgres:5432/rounds_leads\n' "$PW" > "$LAND/secrets.env"
fi
PW="$(sed -n 's#^PGRST_DB_URI=postgres://leads_authenticator:\([^@]*\)@.*#\1#p' "$LAND/secrets.env")"
docker exec -i "$PG" sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres -v pw="$1"' _ "$PW" < db/roles.sql
docker exec -i "$PG" sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d rounds_leads' < db/schema.sql
echo "== database rounds_leads ready"

# 2. containers
docker compose -f compose.yml up -d
docker compose -f compose.yml restart postgrest   # picks up schema changes
echo "== landing containers up"

# 3. main Nginx (backup first; restore if the test fails)
BK="/opt/rounds/nginx/conf.d.bak-$(date +%Y%m%d%H%M%S)"
cp -a /opt/rounds/nginx/conf.d "$BK"
cp -a "$SITES" "$BK.sites"
install -m 644 host-nginx/landing.inc host-nginx/landingwww.inc "$DEPLOY/nginx/"
grep -q '^landing rounds-eg.com$' "$SITES" || echo 'landing rounds-eg.com' >> "$SITES"
grep -q '^landingwww www.rounds-eg.com$' "$SITES" || echo 'landingwww www.rounds-eg.com' >> "$SITES"
if ! "$DEPLOY/scripts/render-nginx.sh" || ! docker exec rounds-nginx-1 nginx -t -q; then
  echo "!! nginx test failed: restoring $BK"
  rm -rf /opt/rounds/nginx/conf.d && cp -a "$BK" /opt/rounds/nginx/conf.d && cp -a "$BK.sites" "$SITES"
  docker exec rounds-nginx-1 nginx -t -q && docker exec rounds-nginx-1 nginx -s reload
  exit 1
fi
echo "== main Nginx serves rounds-eg.com and www.rounds-eg.com (backup: $BK)"
