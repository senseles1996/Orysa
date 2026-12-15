"""Відео образу: кнопка, запис на пристрої, публікація WebM-допису."""
import os, sqlite3, sys, tempfile, threading, unittest
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app
from test_app import Client

ROOT = Path(__file__).resolve().parent.parent

class LookVideoTest(unittest.TestCase):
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

    def test_look_video_markers_and_publish(self):
        js = (ROOT / "static" / "app.js").read_text()
        for marker in ("captureStream", "MediaRecorder", "look-video-publish",
                       "editorViewer.spin", "Мій образ"):
            self.assertIn(marker, js)
        entry = (ROOT / "tools" / "avatar3d-entry.js").read_text()
        self.assertIn("function spin(", entry)
        self.assertIn("Math.PI * 2 * ease", entry)

        user = Client(self.port)
        status, _, body = user.request("POST", "/register", data={
            "username": "look_video_user", "display_name": "Відео",
            "password": "secret123", "date_of_birth": "2000-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = user.request("GET", "/avatar")
        self.assertIn('data-testid="look-video"', body)
        self.assertIn('data-testid="look-video-publish"', body)
        # Мінімальний WebM за сигнатурою, як пише MediaRecorder.
        webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 20 + b"webm" + b"\x00" * 64
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "Мій образ ✨ #образ",
                              "image_alt": "Відео образу"},
            file_field="image", filename="orysa-look.webm",
            file_bytes=webm, file_type="video/webm")
        self.assertIn(status, (200, 201, 303), body)
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT media_kind, image_name FROM posts"
                " WHERE body LIKE 'Мій образ%'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "video")
        self.assertTrue(row[1].endswith(".webm"))

if __name__ == "__main__":
    unittest.main()
