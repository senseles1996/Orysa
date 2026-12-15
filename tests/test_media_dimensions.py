"""Розміри зображень при завантаженні: WebP-парсинг, БД, CLS-атрибути."""

import http.client
import os
import re
import struct
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def webp_vp8x(width, height):
    return (b"RIFF" + struct.pack("<I", 22) + b"WEBPVP8X"
            + struct.pack("<I", 10) + bytes(4)
            + (width - 1).to_bytes(3, "little")
            + (height - 1).to_bytes(3, "little"))


def webp_vp8l(width, height):
    packed = ((height - 1) << 14) | (width - 1)
    return (b"RIFF" + struct.pack("<I", 17) + b"WEBPVP8L"
            + struct.pack("<I", 5) + b"\x2f" + struct.pack("<I", packed))


def webp_vp8(width, height):
    return (b"RIFF" + struct.pack("<I", 18) + b"WEBPVP8 "
            + struct.pack("<I", 10) + bytes(3) + b"\x9d\x01\x2a"
            + struct.pack("<HH", width, height))


class InspectWebpTest(unittest.TestCase):
    def test_all_webp_subformats_give_dimensions(self):
        for payload in (webp_vp8x(640, 480), webp_vp8l(640, 480),
                        webp_vp8(640, 480)):
            self.assertEqual(social_app.inspect_image(payload),
                             ("webp", "image/webp", 640, 480))

    def test_webp_without_dimensions_or_oversize_rejected(self):
        self.assertIsNone(social_app.inspect_image(
            b"RIFF" + struct.pack("<I", 4) + b"WEBP" + bytes(20)))
        self.assertIsNone(social_app.inspect_image(webp_vp8x(20000, 10)))
        self.assertIsNone(social_app.inspect_image(webp_vp8l(8000, 8000)))

    def test_dims_attr(self):
        row = {"media_width": 640, "media_height": 480}
        self.assertEqual(social_app.SocialHandler._dims_attr(row),
                         ' width="640" height="480"')
        self.assertEqual(social_app.SocialHandler._dims_attr(
            {"media_width": 0, "media_height": 0}), "")
        self.assertEqual(social_app.SocialHandler._dims_attr({}), "")


class UploadDimensionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def _request(self, method, path, body=None, headers=None, cookies=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        hdrs = dict(headers or {})
        if cookies:
            hdrs["Cookie"] = cookies
        conn.request(method, path, body=body, headers=hdrs)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "replace")
        out = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, out, raw

    def test_post_and_story_store_and_render_dimensions(self):
        status, headers, _ = self._request(
            "POST", "/register",
            body=urllib.parse.urlencode({
                "username": "dims_user", "display_name": "Dims",
                "password": "dims-password", "date_of_birth": "1990-01-01",
                "rules_accepted": "1"}),
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(status, 303)
        cookie = headers["set-cookie"].split(";", 1)[0]
        _, _, home = self._request("GET", "/", cookies=cookie)
        csrf = re.search(r'name="csrf-token" content="([^"]+)"', home).group(1)

        boundary = "----dims-boundary"
        for path, fields in (("/posts", {"body": "фото", "image_alt": "x"}),
                             ("/stories", {"body": "історія"})):
            chunks = []
            for name, value in {**fields, "csrf_token": csrf}.items():
                chunks.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; "
                    f'name="{name}"\r\n\r\n{value}\r\n'.encode())
            chunks.append(
                f"--{boundary}\r\nContent-Disposition: form-data; "
                'name="image"; filename="p.webp"\r\n'
                "Content-Type: image/webp\r\n\r\n".encode()
                + webp_vp8x(640, 480) + b"\r\n")
            chunks.append(f"--{boundary}--\r\n".encode())
            status, _, body = self._request(
                "POST", path, body=b"".join(chunks),
                headers={"Content-Type":
                         f"multipart/form-data; boundary={boundary}",
                         "Accept": "application/json"},
                cookies=cookie)
            self.assertIn(status, (201, 303), body)

        with social_app.connect(self.db) as conn:
            post = conn.execute(
                "SELECT media_width, media_height FROM posts").fetchone()
            story = conn.execute(
                "SELECT media_width, media_height FROM stories").fetchone()
        self.assertEqual(tuple(post), (640, 480))
        self.assertEqual(tuple(story), (640, 480))

        _, _, home = self._request("GET", "/", cookies=cookie)
        self.assertIn('width="640" height="480"', home)
        _, _, stories = self._request("GET", "/stories/dims_user",
                                      cookies=cookie)
        self.assertIn('width="640" height="480"', stories)

    def test_backfill_old_media_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "old.db")
            uploads = Path(tmp) / "uploads"
            uploads.mkdir()
            name = "a" * 32 + ".webp"
            (uploads / name).write_bytes(webp_vp8l(320, 240))
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                conn.execute(
                    "INSERT INTO users (username, display_name,"
                    " password_hash, created_at)"
                    " VALUES ('old', 'Old', 'x', '2026-01-01')")
                conn.execute(
                    "INSERT INTO posts (author_id, body, image_name,"
                    " created_at) VALUES (1, '', ?, '2026-01-01')", (name,))
                conn.execute(
                    "INSERT INTO posts (author_id, body, image_name,"
                    " created_at) VALUES (1, '', ?, '2026-01-01')",
                    ("b" * 32 + ".webp",))  # файл відсутній — пропуск
                conn.commit()
            self.assertEqual(
                social_app.backfill_media_dimensions(db, str(uploads)), 1)
            with social_app.connect(db) as conn:
                dims = conn.execute(
                    "SELECT media_width, media_height FROM posts"
                    " ORDER BY id").fetchall()
            self.assertEqual([tuple(d) for d in dims], [(320, 240), (0, 0)])

    def test_css_keeps_aspect_ratio(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("height: auto", css.split(".post-image {")[1][:300])


if __name__ == "__main__":
    unittest.main()
