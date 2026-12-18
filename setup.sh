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
# JWT secret for the registrations page (leads_reader). Nginx holds the signed token, never the browser.
if ! grep -q '^PGRST_JWT_SECRET=' "$LAND/secrets.env"; then
  ( umask 077; printf 'PGRST_JWT_SECRET=%s\n' "$(openssl rand -hex 32)" >> "$LAND/secrets.env" )
fi
JWT_SECRET="$(sed -n 's#^PGRST_JWT_SECRET=##p' "$LAND/secrets.env")"
b64url() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
mkdir -p "$LAND/private"; chmod 755 "$LAND/private"
H="$(printf '{"alg":"HS256","typ":"JWT"}' | b64url)"
P="$(printf '{"role":"leads_reader","aud":"rounds-leads"}' | b64url)"
S="$(printf '%s.%s' "$H" "$P" | openssl dgst -sha256 -hmac "$JWT_SECRET" -binary | b64url)"
( umask 022; printf 'proxy_set_header Authorization "Bearer %s.%s.%s";\n' "$H" "$P" "$S" > "$LAND/private/reader-token.conf" )
# Claude analysis worker: its own PostgREST token (role leads_ai: places, times, role, gender only)
# and a private folder for the Anthropic key the owner pastes on the page.
mkdir -p "$LAND/ai-data"; chmod 700 "$LAND/ai-data"
PA="$(printf '{"role":"leads_ai","aud":"rounds-leads"}' | b64url)"
SA="$(printf '%s.%s' "$H" "$PA" | openssl dgst -sha256 -hmac "$JWT_SECRET" -binary | b64url)"
( umask 077; printf 'AI_PGRST_TOKEN=%s.%s.%s\nAI_ENABLED=%s\n' "$H" "$PA" "$SA" \
    "$( [ -f "$LAND/ai.env" ] && sed -n 's#^AI_ENABLED=##p' "$LAND/ai.env" | head -1 || true)" > "$LAND/ai.env.new" )
grep -q '^AI_ENABLED=.' "$LAND/ai.env.new" || sed -i 's#^AI_ENABLED=$#AI_ENABLED=1#' "$LAND/ai.env.new"
mv "$LAND/ai.env.new" "$LAND/ai.env"
# The page's password file. Empty means nobody can sign in yet: set it with ./leads-password.sh
[ -f "$LAND/private/htpasswd" ] || ( umask 022; : > "$LAND/private/htpasswd" )

PW="$(sed -n 's#^PGRST_DB_URI=postgres://leads_authenticator:\([^@]*\)@.*#\1#p' "$LAND/secrets.env")"
docker exec -i "$PG" sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres -v pw="$1"' _ "$PW" < db/roles.sql
docker exec -i "$PG" sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d rounds_leads' < db/schema.sql
echo "== database rounds_leads ready"

# 2. containers
docker compose -f compose.yml up -d
docker compose -f compose.yml restart postgrest web ai   # picks up schema, secret and config changes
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
