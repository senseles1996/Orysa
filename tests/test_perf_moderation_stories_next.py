"""Свіжий прохід координатора 6 (нові знахідки з доказами в коді):
1) Відеодописи поза Watch: _post_image (не-autoplay) рендерив
   preload="metadata" — стрічка/профіль/пошук тягнули метадані
   кожного відео до взаємодії, хоча дует-оригінал, історії й
   голосові вже preload="none". Тепер теж "none".
2) Черга модерації: до 100 карток скарг із ~7 формами + апеляції
   й held без content-visibility; загальний .card чіпати не можна,
   тож карткам черги дано власний клас .mod-card із тим самим
   прийомом, що .comment/.person.
3) Відео історій не мало aria-label (відеодопис і дует мають,
   фото історій має alt) — додано за патерном фото історій.
"""

import json
import os
import re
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
MP4 = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
       + b"\x00" * 64)


class PostVideoPreloadTest(unittest.TestCase):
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

    def test_feed_video_post_does_not_preload_metadata(self):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": "lazyvid", "display_name": "Lazy",
            "password": "secret-password-1", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = client.post_multipart(
            "/posts", fields={"body": "Відео", "image_alt": "Кліп"},
            file_field="image", filename="clip.mp4", file_bytes=MP4,
            file_type="video/mp4")
        self.assertEqual(status, 201, body)
        _, _, feed = client.request("GET", "/")
        self.assertIn("<video", feed)
        self.assertIn('controls preload="none"', feed)
        self.assertNotIn('preload="metadata"', feed)
        # Підписи/монтаж не втрачено: aria-label лишився.
        self.assertIn('aria-label="Кліп"', feed)


class SourceAndCssTest(unittest.TestCase):
    def test_no_metadata_preload_left_for_post_videos(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("else 'controls preload=\"metadata\"')", src)

    def test_story_video_has_aria_label(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('aria-label="Відеоісторія користувача ', src)

    def test_moderation_cards_skip_offscreen_render(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        # Усі три типи карток черги позначені власним класом.
        self.assertGreaterEqual(src.count('class="card mod-card"'), 2)
        self.assertIn('<section class="card mod-card">', src)
        rule = re.search(r"\.mod-card \{[^}]*content-visibility: auto;"
                         r"[^}]*contain-intrinsic-size: auto", css)
        self.assertIsNotNone(rule)


if __name__ == "__main__":
    unittest.main()
