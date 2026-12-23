"""Read the exported bytes independently of the generator and the 3D engine."""
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


GENERATOR = Path(__file__).resolve().parents[1]/"scripts"/"build_orysa_collection.py"


def generate(folder):
    subprocess.run([sys.executable, "-S", str(GENERATOR), "--output", str(folder)],
                   check=True, stdout=subprocess.PIPE)
    return json.loads((folder/"collection.json").read_text(encoding="utf-8"))


class AtelierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.folder = Path(cls.tmp.name)/"models"
        cls.assets = generate(cls.folder)["assets"]

    def test_reproducible_exports(self):
        other = Path(self.tmp.name)/"second"
        generate(other)
        files = sorted(path.name for path in self.folder.iterdir())
        self.assertEqual(len(files), 9)
        for name in files:
            self.assertEqual((self.folder/name).read_bytes(), (other/name).read_bytes(), name)

    def test_mobile_budgets_and_shared_floor_pivot(self):
        self.assertEqual({a["id"] for a in self.assets}, {
            "regatta-cup", "harbour-beacon", "pearl-orrery", "cloud-clipper"})
        for asset in self.assets:
            detail, distant = asset["lods"]
            self.assertEqual([detail["level"], distant["level"]], [0, 1])
            self.assertLess(distant["triangles"], detail["triangles"]*.35)
            for lod in asset["lods"]:
                small = lod["level"] == 1
                self.assertLessEqual(lod["triangles"], 3500 if small else 15000)
                self.assertLessEqual(lod["bytes"], 80000 if small else 280000)
                self.assertLessEqual(lod["materials"], 6)
                self.assertEqual(lod["bounds"]["min"][1], 0)
                for key in ("min", "max"):
                    for a, b in zip(lod["bounds"][key], detail["bounds"][key]):
                        self.assertAlmostEqual(a, b, delta=.008)

    def test_glb_payloads(self):
        for asset in self.assets:
            for lod in asset["lods"]:
                with self.subTest(model=lod["file"]):
                    self.check_file(asset, lod)

    def check_file(self, asset, lod):
        data = (self.folder/lod["file"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), lod["sha256"])
        self.assertEqual(len(data), lod["bytes"])
        self.assertEqual(struct.unpack_from("<4sII", data), (b"glTF", 2, len(data)))
        size, kind = struct.unpack_from("<I4s", data, 12)
        self.assertEqual((size % 4, kind), (0, b"JSON"))
        doc = json.loads(data[20:20+size])
        raw = data[28+size:]
        self.assertEqual(struct.unpack_from("<I4s", data, 20+size), (len(raw), b"BIN\0"))
        self.assertEqual(doc["buffers"], [{"byteLength": len(raw)}])
        self.assertNotIn("images", doc)
        self.assertNotIn("extensionsRequired", doc)
        self.assertEqual(doc["asset"]["version"], "2.0")
        meta = doc["asset"]["extras"]
        self.assertEqual((meta["units"], meta["upAxis"]), ("m", "Y"))
        self.assertEqual((meta["id"], meta["lod"]), (asset["id"], lod["level"]))
        self.assertEqual(doc["scenes"][doc["scene"]]["nodes"], [0])
        self.assertEqual(doc["nodes"][0]["mesh"], 0)
        self.assertEqual(len(doc["materials"]), lod["materials"])
        for m in doc["materials"]:
            p = m["pbrMetallicRoughness"]
            channels = [p["metallicFactor"], p["roughnessFactor"], *p["baseColorFactor"]]
            self.assertTrue(all(0 <= v <= 1 for v in channels))

        def read(index, indices=False):
            acc = doc["accessors"][index]
            view = doc["bufferViews"][acc["bufferView"]]
            expected = (5123, "SCALAR") if indices else (5126, "VEC3")
            self.assertEqual((acc["componentType"], acc["type"]), expected)
            offset, length = view["byteOffset"], view["byteLength"]
            self.assertEqual(offset % 4, 0)
            self.assertLessEqual(offset+length, len(raw))
            values = list(struct.iter_unpack("<H" if indices else "<3f", raw[offset:offset+length]))
            self.assertEqual(len(values), acc["count"])
            return values

        points, triangles = [], 0
        primitives = doc["meshes"][0]["primitives"]
        self.assertEqual([p["material"] for p in primitives], list(range(lod["materials"])))
        for primitive in primitives:
            attrs = primitive["attributes"]
            positions = read(attrs["POSITION"])
            normals = read(attrs["NORMAL"])
            self.assertEqual(len(normals), len(positions))
            self.assertTrue(all(abs(math.hypot(*n)-1) < 1e-5 for n in normals))
            for name, op in (("min", min), ("max", max)):
                self.assertEqual(doc["accessors"][attrs["POSITION"]][name],
                                 list(map(op, zip(*positions))))
            indices = [v for v, in read(primitive["indices"], True)]
            self.assertEqual(len(indices) % 3, 0)
            self.assertEqual(set(indices), set(range(len(positions))))
            for i in range(0, len(indices), 3):
                ids = indices[i:i+3]
                a, b, c = (positions[j] for j in ids)
                u, v, w = (s-t for s, t in zip(b, a))
                x, y, z = (s-t for s, t in zip(c, a))
                face = (v*z-w*y, w*x-u*z, u*y-v*x)
                # Positive projections also reject zero-area and reversed triangles.
                for j in ids:
                    self.assertGreater(sum(p*q for p, q in zip(face, normals[j])), 0)
            points.extend(positions)
            triangles += len(indices)//3
        self.assertEqual((len(points), triangles), (lod["vertices"], lod["triangles"]))
        self.assertTrue(all(abs(value) < .5 for point in points for value in point))
        actual = {"min": list(map(min, zip(*points))), "max": list(map(max, zip(*points)))}
        self.assertEqual(meta["bounds"], actual)
        self.assertEqual(lod["bounds"], actual)


if __name__ == "__main__":
    unittest.main()
