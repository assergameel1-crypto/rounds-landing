#!/usr/bin/env bash
# Creates (or rotates) the secret cookie that keeps the team signed in to /leads/ for a year.
# Rotating it signs every device out; each then signs in once again with the leads password.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p private
TOKEN="$(openssl rand -hex 32)"
( umask 022  # no "always": the cookie must never ride on a 401
  printf 'map $cookie_rl_team $team_ok {\n    default 0;\n    "%s" 1;\n}\n' "$TOKEN" > private/team-map.conf
  printf 'add_header Set-Cookie "rl_team=%s; Path=/leads; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax";\n' "$TOKEN" > private/team-setcookie.conf )
echo "Team cookie written. Reload nginx: docker compose exec web nginx -s reload"
