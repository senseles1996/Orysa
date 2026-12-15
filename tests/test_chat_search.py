"""Пошук у розмові й діалогах, рання історія, WAL один раз."""
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class ChatSearchTest(unittest.TestCase):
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_search_and_history(self):
        anna = self.register("searchanna")
        self.register("searchboris")
        conn = sqlite3.connect(self.db_path)
        a_id = conn.execute(
            "SELECT id FROM users WHERE username='searchanna'"
        ).fetchone()[0]
        b_id = conn.execute(
            "SELECT id FROM users WHERE username='searchboris'"
        ).fetchone()[0]
        for i in range(105):
            conn.execute(
                "INSERT INTO messages (sender_id, recipient_id, body,"
                " created_at) VALUES (?, ?, ?,"
                " '2026-12-14T00:00:00+00:00')",
                (b_id, a_id, f"повідомлення номер {i}"))
        conn.execute(
            "INSERT INTO messages (sender_id, recipient_id, body,"
            " created_at) VALUES (?, ?, 'секретний світанок 100%',"
            " '2026-12-14T00:00:00+00:00')", (a_id, b_id))
        conn.commit()
        conn.close()

        status, _, body = anna.request("GET", "/messages/searchboris")
        self.assertEqual(status, 200)
        self.assertIn("Раніші повідомлення", body)
        self.assertNotIn("повідомлення номер 0<", body)

        q = urllib.parse.quote("СВІТАНОК")
        status, _, body = anna.request(
            "GET", f"/messages/searchboris?q={q}")
        self.assertEqual(status, 200)
        self.assertIn("Знайдено повідомлень: 1", body)
        self.assertIn("секретний світанок", body)
        self.assertNotIn("повідомлення номер 50", body)

        # % у запиті — літерал, не вайлдкард.
        q = urllib.parse.quote("100%")
        status, _, body = anna.request(
            "GET", f"/messages/searchboris?q={q}")
        self.assertIn("Знайдено повідомлень: 1", body)

        status, _, body = anna.request("GET", "/messages?q=boris")
        self.assertEqual(status, 200)
        self.assertIn("searchboris", body)
        status, _, body = anna.request("GET", "/messages?q=zzzqqq")
        self.assertNotIn("searchboris", body)

    def test_wal_once(self):
        conn = social_app.connect(self.db_path)
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        conn.close()
        self.assertEqual(mode.lower(), "wal")
        self.assertIn(self.db_path, social_app._wal_ready)


if __name__ == "__main__":
    unittest.main()

class ChatDayUnreadTest(ChatSearchTest):
    def test_day_unread_grouped(self):
        anna = self.register("dayanna")
        boris = self.register("dayboris")
        boris.post_json("/messages/dayanna", {"body": "перше"})
        boris.post_json("/messages/dayanna", {"body": "друге"})
        status, _, body = anna.request("GET", "/messages/dayboris")
        self.assertEqual(status, 200)
        self.assertIn("chat-day", body)
        self.assertIn("unread-divider", body)
        self.assertIn("bubble-row grouped", body)
