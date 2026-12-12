#!/usr/bin/env bash
# Run ON THE SERVER from /opt/rounds-landing: sets the password of the registrations page
# (https://rounds-eg.com/leads/) for one user name. Type the password yourself when asked;
# it is stored only as a hash. Run again to change it, or with another name to add a person.
set -euo pipefail
cd "$(dirname "$0")"
USER_NAME="${1:-}"
[ -n "$USER_NAME" ] || { echo "usage: ./leads-password.sh <user-name>"; exit 1; }
[[ "$USER_NAME" =~ ^[a-z0-9._-]{2,32}$ ]] || { echo "user name: 2-32 of a-z 0-9 . _ -"; exit 1; }
mkdir -p private; touch private/htpasswd
HASH="$(openssl passwd -apr1)"          # asks for the password twice, shows nothing
grep -v "^${USER_NAME}:" private/htpasswd > private/htpasswd.new || true
printf '%s:%s\n' "$USER_NAME" "$HASH" >> private/htpasswd.new
chmod 644 private/htpasswd.new && mv private/htpasswd.new private/htpasswd
docker exec rounds-landing-web nginx -s reload
echo "== password set for $USER_NAME"
