"""Масштаб: /ready для балансувальника, graceful shutdown у коді."""
import json
import os
import sys
import tempfile
import threading
import unittest
import http.client
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app  # noqa: E402


class ReadyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db = str(Path(self.tmp.name) / "t.db")
        self.server = social_app.make_server("127.0.0.1", 0, db)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", path)
        r = conn.getresponse()
        body = r.read().decode()
        conn.close()
        return r.status, body

    def test_ready_ok(self):
        status, body = self.get("/ready")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertTrue(data["ok"])
        self.assertEqual(data["checks"],
                         {"db": "ok", "uploads": "ok", "disk": "ok"})

    def test_health_still_liveness(self):
        status, body = self.get("/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_graceful_sigterm_wired(self):
        src = Path(social_app.__file__).read_text()
        self.assertIn("signal.SIGTERM", src)
        self.assertIn("server.shutdown", src)


if __name__ == "__main__":
    unittest.main()
