"""Account-scoped inbox actions over HTTP with temporary participants."""
import json
import re
import unittest
from datetime import datetime, timedelta, timezone

import test_chat_archive as archive
from test_app import social_app


class InboxOrganizeTests(unittest.TestCase):
    # Share the three synthetic accounts and private upload fixture.
    setUp = archive.ChatArchiveTests.setUp
    upload_pair = archive.ChatArchiveTests.upload_pair
    path = "/messages/archive1"
    reverse = "/messages/archive0"
    endpoint = "/messages/inbox/organize"
    hidden = "/messages?hidden=1"

    def get(self, url, user=None):
        code, _, body = (user or self.a).request("GET", url)
        self.assertEqual(code, 200, (url, body[:140]))
        return body

    def post(self, url, user=None, **data):
        status, _, body = (user or self.a).post_json(url, data)
        self.assertIn(status, (200, 201), (url, body[:140]))
        return json.loads(body)

    def organize(self, action, **overrides):
        data = {"action": action, "kind": "direct", "target": self.ids[1]}
        self.assertTrue(self.post(self.endpoint, **(data | overrides))["ok"])

    def counts(self):
        data = json.loads(self.get("/api/poll"))
        return tuple(data[k] for k in ("unread_messages", "unread_notifications", "unread_total"))

    def test_private_hide_suppresses_alerts_and_preserves_saves(self):
        initial = self.counts()
        mid = self.post(self.reverse, self.b, body="Private bookmark")["id"]
        self.post(f"{self.path}/{mid}/save", saved=True)
        self.assertIn("Private bookmark", self.get("/messages/saved/all"))
        stamp = re.search('data-snapshot="([^"]+)"', self.get("/messages"))[1]
        self.organize("hide")
        self.assertNotEqual(stamp, re.search('data-snapshot="([^"]+)"', self.get("/messages"))[1])
        self.post(self.reverse, self.b, body="Quiet arrival")
        self.post(self.path, self.c, body="Another thread")
        self.assertEqual(self.counts(), initial)
        for path in ("/messages", "/messages?q=Quiet", "/messages/saved/all", "/notifications",
                     "/api/v1/notifications"):
            content = self.get(path)
            for text in ("Private bookmark", "Quiet arrival", "archive1"):
                self.assertNotIn(text, content, path)
        self.assertIn("Quiet arrival", self.get(self.hidden))
        self.assertIn("Quiet arrival", self.get("/messages", self.b))
        self.assertNotIn("Quiet arrival", self.get(self.hidden, self.b))
        self.organize("show")
        self.assertIn("Quiet arrival", self.get("/messages"))
        self.assertNotIn("Quiet arrival", self.get(self.hidden))
        self.assertIn("Private bookmark", self.get("/messages/saved/all"))
        self.assertEqual(self.counts()[0], initial[0] + 2)

    def test_group_hide_is_personal_and_delete_cannot_remove_membership(self):
        chat = self.post("/chats", title="Private club", usernames="archive1")["id"]
        payload = dict(kind="group", target=chat)
        self.assertIn(self.c.post_json(self.endpoint, dict(payload, action="hide"))[0], (403, 404))
        self.organize("hide", **payload)
        baseline = self.counts()
        self.post(f"/chats/{chat}/messages", self.b, body="Closed meeting")
        self.assertEqual(self.counts(), baseline)
        self.assertNotIn("Private club", self.get("/messages"))
        self.assertIn("Closed meeting", self.get(self.hidden))
        self.assertIn("Closed meeting", self.get("/messages", self.b))
        req = dict(payload, action="delete", through=1)
        self.assertIn(self.a.post_json(self.endpoint, req)[0], (400, 403))
        self.organize("show", **payload)
        self.assertIn("Closed meeting", self.get(f"/chats/{chat}"))

    def test_delete_only_my_history_across_queries_and_live_updates(self):
        outside = self.post(self.reverse, self.c, body="Unaffected")["id"]
        mid = self.post(self.reverse, self.b, body="Old text")["id"]
        self.post(f"{self.path}/{mid}/save", saved=True)
        self.post(f"{self.path}/{mid}/pin")
        self.organize("delete", through=mid)
        self.assertNotIn("Old text", self.get("/messages/saved/all"))
        self.assertIn("Unaffected", self.get("/messages"))
        self.assertEqual(self.a.request("GET", f"{self.path}?around={mid}")[0], 404)
        for op, data in (("save", {"saved": True}), ("pin", {}), ("react", {"emoji": "🔥"})):
            self.assertIn(self.a.post_json(f"{self.path}/{mid}/{op}", data)[0], (403, 404))
        new = self.post(self.reverse, self.b, body="Fresh arrival", reply_to=mid, quote_text="Old text")["id"]
        self.assertIn("Fresh arrival", self.get("/messages"))
        for suffix in ("", "?saved=1", "?q=Old", f"?before={new}", f"?around={new}"):
            page = self.get(self.path + suffix)
            self.assertNotIn("Old text", page)
            self.assertNotIn('class="pinned-banner"', page)
            self.assertNotIn(f'data-reply-to="{mid}"', page)
        for mode in ("after=0", "changes_only=1"):
            poll = json.loads(self.get(f"{self.path}/poll?revision=0&{mode}"))
            self.assertEqual(poll["cleared_through"], mid)
            self.assertTrue(all(row["id"] > mid for row in poll["changes"]))
            self.assertNotIn("Old text", str(poll))
        read = dict(self.db.execute("SELECT id,read_at FROM messages"))
        self.assertIsNone(read[mid])
        self.assertIsNone(read[outside])
        self.assertIsNotNone(read[new])
        self.assertIn("Old text", self.get(self.reverse, self.b))

    def test_delete_revokes_only_my_media_urls_and_hidden_items(self):
        file, note = self.upload_pair()
        self.post(self.path + "/media", id=file, hidden=True)
        self.assertIn("note.txt", self.get(self.path + "/media?kind=hidden"))
        self.organize("hide")
        self.organize("delete", through=note)
        for path in ("/messages", self.hidden):
            self.assertNotIn(f'href="{self.path}"', self.get(path))
        for kind in ("files", "voice", "hidden"):
            self.assertEqual(json.loads(self.get(self.path + "/media?kind=" + kind))["items"], [])
        for path in (f"/attach/{file}", f"/voice/{note}"):
            self.assertEqual(self.a.request("GET", path)[0], 404)
            self.assertEqual(self.b.request("GET", path)[0], 200)
        self.assertIn("note.txt", self.get(self.reverse + "/media?kind=files", self.b))

    def test_pending_messages_and_calls_are_separate_from_deleted_history(self):
        key = {"client_message_id": "sent-once"}
        mid = self.post(self.path, body="Delivered", **key)["id"]
        later = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        self.post(self.path, body="Tomorrow", send_at=later, client_message_id="later")
        with self.db:
            self.db.execute("INSERT INTO calls(caller_id,callee_id,created_at) VALUES(?,?,?)",
                            (self.ids[1], self.ids[0], social_app.now_iso()))
        self.organize("delete", through=mid)
        self.assertIn("Tomorrow", self.get(self.path + "/scheduled"))
        self.assertEqual(json.loads(self.get("/api/poll"))["incoming"][0]["from"], "archive1")
        self.assertEqual(self.post(self.path + "/receipt", kind="dm", **key)["state"], "removed")
        self.a.post_json(self.path, dict(key, body="Delivered"))
        self.assertNotIn("Delivered", self.get(self.path))
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages WHERE body='Delivered'").fetchone()[0], 1)

    def test_stale_target_and_validation(self):
        old = self.post(self.path, body="Previous")["id"]
        new = self.post(self.reverse, self.b, body="Newer")["id"]
        data = dict(kind="direct", target=self.ids[1], action="delete", through=new)
        self.assertEqual(self.a.post_json(self.endpoint, data, csrf=False)[0], 403)
        self.assertIn(self.c.post_json(self.endpoint, data)[0], (403, 404, 409))
        for bad in (dict(action="erase"), dict(kind="other"), dict(through=0), dict(through=True),
                    dict(target=-1), dict(through=None)):
            self.assertIn(self.a.post_json(self.endpoint, data | bad)[0], (400, 404, 409))
        self.assertEqual(self.a.post_json(self.endpoint, dict(data, through=old))[0], 409)
        self.assertIn("Newer", self.get("/messages"))
        self.assertIn("Previous", self.get(self.path))
