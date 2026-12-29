"""Аудит feed-auth №11: post_views ніхто не чистив — таблиця росла
без меж. cleanup_expired тепер згортає рядки старші за 90 днів
у post_view_rollups і видаляє деталі; підсумки аналітики за весь
час (тотал, топ дописів, за видами медіа) рахують обидва джерела.
"""

import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

PW = "password-123"


class PostViewsCleanupAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.uploads = Path(cls.tmp.name) / "uploads"
        cls.uploads.mkdir()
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

    def _register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": PW, "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def _sql(self, query, params=()):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(query, params).fetchall()
            conn.commit()
            return rows

    def _uid(self, username):
        return self._sql("SELECT id FROM users WHERE username = ?",
                         (username,))[0][0]

    def _seed_views(self, suffix):
        """Автор, два глядачі, допис; 2 старі перегляди + 1 свіжий."""
        author = self._register(f"pv_author{suffix}")
        self._register(f"pv_fan{suffix}a")
        self._register(f"pv_fan{suffix}b")
        fan1 = self._uid(f"pv_fan{suffix}a")
        fan2 = self._uid(f"pv_fan{suffix}b")
        status, _, body = author.request("POST", "/posts", data={
            "csrf_token": author.csrf(), "body": f"допис {suffix}"})
        self.assertEqual(status, 303, body)
        post_id = self._sql(
            "SELECT id FROM posts WHERE author_id = ?",
            (self._uid(f"pv_author{suffix}"),))[0][0]
        today = datetime.now(timezone.utc).date().isoformat()
        self._sql(
            "INSERT INTO post_views (post_id, viewer_id, viewed_on)"
            " VALUES (?, ?, '2020-01-01'), (?, ?, '2020-06-15'),"
            " (?, ?, ?)",
            (post_id, fan1, post_id, fan2, post_id, fan1, today))
        return author, post_id

    def test_old_views_rolled_up_and_deleted(self):
        _, post_id = self._seed_views("one")
        counts = social_app.cleanup_expired(self.db_path,
                                            str(self.uploads))
        self.assertEqual(counts["post_views"], 2)
        left = self._sql(
            "SELECT COUNT(*) FROM post_views WHERE post_id = ?",
            (post_id,))[0][0]
        self.assertEqual(left, 1)  # лишився тільки свіжий перегляд
        rolled = self._sql(
            "SELECT views FROM post_view_rollups WHERE post_id = ?",
            (post_id,))
        self.assertEqual(rolled[0][0], 2)

    def test_cleanup_idempotent_no_double_count(self):
        _, post_id = self._seed_views("two")
        social_app.cleanup_expired(self.db_path, str(self.uploads))
        counts = social_app.cleanup_expired(self.db_path,
                                            str(self.uploads))
        self.assertEqual(counts["post_views"], 0)
        rolled = self._sql(
            "SELECT views FROM post_view_rollups WHERE post_id = ?",
            (post_id,))
        self.assertEqual(rolled[0][0], 2)

    def test_analytics_totals_survive_rollup(self):
        author, post_id = self._seed_views("three")
        social_app.cleanup_expired(self.db_path, str(self.uploads))
        status, _, body = author.request("GET", "/analytics")
        self.assertEqual(status, 200)
        # 2 згорнуті + 1 свіжий = 3 перегляди за весь час
        self.assertIn("Перегляди: <strong>3</strong>", body)
        self.assertIn("допис three", body)  # топ дописів бачить rollup


if __name__ == "__main__":
    unittest.main()
