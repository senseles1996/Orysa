"""Check the deployed sample without requiring a GPU or model weights."""
import base64
import json
from pathlib import Path
import unittest


class TripoSRColorTest(unittest.TestCase):
    def test_jacket_keeps_vertex_colors(self):
        root = Path(__file__).resolve().parents[1]
        data = base64.b64decode((root / "assets-b64/static/models/triposr-jacket.glb.b64").read_bytes())
        end = 20 + int.from_bytes(data[12:16], "little")
        doc = json.loads(data[20:end])
        attrs = doc["meshes"][0]["primitives"][0]["attributes"]
        color = doc["accessors"][attrs["COLOR_0"]]
        self.assertEqual(color["count"], doc["accessors"][attrs["POSITION"]]["count"])
        self.assertEqual((color["componentType"], color["type"], color["normalized"]),
                         (5121, "VEC4", True))
        view = doc["bufferViews"][color["bufferView"]]
        offset = end + 8 + view["byteOffset"]
        rgba = data[offset:offset + view["byteLength"]]
        self.assertEqual(len(rgba), 4 * color["count"])
        self.assertEqual(set(rgba[3::4]), {255})
        self.assertGreater(len(set(rgba[2::4])), 10)
        self.assertGreater(sum(rgba[2::4]), sum(rgba[0::4]))
