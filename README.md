# PR.social Manager

A Flask dashboard for PR.social API health checks, local username records, Instagram Business Login OAuth, and activity history.

## Current capabilities
- HTTP Basic Authentication on the backend.
- Up to 10 manually recorded usernames.
- PR.social API health and service-list checks (read-only).
- Instagram Business Login OAuth connection and disconnect.
- Instagram access tokens encrypted at rest with Fernet; token values are never exposed by API responses.
- Activity history and health endpoint at `/healthz`.

## Safety scope
The monitor and dashboard do not automatically claim PR.social tasks or perform Instagram follows, likes, comments, messaging, publishing, or completion reports. The Instagram OAuth integration currently reads the authorized profile and stores the connection securely.

## Required environment
See `META_SETUP.md` and `.env.example`. Never commit real credentials, access tokens, encryption keys, or database files.

## Local development
Install dependencies, set all required environment variables, then run:
```bash
pip install -r requirements.txt
gunicorn --workers 1 --bind 0.0.0.0:5000 app:app
```
For OAuth, use a public HTTPS callback URL registered exactly in Meta. GitHub Pages is static and cannot run OAuth callbacks.

## Deployment
The Render blueprint uses a paid Starter web service and persistent disk. It is not a free 24/7 deployment. A separate always-on worker and shared persistent database still require an appropriate hosting/database plan; do not assume GitHub Actions is a continuously running worker.
