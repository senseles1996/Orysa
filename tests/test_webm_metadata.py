"""Структура WebM після очищення метаданих і декодування реальних кадрів."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import app


HEADER = bytes.fromhex("1a45dfa3 87 4282 84") + b"webm"
SEGMENT = bytes.fromhex("18538067")
TAGS = bytes.fromhex("1254c367")
CLUSTER = bytes.fromhex("1f43b675")


def element(kind, payload):
    # Двобайтовий VINT, зокрема для коротких значень.
    return kind + (0x4000 | len(payload)).to_bytes(2, "big") + payload


class WebMMetadataTests(unittest.TestCase):
    def test_keep_seek_targets_frames_and_offsets(self):
        seek_id = element(b"\x53\xab", TAGS)
        seek = element(bytes.fromhex("114d9b74"), element(b"\x4d\xbb", seek_id))
        frame = element(CLUSTER, element(b"\xa3", TAGS + b"\x83abc"))
        cues = element(bytes.fromhex("1c53bb6b"), b"index")
        # 129 байтів потребують ширшого VINT: 0xff означає невідому довжину.
        for size, void in [(2, b"\xec\x80"), (128, b"\xec\xfe"),
                           (129, b"\xec\x40\x7e"), (384, b"\xec\x41\x7d")]:
            with self.subTest(size=size):
                meta = element(TAGS, b"x" * size)
                clean = element(TAGS, void.ljust(size, b"\0"))
                src = HEADER + element(SEGMENT, seek + meta + frame + meta + cues)
                expected = HEADER + element(SEGMENT, seek + clean + frame + clean + cues)
                self.assertEqual(app.strip_media_metadata(src, "webm"), expected)
                self.assertEqual(app._strip_webm(expected), expected)

    def test_streaming_sizes(self):
        prefix = HEADER + SEGMENT + b"\x01" + b"\xff" * 7 + CLUSTER + b"\xff"
        prefix += element(b"\xa3", TAGS + b"\x83abc")
        source = prefix + element(TAGS, b"private")
        self.assertEqual(app._strip_webm(source),
                         prefix + element(TAGS, b"\xec\x85" + bytes(5)))

    def test_invalid_sizes_and_parent_boundary(self):
        for tail in (b"\0", TAGS, TAGS + b"\0", TAGS + b"\xff",
                     TAGS + b"\x40", TAGS + b"\x8fabc"):
            source = HEADER + element(SEGMENT, tail) + element(b"\xec", bytes(20))
            self.assertEqual(app._strip_webm(source), source)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "requires ffmpeg and ffprobe")
    def test_libvpx_playback_after_upload(self):
        def run(*cmd):
            return subprocess.check_output(cmd, timeout=20)

        if b" libvpx " not in run("ffmpeg", "-hide_banner", "-encoders"):
            self.skipTest("requires libvpx")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "upload.webm"
            run("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                "color=c=purple:s=180x320:r=25:d=3", "-c:v", "libvpx",
                "-threads", "1", "-metadata", "comment=private-gps", path)
            source = path.read_bytes()
            self.assertIn(b"private-gps", source)
            self.assertGreaterEqual(source.count(TAGS), 2)  # SeekID і самі Tags
            result = app.strip_media_metadata(source, "webm")
            self.assertNotIn(b"private-gps", result)
            self.assertEqual(len(result), len(source))
            path.write_bytes(result)
            probe = run("ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-count_frames", "-show_entries", "stream=nb_read_frames",
                        "-of", "json", path)
            self.assertEqual(int(json.loads(probe)["streams"][0]["nb_read_frames"]), 75)
