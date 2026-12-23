"""No native SDK, device or server is required for these guardrail tests."""
import json
import plistlib
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from scripts.native_qa import run
from scripts.native_qa.stage import BUNDLE, HERE, stage


class NativeQA(unittest.TestCase):
    def test_simulator_sdk_uses_only_staged_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = stage(run.ROOT, Path(tmp), "ios")
            info = runpy.run_path(str(project.parent / "prepare.py"))["ios_info"]()
            (project / "Orysa/Info.plist").write_bytes(plistlib.dumps(info))
            with patch.object(run, "command", return_value=b"/SDK") as command, \
                    patch("platform.machine", return_value="x86_64"):
                bundle = run.swift_simulator_build(project)
            plist = plistlib.loads((bundle / "Info.plist").read_bytes())
            self.assertEqual(plist["CFBundleIdentifier"], BUNDLE)
            self.assertEqual(plist["OrysaHost"], "127.0.0.1")
            args = command.call_args.args
            self.assertIn("x86_64-apple-ios16.0-simulator", args)
            self.assertIn(project / "Orysa/NativeQA.swift", args)

    def test_require_window_focus_not_just_resumed_activity(self):
        resumed = b"mResumedActivity=app.orysa.mobile.qa/app.orysa.mobile.MainActivity\n"
        self.assertFalse(run.focused(resumed + b"mCurrentFocus=Window{3c3 u0 Application Not Responding: Pixel Launcher}"))
        self.assertFalse(run.focused(resumed + b"mCurrentFocus=null"))
        self.assertFalse(run.focused(b"mCurrentFocus=Window{17 u0 app.orysa.mobile/.MainActivity}"))
        self.assertTrue(run.focused(resumed + b"  mCurrentFocus=Window{17 u0 app.orysa.mobile.qa/app.orysa.mobile.MainActivity}"))

    def test_loopback_only(self):
        url = "http://127.0.0.1:43123"
        path = "/qa-start/" + "ab_-" * 9
        def parsed(base=url, route=path):
            return run.validate(dict(base_url=base, entry_path=route))
        self.assertEqual(parsed(), ("43123", (url + path).encode()))
        for base in [url.replace("127.0.0.1", "localhost"), url + "@example.org",
                     "http://127.0.0.1:1023", "http://127.0.0.1:65536", url + "/"]:
            with self.assertRaises(ValueError):
                parsed(base)
        for route in ["//example.org", path + "?q=1", path + "/../", path + "\n", "/play"]:
            with self.assertRaises(ValueError):
                parsed(route=route)

    def test_never_target_a_phone(self):
        devices = "List of devices attached\nphysical123\tdevice\nemulator-5554\tdevice\n"
        self.assertEqual(run.emulator(devices, None), "emulator-5554")
        with self.assertRaises(RuntimeError):
            run.emulator(devices, "physical123")
        with self.assertRaises(RuntimeError):
            run.emulator(devices + "emulator-5556\tdevice\n", None)
        with self.assertRaises(RuntimeError):
            run.emulator("emulator-5554\toffline\n", None)
        with patch.object(run, "command", return_value=b"emulator-5554\toffline\n"):
            self.assertFalse(run.connected("emulator-5554"))
        with patch.object(run, "command", return_value=devices.encode()):
            self.assertTrue(run.connected("emulator-5554"))
        model = "com.apple.CoreSimulator.SimDeviceType.iPhone-15"
        runtime = "com.apple.CoreSimulator.SimRuntime.iOS-18-3"
        self.assertEqual(run.simulator({runtime: [dict(isAvailable=True, deviceTypeIdentifier=model)]}),
                         (model, runtime))
        latest = "com.apple.CoreSimulator.SimRuntime.iOS-26-1"
        phone = dict(isAvailable=True, deviceTypeIdentifier=model)
        self.assertEqual(run.simulator({runtime: [phone], latest: [phone]}), (model, runtime))
        self.assertEqual(run.simulator({latest: [phone]}), (model, latest))

    def test_marker_must_prove_completion(self):
        with tempfile.TemporaryDirectory() as tmp, patch("time.sleep"):
            root = Path(tmp)
            progress = iter(["start", "open:sky", "fail:sky:render"])
            with self.assertRaisesRegex(RuntimeError, "sky:render"):
                run.monitor(progress.__next__, self.fail, root)
            self.assertFalse(json.loads((root / "report.json").read_text())["passed"])
            with self.assertRaises(TimeoutError):
                run.monitor(self.fail, self.fail, root, seconds=0)
            with self.assertRaises(RuntimeError):
                run.monitor(lambda: "ok:16", lambda: b"", root)
            run.monitor(lambda: "ok:16", lambda: b"\x89PNG\r\n\x1a\n", root)
            self.assertTrue(json.loads((root / "report.json").read_text())["passed"])

    def test_debug_copy_only(self):
        root = run.ROOT
        original = (root / "mobile/prepare.py").read_bytes()
        for target in ["android", "ios"]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                project = stage(root, Path(tmp), target)
                prepare = runpy.run_path(str(project.parent / "prepare.py"))
                self.assertEqual(prepare["HOST"], "127.0.0.1")
                if target == "android":
                    prepare["android"]()
                    res = project / "src/main/res"
                    self.assertEqual(ET.parse(res / "xml/qa_network.xml").find(".//domain").text, "127.0.0.1")
                    self.assertIn(BUNDLE, (project / "build.gradle").read_text())
                    self.assertNotIn("railway.app", (res / "values/launch.xml").read_text())
                else:
                    info = prepare["ios_info"]()
                    self.assertEqual(set(info["NSAppTransportSecurity"]["NSExceptionDomains"]), {"127.0.0.1"})
                    self.assertIn(BUNDLE, (project / "project.yml").read_text())
                native, = project.rglob("NativeQA.*")
                self.assertIn(json.dumps((HERE / "probe.js").read_text(), ensure_ascii=False), native.read_text())
                self.assertNotIn("/qa-start/", native.read_text())
        self.assertEqual(original, (root / "mobile/prepare.py").read_bytes())
