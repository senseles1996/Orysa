"""Exercise the real HTTP routes and SQLite job queue against an in-memory S3 stand-in."""
import io
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import app
import media_bucket as storage
from scripts import video_archive
from test_app import Client


class Objects:
    def __init__(self):
        self.files = {}
        self.reads = []
        self.corrupt = False

    def put_object(self, Bucket, Key, Body, ContentLength, ContentType):
        data = Body.read()
        if len(data) != ContentLength or not ContentType or Bucket != "test-bucket":
            raise AssertionError
        self.files[Key] = data

    def get_object(self, Bucket, Key, Range=None):
        self.reads.append((Key, Range))
        data = self.files[Key]
        result = {}
        if Range:
            first, last = map(int, Range[6:].split("-"))
            result["ContentRange"] = f"bytes {first}-{last}/{len(data)}"
            data = data[first:last+1]
        if self.corrupt:
            data = b"!" + data[1:]
        return dict(result, Body=io.BytesIO(data), ContentLength=len(data))

    def delete_object(self, Bucket, Key):
        self.files.pop(Key, None)


class BucketTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "uploads"
        db = str(Path(tmp.name) / "db.sqlite")
        server = app.make_server("127.0.0.1", 0, db, str(self.root))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.conn = app.connect(db)
        self.addCleanup(self.conn.close)
        self.client = Client(server.server_address[1])
        self.guest = Client(server.server_address[1])
        status, _, body = self.client.request("POST", "/register", data={
            "username": "bucketuser", "display_name": "Uploader", "password": "secret123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        self.s3 = Objects()
        for p in (patch.dict(os.environ, ORYSA_VIDEO_BUCKET="1", ORYSA_S3_BUCKET="test-bucket"),
                  patch.object(storage, "client", return_value=self.s3)):
            p.start()
            self.addCleanup(p.stop)
        self.data = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2" + b"0" * 64

    def upload(self):
        status, _, body = self.client.post_multipart(
            "/posts", fields={"body": "Video"}, file_field="image",
            filename="clip.mp4", file_type="video/mp4", file_bytes=self.data)
        self.assertEqual(status, 201, body)
        self.url = json.loads(body)["image_url"]
        self.src = self.root / Path(self.url).name
        self.job = self.conn.execute("SELECT * FROM media_jobs").fetchone()

    def drain(self):
        video_archive.drain(self.conn, self.root, None, None, None)

    def test_off_by_default(self):
        os.environ.pop("ORYSA_VIDEO_BUCKET")
        self.upload()
        self.assertEqual(self.job["kind"], "video")
        self.drain()
        self.assertEqual(self.src.read_bytes(), self.data)
        self.assertFalse(self.s3.files)

    def test_verified_range_access_quota_and_removal(self):
        self.upload()
        self.assertEqual(self.job["kind"], "video_bucket")
        self.drain()
        self.assertFalse(self.src.exists())
        self.assertTrue(app._media_derived_exists(self.src))
        self.assertIn(self.url, self.client.request("GET", "/watch")[2])
        os.environ.update(ORYSA_VIDEO_BUCKET="0", USER_MEDIA_QUOTA_MB="1")
        handler = app.SocialHandler.__new__(app.SocialHandler)
        handler.upload_dir = str(self.root)
        user = self.conn.execute("SELECT * FROM users WHERE username='bucketuser'").fetchone()
        with patch.object(handler, "_disk_free_mb", return_value=1024):
            self.assertTrue(handler._media_guard(self.conn, user, 1024*1024-5))
        self.assertEqual(self.guest.request("GET", self.url)[0], 200)
        status, headers, data = self.guest.request("GET", self.url, headers={"Range": "bytes=4-7"})
        self.assertEqual((status, headers["cache-control"][0]), (206, "private, no-store"))
        self.assertEqual(self.s3.reads[-1][1], "bytes=4-7")
        self.assertIn(data, ("ftyp", b"ftyp"))
        count = len(self.s3.reads)
        self.assertEqual(self.guest.request("HEAD", self.url)[0], 200)
        self.assertEqual(self.guest.request("GET", self.url, headers={"Range":"bytes=999-"})[0], 416)
        with self.conn:
            self.conn.execute("UPDATE posts SET held=1")
        self.assertEqual(self.guest.request("GET", self.url)[0], 404)
        self.assertEqual(len(self.s3.reads), count)
        self.assertEqual(self.client.request("GET", self.url)[0], 200)
        with patch.object(self.s3, "get_object", side_effect=OSError("private")):
            status, _, body = self.client.request("GET", self.url)
            self.assertEqual(status, 503)
            self.assertNotIn("OSError", str(body))
        with self.conn:
            self.conn.execute("DELETE FROM posts")
        self.assertEqual(self.client.request("GET", self.url)[0], 404)
        self.drain()
        self.assertFalse(self.s3.files)

    def test_verification_retry_and_evidence_hold(self):
        self.upload()
        self.s3.corrupt = True
        self.drain()
        self.assertEqual(self.src.read_bytes(), self.data)
        self.assertIsNone(storage.lookup(self.src))
        self.assertEqual(self.conn.execute("SELECT status FROM media_jobs").fetchone()[0], "queued")
        self.s3.corrupt = False
        self.drain()
        self.assertTrue(self.src.exists())  # backoff
        storage.marker(self.root, self.src.stem).with_suffix(".retry").unlink()
        self.drain()
        self.assertFalse(self.src.exists())
        self.assertIsNotNone(storage.lookup(self.src))
        with self.conn:
            self.conn.execute("INSERT INTO moderation_evidence(target_type,target_id,media_name,created_at)"
                              " VALUES('post',1,?,?)", (self.src.name, app.now_iso()))
            self.conn.execute("DELETE FROM posts")
        self.drain()
        self.assertTrue(self.s3.files)
        with self.conn:
            self.conn.execute("UPDATE moderation_evidence SET created_at=datetime('now','-91 days')")
        self.drain()
        self.assertFalse(self.s3.files)

    def test_derivatives_and_ownership(self):
        self.upload()
        def transcode(conn, job, ffmpeg, ffprobe, uploads):
            (uploads / self.src.name).with_suffix(".poster.jpg").write_bytes(b"poster")
            (uploads / (self.src.stem + "-480p.mp4")).write_bytes(b"intermediate")
            directory = uploads / (self.src.stem + "-hls")
            directory.mkdir()
            (directory / "master.m3u8").write_bytes(b"#EXTM3U")
            return "done"
        video_archive.drain(self.conn, self.root, transcode, "ffmpeg", None)
        self.assertNotIn(b"intermediate", self.s3.files.values())
        self.assertIn(self.data, self.s3.files.values())
        for suffix in (".poster.jpg", "-hls/master.m3u8"):
            self.assertEqual(self.guest.request("GET", self.url[:-4]+suffix)[0], 200)
        with self.conn:
            self.conn.execute("UPDATE posts SET audience='close'")
        self.assertEqual(self.guest.request("GET", self.url[:-4]+".poster.jpg")[0], 404)
        self.assertEqual(self.client.request("GET", self.url[:-4]+".poster.jpg")[0], 200)
        self.assertEqual(self.client.request("GET", self.url[:-4]+"-f0.jpg")[0], 404)
        with self.assertRaises(ValueError):
            storage.key_for(self.src.stem, self.src.stem + "/../masters")

    def test_failed_transcode_archives_only_verified_original(self):
        self.upload()

        def failed(conn, job, ffmpeg, ffprobe, uploads):
            (uploads / self.src.name).with_suffix(".poster.jpg").write_bytes(b"partial")
            return "failed"

        video_archive.drain(self.conn, self.root, failed, "ffmpeg", None)
        self.assertFalse(self.src.exists())
        self.assertEqual(list(self.s3.files.values()), [self.data])
        self.assertEqual(self.guest.request("GET", self.url)[0], 200)
        self.assertEqual(self.guest.request("GET", self.url[:-4]+".poster.jpg")[0], 404)

    def test_api_upload_is_consumed_once(self):
        import http.client
        csrf = {"X-CSRF-Token": self.client.csrf()}
        status, _, raw = self.client.request(
            "POST", "/api/v1/media/uploads",
            json_body={"kind": "video", "size": len(self.data)}, headers=csrf)
        self.assertEqual(status, 201, raw)
        upload = json.loads(raw)["data"]["upload_id"]
        conn = http.client.HTTPConnection("127.0.0.1", self.client.port, timeout=10)
        self.addCleanup(conn.close)
        cookies = "; ".join(f"{k}={v}" for k,v in self.client.cookies.items())
        conn.request("PUT", f"/api/v1/media/uploads/{upload}/content", body=self.data,
                     headers={**csrf, "Cookie": cookies, "Content-Type": "application/octet-stream"})
        response = conn.getresponse()
        self.assertEqual(response.status, 201, response.read())
        for code in (201, 400):
            status, _, raw = self.client.request(
                "POST", "/api/v1/posts", json_body={"body": "Video", "media_upload_id": upload},
                headers=csrf)
            self.assertEqual(status, code, raw)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT kind FROM media_jobs")],
                         [storage.JOB_KIND])
        self.drain()
        self.assertEqual(list(self.s3.files.values()), [self.data])
