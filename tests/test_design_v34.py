"""Дизайн v34 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
неон Display P3 на екранах Apple, прогресивні squircle-кути фото
людей/сцени профілю/кнопки/дока, читабельні імена людей на фото
(тінь), дзеркальний відблиск скляної плашки профілю, компактніші
заголовки секцій і рейка людей. Лише CSS поверх v32: розмітка й
дані без змін, тож функціональний тест тут — що поверхні, які
перефарбовує v34, досі віддаються (стрічка, люди, профіль).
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
V34 = CSS[CSS.index("Дизайн v34"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV34Test(unittest.TestCase):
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

    def test_css_v34_markers(self):
        for marker in (
            # Чипи: скляні пігулки iOS.
            "backdrop-filter: blur(12px) saturate(1.5);",
            ".chip.selected {",
            "0 4px 16px color-mix(in srgb, var(--neon) 32%, transparent)",
            # Live-бейдж: скло поверх червоного.
            "background: rgba(216,31,71,.88);",
            "inset 0 1px 0 rgba(255,255,255,.35)",
            # Поля форм: 17px без авто-зуму iOS.
            'input[type="number"], textarea { font-size: 1.0625rem; }',
            # Люди Discover: пружинний натиск картки.
            ".person-card:active { transform: scale(.985);",
            # Компактність рейки історій і бейджів.
            ".stories-list { gap: .8rem; }",
            ".badges { gap: .4rem; }",
            # Доступність вимикає нове v34.
            "prefers-reduced-transparency: reduce",
            ".live-badge { background: #D81F47; }",
            "forced-colors: active",
        ):
            self.assertIn(marker, V34)

    def test_surfaces_v34_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v34_viewer")
        other = Client(self.port)
        _register(other, "v34_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Композер-пігулка, який v34 перефарбовує, на місці.
        self.assertIn("composer-collapsed", body)
        status, _, body = viewer.request("GET", "/people")
        self.assertEqual(status, 200, body[:200])
        # Пошук і картки людей, які v34 перефарбовує, на місці.
        self.assertIn('class="search-form"', body)
        self.assertIn('class="person-card"', body)
        status, _, body = viewer.request("GET", "/profile/v34_star")
        self.assertEqual(status, 200, body[:200])
        # Сцена й скляна плашка профілю, які v34 перефарбовує, на місці.
        self.assertIn("profile-meta", body)


if __name__ == "__main__":
    unittest.main()
