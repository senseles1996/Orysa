"""HTTP coverage for single-message removal, scoped by participant."""
import json
import unittest

import test_chat_archive as archive
import test_inbox_organize as inbox


class MessageRemovalTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    upload_pair = archive.ChatArchiveTests.upload_pair
    get = inbox.InboxOrganizeTests.get
    post = inbox.InboxOrganizeTests.post
    counts = inbox.InboxOrganizeTests.counts
    path = "/messages/archive1"
    reverse = "/messages/archive0"

    def test_received_message_only_disappears_for_the_receiving_account(self):
        first = self.post(self.reverse, self.b, body="First one")["id"]
        mid = self.post(self.reverse, self.b, body="Private marker")["id"]
        self.post(f"{self.path}/{mid}/save", saved=True)
        self.post(f"{self.reverse}/{mid}/save", self.b, saved=True)
        self.post(f"{self.path}/{mid}/pin")
        self.post(f"{self.path}/{mid}/react", emoji="🔥")
        self.assertEqual(self.counts(), (2, 2, 2))
        for _ in range(2):
            self.assertEqual(self.post(f"{self.path}/{mid}/delete", scope="me"),
                             {"ok": True, "id": mid, "scope": "me"})
        self.assertEqual(self.counts(), (1, 1, 1))
        self.assertIn("First one", self.get("/messages"))
        self.assertIn("Private marker", self.get("/messages", self.b))
        self.assertIn("Private marker", self.get("/messages/saved/all", self.b))
        self.assertEqual(self.a.request("GET", f"{self.path}?around={mid}")[0], 404)
        self.assertEqual(self.a.request("GET", f"{self.path}?unread={mid}")[0], 404)
        for url in ("/messages", "/messages/saved/all", self.path + "?q=Private", self.path + "?saved=1",
                    self.path + "?around=" + str(first), self.path):
            self.assertNotIn("Private marker", self.get(url), url)
        export = self.post("/settings/export", password="test-chat-archive")
        self.assertEqual([row["id"] for row in export["messages"]], [first])
        self.assertIn("Private marker", self.get(self.reverse, self.b))
        for action, values in (("save", {"saved": True}), ("pin", {}), ("react", {"emoji": "🔥"})):
            self.assertEqual(self.a.post_json(f"{self.path}/{mid}/{action}", values)[0], 404)
        # A later edit is still hidden and a reply cannot reveal the excerpt.
        self.post(f"{self.reverse}/{mid}/edit", self.b, body="Another marker")
        answer = self.post(self.reverse, self.b, body="Still visible", reply_to=mid, quote_text="Another marker")["id"]
        poll = json.loads(self.get(self.path + "/poll?after=0&revision=0"))
        self.assertEqual([m["id"] for m in poll["messages"]], [first, answer])
        self.assertNotIn("Another marker", str(poll))
        self.assertIsNone(poll["messages"][-1]["reply_to_id"])
        self.assertIsNone(poll["messages"][-1]["quote_text"])
        self.assertEqual(poll["changes"], [{"id": mid, "body": None, "edited": False, "deleted": True,
                                             "pinned": False, "my_reaction": "", "reactions": []}])
        self.assertNotIn("Another marker", self.get(self.path))
        self.assertIn("Another marker", self.get(self.reverse, self.b))
        self.assertEqual(self.counts(), (0, 0, 0))
        self.assertIsNone(self.db.execute("SELECT read_at FROM messages WHERE id=?", (mid,)).fetchone()[0])
        self.assertEqual(self.post(f"{self.reverse}/{mid}/delete", self.b, scope="both")["scope"], "both")
        self.assertNotIn("Another marker", self.get(self.reverse, self.b))
        self.assertFalse(self.db.execute("SELECT 1 FROM dm_hides").fetchone())

    def test_sent_message_does_not_reappear_via_retry_or_receipt(self):
        payload = {"client_message_id": "single-7", "body": "Visible to my peer only"}
        mid = self.post(self.path, **payload)["id"]
        self.post(f"{self.path}/{mid}/delete", scope="me")
        self.assertNotIn(payload["body"], self.get(self.path))
        self.assertIn(payload["body"], self.get(self.reverse, self.b))
        self.assertEqual(self.a.post_json(self.path, payload)[0], 409)
        self.assertEqual(self.post(self.path + "/receipt", kind="dm", client_message_id="single-7")["state"], "removed")
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/edit", {"body": "new"})[0], 404)
        self.assertNotIn(payload["body"], self.get(self.path + "/poll?after=0&revision=0"))
        self.assertNotIn(payload["body"], self.get(self.path + "/poll?changes_only=1&revision=0"))
        self.assertIsNone(json.loads(self.get(self.path + "/poll?after=0"))["read_through"])

    def test_scope_authentication_and_legacy_author_only_deletion(self):
        mid = self.post(self.reverse, self.b, body="keep")["id"]
        url = f"{self.path}/{mid}/delete"
        for scope in ("", "all", "everyone", None, True, []):
            self.assertEqual(self.a.post_json(url, {"scope": scope})[0], 400)
        self.assertEqual(self.a.post_json(url, {"scope": "me"}, csrf=False)[0], 403)
        self.assertEqual(self.a.post_json(url, {"scope": "both"})[0], 403)
        self.assertEqual(self.a.post_json(url)[0], 403)
        self.assertEqual(self.c.post_json(url, {"scope": "me"})[0], 404)
        self.assertIn("keep", self.get(self.path))
        self.assertEqual(self.b.post_json(f"{self.reverse}/{mid}/delete")[0], 200)
        self.assertIsNone(self.db.execute("SELECT 1 FROM messages WHERE id=?", (mid,)).fetchone())
        self.assertTrue(json.loads(self.get(self.path + "/poll?changes_only=1&revision=0"))["changes"][0]["deleted"])

    def test_locked_chat_and_whole_thread_deletion_respect_visible_messages(self):
        first = self.post(self.path, body="First visible")["id"]
        last = self.post(self.path, body="Last visible")["id"]
        endpoint = "/messages/inbox/organize"
        pair = dict(kind="direct", target=self.ids[1])
        self.post(endpoint, **pair, action="hide")
        for scope in ("me", "both"):
            self.assertEqual(self.a.post_json(f"{self.path}/{last}/delete", {"scope": scope})[0], 423)
        self.post("/messages/lock/password", password="test-chat-archive")
        self.post(endpoint, **pair, action="show")
        self.post(f"{self.path}/{last}/delete", scope="me")
        self.assertIn("First visible", self.get("/messages"))
        self.post(endpoint, **pair, action="delete", through=first)
        for mid in (first, last):
            self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete", {"scope": "both"})[0], 404)
        self.post(self.reverse, self.b, body="New arrival")
        poll = json.loads(self.get(self.path + "/poll?after=0"))
        self.assertEqual([m["body"] for m in poll["messages"]], ["New arrival"])
        self.assertIn("First visible", self.get(self.reverse, self.b))
        self.assertIn("Last visible", self.get(self.reverse, self.b))

    def test_gallery_downloads_and_unread_window_follow_the_personal_removal(self):
        document, voice = self.upload_pair()
        self.post(self.path + "/media", id=document, hidden=True)
        next_id = self.post(self.reverse, self.b, body="Last one")["id"]
        self.post(f"{self.path}/{document}/delete", scope="me")
        self.post(f"{self.path}/{voice}/delete", scope="me")
        self.assertEqual(self.counts(), (1, 1, 1))
        for kind in ("files", "voice", "hidden"):
            self.assertEqual(json.loads(self.get(self.path + "/media?kind=" + kind))["items"], [])
        self.assertEqual(self.a.post_json(self.path + "/media", {"id": document, "hidden": False})[0], 404)
        for url in (f"/attach/{document}", f"/voice/{voice}"):
            self.assertIn(self.a.request("GET", url)[0], (403, 404))
            self.assertEqual(self.b.request("GET", url)[0], 200)
        self.assertIn("Last one", self.get(f"{self.path}?unread={next_id}"))
        self.assertEqual(self.counts(), (0, 0, 0))
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages WHERE read_at IS NULL").fetchone()[0], 2)

    def test_hidden_invitation_does_not_return_via_live_state(self):
        radio = self.post(self.path + "/together", action="invite", kind="radio", station="midnight",
                          client_id="single-radio")["together"]
        self.post(f'{self.path}/{radio["id"]}/delete', scope="me")
        self.assertIsNone(json.loads(self.get(self.path + "/together"))["together"])
        self.assertIsNone(json.loads(self.get(self.path + "/poll?after=0"))["together"])
        self.assertEqual(json.loads(self.get(self.reverse + "/poll?after=0", self.b))["together"]["id"], radio["id"])
        game = self.post(self.path + "/four", action="invite", client_message_id="single-game")["four"]
        self.post(f'{self.path}/{game["id"]}/delete', scope="me")
        self.assertIsNone(json.loads(self.get(self.path + "/poll?after=0"))["four"])
        self.assertEqual(self.a.post_json(self.path + "/four", {"action": "open", "id": game["id"]})[0], 409)
        self.assertEqual(json.loads(self.get(self.reverse + "/poll?after=0", self.b))["four"]["id"], game["id"])
