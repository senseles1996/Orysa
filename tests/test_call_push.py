"""Push про вхідний дзвінок: черга на сервері, заголовки відправника, service worker."""
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import app as social_app  # noqa: E402
import send_push  # noqa: E402
from test_app import Client  # noqa: E402


class CallPushTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, name):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "secret123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def outbox(self, username):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute(
                "SELECT o.kind FROM push_outbox o JOIN users u ON u.id = o.user_id"
                " WHERE u.username = ?", (username,)).fetchall()
        finally:
            conn.close()

    def test_call_enqueues_push_only_for_subscribed_callee(self):
        anna, boris, clara = (self.register(n) for n in ("cp_anna", "cp_boris", "cp_clara"))
        for me, other, other_name in ((anna, boris, "cp_boris"), (anna, clara, "cp_clara")):
            self.assertEqual(me.post_json(f"/users/{other_name}/follow", {})[0], 200)
            self.assertEqual(other.post_json("/users/cp_anna/follow", {})[0], 200)
        # Boris підписаний на push, Clara — ні.
        status, _, body = boris.post_json("/push/subscribe", {
            "endpoint": "https://push.example.com/sub/boris",
            "keys": {"p256dh": "BPublicKey", "auth": "authsecret"}})
        self.assertEqual(status, 201, body)
        status, _, body = anna.post_json("/calls", {"to": "cp_clara", "mode": "audio"})
        self.assertEqual(status, 201, body)
        self.assertEqual(self.outbox("cp_clara"), [])
        # Лінія Анни вільна лише після завершення першого дзвінка.
        first = json.loads(body)["id"]
        self.assertEqual(anna.post_json(f"/calls/{first}/end", {})[0], 200)
        self.assertEqual(anna.post_json("/calls", {"to": "cp_boris", "mode": "video"})[0], 201)
        self.assertEqual(self.outbox("cp_boris"), [("call",)])

    def test_call_headers_are_urgent_and_short(self):
        call = send_push.push_headers("call", "tok", "pub")
        self.assertEqual(call["Urgency"], "high")
        self.assertEqual(call["TTL"], "30")
        other = send_push.push_headers("like", "tok", "pub")
        self.assertEqual(other["TTL"], "86400")
        self.assertNotIn("Urgency", other)

    def test_service_worker_shows_call_with_actions(self):
        sw = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")
        for needle in ('"/api/poll"', "requireInteraction: true", 'action: "answer"',
                       'action: "decline"', '"call-" + call.id', "?incoming="):
            self.assertIn(needle, sw)
        # Сповіщення показується завжди, навіть якщо poll не вдався.
        self.assertIn(".catch(generic)", sw)


if __name__ == "__main__":
    unittest.main()
