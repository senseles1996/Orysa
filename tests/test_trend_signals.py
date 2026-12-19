"""Distinct activity for canonical topics and cache invalidation across workers."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app


class TrendSignals(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = str(Path(tmp.name) / "trends.db")
        app.init_db(path)
        self.db = app.connect(path)
        self.reader = app.connect(path)
        self.addCleanup(self.db.close)
        self.addCleanup(self.reader.close)
        self.handler = object.__new__(app.SocialHandler)
        self.now = app.now_iso()
        with self.db:
            for i in range(10, 19):
                self.db.execute(
                    "INSERT INTO users(id, username, display_name, password_hash, age_band, created_at) "
                    "VALUES(?, ?, 'Test', '!', '18+', ?)", (i, "trend_"+str(i), self.now))
            self.db.execute("UPDATE users SET is_private=1 WHERE id=16")
            self.db.execute("UPDATE users SET age_band='16-17' WHERE id=17")
            self.db.execute("UPDATE users SET banned_until=datetime('now','+1 hour') WHERE id=18")

    def publish(self, author, *tags, when=None):
        post = self.db.execute("INSERT INTO posts(author_id, body, created_at) VALUES (?, 'text', ?)",
                               (author, when or self.now)).lastrowid
        self.db.executemany("INSERT INTO post_tags VALUES (?,?)", [(post, t) for t in tags])
        return post

    def act(self, user, post, when=None):
        self.db.execute("INSERT INTO comments(post_id,author_id,body,created_at) VALUES(?,?,'ok',?)",
                        (post, user, when or self.now))
        self.db.execute("INSERT INTO bookmarks(user_id,post_id,created_at) VALUES(?,?,?)",
                        (user, post, when or self.now))

    def read(self):
        return self.handler._trending_tags(self.reader)

    def test_count_each_post_and_each_person_once_per_role(self):
        old = "2000-01-01T00:00:00+00:00"
        with self.db:
            first = self.publish(10, "dawn", "світанок")
            second = self.publish(10, "світанок")
            self.publish(11, "dawn")
            self.act(10, first)
            self.act(12, first)
            self.act(12, second)
            self.act(13, first, old)
            self.act(14, self.publish(10, "dawn", when=old))
            for i in (16, 17, 18):
                self.act(i, first)
                self.act(15, self.publish(i, "dawn"))
        self.assertEqual(self.read(), [dict(tag="світанок", uses=3, people=2,
                                          commenters=1, savers=1, score=6)])

    def test_warm_snapshot_does_not_expose_newly_private_activity(self):
        with self.db:
            post = self.publish(10, "travel")
            self.act(11, post)
        self.assertEqual(self.read()[0]["score"], 5)
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=11")
        self.assertEqual(self.read()[0]["score"], 1)
        for change in ("held=1", "audience='close'", "status='draft'"):
            with self.db:
                self.db.execute("UPDATE posts SET "+change+" WHERE id=?", (post,))
            self.assertEqual(self.read(), [])
            with self.db:
                self.db.execute("UPDATE posts SET held=0,audience='public',status='published' WHERE id=?", (post,))
            self.assertEqual(len(self.read()), 1)
        with self.db:
            self.db.execute("DELETE FROM posts WHERE id=?", (post,))
        self.assertEqual(self.read(), [])

    def test_empty_snapshot_hits_cache_and_accepts_new_posts(self):
        self.assertEqual(self.read(), [])
        with patch.object(app.SocialHandler, "_write_trends", side_effect=AssertionError("rebuilt")):
            self.assertEqual(self.read(), [])
        with self.db:
            self.publish(12, "art")
        self.assertEqual(len(self.read()), 1)
        with self.db:
            self.db.execute("UPDATE trend_snapshot SET computed_at=datetime('now','-2 minutes')")
        with patch.object(app.SocialHandler, "_write_trends",
                          wraps=app.SocialHandler._write_trends) as compute:
            self.assertEqual(len(self.read()), 1)
            compute.assert_called_once()

    def test_caller_can_roll_back_a_refresh(self):
        with self.db:
            self.publish(10, "fashion")
        baseline = self.read()
        self.db.execute("UPDATE users SET is_private=1 WHERE id=10")
        self.assertEqual(app.SocialHandler.refresh_trend_aggregates(self.db), 0)
        self.db.rollback()
        self.assertEqual(self.read(), baseline)


if __name__ == "__main__":
    unittest.main()
