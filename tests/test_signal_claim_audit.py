"""Аудит msg-calls P1-6/P1-8: атомарний claim WebRTC-сигналів.

Паралельні полінги одного акаунта (дві вкладки/пристрої) не мають
отримувати той самий сигнал двічі, а недоставлені сигнали не мають
жити в БД вічно.
"""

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
from test_app import Client  # noqa: E402


class SignalClaimTest(unittest.TestCase):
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
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_concurrent_polls_never_duplicate_signals(self):
        anna = self.register("sig_anna")
        boris = self.register("sig_boris")
        self.assertEqual(
            anna.post_json("/users/sig_boris/follow", {})[0], 200)
        self.assertEqual(
            boris.post_json("/users/sig_anna/follow", {})[0], 200)
        status, _, body = anna.post_json(
            "/calls", {"to": "sig_boris", "mode": "audio"})
        self.assertEqual(status, 201, body)
        call_id = json.loads(body)["id"]
        status, _, body = boris.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(json.loads(body)["status"], "accepted")

        sent_ids = []
        for i in range(6):
            status, _, body = anna.post_json(
                f"/calls/{call_id}/signal",
                {"kind": "ice", "payload": {"candidate": f"c{i}"}})
            self.assertEqual(status, 201, body)
            sent_ids.append(json.loads(body)["id"])

        # Дві «вкладки» одного акаунта поллять одночасно.
        tab2 = Client(self.port)
        tab2.cookies = dict(boris.cookies)
        barrier = threading.Barrier(8)
        got, errors = [], []

        def poll(client):
            try:
                barrier.wait(timeout=10)
                status, _, body = client.request("GET", "/calls/signal")
                assert status == 200, body
                got.extend(s["id"] for s in json.loads(body)["signals"])
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=poll, args=(c,))
                   for c in (boris, tab2) * 4]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertEqual(errors, [])
        # Кожен сигнал доставлений рівно один раз на всі вкладки.
        self.assertEqual(sorted(got), sorted(sent_ids))
        # Повторний полінг — порожній.
        status, _, body = boris.request("GET", "/calls/signal")
        self.assertEqual(json.loads(body)["signals"], [])

    def test_cleanup_drops_stale_undelivered_signals(self):
        self.register("sig_cleanup_a")
        self.register("sig_cleanup_b")
        old = (datetime.now(timezone.utc)
               - timedelta(days=2)).isoformat(timespec="seconds")
        fresh = social_app.now_iso()
        with social_app.connect(self.db_path) as conn:
            ids = {r["username"]: r["id"] for r in conn.execute(
                "SELECT id, username FROM users"
                " WHERE username IN ('sig_cleanup_a', 'sig_cleanup_b')")}
            with conn:
                conn.execute(
                    "INSERT INTO webrtc_signals (sender_id, recipient_id,"
                    " kind, payload, created_at) VALUES (?, ?, 'ice',"
                    " '{}', ?)",
                    (ids["sig_cleanup_a"], ids["sig_cleanup_b"], old))
                conn.execute(
                    "INSERT INTO webrtc_signals (sender_id, recipient_id,"
                    " kind, payload, created_at) VALUES (?, ?, 'ice',"
                    " '{}', ?)",
                    (ids["sig_cleanup_a"], ids["sig_cleanup_b"], fresh))
        counts = social_app.cleanup_expired(
            self.db_path, str(Path(self.tmp.name) / "uploads"))
        self.assertGreaterEqual(counts["signals"], 1)
        with sqlite3.connect(self.db_path) as conn:
            remaining = conn.execute(
                "SELECT created_at FROM webrtc_signals"
                " WHERE delivered_at IS NULL").fetchall()
        # Старий недоставлений стерто, свіжий лишився.
        self.assertEqual([r[0] for r in remaining], [fresh])


if __name__ == "__main__":
    unittest.main()
