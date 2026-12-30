"""Regression checks for ranking, storage, realtime and live delivery."""
import socket
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import live_gifts
import media_bucket
import realtime
import reco


class Reliability(unittest.TestCase):
    def test_preferred_preserves_source_order_of_ties(self):
        posts = [reco.Post(i, i, 1) for i in range(1, 6)]
        results = reco.rank(reco.UserProfile(), posts, preferred={4})
        self.assertEqual([p.id for p, *_ in results], [4, 1, 2, 3, 5])

    def test_following_empty_page(self):
        for limit in (0, -1):
            self.assertEqual(reco.rank_following([reco.Post(1, 1, 1)], limit=limit), [])

    def test_incomplete_video_index_does_not_enter_playback_or_quota(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ("a" * 32 + ".mp4")
            marker = media_bucket.marker(path.parent, path.stem)
            for ready, size in [(True, -1), (True, "500"), (True, True), ("false", 5), (True, 0)]:
                with self.subTest(ready=ready, size=size):
                    media_bucket.write_index(marker, dict(ready=ready, bucket="test", files={path.name: size}))
                    self.assertIsNone(media_bucket.lookup(path))

    def test_large_socket_number(self):
        try:
            import fcntl
            import resource
        except ImportError:
            self.skipTest("requires Unix file descriptors")
        if 0 < resource.getrlimit(resource.RLIMIT_NOFILE)[0] <= 1024:
            self.skipTest("low descriptor limit")
        with realtime._channel() as (reader, writer):
            with socket.socket(fileno=fcntl.fcntl(reader, fcntl.F_DUPFD, 1024)) as high:
                writer.send(b"m")
                with realtime._readers(high, writer) as wait:
                    self.assertEqual(wait(0.5), {high})
                    self.assertEqual(high.recv(1), b"m")
                    self.assertEqual(wait(0), set())


class LiveDelivery(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE coin_transactions(user_id,amount,reason);
            CREATE TABLE live_guest_seats(ticket PRIMARY KEY,live_id,user_id,state,expires);
            CREATE TABLE live_bans(host_id,user_id);
            CREATE TABLE live_chat(live_id,user_id);
            CREATE TABLE profile_photos(user_id,revision);
            CREATE TABLE users(id INTEGER PRIMARY KEY, username, display_name, is_private DEFAULT 0,
                is_ai DEFAULT 0, age_band DEFAULT '18+', banned_until, restricted_until);
            CREATE TABLE live_sessions(id INTEGER PRIMARY KEY, host_id, is_ai DEFAULT 0, ended_at);
            CREATE TABLE follows(follower_id, following_id);
            CREATE TABLE blocks(blocker_id, blocked_id);
            INSERT INTO users(id, display_name) VALUES(1,'host'),(2,'viewer');
            INSERT INTO live_sessions(id,host_id) VALUES(1,1);
        """ + live_gifts.SCHEMA)
        self.enterContext(patch.object(live_gifts, "_clock", return_value=5000000))

    def read(self, after):
        handler = SimpleNamespace(query={"after": [str(after)]}, db_path=None,
            current_user=lambda db: {"id": 1, "username": "host"}, _send_json=lambda data: data)
        class Proxy:
            execute = self.db.execute
            def close(self): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
        proxy = Proxy()
        return [e["id"] for e in live_gifts.read(handler, 1, lambda _: proxy)["events"]]

    def test_active_viewer_does_not_skip_a_burst(self):
        self.db.executemany("INSERT INTO live_gift_events VALUES(?,1,2,'wave',?,5000000)",
                            [(i, str(i)) for i in range(1, 10)])
        self.assertEqual(self.read(0), [4, 5, 6, 7, 8, 9])  # joining now
        first = self.read(1)
        self.assertEqual(first + self.read(first[-1]), list(range(2, 10)))

    def test_limited_cleanup_during_send(self):
        self.db.executemany("INSERT INTO live_gift_events VALUES(?,1,2,'wave',?,1)",
                            [(i, str(i)) for i in range(1, 1001)])
        self.assertEqual(live_gifts._record(self.db, 1, 2, "wave", "new-request-01")[1], 201)
        remaining = self.db.execute("SELECT count(*) FROM live_gift_events WHERE sent_ms=1").fetchone()[0]
        self.assertEqual(remaining, 744)
        self.assertEqual(self.read(0), [1001])
