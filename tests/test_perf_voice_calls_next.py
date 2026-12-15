"""Свіжий прохід координатора (2026-12-14, нові знахідки з кодом):
1) Голосові повідомлення в DM: <audio preload="metadata"> змушував
   браузер тягнути метадані кожного /voice/<id> при відкритті чату
   (історія — до 100 повідомлень), хоча тривалість сервер уже друкує
   текстом поруч. Тепер preload="none" (як відео дуетів/історій) і
   aria-label з EN-відповідником.
2) У styles.css не було жодного правила для audio: нативний плеєр
   ~300px переповнював бульбашку (max-width 75%) на вузьких екранах.
3) .call-history-row (історія дзвінків, LIMIT 50) — довгий однорідний
   список без content-visibility, на відміну від .comment/.person.
"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent


class VoicePreloadTest(unittest.TestCase):
    def test_voice_audio_is_lazy_and_labelled(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('<audio controls preload="none"', src)
        self.assertNotIn('<audio controls preload="metadata"', src)
        self.assertIn('aria-label="Голосове повідомлення"', src)
        # Тривалість і далі друкується сервером — плеєр без метаданих
        # не втрачає інформацію.
        self.assertIn('seconds // 60', src)

    def test_voice_label_has_english_counterpart(self):
        labels = (ROOT / "phrases_labels_en.py").read_text(encoding="utf-8")
        self.assertIn('"Голосове повідомлення": "Voice message"', labels)


class ChatAudioAndCallListCssTest(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    def test_bubble_audio_fits_bubble(self):
        rule = re.search(r"\.bubble audio \{[^}]*width: 100%;[^}]*"
                         r"max-width: 260px;", self.css)
        self.assertIsNotNone(rule)

    def test_call_history_rows_skip_offscreen_render(self):
        rule = re.search(r"\.call-history-row \{[^}]*"
                         r"content-visibility: auto;[^}]*"
                         r"contain-intrinsic-size: auto", self.css)
        self.assertIsNotNone(rule)


if __name__ == "__main__":
    unittest.main()
