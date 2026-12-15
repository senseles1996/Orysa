import json
import os
import struct
import unittest

import app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Basic3DTest(unittest.TestCase):
    def test_six_items_optimized_glb(self):
        self.assertEqual(len(app.BASIC_3D_ITEMS), 6)
        for _key, _label, _cat, fname, _color, _rim in app.BASIC_3D_ITEMS:
            path = os.path.join(ROOT, "static", "models", fname)
            data = open(path, "rb").read()
            # Бюджет: вітрина не тягне мегабайти на телефон.
            self.assertLess(len(data), 700_000, fname)
            self.assertEqual(data[:4], b"glTF")
            ln = struct.unpack("<I", data[12:16])[0]
            j = json.loads(data[20:20 + ln])
            self.assertIn("KHR_mesh_quantization",
                          j.get("extensionsRequired", []))
            verts = j["accessors"][0]["count"]
            self.assertLess(verts, 30_000, fname)

    def test_marketplace_showcase_lazy_canvas(self):
        src = open(os.path.join(ROOT, "app.py"), encoding="utf-8").read()
        self.assertIn("data-item-3d", src)
        self.assertIn("Базові 3D-речі", src)
        js = open(os.path.join(ROOT, "static", "app.js"),
                  encoding="utf-8").read()
        self.assertIn("mountItem3D", js)
        self.assertIn("IntersectionObserver", js)
        entry = open(os.path.join(ROOT, "tools", "avatar3d-entry.js"),
                     encoding="utf-8").read()
        self.assertIn("export async function mountItem3D", entry)
        self.assertIn("prefers-reduced-motion", entry)


if __name__ == "__main__":
    unittest.main()
