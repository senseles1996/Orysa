"""Validate the shipped shared collection meshes, not a mock garment."""
import json
import math
import struct
import unittest
from pathlib import Path
from scripts.wardrobe_appendix import Appendix, digest, original_bytes

ROOT = Path(__file__).resolve().parents[1]
SHARED_STYLES = range(3, 8)


def load_closet(name):
    # Reconstruct exactly the production asset from tracked original + appendix,
    # even when a different decoded GLB is already present locally.
    with Appendix(ROOT) as appendix:
        raw = appendix.reconstruct(name)
    magic, version, size, json_size, json_type = struct.unpack_from("<4sIIII", raw)
    if (magic, version, size, json_type) != (b"glTF", 2, len(raw), 0x4e4f534a):
        raise AssertionError(f"Invalid GLB header for {name}")
    document = json.loads(raw[20:20 + json_size])
    bin_size, bin_type = struct.unpack_from("<II", raw, 20 + json_size)
    if bin_type != 0x004e4942 or 28 + json_size + bin_size != len(raw):
        raise AssertionError(f"Invalid GLB BIN for {name}")
    return document, memoryview(raw)[28 + json_size:]


def rows(document, data, accessor_id):
    accessor = document["accessors"][accessor_id]
    view = document["bufferViews"][accessor["bufferView"]]
    kind = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[accessor["componentType"]]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[accessor["type"]]
    layout = struct.Struct("<" + kind * width)
    stride = view.get("byteStride", layout.size)
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    for i in range(accessor["count"]):
        yield layout.unpack_from(data, start + stride * i)


class SharedWardrobeAssetsTests(unittest.TestCase):
    def test_appendix_is_exact_deterministic_and_rejects_wrong_base(self):
        with Appendix(ROOT) as appendix:
            for actor in ("marta", "denys", "solomiia", "maksym"):
                with self.subTest(actor=actor):
                    original = original_bytes(ROOT, actor)
                    expected = appendix.manifest["actors"][actor]
                    self.assertEqual(digest(original), expected["base_sha256"])
                    final = appendix.reconstruct(actor, original)
                    self.assertEqual(digest(final), expected["result_sha256"])
                    self.assertEqual(final, appendix.reconstruct(actor))
                    broken = bytearray(original)
                    broken[-1] ^= 1
                    with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                        appendix.reconstruct(actor, bytes(broken))

    def test_each_active_human_has_a_complete_rigged_shared_collection(self):
        for actor in ("marta", "denys", "solomiia", "maksym"):
            gltf, binary = load_closet(actor)
            for style in SHARED_STYLES:
                with self.subTest(actor=actor, style=style):
                    nodes = [n for n in gltf["nodes"]
                             if n.get("extras", {}).get("orysaSlot") == "top"
                             and n["extras"].get("orysaLook") == style]
                    self.assertTrue(any(n.get("name", "").startswith("AvatarBody") for n in nodes))
                    garments = [n for n in nodes if not n.get("name", "").startswith("AvatarBody")]
                    self.assertTrue(garments)
                    authored = False
                    for node in garments:
                        joints = len(gltf["skins"][node["skin"]]["joints"])
                        self.assertEqual(joints, 73)
                        for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
                            attrs = primitive["attributes"]
                            self.assertTrue({"POSITION","NORMAL","TEXCOORD_0","JOINTS_0","WEIGHTS_0"} <= attrs.keys())
                            count = gltf["accessors"][attrs["POSITION"]]["count"]
                            self.assertGreater(count, 2)
                            self.assertTrue(all(gltf["accessors"][attrs[attr]]["count"] == count
                                                for attr in ("NORMAL","TEXCOORD_0","JOINTS_0","WEIGHTS_0")))
                            self.assertTrue(all(math.isfinite(v) for row in rows(gltf,binary,attrs["POSITION"]) for v in row))
                            self.assertTrue(all(0 <= j < joints for row in rows(gltf,binary,attrs["JOINTS_0"]) for j in row))
                            a = gltf["accessors"][attrs["WEIGHTS_0"]]
                            scale = {5121:255,5123:65535,5126:1}[a["componentType"]]
                            self.assertTrue(all(abs(sum(row)/scale-1) < .015 and min(row) >= 0
                                                for row in rows(gltf,binary,attrs["WEIGHTS_0"])))
                            self.assertTrue(all(0 <= idx[0] < count for idx in rows(gltf,binary,primitive["indices"])))
                            material = gltf["materials"][primitive["material"]]
                            authored |= bool(material.get("normalTexture") and
                                             material.get("pbrMetallicRoughness", {}).get("metallicRoughnessTexture"))
                    self.assertTrue(authored, "missing authored PBR material")


if __name__ == "__main__":
    unittest.main()
