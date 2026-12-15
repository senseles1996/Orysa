"""iOS feel v1 (зона people-iosfeel P0): пружини linear(), push-паралакс,
типографіка iOS, хедер на скролі."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class IosFeelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        cls.js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    def test_spring_tokens_are_real_linear_springs(self):
        for token in ("--spring-gentle", "--spring-snappy", "--spring-sheet"):
            self.assertIn(token + ": linear(", self.css)
        # snappy має переліт >1 (пружина), gentle — ні
        snappy = self.css.split("--spring-snappy:")[1].split(";")[0]
        self.assertIn("1.018", snappy)

    def test_push_transition_with_rtl_mirror(self):
        self.assertIn("ios-push-in .38s var(--spring-gentle)", self.css)
        self.assertIn("ios-push-out", self.css)
        self.assertIn('html[dir="rtl"] { --page-near: -12%; --page-far: 6%; }', self.css)
        self.assertIn("ios-pop-in", self.css)
        self.assertIn("ios-pop-out", self.css)
        self.assertIn("translateX(var(--page-near))", self.css)

    def test_sheets_on_spring(self):
        self.assertIn("sheet-in .55s var(--spring-sheet)", self.css)
        self.assertIn("confirm-in .45s var(--spring-snappy)", self.css)
        self.assertIn("translateY(100%)", self.css)

    def test_ios_type_scale(self):
        self.assertIn("--fs-large-title: 2.125rem", self.css)
        self.assertIn("letter-spacing: -0.022em", self.css)
        self.assertIn("font-size: 1.0625rem", self.css)  # body 17pt у rem

    def test_new_animations_respect_reduced_motion(self):
        block = self.css.split("iOS feel v1")[1]
        self.assertIn("prefers-reduced-motion: no-preference", block)

    def test_topbar_scrolled_from_app_js(self):
        self.assertIn('topbar.classList.toggle("scrolled"', self.js)
        self.assertIn(".topbar.scrolled", self.css)


if __name__ == "__main__":
    unittest.main()
