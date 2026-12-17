import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deploy.turn_host import prepare
from providers import turn_config


class TurnHostTest(unittest.TestCase):
    def test_private_files_match_server_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output"
            prepare("1.2.3.4", path)
            conf = path / "turnserver.conf"
            env = path / "railway.env"
            for file in (path, conf, env):
                self.assertEqual(file.stat().st_mode & 0o077, 0)
            settings = dict(line.split("=", 1) for line in env.read_text().splitlines())
            with patch.dict(os.environ, settings):
                urls, key = turn_config()
            self.assertEqual(urls, ["turn:1.2.3.4:3478?transport=udp",
                                    "turn:1.2.3.4:3478?transport=tcp"])
            self.assertEqual(len(key), 64)
            self.assertTrue("static-auth-secret=" + key.decode() in conf.read_text().splitlines())
            with self.assertRaises(FileExistsError):
                prepare("1.2.3.4", path)
            self.assertTrue(settings["TURN_SHARED_SECRET"] in env.read_text())

    def test_reject_invalid_listener(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output"
            for host in ("127.0.0.1", "0.0.0.0", "10.0.0.1", "224.0.0.1", "::1",
                         "1.2.3.4\nno-auth", "100.64.0.1"):
                with self.assertRaises(ValueError):
                    prepare(host, path)
                self.assertFalse(path.exists())
