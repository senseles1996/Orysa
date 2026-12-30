"""Ranked feed continuity, account isolation and control over recommendations."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, timezone
import unittest

import app
import reco


class RecommendationTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.files = Path(tmp.name)
        db = str(self.files / "recommend.db")
        app.init_db(db)
        self.conn = app.connect(db)
        self.addCleanup(self.conn.close)
        self.handler = app.SocialHandler.__new__(app.SocialHandler)
        self.handler.upload_dir = tmp.name
        self.handler._profile_pictures = {}
        self.stamp = app.now_iso()
        self.viewer, self.a, self.b, self.c = [
            self.conn.execute(
                "INSERT INTO users(username,display_name,password_hash,age_band,created_at)"
                " VALUES(?,?,'x','18+',?)", (name, name, self.stamp)).lastrowid
            for name in ("audience", "alps", "ocean", "rain")]
        self.seq = 0

    def post(self, author):
        self.seq += 1
        name = f"{self.seq:032x}.webm"
        (self.files / name).write_bytes(b"test")
        return self.conn.execute(
            "INSERT INTO posts(author_id,body,media_kind,image_name,created_at)"
            " VALUES(?,'Clouds','video',?,?)", (author, name, self.stamp)).lastrowid

    def feed(self, viewer=None, **kwargs):
        rows, _ = self.handler._fetch_posts(self.conn, viewer or self.viewer, mode="foryou", **kwargs)
        return [p["id"] for p in rows]

    def test_untagged_interest_helps_other_clips_by_same_author_only_for_that_viewer(self):
        source = self.post(self.a)
        target = self.post(self.a)
        latest = self.post(self.b)
        self.handler._learn_interests(self.conn, self.viewer, source, 1.0)
        self.assertEqual(self.feed(limit=1, video_only=True), [target])
        self.assertEqual(self.feed(self.c, limit=1), [latest])
        self.conn.execute("INSERT INTO feed_less VALUES(?,?,?)", (self.viewer, self.a, self.stamp))
        self.assertEqual(self.feed(), [latest])

    def test_no_learning_on_own_posts_minors_or_disabled_accounts(self):
        own = self.post(self.viewer)
        clip = self.post(self.a)
        self.handler._learn_interests(self.conn, self.viewer, own, 1)
        self.conn.execute("UPDATE users SET age_band='13-15' WHERE id=?", (self.b,))
        self.conn.execute("INSERT INTO user_prefs(user_id,personalization) VALUES(?,0)", (self.c,))
        for viewer in (self.b, self.c):
            self.handler._learn_interests(self.conn, viewer, clip, 1)
            self.feed(viewer)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM post_impressions").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM user_interests").fetchone()[0], 0)

    def test_a_new_signal_fades_the_stored_interest_first(self):
        clip = self.post(self.a)
        self.handler._learn_interests(self.conn, self.viewer, clip, 4.0)
        old = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
        self.conn.execute(
            "UPDATE user_interests SET weight = 4, updated_at = ? WHERE user_id = ?",
            (old, self.viewer))
        self.handler._learn_interests(self.conn, self.viewer, clip, 1.0)
        weight = self.conn.execute(
            "SELECT weight FROM user_interests WHERE user_id = ? AND kind = 'author'",
            (self.viewer,)).fetchone()[0]
        self.assertAlmostEqual(weight, reco.decay(4.0, 60) + 1.0, places=2)
        self.assertLess(weight, 4.0)

    def test_one_post_teaches_each_action_once(self):
        clip = self.post(self.a)
        self.handler._learn_interests(self.conn, self.viewer, clip, 0.3, "like")
        self.handler._learn_interests(self.conn, self.viewer, clip, 0.3, "like")
        weight = self.conn.execute(
            "SELECT weight FROM user_interests WHERE user_id = ? AND kind = 'author'",
            (self.viewer,)).fetchone()[0]
        self.assertAlmostEqual(weight, 0.3, places=2)
        self.handler._learn_interests(self.conn, self.viewer, clip, 1.0, "save")
        weight = self.conn.execute(
            "SELECT weight FROM user_interests WHERE user_id = ? AND kind = 'author'",
            (self.viewer,)).fetchone()[0]
        self.assertAlmostEqual(weight, 1.3, places=2)

    def test_a_block_drops_the_notification(self):
        app.SocialHandler._notify(self.conn, self.viewer, self.a, "like")
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM notifications").fetchone()[0], 1)
        self.conn.execute(
            "INSERT INTO blocks (blocker_id, blocked_id, created_at) VALUES (?, ?, ?)",
            (self.viewer, self.a, self.stamp))
        app.SocialHandler._notify(self.conn, self.viewer, self.a, "comment")
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM notifications").fetchone()[0], 1)

    def test_pages_do_not_skip_after_demotion_or_log_lookahead(self):
        clips = {self.post(a) for a in (self.a, self.b, self.c, self.viewer) * 4}
        delivered = []
        for offset in (0, 5, 10, 15):
            batch = self.feed(limit=6, lookahead=True, offset=offset, video_only=True)
            self.assertEqual(len(batch), min(6, 16 - offset))
            delivered.extend(batch[:5])
            records = self.conn.execute(
                "SELECT post_id FROM post_deliveries WHERE mode='watch' ORDER BY position").fetchall()
            self.assertEqual([p[0] for p in records], delivered)
            if not offset:
                self.assertFalse(self.conn.execute(
                    "SELECT 1 FROM post_views WHERE post_id=?", (batch[5],)).fetchone())
                self.feed(limit=3)  # opening the general stream must not reset Watch
        self.assertCountEqual(delivered, clips)
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_impressions").fetchone())
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_views").fetchone())

    def test_refresh_prefers_unseen_but_still_fills_a_short_feed(self):
        ids = {self.post(a) for a in [self.a, self.b, self.c]}
        first = set(self.feed(limit=2))
        self.assertEqual(set(self.feed(limit=2)), first)
        self.handler._confirm_feed_views(self.conn, self.viewer, [
            {"id": post, "receipt": self.handler._feed_views[post]} for post in first])
        second = self.feed(limit=2)
        self.assertEqual(len(second), 2)
        self.assertEqual({second[0]}, ids - first)

    def test_confirmation_checks_account_expiry_and_current_access(self):
        clip, other, own = self.post(self.a), self.post(self.b), self.post(self.viewer)
        self.feed(video_only=True)
        tokens = self.handler._feed_views
        def send(user, post, token):
            self.conn.commit()
            self.handler._confirm_feed_views(self.conn, user, [{"id":post, "receipt":tokens[token]}])
        send(self.c, clip, clip)
        send(self.viewer, clip, other)
        send(self.viewer, own, own)
        self.conn.execute("UPDATE posts SET held=1 WHERE id=?", (clip,))
        send(self.viewer, clip, clip)
        self.conn.execute("UPDATE post_deliveries SET created_at='2000-01-01' WHERE post_id=?", (other,))
        send(self.viewer, other, other)
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_impressions").fetchone())
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_views").fetchone())
        self.conn.execute("UPDATE posts SET held=0 WHERE id=?", (clip,))
        for _ in range(2):
            send(self.viewer, clip, clip)
        rows = self.conn.execute("SELECT post_id, mode FROM post_impressions").fetchall()
        self.assertEqual([tuple(r) for r in rows], [(clip, "watch")])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM post_views").fetchone()[0], 1)

    def test_confirmation_rechecks_consent_and_age(self):
        clip = self.post(self.a)
        self.feed()
        message = [{"id": clip, "receipt": self.handler._feed_views[clip]}]
        self.conn.execute("INSERT INTO user_prefs(user_id,personalization) VALUES(?,0)", (self.viewer,))
        self.conn.commit()
        self.handler._confirm_feed_views(self.conn, self.viewer, message)
        self.conn.execute("UPDATE users SET age_band='16-17' WHERE id=?", (self.viewer,))
        self.conn.execute("UPDATE user_prefs SET personalization=1 WHERE user_id=?", (self.viewer,))
        self.conn.commit()
        self.handler._confirm_feed_views(self.conn, self.viewer, message)
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_impressions").fetchone())
        self.assertFalse(self.conn.execute("SELECT 1 FROM post_views").fetchone())
        self.feed()
        self.assertFalse(self.handler._feed_views)

    def test_links_are_found_in_original_text_before_html_escaping(self):
        rendered = app.linkify_hashtags("М'ята <em> & #Київ @Orysa '")
        self.assertNotIn("/tags/x27", rendered)
        self.assertIn("М&#x27;ята &lt;em&gt; &amp;", rendered)
        self.assertIn(">#Київ</a>", rendered)
        self.assertIn('href="/profile/orysa">@Orysa</a>', rendered)
        self.assertEqual(rendered.count("<a "), 2)

    def test_diversity_after_ten_slots_and_single_author_fallback(self):
        posts = [reco.Post(i, i % 6, 0, likes=1000 if i % 6 == 1 else 1) for i in range(36)]
        ranked = reco.rank(reco.UserProfile(), posts, limit=22)
        authors = [p.author_id for p, _, _ in ranked]
        self.assertTrue(all(a != b for a, b in zip(authors, authors[1:])))
        self.assertLessEqual(max(authors[i:i+10].count(1) for i in range(13)), 2)
        one = [p for p in posts if p.author_id == 1]
        self.assertEqual(len(reco.rank(reco.UserProfile(), one)), len(one))

    def test_following_lifts_a_close_friend_without_strangers(self):
        close = reco.Post(1, 7, age_hours=20)
        newer = reco.Post(2, 8, age_hours=0.5)
        stale_close = reco.Post(3, 7, age_hours=80)
        ranked = reco.rank_following([newer, close, stale_close], close_ids={7}, limit=3)
        self.assertEqual([post.id for post, _ in ranked], [1, 2, 3])
        self.assertEqual(ranked[0][1], "Близький друг")
        self.assertEqual(ranked[1][1], "Свіжий допис")

    def test_gifts_never_influence_score_order_or_explanations(self):
        gifted = self.post(self.a)
        plain = self.post(self.b)
        before = self.feed()
        self.assertCountEqual(before, [gifted, plain])
        self.conn.execute(
            "INSERT INTO gifts(sender_id,recipient_id,field,value,created_at)"
            " VALUES(?,?,?,?,?)",
            (self.viewer, self.a, "top", "hoodie", self.stamp))
        self.conn.commit()
        self.assertEqual(self.feed(), before)
        user = reco.UserProfile(tag_weights={"dance": 4})
        bought = reco.Post(1, 1, 5, gifts=40, impressions=20)
        self.assertEqual(reco.score(user, bought), reco.score(user, reco.Post(1, 1, 5, impressions=20)))
        self.assertNotIn("gifts", reco.score(user, bought)[1])
        cared = reco.Post(2, 2, 5, tags={"dance"})
        order = [post.id for post, _, _ in reco.rank(user, [bought, cared])]
        self.assertEqual(order[0], 2)

    def test_following_split_keeps_both_arms_to_people_you_follow(self):
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        older = (now - timedelta(hours=20)).isoformat()
        newer = (now - timedelta(minutes=30)).isoformat()
        close_post = self.conn.execute(
            "INSERT INTO posts(author_id,body,created_at) VALUES(?,?,?)",
            (self.a, "close", older)).lastrowid
        fresh_post = self.conn.execute(
            "INSERT INTO posts(author_id,body,created_at) VALUES(?,?,?)",
            (self.b, "fresh", newer)).lastrowid
        stranger = self.conn.execute(
            "INSERT INTO posts(author_id,body,created_at) VALUES(?,?,?)",
            (self.c, "stranger", newer)).lastrowid
        for author in (self.a, self.b):
            self.conn.execute(
                "INSERT INTO follows(follower_id,following_id,created_at)"
                " VALUES(?,?,?)", (self.viewer, author, self.stamp))
        self.conn.execute(
            "INSERT INTO close_friends(owner_id,friend_id,created_at)"
            " VALUES(?,?,?)", (self.viewer, self.a, self.stamp))
        other = self.conn.execute(
            "INSERT INTO users(username,display_name,password_hash,age_band,created_at)"
            " VALUES('other','other','x','18+',?)", (self.stamp,)).lastrowid
        for author in (self.a, self.b):
            self.conn.execute(
                "INSERT INTO follows(follower_id,following_id,created_at)"
                " VALUES(?,?,?)", (other, author, self.stamp))
        self.conn.execute(
            "INSERT INTO close_friends(owner_id,friend_id,created_at)"
            " VALUES(?,?,?)", (other, self.a, self.stamp))
        self.conn.execute(
            "INSERT INTO experiment_assignments"
            " (experiment,user_id,variant,assigned_at) VALUES(?,?,?,?)",
            ("following_closeness", self.viewer, "a", self.stamp))
        self.conn.execute(
            "INSERT INTO experiment_assignments"
            " (experiment,user_id,variant,assigned_at) VALUES(?,?,?,?)",
            ("following_closeness", other, "b", self.stamp))
        self.conn.commit()

        def following(viewer):
            rows, _ = self.handler._fetch_posts(
                self.conn, viewer, mode="following")
            return [row["id"] for row in rows]

        self.assertEqual(following(self.viewer), [fresh_post, close_post])
        self.assertEqual(following(other)[0], close_post)
        self.assertNotIn(stranger, following(self.viewer) + following(other))
