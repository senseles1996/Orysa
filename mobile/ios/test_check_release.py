import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import ios_info, APP_ID
from check_release import validate


class ReleaseMetadata(unittest.TestCase):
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
