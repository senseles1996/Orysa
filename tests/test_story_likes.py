"""Private, per-story likes on a temporary instance with real HTTP sessions."""
import unittest

import test_chat_archive as archive


class StoryLikesTest(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp

    def story(self, audience="public"):
        with self.db:
            row = self.db.execute(
                "INSERT INTO stories(user_id,audience,created_at,expires_at) VALUES(?,?,?,?)",
                (self.ids[0], audience, archive.social_app.now_iso(), "2999-01-01"))
        return f"/stories/{row.lastrowid}"

    def test_set_like_is_idempotent_and_removed_with_story(self):
        story = self.story()
        path = story + "/like"
        self.assertEqual(self.b.post_json(path, {"liked": True}, csrf=False)[0], 403)
        self.assertEqual(self.b.post_json(path, {"liked": "false"})[0], 400)
        self.assertEqual(self.a.post_json(path, {"liked": True})[0], 404)
        for liked, total in [(True, 1), (True, 1), (False, 0), (False, 0), (True, 1)]:
            self.assertEqual(self.b.post_json(path, {"liked": liked})[0], 200)
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM story_likes").fetchone()[0], total)
        self.assertEqual(self.a.post_json(story + "/delete")[0], 200)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM story_likes").fetchone()[0], 0)
        self.assertEqual(self.b.post_json(path, {"liked": True})[0], 404)

    def test_like_rechecks_audience_blocks_and_expiry(self):
        path = self.story("close") + "/like"
        with self.db:
            self.db.execute("INSERT INTO close_friends VALUES(?,?,?)",
                            (self.ids[0], self.ids[1], archive.social_app.now_iso()))
        self.assertEqual(self.c.post_json(path, {"liked": True})[0], 404)
        self.assertEqual(self.b.post_json(path, {"liked": True})[0], 200)
        with self.db:
            self.db.execute("INSERT INTO blocks VALUES(?,?,?)",
                            (self.ids[0], self.ids[1], archive.social_app.now_iso()))
        self.assertEqual(self.b.post_json(path, {"liked": False})[0], 404)
        with self.db:
            self.db.execute("DELETE FROM blocks")
            self.db.execute("UPDATE stories SET expires_at='2000-01-01'")
        self.assertEqual(self.b.post_json(path, {"liked": True})[0], 404)
