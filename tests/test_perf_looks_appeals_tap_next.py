"""Свіжий прохід координатора 9 (coord-fresh9, лише нові знахідки):
1) Черга модерації: скарги мали LIMIT 100, held-дописи LIMIT 50, а
   апеляції — жодного LIMIT, хоча кожна рендериться карткою .mod-card
   із двома формами. Тепер LIMIT 100, як у скарг.
2) /looks: до 50 своїх + 50 публічних карток .look-card (canvas +
   рейка речей у кожній) не мали content-visibility, хоча .card.post/
   .item-card/.story-card і .game-card (через .game-grid > *) мали.
   Окреме правило лише для .look-card, загальний .card не чіпано.
3) Цілі дотику: чотири пізні правила опускали min-height нижче
   власного стандарту проєкту 44px (.chip/.btn/button на styles.css):
   summary меню допису в .post-meta — 36px, .btn-voice — 40px,
   чипи watch-tabs і world-tabs — 40px. Тепер усі 44px.
Свідомо не чіпано: таблицю гаманця (content-visibility на <tr>
ненадійний), чернетки без LIMIT (свідоме рішення fresh7), текстову
line-clamp висоту 40px (не інтерактивний елемент).
"""

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "app.py").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")


class AppealsLimitTest(unittest.TestCase):
    def test_appeals_query_is_capped_like_reports(self):
        self.assertIn(
            '" WHERE a.status = \'open\' ORDER BY a.id ASC"\n'
            '                " LIMIT 100")', SRC)


class LookCardPerfTest(unittest.TestCase):
    def test_look_card_has_content_visibility(self):
        self.assertIn(
            ".look-card {\n  content-visibility: auto; "
            "contain-intrinsic-size: auto 320px; }", CSS)

    def test_looks_queries_stay_capped(self):
        # Обидва списки /looks лишаються з LIMIT 50: правило вище має
        # сенс лише разом із серверною стелею.
        self.assertIn('" ORDER BY id DESC LIMIT 50", (viewer["id"],))',
                      SRC)
        self.assertIn('" ORDER BY l.uses DESC, l.id DESC LIMIT 50",',
                      SRC)


class TapTargetsTest(unittest.TestCase):
    def test_no_interactive_rule_below_44px(self):
        for marker in (
                "font-weight: 600; min-height: 44px; gap: 6px; }",
                ".btn-voice { padding: .5rem .9rem;",
                "body.watch-page .watch-tabs a.chip { font-size: 15px; "
                "min-height: 44px; }",
                "min-height: 44px; display: inline-flex; "
                "align-items: center; }"):
            self.assertIn(marker, CSS)
        self.assertNotIn("min-height: 36px; gap: 6px", CSS)
        self.assertNotIn("watch-tabs a.chip { font-size: 15px; "
                         "min-height: 40px", CSS)

    def test_voice_button_rule_is_44px(self):
        start = CSS.index(".btn-voice {")
        self.assertIn("min-height: 44px", CSS[start:start + 200])


if __name__ == "__main__":
    unittest.main()
