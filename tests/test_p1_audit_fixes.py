"""P1 аудиту Muse (спільний режим із Codex): GET стрічки не
публікує scheduled і не нараховує монети; phygital-redeem поважає
ліміти видання; media_uploads прибирається; LiveKit-токен короткий
і без publish для зам'ючених; гонка refresh-токенів; скидання
пароля відкликає passkeys."""

import base64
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

PW = "secret-password-1"


class P1AuditFixesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.uploads = Path(cls.tmp.name) / "uploads"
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

    def _register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": PW, "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def _sql(self, query, params=()):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(query, params).fetchall()
            conn.commit()
            return rows

    def _balance(self, username):
        rows = self._sql(
            "SELECT balance FROM wallets w JOIN users u"
            " ON u.id = w.user_id WHERE u.username = ?", (username,))
        return rows[0][0] if rows else 0

    # 1. GET не публікує scheduled і не платить; POST — публікує.
    def test_get_feed_does_not_publish_or_pay(self):
        author = self._register("p1_sched_author")
        guest = Client(self.port)
        future = (datetime.now(timezone.utc)
                  + timedelta(hours=2)).isoformat()
        status, _, body = author.post_json("/posts", {
            "body": "Запланований P1 допис", "status": "scheduled",
            "publish_at": future})
        self.assertEqual(status, 201, body)
        post_id = json.loads(body)["id"]
        self._sql("UPDATE posts SET publish_at = ? WHERE id = ?",
                  ((datetime.now(timezone.utc)
                    - timedelta(minutes=1)).isoformat(), post_id))
        before = self._balance("p1_sched_author")
        _, _, body = guest.request("GET", "/")
        self.assertNotIn("Запланований P1 допис", body)
        self.assertEqual(
            self._sql("SELECT status FROM posts WHERE id = ?",
                      (post_id,))[0][0], "scheduled")
        self.assertEqual(self._balance("p1_sched_author"), before)
        # Найближчий запис — свіп публікує і платить рівно один раз.
        author.post_json("/posts", {"body": "Тригер"})
        self.assertEqual(
            self._sql("SELECT status FROM posts WHERE id = ?",
                      (post_id,))[0][0], "published")
        self.assertGreater(self._balance("p1_sched_author"), before)

    # 2. Redeem поважає limit_per_user (типово 1).
    def test_redeem_respects_limit_per_user(self):
        brand = self._register("p1_brand")
        buyer = self._register("p1_buyer")
        brand.post_json("/settings/business", {
            "is_business": "1", "business_name": "P1 Co",
            "business_category": "Одяг"})
        _, _, body = brand.post_json("/marketplace/editions", {
            "field": "top", "value": "hoodie", "title": "Худі P1",
            "edition_size": 5, "price_coins": 10})
        edition_id = json.loads(body)["id"]
        status, _, body = brand.post_json(
            f"/brand/editions/{edition_id}/codes", {"count": 2})
        self.assertEqual(status, 201, body)
        codes = json.loads(body)["codes"]
        status, _, _ = buyer.post_json("/phygital/redeem",
                                       {"code": codes[0]})
        self.assertEqual(status, 201)
        # Другий код тому самому користувачу — ліміт на руки вичерпано.
        status, _, _ = buyer.post_json("/phygital/redeem",
                                       {"code": codes[1]})
        self.assertEqual(status, 400)
        self.assertEqual(self._sql(
            "SELECT minted FROM limited_editions WHERE id = ?",
            (edition_id,))[0][0], 1)

    # 3. cleanup_expired прибирає media_uploads.
    def test_cleanup_expired_sweeps_media_uploads(self):
        user = self._register("p1_uploader")
        uid = self._sql("SELECT id FROM users WHERE username = ?",
                        ("p1_uploader",))[0][0]
        self.uploads.mkdir(exist_ok=True)
        orphan = self.uploads / ("b" * 32 + ".png")
        orphan.write_bytes(b"fake")
        consumed = self.uploads / ("c" * 32 + ".png")
        consumed.write_bytes(b"fake")
        past = "2020-01-01T00:00:00+00:00"
        self._sql(
            "INSERT INTO media_uploads (upload_id, user_id, kind,"
            " media_name, status, expires_at, created_at)"
            " VALUES ('up-stale', ?, 'image', ?, 'uploaded', ?, ?)",
            (uid, orphan.name, past, past))
        self._sql(
            "INSERT INTO media_uploads (upload_id, user_id, kind,"
            " media_name, status, expires_at, created_at)"
            " VALUES ('up-consumed', ?, 'image', ?, 'consumed', ?, ?)",
            (uid, consumed.name, past, past))
        counts = social_app.cleanup_expired(self.db_path,
                                            str(self.uploads))
        self.assertEqual(counts["media_uploads"], 1)
        self.assertFalse(orphan.exists())       # файл-сирота стерто
        self.assertTrue(consumed.exists())      # файл допису живий
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM media_uploads WHERE user_id = ?",
            (uid,))[0][0], 0)                   # обидва рядки прибрано
        self.assertIsNotNone(user)

    # 4. LiveKit: TTL 600, jti, мут модератора знімає publish.
    def test_livekit_token_short_ttl_and_mute(self):
        os.environ["LIVEKIT_URL"] = "wss://example.invalid"
        os.environ["LIVEKIT_API_KEY"] = "key"
        os.environ["LIVEKIT_API_SECRET"] = "secret"
        self._register("p1_caller")
        uid = self._sql("SELECT id FROM users WHERE username = ?",
                        ("p1_caller",))[0][0]
        handler = object.__new__(social_app.SocialHandler)
        user = {"id": uid, "username": "p1_caller",
                "display_name": "Caller"}
        room = {"id": 42}

        def decode(token):
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            return json.loads(base64.urlsafe_b64decode(payload))

        with social_app.connect(self.db_path) as conn:
            data = handler._livekit_token(room, user, True, conn)
        payload = decode(data["token"])
        self.assertEqual(payload["exp"] - payload["nbf"], 600)
        self.assertIn("jti", payload)
        self.assertTrue(payload["video"]["canPublish"])
        # Той самий користувач, але moderator_muted=1 у кімнаті:
        with social_app.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO groups (slug, name, owner_id, created_at)"
                " VALUES ('p1-g', 'G', ?, ?)",
                (uid, social_app.now_iso()))
            gid = conn.execute("SELECT id FROM groups WHERE slug = 'p1-g'"
                               ).fetchone()[0]
            conn.execute(
                "INSERT INTO group_channels (group_id, name, created_by,"
                " created_at) VALUES (?, 'c', ?, ?)",
                (gid, uid, social_app.now_iso()))
            chid = conn.execute(
                "SELECT id FROM group_channels WHERE group_id = ?",
                (gid,)).fetchone()[0]
            conn.execute(
                "INSERT INTO group_call_rooms (group_id, channel_id,"
                " host_id, mode, status, created_at)"
                " VALUES (?, ?, ?, 'audio', 'active', ?)",
                (gid, chid, uid, social_app.now_iso()))
            rid = conn.execute(
                "SELECT id FROM group_call_rooms WHERE group_id = ?",
                (gid,)).fetchone()[0]
            conn.execute(
                "INSERT INTO group_call_participants (room_id, user_id,"
                " moderator_muted, joined_at) VALUES (?, ?, 1, ?)",
                (rid, uid, social_app.now_iso()))
            conn.commit()
            data = handler._livekit_token({"id": rid}, user, True, conn)
        payload = decode(data["token"])
        self.assertFalse(payload["video"]["canPublish"])
        self.assertFalse(payload["video"]["canPublishData"])

    # 5. Паралельний refresh одного токена: рівно один успіх.
    def test_refresh_race_single_winner(self):
        self._register("p1_refresh")
        anon = Client(self.port)
        status, _, body = anon.post_json("/api/v1/auth/token", {
            "username": "p1_refresh", "password": PW, "scope": "read"},
            csrf=False)
        self.assertEqual(status, 201, body)
        refresh = json.loads(body)["refresh_token"]
        results = []

        def attempt():
            client = Client(self.port)
            status, _, _ = client.post_json("/api/v1/auth/refresh", {
                "refresh_token": refresh}, csrf=False)
            results.append(status)

        threads = [threading.Thread(target=attempt) for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(results.count(201), 1, results)

    # 6. Скидання пароля видаляє passkeys і partner-ключі.
    def test_password_reset_revokes_passkeys(self):
        self._register("p1_reset")
        uid = self._sql("SELECT id FROM users WHERE username = ?",
                        ("p1_reset",))[0][0]
        self._sql(
            "INSERT INTO passkeys (user_id, credential_id, public_key_x,"
            " public_key_y, created_at) VALUES (?, 'cred1', 'x', 'y', ?)",
            (uid, social_app.now_iso()))
        self._sql(
            "INSERT INTO partner_keys (user_id, name, key_hash,"
            " created_at) VALUES (?, 'brand', 'hash1', ?)",
            (uid, social_app.now_iso()))
        # Токен скидання — як із mail_outbox (хеш у auth_tokens).
        raw = "p1-reset-token"
        self._sql(
            "INSERT INTO auth_tokens (token_hash, user_id, purpose,"
            " expires_at, created_at)"
            " VALUES (?, ?, 'reset_password', ?, ?)",
            (social_app._token_hash(raw), uid,
             (datetime.now(timezone.utc)
              + timedelta(hours=1)).isoformat(timespec="seconds"),
             social_app.now_iso()))
        client = Client(self.port)
        status, _, body = client.post_json("/reset-password", {
            "token": raw, "password": "new-password-2"})
        self.assertEqual(status, 200, body)
        self.assertEqual(self._sql(
            "SELECT COUNT(*) FROM passkeys WHERE user_id = ?",
            (uid,))[0][0], 0)
        self.assertIsNotNone(self._sql(
            "SELECT revoked_at FROM partner_keys WHERE user_id = ?",
            (uid,))[0][0])


if __name__ == "__main__":
    unittest.main()
