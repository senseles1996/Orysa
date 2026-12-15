"""Свіжий перф-прохід (2026-12-14, координатор):
1) _post_image робив до 3 is_file() на кожен відеодопис кожного
   рендера стрічки (постер + master/index HLS) — на диску Railway
   це десятки stat на сторінку. Тепер _media_derived_exists:
   позитивний кеш 5 с, негативний 1 с (постер/HLS зʼявляються
   асинхронно), стеля 512 записів, витіснення найстарішого.
2) Довгі списки рядків (.comment під дописом, .person у діалогах/
   сповіщеннях/підписниках — до 100 на сторінку) не мали
   content-visibility, на відміну від карток стрічок.
"""

import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class MediaProbeCacheTest(unittest.TestCase):
    def setUp(self):
        social_app._media_probe_cache.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        social_app._media_probe_cache.clear()
        self.tmp.cleanup()

    def test_positive_result_is_cached(self):
        target = self.dir / "a.poster.jpg"
        target.write_bytes(b"x")
        self.assertTrue(social_app._media_derived_exists(target))
        target.unlink()
        # У межах TTL повторний stat не робиться.
        self.assertTrue(social_app._media_derived_exists(target))

    def test_negative_result_is_cached_briefly(self):
        target = self.dir / "b-hls" / "master.m3u8"
        self.assertFalse(social_app._media_derived_exists(target))
        target.parent.mkdir(parents=True)
        target.write_bytes(b"#EXTM3U")
        # Негативний кеш короткий (1 с), але в його межах — той самий
        # результат без stat; свіжий постер не ховається надовго.
        self.assertFalse(social_app._media_derived_exists(target))

    def test_cache_is_bounded_with_oldest_eviction(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("len(_media_probe_cache) >= 512", src)
        self.assertIn(
            "_media_probe_cache.pop(next(iter(_media_probe_cache)))", src)

    def test_post_image_uses_probe_not_raw_is_file(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        body = src[src.index("def _post_image"):src.index(
            "def _profile_safety_controls")]
        self.assertNotIn(".is_file()", body)
        self.assertEqual(body.count("_media_derived_exists("), 3)
        self.assertIn('poster="/media/{stem}.poster.jpg"', body)
        self.assertIn('data-hls="/media/{stem}-hls/{hls_name}"', body)


class LongListContentVisibilityTest(unittest.TestCase):
    def test_comment_and_person_rows_skip_offscreen_render(self):
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        rule = re.search(r"\.comment, \.person \{[^}]*"
                         r"content-visibility: auto;[^}]*"
                         r"contain-intrinsic-size: auto", css)
        self.assertIsNotNone(rule)


if __name__ == "__main__":
    unittest.main()
