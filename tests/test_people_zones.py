"""Інтеграція зон людей (people-* P0, 2026-12-14): 4-й морф щік,
розширені палітри шкіри/волосся, портретне світло, тканинний sheen."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as app_module  # noqa: E402


class PeopleZonesTest(unittest.TestCase):
    def test_skin_palette_has_eight_even_tones(self):
        tones = [v for v, _ in app_module.AVATAR_OPTIONS["skin_tone"]]
        self.assertEqual(len(tones), 8)
        self.assertIn("#b87a45", tones)
        self.assertIn("#402a18", tones)
        lum = [sum(int(t[i:i + 2], 16) for i in (1, 3, 5)) for t in tones]
        self.assertEqual(lum, sorted(lum, reverse=True))

    def test_hair_palette_has_platinum_and_violet(self):
        colors = [v for v, _ in app_module.AVATAR_OPTIONS["hair_color"]]
        self.assertIn("#e8e0cc", colors)
        self.assertIn("#6b3fa0", colors)

    def test_cheek_full_is_validated_and_clamped(self):
        self.assertIn("cheek_full", app_module.FACE_PARAMS)
        self.assertEqual(app_module.DEFAULT_AVATAR["cheek_full"], 1.0)
        cfg = app_module.validate_avatar_config({"cheek_full": 9})
        self.assertEqual(cfg["cheek_full"], 1.15)
        cfg = app_module.validate_avatar_config({"cheek_full": "x"})
        self.assertEqual(cfg["cheek_full"], 1.0)

    def test_face_morphs_knows_cheek_full(self):
        src = (ROOT / "static" / "face-morphs.js").read_text(encoding="utf-8")
        self.assertIn("params.cheek_full", src)
        self.assertIn("cfg.cheek_full", src)
        self.assertIn("cheekFullW", src)

    def test_photo3d_plumbs_cheek_full(self):
        src = (ROOT / "static" / "photo3d.js").read_text(encoding="utf-8")
        self.assertIn("cheek_full", src)
        self.assertIn("photo3d-cheek-full", src)
        node = ROOT / "tests" / "_cheek_check.cjs"
        node.write_text(
            "const {deformHeadPositions} = require('/tmp/face-morphs.cjs');\n"
            "const orig = new Float32Array([0.05,1.48,0.09, 0.05,1.20,0.09]);\n"
            "const full = deformHeadPositions(orig,"
            " {face_width:1,face_length:1,jaw_width:1,cheek_full:1.15});\n"
            "const base = deformHeadPositions(orig,"
            " {face_width:1,face_length:1,jaw_width:1,cheek_full:1});\n"
            "if (!(full[2] > base[2])) process.exit(1);\n"
            "if (full[5] !== base[5]) process.exit(2);\n",
            encoding="utf-8")
        (Path("/tmp/face-morphs.cjs")).write_text(
            (ROOT / "static" / "face-morphs.js").read_text(encoding="utf-8"),
            encoding="utf-8")
        import subprocess
        result = subprocess.run(["node", str(node)], capture_output=True)
        node.unlink()
        self.assertEqual(result.returncode, 0, result.stderr.decode())

    def test_avatar_light_and_materials(self):
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        bundle = (ROOT / "static" / "avatar3d.js").read_text(encoding="utf-8")
        self.assertIn("toneMappingExposure = 1.26", src)
        self.assertIn("face ? 2.9 : 2.2", src)
        self.assertIn("p.envMapIntensity = 0.5", src)
        self.assertIn("lerp(new THREE.Color(0xffffff), 0.55)", src)
        self.assertIn("1.26", bundle)

    def test_swallow_micro_motion(self):
        # people-motion P0 №1: ковтання раз на ~26 с, амплітуда ≤0.01,
        # лише spine_03/neck_01, калібровані фази дихання/кліпання цілі.
        src = (ROOT / "tools" / "avatar3d-entry.js").read_text(encoding="utf-8")
        self.assertIn("swallowPhase = (t % 26) / 1.1", src)
        self.assertIn("Math.sin(swallowPhase * Math.PI) * 0.008", src)
        self.assertIn("breathPhase < 0.38", src)
        self.assertIn("blinkCurve", src)

    def test_photo3d_page_has_cheek_slider(self):
        src = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('("cheek_full", "Повнота щік", "0.85", "1.15"', src)


if __name__ == "__main__":
    unittest.main()
