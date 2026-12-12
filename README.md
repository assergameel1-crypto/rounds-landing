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

## Registrations

- Page: https://rounds-eg.com/leads/ (Arabic): numbers, charts, a table with search and filters,
  mark "contacted", notes, and an Excel (CSV) download. Behind a password set on the server with
  `./leads-password.sh <user-name>` (you type the password; only its hash is kept in `private/`).
  The page reads through PostgREST as `leads_reader` (select, and update of `contacted_at` and
  `notes` only); Nginx adds that role's token, so the browser never holds it. Not indexed.
- On the server: `./leads.sh > leads.csv` prints them as CSV.
