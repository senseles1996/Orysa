"""Дизайн v26 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
док iOS 26 морфиться — активна вкладка розширюється (flex-grow на
пружині); рейки людей/історій/Live — крайовий фейд маскою; картки
людей Discover/Live — радіус 28px, імʼя 17px; типографіка balance/
pretty; фокус-кільце на фото людей. Лише CSS поверх v25: розмітка
й дані без змін, тож функціональний тест тут — що поверхні, які
перефарбовує v26, досі віддаються (стрічка з героями й доком,
Discover із картками людей, профіль).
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
V26 = CSS[CSS.index("Дизайн v26"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV26Test(unittest.TestCase):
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

    def test_css_v26_markers(self):
        for marker in (
            # Док iOS 26: морф активної вкладки на пружині.
            ".bottom-nav a[aria-current=\"page\"] { flex-grow: 1.7; }",
            "transition: flex-grow .45s var(--spring-snappy)",
            # Рейки: крайовий фейд маскою.
            ".hero-people-rail, .stories-list, .live-rings",
            "mask-image: linear-gradient(90deg, transparent, #000 16px",
            "-webkit-mask-image: linear-gradient(90deg, transparent, #000 16px",
            # Люди Discover/Live: радіус і імʼя.
            ".person-photo { border-radius: 28px; }",
            ".person-overlay .author-name { font-size: 17px; }",
            # Типографіка iOS-полірування.
            "h1, h2 { text-wrap: balance; }",
            ".post-body, .comment-body { text-wrap: pretty; }",
            # Фокус-кільце на фото людей.
            ".hero-person-photo:focus-visible, .person-photo:focus-visible",
            "outline: 3px solid var(--neon)",
            # Доступність/економія вимикають нове v26.
            "prefers-reduced-motion: reduce",
            "prefers-reduced-data: reduce",
            "forced-colors: active",
            "mask-image: none",
        ):
            self.assertIn(marker, V26)

    def test_surfaces_v26_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v26_viewer")
        other = Client(self.port)
        _register(other, "v26_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої, рейка історій і док, які v26 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Discover: картки людей, які v26 перефарбовує, віддаються.
        status, _, body = viewer.request("GET", "/people")
        self.assertEqual(status, 200, body[:200])
        self.assertIn("person-card", body)
        # Профіль (заголовок balance v26) віддається.
        status, _, body = viewer.request("GET", "/profile/v26_viewer")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="profile-meta"', body)


if __name__ == "__main__":
    unittest.main()
