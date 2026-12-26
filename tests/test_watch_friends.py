"""Watch picker privacy, atomic delivery and access revocation."""
import json
from pathlib import Path
import unittest
from urllib.parse import quote
import test_watch_together as shared


class WatchFriendsTests(unittest.TestCase):
    path, reverse = shared.TogetherTests.path, shared.TogetherTests.reverse
    post, act, poll = shared.TogetherTests.post, shared.TogetherTests.act, shared.TogetherTests.poll

    def setUp(self):
        shared.TogetherTests.setUp(self)
        self.db.executemany("INSERT INTO follows VALUES(?,?,'2026')", (
            (self.ids[0], self.ids[1]), (self.ids[1], self.ids[0]), (self.ids[0], self.ids[2])))
        self.db.commit()
        self.invite = dict(action="invite", kind="clip", clip="sofia-feed", client_id="clip-once", from_watch=True)

    def friends(self, term=""):
        code, h, body = self.a.request("GET", "/api/watch/friends?q="+quote(term))
        self.assertEqual(code, 200, body)
        self.assertIn("no-store", h["cache-control"][0])
        return [f["username"] for f in json.loads(body)["friends"]]

    def test_picker_matches_ukrainian_names_and_literal_search(self):
        self.db.execute("UPDATE users SET display_name=? WHERE id=?", ("Марія Коваль", self.ids[1]))
        self.db.commit()
        for term in ("мАрІЯ", "КОВАЛЬ", "@ARCH"):
            self.assertEqual(self.friends(term), ["archive1"], term)
        for term in ("%", "_", "chive"):
            self.assertEqual(self.friends(term), [], term)

    def test_friends_eligibility_and_hidden_threads(self):
        self.assertEqual(self.friends(), ["archive1"])
        self.assertEqual(self.friends("other"), [])
        self.post(self.a, self.invite, 403, "/messages/archive2")
        self.db.execute("INSERT INTO dm_inbox(user_id,peer_id,hidden) VALUES(?,?,1)", self.ids[:2])
        self.db.commit()
        self.assertEqual(self.friends(), [])
        self.db.execute("DELETE FROM dm_inbox")
        self.db.execute("UPDATE users SET age_band='13-15' WHERE id=?", (self.ids[1],))
        self.db.commit()
        self.assertEqual(self.friends(), [])

    def test_missing_media_cannot_leave_invites(self):
        for invalid in ("../x", "post:0", "https://example.org/a.mp4", [], None):
            self.post(self.a, dict(self.invite, clip=invalid), 400)
        self.post(self.a, dict(self.invite, clip="post:9999"), 409)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0], 0)

    def test_block_retracts_clip_and_removes_last_friend(self):
        room = self.post(self.a, self.invite, 201)
        self.assertEqual(self.b.post_json("/users/archive0/block")[0], 200)
        self.assertEqual(self.friends(), [])
        self.act(self.a, room, "play", 403)
        self.act(self.b, room, "join", 403)
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_together").fetchone()[0], 0)

    def test_studio_countdown_and_idempotence(self):
        room = self.post(self.a, self.invite, 201)
        self.assertEqual(room["src"], "/static/sofia-feed.mp4")
        self.assertEqual(room["kind"], "clip")
        self.assertEqual(self.post(self.a, self.invite)["id"], room["id"])
        self.act(self.a, room, "play", 409)
        joined = self.act(self.b, room, "join")
        start = self.act(self.a, joined, "play", countdown=True)
        self.assertEqual(start["startsAt"] - start["now"], 2000)
        self.assertTrue(self.poll(self.b)["playing"])
        self.assertFalse(self.act(self.b, start, "pause")["playing"])

    def test_access_checked_for_both_and_revoked_after_invitation(self):
        name = "a"*32 + ".webm"
        media = Path(self.db.execute("PRAGMA database_list").fetchone()[2]).parent / "media"
        media.mkdir(exist_ok=True)
        (media / name).write_bytes(b"test")
        pid = self.db.execute("""INSERT INTO posts(author_id,media_kind,image_name,audience,edit_graph,created_at)
            VALUES(?,'video',?,'close',?,'2026')""", (self.ids[0], name, '{"trim_start":1,"speed":1.25}')).lastrowid
        self.db.commit()
        invite = dict(self.invite, clip=f"post:{pid}")
        self.post(self.a, invite, 409)
        self.db.execute("UPDATE posts SET audience='public' WHERE id=?", (pid,))
        self.db.commit()
        room = self.post(self.a, invite, 201)
        self.assertEqual(room["src"], "/media/" + name)
        self.assertEqual(room["trimStart"], 1)
        self.assertEqual(room["speed"], 1.25)
        self.db.execute("UPDATE posts SET audience='close' WHERE id=?", (pid,))
        self.db.commit()
        self.assertIsNone(self.poll(self.a))
        self.assertIsNone(self.poll(self.b))
        self.act(self.b, room, "join", 409)
        self.post(self.a, dict(self.invite, client_id="new"), 201)
