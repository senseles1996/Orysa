"""Verify the exact production wardrobe bytes, including the shared appendix."""
import base64
from contextlib import chdir
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from scripts import railway_release as release
from scripts.wardrobe_appendix import ACTORS, Appendix, DIRECTORY, digest, original_bytes


ROOT = Path(__file__).resolve().parents[1]


class Response(io.BytesIO):
    status = 200


class WardrobeReleaseTest(TestCase):
    def test_all_shared_closets_match_docker_and_manifest(self):
        with chdir(ROOT), Appendix(ROOT) as appendix:
            for actor in ACTORS:
                with self.subTest(actor=actor):
                    final = appendix.reconstruct(actor)
                    actual = release.client_bytes(f"static/models/{actor}-closet.glb")
                    expected = appendix.manifest["actors"][actor]
                    self.assertEqual(len(actual), expected["result_bytes"])
                    self.assertEqual(digest(actual), expected["result_sha256"])
                    self.assertTrue(actual == final)
                    self.assertNotEqual(digest(actual), expected["base_sha256"])

    def test_current_accepts_reconstructed_closets_but_rejects_original_marta(self):
        files = tuple(f"models/{actor}-closet.glb" for actor in ACTORS)
        with chdir(ROOT), Appendix(ROOT) as appendix:
            final = {actor: appendix.reconstruct(actor) for actor in ACTORS}
            old_marta = original_bytes(ROOT, "marta")
            for stale in (False, True):
                def respond(url, timeout):
                    if "/static/models/" in url:
                        actor = url.split("/static/models/", 1)[1].split("-closet.glb", 1)[0]
                        return Response(old_marta if stale and actor == "marta" else final[actor])
                    return Response(b'{"ok":true,"commit":"abc","checks":{"disk":"ok"},"disk_free_mb":2048}')

                with self.subTest(stale=stale), mock.patch.dict(os.environ, {"GITHUB_SHA": "abc"}), \
                        mock.patch.object(release, "CLIENT_FILES", files), \
                        mock.patch.object(release, "urlopen", side_effect=respond), mock.patch("builtins.print"):
                    self.assertEqual(release.current(), not stale)

    def test_old_checkout_and_unrelated_assets_keep_original_fallback(self):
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
            # A broken appendix must fail closed rather than accept an old
            # closet; Docker's reconstruction also fails for this checkout.
            with self.assertRaises(FileNotFoundError):
                release.client_bytes("static/models/marta-closet.glb")
