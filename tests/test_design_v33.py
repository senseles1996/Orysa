"""Дизайн v33 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
неон Display P3 на екранах Apple, прогресивні squircle-кути фото
людей/сцени профілю/кнопки/дока, читабельні імена людей на фото
(тінь), дзеркальний відблиск скляної плашки профілю, компактніші
заголовки секцій і рейка людей. Лише CSS поверх v32: розмітка й
дані без змін, тож функціональний тест тут — що поверхні, які
перефарбовує v33, досі віддаються (стрічка, люди, профіль).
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
V33 = CSS[CSS.index("Дизайн v33"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV33Test(unittest.TestCase):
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

    def test_css_v33_markers(self):
        for marker in (
            # Широка гама Display P3: той самий неон, глибший.
            "@media (color-gamut: p3)",
            "--neon: color(display-p3 0.702 0.533 1);",
            "--accent: color(display-p3 0.616 0.420 1);",
            # Squircle прогресивно, поверх радіусів.
            "@supports (corner-shape: squircle)",
            ".hero-person-photo, .profile-head .world-room,",
            "corner-shape: squircle;",
            # Люди: читабельні імена на фото.
            "text-shadow: 0 1px 12px rgba(10,6,20,.45);",
            ".person-overlay .person-sub { text-shadow: 0 1px 8px rgba(10,6,20,.4); }",
            # Профіль: дзеркальний відблиск плашки.
            "rgba(255,255,255,.14), rgba(255,255,255,0) 42%",
            # Компактність секцій і рейки людей.
            "h2 { margin-top: var(--sp-5); }",
            ".hero-people { margin-bottom: var(--sp-2); }",
            # Доступність вимикає нове v33.
            "forced-colors: active",
            ".profile-head .profile-meta { background-image: none; }",
        ):
            self.assertIn(marker, V33)

    def test_surfaces_v33_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v33_viewer")
        other = Client(self.port)
        _register(other, "v33_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Композер-пігулка, який v33 перефарбовує, на місці.
        self.assertIn("composer-collapsed", body)
        status, _, body = viewer.request("GET", "/people")
        self.assertEqual(status, 200, body[:200])
        # Пошук і картки людей, які v33 перефарбовує, на місці.
        self.assertIn('class="search-form"', body)
        self.assertIn('class="person-card"', body)
        status, _, body = viewer.request("GET", "/profile/v33_star")
        self.assertEqual(status, 200, body[:200])
        # Сцена й скляна плашка профілю, які v33 перефарбовує, на місці.
        self.assertIn("profile-meta", body)


if __name__ == "__main__":
    unittest.main()
