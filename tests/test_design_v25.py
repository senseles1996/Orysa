"""Дизайн v25 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
док iOS 26 — підпис лише в активного розділу й скляний відблиск
Liquid Glass; поява через @starting-style; кільце історій обертає
градієнт через @property --ring-angle; великі люди — радіус 36px,
snap по центру, живе збільшення фото; імʼя профілю — Large Title
32px; композер росте за текстом (field-sizing); перф —
content-visibility карток людей у браузерах без scroll-timeline.
Лише CSS поверх v24: розмітка й дані без змін, тож функціональний
тест тут — що поверхні, які перефарбовує v25, досі віддаються
(стрічка з героями, док із підписами в розмітці, профіль).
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
V25 = CSS[CSS.index("Дизайн v25"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV25Test(unittest.TestCase):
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

    def test_css_v25_markers(self):
        for marker in (
            # Док iOS 26: підпис лише в активного + відблиск скла.
            ".bottom-nav a > span:last-child",
            ".bottom-nav a[aria-current=\"page\"] > span:last-child",
            "linear-gradient(180deg, rgba(255,255,255,.16)",
            "border-radius: 36px",
            # Найновіша поява першого кадру.
            "@starting-style",
            # Кільце історій: оберт градієнта через @property.
            "@property --ring-angle",
            "@keyframes v25-ring-spin",
            "conic-gradient(from var(--ring-angle)",
            # Великі люди: snap по центру й живе фото.
            "scroll-snap-align: center",
            "transform: scale(1.04)",
            # Профіль: iOS Large Title.
            "font-size: 32px",
            "letter-spacing: -0.022em",
            # Композер росте за текстом.
            "field-sizing: content",
            # Перф: рендер позаекранних людей пропускається.
            "@supports not (animation-timeline: view())",
            "content-visibility: auto",
            "contain-intrinsic-size: 320px 430px",
            # Доступність/економія вимикають нове v25.
            "prefers-reduced-data: reduce",
            "prefers-reduced-transparency: reduce",
            "forced-colors: active",
        ):
            self.assertIn(marker, V25)

    def test_surfaces_v25_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v25_viewer")
        other = Client(self.port)
        _register(other, "v25_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої й док, які v25 перефарбовує, на місці; підписи
        # розділів лишаються в розмітці (CSS лише ховає неактивні).
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Профіль (Large Title v25) віддається.
        status, _, body = viewer.request("GET", "/profile/v25_viewer")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="profile-meta"', body)


if __name__ == "__main__":
    unittest.main()
