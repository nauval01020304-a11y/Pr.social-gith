"""PR.social Manager Cloudflare Worker.

Read-only PR.social integration. Instagram OAuth migration is intentionally
not exposed until the D1 token lifecycle and callback security are complete.
"""
import base64
import binascii
import re
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse, urlencode

from workers import Response, WorkerEntrypoint, fetch


def json_response(data, status=200):
    return Response.json(data, status=status, headers={
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    })


def now_iso():
    return datetime.now(timezone.utc).isoformat()


class Default(WorkerEntrypoint):
    async def scheduled(self, controller, env, ctx):
        # Read-only health check every 15 minutes; retain only 30 days of events.
        try:
            payload, status = await self._get_prsocial_services(env)
            cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            await env.DB.prepare(
                "DELETE FROM events WHERE created_at < ?"
            ).bind(cutoff).run()
            if status >= 400:
                await self._log("MONITOR_ERROR", payload.get("error", "PR.social API gagal."), env)
            else:
                services = payload.get("services", [])
                if not isinstance(services, list):
                    await self._log("MONITOR_ERROR", "Format daftar layanan API tidak valid.", env)
                else:
                    await self._log("MONITOR", f"API terhubung; {len(services)} layanan terdeteksi.", env)
        except Exception:
            await self._log("MONITOR_ERROR", "Pemeriksaan terjadwal gagal.", env)

    async def fetch(self, request):
        parsed = urlparse(request.url)
        path = parsed.path.rstrip("/") or "/"
        method = request.method.upper()

        if path == "/healthz" and method == "GET":
            try:
                result = await self.env.DB.prepare(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).all()
                tables = {row["name"] for row in result.results}
                required = {"accounts", "events", "instagram_accounts"}
                if not required.issubset(tables):
                    return json_response({
                        "ok": False,
                        "service": "prsocial-manager",
                        "runtime": "cloudflare-workers",
                        "database": "schema_incomplete",
                    }, 503)
                return json_response({
                    "ok": True,
                    "service": "prsocial-manager",
                    "runtime": "cloudflare-workers",
                    "database": "connected",
                })
            except Exception:
                return json_response({
                    "ok": False,
                    "service": "prsocial-manager",
                    "runtime": "cloudflare-workers",
                    "database": "unavailable",
                }, 503)

        if not await self._authorized(request):
            return Response("Login diperlukan.", status=401, headers={
                "WWW-Authenticate": 'Basic realm="PR.social Manager"',
                "Cache-Control": "no-store",
            })

        if method in ("POST", "DELETE") and not self._same_origin(request):
            return json_response({"ok": False, "error": "Origin tidak diizinkan."}, 403)

        if path == "/" and method == "GET":
            try:
                dashboard = (Path(__file__).parent / "dashboard.html").read_text(encoding="utf-8")
                return Response(dashboard, headers={
                    "Content-Type": "text/html; charset=utf-8",
                    "Cache-Control": "no-store",
                    "X-Content-Type-Options": "nosniff",
                    "X-Frame-Options": "DENY",
                    "Referrer-Policy": "no-referrer",
                })
            except Exception:
                return Response("Dashboard belum tersedia.", status=500)

        if path == "/favicon.ico":
            return Response(None, status=204)

        if path == "/api/db-check" and method == "GET":
            try:
                result = await self.env.DB.prepare(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).all()
                tables = [row["name"] for row in result.results]
                required = {"accounts", "events", "instagram_accounts"}
                return json_response({
                    "ok": required.issubset(set(tables)),
                    "database": "connected",
                    "tables": tables,
                    "missing_tables": sorted(required - set(tables)),
                })
            except Exception:
                return json_response({"ok": False, "error": "D1 database check failed"}, 500)

        if path == "/api/accounts" and method == "GET":
            try:
                rows = await self.env.DB.prepare(
                    "SELECT id, username, active, created_at FROM accounts ORDER BY id"
                ).all()
                return json_response({"accounts": rows.results, "limit": 10})
            except Exception:
                return json_response({"error": "Tidak dapat membaca akun dari D1."}, 500)

        if path == "/api/accounts" and method == "POST":
            try:
                body = await request.json()
            except Exception:
                return json_response({"ok": False, "message": "JSON tidak valid."}, 400)
            if not isinstance(body, dict):
                return json_response({"ok": False, "message": "Format data tidak valid."}, 400)
            username = str(body.get("username", "")).strip().lstrip("@")
            if not re.fullmatch(r"[A-Za-z0-9._]{1,30}", username):
                return json_response({"ok": False, "message": "Format username tidak valid."}, 400)
            try:
                count = await self.env.DB.prepare(
                    "SELECT COUNT(*) AS total FROM accounts"
                ).first()
                if count["total"] >= 10:
                    return json_response({"ok": False, "message": "Maksimal 10 akun."}, 400)
                await self.env.DB.prepare(
                    "INSERT INTO accounts (username, active, created_at) VALUES (?, 1, ?)"
                ).bind(username, now_iso()).run()
                await self._log("ACCOUNT", "Akun @" + username + " ditambahkan.")
                return json_response({"ok": True, "message": "Akun berhasil ditambahkan."}, 201)
            except Exception:
                return json_response({"ok": False, "message": "Username sudah ada atau D1 gagal menyimpan."}, 409)

        match = re.fullmatch(r"/api/accounts/(\d+)", path)
        if match and method == "DELETE":
            account_id = int(match.group(1))
            try:
                await self.env.DB.prepare(
                    "DELETE FROM accounts WHERE id = ?"
                ).bind(account_id).run()
                await self._log("ACCOUNT", "Akun ID " + str(account_id) + " dihapus.")
                return json_response({"ok": True, "message": "Akun dihapus."})
            except Exception:
                return json_response({"ok": False, "error": "Gagal menghapus akun."}, 500)

        if path == "/api/events" and method == "GET":
            try:
                rows = await self.env.DB.prepare(
                    "SELECT id, category, detail, created_at FROM events ORDER BY id DESC LIMIT 50"
                ).all()
                return json_response({"events": rows.results})
            except Exception:
                return json_response({"error": "Tidak dapat membaca riwayat."}, 500)

        if path == "/api/status" and method == "GET":
            payload, status = await self._get_prsocial_services()
            if status >= 400:
                return json_response(payload, status)
            services = payload.get("services", [])
            if not isinstance(services, list):
                return json_response({"ok": False, "error": "Format daftar layanan tidak valid."}, 502)
            return json_response({"ok": True, "service_count": len(services)})

        if path == "/api/services" and method == "GET":
            payload, status = await self._get_prsocial_services()
            return json_response(payload, status)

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
            supplied = base64.b64decode(auth[6:], validate=True).decode("utf-8")
            user, secret = supplied.split(":", 1)
            import secrets
            return secrets.compare_digest(user, username) and secrets.compare_digest(secret, password)
        except (ValueError, UnicodeDecodeError, binascii.Error):
            return False

    def _same_origin(self, request):
        origin = request.headers.get("Origin")
        if not origin:
            return True
        parsed_origin = urlparse(origin)
        parsed_request = urlparse(request.url)
        return (
            parsed_origin.scheme == parsed_request.scheme
            and parsed_origin.netloc == parsed_request.netloc
        )

    async def _log(self, category, detail, env=None):
        database = env or self.env
        try:
            await database.DB.prepare(
                "INSERT INTO events (category, detail, created_at) VALUES (?, ?, ?)"
            ).bind(category, detail[:2000], now_iso()).run()
        except Exception:
            # Audit logging must never turn a successful account operation into a false failure.
            return False
        return True

    async def _get_prsocial_services(self, env=None):
        bindings = env or self.env
        token = getattr(bindings, "PRSOCIAL_API_TOKEN", "")
        base = (
            getattr(bindings, "PRSOCIAL_API_BASE_URL", "") or "https://api.pr.social/api/v1"
        ).strip().rstrip("/")
        if not token:
            return {"error": "API token belum dikonfigurasi."}, 503
        try:
            url = base + "/services?" + urlencode({"api_token": token})
            response = await fetch(url, {"method": "GET"})
            if response.status >= 400:
                return {
                    "error": "PR.social API menolak permintaan.",
                    "http_status": response.status,
                }, 502
            payload = await response.json()
            if not isinstance(payload, dict):
                return {"error": "Format respons API tidak valid."}, 502
            if payload.get("error"):
                return {"error": "PR.social API mengembalikan kesalahan."}, 502
            if not isinstance(payload.get("services"), list):
                return {"error": "Respons PR.social tidak berisi daftar layanan yang valid."}, 502
            return payload, 200
        except Exception:
            return {"error": "Tidak dapat terhubung ke PR.social API."}, 502
