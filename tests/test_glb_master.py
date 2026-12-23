"""Offline GLB integrity checks on Orysa production asset formats."""

import base64
import contextlib
import hashlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path

from scripts.check_glb_master import inspect_glb, main
from scripts.scan_rig import extend_scan


ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "assets-b64" / "static" / "models"


class GLBMasterTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.master = Path(directory.name) / "source.glb"
        self.copy = self.master.with_name("download.glb")
        self.raw = base64.b64decode((MODELS / "body-female.glb.b64").read_bytes())
        self.master.write_bytes(self.raw)

    def test_master_with_compression_and_morphs(self):
        info = inspect_glb(self.master, require_rig=True)
        self.assertEqual(info["sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(info["size_bytes"], len(self.raw))
        self.assertEqual(info["joints"], 53)
        self.assertEqual(info["skinned_meshes"], 6)
        self.assertEqual(info["joint_weight_pairs"], 8)
        self.assertEqual(info["morph_targets"], 24)
        self.assertIn("blink_left", info["morph_names"])
        self.assertEqual(info["images"], 7)
        self.assertIn("EXT_meshopt_compression", info["extensions"])
        self.assertEqual(self.master.read_bytes(), self.raw)

    def test_post_build_master_includes_face_joints(self):
        # Only modify the temporary copy, using the same rig step as decode_assets.
        self.master.write_bytes(base64.b64decode((MODELS / "runway-3.glb.b64").read_bytes()))
        before = inspect_glb(self.master)
        refs = json.loads((ROOT / "static" / "face-atlas.json").read_text())["refs"]
        extend_scan(self.master, 8, refs[7])
        after = inspect_glb(self.master, require_rig=True)
        self.assertEqual((before["joints"], after["joints"]), (60, 71))
        self.assertNotEqual(before["sha256"], after["sha256"])
        self.assertEqual(after["vertices"], 84312)
        self.assertEqual(after["triangles"], 105505)
        self.assertEqual(after["animations"], 2)
        self.assertEqual(after["animation_channels"], before["animation_channels"])

    def test_binary_damage_with_same_topology_fails_comparison(self):
        self.copy.write_bytes(self.raw)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.master), str(self.copy), "--require-rig"]), 0)
        corrupt = bytearray(self.raw)
        corrupt[-8] ^= 1
        self.copy.write_bytes(corrupt)
        with contextlib.redirect_stdout(io.StringIO()) as result:
            self.assertEqual(main([str(self.master), str(self.copy)]), 1)
        report = json.loads(result.getvalue())
        self.assertFalse(report["identical"])
        self.assertEqual(list(report["changed_in_copy"]), ["sha256"])

    def test_require_rig_only_for_characters(self):
        self.copy.write_bytes(base64.b64decode((MODELS / "item-dress.glb.b64").read_bytes()))
        self.assertEqual(inspect_glb(self.copy)["joints"], 0)
        with self.assertRaisesRegex(ValueError, "no mesh bound"):
            inspect_glb(self.copy, require_rig=True)

    def test_truncated_extra_and_missing_weights_rejected(self):
        for raw in (self.raw[:10], self.raw[:-1], self.raw + b"data",
                    self.raw.replace(b"WEIGHTS_0", b"WEIGHTS_1"),
                    self.raw.replace(b'"buffer":1', b'"buffer":9')):
            self.copy.write_bytes(raw)
            with self.assertRaises(ValueError):
                inspect_glb(self.copy)

    def test_external_texture_is_not_part_of_a_standalone_master(self):
        n = struct.unpack_from("<I", self.raw, 12)[0]
        meta = json.loads(self.raw[20:20+n])
        meta["images"][0] = {"uri": "missing.png"}
        encoded = json.dumps(meta).encode()
        encoded += b" " * (-len(encoded) % 4)
        payload = self.raw[20+n:]
        self.copy.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20+len(encoded)+len(payload),
                                          len(encoded), b"JSON") + encoded + payload)
        with self.assertRaisesRegex(ValueError, "embed all images"):
            inspect_glb(self.copy)
