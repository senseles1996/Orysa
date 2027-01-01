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
