"""Тести скрипта резервних копій: backup -> verify -> restore."""

import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402

SCRIPT = ROOT / "scripts" / "backup.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, timeout=60)


class BackupTest(unittest.TestCase):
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
