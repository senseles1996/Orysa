"""Keep the shared Orysa identity and author controls across parallel edits."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class OrysaDesignTest(unittest.TestCase):
    def test_brand_and_studio_styles_are_present(self):
        css = (ROOT / "static/styles.css").read_text()
        self.assertTrue((ROOT / "static/orysa-infinity.svg").is_file())
        for marker in ("/static/orysa-infinity.svg", ".caption-panel", ".caption-bar",
                       ".item-viewer-frame", ".item-expand", ".watch-feedback",
                       ".watch-paging", ".slide .watch-progress", "--world-offset"):
            self.assertIn(marker, css)
        self.assertEqual(css.count("{"), css.count("}"))
