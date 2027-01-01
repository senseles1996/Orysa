"""Prepare both native targets from the same routes and original Orysa artwork."""
import argparse
import base64
import json
from pathlib import Path
import plistlib
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
HOST = "orysa-production.up.railway.app"
APP_ID = "app.orysa.mobile"
SHORTCUTS = [
    ("messages", "Чати", "Message", "ic_dialog_email"),
    ("studio", "Студія", "Compose", "ic_menu_edit"),
    ("search", "Пошук", "Search", "ic_menu_search"),
    ("me", "Профіль", "Contact", "ic_menu_myplaces"),
]


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def icon():
    return base64.b64decode((ROOT.parent / "assets-b64/static/icon-512.png.b64").read_bytes())


def android():
    res = ROOT / "android/src/main/res"
    write(res / "drawable-nodpi/orysa.png", icon())
    values = ET.Element("resources")
    ET.SubElement(values, "string", name="orysa_host", translatable="false").text = HOST
    actions = ET.Element("shortcuts", {"xmlns:android": "http://schemas.android.com/apk/res/android"})
    for path, title, _, symbol in SHORTCUTS:
        ET.SubElement(values, "string", name="launch_" + path).text = title
        entry = ET.SubElement(actions, "shortcut", {
            "android:shortcutId": path, "android:icon": "@android:drawable/" + symbol,
            "android:shortcutShortLabel": "@string/launch_" + path,
        })
        ET.SubElement(entry, "intent", {"android:action": APP_ID + "." + path,
                                        "android:targetPackage": APP_ID,
                                        "android:targetClass": APP_ID + ".MainActivity"})
    write(res / "values/launch.xml", ET.tostring(values, encoding="utf-8"))
    write(res / "xml/shortcuts.xml", ET.tostring(actions, encoding="utf-8"))


def ios_info():
    return {
        "CFBundleIdentifier": "$(PRODUCT_BUNDLE_IDENTIFIER)", "CFBundleName": "Orysa",
        "CFBundleDisplayName": "Orysa", "CFBundleExecutable": "$(EXECUTABLE_NAME)",
        "CFBundlePackageType": "APPL", "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleVersion": "$(CURRENT_PROJECT_VERSION)", "CFBundleShortVersionString": "$(MARKETING_VERSION)",
        "CFBundleDevelopmentRegion": "uk", "LSRequiresIPhoneOS": True,
        "UILaunchScreen": {"UIColorName": "LaunchInk", "UIImageName": "LaunchMark",
                           "UIImageRespectsSafeAreaInsets": False},
        "OrysaHost": HOST,
        "UIApplicationSceneManifest": {"UIApplicationSupportsMultipleScenes": False,
                                        "UISceneConfigurations": {}},
        "UISupportedInterfaceOrientations": ["UIInterfaceOrientationPortrait",
            "UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"],
        "UIBackgroundModes": ["audio"],
        "NSCameraUsageDescription": "Камера для відеодзвінків, відеоповідомлень та зйомки дописів.",
        "NSMicrophoneUsageDescription": "Мікрофон для дзвінків, голосових повідомлень і відео.",
        "NSPhotoLibraryUsageDescription": "Вибери фото або відео для допису, профілю чи чату.",
        "UIApplicationShortcutItems": [
            {"UIApplicationShortcutItemType": path, "UIApplicationShortcutItemTitle": title,
             "UIApplicationShortcutItemIconType": "UIApplicationShortcutIconType" + symbol}
            for path, title, symbol, _ in SHORTCUTS],
    }


def ios():
    source = ROOT / "ios/Orysa"
    write(source / "Info.plist", plistlib.dumps(ios_info()))
    assets = source / "Assets.xcassets"
    info = {"author": "xcode", "version": 1}
    write(assets / "Contents.json", json.dumps({"info": info}).encode())
    icons = assets / "AppIcon.appiconset"
    entry = {"idiom": "universal", "platform": "ios", "size": "1024x1024", "filename": "Orysa.png"}
    write(icons / "Contents.json", json.dumps({"images": [entry], "info": info}).encode())
    original = ROOT / "ios/build/source.png"
    write(original, icon())
    subprocess.run(["sips", "-z", "1024", "1024", str(original), "--out", str(icons / "Orysa.png")], check=True)
    # Use the same local artwork in the system launch screen and under WebKit.
    color = {"idiom": "universal", "color": {"color-space": "srgb", "components": {
        "red": "0.043", "green": "0.031", "blue": "0.098", "alpha": "1.000"}}}
    write(assets / "LaunchInk.colorset/Contents.json", json.dumps({"colors": [color], "info": info}).encode())
    mark = assets / "LaunchMark.imageset"
    images = [{"idiom": "universal", "scale": f"{n}x", "filename": f"Mark{n}x.png"} for n in (1, 2, 3)]
    write(mark / "Contents.json", json.dumps({"images": images, "info": info}).encode())
    for n, image in enumerate(images, 1):
        size = str(96 * n)
        subprocess.run(["sips", "-z", size, size, str(original), "--out", str(mark / image["filename"])], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["android", "ios"])
    (ios if parser.parse_args().target == "ios" else android)()
