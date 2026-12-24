"""Run after decode_assets.py with python scripts/test_scan_fit.py."""
import json
import math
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
        for model in (8,10,13,14,15,16,17):
            for revision in range(96):
                data = dict(studio.DEFAULT, active=1, model=model, upper=revision//4%4, lower=revision%4, vest=revision//16%3, base=revision//48)
                self.assertTrue(studio.is_model(data))
                self.assertTrue(studio.save(db, model, revision, data))
                shown = dict(data, model=studio.RETIRED_MODELS.get(model,model))
                self.assertEqual(studio.load(db, model), (shown,revision+1))
                for invalid in (dict(data,upper=True), dict(data,lower=4), dict(data,model=3),
                                dict(data,vest=True), dict(data,vest=3), dict(data,vest=-1),
                                dict(data,base=True), dict(data,base=2), dict(data,base=-1)):
                    self.assertFalse(studio.is_model(invalid))
            self.assertTrue(studio.is_model(dict(studio.DEFAULT,model=model)))
            self.assertTrue(studio.is_model(dict(studio.DEFAULT,model=model,upper=1,lower=2)))
            self.assertFalse(studio.is_model(dict(studio.DEFAULT,model=3,vest=1)))
            self.assertFalse(studio.is_model(dict(studio.DEFAULT,model=3,base=1)))
            self.assertTrue(studio.is_model(dict(studio.DEFAULT,model=model,upper=2,lower=3,vest=1)))
            self.assertFalse(studio.save(db,model,0,dict(studio.DEFAULT,model=model,base=1)))
        db.close()

    def test_profile_clips(self):
        for n in (8,10,13,14):
            for move in range(8,12):
                data = dict(studio.DEFAULT, model=n, motion=move, upper=2, lower=3, active=1)
                self.assertTrue(studio.is_model(data))
                self.assertFalse(studio.is_model(dict(data, gesture=[0]*96)))
        for move in (-1,12,True,"HipHop"):
            self.assertFalse(studio.is_model(dict(studio.DEFAULT, motion=move)))

    def test_bind(self):
        for number in (8,10,13,14):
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

            # Rotate each arm outward by ~115 degrees. Check every edge
            # around the underarm, including edges crossing a UV island.
            vertices = list(rows("POSITION","<3f"))
            if number in (13,14):
                # Walking captures must have two planted soles in bind pose.
                for side in (-1,1):
                    boot = [pt for pt in vertices if pt[0]*side>0 and pt[1]<.04]
                    self.assertLess(min(pt[1] for pt in boot),.001)
                    self.assertGreater(max(pt[2] for pt in boot),.09)
                self.assertGreater(min(abs(x) for x,y,z in vertices if .15<y<.32),.005)
            weights = list(zip(rows("JOINTS_0","<4B"),rows("WEIGHTS_0","<4f")))
            pivots = list(rows("BIND","<16f"))
            attrs["INDEX"] = doc["meshes"][0]["primitives"][0]["indices"]
            triangles = iter(i for i, in rows("INDEX","<I"))
            edges = set()
            for a,b,c in zip(triangles,triangles,triangles):
                if number in (13,14) and max(vertices[j][1] for j in (a,b,c)) < .32:
                    # No triangle may stretch between the two legs.
                    self.assertEqual(len({vertices[j][0]>0 for j in (a,b,c)}),1)
                for i,j in ((a,b),(b,c),(c,a)):
                    if .65<vertices[i][1]<.815:
                        edges.add((min(i,j),max(i,j)))
            self.assertGreater(len(edges),1000)
            for shoulder,forearm,side in ((5,18,-1),(11,36,1)):
                ox,oy = pivots[shoulder][12:14]
                self.assertLess(abs(pivots[shoulder+1][14]),.02)
                s,c = side*math.sin(2),math.cos(2)
                posed = []
                for (x,y,z),(ids,ws) in zip(vertices,weights):
                    arm = sum(w for i,w in zip(ids,ws) if i in (shoulder,shoulder+1,forearm))
                    dx,dy = x+ox,y+oy
                    posed.append((x+arm*((c-1)*dx-s*dy),y+arm*(s*dx+(c-1)*dy),z))
                for i,j in edges:
                    rest = math.dist(vertices[i],vertices[j])
                    if rest>.001:
                        self.assertLess(math.dist(posed[i],posed[j])/rest,2.5)


if __name__=="__main__":
    unittest.main()
