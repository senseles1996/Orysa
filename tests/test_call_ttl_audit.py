"""Аудит msg-calls №2: TTL дзвінка — accept не воскрешає старий
ringing, а «зомбі»-accepted (без end) не тримає лінію вічно."""

import json
import os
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


class CallTtlAuditTest(unittest.TestCase):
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

    def pair(self, a_name, b_name):
        a = self.register(a_name)
        b = self.register(b_name)
        self.assertEqual(a.post_json(f"/users/{b_name}/follow", {})[0], 200)
        self.assertEqual(b.post_json(f"/users/{a_name}/follow", {})[0], 200)
        return a, b

    def start(self, caller, callee_name):
        status, _, body = caller.post_json(
            "/calls", {"to": callee_name, "mode": "audio"})
        self.assertEqual(status, 201, body)
        return json.loads(body)["id"]

    def backdate(self, call_id, **fields):
        past = (datetime.now(timezone.utc)
                - timedelta(**fields)).isoformat(timespec="seconds")
        with social_app.connect(self.db_path) as conn:
            with conn:
                for column in ("created_at", "answered_at"):
                    conn.execute(
                        f"UPDATE calls SET {column} = ? WHERE id = ?",
                        (past, call_id))

    def status_of(self, client, call_id):
        status, _, body = client.request("GET", f"/calls/{call_id}")
        self.assertEqual(status, 200, body)
        return json.loads(body)["status"]

    def test_accept_after_ring_ttl_becomes_missed(self):
        anna, boris = self.pair("ttl_anna", "ttl_boris")
        call_id = self.start(anna, "ttl_boris")
        # Дзвінок «висить» без відповіді довше за TTL і ніхто не поллить.
        self.backdate(call_id, seconds=120)
        status, _, _ = boris.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 400)
        self.assertEqual(self.status_of(anna, call_id), "missed")

    def test_zombie_accepted_frees_line_on_next_call(self):
        cara, dan = self.pair("ttl_cara", "ttl_dan")
        call_id = self.start(cara, "ttl_dan")
        status, _, _ = dan.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 200)
        # Обидва «закрили вкладки» без end: answered_at старший за TTL.
        self.backdate(call_id, hours=5)
        new_id = self.start(cara, "ttl_dan")
        self.assertNotEqual(new_id, call_id)
        self.assertEqual(self.status_of(cara, call_id), "ended")

    def test_signal_to_expired_accepted_rejected(self):
        elia, fred = self.pair("ttl_elia", "ttl_fred")
        call_id = self.start(elia, "ttl_fred")
        status, _, _ = fred.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 200)
        self.backdate(call_id, hours=5)
        status, _, _ = elia.post_json(
            f"/calls/{call_id}/signal",
            {"kind": "offer", "payload": {"sdp": "x"}})
        self.assertEqual(status, 400)
        self.assertEqual(self.status_of(elia, call_id), "ended")

    def test_fresh_accepted_still_busy_and_signals(self):
        gina, hugo = self.pair("ttl_gina", "ttl_hugo")
        call_id = self.start(gina, "ttl_hugo")
        status, _, _ = hugo.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 200)
        # Прийнятий годину тому (< TTL 4 год) — живий: лінія зайнята,
        # сигнали проходять.
        self.backdate(call_id, hours=1)
        status, _, _ = gina.post_json(
            "/calls", {"to": "ttl_hugo", "mode": "audio"})
        self.assertEqual(status, 409)
        status, _, _ = gina.post_json(
            f"/calls/{call_id}/signal",
            {"kind": "offer", "payload": {"sdp": "x"}})
        self.assertEqual(status, 201)
        status, _, body = hugo.post_json(f"/calls/{call_id}/end", {})
        self.assertEqual(json.loads(body)["status"], "ended")

    def test_cleanup_expired_closes_zombie_calls(self):
        ivan, jana = self.pair("ttl_ivan", "ttl_jana")
        call_id = self.start(ivan, "ttl_jana")
        status, _, _ = jana.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 200)
        self.backdate(call_id, hours=5)
        counts = social_app.cleanup_expired(
            self.db_path, str(Path(self.tmp.name) / "uploads"))
        self.assertGreaterEqual(counts["calls"], 1)
        self.assertEqual(self.status_of(ivan, call_id), "ended")


if __name__ == "__main__":
    unittest.main()
