"""Run after decode_assets.py with python scripts/test_scan_fit.py."""
import json
from pathlib import Path
import sqlite3
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import model_studio as studio


class ScanTest(unittest.TestCase):
    def test_profile(self):
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE profile_models(user_id INTEGER PRIMARY KEY,settings TEXT,revision INTEGER)")
        for model in (8,10):
            for revision in range(16):
                data = dict(studio.DEFAULT, active=1, model=model, upper=revision//4, lower=revision%4)
                self.assertTrue(studio.is_model(data))
                self.assertTrue(studio.save(db, model, revision, data))
                self.assertEqual(studio.load(db, model), (data,revision+1))
                for invalid in (dict(data,upper=True), dict(data,lower=4), dict(data,model=3)):
                    self.assertFalse(studio.is_model(invalid))
        db.close()

    def test_profile_clips(self):
        for n in (8,10):
            for move in range(8,12):
                data = dict(studio.DEFAULT, model=n, motion=move, upper=2, lower=3, active=1)
                self.assertTrue(studio.is_model(data))
                self.assertFalse(studio.is_model(dict(data, gesture=[0]*96)))
        for move in (-1,12,True,"HipHop"):
            self.assertFalse(studio.is_model(dict(studio.DEFAULT, motion=move)))

    def test_bind(self):
        for number in (8,10):
            path = ROOT / f"static/models/runway-{number-5}.glb"
            raw = path.read_bytes()
            header = struct.unpack_from("<I",raw,12)[0]
            doc = json.loads(raw[20:20+header])
            skin = doc["skins"][0]
            self.assertEqual(len(skin["joints"]),71)
            self.assertEqual(doc["accessors"][skin["inverseBindMatrices"]]["count"],71)
            attrs = doc["meshes"][0]["primitives"][0]["attributes"]

            def rows(name, fmt):
                acc = doc["accessors"][attrs[name]]
                view = doc["bufferViews"][acc["bufferView"]]
                start = 28+header+view.get("byteOffset",0)+acc.get("byteOffset",0)
                return struct.iter_unpack(fmt,raw[start:start+acc["count"]*struct.calcsize(fmt)])

            # A pivot change must not move the face in bind pose.
            parents = {c:n for n,node in enumerate(doc["nodes"]) for c in node.get("children",[])}
            joint_ids = skin["joints"]
            attrs["BIND"] = skin["inverseBindMatrices"]
            for i,matrix in zip(joint_ids,rows("BIND","<16f")):
                axis = list(matrix[12:15])
                while i is not None:
                    node = doc["nodes"][i]
                    axis = [a+b for a,b in zip(axis,node.get("translation",[0,0,0]))]
                    i = parents.get(i)
                self.assertLess(max(map(abs,axis)),.00001)
            self.assertGreater(len(set(rows("POSITION","<3f"))),30000)
            used = set()
            for indices,weights in zip(rows("JOINTS_0","<4B"),rows("WEIGHTS_0","<4f")):
                self.assertAlmostEqual(sum(weights),1,places=5)
                self.assertGreaterEqual(min(weights),0)
                used.update(j for j,w in zip(indices,weights) if w>0)
            self.assertEqual(used,set(range(71)))


if __name__=="__main__":
    unittest.main()
