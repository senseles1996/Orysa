"""Account-scoped inbox actions over HTTP with temporary participants."""
import json
import re
import time
import unittest
from datetime import datetime, timedelta, timezone

import test_chat_archive as archive
from test_app import Client, social_app


class InboxOrganizeTests(unittest.TestCase):
    # Share the three synthetic accounts and private upload fixture.
    setUp = archive.ChatArchiveTests.setUp
    upload_pair = archive.ChatArchiveTests.upload_pair
    path = "/messages/archive1"
    reverse = "/messages/archive0"
    endpoint = "/messages/inbox/organize"
    hidden = "/messages?hidden=1"
    password = "test-chat-archive"
    unlock_url = "/messages/lock/password"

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

    def unlock(self):
        self.assertTrue(self.post(self.unlock_url, password=self.password)["ok"])

    def assert_locked(self, url, *private, user=None):
        status, headers, html = (user or self.a).request("GET", url)
        self.assertEqual(status, 200, url)
        self.assertIn("no-store", headers["cache-control"][0])
        self.assertIn('id="hidden-gate"', html)
        for text in private:
            self.assertNotIn(text, html, url)

    def counts(self):
        data = json.loads(self.get("/api/poll"))
        return tuple(data[k] for k in ("unread_messages", "unread_notifications", "unread_total"))

    def test_pin_and_mute_are_personal_and_never_hide_messages(self):
        self.assertNotIn('/messages/orysa_assistant', self.get("/messages"))
        self.post(self.reverse, self.b, body="One")
        self.post(self.reverse, self.c, body="Two")
        first, second = 'href="/messages/archive1"', 'href="/messages/archive2"'
        def order():
            html = self.get("/messages")
            return html.index(first) < html.index(second)
        self.assertFalse(order())
        self.organize("pin")
        self.organize("pin")
        self.assertTrue(order())
        self.assertIn('data-pinned="1"', self.get(self.path))
        self.assertNotIn('data-pinned="1"', self.get(self.reverse, self.b))
        self.organize("mute")
        before = self.counts()
        self.post(self.reverse, self.b, body="Still delivered")
        after = self.counts()
        self.assertEqual(after[0], before[0] + 1)
        self.assertEqual(after[1], before[1])
        self.assertIn("Still delivered", self.get("/messages"))
        self.organize("unmute")
        self.post(self.reverse, self.b, body="Alert")
        self.assertEqual(self.counts()[1], before[1] + 1)
        self.organize("unpin")
        self.post(self.reverse, self.c, body="Third")
        self.assertFalse(order())

    def test_preferences_obey_lock_and_clear_with_personal_delete(self):
        for key in ("pin", "mute"):
            self.assertEqual(self.a.post_json(self.endpoint, {
                "kind":"direct", "target":self.ids[1], "action":key})[0], 404)
            self.assertEqual(self.a.post_json(self.endpoint, {
                "kind":"group", "target":self.ids[1], "action":key})[0], 400)
        mid = self.post(self.reverse, self.b, body="Private")["id"]
        self.organize("pin")
        self.organize("mute")
        self.organize("hide")
        self.assertEqual(self.a.post_json(self.endpoint, {
            "kind":"direct", "target":self.ids[1], "action":"unpin"})[0], 423)
        self.unlock()
        self.organize("delete", through=mid)
        self.post(self.reverse, self.b, body="New")
        self.assertIn('data-pinned="0" data-muted="0"', self.get("/messages"))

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
        self.assert_locked(self.hidden, "Quiet arrival")
        self.unlock()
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
        self.assert_locked(self.hidden, "Private club", "Closed meeting")
        self.assert_locked(f"/chats/{chat}", "Private club", "Closed meeting")
        self.assertEqual(self.a.post_json(f"/chats/{chat}/messages", {"body": "Testing"})[0], 423)
        self.assertEqual(self.a.post_json(self.endpoint, dict(payload, action="show"))[0], 423)
        self.unlock()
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
        self.unlock()
        self.organize("delete", through=note)
        for path in ("/messages", self.hidden):
            self.assertNotIn(f'href="{self.path}"', self.get(path))
        for kind in ("files", "voice", "hidden"):
            self.assertEqual(json.loads(self.get(self.path + "/media?kind=" + kind))["items"], [])
        for path in (f"/attach/{file}", f"/voice/{note}"):
            self.assertEqual(self.a.request("GET", path)[0], 404)
            self.assertEqual(self.b.request("GET", path)[0], 200)
        self.assertIn("note.txt", self.get(self.reverse + "/media?kind=files", self.b))

    def test_hidden_links_and_media_require_the_same_grant(self):
        file, note = self.upload_pair()
        label = "Private event details"
        mid = self.post(self.reverse, self.b, body=label)["id"]
        self.organize("hide")
        for url in (self.path, self.path + "?q=private", self.path + f"?around={mid}", self.hidden):
            self.assert_locked(url, label, "note.txt", "Archive 1")
        for suffix in ("/poll?after=0", "/poll?changes_only=1", "/media?kind=files", "/scheduled"):
            code, _, body = self.a.request("GET", self.path + suffix)
            self.assertEqual(code, 423, suffix)
            self.assertNotIn(label, body)
            self.assertNotIn("note.txt", body)
        self.assertEqual(self.a.post_json(self.path, {"body": "Testing"})[0], 423)
        for action in ("show", "delete"):
            data = dict(kind="direct", action=action, target=self.ids[1], through=mid)
            self.assertEqual(self.a.post_json(self.endpoint, data)[0], 423)
        favorite = dict(kind="direct", target=self.ids[1], selected=True)
        self.assertEqual(self.a.post_json("/messages/favorites/set", favorite)[0], 423)
        self.assertIsNone(self.db.execute("SELECT read_at FROM messages WHERE id=?", (mid,)).fetchone()[0])
        media = [f"/attach/{file}", f"/voice/{note}"]
        for path in media:
            self.assertEqual(self.a.request("GET", path, headers={"Range": "bytes=0-1"})[0], 404)
            self.assertEqual(self.b.request("GET", path)[0], 200)
        self.unlock()
        self.assertIn(label, self.get(self.path))
        for path in media:
            self.assertEqual(self.a.request("GET", path)[0], 200)
        self.assertTrue(self.post("/messages/lock/close")["ok"])
        self.assert_locked(self.path, label)
        for path in media:
            self.assertEqual(self.a.request("GET", path)[0], 404)

    def test_locked_pages_survive_forwarded_mobile_navigation(self):
        label = "Keep this message"
        mid = self.post(self.reverse, self.b, body=label)["id"]
        self.organize("hide")
        group = self.post("/chats", title="Quiet room", usernames="archive1")["id"]
        self.organize("hide", kind="group", target=group)
        html_accept = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        forwarded = {"Sec-Fetch-Dest":"empty", "Sec-Fetch-Mode":"cors", "Accept":html_accept}
        pages = (self.hidden, self.path, self.path + "/secret", f"/chats/{group}")
        for url in pages:
            for headers in (forwarded,
                            {"Sec-Fetch-Dest":"empty", "Accept":"*/*"},
                            {"Sec-Fetch-Mode":"navigate", "Sec-Fetch-Dest":"empty"},
                            {"Sec-Fetch-Dest":"document","Accept":"text/html,application/json"}):
                with self.subTest(url=url, headers=headers):
                    status, meta, body = self.a.request("GET", url, headers=headers)
                    self.assertEqual(status, 200, body[:90])
                    self.assertIn("text/html", meta["content-type"][0])
                    self.assertIn("no-store", meta["cache-control"][0])
                    self.assertIn('id="hidden-gate"', body)
                    self.assertIn("chat-lock.js", body)
                    self.assertNotIn(label, body)
                    self.assertNotIn("Quiet room", body)
            for headers in ({"Accept":"application/json"}, {"X-Requested-With":"fetch"}):
                status, _, body = self.a.request("GET", url, headers=headers | {"Sec-Fetch-Dest":"empty"})
                self.assertEqual(status, 423)
                self.assertEqual(json.loads(body), {"ok":False, "locked":True})
        for suffix in ("/poll", "/media", "/scheduled", "/secret/state"):
            self.assertEqual(self.a.request("GET", self.path + suffix, headers=forwarded)[0], 423)
        self.assertIsNone(self.db.execute("SELECT read_at FROM messages WHERE id=?", (mid,)).fetchone()[0])
        self.unlock()
        self.assertIn(label, self.a.request("GET", self.hidden, headers=forwarded)[2])
        self.assertIn(label, self.a.request("GET", self.path, headers=forwarded)[2])
        # Back through the same shell must close the grant, while a list refresh must not.
        self.a.request("GET", "/messages", headers={**forwarded, "X-Requested-With":"fetch"})
        self.assertIn(label, self.get(self.hidden))
        self.a.request("GET", "/messages", headers=forwarded)
        self.assert_locked(self.hidden, label)
        self.unlock()
        self.organize("show")
        self.assertIn(label, self.get("/messages"))
        self.assertIn(f'id="msg-{mid}"', self.get(self.path))

    def test_grant_is_session_scoped_expires_and_requires_csrf(self):
        label = "Visible only in the confirmed session"
        self.post(self.reverse, self.b, body=label)
        self.organize("hide")
        second = Client(self.a.port)
        self.assertEqual(second.request("POST", "/login", data={
            "username": "archive0", "password": self.password})[0], 303)
        for endpoint in (self.unlock_url, "/messages/lock/options", "/messages/lock/close"):
            self.assertEqual(self.a.post_json(endpoint, {"password": self.password}, csrf=False)[0], 403)
        self.assert_locked(self.hidden, label)
        self.unlock()
        self.assertIn(label, self.get(self.hidden))
        self.assert_locked(self.hidden, label, user=second)
        self.assert_locked(self.path, label, user=second)
        expires, = self.db.execute("SELECT expires FROM chat_unlocks WHERE user_id=?", (self.ids[0],)).fetchone()
        self.assertTrue(0 < expires - int(time.time()) <= 300)
        with self.db:
            self.db.execute("UPDATE chat_unlocks SET expires=? WHERE user_id=?",
                            (int(time.time()) - 1, self.ids[0]))
        self.assert_locked(self.hidden, label)
        self.assertEqual(self.a.request("GET", self.path + "/poll?after=0")[0], 423)
        self.unlock()
        # Background refreshes must not close an active folder, but navigating back should.
        self.assertEqual(self.a.request("GET", "/messages", headers={"Sec-Fetch-Mode": "cors"})[0], 200)
        self.assertIn(label, self.get(self.hidden))
        self.assertEqual(self.a.request("GET", "/messages", headers={"Sec-Fetch-Mode": "navigate"})[0], 200)
        self.assert_locked(self.hidden, label)

    def test_password_attempts_are_limited(self):
        self.post(self.reverse, self.b, body="Private")
        self.organize("hide")
        for _ in range(5):
            self.assertEqual(self.a.post_json(self.unlock_url, {"password": "typing-error"})[0], 403)
        self.assertEqual(self.a.post_json(self.unlock_url, {"password": self.password})[0], 429)
        self.assert_locked(self.hidden, "Archive 1")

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
