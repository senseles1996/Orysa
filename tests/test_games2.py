"""Ігри етап 2: квіз дня раз на день, танець-повтор із серверним рахунком."""

import hashlib
import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class Games2Test(unittest.TestCase):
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

    def test_quiz_and_dance(self):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "games_user", "display_name": "Гравець",
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = client.request("GET", "/games")
        self.assertIn("Квіз дня", body)
        self.assertIn("Танець-повтор", body)

        # Правильна відповідь визначається тим самим банком питань.
        handler = social_app.SocialHandler
        day = datetime.now(timezone.utc).date()
        _q, _opts, correct = handler.QUIZ_BANK[
            day.toordinal() % len(handler.QUIZ_BANK)]
        for _ in range(2):  # другий раз — без повторної нагороди
            status, _, _ = client.request(
                "POST", "/games/quiz",
                data={"csrf_token": client.csrf(),
                      "answer": str(correct)})
            self.assertEqual(status, 303)
        _, _, body = client.request("GET", "/games")
        self.assertIn("Правильно", body)

        seed = int(hashlib.sha256(
            f"dance:{day.isoformat()}".encode()).hexdigest(), 16)
        sequence = "".join(str((seed >> (i * 2)) % 4) for i in range(8))
        status, _, body = client.request(
            "POST", "/games/dance",
            json_body={"moves": sequence},
            headers={"X-CSRF-Token": client.csrf()})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["score"], 8)
