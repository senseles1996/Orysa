"""No network or bucket credentials, including when exercising --upload."""

import base64
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.archive_glb_master import main

MODELS = Path(__file__).resolve().parents[1] / "assets-b64" / "static" / "models"


class ArchiveMasterTest(unittest.TestCase):
    def setUp(self):
        self.storage = Mock()
        modules = patch.dict(sys.modules, {"media_bucket": self.storage})
        modules.start()
        self.addCleanup(modules.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "private-name.glb"
        self.raw = base64.b64decode((MODELS / "body-female.glb.b64").read_bytes())
        self.path.write_bytes(self.raw)
        self.digest = hashlib.sha256(self.raw).hexdigest()
        self.key = f"masters/v1/{self.digest}.glb"

    def run_cli(self, *flags):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main([str(self.path), *flags]), 0)
        return json.loads(out.getvalue())

    def test_offline_plan(self):
        result = self.run_cli()
        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["key"], self.key)
        self.assertEqual(result["joints"], 53)
        self.assertNotIn(self.path.name, str(result))
        self.assertFalse(self.storage.mock_calls)

    def test_explicit_upload_only(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([str(self.path), "--up"])
        self.assertFalse(self.storage.mock_calls)
        self.storage.put_verified.return_value = self.digest
        self.assertEqual(self.run_cli("--upload")["status"], "verified")
        self.storage.put_verified.assert_called_once_with(
            self.storage.client.return_value, self.storage.bucket_name.return_value,
            self.key, self.path, "model/gltf-binary", expected_sha256=self.digest)
        self.assertEqual(self.path.read_bytes(), self.raw)

    def test_prop_requires_opt_in(self):
        self.path.write_bytes(base64.b64decode((MODELS / "item-dress.glb.b64").read_bytes()))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main([str(self.path), "--upload"])
        self.assertEqual(self.run_cli("--prop")["joints"], 0)
        self.assertFalse(self.storage.mock_calls)

    def test_unverified_archive_never_reports_success(self):
        for error in (None, RuntimeError("secret.example")):
            self.storage.put_verified.side_effect = error
            self.storage.put_verified.return_value = "0" * 64
            with contextlib.redirect_stderr(io.StringIO()) as err, \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(self.path), "--upload"]), 1)
            self.assertNotIn("secret.example", err.getvalue())
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(self.path.read_bytes(), self.raw)
