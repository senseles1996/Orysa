"""Дизайн v28 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
кінематографічний грейд фото людей (saturate/contrast); вертикальний
паралакс героя профілю (view(block)); неонове сяйво активної іконки
doka; font-optical-sizing: auto; компактніша рейка історій (.55rem).
Лише CSS поверх v27: розмітка й дані без змін, тож функціональний
тест тут — що поверхні, які перефарбовує v28, досі віддаються
(стрічка з героями/історіями, профіль, док).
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
V28 = CSS[CSS.index("Дизайн v28"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV28Test(unittest.TestCase):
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

    def test_css_v28_markers(self):
        for marker in (
            # Люди: кінематографічний грейд.
            "filter: saturate(1.08) contrast(1.04)",
            ".hero-person-photo canvas, .person-photo canvas, .person-photo img",
            # Профіль: вертикальний паралакс героя.
            "@keyframes v28-profile-drift",
            "transform: translateY(26px) scale(1.06)",
            "animation-timeline: view(block)",
            ".profile-head .avatar-3d canvas",
            # Док: неонове сяйво активної іконки.
            "drop-shadow(0 0 10px rgba(157,107,255,.55))",
            # Типографіка iOS і компактність рейки історій.
            "body { font-optical-sizing: auto; }",
            ".stories-list { gap: .55rem; }",
            # Доступність/економія вимикають нове v28.
            "prefers-reduced-motion: reduce",
            "prefers-reduced-data: reduce",
            "forced-colors: active",
            "filter: none",
        ):
            self.assertIn(marker, V28)

    def test_surfaces_v28_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v28_viewer")
        other = Client(self.port)
        _register(other, "v28_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої, рейка історій і док, які v28 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('story-ring', body)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Профіль (sheet і статистика v28) віддається.
        status, _, body = viewer.request("GET", "/profile/v28_viewer")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="profile-meta"', body)
        self.assertIn('class="profile-stats"', body)


if __name__ == "__main__":
    unittest.main()
