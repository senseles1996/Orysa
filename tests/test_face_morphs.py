"""Морфи голови (static/face-morphs.js) у Node: смуги вилиць/щелепи/
довжини, нерухоме тіло, оборотність, кламп параметрів."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DRIVER = """
const { deformHeadPositions } = require(process.argv[1]);
// вилиці, щелепа, тіло, маківка
const orig = new Float32Array([
  0.08, 1.49, 0.10,  0.05, 1.38, 0.10,  0.20, 1.00, 0.0,  0.0, 1.60, 0.05]);
const wide = deformHeadPositions(orig,
  { face_width: 1.15, face_length: 1, jaw_width: 0.85 });
const long = deformHeadPositions(orig,
  { face_width: 1, face_length: 1.15, jaw_width: 1 });
const ident = deformHeadPositions(orig,
  { face_width: 1, face_length: 1, jaw_width: 1 });
const clamped = deformHeadPositions(orig,
  { face_width: 9, face_length: 0, jaw_width: -3 });
console.log(JSON.stringify({
  cheek: wide[0], jaw: wide[3], bodyX: wide[6], bodyY: wide[7],
  topY: long[10], eyeY: long[1],
  identity: Array.from(ident).join() === Array.from(orig).join(),
  clampCheek: clamped[0], finite: Array.from(clamped).every(Number.isFinite),
}));
"""


@unittest.skipUnless(shutil.which("node"), "Node недоступний")
class FaceMorphsTest(unittest.TestCase):
    def test_morph_bands(self):
        proc = subprocess.run(
            ["node", "-e", DRIVER, str(ROOT / "static" / "face-morphs.js")],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertGreater(r["cheek"], 0.085)      # вилиці ширші
        self.assertLess(r["jaw"], 0.048)           # щелепа вужча
        self.assertAlmostEqual(r["bodyX"], 0.20)   # тіло нерухоме
        self.assertAlmostEqual(r["bodyY"], 1.00)
        self.assertGreater(r["topY"], 1.62)        # довше обличчя
        self.assertGreater(r["eyeY"], 1.49)
        self.assertTrue(r["identity"])             # 1/1/1 = оригінал
        self.assertLessEqual(r["clampCheek"], 0.08 * 1.16)
        self.assertTrue(r["finite"])
