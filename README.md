# PR.social Manager — Cloudflare Workers + D1

Dashboard and read-only PR.social API monitor built on Cloudflare Python Workers and D1.

## Current scope

- Cloudflare Worker serves the dashboard and its API on the same origin.
- D1 stores manually entered usernames and recent activity events.
- Maximum of 10 usernames, enforced by both the API and a D1 trigger.
- HTTP Basic Authentication protects the dashboard and all API endpoints except `/healthz`.
- PR.social service list is read-only and checked automatically every 15 minutes (UTC) by a Cloudflare Cron Trigger. No task claiming, follows, likes, comments, messages, publishing, or completion reports.
- Instagram OAuth is **not yet migrated** to this Cloudflare Worker. The `instagram_accounts` table is reserved for a later secure migration; do not use it to store plaintext tokens.

## Cloudflare setup

1. Create the D1 database named `prsocial-manager-db`.
2. Apply `schema.sql` to that database.
3. Ensure `wrangler.toml` points to the correct D1 database ID.
4. In Worker Settings → Variables and Secrets, configure these runtime secrets:
   - `ADMIN_USERNAME`
   - `ADMIN_PASSWORD`
   - `PRSOCIAL_API_TOKEN`
5. Optionally set the non-secret variable `PRSOCIAL_API_BASE_URL` to `https://api.pr.social/api/v1`. If omitted or blank, the Worker uses that default.
6. In Cloudflare Workers > your Worker > Settings > Build > Branch control, set the production branch to `cloudflare-workers-d1` (not `main`) while this migration is being tested. Cloudflare defaults to the Git repository's default branch, usually `main`.
7. Deploy using Cloudflare Workers Builds with root directory `/`, build command `uv sync`, and deploy command `uv run pywrangler deploy`.

Do not put secret values in GitHub files, commits, screenshots, or chat messages.

## Routes

- `/healthz` — public readiness check for the Worker runtime and required D1 tables; does not expose secrets or database contents.
- `/` — authenticated dashboard.
- `/api/db-check` — D1 schema check.
- `/api/status` — PR.social connection status and service count.
- `/api/services` — read-only PR.social service response.
- `/api/accounts` — list/add manually tracked usernames.
- `/api/accounts/{id}` — delete a tracked username.
- `/api/events` — latest 50 audit events. Scheduled monitor events older than 30 days are pruned.

## Local checks

```bash
uv sync
python -m py_compile src/entry.py
python -m unittest discover -s tests -v
```

## Important limitations

- A successful GitHub Actions static check is not proof of a successful Cloudflare deployment.
- D1 data persists independently of Worker deployments.
- The Worker currently stores username records only; it does not connect or control Instagram accounts.
- OAuth must not be enabled until callback validation, token encryption/key management, refresh, disconnect, and account ownership checks have been implemented and tested.
- The legacy Flask/Render deployment instructions on the `main` branch are separate from this Cloudflare migration branch.
