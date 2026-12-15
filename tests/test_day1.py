"""Контент першого дня №63: підказки й челенджі тижня."""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
import catalogs  # noqa: E402
from test_app import Client  # noqa: E402


class Day1Test(unittest.TestCase):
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

    def test_catalog_shape(self):
        self.assertEqual(len(catalogs.DAY1_IDEAS), 50)
        self.assertTrue(all(uk and en for uk, en in catalogs.DAY1_IDEAS))
        self.assertEqual([c["day"] for c in catalogs.WEEK_CHALLENGES],
                         list(range(1, 8)))

    def test_hints_and_week_visible(self):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "day1_user", "display_name": "Day One",
                  "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = client.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Ідея дня", body)
        status, _, body = client.request("GET", "/missions")
        self.assertEqual(status, 200)
        self.assertIn("Перший тиждень", body)
        self.assertIn("прогрес не згорає", body)


if __name__ == "__main__":
    unittest.main()
