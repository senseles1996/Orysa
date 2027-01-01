"""Burst reads across signed-in phones use the same server state."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import sqlite3
import threading
import unittest

import test_chat_archive as archive
from test_app import Client, social_app


class MobileReadTests(unittest.TestCase):
    def setUp(self):
        archive.ChatArchiveTests.setUp(self)

    def test_ban_denies_existing_session_new_token_and_refresh(self):
        anon = Client(self.a.port)
        auth = {"username": "archive0", "password": "test-chat-archive", "scope": "read"}
        status, _, body = anon.post_json("/api/v1/auth/token", auth, csrf=False)
        self.assertEqual(status, 201)
        refresh = json.loads(body)["refresh_token"]
        with self.db:
            self.db.execute("UPDATE users SET banned_until='2999-01-01' WHERE id=?", (self.ids[0],))
        self.assertEqual(self.a.request("GET", "/notifications")[0], 303)
        self.assertEqual(anon.post_json("/api/v1/auth/token", auth, csrf=False)[0], 403)
        self.assertEqual(anon.post_json("/api/v1/auth/refresh", {"refresh_token": refresh},
                                        csrf=False)[0], 403)
        self.assertEqual(self.db.execute("SELECT count(*) FROM api_tokens WHERE user_id=?",
                                         (self.ids[0],)).fetchone()[0], 2)

    def test_older_and_blocked_alerts_stay_unread(self):
        uid, visible, blocked = self.ids
        with self.db:
            self.db.execute("INSERT INTO blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, '2026')",
                            (uid, blocked))
            self.db.executemany("INSERT INTO notifications(user_id, actor_id, kind, created_at)"
                                " VALUES (?, ?, 'like', '2026')", [(uid, visible)] * 102 + [(uid, blocked)])
        status, _, html = self.a.request("GET", "/notifications")
        self.assertEqual(status, 200)
        cursor = self.db.execute("SELECT id FROM notifications WHERE actor_id=? ORDER BY id ASC LIMIT 1 OFFSET 2",
                                 (visible,)).fetchone()[0]
        page = f"/notifications?before={cursor}"
        self.assertIn(f'href="{page}"', html)
        unread = self.db.execute("SELECT actor_id FROM notifications WHERE user_id=?"
                                 " AND read_at IS NULL ORDER BY id", (uid,)).fetchall()
        self.assertEqual(unread, [(visible,), (visible,), (blocked,)])
        status, _, html = self.a.request("GET", page)
        self.assertEqual(status, 200)
        self.assertNotIn('rel="next"', html)
        self.assertIn('class="btn btn-secondary" href="/notifications"', html)
        self.assertEqual(self.a.request("GET", "/notifications?before=" + "9" * 56)[0], 200)
        self.assertEqual(self.db.execute("SELECT actor_id FROM notifications WHERE user_id=?"
                                         " AND read_at IS NULL", (uid,)).fetchall(), [(blocked,)])

    def test_two_polls_read_same_batch_but_only_one_delivers(self):
        uid, sender, _ = self.ids
        with self.db:
            self.db.executemany("INSERT INTO webrtc_signals(sender_id,recipient_id,kind,payload,created_at)"
                                " VALUES (?,?,'ice','{}','2026')", [(sender, uid)] * 4)
        database = self.db.execute("PRAGMA database_list").fetchone()[2]
        barrier = threading.Barrier(2, timeout=5)

        def poll(_):
            with closing(sqlite3.connect(database)) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute("SELECT * FROM webrtc_signals WHERE delivered_at IS NULL ORDER BY id").fetchall()
                barrier.wait()
                return [row["id"] for row in social_app.SocialHandler._claim_webrtc_signals(conn, rows)]

        with ThreadPoolExecutor(2) as pool:
            a, b = pool.map(poll, (0, 1))
        self.assertEqual(sorted((len(a), len(b))), [0, 4])
        self.assertEqual(a+b, sorted(set(a+b)))
        self.assertEqual(social_app.SocialHandler._claim_webrtc_signals(None, []), [])
