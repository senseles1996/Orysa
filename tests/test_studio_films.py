"""Real packaged shorts, HTTP range playback and opt-in S3 checks on a fake client."""
import base64
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

import app
import media_bucket
import providers
import studio_films as studio
import watch_together
from test_app import Client
from test_video_bucket import Objects


class StudioTest(unittest.TestCase):
    def test_assets_and_attribution(self):
        self.assertEqual(watch_together.STUDIO_FILMS, set(studio.FILMS))
        self.assertEqual(len(studio.ARCHIVE), len(set(studio.ARCHIVE.values())))
        root = studio.STATIC.parent
        licenses = (root / "ASSETS_LICENSES.md").read_text(encoding="utf-8")
        for slug, sha in studio.ARCHIVE.items():
            self.assertIn(slug + ".mp4.b64.part", licenses)
            film = studio.FILMS[slug]
            if film.source:
                self.assertIn(film.source, licenses)
            parts = sorted((root / "assets-b64/static").glob(slug + ".mp4.b64.part*"))
            content = base64.b64decode(b"".join(p.read_bytes() for p in parts), validate=True)
            self.assertEqual(hashlib.sha256(content).hexdigest(), sha)
            self.assertEqual(content[4:8], b"ftyp")
            self.assertLess(content.index(b"moov"), content.index(b"mdat"))

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_access_and_pagination(self):
        server = app.make_server("127.0.0.1", 0, str(self.root / "db.sqlite"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        guest = Client(server.server_port)
        _, _, watch = guest.request("GET", "/watch?studio=1")
        for slug in studio.ARCHIVE:
            if not (studio.STATIC / (slug + ".mp4")).is_file():
                self.assertNotIn('id="slide-orysa-' + slug + '"', watch)
                continue
            self.assertEqual(watch.count('id="slide-orysa-' + slug + '"'), 1)
            status, headers, body = guest.request("GET", f"/static/{slug}.mp4",
                                                headers={"Range": "bytes=4-7"})
            self.assertEqual((status, body), (206, "ftyp"))
            self.assertEqual(headers["content-type"][0], "video/mp4")
        for path in ("/watch?mode=latest", "/watch?studio=1&page=2"):
            self.assertNotIn("data-studio-film", guest.request("GET", path)[2])

    def test_verified_archive_and_expiry(self):
        objects = Objects()
        sample = b"\x00\x00\x00\x18ftypisom"
        (self.root / "example.mp4").write_bytes(sample)
        catalog = {"example": hashlib.sha256(sample).hexdigest()}
        with patch.object(studio, "STATIC", self.root), patch.object(studio, "ARCHIVE", catalog), \
                patch.dict(os.environ, ORYSA_VIDEO_BUCKET="0", ORYSA_S3_BUCKET="test-bucket"), \
                patch.object(media_bucket, "client", return_value=objects):
            studio.sync_archive(self.root)
            self.assertFalse(objects.files)
            os.environ["ORYSA_VIDEO_BUCKET"] = "1"
            objects.corrupt = True
            studio.sync_archive(self.root)
            self.assertFalse(providers.video_provider(self.root)["ready"])
            objects.corrupt = False
            studio.sync_archive(self.root)
            self.assertFalse(providers.video_provider(self.root)["ready"])
            (self.root / ".studio-retry").unlink()
            studio.sync_archive(self.root)
            status = providers.video_provider(self.root)
            self.assertTrue(status["ready"])
            self.assertNotIn("test-bucket", json.dumps(status))
            self.assertEqual(objects.reads[-1][1], "bytes=4-7")
            count = len(objects.reads)
            studio.sync_archive(self.root)
            self.assertEqual(len(objects.reads), count)
            self.assertEqual(len(objects.files), 1)
            with patch.object(studio.time, "time", return_value=studio.time.time() + 7201):
                self.assertFalse(providers.video_provider(self.root)["ready"])
                studio.sync_archive(self.root)
                self.assertTrue(providers.video_provider(self.root)["ready"])
                self.assertEqual(len(objects.reads), count + 1)
            os.environ["ORYSA_S3_BUCKET"] = "replacement"
            self.assertFalse(providers.video_provider(self.root)["ready"])
