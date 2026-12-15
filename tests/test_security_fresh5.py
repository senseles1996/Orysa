"""sec-fresh4 інтеграція: перехід вікової смуги, приватність груп
неповнолітніх, гейт мітапів, оракули за id, блок = повний розрив."""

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


class SecurityFresh5Test(unittest.TestCase):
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

    def _uid(self, username):
        with sqlite3.connect(self.db) as conn:
            return conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)).fetchone()[0]

    def _sql(self, query, params=()):
        with sqlite3.connect(self.db) as conn:
            return conn.execute(query, params).fetchall()

    def _follow(self, client, username):
        status, _, body = client.request(
            "POST", f"/users/{username}/follow",
            data={"csrf_token": client.csrf()})
        self.assertIn(status, (200, 303), body)

    def test_age_up_severs_minor_ties(self):
        teen_a = self._register("fresh5a", dob="2009-06-01")  # 16-17
        teen_b = self._register("fresh5b", dob="2009-06-01")
        self._follow(teen_a, "fresh5b")
        self._follow(teen_b, "fresh5a")
        a_id, b_id = self._uid("fresh5a"), self._uid("fresh5b")
        with sqlite3.connect(self.db) as conn:
            conn.execute(
                "INSERT INTO close_friends (owner_id, friend_id, created_at)"
                " VALUES (?, ?, '2026-01-01'), (?, ?, '2026-01-01')",
                (a_id, b_id, b_id, a_id))
            conn.execute(
                "INSERT INTO chat_groups (title, owner_id, created_at)"
                " VALUES ('чат', ?, '2026-01-01')", (a_id,))
            chat_id = conn.execute(
                "SELECT id FROM chat_groups").fetchone()[0]
            conn.executemany(
                "INSERT INTO chat_group_members (chat_id, user_id, joined_at)"
                " VALUES (?, ?, '2026-01-01')",
                [(chat_id, a_id), (chat_id, b_id)])
        status, _, body = teen_a.request("POST", "/settings/age", data={
            "password": PW, "date_of_birth": "1990-01-01",
            "csrf_token": teen_a.csrf()})
        self.assertIn(status, (200, 303), body)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM follows WHERE follower_id IN (?, ?)"
            " OR following_id IN (?, ?)", (a_id, b_id, a_id, b_id))[0][0], 0)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM close_friends WHERE owner_id IN (?, ?)",
            (a_id, b_id))[0][0], 0)
        # Дорослий виходить із групового чату з неповнолітнім.
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM chat_group_members WHERE user_id = ?",
            (a_id,))[0][0], 0)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM chat_group_members WHERE user_id = ?",
            (b_id,))[0][0], 1)

    def test_minor_group_cannot_go_public(self):
        teen = self._register("fresh5c", dob="2009-06-01")
        status, _, body = teen.request("POST", "/groups", data={
            "name": "Таємний клуб", "slug": "fresh5club",
            "csrf_token": teen.csrf()})
        self.assertIn(status, (200, 303), body)
        status, _, body = teen.request(
            "POST", "/groups/fresh5club/settings",
            data={"privacy": "public", "csrf_token": teen.csrf()})
        self.assertEqual(status, 403, body)
        self.assertEqual(self._sql(
            "SELECT privacy FROM groups WHERE slug = 'fresh5club'"
        )[0][0], "private")

    def test_minor_cannot_rsvp_meetup(self):
        adult = self._register("fresh5d")
        status, _, body = adult.request("POST", "/groups", data={
            "name": "Дорослі", "slug": "fresh5adults",
            "csrf_token": adult.csrf()})
        self.assertIn(status, (200, 303), body)
        gid = self._sql(
            "SELECT id FROM groups WHERE slug = 'fresh5adults'")[0][0]
        teen = self._register("fresh5t", dob="2009-06-01")
        teen_id = self._uid("fresh5t")
        with sqlite3.connect(self.db) as conn:
            # Legacy-учасник: неповнолітній уже в дорослій групі.
            conn.execute(
                "INSERT OR IGNORE INTO group_members"
                " (group_id, user_id, role, joined_at)"
                " VALUES (?, ?, 'member', '2026-01-01')", (gid, teen_id))
            conn.execute(
                "INSERT INTO group_events (group_id, created_by, kind,"
                " title, starts_at, created_at) VALUES (?, ?, 'meetup',"
                " 'Зустріч', '2030-01-01T10:00:00+00:00', '2026-01-01')",
                (gid, self._uid("fresh5d")))
            event_id = conn.execute(
                "SELECT id FROM group_events").fetchone()[0]
        status, _, body = teen.request(
            "POST", f"/events/{event_id}/rsvp",
            data={"csrf_token": teen.csrf()})
        self.assertEqual(status, 403, body)

    def test_completion_and_show_less_need_visibility(self):
        author = self._register("fresh5e")
        status, _, body = author.request("POST", "/posts", data={
            "body": "приватне", "audience": "close",
            "csrf_token": author.csrf()})
        self.assertIn(status, (200, 303), body)
        post_id = self._sql("SELECT MAX(id) FROM posts")[0][0]
        stranger = self._register("fresh5f")
        status, _, _ = stranger.post_json(
            f"/posts/{post_id}/completion", {"fraction": 0.9})
        self.assertEqual(status, 404)
        status, _, _ = stranger.request(
            "POST", f"/posts/{post_id}/show-less",
            data={"csrf_token": stranger.csrf()})
        self.assertEqual(status, 404)

    def test_block_severs_close_friends_and_requests(self):
        one = self._register("fresh5g")
        two = self._register("fresh5h")
        g_id, h_id = self._uid("fresh5g"), self._uid("fresh5h")
        with sqlite3.connect(self.db) as conn:
            conn.execute(
                "INSERT INTO close_friends (owner_id, friend_id, created_at)"
                " VALUES (?, ?, '2026-01-01'), (?, ?, '2026-01-01')",
                (g_id, h_id, h_id, g_id))
            conn.execute(
                "INSERT INTO follow_requests (requester_id, target_id,"
                " created_at) VALUES (?, ?, '2026-01-01')", (g_id, h_id))
        status, _, body = one.request(
            "POST", "/users/fresh5h/block", data={"csrf_token": one.csrf()})
        self.assertIn(status, (200, 303), body)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM close_friends WHERE owner_id IN (?, ?)",
            (g_id, h_id))[0][0], 0)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM follow_requests")[0][0], 0)
        # Розблокування не повертає close-доступ.
        status, _, body = one.request(
            "POST", "/users/fresh5h/block", data={"csrf_token": one.csrf()})
        self.assertIn(status, (200, 303), body)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM close_friends WHERE owner_id IN (?, ?)",
            (g_id, h_id))[0][0], 0)


if __name__ == "__main__":
    unittest.main()
