import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from scripts.humanoit_inspect import inspect_glb


class HumanoitInventoryTests(unittest.TestCase):
    def test_metadata_inventory_does_not_assert_rights(self):
        doc = {"asset": {"version": "2.0"}, "skins": [{"joints": [0, 1]}],
               "nodes": [{}, {}], "accessors": [{"count": 3}],
               "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "targets": [{}, {}]}]}],
               "images": [{"uri": "not-fetched.jpg"}], "animations": [{}]}
        metadata = json.dumps(doc).encode()
        metadata += b" " * (-len(metadata) % 4)
        raw = struct.pack("<4sIII4s", b"glTF", 2, 20 + len(metadata),
                          len(metadata), b"JSON") + metadata
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp) / "synthetic.glb"
            model.write_bytes(raw)
            result = inspect_glb(model)
            self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(result["max_joints_per_skin"], 2)
            self.assertEqual(result["max_morph_targets_per_primitive"], 2)
            self.assertEqual(result["primitive_vertices"], 3)
            self.assertTrue(result["external_assets_declared"])
            self.assertEqual(result["rights_review"], "required")
            self.assertFalse(result["production_ready"])
            model.write_bytes(raw[:-1])
            with self.assertRaises(ValueError):
                inspect_glb(model)


    def test_rig_contract_on_existing_reference_assets(self):
        root = Path(__file__).resolve().parents[1] / "static" / "models"
        a, b = [inspect_glb(root / name, rig=True)["rig"] for name in ("marta.glb", "denys.glb")]
        self.assertTrue(a["structural_match"])
        self.assertTrue(b["structural_match"])
        self.assertEqual(set(a["bone_roles"]), set(b["bone_roles"]))
        self.assertEqual(len(a["bone_roles"]), 54)
        self.assertEqual(len(a["face_controls"]), 27)
        self.assertEqual(len(b["face_controls"]), 23)
        self.assertTrue(a["face_contract_complete"])
        self.assertFalse(b["face_contract_complete"])
        self.assertFalse(a["production_ready"])

    def test_hierarchy_and_role_ambiguity(self):
        from scripts.humanoit_rig import rig_contract
        with self.assertRaisesRegex(ValueError, "cyclic"):
            rig_contract({"nodes":[{"children":[1]}, {"children":[0]}]})
        with self.assertRaisesRegex(ValueError, "duplicate joint"):
            rig_contract({"nodes":[{}], "skins":[{"joints":[0,0]}]})
        broken = rig_contract({"nodes":[{"name":"Hips"}, {"name":"Hips"}],
                               "skins":[{"joints":[0,1]}]})
        self.assertEqual(broken["ambiguous_bones"], ["hips"])
        self.assertIn("disconnected_joints", broken["issues"])
        self.assertFalse(broken["structural_match"])
