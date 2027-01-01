import json
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare
from prepare import ios_info, APP_ID
from check_release import validate


class ReleaseMetadata(unittest.TestCase):
    def test_launch_artwork_matches_system_screen(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(prepare, "ROOT", Path(tmp)), \
                patch.object(prepare, "icon", return_value=b"local"), patch.object(prepare.subprocess, "run") as resize:
            prepare.ios()
            root = Path(tmp) / "ios/Orysa"
            launch = plistlib.loads((root / "Info.plist").read_bytes())["UILaunchScreen"]
            self.assertEqual(launch, {"UIImageName": "LaunchMark", "UIColorName": "LaunchInk",
                                      "UIImageRespectsSafeAreaInsets": False})
            assets = root / "Assets.xcassets"
            color = json.loads((assets / "LaunchInk.colorset/Contents.json").read_bytes())
            self.assertEqual(color["colors"][0]["color"]["components"]["alpha"], "1.000")
            mark = assets / "LaunchMark.imageset"
            images = json.loads((mark / "Contents.json").read_bytes())["images"]
            self.assertEqual([i["scale"] for i in images], ["1x", "2x", "3x"])
            for scale, image in enumerate(images, 1):
                size = str(96 * scale)
                resize.assert_any_call(["sips", "-z", size, size, str(Path(tmp) / "ios/build/source.png"),
                                        "--out", str(mark / image["filename"])], check=True)

    def test_device_product(self):
        info = dict(ios_info(), CFBundleIdentifier=APP_ID, CFBundleSupportedPlatforms=["iPhoneOS"],
                    DTSDKName="iphoneos26.2", CFBundleVersion="27", CFBundleShortVersionString="0.1.0", UIDeviceFamily=[1])
        validate(info, "27")
        for key, value in (("DTSDKName", "iphoneos18.5"), ("CFBundleVersion", "26"), ("OrysaHost", "localhost"),
                           ("CFBundleSupportedPlatforms", ["iPhoneSimulator"]),
                           ("CFBundleShortVersionString", "$(MARKETING_VERSION)"),
                           ("NSMicrophoneUsageDescription", " "), ("UIBackgroundModes", []),
                           ("NSAppTransportSecurity", {"NSAllowsArbitraryLoads": True})):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                validate({**info, key: value}, "27")
