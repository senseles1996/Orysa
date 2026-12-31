"""Attribution is resolved by the server and respects access to source messages."""
import json
from pathlib import Path
import unittest

import test_chat_archive as archive


class ChatAuthorTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp

    def send(self, client, endpoint, text, **fields):
        status, _, raw = client.post_json(endpoint, {"body": text, **fields})
        self.assertEqual(status, 201, raw[:500])
        return json.loads(raw)

    def poll(self, client, peer):
        code, _, raw = client.request("GET", f"/messages/{peer}/poll?after=0")
        self.assertEqual(code, 200, raw[:500])
        return json.loads(raw)["messages"]

    def test_quote_after_ack_poll_reload_and_personal_delete(self):
        # A matching display name must not select the wrong portrait.
        with self.db:
            self.db.execute("UPDATE users SET display_name='Archive 0' WHERE id=?", (self.ids[1],))
        mid = self.send(self.a, "/messages/archive1", "Привіт")["id"]
        reply = self.send(self.b, "/messages/archive0", "Вітаю", after=mid, reply_to=mid)
        self.assertEqual(reply["message"]["original_author"], "Archive 0")
        self.assertIs(reply["message"]["original_mine"], False)
        self.assertIs(self.poll(self.a, "archive1")[-1]["original_mine"], True)
        self.assertIn('data-quote-side="peer"', self.b.request("GET", "/messages/archive0")[2])
        self.assertIn('data-quote-side="self"', self.a.request("GET", "/messages/archive1")[2])
        self.assertEqual(self.poll(self.a, "archive1")[-1]["original_author"], "Archive 0")
        self.assertIn('class="quote-author" dir="auto">Archive 0<',
                      self.b.request("GET", "/messages/archive0")[2])
        self.assertEqual(self.b.post_json(f"/messages/archive0/{mid}/delete", {"scope": "me"})[0], 200)
        hidden = self.poll(self.b, "archive0")[-1]
        self.assertNotIn("original_author", hidden)
        self.assertNotIn("original_mine", hidden)
        self.assertEqual(self.poll(self.a, "archive1")[-1]["original_author"], "Archive 0")
        self.assertNotIn('quote-author', self.b.request("GET", "/messages/archive0")[2])

    def test_forwarding_retains_original_attribution_unless_private(self):
        a = self.send(self.a, "/messages/archive1", "На зв'язку")["id"]
        ref = {"kind": "direct", "id": a}
        b = self.send(self.b, "/messages/archive2", "На зв'язку", forward_from=ref)["id"]
        forwarded = self.poll(self.c, "archive1")[-1]
        self.assertIn("Archive 0", forwarded["forwarded"])
        self.assertEqual(forwarded["forwarded_initial"], "A")
        self.assertNotIn("forwarded_picture", forwarded)
        self.assertNotIn("forwarded_author_id", forwarded)
        self.assertNotIn("forward_from", forwarded)
        self.assertEqual(self.b.post_json(f"/messages/archive2/{b}/edit", {"body": "Підміна"})[0], 403)
        self.send(self.c, "/messages/archive0", "На зв'язку", forward_from={"kind": "direct", "id": b})
        self.assertIn("Archive 0", self.poll(self.a, "archive2")[-1]["forwarded"])
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.ids[0],))
        private = self.poll(self.c, "archive1")[-1]
        self.assertNotIn("Archive 0", private["forwarded"])
        self.assertNotIn("forwarded_initial", private)
        self.assertNotIn("forwarded_picture", private)
        self.assertNotIn("Archive 0", self.c.request("GET", "/messages/archive1")[2])

    def test_forward_uses_visible_chat_portrait_without_profile_photo(self):
        public = dict(archive.social_app.model_studio.DEFAULT, active=1, model=8)
        poster = "/static/portrait-15.webp"  # Existing public Iris resolves to Marta.
        with self.db:
            self.db.execute("INSERT INTO profile_models(user_id,settings,revision) VALUES(?,?,1)",
                            (self.ids[0], json.dumps(public)))
        mid = self.send(self.a, "/messages/archive1", "Разом")["id"]
        ack = self.send(self.b, "/messages/archive2", "Разом", after=0,
                        forward_from={"kind":"direct", "id":mid})
        self.assertEqual(ack["message"].get("forwarded_picture"), poster)
        self.assertEqual(self.poll(self.c, "archive1")[-1].get("forwarded_picture"), poster)
        self.assertIn(f'aria-hidden="true">A<img src="{poster}"',
                      self.c.request("GET", "/messages/archive1")[2])

        # A private face draft must never be approximated with a catalogue model.
        with self.db:
            self.db.execute("UPDATE profile_models SET settings=? WHERE user_id=?",
                            (json.dumps(dict(public, features=[1]*8)), self.ids[0]))
        self.assertNotIn("forwarded_picture", self.poll(self.c, "archive1")[-1])

        # The contact's own public pin follows the same rules as their chat header.
        image = "b" * 32 + ".webp"
        db_path = Path(self.db.execute("PRAGMA database_list").fetchone()[2])
        media = db_path.parent / "media"
        media.mkdir(exist_ok=True)
        (media / image).write_bytes(b"test")
        with self.db:
            self.db.execute("INSERT INTO posts(author_id,image_name,pinned,created_at) VALUES(?,?,1,?)",
                            (self.ids[0], image, archive.social_app.now_iso()))
        self.assertEqual(self.poll(self.c, "archive1")[-1].get("forwarded_picture"), "/media/"+image)
        with self.db:
            self.db.execute("UPDATE posts SET held=1 WHERE author_id=?", (self.ids[0],))
        self.assertNotIn("forwarded_picture", self.poll(self.c, "archive1")[-1])
        with self.db:
            self.db.execute("UPDATE posts SET held=0 WHERE author_id=?", (self.ids[0],))
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.ids[0],))
        self.assert_anonymous("/media/"+image)

    def test_forward_photo_on_ack_poll_reload_and_second_forward(self):
        revision = "c" * 32
        photo = f"/profile-photo/{revision}.jpg"
        with self.db:
            self.db.execute("INSERT INTO profile_photos VALUES(?,?,?)", (self.ids[0], revision, b"test"))
            self.db.execute("UPDATE users SET display_name=? WHERE id=?", ('яна <b>"&', self.ids[0]))
        mid = self.send(self.a, "/messages/archive1", "Текст")["id"]
        forwarded = self.send(self.b, "/messages/archive2", "Текст", after=0,
                              forward_from={"kind":"direct", "id":mid})
        received = self.poll(self.c, "archive1")[-1]
        for message in (forwarded["message"], received):
            self.assertEqual(message["forwarded_picture"], photo)
            self.assertEqual(message["forwarded_initial"], "Я")
            self.assertNotIn("archive0", json.dumps(message))
        html = self.c.request("GET", "/messages/archive1")[2]
        self.assertIn(f'class="forwarded-avatar" aria-hidden="true">Я<img src="{photo}"', html)
        self.assertIn('яна &lt;b&gt;&quot;&amp;', html)
        self.send(self.c, "/messages/archive0", "Текст",
                  forward_from={"kind":"direct", "id":forwarded["id"]})
        self.assertEqual(self.poll(self.a, "archive2")[-1]["forwarded_picture"], photo)
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.ids[0],))
        self.assert_anonymous(photo)
        with self.db:
            self.db.execute("UPDATE users SET is_private=0 WHERE id=?", (self.ids[0],))
        self.assertEqual(self.a.post_json("/users/archive2/block")[0], 200)
        self.assert_anonymous(photo)
        with self.db:
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("DELETE FROM users WHERE id=?", (self.ids[0],))
        self.assert_anonymous(photo)

    def assert_anonymous(self, photo):
        received = self.poll(self.c, "archive1")[-1]
        self.assertNotIn("forwarded_picture", received)
        self.assertNotIn("forwarded_initial", received)
        self.assertNotIn("яна", received["forwarded"])
        html = self.c.request("GET", "/messages/archive1")[2]
        self.assertNotIn(photo, html)
        self.assertNotIn('class="forwarded-avatar"', html)
        self.assertNotIn("яна", html)

    def test_no_forging_or_forwarding_somebody_elses_or_hidden_message(self):
        mid = self.send(self.a, "/messages/archive1", "Текст")["id"]
        forged = {"body": "Текст", "forward_from": {"kind": "direct", "id": mid}}
        self.assertEqual(self.c.post_json("/messages/archive1", forged)[0], 404)
        self.assertEqual(self.b.post_json("/messages/archive2", dict(forged, body="Підміна"))[0], 404)
        self.assertEqual(self.b.post_json(f"/messages/archive0/{mid}/delete", {"scope": "me"})[0], 200)
        self.assertEqual(self.b.post_json("/messages/archive2", forged)[0], 404)
        self.send(self.b, "/messages/archive2", "Інше", forwarded_author_id=self.ids[0], forwarded_label="X")
        self.assertNotIn("forwarded", self.poll(self.c, "archive1")[-1])

    def test_group_quotes_and_forwarding_between_types_of_chats(self):
        for client, peer in ((self.a, "archive1"), (self.b, "archive0")):
            self.assertEqual(client.post_json(f"/users/{peer}/follow", {})[0], 200)
        code, _, raw = self.a.post_json("/chats", {"title": "Зустріч", "usernames": "archive1"})
        self.assertEqual(code, 201, raw[:500])
        group = "/chats/" + str(json.loads(raw)["id"])
        mid = self.send(self.a, group + "/messages", "Коли?")["id"]
        self.send(self.b, group + "/messages", "Завтра", reply_to=mid)
        self.send(self.b, "/messages/archive2", "Коли?", forward_from={"kind": "group", "id": mid})
        self.assertIn("Archive 0", self.poll(self.c, "archive1")[-1]["forwarded"])
        revision = "f" * 32
        photo = f"/profile-photo/{revision}.jpg"
        with self.db:
            self.db.execute("INSERT INTO profile_photos VALUES(?,?,?)", (self.ids[2], revision, b"test"))
        dm = self.send(self.c, "/messages/archive1", "О восьмій")["id"]
        copied = self.send(self.b, group + "/messages", "О восьмій",
                           forward_from={"kind": "direct", "id": dm})["id"]
        html = self.a.request("GET", group)[2]
        self.assertIn('class="quote-author" dir="auto">Archive 0<', html)
        self.assertIn(f'class="forwarded-avatar" aria-hidden="true">A<img src="{photo}"', html)
        self.assertRegex(html, r'class="forwarded-caption">[^<]*Archive 2<')
        self.send(self.a, "/messages/archive1", "О восьмій", forward_from={"kind": "group", "id": copied})
        self.assertEqual(self.poll(self.b, "archive0")[-1]["forwarded_picture"], photo)
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.ids[2],))
        hidden = self.a.request("GET", group)[2]
        self.assertNotIn(photo, hidden)
        self.assertNotIn('class="forwarded-avatar"', hidden)
