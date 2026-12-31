"""Дизайн v29 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
скляна глибина фото великих людей (скрім на всю висоту зі стопом 42%
+ inset-тіні на ::after); тактильний натиск фото героя (scale .985,
spring-snappy) і hover-підйом картки (-2px, лише миша); док — глибше
скло (blur 30px / saturate 2); рейка людей компактніша (sp-2).
Лише CSS поверх v28: розмітка й дані без змін, тож функціональний
тест тут — що поверхні, які перефарбовує v29, досі віддаються
(стрічка з героями, профіль, док).
"""
import os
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
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
V29 = CSS[CSS.index("Дизайн v29"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV29Test(unittest.TestCase):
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

    def test_css_v29_markers(self):
        for marker in (
            # Люди: скляна глибина фото героя.
            "linear-gradient(transparent 42%, rgba(10,6,18,.9))",
            "inset 0 1px 0 rgba(255,255,255,.22)",
            "inset 0 -34px 54px rgba(8,4,16,.38)",
            # Люди: тактильний натиск фото героя.
            ".hero-person-photo:active { transform: scale(.985); }",
            "transition: transform .35s var(--spring-snappy)",
            # Люди: hover-підйом картки героя (лише миша).
            ".hero-person-photo:hover { transform: translateY(-2px); }",
            "@media (hover: hover) and (prefers-reduced-motion: no-preference)",
            # Док: глибше скло.
            "blur(30px) saturate(2)",
            # Компактність рейки людей.
            ".hero-people-rail { padding-bottom: var(--sp-2); }",
            # Доступність вимикає нове v29.
            "prefers-reduced-motion: reduce",
            "forced-colors: active",
            ".hero-person-photo::after { box-shadow: none; }",
        ):
            self.assertIn(marker, V29)

    def test_surfaces_v29_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v29_viewer")
        other = Client(self.port)
        _register(other, "v29_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої й док, які v29 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Профіль віддається (сцена героя — сусідня поверхня стрічки).
        status, _, body = viewer.request("GET", "/profile/v29_viewer")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="profile-avatar world-room"', body)
        self.assertIn('class="profile-meta"', body)


if __name__ == "__main__":
    unittest.main()
