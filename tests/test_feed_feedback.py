"""Explicit exclusions must isolate viewers, targets and independent preferences."""
import json
import re
import unittest

import test_chat_archive


class FeedFeedbackTests(unittest.TestCase):
    def setUp(self):
        test_chat_archive.ChatArchiveTests.setUp(self)
        self.one, self.two = [json.loads(self.b.post_json("/posts", {"body": title})[2])["id"]
                              for title in ("Перший", "Другий")]
        self.path = f"/posts/{self.one}/show-less"

    def feed(self, client, mode="foryou"):
        status, _, html = client.request("GET", "/?feed=" + mode)
        self.assertEqual(status, 200)
        return [i for i in (self.one, self.two) if f'id="post-{i}"' in html]

    def test_per_post_and_legacy_author_scopes_independent_and_reversible(self):
        self.assertEqual(self.a.post_json("/users/archive1/follow")[0], 200)
        for _ in range(2):
            self.assertEqual(self.a.post_json(self.path, {"scope":"post"})[0], 200)
        self.assertEqual(self.feed(self.a), [self.two])
        self.assertEqual(self.feed(self.c), [self.one, self.two])
        self.assertEqual(self.feed(self.a, "following"), [self.one, self.two])
        self.assertEqual(self.feed(self.a, "all"), [self.one, self.two])
        self.assertEqual(self.a.post_json(self.path)[0], 200)
        self.assertEqual(self.feed(self.a), [])
        self.assertEqual(self.a.post_json(self.path, {"scope":"author", "hidden":False})[0], 200)
        self.assertEqual(self.feed(self.a), [self.two])
        for _ in range(2):
            self.assertEqual(self.a.post_json(self.path, {"scope":"post", "hidden":False})[0], 200)
        self.assertEqual(self.feed(self.a), [self.one, self.two])

    def test_restore_is_private_and_separate_from_learning(self):
        self.assertEqual(self.a.post_json("/settings/interests", {"enabled":"0"})[0], 200)
        for client in (self.a, self.c):
            self.assertEqual(client.post_json(self.path, {"scope":"post"})[0], 200)
        self.assertEqual(self.a.post_json("/settings/interests/reset")[0], 200)
        self.assertEqual(self.feed(self.a), [self.two])
        self.assertEqual(self.a.post_json("/settings/interests/restore", csrf=False)[0], 403)
        self.assertEqual(self.a.post_json("/settings/interests/restore")[0], 200)
        self.assertEqual(self.feed(self.a), [self.one, self.two])
        self.assertEqual(self.feed(self.c), [self.two])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM post_impressions WHERE user_id=?",
                                         (self.ids[0],)).fetchone()[0], 0)

    def test_receipts_require_csrf_and_are_revoked_when_preferences_change(self):
        for action, data in [("/settings/interests/reset", {}), ("/settings/interests", {"enabled":"0"})]:
            html = self.a.request("GET", "/?feed=foryou")[2]
            pid, receipt = re.search(r'id="post-(\d+)" data-feed-view="([0-9a-f]{32})"', html).groups()
            view = {"id": int(pid), "receipt": receipt}
            self.assertEqual(self.a.post_json("/feed/views", {"views":[view]}, csrf=False)[0], 403)
            for batch in ([], [view] * 51, [1], [{"id": True, "receipt": receipt}],
                          [dict(view, id=2**63)], [dict(view, receipt="none")]):
                self.assertEqual(self.a.post_json("/feed/views", {"views":batch})[0], 400)
            self.assertEqual(self.a.post_json(action, data)[0], 200)
            self.assertFalse(self.db.execute("SELECT 1 FROM post_deliveries WHERE user_id=?",
                                             (self.ids[0],)).fetchone())
            self.assertEqual(self.a.post_json("/feed/views", {"views":[view]})[0], 200)
            self.assertFalse(self.db.execute("SELECT 1 FROM post_views").fetchone())

    def test_no_access_or_invalid_input_never_changes_the_feed(self):
        for payload in ({"scope":"invalid"}, {"hidden":"false"}, {"scope":[]}, {"hidden":1}):
            self.assertEqual(self.a.post_json(self.path, payload)[0], 400)
        self.assertEqual(self.a.post_json(self.path, {"scope":"post"}, csrf=False)[0], 403)
        self.db.execute("UPDATE posts SET audience='close' WHERE id=?", (self.one,))
        self.db.commit()
        self.assertEqual(self.a.post_json(self.path, {"scope":"post"})[0], 404)
        for table in ("feed_hidden_posts", "feed_less"):
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0], 0)
