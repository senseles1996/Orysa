import os
import plistlib
import tempfile
import zipfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import testflight as tf
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import ios_info, APP_ID


def fixture(package, build="27", omit=""):
    info = dict(ios_info(), CFBundleIdentifier=APP_ID, CFBundleSupportedPlatforms=["iPhoneOS"],
                DTSDKName="iphoneos26.2", CFBundleVersion=build, CFBundleExecutable="Orysa",
                CFBundleShortVersionString="0.1.0", UIDeviceFamily=[1])
    with zipfile.ZipFile(package, "w") as ipa:
        ipa.writestr("Payload/Orysa.app/Info.plist", plistlib.dumps(info))
        for part in ("Orysa", "Assets.car", "_CodeSignature/CodeResources"):
            if part != omit:
                ipa.writestr("Payload/Orysa.app/" + part, b"fixture")



class TestFlightCommands(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.archive = self.work / "Orysa.xcarchive"
        self.archive.mkdir()
        for mock in (patch("builtins.print"),
                     patch.dict(os.environ, ORYSA_TEAM_ID="ABCD123456", ORYSA_BUILD_NUMBER="27"),
                     patch.object(tf.sys, "platform", "darwin"),
                     patch.object(tf, "output_folder", return_value=self.work),
                     patch.object(tf.check_release, "verify")):
            mock.start()
            self.addCleanup(mock.stop)
        runner = patch.object(tf, "run", return_value="TeamIdentifier=ABCD123456\n")
        self.run_xcode = runner.start()
        self.addCleanup(runner.stop)

    def test_default_never_signs_or_uploads(self):
        with patch.dict(os.environ, clear=True):
            tf.main([])
        self.run_xcode.assert_not_called()

    def test_invalid_input_stops_before_provisioning(self):
        for env in ({"ORYSA_TEAM_ID": ""}, {"ORYSA_BUILD_NUMBER": "0"},
                    {"ORYSA_BUILD_NUMBER": "27;invalid"}):
            with self.subTest(env=env), patch.dict(os.environ, env), self.assertRaises(ValueError):
                tf.main(["archive"])
        self.run_xcode.assert_not_called()

    def test_archive_only(self):
        tf.main(["archive"])
        args = self.run_xcode.call_args_list[1].args
        self.assertIn("archive", args)
        self.assertIn("CURRENT_PROJECT_VERSION=27", args)
        self.assertIn("DEVELOPMENT_TEAM=ABCD123456", args)
        self.assertFalse(any("-exportArchive" in c.args for c in self.run_xcode.call_args_list))

    def test_mismatched_team_blocks_upload(self):
        self.run_xcode.return_value = "TeamIdentifier=WRONG12345"
        with self.assertRaisesRegex(ValueError, "different team"):
            tf.main(["upload", "--archive", str(self.archive)])
        self.assertFalse((self.work / "ExportOptions.plist").exists())

    def test_export_and_upload_are_distinct(self):
        package = self.work / "export/Orysa.ipa"
        package.parent.mkdir()
        fixture(package)
        for mode in ("export", "upload"):
            tf.main([mode, "--archive", str(self.archive)])
            params = plistlib.loads((self.work / "ExportOptions.plist").read_bytes())
            self.assertEqual(params["destination"], mode)
            self.assertEqual(params["method"], "app-store-connect")
            self.assertFalse(params["manageAppVersionAndBuildNumber"])
            self.assertIn("-exportArchive", self.run_xcode.call_args.args)

    def test_invalid_packages(self):
        package = self.work / "invalid.ipa"
        package.write_bytes(b"not a package")
        with self.assertRaises(ValueError):
            tf.verify_export(package, "27")
        fixture(package, build="26")
        with self.assertRaisesRegex(ValueError, "CFBundleVersion"):
            tf.verify_export(package, "27")
        for part in ("Orysa", "Assets.car", "_CodeSignature/CodeResources"):
            fixture(package, omit=part)
            with self.assertRaisesRegex(ValueError, "component"):
                tf.verify_export(package, "27")
