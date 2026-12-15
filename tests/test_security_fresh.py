"""Аудит безпеки свіжими очима: CSRF, редиректи, Range медіа."""

import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class SecurityFreshTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def _register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "secret-password-1",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_fake_bearer_does_not_bypass_csrf(self):
        client = self._register("csrfuser")
        # Cookie-сесія + підроблений Bearer без CSRF-токена: заборонено.
        status, _, _ = client.request(
            "POST", "/posts", data={"body": "привіт"},
            headers={"Authorization": "Bearer orysa_fake"})
        self.assertEqual(status, 403)
        # Із справжнім CSRF-токеном — дозволено.
        status, _, body = client.request(
            "POST", "/posts",
            data={"body": "привіт", "csrf_token": client.csrf()})
        self.assertIn(status, (200, 303), body)

    def test_safe_local_url_rejects_external(self):
        for bad in ("//evil.com", "/\\evil.com", "https://evil.com",
                    "/ok\\evil", "/\n/evil", ""):
            self.assertEqual(social_app.safe_local_url(bad), "/")
        self.assertEqual(social_app.safe_local_url("/feed?x=1"),
                         "/feed?x=1")

    def test_media_range_returns_slice(self):
        upload_dir = Path(self.tmp.name) / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        name = "a" * 32 + ".mp4"
        (upload_dir / name).write_bytes(b"0123456789" * 100)
        owner = self._register("mediaowner")
        with sqlite3.connect(self.db) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'mediaowner'"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO posts (author_id, body, image_name,"
                " created_at) VALUES (?, 'відео', ?,"
                " '2026-12-14T00:00:00+00:00')", (uid, name))
        guest = Client(self.port)
        status, headers, body = guest.request(
            "GET", f"/media/{name}", headers={"Range": "bytes=10-19"})
        self.assertEqual(status, 206)
        self.assertEqual(body, "0123456789")
        self.assertEqual(headers["content-range"], ["bytes 10-19/1000"])
        status, headers, _ = guest.request(
            "GET", f"/media/{name}", headers={"Range": "bytes=5000-"})
        self.assertEqual(status, 416)
        # Повна віддача потоком і suffix-range дають точні байти.
        status, headers, body = guest.request("GET", f"/media/{name}")
        self.assertEqual(status, 200)
        self.assertEqual(body, "0123456789" * 100)
        self.assertEqual(headers["content-length"], ["1000"])
        status, headers, body = guest.request(
            "GET", f"/media/{name}", headers={"Range": "bytes=-5"})
        self.assertEqual((status, body), (206, "56789"))
        self.assertEqual(headers["content-range"], ["bytes 995-999/1000"])
        status, headers, body = guest.request("HEAD", f"/media/{name}")
        self.assertEqual((status, body), (200, ""))
        self.assertEqual(headers["content-length"], ["1000"])

    def test_cache_privacy_headers(self):
        client = self._register("cacheuser")
        # Персональний HTML і JSON не кешуються браузером/проксі.
        status, headers, _ = client.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], ["private, no-store"])
        status, headers, _ = client.request(
            "GET", "/calls/incoming",
            headers={"Accept": "application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], ["private, no-store"])
        # Медіа (голосові DM, історії) — private, не public: спільні
        # проксі не зберігають, браузер власника кешує immutable.
        upload_dir = Path(self.tmp.name) / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        name = "b" * 32 + ".mp4"
        (upload_dir / name).write_bytes(b"0123456789")
        with sqlite3.connect(self.db) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'cacheuser'"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO posts (author_id, body, image_name,"
                " created_at) VALUES (?, 'відео', ?,"
                " '2026-12-14T00:00:00+00:00')", (uid, name))
        status, headers, _ = client.request("GET", f"/media/{name}")
        self.assertEqual(status, 200)
        self.assertEqual(
            headers["cache-control"],
            ["private, max-age=31536000, immutable"])

    def test_age_gate_all_follow_paths(self):
        src = Path(social_app.__file__).read_text(encoding="utf-8")
        self.assertIn("age_band TEXT NOT NULL DEFAULT '13-15'", src)
        self.assertNotIn("age_band TEXT NOT NULL DEFAULT '18+'", src)
        # API follow, approve й імпорт мають вікову перевірку.
        self.assertGreaterEqual(src.count('age_band"] == "18+"'), 6)


if __name__ == "__main__":
    unittest.main()
