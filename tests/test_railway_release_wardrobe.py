"""Fail closed on a damaged wardrobe appendix while preserving legacy assets."""
import base64
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts import railway_release as release
from scripts.wardrobe_appendix import DIRECTORY


class WardrobeReleaseFallbackTest(TestCase):
    def test_legacy_closet_and_unrelated_assets_keep_original_fallback(self):
        with TemporaryDirectory() as tmp, chdir(tmp):
            parts = Path("assets-b64/static/models")
            parts.mkdir(parents=True)
            old = b"original wardrobe"
            encoded = base64.b64encode(old)
            (parts / "marta-closet.glb.b64.part001").write_bytes(encoded[:8])
            (parts / "marta-closet.glb.b64.part002").write_bytes(encoded[8:])
            self.assertEqual(release.client_bytes("static/models/marta-closet.glb"), old)

            (parts / "unrelated.glb.b64").write_bytes(base64.b64encode(b"other model"))
            DIRECTORY.mkdir(parents=True)
            self.assertEqual(release.client_bytes("static/models/unrelated.glb"), b"other model")
            with self.assertRaises(FileNotFoundError):
                release.client_bytes("static/models/marta-closet.glb")

            # If the appendix path itself is a file rather than a directory,
            # Docker's decoder attempts reconstruction and fails; the release
            # verifier must not silently accept the base wardrobe instead.
            DIRECTORY.rmdir()
            DIRECTORY.write_bytes(b"damaged directory")
            self.assertEqual(release.client_bytes("static/models/unrelated.glb"), b"other model")
            with self.assertRaises(NotADirectoryError):
                release.client_bytes("static/models/marta-closet.glb")
