import json
from pathlib import Path
import tempfile
import unittest
if __package__:
    from . import asset_pack as pack
else:
    import asset_pack as pack


class TestNativeAssets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.static = self.root / "static"
        self.static.mkdir()
        self.first = self.root / "first"
        for name in pack.PACKS["entry"]:
            (self.static / name).write_bytes(b"RIFFxxxxWEBP" + name.encode())

    def build(self, **options):
        return pack.build(self.root, ["entry"], **options)

    def test_public_allowlist(self):
        for name in ("orysa-firebird-v2.mp4", "orysa-wolf.webm", "private.webp", "app.js", "social.db"):
            (self.static / name).write_bytes(b"private")
        self.build(output=self.first)
        files = json.loads((self.first / "manifest.json").read_text())["files"]
        self.assertEqual(set(files), {"/static/arrival.webp", "/static/arrival-wide.webp"})
        for entry in files.values():
            blob = self.first / "blobs" / entry["sha256"]
            self.assertEqual(pack.digest(blob), entry["sha256"])
            self.assertEqual(blob.stat().st_size, entry["bytes"])

    def test_delta_and_budget(self):
        self.assertEqual(pack.BUDGET, 500_000_000)
        result = self.build(output=self.first)
        size = result["raw_bytes_including_shell"]
        self.assertEqual(size, sum(f.stat().st_size for f in self.first.rglob("*") if f.is_file()))
        prev = self.first / "manifest.json"
        for shell in (180597, 1367300):
            self.assertEqual(self.build(previous=prev, budget=size+shell, shell_bytes=shell)["new_blobs"], 0)
            with self.assertRaisesRegex(ValueError, "exceeds budget"):
                self.build(previous=prev, budget=size+shell-1, shell_bytes=shell)
        (self.static / "arrival.webp").write_bytes(b"RIFFxxxxWEBPchanged")
        next_pack = self.root / "update"
        updated = self.build(previous=prev, output=next_pack)
        self.assertEqual(updated["new_blobs"], 1)
        self.assertEqual(len(list((next_pack / "blobs").iterdir())), 1)
        self.assertEqual(updated["manifest_sha256"], self.build()["manifest_sha256"])

    def test_no_links_or_missing_assets(self):
        source = self.static / "arrival.webp"
        source.unlink()
        with self.assertRaises(ValueError):
            self.build(output=self.first)
        source.symlink_to(self.static / "arrival-wide.webp")
        with self.assertRaises(ValueError):
            self.build(output=self.first)
        self.assertFalse(self.first.exists())

    def test_duplicate_bytes_and_invalid_sources(self):
        (self.static / "arrival.webp").write_bytes((self.static / "arrival-wide.webp").read_bytes())
        self.assertEqual(self.build()["new_blobs"], 1)
        (self.static / "arrival.webp").write_bytes(b"not an image")
        with self.assertRaises(ValueError):
            self.build()
        with self.assertRaises(ValueError):
            pack.build(self.root, ["../../uploads"])

    def test_licenses_are_required(self):
        for name in pack.PACKS["portraits"]:
            if name.endswith(".webp"):
                (self.static / name).write_bytes(b"RIFFxxxxWEBP")
        with self.assertRaisesRegex(ValueError, "LICENSE"):
            pack.build(self.root, ["portraits"])


if __name__ == "__main__":
    unittest.main()
