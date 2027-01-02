"""Treat the lab as a black-box subprocess, including its lifetime and isolated storage."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import urlparse

from test_app import Client

SERVER = Path(__file__).resolve().parents[1] / "scripts" / "qa_server.py"


@contextmanager
def running_lab(root):
    info = root / "entry.json"
    env = dict(os.environ, DATABASE_PATH=str(root / "untouched.db"), COOKIE_SECURE="1",
               UPLOAD_DIR=str(root / "uploads"), DEBUG="1", ORYSA_JSON_LOG="1")
    with subprocess.Popen([sys.executable, str(SERVER), "--native-info", str(info),
                           "--state-dir", str(root / "state")], env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
        try:
            for _ in range(300):
                if proc.poll() is not None:
                    raise RuntimeError(proc.stdout.read()[-1200:])
                if info.exists() and info.stat().st_size:
                    break
                time.sleep(.05)
            else:
                raise TimeoutError("Lab did not start")
            assert stat.S_IMODE(info.stat().st_mode) == 0o600
            details = json.loads(info.read_bytes())
            assert urlparse(details["base_url"]).hostname == "127.0.0.1"
            yield details
        finally:
            proc.terminate()
            output = proc.communicate(timeout=10)[0]
            assert "/qa-start/" not in output
    assert not info.exists()
    assert not (root / "untouched.db").exists() and not (root / "uploads").exists()


def pair(info):
    clients = []
    for key, user in [("entry_path", "lab_a"), ("second_path", "lab_b")]:
        c = Client(urlparse(info["base_url"]).port)
        status, headers, _ = c.request("GET", info[key])
        assert status == 303 and headers["location"] == ["/play"]
        status, _, body = c.request("GET", "/api/v1/me")
        assert status == 200 and json.loads(body)["data"]["username"] == user
        clients.append(c)
    return clients


class TestQaServer(unittest.TestCase):
    def test_isolation_replay_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            with running_lab(Path(tmp)) as info:
                visitor = Client(urlparse(info["base_url"]).port)
                self.assertEqual(visitor.request("GET", "/health")[0], 200)
                for path in ["/", "/play", "/api/v1/me", "/static/app.js", "/messages"]:
                    self.assertEqual(visitor.request("GET", path)[0], 403)
                self.assertEqual(visitor.request("POST", "/register")[0], 403)
                self.assertEqual(visitor.request("HEAD", info["entry_path"])[0], 403)
                self.assertEqual(visitor.request("GET", info["entry_path"],
                                                 headers={"Host": "other.invalid"})[0], 403)
                a, b = pair(info)
                self.assertEqual(visitor.request("GET", info["entry_path"])[0], 403)
                self.assertEqual(a.request("GET", "/play")[0], 200)
                msg = "qa-only-54321"
                self.assertEqual(a.post_json("/messages/lab_b", {"body": msg})[0], 201)
                self.assertIn(msg, b.request("GET", "/messages/lab_a")[2])
            with running_lab(Path(tmp)) as new:
                a.port = urlparse(new["base_url"]).port
                self.assertEqual(a.request("GET", "/api/v1/me")[0], 403)
                self.assertEqual(a.request("GET", info["second_path"])[0], 403)
                _, b = pair(new)
                self.assertIn(msg, b.request("GET", "/messages/lab_a")[2])

    def test_reject_unmarked_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "state").mkdir()
            file = root / "state/lab.db"
            file.write_text("leave alone")
            with self.assertRaisesRegex(RuntimeError, "empty or previously initialized"):
                with running_lab(root):
                    self.fail("foreign storage opened")
            self.assertEqual(file.read_text(), "leave alone")
