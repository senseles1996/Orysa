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

    def test_healthy(self):
        self.assertEqual(self.run_check(
            (200, {"ok": True, "checks": {"disk": "ok"}, "disk_free_mb": 900}, 5, "")), [])

    def test_low_disk_and_down(self):
        self.assertTrue(self.run_check(
            (200, {"ok": True, "checks": {"disk": "low"}, "disk_free_mb": 50}, 5, "")))
        self.assertTrue(self.run_check((503, {"ok": False}, 5, "")))
        self.assertTrue(self.run_check((None, None, 0, "refused")))


if __name__ == "__main__":
    unittest.main()
