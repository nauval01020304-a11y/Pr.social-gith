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

    def test_read_only_prsocial_integration(self):
        source = (ROOT / "src" / "entry.py").read_text()
        for forbidden in ("follow_user", "like_media", "post_comment", "claim_task"):
            self.assertNotIn(forbidden, source)

    def test_required_migration_files_exist(self):
        for path in ("schema.sql", "wrangler.toml", "pyproject.toml", "src/entry.py"):
            self.assertTrue((ROOT / path).is_file(), path)

if __name__ == "__main__":
    unittest.main()
