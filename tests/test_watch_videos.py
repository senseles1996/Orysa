"""Watch candidates, visibility and pagination against an isolated database."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import app


class WatchVideosTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.files = Path(tmp.name)
        db = str(self.files / "watch.db")
        app.init_db(db)
        self.conn = app.connect(db)
        self.addCleanup(self.conn.close)
        self.handler = app.SocialHandler.__new__(app.SocialHandler)
        self.handler.upload_dir = tmp.name
        self.handler._profile_pictures = {}
        self.stamp = app.now_iso()
        self.number = 0
        self.viewer, self.author, self.sharer = [
            self.conn.execute(
                "INSERT INTO users(username,display_name,password_hash,age_band,created_at)"
                " VALUES(?,?,'x','18+',?)", (name, name, self.stamp)).lastrowid
            for name in ("viewer", "author", "sharer")]

    def post(self, extension="mp4", author=None, original=None, group=None, missing=False):
        self.number += 1
        name = f"{self.number:032x}.{extension}" if extension else None
        if name and not missing:
            (self.files / name).write_bytes(b"fixture")
        return self.conn.execute(
            "INSERT INTO posts(author_id,body,media_kind,image_name,repost_of_id,group_id,created_at)"
            " VALUES(?,'Caption',?,?,?,?,?)",
            (author or self.author, "video" if extension in ("mp4", "webm") else "image",
             name, original, group, self.stamp)).lastrowid

    def ids(self, guest=False, **kwargs):
        posts, _ = self.handler._fetch_posts(
            self.conn, None if guest else self.viewer, video_only=True, **kwargs)
        return [p["id"] for p in posts]

    def test_filter_before_paging_and_ranking(self):
        self.conn.execute("INSERT INTO follows(follower_id,following_id,created_at) VALUES(?,?,?)",
                          (self.viewer, self.author, self.stamp))
        first = self.post()
        second = self.post("webm")
        for _ in range(35):
            self.post("jpg")
            self.post(None)
            self.post(missing=True)
        third = self.post()
        for mode in ("latest", "following"):
            self.assertEqual(self.ids(mode=mode, limit=2), [third, second])
            self.assertEqual(self.ids(mode=mode, limit=2, offset=2), [first])
        self.assertCountEqual(self.ids(mode="foryou"), [first, second, third])
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_views").fetchone())
        self.handler._confirm_feed_views(self.conn, self.viewer, [
            {"id": pid, "receipt": token} for pid, token in self.handler._feed_views.items()])
        self.assertEqual(self.ids(guest=True, limit=2, offset=1), [second, first])
        self.assertFalse(self.handler._feed_views)
        views = self.conn.execute("SELECT post_id FROM post_views").fetchall()
        self.assertCountEqual([x[0] for x in views], [first, second, third])
        self.assertEqual(len(self.handler._fetch_posts(self.conn, self.viewer)[0]), 50)

    def test_recheck_reposts_after_access_changes(self):
        original = self.post()
        shared = self.post(None, self.sharer, original)
        self.post("jpg", self.sharer, original)
        self.assertEqual(self.ids(guest=True), [shared, original])
        self.conn.execute("UPDATE users SET is_private=1 WHERE id=?", (self.author,))
        self.assertEqual(self.ids(), [])
        self.assertEqual(self.ids(guest=True), [])
        self.conn.execute("INSERT INTO follows(follower_id,following_id,created_at) VALUES(?,?,?)",
                          (self.viewer, self.author, self.stamp))
        self.assertEqual(self.ids(), [shared, original])
        self.conn.execute("INSERT INTO blocks(blocker_id,blocked_id,created_at) VALUES(?,?,?)",
                          (self.author, self.viewer, self.stamp))
        self.assertEqual(self.ids(), [])
        self.conn.execute("DELETE FROM posts WHERE id=?", (original,))
        self.assertEqual(self.ids(guest=True), [])

    def test_group_media_and_unpublished_clips(self):
        group = self.conn.execute(
            "INSERT INTO groups(slug,name,owner_id,created_at) VALUES('group','Group',?,?)",
            (self.author, self.stamp)).lastrowid
        clip = self.post(group=group)
        self.post(None, self.sharer, clip)
        self.conn.execute("UPDATE posts SET status='draft' WHERE id=?", (self.post(author=self.viewer),))
        self.conn.execute("UPDATE posts SET held=1 WHERE id=?", (self.post(),))
        self.assertEqual(self.ids(guest=True), [])
        self.assertEqual(self.ids(), [clip])
        self.conn.execute("UPDATE groups SET privacy='private' WHERE id=?", (group,))
        self.assertEqual(self.ids(), [])
        self.conn.execute("INSERT INTO group_members(group_id,user_id,joined_at) VALUES(?,?,?)",
                          (group, self.viewer, self.stamp))
        self.assertEqual(self.ids(), [clip])

    def test_watch_moods_respect_visibility_and_age(self):
        ocean = self.post()
        music = self.post()
        hidden = self.post(author=self.sharer)
        self.conn.execute("UPDATE users SET is_private=1 WHERE id=?", (self.sharer,))
        self.conn.execute("UPDATE posts SET body='#Карпати і природа' WHERE id IN (?, ?)",
                          (ocean, hidden))
        self.conn.execute("UPDATE posts SET body='#Dance music' WHERE id=?", (music,))
        self.conn.execute("UPDATE users SET age_band='16-17' WHERE id=?", (self.viewer,))
        self.assertEqual(self.ids(mode="foryou", mood="calm"), [ocean, music])
        self.assertEqual(self.ids(mode="foryou", mood="energy"), [music, ocean])
        self.assertEqual(self.ids(mode="latest", mood="calm"), [music, ocean])
        self.conn.execute("UPDATE users SET age_band='18+' WHERE id=?", (self.viewer,))
        self.conn.execute("INSERT INTO user_prefs(user_id, personalization) VALUES (?,0)", (self.viewer,))
        self.assertEqual(self.ids(mode="foryou", mood="calm"), [ocean, music])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM post_impressions").fetchone()[0], 0)

    def test_mood_stream_keeps_the_ordinary_queue(self):
        ids = [self.post() for _ in range(12)]
        self.conn.execute("UPDATE posts SET body='Космос і наука' WHERE id=?", (ids[0],))
        first = self.ids(mode="foryou", limit=5, lookahead=True)
        second = self.ids(mode="foryou", mood="curious", limit=5, lookahead=True)
        self.assertEqual(second[0], ids[0])
        for start, mood in [(first, ""), (second, "curious")]:
            more = self.ids(mode="foryou", mood=mood, limit=5, offset=4, lookahead=True)
            self.assertFalse(set(start[:4]).intersection(more))
        modes = self.conn.execute("SELECT DISTINCT mode FROM post_deliveries").fetchall()
        self.assertCountEqual([row[0] for row in modes], ["watch", "watch_mix"])

    def test_mood_reaches_past_the_fresh_page(self):
        curious = self.post()
        self.conn.execute("UPDATE posts SET body='Космос і наука' WHERE id=?", (curious,))
        for _ in range(60):
            self.post()
        self.assertEqual(self.ids(guest=True, mode="foryou", mood="curious", limit=5)[0], curious)
        self.assertEqual(self.ids(mode="foryou", mood="curious", limit=5)[0], curious)
        ordinary = self.ids(guest=True, mode="foryou", mood="curious", limit=5, offset=1)
        self.assertNotIn(curious, ordinary)
