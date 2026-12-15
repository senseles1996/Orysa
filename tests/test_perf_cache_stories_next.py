"""Свіжий перф-прохід (dir-perf/dir-video, 2026-12-14):
1) Фото історій: fetchpriority="high" мала лише перша історія —
   раніше ВСІ фото сторінки історій були high і змагалися за канал,
   хоча відео поруч уже диференціювалися за story_index == 0.
2) Кеші статики/gzip: витіснення найстарішого запису замість
   повного clear(), який давав сплески перечитування/перестискання.
3) .story-card у правилі content-visibility довгих стрічок.
"""

import base64
import http.client
import os
import re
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
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")


class CacheEvictionSourceTest(unittest.TestCase):
    def test_caches_evict_oldest_not_clear_all(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("_gzip_cache.clear()", src)
        self.assertNotIn("_static_cache.clear()", src)
        # Обидва кеші витісняють за порядком вставлення dict.
        self.assertIn("self._gzip_cache.pop(next(iter(self._gzip_cache)))", src)
        self.assertIn("self._static_cache.pop(", src)
        self.assertIn("next(iter(self._static_cache))", src)

    def test_story_card_content_visibility(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        rule = re.search(r"\.card\.post[^{]*\{[^}]*content-visibility: auto",
                         css)
        self.assertIsNotNone(rule)
        self.assertIn(".story-card", rule.group(0))


class StoryImagePriorityTest(unittest.TestCase):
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

    def test_only_first_story_image_is_high_priority(self):
        status, headers, _ = self._request(
            "POST", "/register",
            body=urllib.parse.urlencode({
                "username": "prio_user", "display_name": "Prio",
                "password": "prio-password", "date_of_birth": "1990-01-01",
                "rules_accepted": "1"}),
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(status, 303)
        cookie = headers["set-cookie"].split(";", 1)[0]
        _, _, home = self._request("GET", "/", cookies=cookie)
        csrf = re.search(r'name="csrf-token" content="([^"]+)"', home).group(1)
        boundary = "----prio-boundary"
        for i in range(2):
            chunks = [
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="body"\r\n\r\nісторія {i}\r\n'.encode(),
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="csrf_token"\r\n\r\n{csrf}\r\n'.encode(),
                f"--{boundary}\r\nContent-Disposition: form-data; "
                'name="image"; filename="s.png"\r\n'
                "Content-Type: image/png\r\n\r\n".encode()
                + PNG + b"\r\n",
                f"--{boundary}--\r\n".encode()]
            status, _, body = self._request(
                "POST", "/stories", body=b"".join(chunks),
                headers={"Content-Type":
                         f"multipart/form-data; boundary={boundary}",
                         "Accept": "application/json"},
                cookies=cookie)
            self.assertIn(status, (201, 303), body)
        _, _, page = self._request("GET", "/stories/prio_user",
                                   cookies=cookie)
        imgs = re.findall(r'<img class="post-image"[^>]*>', page)
        self.assertEqual(len(imgs), 2, page[:2000])
        self.assertIn('fetchpriority="high"', imgs[0])
        self.assertNotIn('loading="lazy"', imgs[0])
        self.assertIn('fetchpriority="low"', imgs[1])
        self.assertIn('loading="lazy"', imgs[1])
        self.assertEqual(page.count('fetchpriority="high"'), 1)


if __name__ == "__main__":
    unittest.main()
