"""API v1: тренди й спільноти (приватність, власник, авторизація)."""

import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class ApiTrendsCommunitiesTest(unittest.TestCase):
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

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_trends_and_communities(self):
        owner = self.register("comm_owner")
        outsider = self.register("comm_outsider")
        teen = self.register("comm_teen", dob="2012-01-01")

        status, _, body = owner.request(
            "POST", "/api/v1/posts",
            json_body={"body": "Світанок над містом #світанок"},
            headers={"X-CSRF-Token": owner.csrf()})
        self.assertEqual(status, 201, body)

        with social_app.connect(self.db) as conn:
            ids = {r["username"]: r["id"] for r in conn.execute(
                "SELECT id, username FROM users")}
            now = social_app.now_iso()
            conn.execute(
                "INSERT INTO groups (slug, name, description, owner_id,"
                " privacy, rules, kind, created_at) VALUES"
                " ('dawn-club', 'Клуб світанку', 'Образи й світло', ?,"
                "  'public', 'Повага', 'community', ?)",
                (ids["comm_owner"], now))
            conn.execute(
                "INSERT INTO groups (slug, name, owner_id, privacy,"
                " kind, created_at) VALUES"
                " ('secret-club', 'Таємний клуб', ?, 'private',"
                "  'community', ?)", (ids["comm_owner"], now))
            conn.execute(
                "INSERT INTO groups (slug, name, owner_id, privacy,"
                " kind, created_at) VALUES"
                " ('teen-club', 'Клуб підлітка', ?, 'public',"
                "  'community', ?)", (ids["comm_teen"], now))
            for slug, uid in (("dawn-club", ids["comm_owner"]),
                              ("secret-club", ids["comm_owner"])):
                gid = conn.execute(
                    "SELECT id FROM groups WHERE slug = ?",
                    (slug,)).fetchone()["id"]
                conn.execute(
                    "INSERT INTO group_members (group_id, user_id, role,"
                    " joined_at) VALUES (?, ?, 'owner', ?)",
                    (gid, uid, now))
            conn.commit()

        # Без авторизації — 401 problem+json.
        anon = Client(self.port)
        for path in ("/api/v1/trends", "/api/v1/communities",
                     "/api/v1/communities/dawn-club"):
            status, headers, _ = anon.request("GET", path)
            self.assertEqual(status, 401, path)

        # Тренди: канонічна тема з унікальними людьми.
        status, _, body = outsider.request("GET", "/api/v1/trends")
        self.assertEqual(status, 200, body)
        tags = [t["tag"] for t in json.loads(body)["data"]]
        self.assertIn("світанок", tags)

        # Список: публічні видно, приватна чужому — ні.
        status, _, body = outsider.request("GET", "/api/v1/communities")
        slugs = [c["slug"] for c in json.loads(body)["data"]]
        self.assertIn("dawn-club", slugs)
        self.assertIn("teen-club", slugs)
        self.assertNotIn("secret-club", slugs)
        # Власник-учасник бачить свою приватну.
        status, _, body = owner.request("GET", "/api/v1/communities")
        slugs = [c["slug"] for c in json.loads(body)["data"]]
        self.assertIn("secret-club", slugs)

        # Деталі публічної: власник-дорослий відкритий.
        status, _, body = outsider.request(
            "GET", "/api/v1/communities/dawn-club")
        self.assertEqual(status, 200, body)
        data = json.loads(body)["data"]
        self.assertEqual(data["owner"]["username"], "comm_owner")
        self.assertEqual(data["rules"], "Повага")
        self.assertFalse(data["is_member"])

        # Приватна для не-учасника — 404, не розкриває існування.
        status, _, _ = outsider.request(
            "GET", "/api/v1/communities/secret-club")
        self.assertEqual(status, 404)

        # Власник-неповнолітній через API не розкривається.
        status, _, body = outsider.request(
            "GET", "/api/v1/communities/teen-club")
        self.assertEqual(status, 200, body)
        self.assertIsNone(json.loads(body)["data"]["owner"])


if __name__ == "__main__":
    unittest.main()
