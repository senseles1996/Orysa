"""Дизайн v23 (вимога власника 2026-12-15: швидше, якісніше,
трендовіше; пріоритет — люди/аватари, iOS-відчуття, компактність):
плавуча скляна шапка на телефоні, активні вкладки — скляні пігулки,
подвійне світанкове кільце історій, градієнтний заголовок великих
людей і snap по центру, пружинний натиск кнопок/чипів, компактніша
стрічка. Лише CSS поверх v22: розмітка й дані без змін, тож
функціональний тест тут — що поверхні, які перефарбовує v23, досі
віддаються (шапка, hero-люди, вкладки стрічки, док).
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
V23 = CSS[CSS.index("Дизайн v23"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV23Test(unittest.TestCase):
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

    def test_css_v23_markers(self):
        for marker in (
            # Плавуча скляна шапка на телефоні.
            "border-radius: 26px",
            "blur(24px) saturate(1.8)",
            # Активні вкладки — скляні пігулки.
            ".feed-tabs a.chip.selected",
            ".world-tabs a.chip.chip-active",
            # Подвійне кільце історій світанок+неон.
            "0 0 0 4px var(--dawn)",
            "0 0 0 6px var(--neon)",
            # Великі люди: градієнтний заголовок, snap по центру, 22px.
            ".hero-people-head h2",
            "scroll-snap-align: center",
            "font-size: 22px",
            # Пружинний натиск iOS.
            ".btn:active, .chip:active, .rail-btn:active",
            "transform: scale(.96)",
            # Доступність/економія вимикають скло v23.
            "prefers-reduced-transparency: reduce",
            "forced-colors: active",
        ):
            self.assertIn(marker, V23)

    def test_surfaces_v23_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v23_viewer")
        other = Client(self.port)
        _register(other, "v23_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Шапка й док, які v23 перефарбовує, на місці.
        self.assertIn('class="topbar"', body)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Вкладки стрічки й hero-люди на місці.
        self.assertIn('class="feed-tabs"', body)
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="person-overlay"', search)


if __name__ == "__main__":
    unittest.main()
