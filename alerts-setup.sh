#!/usr/bin/env bash
# Turn on Hadi's WhatsApp alerts to the team (bot/alerts.py). Run once on the server, after the template is approved:
#   bash /opt/rounds-landing/alerts-setup.sh <tech ids, comma separated> <care ids> <automation id>
# It asks for the provider's API key. The key is not shown, not logged, and kept only in ai-data/manychat.key.
set -euo pipefail
LAND="${LAND:-/opt/rounds-landing}"
API="${API:-https://api.manychat.com/fb/page/getInfo}"
[[ "${1:-}" =~ ^[0-9]+(,[0-9]+)*$ && "${2:-}" =~ ^[0-9]+(,[0-9]+)*$ && "${3:-}" =~ ^content[0-9_]+$ ]] || { echo "usage: $0 TECH_IDS CARE_IDS FLOW"; exit 1; }
KEYFILE="$LAND/ai-data/manychat.key" ENVFILE="$LAND/hadi.env"

read -rsp "الصق مفتاح ماني شات ودوس Enter (مش هيظهر): " KEY; echo
KEY="$(printf %s "$KEY" | tr -d '[:space:]')"
[[ "$KEY" =~ ^[0-9]+:[A-Za-z0-9]+$ ]] || { echo "✗ ده مش شكل المفتاح. ما اتغيرش أي حاجة."; exit 1; }
# by stdin, so the key is not in the list of running programs
printf 'header = "Authorization: Bearer %s"\n' "$KEY" | curl -fsS -m 20 -o /dev/null -K - "$API" || { echo "✗ ماني شات رفض المفتاح. ما اتغيرش أي حاجة."; exit 1; }

umask 077
printf %s "$KEY" > "$KEYFILE.new" && mv "$KEYFILE.new" "$KEYFILE"
[ -z "$(tail -c1 "$ENVFILE")" ] || echo >> "$ENVFILE"
cp -p "$ENVFILE" "$ENVFILE.new"  # same owner and mode
{ grep -vE '^(HADI_TEAM_TECH|HADI_TEAM_CARE|HADI_ALERT_FLOW)=' "$ENVFILE" || true; printf 'HADI_TEAM_TECH=%s\nHADI_TEAM_CARE=%s\nHADI_ALERT_FLOW=%s\n' "$1" "$2" "$3"; } > "$ENVFILE.new"
mv "$ENVFILE.new" "$ENVFILE"

cd "$LAND"
docker compose up -d --no-deps hadi  # a restart alone does not read hadi.env again
sleep 3
docker exec rounds-landing-hadi python /bot/alerts.py status
echo "✓ تنبيهات الفريق اشتغلت"
