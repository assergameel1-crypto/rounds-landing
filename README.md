# Rounds landing page (rounds-eg.com)

Separate from the Rounds app code. Runs on the same Hostinger VPS as its own Compose project
(`rounds-landing`) and its own database (`rounds_leads`) inside the existing PostgreSQL server.

| Part | What |
|---|---|
| `site/` | the static page (HTML/CSS/JS, Tajawal font under OFL) |
| `web/default.conf` | Nginx in `rounds-landing-web`: serves `site/`, sends `POST /api/leads` to PostgREST, 6 requests/min per IP |
| `compose.yml` | `rounds-landing-web` + `rounds-landing-postgrest`, on the `rounds_default` network |
| `db/` | `rounds_leads` database; the web form can only insert rows (no read, update, delete) |
| `host-nginx/` | the two site includes added to the main Rounds Nginx |
| `site/leads/` | the registrations page (password at Nginx) |
| `private/` (server only, not in git) | `htpasswd` and the reader token Nginx adds |

## Install / update on the server

```bash
git clone https://github.com/<owner>/rounds-landing /opt/rounds-landing   # first time
cd /opt/rounds-landing && git pull && ./setup.sh
/opt/rounds/app/deploy/scripts/issue-cert.sh rounds-eg.com                # once DNS points here
/opt/rounds/app/deploy/scripts/issue-cert.sh www.rounds-eg.com
```

## For the main Rounds deploy (Essam)

`deploy.sh` rewrites `/opt/rounds/config/sites` and `render-nginx.sh` copies only the release's
`deploy/nginx/*.inc`, so a deploy drops the landing site. Keep it by adding to the deploy code:

1. `host-nginx/landing.inc` and `host-nginx/landingwww.inc` into `deploy/nginx/`.
2. Two lines in the `sites` file written by `deploy.sh`: `landing rounds-eg.com` and `landingwww www.rounds-eg.com`.

Nothing else in the app stack changes.

## Invitation links (30 Dec 2026)

- `/i/<code>` opens the app where it is installed; otherwise it is the page `site/i/index.html` with `invite.js` and `invite.css`.
  It has the look of the app's sign-in pages at night (30 Dec 2026) and does not load `styles.css`. The main button is the store of the
  phone in hand; a computer gets both.
  A code in the wrong form is not shown. A code that is nobody's is taken away after the app's API says so at `/i/<code>/known`
  (main Nginx, `landing.app.inc` in the app's repository); until that is deployed every well-formed code is shown.
- `site/.well-known/apple-app-site-association` and `site/.well-known/assetlinks.json` let the link open the app. They must be live
  **before** the app version that has the links is installed.
- The fingerprint in `assetlinks.json` is the one of Play's app signing key (Play Console > App integrity). A build signed with another key, such as one
  made on a developer's machine, opens the page and not the app.
- When Android is published: `ANDROID = true` in `site/invite.js`.

## Registrations

- Three views over one filter (26 Dec 2026): `#sum` (who registered: a gender x role table whose numbers are the filter, ladies-only
  rounds, what is missing, sources), `#routes` (routes with both sides, or missing a car owner / a partner; «same time» = departures
  within 30 minutes) and `#set` (Claude key, places, how numbers are counted), `#names` (search, filters, 30 people at a time, Excel of what the filter shows).
- WhatsApp on the registration (26 Dec 2026): `wa_in_at` (they wrote), `wa_out_at` (we wrote), `wa_said` (what they say changed), written by
  `api.wa_seen()` from `bot/wa_status.py` after every WhatsApp turn; `db/wa_backfill.sh` filled the past once. A message sent by hand from
  the WhatsApp app must call `wa_seen` with `p_out` too.
- Page: https://rounds-eg.com/leads/ (Arabic): numbers, charts, a table with search and filters,
  mark "contacted", notes, and an Excel (CSV) download. Behind a password set on the server with
  `./leads-password.sh <user-name>` (you type the password; only its hash is kept in `private/`).
  The page reads through PostgREST as `leads_reader` (select, and update of `contacted_at` and
  `notes` only); Nginx adds that role's token, so the browser never holds it. Not indexed.
- On the server: `./leads.sh > leads.csv` prints them as CSV.

## App figures (29 Dec 2026)

- `#app` on the registrations page: downloads, accounts, who got in, and where people stop. Counts only, never a person.
- Kept by `rounds-landing-ai` in `ai-data/app_stats.json` (server only) and served at `/leads/ai/app`, behind the page's sign-in. Never
  under `site/`, and no real figure goes in this repository.
- Store figures are typed on the page («سجّل أرقام المتجر»), each with its own day: neither store sends them here.
- The app's own counts: `private/app-snapshot.sh` on the server (not in git: it names the app's tables), counts only, in a read-only
  transaction. Asked for by the Founder on 29 Dec 2026. `rounds-app-snapshot.timer` runs it at 5 minutes past every hour and at
  23:55 Cairo; `rounds-app-snapshot.path` runs it when the page is opened (the page asks the worker, which only writes
  `ai-data/app_request`, at most once a minute). No container here reaches the app's database.
- A reading that fails leaves the last figures and their time; the page says so when they are more than 3 hours old.
- Android is a closed test, so the page shows iPhone only. Its figures are still kept: turn on `ANDROID` in `site/leads/app.js` when it is
  published.
- iPhone and Android accounts are «at least»: only people who allowed notifications and are signed in can be told apart.
- Install: `cp app-refresh/* /etc/systemd/system/ && systemctl daemon-reload && systemctl enable --now rounds-app-snapshot.timer rounds-app-snapshot.path`.
  Stop: `systemctl disable --now rounds-app-snapshot.timer rounds-app-snapshot.path`. Look: `journalctl -u rounds-app-snapshot -n 20`.

## Claude analysis (`ai/worker.py`, container `rounds-landing-ai`)

- What it does: once a day (about 05:00 UTC) or on «حلّل دلوقتي» on the registrations page, it
  puts every typed place into an area and a zone with Claude Haiku 5.5 (saved in `api.place_ai`;
  the page uses it only where the rules in `places.js` find nothing), computes the numbers itself
  (areas, zones, corridors, owners vs partners, matching departure hours, last 7 days) and asks
  Claude Sonnet 5.5 for a short Arabic report about those numbers (`api.ai_reports`).
- Privacy: the worker's database role `leads_ai` can read only role, gender, from/to place,
  departure/return hour and the registration time. Names, phones, birth dates and notes are never
  read, so they are never sent to Claude.
- Key: the owner pastes the Anthropic API key himself on the page («مفتاح Claude API»). It is kept
  in `ai-data/anthropic.key` (mode 600, not in git), never logged and never shown again (last 4
  characters only). «امسح المفتاح» removes it.
- Cost: a few cents per run (each report records its cost in USD); well under 5 USD a month.
- Kill switch: set `AI_ENABLED=0` in `/opt/rounds-landing/ai.env`, then
  `docker compose -f compose.yml up -d ai`. The page keeps working without the worker.
