import json
import os
import struct
import unittest

import app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def glb_json(path):
    data = open(path, "rb").read()
    assert data[:4] == b"glTF", path
    ln = struct.unpack("<I", data[12:16])[0]
    return data, json.loads(data[20:20 + ln])


class Brand3DTest(unittest.TestCase):
    def test_catalogs_registered(self):
        self.assertEqual(len(app.BRAND_3D_ITEMS), 10)
        self.assertEqual(len(app.BRAND_3D_FIGURES), 2)
        keys = [k for k, _l, _f in app.BRAND_3D_ITEMS + app.BRAND_3D_FIGURES]
        self.assertEqual(len(keys), len(set(keys)))
        basic_keys = {k for k, *_ in app.BASIC_3D_ITEMS}
        self.assertFalse(basic_keys & set(keys))
        self.assertEqual(len(app.BASIC_3D_ITEMS), 6)

    def test_models_on_disk_textured(self):
        for _key, _label, fname in app.BRAND_3D_ITEMS + app.BRAND_3D_FIGURES:
            path = os.path.join(ROOT, "static", "models", fname)
            data, j = glb_json(path)
            # Оптимізовані Rodin-моделі: мегабайти, не базовий бюджет.
            self.assertGreater(len(data), 1_000_000, fname)
            self.assertLess(len(data), 8_000_000, fname)
            self.assertIn("KHR_mesh_quantization",
                          j.get("extensionsRequired", []), fname)
            # Текстури збережено: UV + зображення на місці.
            prim = j["meshes"][0]["primitives"][0]
            self.assertIn("TEXCOORD_0", prim["attributes"], fname)
            self.assertTrue(j.get("images"), fname)
            self.assertTrue(j.get("textures"), fname)

    def test_payload_serves_brand_and_figures(self):
        payload = app.brand_3d_payload()
        self.assertEqual(len(payload), 12)
        for key, _label, fname in app.BRAND_3D_ITEMS + app.BRAND_3D_FIGURES:
            entry = payload[key]
            self.assertEqual(entry["src"], "/static/models/" + fname)
            self.assertTrue(entry["textured"], key)
            thumb = os.path.join(ROOT, "static",
                                 entry["thumb"].rsplit("/", 1)[-1])
            self.assertTrue(os.path.exists(thumb), entry["thumb"])
            self.assertEqual(open(thumb, "rb").read(8),
                             b"\x89PNG\r\n\x1a\n", entry["thumb"])

    def test_marketplace_and_viewer_wiring(self):
        src = open(os.path.join(ROOT, "app.py"), encoding="utf-8").read()
        self.assertIn("3D-речі марки Orysa", src)
        self.assertIn("brand_3d_payload()", src)
        entry = open(os.path.join(ROOT, "tools", "avatar3d-entry.js"),
                     encoding="utf-8").read()
        self.assertIn("opts.textured", entry)
        self.assertIn("NeutralToneMapping", entry)
        bundle = open(os.path.join(ROOT, "static", "avatar3d.js"),
                      encoding="utf-8").read()
        self.assertIn("NeutralToneMapping", bundle)
        closet = open(os.path.join(ROOT, "static", "world-closet.js"),
                      encoding="utf-8").read()
        # Keep the previous figures on disk and in the legacy payload, but
        # only garment previews may appear in the active shop display.
        self.assertTrue(all(key.startswith("person-") for key, *_ in app.BRAND_3D_FIGURES))
        self.assertFalse(any(key.startswith("person-") for key, *_ in app.BRAND_3D_ITEMS))
        self.assertIn("product.textured&&!key.startsWith('person-')", closet)


if __name__ == "__main__":
    unittest.main()
