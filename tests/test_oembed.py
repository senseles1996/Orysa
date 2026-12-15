import json, os, sys, tempfile, threading, unittest, http.client
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app
from test_app import Client

class OEmbedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "t.db"))
        for b in cls.server.rate_limits:
            cls.server.rate_limits[b] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()
    def test_profile_oembed_and_minor_hidden(self):
        adult = Client(self.port)
        s, _, b = adult.request("POST", "/register", data={
            "username": "oembedadult", "display_name": "Дорослий",
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(s, 303, b)
        minor = Client(self.port)
        minor.request("POST", "/register", data={
            "username": "oembedminor", "display_name": "Дитина",
            "password": "password123", "date_of_birth": "2011-01-01",
            "rules_accepted": "1"})
        anon = Client(self.port)
        s, _, b = anon.request(
            "GET", "/oembed?url=/profile/oembedadult")
        self.assertEqual(s, 200, b)
        self.assertEqual(json.loads(b)["provider_name"], "Orysa")
        s, _, _ = anon.request("GET", "/oembed?url=/profile/oembedminor")
        self.assertEqual(s, 404)
        s, _, _ = anon.request("GET", "/oembed?url=/etc/passwd")
        self.assertEqual(s, 400)
if __name__ == "__main__":
    unittest.main()
