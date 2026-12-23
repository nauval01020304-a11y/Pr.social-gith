"""Cloudflare Python Worker entry point for PR.social Manager.

Initial migration scaffold: exposes health and D1 connectivity checks.
Application routes are migrated in subsequent commits after D1 validation.
"""
from workers import Response, WorkerEntrypoint


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        url = request.url
        if url.endswith("/healthz"):
            return Response.json({
                "ok": True,
                "service": "prsocial-manager",
                "runtime": "cloudflare-workers",
            })

        if url.endswith("/api/db-check"):
            try:
                result = await self.env.DB.prepare(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).all()
                return Response.json({
                    "ok": True,
                    "database": "connected",
                    "tables": [row["name"] for row in result.results],
                })
            except Exception:
                return Response.json(
                    {"ok": False, "error": "D1 database check failed"},
                    status=500,
                )

        return Response.json({
            "ok": True,
            "service": "prsocial-manager",
            "message": "Cloudflare migration scaffold is running.",
            "endpoints": ["/healthz", "/api/db-check"],
        })
