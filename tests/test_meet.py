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
        quiet = ada.request("GET", "/meet")[2]
        self.assertNotIn('class="meet-pair" data-user="meet_bo"', quiet)
        back = bo.post_json("/meet", {"choice": "like", "username": "meet_ada"})
        self.assertTrue(json.loads(back[2])["match"])
        self.assertEqual(json.loads(back[2])["username"], "meet_ada")
        paired = ada.request("GET", "/meet")[2]
        self.assertIn('class="meet-pair" data-user="meet_bo"', paired)
        self.assertNotIn('class="meet-card" data-user="meet_bo"', paired)
        with sqlite3.connect(self.db_path) as conn:
            stored = conn.execute(
                "SELECT user_low, user_high, ended_at FROM meet_pairs"
                " WHERE user_low IN (SELECT id FROM users WHERE username IN ('meet_ada', 'meet_bo'))"
                " AND user_high IN (SELECT id FROM users WHERE username IN ('meet_ada', 'meet_bo'))").fetchall()
            self.assertEqual(len(stored), 1)
            self.assertLess(stored[0][0], stored[0][1])
            self.assertIsNone(stored[0][2])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0], 0)
        self.assertNotIn("meet_bo", ada.request("GET", "/messages")[2])
        sent = ada.post_json("/messages/meet_bo", {"body": "Привіт"})
        self.assertEqual(sent[0], 201, sent[2])
        self.assertIn("meet_bo", ada.request("GET", "/messages")[2])

        removed = ada.post_json("/meet", {"choice": "unmatch", "username": "meet_bo"})
        self.assertTrue(json.loads(removed[2])["removed"])
        after_remove = ada.request("GET", "/meet")[2]
        self.assertNotIn('class="meet-pair" data-user="meet_bo"', after_remove)
        self.assertNotIn('class="meet-card" data-user="meet_bo"', after_remove)
        self.assertNotIn('class="meet-pair" data-user="meet_ada"', bo.request("GET", "/meet")[2])
        with sqlite3.connect(self.db_path) as conn:
            ended = conn.execute(
                "SELECT ended_at, ended_by FROM meet_pairs"
                " WHERE user_low IN (SELECT id FROM users WHERE username IN ('meet_ada', 'meet_bo'))"
                " AND user_high IN (SELECT id FROM users WHERE username IN ('meet_ada', 'meet_bo'))").fetchone()
            ada_id = conn.execute(
                "SELECT id FROM users WHERE username = 'meet_ada'").fetchone()[0]
            self.assertIsNotNone(ended[0])
            self.assertEqual(ended[1], ada_id)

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

    def test_same_city_outranks_a_photo(self):
        score, reasons = social_app.meet_compatibility(
            "Київ", {"top": "hoodie"}, "Київ", {"top": "hoodie"},
            {"follows": 2, "tags": 1, "groups": 0, "linked": True})
        self.assertEqual(score, 40 + 20 + 8 + 6 + 8)
        self.assertEqual(reasons[0], "те саме місто")
        self.assertIn("схожий образ", reasons)
        empty, no_reasons = social_app.meet_compatibility("", {}, "", {}, {})
        self.assertEqual((empty, no_reasons), (0, []))
        self.assertEqual(social_app.meet_compatibility("Київ", {}, "київ", {}, {})[0], 40)

        photo = self.register("fit_photo")
        local = self.register("fit_local")
        viewer = self.register("fit_view")
        for client in (photo, local, viewer):
            self.opt_in(client)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET city = 'Львів' WHERE username = 'fit_view'")
            conn.execute("UPDATE users SET city = 'Львів' WHERE username = 'fit_local'")
            conn.execute("UPDATE users SET city = 'Одеса' WHERE username = 'fit_photo'")
            uid = conn.execute("SELECT id FROM users WHERE username = 'fit_photo'").fetchone()[0]
            conn.execute(
                "INSERT INTO profile_photos (user_id, revision, photo) VALUES (?, ?, ?)",
                (uid, "ef" * 16, b"\xff\xd8\xff\xd9"))
        body = viewer.request("GET", "/meet")[2]
        self.assertLess(body.index("fit_local"), body.index("fit_photo"))
        self.assertIn("те саме місто", body)
        self.assertIn("Сумісність 40", body)
        self.assertIn("Фото на бал не впливає", body)

    def test_block_ends_the_pair_and_unblock_does_not_restore_it(self):
        ada = self.register("pair_ada")
        bo = self.register("pair_bo")
        self.opt_in(ada)
        self.opt_in(bo)
        ada.post_json("/meet", {"choice": "like", "username": "pair_bo"})
        matched = bo.post_json("/meet", {"choice": "like", "username": "pair_ada"})
        self.assertTrue(json.loads(matched[2])["match"])
        blocked = ada.request(
            "POST", "/users/pair_bo/block", data={"csrf_token": ada.csrf()})
        self.assertIn(blocked[0], (200, 303), blocked[2])
        self.assertNotIn('class="meet-pair" data-user="pair_bo"',
                         ada.request("GET", "/meet")[2])
        with sqlite3.connect(self.db_path) as conn:
            ids = [row[0] for row in conn.execute(
                "SELECT id FROM users WHERE username IN ('pair_ada', 'pair_bo')")]
            low, high = sorted(ids)
            ended = conn.execute(
                "SELECT ended_at FROM meet_pairs WHERE user_low = ? AND user_high = ?",
                (low, high)).fetchone()
            self.assertIsNotNone(ended[0])
        opened = ada.request(
            "POST", "/users/pair_bo/block", data={"csrf_token": ada.csrf()})
        self.assertIn(opened[0], (200, 303), opened[2])
        page = ada.request("GET", "/meet")[2]
        self.assertNotIn('class="meet-pair" data-user="pair_bo"', page)
        self.assertNotIn('class="meet-card" data-user="pair_bo"', page)


if __name__ == "__main__":
    unittest.main()
