"""Колаборації авторів: згода, взаємні підписники, профілі, безпека."""
import json, os, sqlite3, sys, tempfile, threading, unittest
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app
from test_app import Client

def register(client, username, dob="2000-01-01"):
    status, _, body = client.request("POST", "/register", data={
        "username": username, "display_name": username.title(),
        "password": "secret123", "date_of_birth": dob,
        "rules_accepted": "1"})
    assert status == 303, body

class CollabTest(unittest.TestCase):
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

    def test_collab_flow_and_safety(self):
        author, co, stranger = Client(self.port), Client(self.port), Client(self.port)
        register(author, "collab_author"); register(co, "collab_co")
        register(stranger, "collab_stranger")
        status, _, body = author.post_json("/posts", {"body": "Спільний образ"})
        self.assertIn(status, (200, 201, 303), body)
        with sqlite3.connect(self.db_path) as conn:
            post_id = conn.execute("SELECT id FROM posts WHERE body='Спільний образ'").fetchone()[0]
        # Не взаємний — не можна.
        status, _, _ = author.post_json(f"/posts/{post_id}/collab/invite", {"username": "collab_co"})
        self.assertEqual(status, 400)
        author.post_json("/users/collab_co/follow", {})
        co.post_json("/users/collab_author/follow", {})
        # Чужий не запрошує.
        status, _, _ = stranger.post_json(f"/posts/{post_id}/collab/invite", {"username": "collab_co"})
        self.assertEqual(status, 404)
        status, _, body = author.post_json(f"/posts/{post_id}/collab/invite", {"username": "collab_co"})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["status"], "invited")
        # До згоди у профілі співавтора допису немає, запрошення видно йому.
        _, _, body = co.request("GET", "/profile/collab_co")
        self.assertNotIn("Спільний образ", body)
        _, _, body = co.request("GET", "/")
        self.assertIn("collab-accept", body)
        _, _, body = co.request("GET", "/notifications")
        self.assertIn("співавторства", body)
        # Чужий не приймає чуже запрошення.
        status, _, _ = stranger.post_json(f"/posts/{post_id}/collab/accept", {})
        self.assertEqual(status, 404)
        status, _, body = co.post_json(f"/posts/{post_id}/collab/accept", {})
        self.assertEqual(json.loads(body)["status"], "accepted")
        _, _, body = stranger.request("GET", "/profile/collab_co")
        self.assertIn("Спільний образ", body)
        self.assertIn("Співавтори", body)
        # Вихід прибирає з профілю.
        status, _, _ = co.post_json(f"/posts/{post_id}/collab/leave", {})
        self.assertEqual(status, 200)
        _, _, body = stranger.request("GET", "/profile/collab_co")
        self.assertNotIn("Спільний образ", body)
        # Повторне запрошення й відхилення.
        author.post_json(f"/posts/{post_id}/collab/invite", {"username": "collab_co"})
        status, _, body = co.post_json(f"/posts/{post_id}/collab/decline", {})
        self.assertEqual(json.loads(body)["status"], "declined")
        with sqlite3.connect(self.db_path) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM post_collaborators").fetchone()[0], 0)
        # API: прийнятий співавтор видимий, запрошений — ні.
        author.post_json(f"/posts/{post_id}/collab/invite", {"username": "collab_co"})
        _, _, body = stranger.request("GET", f"/api/v1/posts/{post_id}")
        self.assertEqual(json.loads(body)["data"]["collaborators"], [])
        co.post_json(f"/posts/{post_id}/collab/accept", {})
        _, _, body = stranger.request("GET", f"/api/v1/posts/{post_id}")
        collabs = json.loads(body)["data"]["collaborators"]
        self.assertEqual([c["username"] for c in collabs], ["collab_co"])
        # Дорослий + неповнолітній співавторами не стають.
        teen = Client(self.port)
        register(teen, "collab_teen", dob="2012-01-01")
        author.post_json("/users/collab_teen/follow", {})
        teen.post_json("/users/collab_author/follow", {})
        status, _, _ = author.post_json(
            f"/posts/{post_id}/collab/invite", {"username": "collab_teen"})
        self.assertEqual(status, 400)

if __name__ == "__main__":
    unittest.main()
