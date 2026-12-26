"""Центр довіри: публічна сторінка, малі числа не розкриваються."""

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


class TrustTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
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

    def test_trust_page_public(self):
        guest = Client(self.port)
        status, _, body = guest.request("GET", "/trust")
        self.assertEqual(status, 200)
        for marker in ("Центр довіри", "Модерація у цифрах",
                       "Як працює стрічка", "Безпека дітей",
                       "менше 10", "70%"):
            self.assertIn(marker, body)
        # Посилання у підвалі головної.
        status, _, home = guest.request("GET", "/?feed=all")
        self.assertIn('href="/trust"', home)


if __name__ == "__main__":
    unittest.main()
