"""Check signed relay credentials at real HTTP admission boundaries."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from test_app import Client, social_app
import providers
from turn_server import TurnHandler, issue_turn


class TurnTest(unittest.TestCase):
    config = {"TURN_SHARED_SECRET": "test-only-secret-" * 3,
              "TURN_URL": "turn:relay.invalid:3478?transport=udp,turns:relay.invalid:443?transport=tcp"}

    def test_fallback(self):
        for url in ("", "https://relay.invalid", "turn:user@host", "turn:a:65536",
                    "turns:host?transport=udp", "turn:host/secret", "turn:host,"):
            with patch.dict(os.environ, {**self.config, "TURN_URL": url}):
                self.assertIsNone(issue_turn())
                self.assertFalse(providers.live_provider()["turn"])
        with patch.dict(os.environ, {**self.config, "TURN_SHARED_SECRET": ""}):
            self.assertIsNone(issue_turn())

    def test_admission(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, self.config):
            with patch.object(social_app, "SocialHandler", TurnHandler):
                server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                self.exercise(server.server_port)
            finally:
                server.shutdown()
                server.server_close()

    def exercise(self, port):
        def user(name):
            c = Client(port)
            self.assertEqual(c.request("POST", "/register", data={
                "username": name, "display_name": name, "password": "temporary123",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0], 303)
            return c

        issued = set()
        def check(response, expected):
            code, headers, raw = response
            self.assertEqual(code, expected)
            self.assertNotIn(self.config["TURN_SHARED_SECRET"], raw)
            self.assertIn("private, no-store", headers["cache-control"])
            data = json.loads(raw)
            turn = data["turn"]
            name = turn["username"]
            self.assertNotIn(name, issued)
            issued.add(name)
            self.assertLess(abs(int(name.split(":")[0]) - time.time() - 3600), 5)
            digest = hmac.new(self.config["TURN_SHARED_SECRET"].encode(), name.encode(), hashlib.sha1)
            self.assertEqual(base64.b64decode(turn["credential"]), digest.digest())
            self.assertEqual(turn["urls"], self.config["TURN_URL"].split(","))
            return data

        a, b, other = user("relay_one"), user("relay_two"), user("relay_other")
        request = {"to": "relay_two", "mode": "audio"}
        denied = a.post_json("/calls", request)
        self.assertEqual(denied[0], 403)
        self.assertNotIn("credential", denied[2])
        a.post_json("/users/relay_two/follow")
        b.post_json("/users/relay_one/follow")
        call = check(a.post_json("/calls", request), 201)["id"]
        self.assertNotIn("credential", other.post_json(f"/calls/{call}/accept")[2])
        check(b.post_json(f"/calls/{call}/accept"), 200)
        self.assertNotIn("credential", a.post_json(f"/calls/{call}/end")[2])
        a.post_json("/groups", {"name": "Relay", "slug": "relay-room"})
        b.post_json("/groups/relay-room/join")
        channel = json.loads(a.post_json("/groups/relay-room/channels",
                                         {"name": "Chat", "kind": "chat"})[2])["id"]
        start = f"/groups/relay-room/channels/{channel}/call/start"
        room = check(a.post_json(start, {"mode": "audio"}), 201)["room"]["id"]
        join = f"/group-calls/{room}/join"
        self.assertNotIn("credential", other.post_json(join)[2])
        check(b.post_json(join), 200)
        for path in ("/ready", "/calls/incoming", f"/group-calls/{room}"):
            code, _, body = a.request("GET", path)
            self.assertEqual(code, 200)
            self.assertNotIn("credential", body)
            self.assertNotIn("relay.invalid", body)
            self.assertNotIn(self.config["TURN_SHARED_SECRET"], body)
