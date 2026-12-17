"""Аудит Muse (спільно з Codex): бан діє на живу сесію й API-токени;
CAS-статус у діях дзвінка (accept/decline/end не воскрешають дзвінок)."""

import json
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

PW = "secret-password-1"


class BanCallsAuditTest(unittest.TestCase):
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

    def _register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": PW, "date_of_birth": dob, "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def _sql(self, query, params=()):
        with sqlite3.connect(self.db) as conn:
            rows = conn.execute(query, params).fetchall()
            conn.commit()
            return rows

    def _ban(self, username):
        self._sql("UPDATE users SET banned_until = '2999-01-01T00:00:00'"
                  " WHERE username = ?", (username,))

    def test_ban_kills_live_session(self):
        client = self._register("ban_live")
        status, _, _ = client.request("GET", "/notifications")
        self.assertEqual(status, 200)
        self._ban("ban_live")
        status, _, body = client.request("GET", "/notifications")
        # Сесія мертва: сторінка приватна — редірект на вхід, не 200.
        self.assertNotEqual(status, 200, body[:200])
        rows = self._sql(
            "SELECT COUNT(*) FROM sessions s JOIN users u"
            " ON u.id = s.user_id WHERE u.username = 'ban_live'")
        self.assertEqual(rows[0][0], 0)

    def test_banned_gets_no_api_token(self):
        self._register("ban_token")
        status, _, body = Client(self.port).post_json(
            "/api/v1/auth/token",
            {"username": "ban_token", "password": PW, "scope": "read"})
        self.assertEqual(status, 201, body)
        self._ban("ban_token")
        status, _, body = Client(self.port).post_json(
            "/api/v1/auth/token",
            {"username": "ban_token", "password": PW, "scope": "read"})
        self.assertEqual(status, 403, body)

    def test_call_actions_are_cas(self):
        anna = self._register("cas_anna")
        boris = self._register("cas_boris")
        self.assertEqual(
            anna.post_json("/users/cas_boris/follow", {})[0], 200)
        self.assertEqual(
            boris.post_json("/users/cas_anna/follow", {})[0], 200)
        status, _, body = anna.post_json(
            "/calls", {"to": "cas_boris", "mode": "audio"})
        self.assertEqual(status, 201, body)
        call_id = json.loads(body)["id"]
        status, _, body = boris.post_json(f"/calls/{call_id}/decline", {})
        self.assertEqual(json.loads(body)["status"], "declined")
        # Завершений дзвінок не воскресає прийняттям чи повторним end.
        status, _, _ = boris.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 400)
        status, _, _ = anna.post_json(f"/calls/{call_id}/end", {})
        self.assertEqual(status, 400)
        rows = self._sql("SELECT status FROM calls WHERE id = ?",
                         (call_id,))
        self.assertEqual(rows[0][0], "declined")


if __name__ == "__main__":
    unittest.main()
