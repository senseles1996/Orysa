"""Аудит feed-auth №10: GET /notifications позначав прочитаними всі
непрочитані сповіщення користувача одним безумовним UPDATE — включно з
тими, що надійшли під час самого запиту (користувач їх не бачив) і тими,
що не потрапили у видачу (ліміт 100, фільтр блокувань).

Виправлення: read_at ставиться лише сповіщенням, які реально віддали
користувачу в цій видачі (за їхніми id).
"""
import os
import sqlite3
import sys
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class NotificationsReadAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = __import__("tempfile").TemporaryDirectory()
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def _user_id(self, username):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)).fetchone()[0]
        finally:
            conn.close()

    def _insert_notification(self, user_id, actor_id, kind="like"):
        conn = sqlite3.connect(self.db_path)
        try:
            cur = conn.execute(
                "INSERT INTO notifications (user_id, actor_id, kind,"
                " created_at) VALUES (?, ?, ?, '2026-12-15T00:00:00+00:00')",
                (user_id, actor_id, kind))
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def _unread_ids(self, user_id):
        conn = sqlite3.connect(self.db_path)
        try:
            return [row[0] for row in conn.execute(
                "SELECT id FROM notifications"
                " WHERE user_id = ? AND read_at IS NULL ORDER BY id",
                (user_id,))]
        finally:
            conn.close()

    def test_shown_notifications_are_marked_read(self):
        author = self.register("nr_author")
        fan = self.register("nr_fan")
        fan.post_json("/users/nr_author/follow")
        author_id = self._user_id("nr_author")
        self.assertEqual(len(self._unread_ids(author_id)), 1)
        status, _, _ = author.request("GET", "/notifications")
        self.assertEqual(status, 200)
        self.assertEqual(self._unread_ids(author_id), [])

    def test_notifications_beyond_page_limit_stay_unread(self):
        author = self.register("nr_paged")
        actor = self.register("nr_actor")
        author_id = self._user_id("nr_paged")
        actor_id = self._user_id("nr_actor")
        ids = [self._insert_notification(author_id, actor_id)
               for _ in range(105)]
        status, _, _ = author.request("GET", "/notifications")
        self.assertEqual(status, 200)
        # Видача обмежена 100 найновішими; 5 найстаріших користувач не
        # бачив — вони мають лишитися непрочитаними (старий код гасив усі).
        self.assertEqual(self._unread_ids(author_id), ids[:5])

    def test_blocked_actor_notification_stays_unread(self):
        author = self.register("nr_blocker")
        blocked = self.register("nr_blocked")
        friend = self.register("nr_friend")
        author_id = self._user_id("nr_blocker")
        blocked_id = self._user_id("nr_blocked")
        friend_id = self._user_id("nr_friend")
        hidden_id = self._insert_notification(author_id, blocked_id)
        shown_id = self._insert_notification(author_id, friend_id)
        # Блокуємо актора напряму в БД: його сповіщення фільтрується з
        # видачі сторінки, тож користувач його не бачить.
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT INTO blocks (blocker_id, blocked_id, created_at)"
                " VALUES (?, ?, '2026-12-15T00:00:00+00:00')",
                (author_id, blocked_id))
            conn.commit()
        finally:
            conn.close()
        status, _, _ = author.request("GET", "/notifications")
        self.assertEqual(status, 200)
        unread = self._unread_ids(author_id)
        self.assertIn(hidden_id, unread)
        self.assertNotIn(shown_id, unread)


if __name__ == "__main__":
    unittest.main()
