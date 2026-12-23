"""Mobile Miso must keep the original animation curves, including timing."""
import hashlib
import json
from pathlib import Path
import struct
import unittest


class MisoMotion(unittest.TestCase):
    def test_full_motion(self):
        glb = (Path(__file__).resolve().parents[1] / "static/models/miso-maine-coon.glb").read_bytes()
        magic, version, total, size, kind = struct.unpack_from("<4sIII4s", glb)
        self.assertEqual((magic, version, total, kind), (b"glTF", 2, len(glb), b"JSON"))
        model = json.loads(glb[20:20 + size])
        self.assertEqual(len(model["skins"][0]["joints"]), 55)
        self.assertEqual({a["name"] for a in model["animations"]},
                         {"idle", "sleep", "act-cute", "walk", "run"})
        # Hash actual sampler data and targets, independent of mesh packing.
        digest = hashlib.sha256()
        frames = 0
        for clip in sorted(model["animations"], key=lambda a: a["name"]):
            self.assertEqual(len(clip["channels"]), 165)
            for channel in clip["channels"]:
                target = channel["target"]
                sampler = clip["samplers"][channel["sampler"]]
                digest.update(json.dumps([clip["name"], model["nodes"][target["node"]]["name"],
                                          target["path"], sampler.get("interpolation", "LINEAR")]).encode())
                frames += model["accessors"][sampler["input"]]["count"]
                for role in ("input", "output"):
                    acc = model["accessors"][sampler[role]]
                    view = model["bufferViews"][acc["bufferView"]]
                    self.assertEqual(acc["componentType"], 5126)
                    width = 4 * {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[acc["type"]]
                    start = 28 + size + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
                    stride = view.get("byteStride", width)
                    for i in range(acc["count"]):
                        pos = start + i * stride
                        digest.update(glb[pos:pos + width])
        self.assertEqual(frames, 12365)
        self.assertEqual(digest.hexdigest(), "fc0108a5ed0055878ba6ff3e1db9891f06b8218ee7f1cd6b6e98e6bd9635ef8e")
