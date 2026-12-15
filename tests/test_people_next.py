"""Наступні кроки зон людей і dir-3d (2026-12-14): колір очей аватара,
двотонове процедурне текстурування базових 3D-речей, перф-пауза
вітрин речей поза екраном."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as app_module  # noqa: E402


class EyeColorTest(unittest.TestCase):
    def test_eye_color_palette_and_default(self):
        colors = [v for v, _ in app_module.AVATAR_OPTIONS["eye_color"]]
        self.assertEqual(len(colors), 6)
        for c in colors:
            self.assertRegex(c, r"^#[0-9a-f]{6}$")
        self.assertEqual(app_module.DEFAULT_AVATAR["eye_color"], "#3b2314")
        self.assertEqual(app_module.AVATAR_LABELS["eye_color"], "Колір очей")

    def test_eye_color_validation(self):
        cfg = app_module.validate_avatar_config({"eye_color": "#4a6741"})
        self.assertEqual(cfg["eye_color"], "#4a6741")
        self.assertIsNone(
            app_module.validate_avatar_config({"eye_color": "red"}))
        # Старий збережений образ без нового поля — значення за замовчуванням.
        cfg = app_module.validate_avatar_config({"body": "female"})
        self.assertEqual(cfg["eye_color"], "#3b2314")

    def test_eye_color_is_identity_not_look_transfer(self):
        # Як тон шкіри: чужі образи не переносять колір очей власника.
        self.assertIn("eye_color",
                      app_module.SocialHandler.LOOK_IDENTITY_FIELDS)

    def test_bundle_applies_eye_color_to_iris(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(
            encoding="utf-8")
        self.assertIn("cfg.eye_color", src)
        self.assertIn("/^iris$/i", src)
        self.assertIn("eye_color", bundle)


class Basic3DTexturingTest(unittest.TestCase):
    def test_finish_map_covers_all_items(self):
        keys = {key for key, *_ in app_module.BASIC_3D_ITEMS}
        self.assertEqual(set(app_module.BASIC_3D_FINISH), keys)
        for accent, finish in app_module.BASIC_3D_FINISH.values():
            self.assertRegex(accent, r"^#[0-9a-f]{6}$")
            self.assertIn(finish, ("fabric", "fur", "matte", "gloss"))

    def test_marketplace_passes_accent_and_finish(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"accent": BASIC_3D_FINISH[_key][0]', src)
        self.assertIn('"finish": BASIC_3D_FINISH[_key][1]', src)

    def test_item_viewer_two_tone_and_finish(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(
            encoding="utf-8")
        self.assertIn("makeItemDetailRoughness", src)
        self.assertIn("2166136261", src)  # FNV-хеш деталі → акцент
        self.assertIn("color.lerp(accent, 0.5)", src)
        self.assertIn("FINISH[opts.finish]", src)
        self.assertIn("2166136261", bundle)

    def test_item_viewer_pauses_offscreen(self):
        # Перф-аудит: rAF-цикл вітрини поза екраном не крутиться 60/с,
        # а перевіряє видимість таймером 250 мс.
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(
            encoding="utf-8")
        self.assertIn("}, 250);", src)
        self.assertIn("if (!visible || document.hidden)", src)


if __name__ == "__main__":
    unittest.main()
