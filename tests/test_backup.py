"""Тести скрипта резервних копій: backup -> verify -> restore."""

import errno
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402
from scripts import backup  # noqa: E402

SCRIPT = ROOT / "scripts" / "backup.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, timeout=60)


class BackupTest(unittest.TestCase):
    def test_failed_backup_keeps_last_restorable_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, uploads, out = root / "source.db", root / "media", root / "out"
            clip = uploads / "video-hls" / "fragment.ts"
            clip.parent.mkdir(parents=True)
            clip.write_bytes(b"original")
            with closing(sqlite3.connect(source)) as conn:
                conn.execute("CREATE TABLE clips (id INTEGER PRIMARY KEY)")
                conn.execute("INSERT INTO clips VALUES (1)")
                conn.commit()
            args = ["backup", "--db", str(source), "--uploads", str(uploads),
                    "--out", str(out), "--keep", "1"]
            self.assertEqual(backup.main(args), 0)
            # Давнє ім’я гарантує, що ротація за --keep 1 прибрала б цю копію.
            archive = next(out.glob("*.zip")).rename(out / "orysa-backup-20000101-000000.zip")
            original = archive.read_bytes()
            with mock.patch.object(zipfile.ZipFile, "write",
                                   side_effect=OSError(errno.ENOSPC, "full")):
                with self.assertRaises(OSError) as raised:
                    backup.main(args)
            self.assertEqual(raised.exception.errno, errno.ENOSPC)
            self.assertEqual(list(out.iterdir()), [archive])

            write = zipfile.ZipFile.write

            def changed_during_backup(zf, path, name):
                if path == clip:
                    clip.write_bytes(b"modified")  # Той самий розмір, інший вміст.
                write(zf, path, name)

            with mock.patch.object(zipfile.ZipFile, "write", changed_during_backup):
                with self.assertRaisesRegex(SystemExit, "Хеш"):
                    backup.main(args)
            self.assertEqual(list(out.iterdir()), [archive])
            self.assertEqual(archive.read_bytes(), original)
            with mock.patch.object(zipfile.ZipFile, "extract", autospec=True,
                                   side_effect=zipfile.ZipFile.extract) as extract:
                self.assertEqual(backup.main(["verify", "--archive", str(archive)]), 0)
            self.assertEqual([call.args[1] for call in extract.call_args_list], ["social.db"])
            restored = root / "isolated"
            self.assertEqual(backup.main([
                "restore", "--archive", str(archive), "--db", str(restored / "db"),
                "--uploads", str(restored / "media")]), 0)
            self.assertEqual((restored / "media/video-hls/fragment.ts").read_bytes(), b"original")
            with closing(sqlite3.connect(restored / "db")) as conn:
                self.assertEqual(conn.execute("SELECT id FROM clips").fetchall(), [(1,)])
            self.assertEqual(clip.read_bytes(), b"modified")
            # Після успішної повторної спроби працює ротація.
            self.assertEqual(backup.main(args), 0)
            self.assertFalse(archive.exists())
            self.assertEqual(len(list(out.iterdir())), 1)

    def test_backup_verify_restore_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            db_path = tmp_path / "social.db"
            uploads = tmp_path / "uploads"
            uploads.mkdir()
            (uploads / "photo.png").write_bytes(b"\x89PNG fake")
            social_app.init_db(str(db_path))
            with social_app.connect(str(db_path)) as conn:
                conn.execute(
                    "INSERT INTO users (username, display_name, bio,"
                    " password_hash, created_at) VALUES (?, ?, '', ?, ?)",
                    ("backup_user", "Бекап", "hash", social_app.now_iso()))
                conn.commit()

            proc = run("backup", "--db", str(db_path),
                       "--uploads", str(uploads), "--out", str(tmp_path / "out"))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            archives = list((tmp_path / "out").glob("orysa-backup-*.zip"))
            self.assertEqual(len(archives), 1)
            archive = archives[0]

            proc = run("verify", "--archive", str(archive))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("справний", proc.stdout)

            # Відновлення поверх наявної бази без --force заборонене
            proc = run("restore", "--archive", str(archive),
                       "--db", str(db_path), "--uploads", str(uploads))
            self.assertNotEqual(proc.returncode, 0)

            # Катастрофа: база й фото зникли
            db_path.unlink()
            (uploads / "photo.png").unlink()
            proc = run("restore", "--archive", str(archive),
                       "--db", str(db_path), "--uploads", str(uploads))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual((uploads / "photo.png").read_bytes(), b"\x89PNG fake")
            conn = sqlite3.connect(db_path)
            try:
                row = conn.execute(
                    "SELECT username FROM users WHERE username = 'backup_user'"
                ).fetchone()
            finally:
                conn.close()
            self.assertIsNotNone(row)

            # Пошкоджений архів verify відхиляє
            broken = tmp_path / "broken.zip"
            data = bytearray(archive.read_bytes())
            data[len(data) // 2] ^= 0xFF
            broken.write_bytes(bytes(data))
            proc = run("verify", "--archive", str(broken))
            self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
