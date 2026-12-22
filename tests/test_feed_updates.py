"""Fresh-post notices expose only the presence of a visible timeline item."""
import json
import unittest
from urllib.parse import urlencode

import test_chat_archive
from test_app import Client


class TimelineUpdates(unittest.TestCase):
    setUp = test_chat_archive.ChatArchiveTests.setUp

    def check_updates(self, expected, mode="latest", since="1970-01-01T00:00:00+00:00", last=0):
        params = urlencode(dict(mode=mode, since=since, last=last))
        status, headers, body = self.a.request("GET", "/api/feed/updates?" + params)
        self.assertEqual(status, 200)
        self.assertIn("no-store", headers["cache-control"][0])
        self.assertEqual(json.loads(body), {"new": expected})

    def test_timeline_and_ties(self):
        self.check_updates(False)
        self.assertEqual(self.a.post_json("/posts", {"body": "My own post"})[0], 201)
        self.check_updates(False)
        self.assertEqual(self.b.post_json("/posts", {"body": "A public post"})[0], 201)
        self.check_updates(True)
        self.check_updates(False, "following")
        self.assertEqual(self.a.post_json("/users/archive1/follow")[0], 200)
        self.check_updates(True, "following")
        last, since = self.db.execute("SELECT id,created_at FROM posts ORDER BY id DESC LIMIT 1").fetchone()
        self.check_updates(False, since=since, last=last)
        self.check_updates(True, since=since, last=last - 1)

    def test_audience_and_blocks(self):
        self.assertEqual(self.b.post_json("/posts", {"body": "Secret"})[0], 201)
        for flag in ("held=1", "audience='close'", "status='draft'"):
            self.db.execute("UPDATE posts SET held=0,audience='public',status='published'," + flag)
            self.db.commit()
            self.check_updates(False)
        self.db.execute("UPDATE posts SET status='published'")
        for pair in (self.ids[:2], self.ids[:2][::-1]):
            self.db.execute("INSERT INTO blocks VALUES(?,?,datetime('now'))", pair)
            self.db.commit()
            self.check_updates(False)
            self.db.execute("DELETE FROM blocks")
            self.db.commit()
        self.check_updates(True)

    def test_requires_valid_cursor_and_sign_in(self):
        path = "/api/feed/updates?mode=latest&since=2026-12-22&last=0"
        self.assertEqual(Client(self.a.port).request("GET", path)[0], 401)
        for invalid in (path + "x", path.replace("latest", "foryou"), path.replace("2026", "bad")):
            self.assertEqual(self.a.request("GET", invalid)[0], 400)
