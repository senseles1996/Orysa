"""Public clip landing and isolated, opt-in watch link experiments."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from e2e.watch_link_lab import TTL_SECONDS, enable
from test_app import Client, social_app
import test_watch_friends as friends


class WatchLinkTests(unittest.TestCase):
    path, reverse = friends.WatchFriendsTests.path, friends.WatchFriendsTests.reverse
    post = friends.WatchFriendsTests.post

    def setUp(self):
        # Capture the fixture's disposable server to opt in only selected tests.
        make_server = social_app.make_server

        def capture(*args, **kwargs):
            self.server = make_server(*args, **kwargs)
            return self.server

        with patch.object(social_app, "make_server", capture):
            friends.WatchFriendsTests.setUp(self)
        self.guest = Client(self.a.port)
        self.now = 1000
        media = Path(self.db.execute("PRAGMA database_list").fetchone()[2]).parent / "media"
        media.mkdir(exist_ok=True)
        self.file = media / ("b" * 32 + ".webm")
        self.file.write_bytes(b"fixture")
        self.caption = "Caption hidden from the public invite"
        with self.db:
            self.pid = self.db.execute("""
                INSERT INTO posts(author_id,body,media_kind,image_name,created_at)
                VALUES(?,?,'video',?,'2026')
            """, (self.ids[0], self.caption, self.file.name)).lastrowid
        self.clip = f"post:{self.pid}"

    def enable_lab(self):
        enable(self.server, clock=lambda: self.now)

    def shareable(self, client, clip=None):
        code, headers, raw = client.request("GET", "/api/watch/friends?clip=" + (clip or self.clip))
        self.assertEqual(code, 200, raw)
        self.assertIn("no-store", headers["cache-control"][0])
        return json.loads(raw)["shareable"]

    def landing(self, client, status=200, value=None):
        code, headers, html = client.request("GET", "/watch?clip=" + str(self.pid if value is None else value))
        self.assertEqual(code, status, html[:150])
        self.assertIn("no-store", headers["cache-control"][0])
        if client is self.guest or status != 200:
            for private in (self.caption, self.file.name, "archive0", "Archive 0"):
                self.assertNotIn(private, html)
        if status == 200:
            self.assertIn("watch-link-card", html)
            if client is self.guest:
                self.assertIn(f'/login#watch={self.pid}', html)
                self.assertIn(f'/watch?clip={self.pid}&amp;play=1', html)

    def link(self, client, action, status=200, **fields):
        code, headers, raw = client.post_json("/api/watch/link", {"action": action, "clip": self.clip, **fields})
        self.assertEqual(code, status, raw[:150])
        if status == 200:
            self.assertIn("no-store", headers["cache-control"][0])
            data = json.loads(raw)
            self.assertIs(data["ok"], True)
            return data

    def send(self, token, status):
        return self.post(self.b, dict(self.invite, clip=self.clip, watch_link=token), status)

    def test_public_page_is_generic_and_lab_is_off_by_default(self):
        self.assertIs(self.shareable(self.a), True)
        self.assertIs(self.shareable(self.b), False)
        self.assertIs(self.shareable(self.a, "sofia-feed"), False)
        self.landing(self.guest)
        self.link(self.a, "create", 404)
        self.send("invalid", 403)

    def test_malformed_and_missing_clips_do_not_fall_back_to_feed(self):
        for value in ("", "0", "-1", "99999999", "1x", "9" * 60, f"{self.pid}&clip={self.pid}", f"{self.pid}&clip="):
            with self.subTest(value=value):
                self.landing(self.guest, 404, value)
        self.file.unlink()
        self.landing(self.guest, 404)
        self.assertIs(self.shareable(self.a), False)

    def test_player_rechecks_access_and_opens_only_the_requested_clip(self):
        url = f"/watch?clip={self.pid}&play=1"
        code, _, html = self.guest.request("GET", url)
        self.assertEqual(code, 200)
        self.assertIn(f'id="slide-{self.pid}"', html)
        self.assertIn(self.file.name, html)
        self.assertEqual(html.count('class="slide"'), 1)
        with self.db:
            self.db.execute("UPDATE posts SET audience='close' WHERE id=?", (self.pid,))
        for client in (self.a, self.b, self.guest):
            code, _, html = client.request("GET", url)
            self.assertEqual(code, 404)
            self.assertNotIn(self.file.name, html)
            self.assertNotIn(self.caption, html)

    def test_public_eligibility_is_stricter_than_owner_access(self):
        for table, field, denied, allowed, key in (
            ("posts", "held", 1, 0, self.pid),
            ("posts", "status", "draft", "published", self.pid),
            ("posts", "audience", "close", "public", self.pid),
            ("posts", "media_kind", "image", "video", self.pid),
            ("posts", "repost_of_id", self.pid, None, self.pid),
            ("users", "is_private", 1, 0, self.ids[0]),
            ("users", "age_band", "16-17", "18+", self.ids[0]),
        ):
            with self.subTest(field=field):
                sql = f"UPDATE {table} SET {field}=? WHERE id=?"
                with self.db:
                    self.db.execute(sql, (denied, key))
                try:
                    self.assertIs(self.shareable(self.a), False)
                    self.landing(self.guest, 404)
                finally:
                    with self.db:
                        self.db.execute(sql, (allowed, key))

    def test_only_explicit_invite_delivers_a_message(self):
        self.enable_lab()
        self.link(self.b, "create", 403)
        payload = {"action": "create", "clip": self.clip}
        self.assertEqual(self.a.post_json("/api/watch/link", payload, csrf=False)[0], 403)
        token = self.link(self.a, "create")["token"]
        self.assertTrue(token)
        self.assertIsNone(self.link(self.c, "check", token=token)["peer"])
        self.assertEqual(self.link(self.b, "check", token=token)["peer"], "archive0")
        wrong = ("x" if token[0] != "x" else "y") + token[1:]
        self.link(self.b, "check", 403, token=wrong)
        self.send(wrong, 403)
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 0)
        room = self.send(token, 201)
        self.assertEqual(room["clip"], self.clip)
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 1)

    def test_valid_code_does_not_replace_follow_or_age_checks(self):
        self.enable_lab()
        token = self.link(self.a, "create")["token"]
        self.post(self.c, dict(self.invite, clip=self.clip, watch_link=token), 403, self.reverse)
        with self.db:
            self.db.execute("UPDATE users SET age_band='16-17' WHERE id=?", (self.ids[1],))
        self.assertIsNone(self.link(self.b, "check", token=token)["peer"])
        self.send(token, 403)
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 0)

    def test_replacement_invalidates_old_code_and_is_scoped_to_one_clip(self):
        self.enable_lab()
        old = self.link(self.a, "create")["token"]
        token = self.link(self.a, "create")["token"]
        self.link(self.b, "check", 403, token=old)
        self.send(old, 403)
        other = self.file.with_name("c" * 32 + ".webm")
        other.write_bytes(b"fixture")
        with self.db:
            pid = self.db.execute("""
                INSERT INTO posts(author_id,media_kind,image_name,created_at)
                VALUES(?,'video',?,'2026')
            """, (self.ids[0], other.name)).lastrowid
        self.link(self.b, "check", 403, clip=f"post:{pid}", token=token)
        self.post(self.b, dict(self.invite, clip=f"post:{pid}", watch_link=token), 403)
        self.assertEqual(self.link(self.b, "check", token=token)["peer"], "archive0")

    def test_revocation_and_expiry_leave_public_video_available(self):
        self.enable_lab()
        token = self.link(self.a, "create")["token"]
        self.link(self.b, "revoke", 403, token=token)
        self.link(self.a, "revoke", token=token)
        self.link(self.b, "check", 403, token=token)
        self.send(token, 403)
        self.landing(self.guest)
        token = self.link(self.a, "create")["token"]
        self.now += TTL_SECONDS - 1
        self.assertEqual(self.link(self.b, "check", token=token)["peer"], "archive0")
        self.now += 1
        self.link(self.b, "check", 403, token=token)
        self.send(token, 403)
        self.landing(self.guest)

    def test_public_access_rechecked_after_audience_change(self):
        self.enable_lab()
        token = self.link(self.a, "create")["token"]
        with self.db:
            self.db.execute("UPDATE posts SET audience='close' WHERE id=?", (self.pid,))
        self.link(self.a, "create", 403)
        self.link(self.b, "check", 403, token=token)
        self.send(token, 403)
        self.landing(self.guest, 404)

    def test_block_overrides_link_for_signed_in_viewer(self):
        self.enable_lab()
        token = self.link(self.a, "create")["token"]
        self.assertEqual(self.b.post_json("/users/archive0/block")[0], 200)
        self.landing(self.b, 404)
        self.link(self.b, "check", 403, token=token)
        self.send(token, 403)
