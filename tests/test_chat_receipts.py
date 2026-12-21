"""Private, read-only reconciliation after a lost direct-message response."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from test_app import Client, social_app


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "receipts.db")
        server = social_app.make_server("127.0.0.1", 0, self.db, str(Path(tmp.name) / "media"))
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.a, self.b, self.c = [Client(server.server_port) for _ in range(3)]
        for n, client in enumerate((self.a, self.b, self.c)):
            status, _, _ = client.request("POST", "/register", data={
                "username": f"receipt{n}", "display_name": f"Peer {n}",
                "password": "test-chat-receipts", "rules_accepted": "1", "date_of_birth": "1990-01-01"})
            self.assertEqual(status, 303)
        self.path = "/messages/receipt1"
        self.key = {"client_message_id": "missing-response-01"}

    def check(self, client=None, path=None, kind="dm", code=200, **updates):
        status, headers, content = (client or self.a).post_json(
            (path or self.path) + "/receipt", dict(self.key, kind=kind, **updates))
        self.assertEqual(status, code, content)
        self.assertIn("no-store", headers["cache-control"][0])
        return json.loads(content)

    def test_private_scope_and_no_delivery_on_lookup(self):
        payload = dict(self.key, body="private draft")
        unknown = {"ok": True, "state": "unknown"}
        self.assertEqual(self.check(), unknown)
        self.assertEqual(self.a.post_json(self.path + "/receipt", dict(self.key, kind="dm"), csrf=False)[0], 403)
        for invalid in ("", "a" * 97, None, 7, "a/b"):
            self.check(code=400, client_message_id=invalid)
        self.check(code=400, kind="attach:99")
        code, _, body = self.a.post_json(self.path, payload)
        self.assertEqual(code, 201)
        mid = json.loads(body)["id"]
        for _ in range(2):
            self.assertEqual(self.check(), {"ok": True, "state": "sent", "id": mid})
        self.assertEqual(self.check(path="/messages/receipt2"), unknown)
        self.assertEqual(self.check(client=self.b, path="/messages/receipt0"), unknown)
        self.assertEqual(self.check(client=self.c), unknown)
        self.assertEqual(self.check(kind="voice"), unknown)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT read_at FROM messages WHERE body='private draft'").fetchall(), [(None,)])
        self.assertEqual(self.b.post_json("/users/receipt0/block")[0], 200)
        self.check(code=403)

    def test_media_receipt_and_deleted_retry(self):
        for kind, field, filename, content_type, data in [
            ("attach", "file", "note.txt", "text/plain", b"Test note"),
            ("voice", "voice", "test.wav", "audio/wav", b"RIFF" + bytes(4) + b"WAVE" + bytes(32)),
        ]:
            def upload():
                return self.a.post_multipart(self.path + "/" + kind, fields=self.key, file_field=field,
                                             filename=filename, file_type=content_type, file_bytes=data)
            status, _, body = upload()
            self.assertEqual(status, 201, body)
            mid = json.loads(body)["id"]
            self.assertEqual(self.check(kind=kind), {"ok": True, "state": "sent", "id": mid})
            self.assertEqual(upload()[0], 200)
            self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete")[0], 200)
            self.assertEqual(self.check(kind=kind), {"ok": True, "state": "removed"})
            self.assertEqual(upload()[0], 409)

    def test_scheduled_then_cancelled(self):
        later = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        code, _, body = self.a.post_json(self.path, dict(self.key, send_at=later, body="Scheduled note"))
        self.assertEqual(code, 201, body)
        mid = json.loads(body)["id"]
        self.assertEqual(self.check(), {"ok": True, "state": "scheduled", "id": mid})
        self.assertEqual(self.a.post_json(f"{self.path}/scheduled/{mid}/cancel")[0], 200)
        self.assertEqual(self.check(), {"ok": True, "state": "removed"})

    def test_scheduled_delivery_and_failure(self):
        now = datetime.now(timezone.utc)
        payload = dict(self.key, body="Scheduled note", send_at=(now + timedelta(hours=1)).isoformat())

        def deliver():
            conn = social_app.connect(self.db)
            try:
                social_app.SocialHandler.deliver_scheduled(conn, (now + timedelta(hours=2)).isoformat())
            finally:
                conn.close()

        self.assertEqual(self.a.post_json(self.path, payload)[0], 201)
        deliver()
        receipt = self.check()
        self.assertEqual(receipt["state"], "sent")
        self.assertEqual(self.a.post_json(f"{self.path}/{receipt['id']}/delete")[0], 200)
        self.assertEqual(self.check()["state"], "removed")

        payload["client_message_id"] = "failed-schedule"
        self.assertEqual(self.a.post_json(self.path, payload)[0], 201)
        self.assertEqual(self.b.post_json("/users/receipt0/block")[0], 200)
        deliver()
        self.assertEqual(self.b.post_json("/users/receipt0/block")[0], 200)
        self.assertEqual(self.check(client_message_id="failed-schedule"), {"ok": True, "state": "failed"})
