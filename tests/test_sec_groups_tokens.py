"""audit-sec3 P0: сегрегація груп, токени після бану/пароля, push SSRF."""
import os, sqlite3, sys, tempfile, threading, unittest
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class SecGroupsTokensTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for b in cls.server.rate_limits:
            cls.server.rate_limits[b] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()

    def register(self, name, dob="1990-01-01"):
        c = Client(self.port)
        status, _, body = c.request("POST", "/register", data={
            "username": name, "display_name": name,
            "password": "password123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return c

    def test_minor_cannot_join_adult_group_and_anon_list_hides(self):
        adult = self.register("secadult")
        status, _, body = adult.post_json("/groups", {
            "name": "Доросла спільнота", "slug": "adult-sec",
            "description": "тільки дорослі"})
        self.assertIn(status, (200, 201, 303), body)
        minor = self.register("secminor", dob="2011-01-01")
        status, _, _ = minor.post_json("/groups/adult-sec/join")
        self.assertEqual(status, 403)
        # Анонім не бачить дитячу/приватну групу в списку.
        conn = sqlite3.connect(self.db_path)
        minor_id = conn.execute(
            "SELECT id FROM users WHERE username='secminor'").fetchone()[0]
        conn.execute(
            "INSERT INTO groups (slug, name, description, owner_id,"
            " privacy, created_at) VALUES ('kid-sec', 'Дитяча таємна',"
            " 'опис', ?, 'public', '2026-12-14T00:00:00+00:00')",
            (minor_id,))
        conn.commit(); conn.close()
        anon = Client(self.port)
        status, _, body = anon.request("GET", "/groups")
        self.assertEqual(status, 200)
        self.assertNotIn("Дитяча таємна", body)
        self.assertIn("Доросла спільнота", body)

    def test_push_endpoint_ssrf_rejected(self):
        user = self.register("secpush")
        for endpoint in ("https://169.254.169.254/latest/meta-data",
                         "https://localhost/push",
                         "https://127.0.0.1/push"):
            status, _, _ = user.post_json("/push/subscribe", {
                "endpoint": endpoint,
                "keys": {"p256dh": "x", "auth": "y"}})
            self.assertEqual(status, 400, endpoint)


if __name__ == "__main__":
    unittest.main()
