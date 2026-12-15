"""Експорт відео зі студії: на пристрої, без водяного знака."""
import os, sys, tempfile, threading, unittest
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app
from test_app import Client
ROOT = Path(__file__).resolve().parent.parent

class StudioExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for b in cls.server.rate_limits:
            cls.server.rate_limits[b] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()

    def test_export_button_and_script(self):
        js = (ROOT / "static" / "studio-export.js").read_text()
        for marker in ("captureStream", "MediaRecorder", "orysa-export",
                       "без водяного знака", "data-trim-start"):
            self.assertIn(marker, js + (ROOT / "app.py").read_text())
        user = Client(self.port)
        status, _, body = user.request("POST", "/register", data={
            "username": "export_user", "display_name": "Експорт",
            "password": "secret123", "date_of_birth": "2000-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 20 + b"webm" + b"\x00" * 64
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "Відео для експорту"},
            file_field="image", filename="clip.webm",
            file_bytes=webm, file_type="video/webm")
        self.assertIn(status, (200, 201, 303), body)
        status, _, body = user.request("GET", "/studio")
        self.assertIn('data-testid="studio-export"', body)
        self.assertIn("studio-export.js", body)
        self.assertIn("без водяного знака", body)

if __name__ == "__main__":
    unittest.main()
