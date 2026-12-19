"""Регресійний тест геометрії 3D-аватара.

Запускає справжній `buildAvatar` з static/app.js у Node (без браузера) для
кожного значення каталогу гардероба й перевіряє, що геометрія скінченна,
непорожня та в розумних межах. Якщо Node недоступний — тест пропускається.
"""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402

NODE_DRIVER = """
const fs = require('fs');
// Evaluate only the procedural avatar/export code. UI setup needs a browser.
const app = fs.readFileSync(process.argv[1], 'utf8');
const src = app.slice(app.indexOf('function hexRgb('), app.indexOf('function makeAvatarPoster('));
require('vm').runInThisContext(
  src + ';globalThis.__buildAvatar = buildAvatar;'
  + 'globalThis.__avatarToGltf = avatarToGltf;');
const catalog = JSON.parse(process.argv[2]);
const defaults = JSON.parse(process.argv[3]);
const results = [];
for (const [field, values] of Object.entries(catalog)) {
  for (const value of values) {
    const cfg = { ...defaults, [field]: value };
    const geo = __buildAvatar(cfg, 0.5);
    let min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9], finite = true;
    for (let i = 0; i < geo.pos.length; i++) {
      const v = geo.pos[i];
      if (!Number.isFinite(v)) finite = false;
      const axis = i % 3;
      if (v < min[axis]) min[axis] = v;
      if (v > max[axis]) max[axis] = v;
    }
    results.push({ field, value, triangles: geo.pos.length / 9,
                   finite, min, max,
                   arraysMatch: geo.pos.length === geo.norm.length
                             && geo.pos.length === geo.col.length });
  }
}
const gltf = __avatarToGltf(defaults);
console.log(JSON.stringify({ results, gltf: {
  version: gltf.asset.version,
  attributes: Object.keys(gltf.meshes[0].primitives[0].attributes),
  count: gltf.accessors[0].count,
  min: gltf.accessors[0].min, max: gltf.accessors[0].max,
  bufferBytes: gltf.buffers[0].byteLength,
  uriPrefix: gltf.buffers[0].uri.slice(0, 42),
  decodedBytes: Buffer.from(gltf.buffers[0].uri.split(',')[1], 'base64').length,
}}));
"""


@unittest.skipUnless(shutil.which("node"), "Node недоступний")
class AvatarGeometryTest(unittest.TestCase):
    def test_every_wardrobe_value_builds_sane_geometry(self):
        catalog = {field: [value for value, _ in options]
                   for field, options in social_app.AVATAR_OPTIONS.items()}
        proc = subprocess.run(
            ["node", "-e", NODE_DRIVER, str(ROOT / "static" / "app.js"),
             json.dumps(catalog), json.dumps(social_app.DEFAULT_AVATAR)],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        results = payload["results"]
        gltf = payload["gltf"]
        self.assertEqual(gltf["version"], "2.0")
        self.assertEqual(sorted(gltf["attributes"]),
                         ["COLOR_0", "NORMAL", "POSITION"])
        self.assertGreater(gltf["count"], 3000)
        self.assertEqual(gltf["bufferBytes"], gltf["decodedBytes"])
        self.assertEqual(gltf["bufferBytes"], gltf["count"] * 3 * 4 * 3)
        self.assertTrue(gltf["uriPrefix"].startswith(
            "data:application/octet-stream;base64,"))
        self.assertLessEqual(gltf["max"][1], 3.9)
        expected = sum(len(v) for v in catalog.values())
        self.assertEqual(len(results), expected)
        for result in results:
            label = f"{result['field']}={result['value']}"
            self.assertTrue(result["finite"], label)
            self.assertTrue(result["arraysMatch"], label)
            self.assertGreater(result["triangles"], 1000, label)
            # Фігура стоїть на подіумі й не розлітається за межі сцени.
            self.assertGreaterEqual(result["min"][1], -0.2, label)
            self.assertLessEqual(result["max"][1], 3.9, label)
            self.assertGreaterEqual(result["min"][0], -1.8, label)
            self.assertLessEqual(result["max"][0], 1.8, label)


if __name__ == "__main__":
    unittest.main()


class AvatarMaterialQualityTest(unittest.TestCase):
    def test_realistic_materials_and_blob_textures(self):
        source = (ROOT / "tools" / "avatar3d-entry.js").read_text()
        app_source = (ROOT / "app.py").read_text()
        # Окремі фізичні матеріали замість одного «глянцю» на все око.
        for marker in ("makeDetailRoughness", "/^cornea$/i", "/^iris$/i",
                       "/^eye$/i", "/^teeth$/i", "/^tongue$/i",
                       "p.alphaHash = false", "aoMap: mat.aoMap",
                       "addDawnRim", "orysaFresnel",
                       "/eyebrow|eyelash/i",
                       "customProgramCacheKey", "gazeTX", "/hair/i.test(n)",
                       "pointerleave", "alphaToCoverage", "dawnPool", "dustCount",
                       "AdditiveBlending", "function spin(",
                       "neck_01", "doubleBlink", "introEase",
                       "contact.material.opacity", "microNod", "armSway",
                       "camBase", "p.iridescence", "spine_02"):
            self.assertIn(marker, source)
        # GLTFLoader читає вбудовані текстури через blob:; без цього
        # CSP мовчки зрізав шкіру, волосся й тканину до плоских кольорів.
        self.assertIn("img-src 'self' data: blob:", app_source)
        self.assertIn("connect-src 'self' blob:", app_source)
