"""Аудит msg-calls №9: ліміт DM незнайомцям + антидубль сповіщень.

До правки писати можна було будь-кому без жодного спеціального ліміту
(лише загальні 120 write/хв), а кожне повідомлення створювало новий
рядок notifications і пуш. Тепер:
- незнайомець (отримувач жодного разу не відповідав, взаємної підписки
  немає) може надіслати щонайбільше STRANGER_DM_UNANSWERED_LIMIT
  повідомлень до першої відповіді; далі — 429;
- перша відповідь отримувача або взаємна підписка знімають ліміт;
- сповіщення про повідомлення не дублюється, доки попереднє від цього
  автора не прочитане.
"""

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


class DmStrangerLimitsAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "Str0ng!Pass#2026",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def user_id(self, username):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)).fetchone()[0]

    def message_notifications(self, username):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE user_id = ?"
                " AND kind = 'message'",
                (self.user_id(username),)).fetchone()[0]

    def test_stranger_capped_until_first_reply(self):
        spammer = self.register("dm_spammer")
        victim = self.register("dm_victim")
        limit = social_app.STRANGER_DM_UNANSWERED_LIMIT
        for i in range(limit):
            status, _, body = spammer.post_json(
                "/messages/dm_victim", {"body": f"Спам {i}"})
            self.assertEqual(status, 201, body)
        status, _, body = spammer.post_json(
            "/messages/dm_victim", {"body": "Ще одне"})
        self.assertEqual(status, 429, body)
        # Відповідь отримувача знімає ліміт повністю.
        status, _, body = victim.post_json(
            "/messages/dm_spammer", {"body": "Хто це?"})
        self.assertEqual(status, 201, body)
        for i in range(limit + 2):
            status, _, body = spammer.post_json(
                "/messages/dm_victim", {"body": f"Після відповіді {i}"})
            self.assertEqual(status, 201, body)

    def test_mutual_follow_removes_cap(self):
        sender = self.register("dm_friend_a")
        target = self.register("dm_friend_b")
        sender.post_json("/users/dm_friend_b/follow")
        target.post_json("/users/dm_friend_a/follow")
        for i in range(social_app.STRANGER_DM_UNANSWERED_LIMIT + 2):
            status, _, body = sender.post_json(
                "/messages/dm_friend_b", {"body": f"Привіт {i}"})
            self.assertEqual(status, 201, body)

    def test_message_notification_not_duplicated_while_unread(self):
        sender = self.register("dm_notif_sender")
        target = self.register("dm_notif_target")
        for i in range(2):
            status, _, body = sender.post_json(
                "/messages/dm_notif_target", {"body": f"Раз {i}"})
            self.assertEqual(status, 201, body)
        # Два повідомлення — одне непрочитане сповіщення, не два.
        self.assertEqual(self.message_notifications("dm_notif_target"), 1)
        # Після прочитання нове повідомлення знову сповіщає.
        target.request("GET", "/notifications")
        status, _, body = sender.post_json(
            "/messages/dm_notif_target", {"body": "Після прочитання"})
        self.assertEqual(status, 201, body)
        self.assertEqual(self.message_notifications("dm_notif_target"), 2)


if __name__ == "__main__":
    unittest.main()
