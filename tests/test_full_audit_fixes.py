"""Фікси повного аудиту свіжими очима (full-audit-*, 2026-12-14):
P0 functional: CSP script-src 'self' блокує inline-обробники подій,
а єдина кнопка додавання історії на головному екрані покладалася
на onchange="this.form.submit()" (submit-кнопки у формі немає) —
вибір фото нічого не робив, історію з головного екрана створити
було неможливо. Тепер data-autosubmit-form + change-слухач у
app.js. P1: readonly-поле посилання-подарунка з onclick="this.select()"
— data-select-on-click + click-слухач. Регресійний тест: жодного
inline-обробника подій (on*=) у розмітці app.py взагалі.
"""
import os
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "app.py").read_text(encoding="utf-8")
APP_JS = (ROOT / "static" / "app.js").read_text(encoding="utf-8")


class FullAuditFixesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_no_inline_event_handlers_anywhere(self):
        bad = re.findall(r'\son(?:change|click|submit|input|load)="', SRC)
        self.assertEqual(bad, [])

    def test_story_form_uses_autosubmit_hook(self):
        self.assertIn("data-autosubmit-form", SRC)
        self.assertIn('input[data-autosubmit-form]', APP_JS)
        self.assertIn("input.form.submit()", APP_JS)

    def test_gift_link_field_uses_select_hook(self):
        self.assertIn("data-select-on-click", SRC)
        self.assertIn('input[data-select-on-click]', APP_JS)

    def test_feed_story_form_rendered_with_hook(self):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": "auditfix_user",
                  "display_name": "auditfix_user",
                  "password": "correct horse battery",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = client.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="story-add"', body)
        self.assertIn("data-autosubmit-form", body)
        self.assertNotIn("onchange=", body)


if __name__ == "__main__":
    unittest.main()
