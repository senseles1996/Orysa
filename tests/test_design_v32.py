"""Дизайн v32 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
пошук — скляна пігулка iOS (17px без авто-зуму, неоновий фокус),
композер — скляна пігулка, міні-аватари — чітке кільце, імʼя карток
людей — вага 700, підпис — табличні цифри, неонове виділення,
компактніша сітка Discover. Лише CSS поверх v31: розмітка й дані без
змін, тож функціональний тест тут — що поверхні, які перефарбовує
v32, досі віддаються (стрічка з композером, люди з пошуком).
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
V32 = CSS[CSS.index("Дизайн v32"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV32Test(unittest.TestCase):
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

    def test_css_v32_markers(self):
        for marker in (
            # Дотик і виділення як в iOS.
            "html { -webkit-tap-highlight-color: transparent; }",
            "::selection { background: color-mix(in srgb, var(--neon) 38%, transparent); }",
            # Пошук: скляна пігулка, 17px, неоновий фокус.
            "backdrop-filter: blur(14px) saturate(1.6)",
            "font-size: 1.0625rem; padding: .65rem 1.1rem;",
            "0 6px 20px color-mix(in srgb, var(--neon) 28%, transparent)",
            # Композер: скляна пігулка.
            ".composer-collapsed { border-radius: 999px;",
            # Люди: кільце міні-аватарів, імʼя 700, табличний підпис.
            ".avatar-mini { box-shadow: inset 0 0 0 1px rgba(255,255,255,.08),",
            ".person-overlay .author-name { font-weight: 700; font-size: 17px; }",
            ".person-overlay .person-sub { font-variant-numeric: tabular-nums; }",
            # Компактність Discover.
            ".discover-grid { margin-top: var(--sp-3); }",
            # Доступність вимикає нове v32.
            "prefers-reduced-transparency: reduce",
            "forced-colors: active",
            "::selection { background: Highlight; color: HighlightText; }",
        ):
            self.assertIn(marker, V32)

    def test_surfaces_v32_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v32_viewer")
        other = Client(self.port)
        _register(other, "v32_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Композер-пігулка, який v32 перефарбовує, на місці.
        self.assertIn("composer-collapsed", body)
        status, _, body = viewer.request("GET", "/people")
        self.assertEqual(status, 200, body[:200])
        # Пошук і картки людей, які v32 перефарбовує, на місці.
        self.assertIn('class="search-form"', body)
        self.assertIn('class="person-card"', body)


if __name__ == "__main__":
    unittest.main()
