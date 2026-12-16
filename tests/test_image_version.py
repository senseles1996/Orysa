"""Exercise the actual container startup script with an isolated process probe."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class ImageRevisionTest(unittest.TestCase):
    def test_startup_revision(self):
        entry = Path(__file__).resolve().parents[1] / "docker-entrypoint.sh"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "static").mkdir()
            # Never change ownership or start the worker or application in this test.
            for name, command in (("id", "echo 1000"), ("python3", 'echo "${APP_COMMIT_SHA:-unset}"')):
                probe = root / name
                probe.write_text("#!/bin/sh\n" + command + "\n")
                probe.chmod(0o755)
            env = {"PATH": tmp + os.pathsep + os.defpath, "DATABASE_PATH": tmp + "/unused.db",
                   "UPLOAD_DIR": tmp + "/uploads", "MEDIA_WORKER": "0"}

            def check(expected):
                result = subprocess.run(["sh", str(entry)], cwd=root, env=env,
                                        capture_output=True, check=True, text=True)
                self.assertEqual(result.stdout.strip(), expected)

            stamp = root / "static/revision.txt"
            check("unset")
            for value in ("f" * 39, "x" * 40, "0" * 41):
                stamp.write_text(value)
                check("unset")
            stamp.write_text("a" * 40)
            check("a" * 40)
            env["APP_COMMIT_SHA"] = "b" * 40
            check("b" * 40)
            (root / "python3").write_text('#!/bin/sh\necho "$1"\n')
            check("app.py")
            env["TURN_URL"] = "turn:relay.invalid:3478"
            check("app.py")
            env["TURN_SHARED_SECRET"] = "test-only-" * 4
            check("turn_server.py")
