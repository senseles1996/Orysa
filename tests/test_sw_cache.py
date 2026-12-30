"""Service worker script must never be served with a long cache.

Regression test for the stale-PWA problem: /sw.js (and /static/sw.js)
used to go out with `Cache-Control: public, max-age=3600,
stale-while-revalidate=86400`, so browsers kept the old service worker
for up to a day and installed apps did not pick up new releases.
The fix serves sw.js with `no-cache` (ETag revalidation keeps it cheap).
Other unversioned static files keep their existing caching policy.
"""

import http.client
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")  # швидше в тестах
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402


class SwCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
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

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request("GET", path)
        response = conn.getresponse()
        response.read()
        headers = {k.lower(): v for k, v in response.getheaders()}
        status = response.status
        conn.close()
        return status, headers

    def test_sw_js_is_no_cache(self):
        for path in ("/sw.js", "/static/sw.js"):
            status, headers = self.get(path)
            self.assertEqual(status, 200, path)
            cache = headers.get("cache-control", "")
            self.assertIn("no-cache", cache, (path, cache))
            self.assertNotIn("max-age=3600", cache, (path, cache))
            # ETag stays, so revalidation can answer 304 without a body.
            self.assertIn("etag", headers, path)

    def test_other_static_keeps_existing_policy(self):
        status, headers = self.get("/static/app.js")
        self.assertEqual(status, 200)
        cache = headers.get("cache-control", "")
        self.assertIn("max-age=3600", cache)
        self.assertNotIn("no-cache", cache)


if __name__ == "__main__":
    unittest.main()
