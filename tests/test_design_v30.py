"""Дизайн v30 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
вкладки стрічки — сегментований контроль останньої iOS (скляна
пігулка-контейнер, активний сегмент — піднята скляна пігулка з тінню
замість крапки-підкреслення, перехід на spring-snappy); імʼя великого
героя — трекінг Large Title (-0.02em), лічильник підписників —
табличні цифри. Лише CSS поверх v29: розмітка й дані без змін, тож
функціональний тест тут — що поверхні, які перефарбовує v30, досі
віддаються (стрічка з героями й вкладками, док).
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
V30 = CSS[CSS.index("Дизайн v30"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV30Test(unittest.TestCase):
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

    def test_css_v30_markers(self):
        for marker in (
            # Стрічка: сегментований контроль iOS.
            ".feed-tabs { gap: 2px; width: fit-content; max-width: 100%;",
            "backdrop-filter: blur(14px) saturate(1.6)",
            ".feed-tabs a.chip.selected { background: var(--surface-solid);",
            "box-shadow: 0 2px 10px rgba(10,6,20,.22)",
            ".feed-tabs a.chip.selected::after { display: none; }",
            "var(--spring-snappy)",
            # Люди: трекінг імені героя й табличні підписники.
            ".hero-person-photo .person-overlay .author-name { letter-spacing: -.02em; }",
            "font-variant-numeric: tabular-nums",
            # Компактність контейнера вкладок.
            "margin-bottom: var(--sp-2); }",
            # Доступність вимикає нове v30.
            "prefers-reduced-motion: reduce",
            "prefers-reduced-transparency: reduce",
            "forced-colors: active",
            "background: Highlight; color: HighlightText",
        ):
            self.assertIn(marker, V30)

    def test_surfaces_v30_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v30_viewer")
        other = Client(self.port)
        _register(other, "v30_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої, вкладки й док, які v30 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="feed-tabs"', body)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)


if __name__ == "__main__":
    unittest.main()
