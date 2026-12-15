import json, os, sqlite3, sys, tempfile, threading, unittest
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app
from test_app import Client

class Sec4Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "t.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        for b in cls.server.rate_limits:
            cls.server.rate_limits[b] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()
    def register(self, name, dob="1990-01-01"):
        c = Client(self.port)
        s, _, b = c.request("POST", "/register", data={
            "username": name, "display_name": name,
            "password": "password123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(s, 303, b)
        return c
    def test_live_city_oembed_age_gates(self):
        adult = self.register("sec4adult")
        minor = self.register("sec4minor", "2011-06-01")
        s, _, b = adult.post_json("/live/start", {"title": "Дорослий ефір"})
        self.assertEqual(s, 201, b)
        s, _, b = minor.request("GET", "/live")
        self.assertNotIn("Дорослий ефір", b)
        s, _, _ = minor.request("GET", "/live/sec4adult")
        self.assertEqual(s, 404)
        s, _, _ = adult.post_json("/live/signal", {
            "kind": "offer", "to": "sec4minor", "payload": {"sdp": "x"}})
        self.assertEqual(s, 403)
        # oEmbed: close-friends допис аноніму не віддається.
        conn = sqlite3.connect(self.db)
        uid = conn.execute("SELECT id FROM users WHERE username='sec4adult'").fetchone()[0]
        cur = conn.execute(
            "INSERT INTO posts (author_id, body, audience, status, created_at)"
            " VALUES (?, 'секрет близьких', 'close', 'published', ?)",
            (uid, social_app.now_iso()))
        post_id = cur.lastrowid
        conn.execute(
            "INSERT INTO city_events (organizer_id, city, title, place,"
            " starts_at, status, created_at) VALUES (?, 'Київ',"
            " 'Доросла зустріч', 'Майдан', '2099-01-01T10:00:00+00:00',"
            " 'open', ?)", (uid, social_app.now_iso()))
        conn.commit(); conn.close()
        anon = Client(self.port)
        s, _, _ = anon.request("GET", f"/oembed?url=/posts/{post_id}")
        self.assertEqual(s, 404)
        s, _, b = minor.request("GET", "/city?city=%D0%9A%D0%B8%D1%97%D0%B2")
        self.assertNotIn("Доросла зустріч", b)
if __name__ == "__main__":
    unittest.main()
