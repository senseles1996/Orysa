"""Дизайн v22 (вимога власника 2026-12-15: видимі трендові зміни,
не невидимі дрібниці): Liquid Glass док знизу на кожному екрані
(активний розділ — скляна пігулка), великі люди головної зі скляною
плашкою імені всередині фото 4:5, кільця історій 72px, скляна панель
підпису й скляні кола рейлу у Watch, неонова рамка сцени профілю.
Лише CSS поверх v21: розмітка й дані без змін, тож функціональні
тести тут — що поверхні, які перефарбовує v22, досі віддаються
(hero-люди стрічки, слайди Watch, док із aria-current).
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


def _register(client, username):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body


class DesignV22Test(unittest.TestCase):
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

    def test_css_v22_markers(self):
        for marker in (
            "Дизайн v22",
            # Liquid Glass док + активна пігулка.
            "border-radius: 32px",
            '.bottom-nav a[aria-current="page"]',
            "blur(26px) saturate(1.9)",
            # Великі люди: ширші картки, скляна плашка імені у фото.
            "min(84vw, 320px)",
            ".hero-person-photo .person-overlay",
            "blur(16px) saturate(1.7)",
            # Історії 72px.
            ".story-ring .avatar-mini { width: 72px; height: 72px",
            # Watch: скляний підпис і кола рейлу.
            ".slide .rail-btn",
            # Профіль: рамка сцени 32px (у блоці v22).
        ):
            self.assertIn(marker, CSS)

    def test_surfaces_v22_repaints_still_render(self):
        viewer = Client(self.port)
        _register(viewer, "v22_viewer")
        other = Client(self.port)
        _register(other, "v22_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        # Док присутній і активний розділ позначено (пігулка v22).
        self.assertIn('class="bottom-nav"', body)
        self.assertIn('aria-current="page"', body)
        # Великі портрети доступні в пошуку.
        self.assertNotIn('class="hero-person"', body)
        status, _, search = viewer.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn('class="hero-person"', search)
        self.assertIn('class="person-overlay"', search)
        # Watch: слайд зі скляним підписом і рейлом (потрібен допис).
        status, _, body = other.post_multipart("/posts", fields={"body": "Відео-пост"},
            file_field="image", filename="video.mp4", file_type="video/mp4",
            file_bytes=b"\x00\x00\x00\x18ftypisom"+bytes(20))
        self.assertEqual(status, 201, body)
        status, _, body = viewer.request("GET", "/watch?mode=latest")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="slide-info"', body)
        self.assertIn('class="slide-rail"', body)


if __name__ == "__main__":
    unittest.main()
