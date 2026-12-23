"""Run only on a disposable local Android emulator or a new iOS Simulator."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

if __package__:
    from .stage import BUNDLE, stage
else:
    from stage import BUNDLE, stage

ROOT = Path(__file__).resolve().parents[2]


def command(*args, cwd=None, timeout=35, check=True, data=None, build=False):
    result = subprocess.run(args, cwd=cwd, timeout=timeout, check=check, input=data,
                            stdout=None if build else subprocess.PIPE,
                            stderr=None if check else subprocess.DEVNULL)
    return result.stdout


def validate(info):
    base, path = info.get("base_url", ""), info.get("entry_path", "")
    match = re.fullmatch(r"http://127\.0\.0\.1:([1-9][0-9]{3,4})", base)
    if (not match or not 1024 <= int(match[1]) <= 65535 or
            not re.fullmatch(r"/qa-start/[A-Za-z0-9_-]{16,256}", path)):
        raise ValueError("Expected a one-time loopback QA entry")
    return match[1], (base + path).encode("ascii")


@contextmanager
def server(tmp):
    info = tmp / "qa.json"
    with subprocess.Popen([sys.executable, "scripts/qa_server.py", "--port", "0",
                           "--native-info", info], cwd=ROOT,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as child:
        try:
            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                if child.poll() is not None:
                    raise RuntimeError("QA server exited before startup. Check dependencies and decoded assets")
                if info.is_file():
                    try:
                        endpoint = validate(json.loads(info.read_bytes()))
                    except json.JSONDecodeError:  # The writer may still be flushing.
                        pass
                    else:
                        info.unlink()
                        print("Loopback QA server ready on port", endpoint[0], flush=True)
                        yield endpoint
                        return
                time.sleep(.2)
            raise TimeoutError("QA server startup")
        finally:
            child.terminate()
            try:
                child.wait(8)
            except subprocess.TimeoutExpired:
                child.kill()


def monitor(read, screenshot, output, seconds=300):
    start = time.monotonic()
    progress = []
    try:
        while time.monotonic() - start < seconds:
            label = read().strip()
            if label and (not progress or progress[-1] != label):
                if not re.fullmatch(r"(?:start|open:[a-z]+|ok:16|fail:[a-z]+:[a-z]+)", label):
                    raise RuntimeError("Unexpected native QA marker")
                progress.append(label)
                print(label, flush=True)
                if label == "ok:16":
                    image = screenshot()
                    if not image.startswith(b"\x89PNG\r\n\x1a\n"):
                        raise RuntimeError("Simulator screenshot missing or invalid")
                    (output / "academy.png").write_bytes(image)
                    return
                if label.startswith("fail:"):
                    raise RuntimeError("Native QA failed at " + label)
            time.sleep(.4)
        raise TimeoutError("Native QA timed out after " + (progress[-1] if progress else "app launch"))
    finally:
        report = {"observed": progress, "seconds": round(time.monotonic() - start, 1),
                  "passed": (output / "academy.png").is_file() and progress[-1:] == ["ok:16"]}
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")


def emulator(devices, serial):
    choices = re.findall(r"^(emulator-[0-9]+)\s+device\s*$", devices, re.MULTILINE)
    if serial and serial in choices:
        return serial
    if not serial and len(choices) == 1:
        return choices[0]
    raise RuntimeError("Select one booted Android emulator with --serial emulator-NNNN")


def connected(target):
    devices = command("adb", "devices").decode()
    return bool(re.search(rf"^{re.escape(target)}\s+device\s*$", devices, re.M))


def focused(windows):
    # A launcher ANR can obscure even a resumed activity on an overloaded AVD.
    focus = re.search(rb"(?m)^\s*mCurrentFocus=Window\{([^}\n]+)\}", windows)
    return bool(focus and re.search(rb"\s" + re.escape(BUNDLE.encode()) + rb"/(?:[.\w]+)?MainActivity\s*$",
                                    focus[1]))


def cleanup(action, *args, **kwargs):
    active_error = sys.exc_info()[0] is not None
    try:
        action(*args, **kwargs)
    except subprocess.SubprocessError as error:
        if not active_error:
            raise
        print("Cleanup also failed:", type(error).__name__, flush=True)


def android(project, output, serial):
    target = emulator(command("adb", "devices").decode(), serial)

    def adb(*args, **kwargs):
        return command("adb", "-s", target, *args, **kwargs)

    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != b"1" or
            adb("shell", "getprop", "sys.boot_completed").strip() != b"1"):
        raise RuntimeError("Require a fully booted Android Emulator")
    if adb("shell", "pm", "path", BUNDLE, check=False).strip():
        raise RuntimeError("QA app already installed. Select a clean emulator")
    command("gradle", "--no-daemon", "assembleDebug", cwd=project, build=True, timeout=900)
    apk, = (project / "build/outputs/apk/debug").glob("*-debug.apk")
    with server(project.parents[1]) as (port, entry):
        socket = "tcp:" + port
        adb("reverse", "--no-rebind", socket, socket)
        try:
            adb("install", "-t", apk, timeout=120)
            try:
                # Send the ephemeral route over stdin, never in argv, logs or the APK.
                adb("shell", "-T", "run-as", BUNDLE, "tee", "native-entry", data=entry)
                adb("shell", "am", "start", "-W", "-n", BUNDLE + "/app.orysa.mobile.MainActivity")

                def read():
                    if not adb("shell", "pidof", BUNDLE, check=False).strip():
                        if not connected(target):
                            raise RuntimeError("Android emulator disconnected from adb")
                        raise RuntimeError("QA application stopped")
                    return adb("shell", "run-as", BUNDLE, "cat", "files/native-status",
                               check=False).decode()

                def capture():
                    activity = adb("shell", "dumpsys", "activity", "activities")
                    if not re.search(rb"(?i)resumedactivity[^\n]*" + re.escape(BUNDLE.encode()), activity):
                        raise RuntimeError("QA application must be in the foreground")
                    for _ in range(8):
                        if focused(adb("shell", "dumpsys", "window")):
                            png = adb("exec-out", "screencap", "-p")
                            if focused(adb("shell", "dumpsys", "window")):
                                return png
                        time.sleep(1)
                    raise RuntimeError("A system window obscured Orysa during capture")

                monitor(read, capture, output)
            finally:
                if connected(target):
                    cleanup(adb, "uninstall", BUNDLE, timeout=90)
        finally:
            if connected(target):
                cleanup(adb, "reverse", "--remove", socket)


def simulator(devices):
    candidates = []
    for runtime, group in devices.items():
        version = re.fullmatch(r"com\.apple\.CoreSimulator\.SimRuntime\.iOS-([0-9-]+)", runtime)
        if not version:
            continue
        parts = tuple(map(int, version[1].split("-")))
        for device in group:
            kind = device.get("deviceTypeIdentifier", "")
            if parts[0] >= 16 and ".iPhone-" in kind and device.get("isAvailable"):
                candidates.append((parts, kind, runtime))
    if not candidates:
        raise RuntimeError("Install an iOS 16+ runtime with at least one available iPhone simulator")
    # Prefer iOS 18 for the current product baseline. Use a recent phone in
    # that runtime when several types (including SE) ship on the runner.
    preferred = [item for item in candidates if item[0][0] == 18]
    return max(preferred or candidates, key=lambda c: (
        c[0], "iPhone-16" in c[1], "SE" not in c[1], c[1]))[1:]


def swift_simulator_build(project):
    """Build the same Swift files for a local simulator when XcodeGen isn't installed."""
    app = project / "build/Orysa.app"
    app.mkdir(parents=True)
    source = project / "Orysa"
    info = plistlib.loads((source / "Info.plist").read_bytes())
    info.update(CFBundleIdentifier=BUNDLE, CFBundleExecutable="Orysa",
                CFBundleVersion="1", CFBundleShortVersionString="0.1.0",
                MinimumOSVersion="16.0", UIDeviceFamily=[1],
                CFBundleSupportedPlatforms=["iPhoneSimulator"], DTPlatformName="iphonesimulator")
    (app / "Info.plist").write_bytes(plistlib.dumps(info))
    sdk = command("xcrun", "--sdk", "iphonesimulator", "--show-sdk-path").decode().strip()
    arch = platform.machine()
    if arch not in ("arm64", "x86_64"):
        raise RuntimeError("Unsupported simulator architecture")
    command("xcrun", "--sdk", "iphonesimulator", "swiftc", "-sdk", sdk,
            "-target", arch + "-apple-ios16.0-simulator", "-parse-as-library", "-swift-version", "5",
            "-D", "DEBUG", "-module-name", "Orysa", *sorted(source.glob("*.swift")),
            "-o", app / "Orysa", cwd=project, timeout=600, build=True)
    return app


def ios(project, output):
    def sim(*args, **kwargs):
        return command("xcrun", "simctl", *args, **kwargs)

    kind, runtime = simulator(json.loads(sim("list", "devices", "available", "-j"))["devices"])
    print("Selected", kind, runtime, flush=True)
    command(sys.executable, "../prepare.py", "ios", cwd=project, build=True)
    if shutil.which("xcodegen"):
        command("xcodegen", "generate", cwd=project, build=True)
        command("xcodebuild", "-quiet", "-project", "Orysa.xcodeproj", "-scheme", "Orysa",
                "-configuration", "Debug", "-destination", "generic/platform=iOS Simulator",
                "-derivedDataPath", "build/Derived", "CODE_SIGNING_ALLOWED=NO", "build",
                cwd=project, timeout=900, build=True)
        app = project / "build/Derived/Build/Products/Debug-iphonesimulator/Orysa.app"
    else:
        print("Building the test target with the simulator SDK directly", flush=True)
        app = swift_simulator_build(project)
    # Import the app and seed the DB before a cold simulator competes for
    # runner memory and disk. The one-time URL remains local to this process.
    with server(project.parents[1]) as (_, entry):
        exercise_ios(sim, kind, runtime, app, entry, output)


def exercise_ios(sim, kind, runtime, app, entry, output):
    device = sim("create", "Orysa QA", kind, runtime, timeout=90).decode().strip()
    try:
        print("Booting disposable simulator", flush=True)
        sim("bootstatus", device, "-b", timeout=420)
        print("Installing simulator build", flush=True)
        sim("install", device, app, timeout=360)
        home = Path(sim("get_app_container", device, BUNDLE, "data", timeout=90).decode().strip()) / "tmp"
        home.mkdir(exist_ok=True)
        marker = home / "native-status"
        (home / "native-entry").write_bytes(entry)
        sim("launch", device, BUNDLE, timeout=120)
        print("Launched installed QA app", flush=True)

        def capture():
            path = app.parent / "academy.png"
            sim("io", device, "screenshot", str(path), timeout=90)
            return path.read_bytes()

        monitor(lambda: marker.read_text() if marker.exists() else "", capture, output)
    finally:
        try:
            cleanup(sim, "shutdown", device, check=False, timeout=90)
        finally:
            cleanup(sim, "delete", device, timeout=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["check", "android", "ios"])
    parser.add_argument("--serial", help="Android emulator serial if several are connected")
    parser.add_argument("--out", type=Path, default=ROOT / "build/native-qa")
    args = parser.parse_args()
    if args.serial and args.target != "android":
        parser.error("--serial is only valid for Android")
    for target in ["android", "ios"] if args.target == "check" else [args.target]:
        with tempfile.TemporaryDirectory(prefix="orysa-native-") as tmp:
            project = stage(ROOT, Path(tmp), target)
            if args.target == "check":
                print(target, "source staging passed (no device, no network)")
                continue
            output = args.out / target
            output.mkdir(exist_ok=True, parents=True)
            for name in ("academy.png", "report.json"):
                (output / name).unlink(missing_ok=True)
            if target == "ios":
                ios(project, output)
            else:
                android(project, output, args.serial)


if __name__ == "__main__":
    main()
