"""Offline checks for an actual iPhone Release product, prior to distribution."""
from pathlib import Path
import plistlib
import re
import subprocess
import sys


def validate(info, build):
    expected = {
        "CFBundleIdentifier": "app.orysa.mobile",
        "OrysaHost": "orysa-production.up.railway.app",
        "CFBundleSupportedPlatforms": ["iPhoneOS"],
        "CFBundlePackageType": "APPL",
        "CFBundleVersion": build,
        "UIDeviceFamily": [1],
    }
    errors = [key for key, value in expected.items() if info.get(key) != value]
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", info.get("CFBundleShortVersionString", "")):
        errors.append("CFBundleShortVersionString")
    # Inspect the SDK recorded in the product, independent of the deployment target.
    sdk = re.fullmatch(r"iphoneos([0-9]+)(?:[.][0-9]+)*", info.get("DTSDKName", ""))
    if not sdk or int(sdk[1]) < 26:
        errors.append("DTSDKName")
    for key in ("NSCameraUsageDescription", "NSMicrophoneUsageDescription",
                "NSPhotoLibraryUsageDescription"):
        if not str(info.get(key) or "").strip():
            errors.append(key)
    if "audio" not in info.get("UIBackgroundModes", []):
        errors.append("UIBackgroundModes")
    if info.get("NSAppTransportSecurity", {}).get("NSAllowsArbitraryLoads"):
        errors.append("NSAppTransportSecurity.NSAllowsArbitraryLoads")
    if errors:
        raise ValueError("Unexpected Release metadata: " + ", ".join(errors))


def verify(app, build):
    info = plistlib.loads((app / "Info.plist").read_bytes())
    validate(info, build)
    binary = app / info["CFBundleExecutable"]
    subprocess.run(["xcrun", "lipo", str(binary), "-verify_arch", "arm64"], check=True)
    if not (app / "Assets.car").is_file():
        raise ValueError("Missing compiled assets")
    print("Verified iPhone Release", info["CFBundleShortVersionString"], build,
          "without checking signing or production availability")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), sys.argv[2])
