"""Знайомства за виглядом: лише 18+, лише згода, свайп і взаємність."""
import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

import app as social_app
from tests.test_app import Client


class MeetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "meet.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, name, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "temporary123",
            "date_of_birth": dob, "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def opt_in(self, client):
        status, _, body = client.request("POST", "/meet", data={
            "choice": "open", "csrf_token": client.csrf()})
        self.assertEqual(status, 303, body)

    def test_adults_opt_in_swipe_and_match(self):
        ada = self.register("meet_ada")
        bo = self.register("meet_bo")
        teen = self.register("meet_teen", "2012-01-01")
        self.assertNotIn('href="/meet"', teen.request("GET", "/people")[2])
        self.assertIn('href="/meet"', ada.request("GET", "/people")[2])
        status, _, body = teen.request("GET", "/meet")
        self.assertEqual(status, 200)
        self.assertIn("18", body)
        self.assertNotIn("Показувати мене", body)
        status, _, body = teen.post_json("/meet", {"choice": "open"})
        self.assertEqual(status, 403, body)

        self.opt_in(ada)
        self.assertNotIn("meet_bo", ada.request("GET", "/meet")[2])
        self.opt_in(bo)
        page = ada.request("GET", "/meet")[2]
        self.assertIn("meet_bo", page)
        self.assertIn('class="meet-card"', page)
        self.assertIn("/static/meet.js", page)

        liked = ada.post_json("/meet", {"choice": "like", "username": "meet_bo"})
        self.assertEqual(liked[0], 200, liked[2])
        self.assertFalse(json.loads(liked[2])["match"])
        back = bo.post_json("/meet", {"choice": "like", "username": "meet_ada"})
        self.assertTrue(json.loads(back[2])["match"])
        self.assertEqual(json.loads(back[2])["username"], "meet_ada")
        self.assertNotIn("meet_bo", ada.request("GET", "/meet")[2])

        undone = ada.post_json("/meet", {"choice": "undo"})
        self.assertTrue(json.loads(undone[2])["undone"])
        self.assertIn("meet_bo", ada.request("GET", "/meet")[2])

        cy = self.register("meet_cy")
        self.opt_in(cy)
        self.assertIn("meet_cy", bo.request("GET", "/meet")[2])
        blocked = bo.request("POST", "/users/meet_cy/block", data={"csrf_token": bo.csrf()})
        self.assertIn(blocked[0], (200, 303), blocked[2])
        self.assertNotIn("meet_cy", bo.request("GET", "/meet")[2])

    def test_photo_is_preferred(self):
        photo = self.register("meet_photo")
        plain = self.register("meet_plain")
        viewer = self.register("meet_view")
        for client in (photo, plain, viewer):
            self.opt_in(client)
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'meet_photo'").fetchone()[0]
            conn.execute(
                "INSERT INTO profile_photos (user_id, revision, photo) VALUES (?, ?, ?)",
                (uid, "cd" * 16, b"\xff\xd8\xff\xd9"))
        body = viewer.request("GET", "/meet")[2]
        self.assertLess(body.index("meet_photo"), body.index("meet_plain"))


if __name__ == "__main__":
    unittest.main()
