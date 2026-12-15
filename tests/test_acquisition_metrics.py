"""CAC/D7/LTV №71: джерело реєстрації, витрати, пороги реклами."""

import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
import pricing  # noqa: E402
from test_app import Client  # noqa: E402


class AcquisitionMetricsTest(unittest.TestCase):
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

    def register(self, username, source=None, dob="1990-01-01"):
        client = Client(self.port)
        data = {"username": username, "display_name": username,
                "password": "secret123", "date_of_birth": dob,
                "rules_accepted": "1"}
        if source:
            data["acquisition_source"] = source
        status, _, body = client.request("POST", "/register", data=data)
        self.assertEqual(status, 303, body)
        return client

    def db(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return conn.execute(sql, params).fetchall()

    def test_source_normalization_and_decision_thresholds(self):
        self.assertEqual(
            pricing.normalize_acquisition_source("tiktok_ua"),
            "paid_social_ua_pl")
        self.assertEqual(
            pricing.normalize_acquisition_source("utm-campaign-secret"),
            "unknown")
        self.assertIn("стоп", pricing.acquisition_decision(0.5, 10, 20))
        self.assertIn("стоп", pricing.acquisition_decision(2.0, 25, 20))
        self.assertIn("масштаб", pricing.acquisition_decision(1.0, 25, 20))

    def test_cac_d7_ltv_dashboard(self):
        admin = self.register("cac_admin")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE users SET is_admin = 1 WHERE username = 'cac_admin'")
        paid = [self.register(f"cac_paid_{i}", "tiktok_ua")
                for i in range(5)]
        teen_dob = (datetime.now(timezone.utc)
                    - timedelta(days=365 * 15)).strftime("%Y-%m-%d")
        self.register("cac_teen", "tiktok_ua", teen_dob)
        rows = self.db(
            "SELECT username, acquisition_source FROM users"
            " WHERE username LIKE 'cac_%' ORDER BY username")
        sources = {r["username"]: r["acquisition_source"] for r in rows}
        self.assertEqual(sources["cac_paid_0"], "paid_social_ua_pl")
        # Джерело неповнолітнього не зберігається.
        self.assertEqual(sources["cac_teen"], "unknown")

        # Зріла когорта: реєстрації 8 днів тому, один активний саме на D7.
        # +12 год запасу: когорта зріла незалежно від секунди запуску.
        created = (datetime.now(timezone.utc)
                   - timedelta(days=8, hours=12))
        active_at = created + timedelta(days=7, hours=2)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE users SET created_at = ?"
                " WHERE username LIKE 'cac_paid_%'",
                (created.isoformat(timespec="seconds"),))
            user_id = conn.execute(
                "SELECT id FROM users WHERE username = 'cac_paid_0'"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO analytics_events"
                " (user_id, event, props_json, dedupe_key, created_at)"
                " VALUES (?, 'meaningful_action', '{}', 'cac-d7', ?)",
                (user_id, active_at.isoformat(timespec="seconds")))

        # Витрати пише лише оператор; $5 / 5 реєстрацій = CAC $1.00.
        today = datetime.now(timezone.utc).date().isoformat()
        status, _, _ = paid[0].post_json("/owner/marketing-spend", {
            "channel": "paid_social_ua_pl", "amount_usd": 5,
            "period_start": today, "period_end": today})
        self.assertEqual(status, 403)
        status, _, body = admin.post_json("/owner/marketing-spend", {
            "channel": "paid_social_ua_pl", "amount_usd": 5,
            "period_start": today, "period_end": today,
            "note": "тест каналу"})
        self.assertEqual(status, 201, body)
        self.assertEqual(json.loads(body)["amount_cents"], 500)

        status, _, body = admin.request("GET", "/owner/metrics")
        self.assertEqual(status, 200, body)
        self.assertIn("CAC / D7 / LTV", body)
        self.assertIn("$1.00", body)
        self.assertIn("20.0%", body)
        self.assertIn("1.60×", body)
        self.assertIn("масштаб хвилями", body)
        self.assertIn("Платна реклама UA/PL", body)

        # Форма реєстрації переносить лише нормалізований канал.
        status, _, body = Client(self.port).request(
            "GET", "/register?utm_source=tiktok_ua&utm_campaign=secret")
        self.assertEqual(status, 200)
        self.assertIn('value="paid_social_ua_pl"', body)
        self.assertNotIn("secret", body)


if __name__ == "__main__":
    unittest.main()
