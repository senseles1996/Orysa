"""Independent profile photos, scoped to the same audience as the full profile."""
import http.client
import json
import shutil
import subprocess
import unittest

import test_chat_archive as archive
from test_app import Client, social_app


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg required for still-image decoding")
class ProfilePhotoTest(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp

    @classmethod
    def setUpClass(cls):
        cls.raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=512x512",
            "-frames:v", "1", "-threads", "1", "-f", "mjpeg", "pipe:1"])

    def request(self, owner, path, body=None, revision="new", status=200, **headers):
        h = {"Accept": "application/json",
             "Cookie": "; ".join(f"{k}={v}" for k, v in owner.cookies.items())}
        if body is not None:
            h.update({"X-Photo-Revision": revision, "Content-Type": "image/jpeg",
                      "X-CSRF-Token": owner.csrf() if owner.cookies else ""})
        h.update(headers)
        conn = http.client.HTTPConnection("127.0.0.1", owner.port, timeout=8)
        try:
            conn.request("GET" if body is None else "POST", path, body, h)
            resp = conn.getresponse()
            data = resp.read()
            self.assertEqual(resp.status, status, data[:200])
            self.assertIn("no-store", resp.getheader("Cache-Control"))
            if status == 413:
                self.assertEqual(resp.getheader("Connection"), "close")
            if body is None:
                if status == 200:
                    self.assertEqual(resp.getheader("Content-Type"), "image/jpeg")
                    self.assertEqual(social_app.inspect_image(data), ("jpg", "image/jpeg", 512, 512))
                return data
            return json.loads(data)
        finally:
            conn.close()

    def save(self, revision="new", payload=None):
        result = self.request(self.a, "/settings/profile-photo", payload or self.raw, revision)
        self.assertTrue(result["ok"])
        rev = result["revision"]
        return rev, f"/profile-photo/{rev}.jpg"

    def test_only_processed_crop_and_versioned_access(self):
        secret = b"Exif\x00\x00coordinates:private"
        app1 = b"\xff\xe1" + (len(secret)+2).to_bytes(2, "big") + secret
        version, url = self.save(payload=self.raw[:2] + app1 + self.raw[2:])
        photo = self.request(self.b, url)
        self.assertNotIn(secret, photo)
        self.assertNotIn(b"Exif", photo)
        self.assertNotIn(self.raw, photo)
        self.assertIn(url, self.b.request("GET", "/profile/archive0")[2])
        self.assertNotIn(url, self.b.request("GET", "/profile/archive2")[2])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM posts WHERE author_id=?",
                                         (self.ids[0],)).fetchone()[0], 0)
        self.request(Client(self.a.port), url, status=404)
        self.request(self.b, "/settings/profile-photo/remove", b"", version, status=409)
        new_version, new_url = self.save(version)
        self.assertNotEqual(new_url, url)
        self.request(self.a, url, status=404)
        self.request(self.a, "/settings/profile-photo", self.raw, version, status=409)
        self.request(self.b, new_url)
        self.request(self.a, "/settings/profile-photo/remove", b"", new_version)
        self.request(self.b, new_url, status=404)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM profile_photos").fetchone()[0], 0)

    def test_private_profile_block_and_hidden_urls(self):
        _, url = self.save()
        self.request(self.b, url)
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.ids[0],))
        self.request(self.a, url)
        self.request(self.b, url, status=404)
        self.assertNotIn(url, self.b.request("GET", "/profile/archive0")[2])
        with self.db:
            self.db.execute("INSERT INTO follows(follower_id,following_id,created_at) VALUES(?,?,?)",
                            (self.ids[1], self.ids[0], social_app.now_iso()))
        self.request(self.b, url)
        self.assertIn(url, self.b.request("GET", "/messages/archive0")[2])
        with self.db:
            self.db.execute("UPDATE users SET age_band='13-15' WHERE id=?", (self.ids[0],))
        self.request(self.b, url, status=404)
        with self.db:
            self.db.execute("UPDATE users SET age_band='18+' WHERE id=?", (self.ids[0],))
        self.assertEqual(self.b.post_json("/users/archive0/block")[0], 200)
        self.request(self.b, url, status=404)
        self.assertNotIn(url, self.b.request("GET", "/messages/archive0")[2])

    def test_comment_discovery_and_people_use_same_revocable_picture(self):
        _, url = self.save()
        status, _, body = self.b.post_json("/posts", {"body": "Обговорюємо"})
        self.assertEqual(status, 201)
        comments = f'/posts/{json.loads(body)["id"]}/comments'
        self.assertEqual(self.a.post_json(comments, {"body": "Гарний початок!"})[0], 201)
        # Suggestions omit accounts we already follow. Explicit name search
        # must still show the same revocable picture after following them.
        status, _, suggestions = self.b.request("GET", "/people")
        self.assertEqual(status, 200)
        self.assertIn(url, suggestions)
        self.assertNotIn(url, Client(self.a.port).request("GET", "/people")[2])
        self.assertEqual(self.b.post_json("/users/archive0/follow")[0], 200)
        status, _, suggestions = self.b.request("GET", "/people")
        self.assertEqual(status, 200)
        self.assertNotIn(url, suggestions)
        self.assertNotIn('href="/profile/archive0"', suggestions)
        pages = [comments, "/?feed=all", "/notifications", "/people?q=archive0",
                 "/search?q=archive0", "/connections?tab=following"]
        for path in pages:
            status, _, body = self.b.request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertIn(url, body, path)
            self.assertNotIn(url, Client(self.a.port).request("GET", path)[2], path)
        self.assertEqual(self.a.post_json("/users/archive1/block")[0], 200)
        for path in [*pages, "/people"]:
            self.assertNotIn(url, self.b.request("GET", path)[2], path)

    def test_rejects_wrong_account_tokens_and_bad_image_data(self):
        target = "/settings/profile-photo"
        self.request(Client(self.a.port), target, self.raw, status=401)
        self.request(self.a, target, self.raw, status=403, **{"X-CSRF-Token": self.b.csrf()})
        self.request(self.a, target, self.raw, status=403, **{"Sec-Fetch-Site": "cross-site"})
        self.request(self.a, target, self.raw, status=415, **{"Content-Type": "image/png"})
        # The server rejects an oversized Content-Length before reading any
        # bytes. Sending the body can race the intentional socket close.
        rejection = self.request(self.a, target, b"", status=413,
                                 **{"Content-Length": str(512 * 1024 + 1)})
        self.assertEqual(rejection["error"], "size")
        self.request(self.a, target, b"<svg></svg>", status=400)
        fake = self.raw[:self.raw.index(b"\xff\xda")]+b"\xff\xd9"
        self.assertEqual(social_app.inspect_image(fake), ("jpg", "image/jpeg", 512, 512))
        self.request(self.a, target, fake, status=400)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM profile_photos").fetchone()[0], 0)
