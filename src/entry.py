"""PR.social Manager Cloudflare Worker migration foundation."""
import json
import re
from datetime import datetime, timezone
from workers import Response, WorkerEntrypoint


def json_response(data, status=200):
    return Response.json(data, status=status, headers={
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    })


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = request.url.split("?", 1)[0]
        method = request.method.upper()
        if path.endswith("/healthz") and method == "GET":
            return json_response({"ok": True, "service": "prsocial-manager",
                                  "runtime": "cloudflare-workers"})
        if not await self._authorized(request):
            return Response("Login diperlukan.", status=401, headers={
                "WWW-Authenticate": 'Basic realm="PR.social Manager"',
                "Cache-Control": "no-store",
            })
        if path.endswith("/api/db-check") and method == "GET":
            try:
                result = await self.env.DB.prepare(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).all()
                return json_response({"ok": True, "database": "connected",
                                      "tables": [row["name"] for row in result.results]})
            except Exception:
                return json_response({"ok": False, "error": "D1 database check failed"}, 500)
        if path.endswith("/api/accounts") and method == "GET":
            rows = await self.env.DB.prepare(
                "SELECT id, username, active, created_at FROM accounts ORDER BY id"
            ).all()
            return json_response({"accounts": rows.results})
        if path.endswith("/api/accounts") and method == "POST":
            try:
                body = await request.json()
            except Exception:
                return json_response({"ok": False, "message": "JSON tidak valid."}, 400)
            username = str(body.get("username", "")).strip().lstrip("@")
            if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", username):
                return json_response({"ok": False, "message": "Format username tidak valid."}, 400)
            count = await self.env.DB.prepare("SELECT COUNT(*) AS total FROM accounts").first()
            if count["total"] >= 10:
                return json_response({"ok": False, "message": "Maksimal 10 akun."}, 400)
            try:
                await self.env.DB.prepare(
                    "INSERT INTO accounts (username, active, created_at) VALUES (?, 1, ?)"
                ).bind(username, now_iso()).run()
            except Exception:
                return json_response({"ok": False, "message": "Username sudah terdaftar."}, 409)
            await self._log("ACCOUNT", "Akun @" + username + " ditambahkan.")
            return json_response({"ok": True, "message": "Akun berhasil ditambahkan."}, 201)
        match = re.fullmatch(r"/api/accounts/(\d+)", path)
        if match and method == "DELETE":
            account_id = int(match.group(1))
            await self.env.DB.prepare("DELETE FROM accounts WHERE id = ?").bind(account_id).run()
            await self._log("ACCOUNT", "Akun ID " + str(account_id) + " dihapus.")
            return json_response({"ok": True, "message": "Akun dihapus."})
        if path.endswith("/api/events") and method == "GET":
            rows = await self.env.DB.prepare(
                "SELECT id, category, detail, created_at FROM events ORDER BY id DESC LIMIT 50"
            ).all()
            return json_response({"events": rows.results})
        if path.endswith("/api/status") and method == "GET":
            return await self._prsocial_status()
        if path.endswith("/api/services") and method == "GET":
            return await self._prsocial_services()
        return json_response({"ok": False, "error": "Not found"}, 404)

    async def _authorized(self, request):
        username = getattr(self.env, "ADMIN_USERNAME", "")
        password = getattr(self.env, "ADMIN_PASSWORD", "")
        if not username or not password:
            return False
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Basic "):
            return False
        try:
            import base64
            supplied = base64.b64decode(auth[6:]).decode("utf-8")
            user, secret = supplied.split(":", 1)
            return user == username and secret == password
        except Exception:
            return False

    async def _log(self, category, detail):
        await self.env.DB.prepare(
            "INSERT INTO events (category, detail, created_at) VALUES (?, ?, ?)"
        ).bind(category, detail[:2000], now_iso()).run()

    async def _prsocial_services(self):
        token = getattr(self.env, "PRSOCIAL_API_TOKEN", "")
        base = getattr(self.env, "PRSOCIAL_API_BASE_URL",
                       "https://api.pr.social/api/v1").rstrip("/")
        if not token:
            return json_response({"error": "API token belum dikonfigurasi."}, 503)
        try:
            import requests
            response = requests.get(base + "/services",
                                    params={"api_token": token}, timeout=20)
            payload = response.json()
            if response.status_code >= 400:
                return json_response({"error": "PR.social API menolak permintaan.",
                                      "http_status": response.status_code}, 502)
            if not isinstance(payload, dict):
                return json_response({"error": "Format respons API tidak valid."}, 502)
            return json_response(payload)
        except Exception:
            return json_response({"error": "Tidak dapat terhubung ke PR.social API."}, 502)

    async def _prsocial_status(self):
        result = await self._prsocial_services()
        if result.status >= 400:
            return result
        try:
            payload = json.loads(result.body)
            services = payload.get("services", [])
            return json_response({"ok": isinstance(services, list),
                                  "service_count": len(services) if isinstance(services, list) else 0})
        except Exception:
            return json_response({"ok": False, "error": "Respons API tidak valid."}, 502)
