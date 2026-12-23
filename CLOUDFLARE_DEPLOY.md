# Cloudflare Workers + D1 deployment

This is a migration branch. Do not merge into main until the Worker is deployed and smoke-tested.

## D1 schema

Open the `prsocial-manager-db` database in Cloudflare Dashboard, choose **Console**, paste the complete contents of `schema.sql`, and run it. Then check that `accounts`, `events`, and `instagram_accounts` exist.

The Worker endpoint `/api/db-check` verifies the binding and required tables after deployment.

## Worker secrets

In the Worker settings, configure these as **Secrets** (never commit their values):

- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `PRSOCIAL_API_TOKEN`

Optional variable:

- `PRSOCIAL_API_BASE_URL` — defaults to `https://api.pr.social/api/v1`

Do not put credentials in `wrangler.toml`, GitHub Actions YAML, or the dashboard source.

## Build and deploy

In Cloudflare Dashboard, open Workers & Pages > `prsocial-manager` > Settings > Build. Connect the repository to branch `cloudflare-workers-d1`; keep the root directory as `/`.

For a Python Worker, use this deployment command:

```bash
uvx --from workers-py pywrangler deploy
```

Leave the Build command empty. `pywrangler deploy` reads `pyproject.toml`, prepares the Python package bundle, and deploys the Worker. Using `uvx --from workers-py` fetches the CLI explicitly, avoiding a `Failed to spawn: pywrangler` error when the CLI is not available in the build environment's `uv run` environment.

The Worker entry point is `src/entry.py`; D1 binding is `DB`. The Python Worker uses Cloudflare's native outbound Fetch API instead of the standard `requests` networking library.

Do not merge this migration branch into `main` just to force a deploy, because the legacy app and Render configuration still live there.

## Smoke tests

After deployment, test these endpoints over HTTPS:

1. `GET /healthz` — public health check.
2. `GET /api/db-check` — requires Basic Auth and must list all three tables.
3. `GET /api/accounts` — requires Basic Auth.
4. `POST /api/accounts` — add a temporary test username; verify it appears in D1.
5. `DELETE /api/accounts/{id}` — remove the temporary test username.
6. `GET /api/status` and `GET /api/services` — require the PR.social secret.

## Not migrated / not ready

- Instagram OAuth, callback, token encryption, and token refresh have not been migrated to Workers/D1. Keep the existing Meta callback configuration unchanged.
- The legacy GitHub Pages dashboard is separate; use the authenticated Worker dashboard URL for this migration. Do not add permissive CORS to work around that.
- SQLite data is not copied automatically into D1.
- The Cloudflare Cron Trigger performs a read-only PR.social service check every 15 minutes (UTC). No task claiming, follow/like/comment, messaging, publishing, or automatic task reporting is implemented.
- The Python Worker code must still pass a real Cloudflare deployment and endpoint tests before production use.
