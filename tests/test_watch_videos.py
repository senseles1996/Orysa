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
        self.assertEqual(self.ids(guest=True, limit=2, offset=1), [second, first])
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
