"""Attribution is resolved by the server and respects access to source messages."""
import json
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
        mid = self.send(self.a, "/messages/archive1", "Привіт")["id"]
        reply = self.send(self.b, "/messages/archive0", "Вітаю", after=mid, reply_to=mid)
        self.assertEqual(reply["message"]["original_author"], "Archive 0")
        self.assertEqual(self.poll(self.a, "archive1")[-1]["original_author"], "Archive 0")
        self.assertIn('class="quote-author" dir="auto">Archive 0<',
                      self.b.request("GET", "/messages/archive0")[2])
        self.assertEqual(self.b.post_json(f"/messages/archive0/{mid}/delete", {"scope": "me"})[0], 200)
        self.assertNotIn("original_author", self.poll(self.b, "archive0")[-1])
        self.assertEqual(self.poll(self.a, "archive1")[-1]["original_author"], "Archive 0")
        self.assertNotIn('quote-author', self.b.request("GET", "/messages/archive0")[2])

    def test_forwarding_retains_original_attribution_unless_private(self):
        a = self.send(self.a, "/messages/archive1", "На зв'язку")["id"]
        ref = {"kind": "direct", "id": a}
        b = self.send(self.b, "/messages/archive2", "На зв'язку", forward_from=ref)["id"]
        forwarded = self.poll(self.c, "archive1")[-1]
        self.assertIn("Archive 0", forwarded["forwarded"])
        self.assertNotIn("forwarded_author_id", forwarded)
        self.assertNotIn("forward_from", forwarded)
        self.assertEqual(self.b.post_json(f"/messages/archive2/{b}/edit", {"body": "Підміна"})[0], 403)
        self.send(self.c, "/messages/archive0", "На зв'язку", forward_from={"kind": "direct", "id": b})
        self.assertIn("Archive 0", self.poll(self.a, "archive2")[-1]["forwarded"])
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.ids[0],))
        self.assertNotIn("Archive 0", self.poll(self.c, "archive1")[-1]["forwarded"])
        self.assertNotIn("Archive 0", self.c.request("GET", "/messages/archive1")[2])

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
        dm = self.send(self.c, "/messages/archive1", "О восьмій")["id"]
        self.send(self.b, group + "/messages", "О восьмій", forward_from={"kind": "direct", "id": dm})
        html = self.a.request("GET", group)[2]
        self.assertIn('class="quote-author" dir="auto">Archive 0<', html)
        self.assertRegex(html, r'class="forwarded-from"[^>]*>[^<]*Archive 2<')
