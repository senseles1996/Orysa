"""Статура build 0.9–1.1 (people-body P0) + iOS feel P1
(people-iosfeel: свайп-назад від краю, long-press меню допису)."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as app_module  # noqa: E402

DRIVER = """
const { deformBodyPositions, deformHeadPositions } = require(process.argv[1]);
// торс, шия, голова, нога
const orig = new Float32Array([
  0.20, 1.00, 0.10,  0.05, 1.32, 0.02,  0.05, 1.50, 0.02,  0.10, 0.50, 0.0]);
const wide = deformBodyPositions(orig, { build: 1.1 });
const ident = deformBodyPositions(orig, { build: 1 });
const clamped = deformBodyPositions(orig, { build: 9 });
const viaHead = deformHeadPositions(orig,
  { face_width: 1, face_length: 1, jaw_width: 1, cheek_full: 1, build: 0.9 });
console.log(JSON.stringify({
  torsoX: wide[0], torsoZ: wide[2], torsoY: wide[1],
  neckX: wide[3], headX: wide[6], legX: wide[9],
  identity: Array.from(ident).join() === Array.from(orig).join(),
  clampX: clamped[0], narrowX: viaHead[0],
}));
"""


class BuildParamTest(unittest.TestCase):
    def test_build_is_validated_and_clamped(self):
        self.assertIn("build", app_module.BODY_PARAMS)
        self.assertIn("build", app_module.SHAPE_PARAMS)
        self.assertEqual(app_module.DEFAULT_AVATAR["build"], 1.0)
        self.assertEqual(app_module.clamp_build_param(9), 1.1)
        self.assertEqual(app_module.clamp_build_param(0), 0.9)
        self.assertEqual(app_module.clamp_build_param("x"), 1.0)
        cfg = app_module.validate_avatar_config({"build": 1.07})
        self.assertEqual(cfg["build"], 1.07)
        cfg = app_module.validate_avatar_config({"build": 5})
        self.assertEqual(cfg["build"], 1.1)

    def test_build_ui_is_neutral_slider(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('id="avatar-build" data-testid="avatar-build"', src)
        self.assertIn('min="0.9" max="1.1" step="0.01"', src)
        self.assertIn('("build", "Статура", "0.9", "1.1", "0.01")', src)
        # жодних підписів «товстий/худий» і ваги цифрами (специфікація)
        self.assertNotIn("товст", src.lower().split("статура")[0][-2000:])

    def test_poster_and_editor_plumb_build(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('"cheek_full", "build"]', js)
        self.assertIn('getElementById("avatar-build")', js)
        self.assertIn("editorConfig.build", js)
        p3 = (ROOT / "static" / "photo3d.js").read_text(encoding="utf-8")
        self.assertIn('$("photo3d-build")', p3)
        self.assertIn('"photo3d-build"]', p3)

    @unittest.skipUnless(shutil.which("node"), "Node недоступний")
    def test_body_morph_bands(self):
        proc = subprocess.run(
            ["node", "-e", DRIVER, str(ROOT / "static" / "face-morphs.js")],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertGreater(r["torsoX"], 0.20)          # торс ширший
        self.assertGreater(r["torsoZ"], 0.10)          # і глибший
        self.assertAlmostEqual(r["torsoY"], 1.00)      # зріст незмінний
        self.assertAlmostEqual(r["neckX"], 0.05)       # шия нерухома
        self.assertAlmostEqual(r["headX"], 0.05)       # голова нерухома
        self.assertAlmostEqual(r["legX"], 0.10)        # ноги поза смугою
        self.assertTrue(r["identity"])                 # build=1 — оригінал
        self.assertLessEqual(r["clampX"], 0.20 * 1.101)  # кламп 1.1
        self.assertLess(r["narrowX"], 0.20)            # build 0.9 звужує


class IosFeelP1Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

    def test_edge_swipe_back_uses_native_history(self):
        self.assertIn("window.history.back()", self.js)
        self.assertIn('addEventListener("touchstart"', self.js)
        self.assertIn("history.length < 2", self.js)
        # жест не стартує з полів/канваса/горизонтальних рейок
        self.assertIn("[data-no-edge-back]", self.js)
        self.assertIn("MAX_DY = 48", self.js)

    def test_longpress_opens_existing_post_menu(self):
        self.assertIn('closest("article.post")', self.js)
        self.assertIn('querySelector("details.share-menu")', self.js)
        self.assertIn("550", self.js)
        self.assertIn("longpress-active", self.js)
        # нативне меню після long-press глушиться лише на картці допису
        self.assertIn('addEventListener("contextmenu"', self.js)

    def test_longpress_feedback_respects_reduced_motion(self):
        block = self.css.split("iOS feel v2")[1]
        self.assertIn("prefers-reduced-motion: no-preference", block)
        self.assertIn(".post.longpress-active", block)
        self.assertIn("var(--spring-snappy)", block)


if __name__ == "__main__":
    unittest.main()
