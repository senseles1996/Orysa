import json
import os
import tempfile
import threading
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from test_app import Client, social_app
import realtime


@unittest.skipUnless(realtime.ServerProtocol, "optional websockets dependency")
class RealtimeTest(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.db = str(Path(tmp) / "events.db")
        with patch.dict(os.environ, MAX_CONNECTIONS="4", WORKERS="1", ORYSA_REALTIME="1"):
            server = social_app.make_server("127.0.0.1", 0, self.db)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_port}"
        self.a, self.b = Client(server.server_port), Client(server.server_port)
        for client, name in [(self.a, "lilia_demo"), (self.b, "maks_demo")]:
            status, _, _ = client.request("POST", "/register", data={
                "username": name, "display_name": name, "password": "temporary123",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})
            self.assertEqual(status, 303)

    def listen(self, client=None, origin=None):
        from websockets.sync.client import connect
        headers = {"Cookie": "session=" + client.cookies["session"]} if client else {}
        return connect(self.base.replace("http:", "ws:") + "/api/events",
                       origin=origin or self.base, additional_headers=headers,
                       proxy=None, close_timeout=1, open_timeout=3)

    def test_origin_auth_and_capacity(self):
        from websockets.exceptions import InvalidStatus
        for client, origin, status in [(None, None, 401), (self.b, "https://example.org", 403)]:
            with self.assertRaises(InvalidStatus) as error:
                self.listen(client, origin)
            self.assertEqual(error.exception.response.status_code, status)
        with ExitStack() as stack:
            for _ in range(4):
                stack.enter_context(self.listen(self.a))
            with self.assertRaises(InvalidStatus) as error:
                self.listen(self.a)
            self.assertEqual(error.exception.response.status_code, 503)
            self.assertEqual(self.b.request("GET", "/api/poll")[0], 200)

    def test_recipient_only_and_revocation(self):
        from websockets.exceptions import ConnectionClosed
        with self.listen(self.a) as sender, self.listen(self.b) as recipient:
            self.assertEqual(self.a.post_json("/messages/maks_demo", {"body": "private"})[0], 201)
            self.assertEqual(recipient.recv(timeout=2), "message")
            with self.assertRaises(TimeoutError):
                sender.recv(timeout=0.1)
            with social_app.connect(self.db) as conn:
                conn.execute("DELETE FROM sessions WHERE token_hash=?",
                             (social_app._token_hash(self.b.cookies["session"]),))
            self.assertEqual(self.a.post_json("/messages/maks_demo", {"body": "second"})[0], 201)
            with self.assertRaises(ConnectionClosed):
                recipient.recv(timeout=2)
            self.assertEqual(recipient.close_code, 1008)

    def test_call_events(self):
        for client, name in [(self.a, "maks_demo"), (self.b, "lilia_demo")]:
            self.assertEqual(client.post_json(f"/users/{name}/follow")[0], 200)
        with self.listen(self.a) as caller, self.listen(self.b) as callee:
            status, _, body = self.a.post_json("/calls", {"to": "maks_demo"})
            self.assertEqual(status, 201)
            path = "/calls/" + str(json.loads(body)["id"])
            self.assertEqual(callee.recv(timeout=2), "ring")
            self.assertEqual(self.b.post_json(path + "/accept")[0], 200)
            self.assertEqual(caller.recv(timeout=2), "call")
            status, _, _ = self.a.post_json(path + "/signal", {"kind": "offer", "payload": "private"})
            self.assertIn(status, (200, 201))
            self.assertEqual(callee.recv(timeout=2), "signal")
            self.assertEqual(self.a.post_json(path + "/end")[0], 200)
            self.assertEqual(callee.recv(timeout=2), "call")
