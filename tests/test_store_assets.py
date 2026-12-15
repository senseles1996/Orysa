"""Стор-асети (№38): метадані в лімітах сторів, без чужих брендів."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import store_assets  # noqa: E402


class StoreAssetsTest(unittest.TestCase):
    def test_metadata_within_limits(self):
        self.assertEqual(store_assets.check(), [])

    def test_png_size(self):
        self.assertEqual(
            store_assets.png_size(ROOT / "static" / "icon-512.png"),
            (512, 512))
        self.assertIsNone(store_assets.png_size(ROOT / "README.md"))


if __name__ == "__main__":
    unittest.main()
