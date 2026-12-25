"""Міста: власне місто, події лише 18+, RSVP, блокування організатора."""

import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class CityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_city_events_adult_only(self):
        adult = self.register("city_adult")
        teen_dob = (datetime.now(timezone.utc)
                    - timedelta(days=365 * 15)).strftime("%Y-%m-%d")
        teen = self.register("city_teen", teen_dob)
        future = (datetime.now(timezone.utc)
                  + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")

        for client in (adult, teen):
            status, _, body = client.request(
                "POST", "/settings/city",
                data={"csrf_token": client.csrf(), "city": "Київ"})
            self.assertEqual(status, 303, body)

        # Неповнолітній не створює офлайн-події.
        status, _, _ = teen.request(
            "POST", "/city/events",
            data={"csrf_token": teen.csrf(), "city": "Київ",
                  "title": "Зустріч", "place": "Парк",
                  "starts_at": future})
        self.assertEqual(status, 403)

        status, _, body = adult.request(
            "POST", "/city/events",
            data={"csrf_token": adult.csrf(), "city": "Київ",
                  "title": "Фотопрогулянка", "place": "Маріїнський парк",
                  "starts_at": future, "description": "Образи й фото"})
        self.assertEqual(status, 303, body)

        status, _, body = adult.request("GET", "/city")
        self.assertEqual(status, 200)
        self.assertIn("Фотопрогулянка", body)
        self.assertIn("Маріїнський парк", body)

        # RSVP дорослого гостя й заборона неповнолітньому.
        guest = self.register("city_guest")
        status, _, body = guest.request(
            "POST", "/settings/city",
            data={"csrf_token": guest.csrf(), "city": "Київ"})
        self.assertEqual(status, 303, body)
        import re
        _, _, body = guest.request("GET", "/city")
        event_id = re.search(r"/city/events/(\d+)/rsvp", body).group(1)
        status, _, _ = guest.request(
            "POST", f"/city/events/{event_id}/rsvp",
            data={"csrf_token": guest.csrf()})
        self.assertEqual(status, 303)
        _, _, body = guest.request("GET", "/city")
        self.assertIn("йдуть: 1", body)
        self.assertIn("Не йду", body)

        status, _, _ = teen.request(
            "POST", f"/city/events/{event_id}/rsvp",
            data={"csrf_token": teen.csrf()})
        self.assertEqual(status, 403)
        # Неповнолітній не бачить список людей міста.
        _, _, body = teen.request("GET", "/city")
        self.assertNotIn("Люди міста", body)

    def test_blocked_posts_do_not_crowd_the_city(self):
        import sqlite3
        host = self.register("city_host")
        noise = self.register("city_noise")
        for client in (host, noise):
            status, _, _ = client.request(
                "POST", "/settings/city",
                data={"csrf_token": client.csrf(), "city": "Чернігів"})
            self.assertEqual(status, 303)
        host.post_json("/posts", {"body": "Видимий допис Чернігова"})
        status, _, _ = host.request(
            "POST", "/users/city_noise/block",
            data={"csrf_token": host.csrf()})
        self.assertIn(status, (200, 303))
        conn = sqlite3.connect(str(Path(self.tmp.name) / "test.db"))
        noise_id = conn.execute(
            "SELECT id FROM users WHERE username = 'city_noise'").fetchone()[0]
        stamp = "2026-12-25T00:00:00+00:00"
        for index in range(30):
            conn.execute(
                "INSERT INTO posts (author_id, body, created_at) VALUES (?, ?, ?)",
                (noise_id, f"Шум міста {index}", stamp))
        conn.execute(
            "INSERT INTO groups (slug, name, owner_id, city, created_at)"
            " VALUES ('noise-group', 'Шумна спільнота', ?, 'Чернігів', ?)",
            (noise_id, stamp))
        conn.commit()
        conn.close()
        status, _, body = host.request("GET", "/city")
        self.assertEqual(status, 200, body)
        self.assertIn("Видимий допис Чернігова", body)
        self.assertNotIn("Шум міста", body)
        self.assertNotIn("Шумна спільнота", body)
