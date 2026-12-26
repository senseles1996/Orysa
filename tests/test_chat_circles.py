"""Відеокружечки в особистих повідомленнях: запис-прапорець у потоці
вкладень, перевірка відео за сигнатурою, ліміт розміру, віддача лише
учасникам розмови, кругла розмітка в стрічці й у poll."""

import base64
import json
import os
import sys
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
# Тестовий /tmp може бути маленьким tmpfs: не спрацьовувати на
# дисковий запобіжник _media_guard (його окремо тестує test_beta_deploy).
os.environ.setdefault("DISK_MIN_FREE_MB", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

# Мінімальні заголовки за сигнатурами inspect_video:
# WebM — EBML-магія + DocType «webm» у перших 64 байтах;
# MP4 — розмір боксу, «ftyp» і бренд «isom».
WEBM_BYTES = b"\x1a\x45\xdf\xa3\x42\x82\x84webm" + b"\x00" * 128
MP4_BYTES = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 128
PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")


class ChatCirclesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def pair(self, a_name, b_name):
        a = self.register(a_name)
        b = self.register(b_name)
        self.assertEqual(a.post_json(f"/users/{b_name}/follow", {})[0], 200)
        self.assertEqual(b.post_json(f"/users/{a_name}/follow", {})[0], 200)
        return a, b

    def send_circle(self, client, partner, filename, payload, file_type):
        return client.post_multipart(
            f"/messages/{partner}/attach", fields={"circle": "1"},
            file_field="file", filename=filename, file_bytes=payload,
            file_type=file_type)

    def clip(self, fmt):
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            self.skipTest("requires FFmpeg")
        options = (["-c:v", "libvpx", "-c:a", "libopus"] if fmt=="webm" else
                   ["-c:v", "libx264", "-c:a", "aac", "-movflags", "frag_keyframe+empty_moov"])
        return subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "color=s=320x240:d=1", "-f", "lavfi", "-i", "sine=d=1", *options, "-f", fmt, "pipe:1"])

    def test_webm_circle_flow(self):
        anna, boris = self.pair("circ_anna", "circ_boris")
        status, _, body = self.send_circle(
            anna, "circ_boris", "circle.webm", self.clip("webm"), "video/webm")
        self.assertEqual(status, 201, body)
        message_id = json.loads(body)["id"]
        # Кругла розмітка в розмові в обох учасників.
        for client, partner in ((anna, "circ_boris"), (boris, "circ_anna")):
            status, _, page = client.request("GET", f"/messages/{partner}")
            self.assertEqual(status, 200)
            self.assertIn('class="chat-circle"', page)
            self.assertIn('class="chat-circle-video"', page)
            self.assertIn(f'src="/attach/{message_id}"', page)
        # Віддача — inline-відео лише учасникам, без завантаження.
        status, headers, _raw = boris.request("GET", f"/attach/{message_id}")
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"][0], "video/mp4")  # normalized for playback
        self.assertNotIn("attachment",
                         headers.get("content-disposition", [""])[0])
        stranger = self.register("circ_stranger")
        status, _, _ = stranger.request("GET", f"/attach/{message_id}")
        self.assertEqual(status, 404)
        # Poll несе kind=circle для живого рендеру без перезавантаження.
        status, _, body = boris.request(
            "GET", "/messages/circ_anna/poll?after=0")
        self.assertEqual(status, 200)
        messages = json.loads(body)["messages"]
        mine = [m for m in messages if m["id"] == message_id]
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]["attach"]["kind"], "circle")

    def test_mp4_circle(self):
        anna, boris = self.pair("circ2_anna", "circ2_boris")
        status, _, body = self.send_circle(
            anna, "circ2_boris", "circle.mp4", self.clip("mp4"), "video/mp4")
        self.assertEqual(status, 201, body)
        message_id = json.loads(body)["id"]
        status, headers, _ = boris.request("GET", f"/attach/{message_id}")
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"][0], "video/mp4")

    def test_fragmented_camera_mp4_and_mislabeled_file(self):
        sender, reader = self.pair("mobile_cam", "mobile_peer")
        mp4 = self.clip("mp4")
        self.assertIn(b"moof", mp4)
        for brand in (b"iso6", b"qt  ", b"iso5"):
            clip = mp4[:8] + brand + mp4[12:]
            status, _, body = self.send_circle(sender, "mobile_peer", "note.webm", clip, "video/webm")
            self.assertEqual(status, 201, body)
            mid = json.loads(body)["id"]
            status, headers, _ = reader.request("GET", f"/attach/{mid}", headers={"Range":"bytes=0-255"})
            self.assertEqual(status, 206)
            self.assertEqual(headers["content-type"][0], "video/mp4")
        silent = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "color=s=160x240:d=1", "-c:v", "libx264", "-movflags", "frag_keyframe+empty_moov",
            "-f", "mp4", "pipe:1"])
        self.assertEqual(self.send_circle(sender, "mobile_peer", "note.mp4", silent, "video/mp4")[0], 400)

    def test_circle_rejects_non_video(self):
        anna, _boris = self.pair("circ3_anna", "circ3_boris")
        # Прапорець кружечка не рятує картинку: вміст мусить бути відео.
        status, _, _ = self.send_circle(
            anna, "circ3_boris", "circle.webm", PNG_1PX, "video/webm")
        self.assertEqual(status, 400)
        # І довільний текст під виглядом відео.
        status, _, _ = self.send_circle(
            anna, "circ3_boris", "circle.mp4", b"not a video at all",
            "video/mp4")
        self.assertEqual(status, 400)
        for ext, invalid in (("webm", WEBM_BYTES), ("mp4", MP4_BYTES)):
            status, _, _ = self.send_circle(anna, "circ3_boris", f"circle.{ext}", invalid, f"video/{ext}")
            self.assertEqual(status, 400)
        # Без прапорця те саме відео не проходить як звичайний файл:
        # відеофайл і кружечок не плутаються.
        status, _, _ = anna.post_multipart(
            "/messages/circ3_boris/attach", file_field="file",
            filename="clip.webm", file_bytes=WEBM_BYTES,
            file_type="video/webm")
        self.assertEqual(status, 400)

    def test_circle_oversize(self):
        anna, _boris = self.pair("circ4_anna", "circ4_boris")
        # Понад ліміт вкладення (10 МБ) — 413, як у решти вкладень.
        big = WEBM_BYTES + b"\x00" * (10 * 1024 * 1024)
        status, _, _ = self.send_circle(
            anna, "circ4_boris", "circle.webm", big, "video/webm")
        self.assertEqual(status, 413)

    def test_conversation_has_circle_recorder(self):
        anna, _boris = self.pair("circ5_anna", "circ5_boris")
        status, _, page = anna.request("GET", "/messages/circ5_boris")
        self.assertEqual(status, 200)
        # Кнопка запису біля композера, блок вказує на той самий
        # /attach-потік і несе CSRF для fetch-відправки з app.js.
        self.assertEqual(page.count('class="circle-recorder"'), 1)
        self.assertIn('id="circle-record"', page)
        self.assertIn('data-action="/messages/circ5_boris/attach"', page)
        self.assertIn('class="circle-preview-video"', page)


if __name__ == "__main__":
    unittest.main()
