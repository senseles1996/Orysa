"""Private video-note delivery, lock races and actual synthetic camera encodes."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from shutil import which
import subprocess
import threading
import unittest
from unittest.mock import patch

import test_chat_archive as archive
from test_app import social_app


class VideoNotes(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    path = "/messages/archive1"
    token = "clip-43"
    # A container marker alone is only used when mocking the encoder.
    marker = b"\x1aE\xdf\xa3webm"

    def send(self, data=marker, key=token):
        return self.a.post_multipart(self.path + "/attach", file_field="file", filename="note.mp4",
                                     file_type="video/mp4", file_bytes=data,
                                     fields={"client_message_id":key, "circle":"1"})

    def receipt(self, kind="circle", path=path):
        status, headers, body = self.a.post_json(path + "/receipt",
                                                 {"client_message_id":self.token, "kind":kind})
        self.assertEqual(status, 200, body)
        self.assertIn("no-store", headers["cache-control"][0])
        return json.loads(body)

    def test_lost_acknowledgement_does_not_reencode_or_duplicate(self):
        self.assertEqual(self.receipt()["state"], "unknown")
        with patch.object(social_app.round_video, "encode", return_value=(b"masked", 7)) as encode:
            status, _, body = self.send()
            self.assertEqual(status, 201, body)
            mid = json.loads(body)["id"]
            self.assertEqual(self.receipt(), {"ok":True, "state":"sent", "id":mid})
            self.assertEqual(self.receipt(kind="attach")["state"], "unknown")
            self.assertEqual(self.receipt(path="/messages/archive2")["state"], "unknown")
            self.assertEqual(self.send(key="invalid/key")[0], 400)
            # Even if the server is busy, replaying the same clip recovers its ID.
            encode.side_effect = BlockingIOError
            status, _, body = self.send()
            self.assertEqual(status, 200)
            self.assertTrue(json.loads(body)["replayed"])
            self.assertEqual(json.loads(body)["id"], mid)
            self.assertEqual(self.send(data=self.marker + b"other")[0], 409)
            self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 1)
            self.assertEqual(self.db.execute("SELECT count(*) FROM notifications WHERE message_id=?",
                                             (mid,)).fetchone()[0], 1)
            self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete")[0], 200)
            self.assertEqual(self.receipt()["state"], "removed")
            self.assertEqual(self.send()[0], 409)
            self.assertEqual(encode.call_count, 1)

    def test_concurrent_retries_commit_only_one_copy(self):
        both_ready = threading.Barrier(2, timeout=5)

        def finish(*args):
            both_ready.wait()
            return b"masked", 3

        with patch.object(social_app.round_video, "encode", side_effect=finish), ThreadPoolExecutor(2) as pool:
            attempts = [pool.submit(self.send) for _ in range(2)]
            replies = [attempt.result() for attempt in attempts]
        self.assertEqual(sorted(r[0] for r in replies), [200, 201])
        ids = {json.loads(r[2])["id"] for r in replies}
        self.assertEqual(ids, {self.receipt()["id"]})
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 1)

    def test_no_delivery_after_hidden_chat_relocks_during_encoding(self):
        self.assertEqual(self.b.post_json("/messages/archive0", {"body":"Earlier"})[0], 201)
        self.assertEqual(self.a.post_json("/messages/inbox/organize",
            {"kind":"direct", "target":self.ids[1], "action":"hide"})[0], 200)

        def unlock():
            self.assertEqual(self.a.post_json("/messages/lock/password", {"password":"test-chat-archive"})[0], 200)

        def lock(*args):
            # A second tab closes the grant while the server is processing the upload.
            self.assertEqual(self.a.post_json("/messages/lock/close")[0], 200)
            return b"masked", 2

        unlock()
        with patch.object(social_app.round_video, "encode", side_effect=lock):
            status, _, body = self.send()
            self.assertEqual(status, 423, body)
            self.assertTrue(json.loads(body)["locked"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages WHERE attach_name IS NOT NULL").fetchone()[0], 0)
        unlock()
        self.assertEqual(self.receipt()["state"], "unknown")
        with patch.object(social_app.round_video, "encode", return_value=(b"masked", 2)):
            self.assertEqual(self.send()[0], 201)

    def test_signout_during_encode_does_not_create_an_attachment(self):
        def signout(*args):
            self.assertEqual(self.a.post_json("/logout")[0], 200)
            return b"masked", 2

        with patch.object(social_app.round_video, "encode", side_effect=signout):
            self.assertEqual(self.send()[0], 403)
        for table in ("messages", "message_requests"):
            self.assertEqual(self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)

    @unittest.skipUnless(which("ffmpeg") and which("ffprobe"), "requires FFmpeg")
    def test_camera_containers_private_range_and_stored_pixels(self):
        def make_clip(fmt, audio=True):
            # Pipe produces a WebM with no final duration or a fragmented mobile MP4.
            args = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=red:s=420x320:r=24:d=1.3"]
            if audio:
                args += ["-f", "lavfi", "-i", "sine=frequency=880:duration=1.3:sample_rate=48000"]
            if fmt == "mp4":
                args += ["-c:v", "libx264", "-movflags", "+frag_keyframe+empty_moov+default_base_moof",
                         "-g", "12", "-c:a", "aac"]
            else:
                args += ["-c:v", "libvpx", "-deadline", "realtime", "-c:a", "libopus"]
            return subprocess.check_output(args + ["-metadata", "title=Private title", "-threads", "1",
                                                   "-f", fmt, "pipe:1"], timeout=10)

        self.assertEqual(self.send(make_clip("mp4", audio=False))[0], 400)
        self.assertEqual(self.receipt()["state"], "unknown")
        for fmt in ("webm", "mp4"):
            with self.subTest(container=fmt):
                status, _, body = self.send(make_clip(fmt), key=fmt)
                self.assertEqual(status, 201, body)
                mid = json.loads(body)["id"]
                url = f"/attach/{mid}"
                status, headers, _ = self.b.request("GET", url, headers={"Range":"bytes=0-1"})
                self.assertEqual(status, 206)
                self.assertIn("no-store", headers["cache-control"][0])
                self.assertEqual(headers["content-type"][0], "video/mp4")
                self.assertEqual(self.c.request("GET", url, headers={"Range":"bytes=0-1"})[0], 404)
                name, label = self.db.execute("SELECT attach_name, attach_label FROM messages WHERE id=?",
                                             (mid,)).fetchone()
                target = Path(self.db.execute("PRAGMA database_list").fetchone()[2]).parent / "media" / name
                self.assertIn("0:01", label)
                self.assertNotIn(b"Private title", target.read_bytes())
                info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                    "stream=codec_name,width,height", "-of", "json", str(target)], timeout=5))
                self.assertEqual([s["codec_name"] for s in info["streams"]], ["h264", "aac"])
                video = info["streams"][0]
                self.assertEqual((video["width"], video["height"]), (480, 480))
                rgb = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(target),
                    "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"], timeout=10)
                self.assertGreater(rgb[3 * (240 * 480 + 240)], 220)
                for pixel in (0, 479, 479*480, 480*480-1):
                    self.assertLess(max(rgb[3*pixel:3*pixel+3]), 15)
                self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete")[0], 200)
                self.assertFalse(target.exists())
                self.assertEqual(self.b.request("GET", url)[0], 404)
