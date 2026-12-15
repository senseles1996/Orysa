"""Starter packs і Liquid Glass/lip-sync маркери (GitHub-знахідки)."""
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class StarterPackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_pack_follows_visible_adults_only(self):
        me = self.register("packme")
        self.register("packa")
        self.register("packb")
        self.register("packkid", dob="2012-01-01")
        status, _, body = me.request("GET", "/people")
        self.assertIn("starter-packs", body)
        self.assertIn("hue-", body)
        status, _, body = me.post_json("/people/starter-pack/creators")
        self.assertEqual(status, 200, body)
        conn = sqlite3.connect(self.db_path)
        followed = {r[0] for r in conn.execute(
            "SELECT u.username FROM follows f"
            " JOIN users u ON u.id = f.following_id"
            " JOIN users me ON me.id = f.follower_id"
            " WHERE me.username = 'packme'")}
        conn.close()
        self.assertIn("packa", followed)
        self.assertNotIn("packkid", followed)
        self.assertNotIn("packme", followed)

    def test_design_markers(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("Liquid Glass", css)
        self.assertIn(".person-photo.hue-5::before", css)
        calls = (ROOT / "static" / "calls.js").read_text(encoding="utf-8")
        self.assertIn("orysa:speaking", calls)
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        self.assertIn("speakingTarget", entry)
        licenses = (ROOT / "ASSETS_LICENSES.md").read_text(encoding="utf-8")
        self.assertIn("Starter packs", licenses)
        self.assertIn("AGPL", licenses)


if __name__ == "__main__":
    unittest.main()
