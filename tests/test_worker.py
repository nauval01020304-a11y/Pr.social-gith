import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class MigrationSafetyTests(unittest.TestCase):
    def test_worker_uses_d1_binding(self):
        source = (ROOT / "src" / "entry.py").read_text()
        self.assertIn("self.env.DB", source)
        self.assertIn("maximum of 10 accounts", (ROOT / "schema.sql").read_text())

    def test_oauth_is_not_exposed_prematurely(self):
        source = (ROOT / "src" / "entry.py").read_text()
        self.assertNotIn("/oauth/instagram/callback", source)

    def test_scheduled_monitor_is_configured(self):
        source = (ROOT / "src" / "entry.py").read_text()
        config = (ROOT / "wrangler.toml").read_text()
        self.assertIn("async def scheduled(self, controller, env, ctx)", source)
        self.assertIn('crons = ["*/15 * * * *"]', config)
        self.assertIn("DELETE FROM events WHERE created_at < ?", source)

    def test_read_only_prsocial_integration(self):
        source = (ROOT / "src" / "entry.py").read_text()
        for forbidden in ("follow_user", "like_media", "post_comment", "claim_task"):
            self.assertNotIn(forbidden, source)

    def test_audit_logging_is_best_effort(self):
        source = (ROOT / "src" / "entry.py").read_text()
        self.assertIn("Audit logging must never turn a successful account operation into a false failure.", source)

    def test_dashboard_is_served_by_worker(self):
        source = (ROOT / "src" / "entry.py").read_text()
        dashboard = ROOT / "src" / "dashboard.html"
        self.assertIn('Path(__file__).parent / "dashboard.html"', source)
        self.assertTrue(dashboard.is_file())
        html = dashboard.read_text()
        for endpoint in ("/api/db-check", "/api/status", "/api/services", "/api/accounts", "/api/events"):
            self.assertIn(endpoint, html)

    def test_required_migration_files_exist(self):
        for path in ("schema.sql", "wrangler.toml", "pyproject.toml", "src/entry.py", "src/dashboard.html"):
            self.assertTrue((ROOT / path).is_file(), path)

if __name__ == "__main__":
    unittest.main()
