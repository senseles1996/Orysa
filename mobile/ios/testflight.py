"""Opt-in iPhone distribution on a Mac using Xcode's signed-in account."""
import argparse
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile
import zipfile

import check_release

ROOT = Path(__file__).resolve().parent


def credentials():
    # Identifiers only. Authentication and signing keys stay in Xcode.
    team = os.environ.get("ORYSA_TEAM_ID", "")
    build = os.environ.get("ORYSA_BUILD_NUMBER", "")
    if not re.fullmatch(r"[A-Z0-9]{10}", team):
        raise ValueError("Set ORYSA_TEAM_ID to the intended Apple Developer Team ID")
    if not re.fullmatch(r"[1-9][0-9]*", build):
        raise ValueError("Set ORYSA_BUILD_NUMBER to an unused positive integer")
    return team, build


def export_options(action, team):
    if action not in ("export", "upload"):
        raise ValueError("Select export or upload")
    return {
        "method": "app-store-connect",
        "destination": action,
        "signingStyle": "automatic",
        "teamID": team,
        "manageAppVersionAndBuildNumber": False,
    }


def check_source():
    # Used without an Apple account, including on unsigned CI builds.
    project = (ROOT / "project.yml").read_text()
    for key, value in (("PRODUCT_BUNDLE_IDENTIFIER", "app.orysa.mobile"),
                       ("CODE_SIGN_STYLE", "Automatic")):
        if not re.search(rf"^\s*{key}:\s*{re.escape(value)}\s*$", project, re.M):
            raise ValueError("Check project.yml setting " + key)
    print("Orysa project settings checked. No signing or Apple account access attempted.")


def run(*args):
    # Avoid relaying account details, keychain identities or Xcode session logs to CI.
    return subprocess.run(args, cwd=ROOT, check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout


def check_archive(archive, team, build):
    app = archive / "Products/Applications/Orysa.app"
    check_release.verify(app, build)
    run("codesign", "--verify", "--deep", "--strict", str(app))
    details = run("codesign", "--display", "--verbose=4", str(app))
    if "TeamIdentifier=" + team not in details.splitlines():
        raise ValueError("The signed archive is from a different team or lacks a team signature")
    print("Verified archive signature and selected team.")


def verify_export(package, build):
    """Inspect the exported phone package without extracting its contents."""
    try:
        with zipfile.ZipFile(package) as ipa:
            names = ipa.namelist()
            roots = [n for n in names if re.fullmatch(r"Payload/[^/]+[.]app/Info[.]plist", n)]
            if len(roots) != 1:
                raise ValueError("Expected one iPhone application")
            metadata = ipa.getinfo(roots[0])
            if metadata.file_size > 2 * 1024 * 1024:
                raise ValueError("Unexpectedly large Info.plist")
            info = plistlib.loads(ipa.read(metadata))
            if not isinstance(info, dict):
                raise ValueError("Malformed application metadata")
            check_release.validate(info, build)
            root = roots[0].rsplit("/", 1)[0]
            executable = info.get("CFBundleExecutable")
            if executable != "Orysa":
                raise ValueError("Unexpected executable")
            for part in (executable, "Assets.car", "_CodeSignature/CodeResources"):
                name = root + "/" + part
                if names.count(name) != 1 or not ipa.getinfo(name).file_size:
                    raise ValueError("Missing or ambiguous IPA component: " + part)
            if ipa.testzip() is not None:
                raise ValueError("Damaged IPA member")
    except (zipfile.BadZipFile, plistlib.InvalidFileException, TypeError, AttributeError) as exc:
        raise ValueError("Invalid iPhone export") from exc


def output_folder(build):
    folder = ROOT / "build"
    folder.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="testflight-" + build + "-", dir=folder))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "archive", "export", "upload"),
                        nargs="?", default="check")
    parser.add_argument("--archive", type=Path, help="Existing signed Orysa.xcarchive")
    args = parser.parse_args(argv)
    check_source()
    if args.action == "check" and not args.archive:
        return
    if args.action in ("export", "upload") and not args.archive:
        parser.error("--archive is required to distribute an existing archive")
    if args.action == "archive" and args.archive:
        parser.error("archive creates a new archive. Omit --archive")
    team, build = credentials()
    if sys.platform != "darwin":
        raise ValueError("This operation requires macOS with Xcode")
    if args.action == "archive":
        run("bash", "build.sh")
        archive = output_folder(build) / "Orysa.xcarchive"
        run("xcodebuild", "-quiet", "-project", "Orysa.xcodeproj", "-scheme", "Orysa",
            "-configuration", "Release", "-destination", "generic/platform=iOS",
            "-archivePath", str(archive), "-allowProvisioningUpdates",
            "DEVELOPMENT_TEAM=" + team, "CURRENT_PROJECT_VERSION=" + build,
            "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "archive")
    else:
        archive = args.archive.resolve(strict=True)
    check_archive(archive, team, build)
    if args.action in ("archive", "check"):
        print("Archive:", archive)
        return
    folder = output_folder(build)
    options = folder / "ExportOptions.plist"
    options.write_bytes(plistlib.dumps(export_options(args.action, team)))
    run("xcodebuild", "-exportArchive", "-archivePath", str(archive),
        "-exportOptionsPlist", str(options), "-exportPath", str(folder / "export"),
        "-allowProvisioningUpdates")
    if args.action == "export":
        packages = list((folder / "export").glob("*.ipa"))
        if len(packages) != 1 or not packages[0].stat().st_size:
            raise ValueError("Export did not produce one non-empty IPA")
        verify_export(packages[0], build)
        print("Exported locally:", packages[0])
    else:
        print("Xcode upload finished. Confirm processing in App Store Connect before enabling testers.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"{exc.cmd[0]} failed with status {exc.returncode}. Check local Xcode diagnostics.")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
