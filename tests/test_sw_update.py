"""PWA-оновлення: /sw.js не живе у HTTP-кеші, а ім'я кешу оболонки —
версія статики поточного деплою. Інакше телефон власника тижнями
показує стару версію застосунку після деплою.

Запуск із кореня: python3 -m unittest discover -s tests
"""

import http.client
import os
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402


def get(port, path, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request("GET", path, headers=headers or {})
    resp = conn.getresponse()
    body = resp.read().decode("utf-8", errors="replace")
    hdrs = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, hdrs, body


class ServiceWorkerUpdateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, db_path)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_sw_no_cache_and_version_substituted(self):
        status, hdrs, body = get(self.port, "/sw.js")
        self.assertEqual(status, 200)
        # Браузер має перевіряти свіжість SW при кожному відкритті,
        # а не брати його з HTTP-кешу (раніше було max-age=3600 + SWR).
        self.assertIn("no-cache", hdrs.get("cache-control", ""))
        self.assertNotIn("max-age=3600", hdrs.get("cache-control", ""))
        # Плейсхолдер версії підставлено сервером: ім'я кешу = поточна
        # версія статики, тож новий деплой = новий кеш оболонки.
        self.assertNotIn("__SW_VERSION__", body)
        self.assertIn("orysa-shell-" + social_app.static_version(), body)
        self.assertIn("/static/styles.css?v=" +
                      social_app.static_version(), body)

    def test_sw_etag_revalidation(self):
        _, hdrs, _ = get(self.port, "/sw.js")
        etag = hdrs.get("etag")
        self.assertTrue(etag)
        status, hdrs2, body = get(
            self.port, "/sw.js", headers={"If-None-Match": etag})
        self.assertEqual(status, 304)
        self.assertIn("no-cache", hdrs2.get("cache-control", ""))
        self.assertEqual(body, "")

    def test_changed_shell_invalidates_validator_without_changing_release_source(self):
        with patch.object(social_app, "static_version", return_value="ac12"):
            _, headers, _ = get(self.port, "/sw.js")
        with patch.object(social_app, "static_version", return_value="b230"):
            code, updated, body = get(self.port, "/sw.js?v=b230",
                headers={"If-None-Match": headers["etag"]})
            self.assertEqual(code, 200)
            self.assertNotEqual(headers["etag"], updated["etag"])
            self.assertEqual(updated["cache-control"], "no-cache")
            self.assertIn("orysa-shell-b230", body)
            self.assertIn("/static/app.js?v=b230", body)
            _, source_headers, source = get(self.port, "/static/sw.js?release=test")
            self.assertEqual(source_headers["cache-control"], "no-cache")
            self.assertEqual(source, (ROOT / "static/sw.js").read_text(encoding="utf-8"))

    def test_sw_source_has_version_placeholder(self):
        src = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")
        self.assertIn('const CACHE = "orysa-shell-__SW_VERSION__";', src)
        # Оболонка при install тягнеться повз HTTP-кеш.
        self.assertIn('cache: "reload"', src)
        # Версія статики залежить і від самого sw.js: правка лише SW
        # теж має міняти версію (інакше підстановка не оживе).
        import inspect
        self.assertIn('"sw.js"', inspect.getsource(
            social_app.static_version))


if __name__ == "__main__":
    unittest.main()
