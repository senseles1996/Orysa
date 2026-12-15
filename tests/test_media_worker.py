"""Відео етап 2: карантин, кадри-хеші, драбина, HLS master."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import media_worker  # noqa: E402


class MediaWorkerTest(unittest.TestCase):
    def test_plan_ladder_no_upscale(self):
        self.assertEqual(media_worker.plan_ladder(1080), [270, 480, 720])
        self.assertEqual(media_worker.plan_ladder(480), [270, 480])
        self.assertEqual(media_worker.plan_ladder(240), [240])
        self.assertEqual(media_worker.plan_ladder(None), [480])
        self.assertEqual(len(media_worker.frame_times(10.0)), 3)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg недоступний")
    def test_worker_quarantine_ladder_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            uploads = root / "uploads"
            uploads.mkdir()
            src = uploads / ("a" * 32 + ".mp4")
            subprocess.run(
                ["ffmpeg", "-y", "-f", "lavfi",
                 "-i", "testsrc=duration=2:size=640x480:rate=10",
                 "-f", "lavfi", "-i", "sine=duration=2",
                 "-c:v", "libx264", "-c:a", "aac", "-shortest", str(src)],
                capture_output=True, check=True)
            db = root / "test.db"
            conn = sqlite3.connect(db)
            conn.executescript(
                "CREATE TABLE posts (id INTEGER PRIMARY KEY,"
                " like_count INTEGER DEFAULT 0);"
                "CREATE TABLE media_jobs (id INTEGER PRIMARY KEY,"
                " post_id INTEGER, source_name TEXT, kind TEXT,"
                " status TEXT, created_at TEXT);"
                "INSERT INTO posts VALUES (1, 5);")
            conn.execute(
                "INSERT INTO media_jobs VALUES (1, 1, ?, 'video',"
                " 'queued', '2026-01-01')", (src.name,))
            conn.commit()
            conn.close()
            env = {**os.environ, "DATABASE_PATH": str(db),
                   "UPLOAD_DIR": str(uploads)}
            proc = subprocess.run(
                [sys.executable,
                 str(Path(media_worker.__file__))],
                capture_output=True, text=True, env=env, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            conn = sqlite3.connect(db)
            status, detail = conn.execute(
                "SELECT status, detail FROM media_jobs").fetchone()
            conn.close()
            self.assertEqual(status, "done")
            detail = json.loads(detail)
            self.assertEqual(detail["ladder"], [270, 480])
            self.assertEqual(len(detail["frame_hashes"]), 3)
            self.assertTrue((uploads / "quarantine" / src.name).exists())
            self.assertTrue(
                (uploads / ("a" * 32 + "-hls") / "master.m3u8").exists())
            self.assertTrue(
                (uploads / ("a" * 32 + "-270p.mp4")).exists())
            self.assertNotIn("av1", detail)  # не хіт — без AV1
