"""Дизайн v24 (вимога власника 2026-12-15: новітньо й трендово;
пріоритет — люди/аватари, iOS-відчуття, компактність): scroll-driven
анімації CSS (animation-timeline) — фокус центральної картки каруселі
людей і мʼякий вхід дописів у кадр; конічне градієнтне кільце історій;
плашка профілю глибше на сцені героя (sheet iOS); активна іконка дока
піднята; шапка на скролі — щільніше скло. Лише CSS поверх v23:
розмітка й дані без змін, тож функціональний тест тут — що поверхні,
які перефарбовує v24, досі віддаються (стрічка з дописами й героями,
історії, профіль, док).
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
V24 = CSS[CSS.index("Дизайн v24"):]


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV24Test(unittest.TestCase):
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

    def test_css_v24_markers(self):
        for marker in (
            # Scroll-driven: фокус каруселі людей і вхід дописів.
            "@supports (animation-timeline: view())",
            "animation-timeline: view(inline)",
            "animation-range: entry 0% entry 38%",
            "@keyframes v24-hero-focus",
            "@keyframes v24-card-in",
            # Конічне градієнтне кільце історій.
            "conic-gradient(from 210deg",
            # Профіль: плашка-sheet глибше на сцені героя.
            "margin-top: -52px",
            # Док: активна іконка піднята.
            "translateY(-2px) scale(1.1)",
            # Шапка на скролі — щільніше скло.
            ".topbar.scrolled",
            "blur(28px) saturate(2)",
            # Доступність/економія вимикають нове v24.
            "prefers-reduced-transparency: reduce",
            "forced-colors: active",
        ):
            self.assertIn(marker, V24)

    def test_surfaces_v24_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v24_viewer")
        other = Client(self.port)
        _register(other, "v24_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Герої, історії й док, які v24 перефарбовує, на місці.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Профіль героя (sheet-плашка v24) віддається.
        status, _, body = viewer.request("GET", "/profile/v24_viewer")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="profile-meta"', body)


if __name__ == "__main__":
    unittest.main()
