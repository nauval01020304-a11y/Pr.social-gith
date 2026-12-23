# Meta Instagram Login setup

The backend implements Instagram Business Login (OAuth authorization-code flow).
Use only Instagram Business or Creator accounts supported by Meta's Instagram API.

## Meta app setup
1. Create an app at https://developers.facebook.com/ and add the Instagram product / Instagram Login use case.
2. In Instagram API setup, configure Business Login and add this exact redirect URI:
   https://YOUR-HOSTNAME/oauth/instagram/callback
3. Add your own Instagram account as an Instagram Tester if the app is in Development mode, then accept the invitation in Instagram.
4. Request only `instagram_business_basic` for the current profile-connection feature.
5. Copy the Instagram App ID and Instagram App Secret into hosting environment variables. Never commit them.

## Required server environment
- `META_INSTAGRAM_APP_ID`
- `META_INSTAGRAM_APP_SECRET`
- `INSTAGRAM_REDIRECT_URI` (must exactly match Meta configuration)
- `FLASK_SECRET_KEY` (long random secret, stable across restarts)
- `META_TOKEN_ENCRYPTION_KEY` (Fernet key; generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)
- `ADMIN_USERNAME`, `ADMIN_PASSWORD`
- `PRSOCIAL_API_TOKEN`
- `DB_PATH` on persistent storage

OAuth tokens are encrypted at rest and never returned by account-list endpoints. Do not expose logs, secrets, or token values. The current integration connects/disconnects accounts and reads the authorized profile; it does not publish, message, follow, like, or comment.

## Important
GitHub Pages is a static site and cannot execute this OAuth callback or store tokens. Deploy this Flask backend to a public HTTPS host first. Free hosts that sleep or have ephemeral storage are not suitable for dependable 24/7 monitoring. App Review / Advanced Access may be required before users outside app roles and testers can connect.
