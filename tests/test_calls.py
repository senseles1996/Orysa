"""Дзвінки 1-на-1: взаємні підписники, безпека дітей, антиспам, сигнали."""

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


class CallsTest(unittest.TestCase):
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

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def mutual(self, a, b, a_name, b_name):
        self.assertEqual(a.post_json(f"/users/{b_name}/follow", {})[0], 200)
        self.assertEqual(b.post_json(f"/users/{a_name}/follow", {})[0], 200)

    def test_calls_flow_and_safety(self):
        anna = self.register("call_anna")
        boris = self.register("call_boris")
        stranger = self.register("call_stranger")
        teen_dob = (datetime.now(timezone.utc)
                    - timedelta(days=365 * 15)).strftime("%Y-%m-%d")
        teen = self.register("call_teen", teen_dob)

        # Незнайомець не додзвониться ні дорослому, ні дитині.
        status, _, _ = stranger.post_json(
            "/calls", {"to": "call_anna", "mode": "video"})
        self.assertEqual(status, 403)
        status, _, _ = stranger.post_json(
            "/calls", {"to": "call_teen", "mode": "audio"})
        self.assertEqual(status, 403)

        self.mutual(anna, boris, "call_anna", "call_boris")
        status, _, body = anna.request("GET", "/calls/call_boris")
        self.assertEqual(status, 200)
        # Проміжної сторінки режимів немає: автостарт у calls.js, а
        # аватар-режим лишається режимом точки входу (?mode=avatar).
        self.assertNotIn("data-call-mode=", body)
        self.assertIn("calls.js", body)
        status, _, body = anna.request(
            "GET", "/calls/call_boris?mode=avatar")
        self.assertEqual(status, 200)
        self.assertIn('data-mode="avatar"', body)

        status, _, body = anna.post_json(
            "/calls", {"to": "call_boris", "mode": "avatar"})
        self.assertEqual(status, 201, body)
        call_id = json.loads(body)["id"]
        # Лінія зайнята для другого дзвінка.
        status, _, _ = boris.post_json(
            "/calls", {"to": "call_anna", "mode": "audio"})
        self.assertEqual(status, 409)
        # Сигнал до прийняття заборонено.
        status, _, _ = anna.post_json(
            f"/calls/{call_id}/signal",
            {"kind": "offer", "payload": {"sdp": "x"}})
        self.assertEqual(status, 400)

        status, _, body = boris.request("GET", "/calls/incoming")
        incoming = json.loads(body)["incoming"]
        self.assertEqual(incoming[0]["id"], call_id)
        self.assertEqual(incoming[0]["mode"], "avatar")
        # Прийняти може лише абонент.
        status, _, _ = anna.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(status, 400)
        status, _, body = boris.post_json(f"/calls/{call_id}/accept", {})
        self.assertEqual(json.loads(body)["status"], "accepted")

        status, _, _ = anna.post_json(
            f"/calls/{call_id}/signal",
            {"kind": "offer", "payload": {"type": "offer", "sdp": "v=0"}})
        self.assertEqual(status, 201)
        status, _, body = boris.request("GET", "/calls/signal")
        signals = json.loads(body)["signals"]
        self.assertEqual(signals[0]["kind"], "offer")
        self.assertEqual(signals[0]["call_id"], call_id)

        status, _, body = boris.post_json(f"/calls/{call_id}/end", {})
        self.assertEqual(json.loads(body)["status"], "ended")

        # Блокування ріже дзвінки навіть взаємним.
        self.assertEqual(
            boris.post_json("/users/call_anna/block", {})[0], 200)
        status, _, _ = anna.post_json(
            "/calls", {"to": "call_boris", "mode": "audio"})
        self.assertEqual(status, 403)

    def test_calls_history_page(self):
        a = self.register("hist_a")
        b = self.register("hist_b")
        self.mutual(a, b, "hist_a", "hist_b")
        status, _, body = a.post_json(
            "/calls", {"to": "hist_b", "mode": "video"})
        self.assertEqual(status, 201, body)
        status, _, body = a.request("GET", "/calls")
        self.assertEqual(status, 200, body)
        self.assertIn("hist_b", body)
        self.assertIn("вихідний", body)
        status, _, body = b.request("GET", "/calls")
        self.assertIn("вхідний", body)

    def test_call_antispam(self):
        caller = self.register("spam_caller")
        callee = self.register("spam_callee")
        self.mutual(caller, callee, "spam_caller", "spam_callee")
        for _ in range(5):
            status, _, body = caller.post_json(
                "/calls", {"to": "spam_callee", "mode": "audio"})
            self.assertEqual(status, 201, body)
            call_id = json.loads(body)["id"]
            callee.post_json(f"/calls/{call_id}/decline", {})
        status, _, _ = caller.post_json(
            "/calls", {"to": "spam_callee", "mode": "audio"})
        self.assertEqual(status, 429)


if __name__ == "__main__":
    unittest.main()

class UnifiedPollTest(unittest.TestCase):
    def test_api_poll_markers(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent
        app = (root / "app.py").read_text(encoding="utf-8")
        js = (root / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('"/api/poll": self.api_poll', app)
        self.assertIn("unread_notifications", app)
        self.assertIn('fetch("/api/poll"', js)
