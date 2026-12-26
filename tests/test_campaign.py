"""Offline checks for paid job boundaries. No credentials or provider calls required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from tools.runway import media_jobs as jobs


class CampaignTest(unittest.TestCase):
    def test_dry_runs_do_not_start_work(self):
        with tempfile.TemporaryDirectory() as d, patch.object(jobs.importlib, "import_module") as sdk:
            for provider in ("higgsfield", "fal"):
                jobs.run(provider, 7, Path(d))
            sdk.assert_not_called()
            self.assertFalse(list(Path(d).iterdir()))

    def test_block_paid_submission_with_no_key(self):
        with patch.dict(jobs.os.environ, {}, clear=True), tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                jobs.run("fal", 7, Path(d), paid=True)
            with self.assertRaises(ValueError):
                jobs.run("higgsfield", 7, Path(d), paid=True)

    def test_fixed_clip_and_resume(self):
        for provider in ("higgsfield", "fal"):
            with self.subTest(provider=provider), tempfile.TemporaryDirectory() as d:
                sdk = MagicMock()
                sdk.upload_file.return_value = "https://example.com/image.webp"
                sdk.submit.return_value.request_id = "single-request"
                result = {"url": "https://example.com/film.mp4"}
                sdk.result.return_value = {"video": result, "model_glb": result}
                with (patch.dict(jobs.os.environ, {"HF_KEY":"test", "FAL_KEY":"test"}),
                      patch.object(jobs, "download") as download,
                      patch.object(jobs.importlib, "import_module", return_value=sdk)):
                    jobs.run(provider, 7, Path(d), paid=True)
                    with self.assertRaises(FileExistsError):
                        jobs.run(provider, 7, Path(d), paid=True)
                    jobs.run(provider, 7, Path(d), resume=True)
                    self.assertEqual(download.call_count, 2)
                    sdk.upload_file.assert_called_once()
                    sdk.submit.assert_called_once()
                    args = sdk.submit.call_args.kwargs["arguments"]
                    if provider == "fal":
                        self.assertEqual(args["resolution"], 1024)
                        self.assertEqual(args["decimation_target"], 50000)
                    else:
                        self.assertEqual(args["duration"], 5)
                        self.assertEqual(args["sound"], "off")
                        self.assertEqual(args["last_image_url"], args["image_url"])

    def test_reject_untrusted_results(self):
        with self.assertRaises(ValueError):
            jobs.download("fal", "https://fal.media.example.org/x.glb", None)
        with self.assertRaises(ValueError):
            jobs.download("higgsfield", "http://higgsfield.ai/a.mp4", None)
        with self.assertRaises(ValueError):
            jobs.check_glb(b"glTF" + bytes(100))
