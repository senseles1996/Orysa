"""Direct-message media and history windows over HTTP with isolated accounts."""
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import threading
import unittest

from test_app import Client, social_app


class ChatArchiveTests(unittest.TestCase):
    path = "/messages/archive1"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        database = str(Path(tmp.name) / "archive.db")
        server = social_app.make_server("127.0.0.1", 0, database, str(Path(tmp.name) / "media"))
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .05}, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.a, self.b, self.c = [Client(server.server_port) for _ in range(3)]
        for n, client in enumerate((self.a, self.b, self.c)):
            status, _, body = client.request("POST", "/register", data={
                "username": f"archive{n}", "display_name": f"Archive {n}", "password": "test-chat-archive",
                "rules_accepted": "1", "date_of_birth": "1990-01-01"})
            self.assertEqual(status, 303, body)
        self.db = sqlite3.connect(database)
        self.addCleanup(self.db.close)
        self.ids = [self.db.execute("SELECT id FROM users WHERE username=?", (f"archive{n}",)).fetchone()[0]
                    for n in range(3)]

    def insert(self, sender=1, recipient=0, **fields):
        columns = ("sender_id", "recipient_id", "created_at", *fields)
        return self.db.execute(
            f"INSERT INTO messages({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",
            (self.ids[sender], self.ids[recipient], social_app.now_iso(), *fields.values())).lastrowid

    def get(self, suffix, status=200, client=None, path=None):
        actual, headers, content = (client or self.a).request("GET", (path or self.path) + suffix)
        self.assertEqual(actual, status, (suffix, content[:200]))
        if actual == 200:
            self.assertIn("no-store", headers["cache-control"][0])
        return content

    def media(self, kind, before=None, **kwargs):
        cursor = f"&before={before}" if before is not None else ""
        result = json.loads(self.get(f"/media?kind={kind}{cursor}", **kwargs))
        for item in result["items"]:
            self.assertEqual(set(item), {"id", "kind", "mine", "created_at", "name", "bytes", "seconds"})
            self.assertEqual(item["kind"], kind)
            self.assertIsInstance(item["mine"], bool)
        return result["items"], result["next"]

    def test_two_full_pages_stay_private_as_new_items_arrive(self):
        def photo(n):
            return self.insert(n % 2, 1 - n % 2, attach_kind="image", attach_label=f"photo-{n}.png",
                               attach_name=f"{n:032x}.png", attach_size=900 + n)

        with self.db:
            photos = []
            for i in range(48):
                photos.append(photo(i))
                self.insert(2, 0, attach_kind="image", attach_label="outside.png", attach_name="other.png")
                self.insert(0, 1, body="plain text")
        first, cursor = self.media("photos")
        self.assertEqual([m["id"] for m in first], photos[24:][::-1])
        self.assertEqual(cursor, photos[24])
        self.assertEqual([m["mine"] for m in first], [False, True] * 12)
        self.assertEqual((first[0]["name"], first[0]["bytes"]), ("photo-47.png", 947))
        with self.db:
            photo(48)
        second, end = self.media("photos", cursor)
        self.assertEqual([m["id"] for m in second], photos[:24][::-1])
        self.assertIsNone(end)
        self.assertEqual(self.media("photos", photos[0]), ([], None))
        self.assertEqual(self.media("photos", client=self.c), ([], None))

    def upload_pair(self):
        path = "/messages/archive0"
        code, _, raw = self.b.post_multipart(path + "/attach", file_field="file", filename="note.txt",
                                             file_type="text/plain", file_bytes=b"private")
        self.assertEqual(code, 201, raw)
        document = json.loads(raw)["id"]
        code, _, raw = self.b.post_multipart(path + "/voice", file_field="voice", fields={"seconds": "6"},
                                             filename="test.wav", file_type="audio/wav",
                                             file_bytes=b"RIFF" + bytes(4) + b"WAVE" + bytes(32))
        self.assertEqual(code, 201, raw)
        return document, json.loads(raw)["id"]

    def test_mixed_attachments_do_not_mark_messages_or_notifications_read(self):
        document, voice = self.upload_pair()
        with self.db:
            circle = self.insert(0, 1, attach_kind="circle", attach_label="Clip", attach_name="hidden.mp4",
                                 attach_size=512)
            self.insert(attach_kind="music", attach_label="Title", voice_name="music.wav", voice_seconds=42)
        files, _ = self.media("files")
        self.assertEqual([(m["id"], m["name"], m["bytes"]) for m in files], [(document, "note.txt", 7)])
        notes, _ = self.media("voice")
        self.assertEqual([(m["id"], m["seconds"]) for m in notes], [(voice, 6)])
        videos, _ = self.media("video")
        self.assertEqual([(m["id"], m["mine"]) for m in videos], [(circle, True)])
        self.assertNotIn("hidden.mp4", str(videos))
        self.assertEqual(self.media("photos"), ([], None))
        self.get(f"?around={voice}")
        for table, column in (("messages", "id"), ("notifications", "message_id")):
            reads = self.db.execute(f"SELECT read_at FROM {table} WHERE {column} IN (?,?)",
                                    (voice, document)).fetchall()
            self.assertEqual(reads, [(None,), (None,)])
        self.assertEqual(self.b.post_json(f"/messages/archive0/{document}/delete")[0], 200)
        self.assertEqual(self.media("files"), ([], None))
        self.get(f"?around={document}", 404)

    def test_history_window_skips_other_pairs_and_links_old_quotes_and_pin(self):
        with self.db:
            ids = []
            for n in range(161):
                ids.append(self.insert(n % 2, 1 - n % 2, body=f"Line {n}", pinned=int(n == 55)))
                foreign = self.insert(2, 1, body="unrelated thread")
            reply = self.insert(body="Recent reply", reply_to_id=ids[56])
        center = self.get(f"?around={ids[55]}")
        self.assertEqual([int(i) for i in re.findall(r'id="msg-(\d+)"', center)], ids[5:106])
        self.assertIn(f'data-earlier="{ids[4]}"', center)
        self.assertIn(f'data-later="{ids[106]}"', center)
        self.assertNotIn("unrelated thread", center)
        self.get(f"?around={foreign}", 404)
        latest = self.get("")
        self.assertIn(f'id="msg-{reply}"', latest)
        self.assertNotIn(f'id="msg-{ids[55]}"', latest)
        self.assertIn('class="pinned-banner"', latest)
        self.assertIn(f'around={ids[55]}', latest)
        self.assertIn(f'data-reply-to="{ids[56]}"', latest)
        self.assertIn("Line 56", latest)
        with self.db:
            # Legacy stale references must never expose text from another conversation.
            self.insert(body="Unavailable quote", reply_to_id=foreign, quote_text="unrelated thread")
        messages = json.loads(self.get(f"/poll?after={ids[-1]}"))["messages"]
        self.assertEqual([m["original"] for m in messages], ["Line 56", None])
        self.assertIsNone(messages[1]["reply_to_id"])
        self.assertIsNone(messages[1]["quote_text"])

    def test_archive_poll_only_tracks_changes_and_leaves_new_messages_unread(self):
        path = "/messages/archive0"
        code, _, raw = self.b.post_json(path, {"body": "First"})
        self.assertEqual(code, 201, raw)
        old = json.loads(raw)["id"]
        self.assertEqual(self.b.post_json(f"{path}/{old}/edit", {"body": "Changed"})[0], 200)
        self.assertEqual(self.b.post_json(path, {"body": "New unseen text"})[0], 201)
        endpoint = "/poll?changes_only=1&revision="
        self.get(endpoint + "invalid", 400)
        result = json.loads(self.get(endpoint + "0"))
        self.assertEqual(result["messages"], [])
        self.assertEqual([(r["id"], r["body"], r["edited"]) for r in result["changes"]],
                         [(old, "Changed", True)])
        revision = result["revision"]
        self.assertGreater(revision, 0)
        self.assertEqual(json.loads(self.get(endpoint + str(revision))),
                         {"revision": revision, "changes": [], "messages": []})
        for table in ("messages", "notifications WHERE kind='message'"):
            self.assertEqual(self.db.execute(f"SELECT read_at FROM {table}").fetchall(), [(None,), (None,)])

    def test_block_revokes_direct_file_urls_including_range_requests(self):
        document, voice = self.upload_pair()
        paths = (f"/attach/{document}", f"/voice/{voice}")
        for url in paths:
            self.assertEqual(self.a.request("GET", url)[0], 200)
            self.assertEqual(self.c.request("GET", url)[0], 404)
        self.assertEqual(self.a.post_json("/users/archive1/block")[0], 200)
        for url in paths:
            for participant in (self.a, self.b):
                for headers in ({}, {"Range": "bytes=0-3"}):
                    with self.subTest(url=url, headers=headers):
                        self.assertEqual(participant.request("GET", url, headers=headers)[0], 404)

    def test_invalid_unauthenticated_and_blocked_requests(self):
        self.get("/media?kind=photos", 401, client=Client(self.a.port))
        for other in ("q=text", "before=2", "saved=1"):
            self.get(f"?around=1&{other}", 400)
        for value in ("-1", "0", "abc", "18446744073709551616"):
            self.get(f"?around={value}", 400)
            self.get(f"/media?kind=voice&before={value}", 400)
        self.get("/media?kind=unknown", 400)
        with self.db:
            mid = self.insert(attach_kind="image", attach_name="private.png", attach_label="label.png")
        self.get(f"?around={mid}", 404, client=self.c)
        self.assertEqual(self.a.post_json("/users/archive1/block")[0], 200)
        for client, path in ((self.a, self.path), (self.b, "/messages/archive0")):
            for suffix in (f"?around={mid}", "/media?kind=photos", "/poll?changes_only=1&revision=0"):
                body = self.get(suffix, 403, client, path)
                self.assertNotIn("label.png", body)

    def test_hidden_media_is_personal_reversible_and_does_not_mark_read(self):
        document, voice = self.upload_pair()
        with self.db:
            self.insert(attach_kind="image", attach_name="pic.png", attach_label="picture.png")
            self.insert(0, 1, attach_kind="circle", attach_name="video.mp4", attach_label="Clip")
        peer = {"client": self.b, "path": "/messages/archive0"}
        hidden = "/media?kind=hidden"

        def set_hidden(mid, value):
            code, _, raw = self.a.post_json(self.path + "/media", {"id": mid, "hidden": value})
            self.assertEqual(code, 200, raw)
            self.assertEqual(json.loads(raw), {"ok": True, "hidden": value})

        items = []
        for kind in ("files", "voice", "photos", "video"):
            (item,), _ = self.media(kind)
            items.append(item)
            set_hidden(item["id"], True)
            self.assertEqual(self.media(kind), ([], None))
            self.assertEqual(self.media(kind, **peer)[0][0]["id"], item["id"])
        set_hidden(document, True)
        self.assertEqual(json.loads(self.get(hidden)), {"items": items[::-1], "next": None})
        self.assertEqual(json.loads(self.get(hidden, **peer))["items"], [])
        self.assertEqual(json.loads(self.get(hidden, path="/messages/archive2"))["items"], [])
        context = self.get(f"?around={voice}")
        self.assertIn(f'/attach/{document}', context)
        self.assertIn(f'/voice/{voice}', context)
        for _ in range(2):
            set_hidden(voice, False)
        self.assertEqual(self.media("voice"), ([items[1]], None))
        self.assertEqual(json.loads(self.get(f"{hidden}&before={items[2]['id']}"))["items"], [items[0]])
        for table, column in (("messages", "id"), ("notifications", "message_id")):
            self.assertEqual(self.db.execute(
                f"SELECT read_at FROM {table} WHERE {column} IN (?,?)", (document, voice)
            ).fetchall(), [(None,), (None,)])
        self.assertEqual(self.b.post_json(f"/messages/archive0/{document}/delete")[0], 200)
        self.assertEqual(json.loads(self.get(hidden))["items"], items[2:][::-1])
        self.assertEqual(self.a.post_json(self.path + "/media", {"id": document, "hidden": False})[0], 404)

    def test_hiding_requires_valid_media_and_current_pair_access(self):
        with self.db:
            photo = self.insert(attach_name="photo.png", attach_kind="image")
            other = self.insert(2, 0, attach_name="private.png", attach_kind="image")
            music = self.insert(voice_name="music.wav", attach_kind="music")
            text = self.insert(body="plain text")
        url = self.path + "/media"
        for mid, value in ((True, True), (str(photo), False), (0, True), (photo, 1), (photo, "false")):
            with self.subTest(mid=mid, hidden=value):
                self.assertEqual(self.a.post_json(url, {"id": mid, "hidden": value})[0], 400)
        for mid in (other, music, text):
            self.assertEqual(self.a.post_json(url, {"id": mid, "hidden": True})[0], 404)
        data = {"id": photo, "hidden": True}
        self.assertEqual(self.c.post_json(url, data)[0], 404)
        self.assertEqual(self.a.post_json(url, data, csrf=False)[0], 403)
        self.assertEqual(json.loads(self.get("/media?kind=hidden"))["items"], [])
        self.assertEqual(self.a.post_json(url, data)[0], 200)
        self.assertEqual(self.b.post_json("/users/archive0/block")[0], 200)
        self.get("/media?kind=hidden", 403)
        self.assertEqual(self.a.post_json(url, {"id": photo, "hidden": False})[0], 403)


if __name__ == "__main__":
    unittest.main()
