"""Стор-асети (№38): метадані в лімітах сторів, без чужих брендів."""

import json
import shutil
import tempfile
from unittest import mock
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

    def test_submission_requires_planned_files_for_both_locales(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(store_assets, "ROOT", Path(tmp)):
            store = Path(tmp) / "store"
            store.mkdir()
            source = ROOT / "store" / "metadata.json"
            shutil.copyfile(source, store / source.name)
            plan = json.loads(source.read_text(encoding="utf-8"))["screenshot_plan"]
            (Path(tmp) / "static").mkdir()
            shutil.copy(ROOT / "static" / "icon-512.png", Path(tmp) / "static")
            self.assertEqual(store_assets.check(), [])
            self.assertEqual(len(store_assets.check(submission=True)), 18)
            for locale in ("uk", "en"):
                folder = store / "screenshots" / locale
                folder.mkdir(parents=True)
                for entry in plan:
                    (folder / f"{entry['n']:02d}-{entry['screen']}.png").touch()
            def size(path):
                return {"icon-512.png": (512, 512), "icon-1024.png": (1024, 1024),
                        "feature-graphic-1024x500.png": (1024, 500)}.get(path.name, (1290, 2796))

            with mock.patch.object(store_assets, "png_size", size):
                self.assertEqual(store_assets.check(submission=True), [])
                next(folder.glob("*.png")).rename(folder / "unexpected.png")
                problems = store_assets.check(submission=True)
                self.assertEqual(len(problems), 2)
                self.assertIn("en/unexpected.png", problems[1])

    def test_png_size(self):
        self.assertEqual(
            store_assets.png_size(ROOT / "static" / "icon-512.png"),
            (512, 512))
        self.assertIsNone(store_assets.png_size(ROOT / "README.md"))


if __name__ == "__main__":
    unittest.main()
