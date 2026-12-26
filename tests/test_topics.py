"""Теми трендів з аліасами мовами: одна сторінка, тренд і підписка."""
import os
import sys
import tempfile
import threading
import unittest
from urllib.parse import quote
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class TopicsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_alias_resolution(self):
        self.assertEqual(social_app.canonical_tag("#Dawn"), "світанок")
        self.assertEqual(social_app.canonical_tag("amanecer"), "світанок")
        self.assertEqual(social_app.canonical_tag("звичайний"), "звичайний")
        self.assertIn("dawn", social_app.topic_tags("світанок"))
        self.assertEqual(social_app.topic_tags("звичайний"), ("звичайний",))
        # Жоден аліас не належить двом темам.
        seen = {}
        for canonical, aliases in social_app.TOPIC_ALIASES.items():
            for alias in aliases:
                self.assertNotIn(alias, seen, alias)
                seen[alias] = canonical

    def test_topic_page_merges_languages_and_follow(self):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "topic_user", "display_name": "Topic",
                  "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        for text in ("Ранок #світанок", "Morning #dawn"):
            status, _, body = client.post_json("/posts", {"body": text})
            self.assertIn(status, (200, 201, 303), body)
        status, _, body = client.request("GET", "/tags/dawn")
        self.assertEqual(status, 200)
        self.assertIn("#світанок", body)
        self.assertIn("Ранок", body)
        self.assertIn("Morning", body)
        self.assertIn("Тема всіма мовами:", body)
        # Підписка через аліас — підписка на канонічну тему.
        status, _, body = client.request(
            "POST", "/tags/dawn/follow",
            data={"csrf_token": client.csrf()})
        self.assertIn(status, (200, 201, 303), body)
        status, _, body = client.request("GET", "/tags/" + quote("світанок"))
        self.assertIn("Відписатися від теми", body)
        self.assertIn("1 підписників теми", body)


    def test_trend_aggregates_offline(self):
        import sqlite3
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "trend_user", "display_name": "Trend",
                  "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        for text in ("Один #dawn", "Два #світанок", "Три #звичайний"):
            client.post_json("/posts", {"body": text})
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        count = social_app.SocialHandler.refresh_trend_aggregates(conn)
        self.assertGreaterEqual(count, 2)
        rows = {r["tag"]: dict(r) for r in conn.execute(
            "SELECT * FROM trend_aggregates")}
        conn.close()
        # Аліаси злилися в канонічну тему, uses підсумувалися.
        self.assertIn("світанок", rows)
        self.assertGreaterEqual(rows["світанок"]["uses"], 2)
        self.assertNotIn("dawn", rows)
        # Сторінка трендів читає агрегати.
        status, _, body = client.request("GET", "/trending")
        self.assertEqual(status, 200)
        self.assertIn("#світанок", body)

    def test_old_or_own_save_does_not_lift_a_topic(self):
        import sqlite3
        quiet = Client(self.port)
        lively_a = Client(self.port)
        lively_b = Client(self.port)
        for client, name in ((quiet, "trend_quiet"), (lively_a, "trend_live_a"),
                             (lively_b, "trend_live_b")):
            status, _, body = client.request(
                "POST", "/register",
                data={"username": name, "display_name": name,
                      "password": "password-123", "date_of_birth": "1990-01-01",
                      "rules_accepted": "1"})
            self.assertEqual(status, 303, body)
        quiet.post_json("/posts", {"body": "Тихий запис #тиха"})
        lively_a.post_json("/posts", {"body": "Жива тема #жива"})
        lively_b.post_json("/posts", {"body": "Ще жива #жива"})
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        post_id, author_id = conn.execute(
            "SELECT id, author_id FROM posts WHERE body LIKE '%#тиха'").fetchone()
        other_id = conn.execute(
            "SELECT id FROM users WHERE username = 'trend_live_a'").fetchone()[0]
        conn.execute(
            "INSERT INTO bookmarks (user_id, post_id, created_at) VALUES (?, ?, ?)",
            (other_id, post_id, "2020-01-01T00:00:00+00:00"))
        conn.execute(
            "INSERT INTO bookmarks (user_id, post_id, created_at) VALUES (?, ?, ?)",
            (author_id, post_id, "2026-12-25T00:00:00+00:00"))
        conn.commit()
        social_app.SocialHandler.refresh_trend_aggregates(conn)
        rows = {r["tag"]: dict(r) for r in conn.execute(
            "SELECT tag, people, savers, score FROM trend_aggregates")}
        conn.close()
        self.assertEqual(rows["тиха"]["savers"], 0)
        self.assertGreaterEqual(rows["жива"]["people"], 2)
        self.assertGreater(rows["жива"]["score"], rows["тиха"]["score"])

    def test_hidden_posts_do_not_crowd_out_a_public_topic(self):
        import sqlite3
        author = Client(self.port)
        status, _, body = author.request(
            "POST", "/register",
            data={"username": "topic_public", "display_name": "Публічний",
                  "password": "password-123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        author.post_json("/posts", {"body": "Публічне місце #місце"})
        conn = sqlite3.connect(self.db_path)
        user_id = conn.execute(
            "SELECT id FROM users WHERE username = 'topic_public'").fetchone()[0]
        stamp = "2026-12-25T00:00:00+00:00"
        for index in range(50):
            post_id = conn.execute(
                "INSERT INTO posts (author_id, body, audience, created_at)"
                " VALUES (?, ?, 'close', ?)",
                (user_id, f"Приховане місце {index}", stamp)).lastrowid
            conn.execute(
                "INSERT INTO post_tags (post_id, tag) VALUES (?, 'місце')",
                (post_id,))
        conn.commit()
        conn.close()
        status, _, body = Client(self.port).request(
            "GET", "/tags/" + quote("місце"))
        self.assertEqual(status, 200)
        self.assertIn("Публічне місце", body)
        self.assertNotIn("Приховане місце", body)


    def test_related_topics_cooccurrence(self):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "related_user", "display_name": "Related",
                  "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        for text in ("Образ на світанку #світанок #образ",
                     "Look at dawn #dawn #look",
                     "Танець #танець"):
            client.post_json("/posts", {"body": text})
        status, _, body = client.request(
            "GET", "/tags/" + quote("світанок"))
        self.assertEqual(status, 200)
        self.assertIn("Споріднені теми:", body)
        # #образ і #look — одна канонічна споріднена тема, один чіп.
        self.assertEqual(
            body.count('class="chip" href="/tags/' + quote("образ") + '"'),
            1)
        # Тема без співзустрічань не тягне чужі теги.
        status, _, body = client.request(
            "GET", "/tags/" + quote("танець"))
        self.assertEqual(status, 200)
        self.assertNotIn("Споріднені теми:", body)


if __name__ == "__main__":
    unittest.main()
