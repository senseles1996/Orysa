import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import monitor  # noqa: E402


class MonitorTest(unittest.TestCase):
    def run_check(self, ready):
        def fake(base, path):
            if path == "/health":
                return 200, {"ok": True}, 10, ""
            return ready
        with mock.patch.object(monitor, "fetch", fake):
            return monitor.check("http://x")

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_healthy(self):
        self.assertEqual(self.run_check(
            (200, {"ok": True, "checks": {"disk": "ok"}, "disk_free_mb": 900}, 5, "")), [])

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_warn_before_uploads_are_blocked(self):
        def check(free):
            return self.run_check((200, {"ok": True, "checks": {"disk": "ok"},
                                        "disk_free_mb": free}, 5, ""))
        self.assertFalse(check(384))
        self.assertIn("383 МБ", check(383)[0])
        os.environ.update(DISK_MIN_FREE_MB="1024", MONITOR_DISK_WARN_MB="200")
        self.assertIn("1152 МБ", check(1100)[0])
        self.assertFalse(check(1152))
        os.environ["MONITOR_DISK_WARN_MB"] = "1600"
        self.assertTrue(check(1580))
        os.environ.update(DISK_MIN_FREE_MB="invalid", MONITOR_DISK_WARN_MB="")
        self.assertTrue(check(300))

    def test_diagnostics_do_not_echo_untrusted_telemetry(self):
        for checks, free in ((None, 418), ({"disk": "ok"}, None), ({"disk": "ok"}, True),
                             ({"disk": "ok"}, "123\n::error::injected")):
            result = self.run_check((200, {"ok": True, "checks": checks,
                                           "disk_free_mb": free}, 1, ""))
            self.assertTrue(result)
            self.assertNotIn("injected", result[0])

    def test_server_low_status_takes_priority(self):
        self.assertIn("брак місця", monitor.storage_problem(
            {"disk_free_mb": 4000, "checks": {"disk": "low"}}))

    def test_low_disk_and_down(self):
        self.assertTrue(self.run_check(
            (200, {"ok": True, "checks": {"disk": "low"}, "disk_free_mb": 50}, 5, "")))
        self.assertTrue(self.run_check((503, {"ok": False}, 5, "")))
        self.assertTrue(self.run_check((None, None, 0, "refused")))


if __name__ == "__main__":
    unittest.main()
