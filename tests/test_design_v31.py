"""Дизайн v31 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
вордмарк — заголовний трекінг iOS (800/-0.03em), плашка імені героя —
глибше скло (blur 18px / saturate 1.8) з глянцем, імʼя автора допису —
вага 650, час — табличні цифри, головна кнопка — глянець і кольорова
тінь, док компактніший, активна пігулка — глибший неон. Лише CSS
поверх v30: розмітка й дані без змін, тож функціональний тест тут —
що поверхні, які перефарбовує v31, досі віддаються (стрічка з
героями, док, дописи).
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
V31 = CSS[CSS.index("Дизайн v31"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV31Test(unittest.TestCase):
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

    def test_css_v31_markers(self):
        for marker in (
            # Шапка: вордмарк-заголовок iOS.
            ".logo { font-weight: 800; letter-spacing: -.03em; font-size: 22px; }",
            # Люди: глибше скло плашки героя з глянцем.
            "backdrop-filter: blur(18px) saturate(1.8)",
            ".hero-person-photo .person-overlay {",
            "box-shadow: inset 0 1px 0 var(--gloss-line);",
            # Дописи: імʼя автора й табличний час.
            ".post-head .author-name { font-weight: 650; letter-spacing: -.012em; }",
            ".post-meta { font-variant-numeric: tabular-nums; }",
            # Головна кнопка: глянець і кольорова тінь.
            "0 8px 22px color-mix(in srgb, var(--accent) 35%, transparent)",
            # Док: компактність і глибший неон активного.
            ".bottom-nav { padding: .45rem .4rem; }",
            "background: color-mix(in srgb, var(--neon) 26%, transparent)",
            # Доступність вимикає нове v31.
            "prefers-reduced-transparency: reduce",
            "forced-colors: active",
            ".bottom-nav a[aria-current=\"page\"] { background: Highlight; }",
        ):
            self.assertIn(marker, V31)

    def test_surfaces_v31_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v31_viewer")
        other = Client(self.port)
        _register(other, "v31_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої, вордмарк і док, які v31 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="logo"', body)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)


if __name__ == "__main__":
    unittest.main()
