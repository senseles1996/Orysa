"""Дизайн v27 (вимога власника 2026-12-15: швидше, якісніше, новітньо,
трендово; пріоритет — люди/аватари, iOS-відчуття, компактність):
паралакс-дрейф полотна великих людей вздовж рейки (view(inline));
підписи історій — еліпсис 76px; медіа дописів — радіус 20px;
профіль-sheet 28px і табличні цифри статистики; док — тихі неактивні
іконки й підпис активного вагою 650. Лише CSS поверх v26: розмітка
й дані без змін, тож функціональний тест тут — що поверхні, які
перефарбовує v27, досі віддаються (стрічка з героями/історіями/медіа,
профіль, док).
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
V27 = CSS[CSS.index("Дизайн v27"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV27Test(unittest.TestCase):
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

    def test_css_v27_markers(self):
        for marker in (
            # Великі люди: паралакс-дрейф полотна вздовж рейки.
            "@keyframes v27-hero-drift",
            "transform: translateX(-12px) scale(1.09)",
            "animation-timeline: view(inline)",
            "animation-range: entry 0% exit 100%",
            # Історії: еліпсис підпису на ширині кільця.
            ".story-ring > span:last-child",
            "max-width: 76px; overflow: hidden; text-overflow: ellipsis",
            # Медіа дописів: єдина шкала радіусів.
            ".post-media img, .post-media video { border-radius: 20px; }",
            # Профіль: sheet і табличні цифри.
            ".profile-head .profile-meta { border-radius: 28px; }",
            "font-variant-numeric: tabular-nums",
            # Док: тихі неактивні, впевнений активний підпис.
            ".bottom-nav a:not([aria-current=\"page\"]) .bn-icon { opacity: .82; }",
            "font-weight: 650; letter-spacing: -0.01em",
            # Доступність/економія вимикають нове v27.
            "prefers-reduced-motion: reduce",
            "prefers-reduced-data: reduce",
            "forced-colors: active",
            "white-space: normal",
        ):
            self.assertIn(marker, V27)

    def test_surfaces_v27_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v27_viewer")
        other = Client(self.port)
        _register(other, "v27_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої, рейка історій і док, які v27 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('story-ring', body)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Профіль (sheet і статистика v27) віддається.
        status, _, body = viewer.request("GET", "/profile/v27_viewer")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="profile-meta"', body)
        self.assertIn('class="profile-stats"', body)


if __name__ == "__main__":
    unittest.main()
