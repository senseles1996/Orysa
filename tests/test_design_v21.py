"""Дизайн v21 (вимога власника 2026-12-14, glossy purple-neon
референс): головний екран починається з ВЕЛИКИХ людей — картки 4:5
(.hero-people угорі стрічки, постер 432×540, кнопка підписки);
профіль — кімната My World з вибором портрета власником,
імʼя/статистика — скляною плашкою (.profile-meta поверх кімнати).
Видимість людей у hero — та сама _people_visibility, що й на
/people: гість і дорослий бачать лише публічних дорослих,
заблоковані не показуються, себе у hero немає.
"""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
SRC = (ROOT / "app.py").read_text(encoding="utf-8")


def _register(client, username, dob="1990-01-01"):
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username,
              "password": "correct horse battery",
              "date_of_birth": dob, "rules_accepted": "1"})
    assert status == 303, body


class DesignV21Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_feed_starts_with_big_people(self):
        viewer = Client(self.port)
        _register(viewer, "v21_viewer")
        other = Client(self.port)
        _register(other, "v21_star")
        status, _, body = viewer.request("GET", "/")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('class="hero-people"', body)
        self.assertIn('class="hero-person"', body)
        self.assertIn("/profile/v21_star", body)
        self.assertIn('width="432" height="540"', body)
        # Hero — угорі: до історій і до першого допису стрічки.
        self.assertLess(body.index('class="hero-people"'),
                        body.index('class="card stories-row"')
                        if 'class="card stories-row"' in body
                        else len(body))
        # Себе у hero немає.
        hero = body.split('class="hero-people"', 1)[1].split(
            'class="feed-tabs"', 1)[0]
        self.assertNotIn("/profile/v21_viewer", hero)

    def test_profile_room_offers_model_without_exposing_draft(self):
        viewer = Client(self.port)
        _register(viewer, "v21_owner")
        status, _, body = viewer.request("GET", "/profile/v21_owner")
        self.assertEqual(status, 200, body[:200])
        self.assertIn('id="world-room"', body)
        self.assertIn('class="profile-avatar world-room"', body)
        self.assertIn('class="loft-choose" href="#wardrobe"', body)
        self.assertIn('data-studio=', body)
        status, _, guest = Client(self.port).request("GET", "/profile/v21_owner")
        self.assertEqual(status, 200)
        self.assertIn('data-portrait=""', guest)
        self.assertNotIn('data-studio=', guest)
        self.assertNotIn('class="loft-choose"', guest)

    def test_css_v21_markers(self):
        for marker in (".hero-people-rail", ".hero-person-photo",
                       "aspect-ratio: 4/5",
                       ".profile-head .profile-meta",
                       "backdrop-filter: blur(18px)",
                       ".world-room .avatar-3d"):
            self.assertIn(marker, CSS)
        self.assertIn("Дизайн v21", CSS)
        self.assertIn("hero_people", SRC)


if __name__ == "__main__":
    unittest.main()
