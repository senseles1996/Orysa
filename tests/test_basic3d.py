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
            primitive = j["meshes"][0]["primitives"][0]
            position = j["accessors"][primitive["attributes"]["POSITION"]]
            # Quantized coordinates are signed, triangle indices are unsigned.
            self.assertEqual(position["componentType"], 5122, fname)
            self.assertEqual(j["accessors"][primitive["indices"]]["componentType"], 5123, fname)
            verts = position["count"]
            view = j["bufferViews"][position["bufferView"]]
            start = 20 + ln + 8 + view.get("byteOffset", 0) + position.get("byteOffset", 0)
            points = list(struct.iter_unpack("<hhh", data[start:start + verts * 6]))
            axes = list(zip(*points))
            self.assertEqual([min(axis) for axis in axes], position["min"], fname)
            self.assertEqual([max(axis) for axis in axes], position["max"], fname)
            self.assertLess(verts, 30_000, fname)

            def vectors(accessor, fmt):
                spec = j["accessors"][accessor]
                buf = j["bufferViews"][spec["bufferView"]]
                offset = 28 + ln + buf.get("byteOffset", 0) + spec.get("byteOffset", 0)
                return struct.iter_unpack(fmt, data[offset:offset + buf["byteLength"]])

            normals = list(vectors(primitive["attributes"]["NORMAL"], "<bbb"))
            faces = list(vectors(primitive["indices"], "<HHH"))
            inward = 0
            for a, b, c in faces:
                x, y, z = points[a]
                u, v, w = (points[b][0] - x, points[b][1] - y, points[b][2] - z)
                r, s, t = (points[c][0] - x, points[c][1] - y, points[c][2] - z)
                cross = (v*t - w*s, w*r - u*t, u*s - v*r)
                dot = sum(cross[k] * (normals[a][k] + normals[b][k] + normals[c][k])
                          for k in range(3))
                inward += dot < 0
            # A small number of faces at creases may oppose smoothed normals.
            self.assertLess(inward, len(faces) * 0.05, fname)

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
