"""Свіжий прохід координатора 8 (coord-fresh8, лише нові знахідки):
1) #tryon-video (AR-примірка) — живе відео без aria-label, що лишилося
   після coord-fresh7 (той прохід помилково назвав свої відео
   «єдиними, що лишалися»); оверлей-canvas поруч — без aria-hidden.
   Підпис через _p, EN — phrases_en.
2) .studio-export-source — відео без підпису й без aria-hidden; це
   робоче джерело експорту (studio-export.js читає duration, тому
   preload="metadata" свідомо лишається), а не плеєр для глядача —
   читач екрана його бачити не має.
3) Canvas «Битви образів» (.game-card) — єдиний avatar-canvas у
   app.py без role/aria-label/aria-hidden (міні — aria-hidden,
   герої — role="img" + label); поруч текст називає людину й голоси,
   тож aria-hidden="true", як у конкурсних мініаватарів.
Свідомо не чіпано: .game-grid > * уже має content-visibility,
бренд-продукти — .item-card (покрито), міські списки LIMIT 20.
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


class SourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = (ROOT / "app.py").read_text(encoding="utf-8")

    def test_tryon_video_labelled_and_overlay_hidden(self):
        self.assertIn(
            "aria-label=\"{self._p('Відео з камери для AR-примірки')}\"",
            self.src)
        self.assertIn('<canvas id="tryon-overlay" width="720" '
                      'height="960"\n                    '
                      'aria-hidden="true"></canvas>', self.src)

    def test_tryon_label_has_english_counterpart(self):
        en = (ROOT / "phrases_en.py").read_text(encoding="utf-8")
        self.assertIn('"Відео з камери для AR-примірки": '
                      '"Camera video for AR try-on"', en)

    def test_studio_export_source_hidden_from_at(self):
        self.assertIn('<video class="studio-export-source" '
                      'preload="metadata"\n                       '
                      'aria-hidden="true"', self.src)

    def test_game_battle_canvas_hidden_from_at(self):
        self.assertIn('data-avatar-hero="1" \'\n                '
                      'f\'aria-hidden="true"></canvas>\'', self.src)

    def test_no_unlabelled_video_left(self):
        # Кожен <video> у app.py: або aria-label, або aria-hidden.
        import re
        for m in re.finditer(r"<video\b[^>]*", self.src, re.S):
            tag = m.group(0)
            self.assertTrue(
                "aria-label" in tag or "aria-hidden" in tag,
                f"video without accessible name/hiding: {tag[:120]}")


class TryonPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_tryon_page_renders_labelled_video(self):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": "tryoner", "display_name": "Try",
            "password": "secret-password-1",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        _, _, page = client.request("GET", "/tryon")
        self.assertIn('id="tryon-video"', page)
        self.assertIn("Відео з камери для AR-примірки", page)
        self.assertIn('id="tryon-overlay" width="720" height="960"',
                      page)


if __name__ == "__main__":
    unittest.main()
