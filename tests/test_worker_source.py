from pathlib import Path
import ast
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WorkerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / "src" / "entry.py").read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_worker_source_compiles(self):
        compile(self.source, "src/entry.py", "exec")

    def test_uses_cloudflare_native_fetch(self):
        self.assertIn("from workers import Response, WorkerEntrypoint, fetch", self.source)
        self.assertNotIn("import requests", self.source)

    def test_public_health_check_verifies_d1_schema(self):
        self.assertIn('if path == "/healthz" and method == "GET":', self.source)
        self.assertIn('"database": "connected"', self.source)
        self.assertIn('"database": "unavailable"', self.source)

    def test_read_only_api_routes_exist(self):
        for route in ("/api/status", "/api/services", "/api/accounts", "/api/events"):
            self.assertIn(route, self.source)

    def test_dashboard_does_not_inject_external_error_text_as_html(self):
        html = (ROOT / "src" / "dashboard.html").read_text(encoding="utf-8")
        self.assertIn("note.textContent=empty", html)
        self.assertNotIn("container.innerHTML='<small>'+empty", html)

    def test_api_error_payload_is_not_reported_as_connected(self):
        self.assertIn('if payload.get("error"):', self.source)
        self.assertIn('not isinstance(payload.get("services"), list)', self.source)

    def test_account_limit_is_ten(self):
        self.assertIn('"Maksimal 10 akun."', self.source)

    def test_no_automated_engagement_endpoints(self):
        for forbidden in ("/follow", "/like", "/comment", "/getOrders", "/report"):
            self.assertNotIn(forbidden, self.source)


if __name__ == "__main__":
    unittest.main()
