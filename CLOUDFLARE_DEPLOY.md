# Cloudflare Workers + D1 deployment

This is a migration branch; do not merge into main until deployment and smoke tests pass.

## D1 schema
Open the prsocial-manager-db database in Cloudflare Dashboard, choose Console, paste the complete schema.sql contents, and run it. Confirm accounts, events, and instagram_accounts exist.

## Worker secrets
Configure secrets in Cloudflare Worker settings (never commit values): ADMIN_USERNAME, ADMIN_PASSWORD, and PRSOCIAL_API_TOKEN. Optional variable: PRSOCIAL_API_BASE_URL (defaults to https://api.pr.social/api/v1). Instagram OAuth is not yet migrated; do not change its callback URL to this Worker yet.

## Deploy and smoke tests
Connect this branch to Cloudflare Workers Builds, use wrangler.toml, then test GET /healthz, GET /api/db-check, GET /api/accounts, add/remove a test username, and verify the rows in D1.

## Known remaining work
Instagram OAuth and token refresh are not migrated; dashboard still needs to target the Worker API; SQLite data is not copied automatically; monitor scheduling is not configured. The monitor must remain read-only: no task claiming, engagement actions, or automatic reporting.
