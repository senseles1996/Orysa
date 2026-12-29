"""Request-local label caching, avatar escaping and feed impression accounting."""
import json
import sqlite3
import unittest
from unittest.mock import patch

from test_app import social_app as app


class Rendering(unittest.TestCase):
    def setUp(self):
        self.handler = object.__new__(app.SocialHandler)
        self.handler.path = "/"

    def test_translations_expire_on_the_next_keepalive_request(self):
        h = self.handler
        def render(*args):
            h._language = lambda: "uk"
            self.values = [h._p("Знайти") for _ in range(3)]
            self.values.extend(h._t("feed", lang) for lang in ("uk", "en", "uk"))
        h._route = render
        with patch.object(app.i18n, "translate", side_effect=lambda key, lang: lang), \
                patch.object(app.i18n, "phrase", side_effect=["<one>", "<two>"]) as phrase:
            for expected in ("&lt;one&gt;", "&lt;two&gt;"):
                h._dispatch("GET")
                self.assertEqual(self.values, [expected] * 3 + ["uk", "en", "uk"])
            self.assertEqual(phrase.call_count, 2)

    def test_default_and_custom_avatar_have_identical_encoding_rules(self):
        self.handler._profile_pictures = {}
        for value in (None, "", "{}", "invalid", '{"top_color":"#3b6fd4"}'):
            row = dict(display_name="Ana", username="ana", avatar_config=value)
            expected = app.esc(json.dumps(app.avatar_config_of(row)))
            self.assertIn(f'data-avatar-mini="{expected}"', self.handler._mini_avatar(row))

    def test_view_batches_ignore_own_posts_and_repeats(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE post_views(post_id,viewer_id,viewed_on,"
                   "UNIQUE(post_id,viewer_id,viewed_on))")
        posts = [dict(id=i, author_id=1 if i == 300 else 2) for i in range(605)]
        sql = []
        db.set_trace_callback(sql.append)
        with patch.object(app, "now_iso", return_value="2026-12-29T01:00:00"):
            for user in (None, 1, 1):
                self.handler._record_views(db, posts, user)
        self.assertEqual(sum(q.startswith("INSERT") for q in sql), 6)
        self.assertEqual(db.execute("SELECT COUNT(*), SUM(post_id=300) FROM post_views").fetchone(), (604, 0))
        self.assertEqual(db.execute("PRAGMA busy_timeout").fetchone()[0], 5000)
