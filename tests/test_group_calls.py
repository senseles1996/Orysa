"""Групові дзвінки каналів: mesh, аватар-режим, модерація, безпека."""

import base64
import hashlib
import hmac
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


class GroupCallsTest(unittest.TestCase):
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
        # Приватний неповнолітній схвалює запити дорослих вручну.
        with sqlite3.connect(Path(self.tmp.name) / "test.db") as conn:
            requests = conn.execute(
                "SELECT fr.id FROM follow_requests fr"
                " JOIN users target ON target.id = fr.target_id"
                " JOIN users actor ON actor.id = fr.requester_id"
                " WHERE target.username IN (?, ?)"
                " AND actor.username IN (?, ?)",
                (a_name, b_name, a_name, b_name)).fetchall()
        for (request_id,) in requests:
            # Схвалює власник приватного акаунта; пробуємо обох, один 200.
            statuses = [
                a.post_json(f"/follow-requests/{request_id}/approve", {})[0],
                b.post_json(f"/follow-requests/{request_id}/approve", {})[0],
            ]
            self.assertIn(200, statuses)

    def make_channel(self, owner, slug):
        status, _, body = owner.post_json(
            f"/groups/{slug}/channels",
            {"name": "Голос", "kind": "chat"})
        self.assertEqual(status, 201, body)
        return json.loads(body)["id"]

    def test_group_call_flow_moderation_and_child_safety(self):
        owner = self.register("gc_owner")
        member = self.register("gc_member")
        outsider = self.register("gc_outsider")
        teen_dob = (datetime.now(timezone.utc)
                    - timedelta(days=365 * 15)).strftime("%Y-%m-%d")
        teen = self.register("gc_teen", teen_dob)
        owner.post_json("/groups", {"name": "Дзвінки", "slug": "gc-room"})
        member.post_json("/groups/gc-room/join", {})
        teen.post_json("/groups/gc-room/join", {})
        channel_id = self.make_channel(owner, "gc-room")

        status, _, body = member.request(
            "GET", f"/groups/gc-room/channels/{channel_id}")
        self.assertEqual(status, 200)
        self.assertIn("group-call-open", body)
        status, _, body = member.request(
            "GET", f"/groups/gc-room/channels/{channel_id}/call")
        self.assertEqual(status, 200)
        self.assertIn("group-calls.js", body)
        self.assertIn("Аватар", body)

        # Не учасник спільноти не стартує кімнату каналу.
        status, _, _ = outsider.post_json(
            f"/groups/gc-room/channels/{channel_id}/call/start",
            {"mode": "audio"})
        self.assertEqual(status, 403)

        status, _, body = owner.post_json(
            f"/groups/gc-room/channels/{channel_id}/call/start",
            {"mode": "avatar"})
        self.assertEqual(status, 201, body)
        started = json.loads(body)
        room_id = started["room"]["id"]
        self.assertEqual(started["room"]["transport"], "mesh")
        self.assertIsNone(started["sfu"])
        self.assertEqual(started["room"]["participants"][0]["mode"],
                         "avatar")

        # Повторний start того ж каналу долучає до наявної кімнати.
        status, _, body = member.post_json(
            f"/groups/gc-room/channels/{channel_id}/call/start",
            {"mode": "video"})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["room"]["id"], room_id)
        status, _, body = member.request("GET", f"/group-calls/{room_id}")
        state = json.loads(body)
        self.assertEqual(
            {p["username"]: p["mode"] for p in state["participants"]},
            {"gc_owner": "avatar", "gc_member": "video"})

        member_id = next(p["id"] for p in state["participants"]
                         if p["username"] == "gc_member")
        status, _, _ = owner.post_json(
            f"/group-calls/{room_id}/signal",
            {"to_id": member_id, "kind": "offer",
             "payload": {"type": "offer", "sdp": "v=0"}})
        self.assertEqual(status, 201)
        status, _, body = member.request(
            "GET", f"/group-calls/{room_id}/signal")
        signals = json.loads(body)["signals"]
        self.assertEqual(signals[0]["from"], "gc_owner")
        self.assertEqual(signals[0]["group_call_id"], room_id)

        # Дитина не потрапляє до дорослих незнайомців навіть у спільноті.
        status, _, _ = teen.post_json(
            f"/group-calls/{room_id}/join", {"mode": "avatar"})
        self.assertEqual(status, 403)
        # Вікова межа: підписка дитина↔дорослий заборонена
        status, _, _ = teen.post_json("/users/gc_owner/follow", {})
        self.assertEqual(status, 403)
        # Сегрегація audit-sec3: неповнолітній взагалі не учасник
        # дорослої спільноти, тож і в її дзвінок не потрапляє.
        status, _, body = teen.post_json(
            f"/group-calls/{room_id}/join", {"mode": "avatar"})
        self.assertEqual(status, 403, body)

        # Модерація: звичайний учасник не може, ведучий може mute/kick.
        status, _, _ = member.post_json(
            f"/group-calls/{room_id}/moderate",
            {"user": "gc_owner", "moderation": "mute"})
        self.assertEqual(status, 403)
        status, _, _ = owner.post_json(
            f"/group-calls/{room_id}/moderate",
            {"user": "gc_member", "moderation": "mute"})
        self.assertEqual(status, 200)
        _, _, body = owner.request("GET", f"/group-calls/{room_id}")
        state = json.loads(body)
        muted = next(p for p in state["participants"]
                     if p["username"] == "gc_member")
        self.assertTrue(muted["muted"])
        self.assertTrue(muted["moderator_muted"])
        status, _, _ = owner.post_json(
            f"/group-calls/{room_id}/moderate",
            {"user": "gc_teen", "moderation": "kick"})
        self.assertEqual(status, 400)  # teen не учасник (сегрегація)
        status, _, _ = teen.post_json(
            f"/group-calls/{room_id}/join", {"mode": "audio"})
        self.assertEqual(status, 403)

        # Вихід ведучого передає кімнату наступному учаснику.
        status, _, _ = owner.post_json(f"/group-calls/{room_id}/leave", {})
        self.assertEqual(status, 200)
        _, _, body = member.request("GET", f"/group-calls/{room_id}")
        self.assertEqual(json.loads(body)["host"], "gc_member")
        status, _, body = member.post_json(
            f"/group-calls/{room_id}/end", {})
        self.assertEqual(json.loads(body)["status"], "ended")
        status, _, _ = member.post_json(
            f"/group-calls/{room_id}/join", {"mode": "audio"})
        self.assertEqual(status, 409)

    def test_livekit_token_only_when_configured(self):
        owner = self.register("lk_owner")
        owner.post_json("/groups", {"name": "SFU", "slug": "lk-room"})
        channel_id = self.make_channel(owner, "lk-room")
        old = {key: os.environ.get(key) for key in (
            "LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")}
        os.environ.update({
            "LIVEKIT_URL": "wss://livekit.example.test",
            "LIVEKIT_API_KEY": "test-key",
            "LIVEKIT_API_SECRET": "test-secret-never-sent",
        })
        try:
            status, _, body = owner.post_json(
                f"/groups/lk-room/channels/{channel_id}/call/start",
                {"mode": "audio"})
        finally:
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        self.assertEqual(status, 201, body)
        self.assertNotIn("test-secret-never-sent", body)
        sfu = json.loads(body)["sfu"]
        self.assertEqual(sfu["provider"], "livekit")
        header, payload, signature = sfu["token"].split(".")
        expected = base64.urlsafe_b64encode(hmac.new(
            b"test-secret-never-sent", f"{header}.{payload}".encode(),
            hashlib.sha256).digest()).rstrip(b"=").decode()
        self.assertEqual(signature, expected)
        claims = json.loads(base64.urlsafe_b64decode(
            payload + "=" * (-len(payload) % 4)))
        self.assertEqual(claims["iss"], "test-key")
        self.assertTrue(claims["video"]["roomJoin"])
        self.assertTrue(claims["video"]["canPublish"])


if __name__ == "__main__":
    unittest.main()
