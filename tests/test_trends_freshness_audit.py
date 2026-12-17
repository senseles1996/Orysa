"""Аудит feed-auth №2: GET не перераховує тренди через новий допис.

Свіжість агрегатів — лише за часом (година, як і задумано в коментарі
коду): новий допис після агрегації НЕ робить її «несвіжою». Раніше умова
`computed_at > MAX(created_at дописів)` вимагала, щоб агрегати були
новіші за найновіший допис, тож майже кожен GET / чи /trending після
60-секундного кешу платив повним важким сканом із записом у БД.
Застарілі (> 1 год) агрегати перераховуються, як і раніше.
"""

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


class TrendsFreshnessAuditTest(unittest.TestCase):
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

    def setUp(self):
        social_app.SocialHandler._trends_cache.clear()
        with social_app.connect(self.db) as conn:
            conn.execute("DELETE FROM trend_aggregates")
            conn.commit()

    def _register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def _post(self, client, text):
        status, _, body = client.request(
            "POST", "/api/v1/posts", json_body={"body": text},
            headers={"X-CSRF-Token": client.csrf()})
        self.assertEqual(status, 201, body)

    def _aggregates(self):
        with social_app.connect(self.db) as conn:
            return {r["tag"]: r["computed_at"] for r in conn.execute(
                "SELECT tag, computed_at FROM trend_aggregates")}

    def test_new_post_does_not_force_recompute_on_get(self):
        author = self._register("fresh_author")
        self._post(author, "Перший #альфа")
        with social_app.connect(self.db) as conn:
            social_app.SocialHandler.refresh_trend_aggregates(conn)
        before = self._aggregates()
        self.assertIn("альфа", before)
        # Новий допис ПІСЛЯ агрегації: за старою умовою агрегати вже
        # «несвіжі», хоча годинний строк іще не минув.
        self._post(author, "Другий #бета")
        social_app.SocialHandler._trends_cache.clear()
        guest = Client(self.port)
        status, _, body = guest.request("GET", "/trending")
        self.assertEqual(status, 200, body)
        after = self._aggregates()
        # GET не мав нічого перераховувати: склад і computed_at ті самі,
        # нового тега в агрегатах ще немає (з'явиться за розкладом).
        self.assertEqual(after, before)
        self.assertNotIn("бета", after)

    def test_stale_aggregates_still_recompute_on_get(self):
        author = self._register("stale_author")
        self._post(author, "Пост #гама")
        with social_app.connect(self.db) as conn:
            social_app.SocialHandler.refresh_trend_aggregates(conn)
            conn.execute(
                "UPDATE trend_aggregates"
                " SET computed_at = '2020-01-01T00:00:00+00:00'")
            conn.commit()
        social_app.SocialHandler._trends_cache.clear()
        guest = Client(self.port)
        status, _, body = guest.request("GET", "/trending")
        self.assertEqual(status, 200, body)
        after = self._aggregates()
        self.assertIn("гама", after)
        self.assertNotEqual(after["гама"], "2020-01-01T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
