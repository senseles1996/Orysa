"""Навігація: «Сезон» і «Битва образів» мають входи з інтерфейсу.

Аудит кнопок 2026-12-15: сторінки /season і /games працювали, але
жодна кнопка в застосунку туди не вела (href="/season" і href="/games"
ніде не було). Входи додано в блок «Ще» власного профілю наявними
класами, без CSS. Також прибрано гостьовий дубль на головній: коли
рейка людей уже показує вхід «Усі» → /people, порожня стрічка не
дублює його кнопкою «Знайти людей».

Запуск із кореня: python3 -m unittest discover -s tests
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


def _start_server(test_case):
    tmp = tempfile.TemporaryDirectory()
    db_path = str(Path(tmp.name) / "test.db")
    server = social_app.make_server("127.0.0.1", 0, db_path)
    for bucket in server.rate_limits:
        server.rate_limits[bucket] = (100000, 3600)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    test_case.addClassCleanup(server.shutdown)
    test_case.addClassCleanup(server.server_close)
    test_case.addClassCleanup(tmp.cleanup)
    return server.server_address[1]


def _register(port, username):
    client = Client(port)
    status, _, body = client.request(
        "POST", "/register",
        data={"username": username, "display_name": username.title(),
              "password": "password-123",
              "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303, body
    return client


class NavSeasonGamesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = _start_server(cls)
        cls.owner = _register(cls.port, "nav_owner")
        _register(cls.port, "nav_other")

    def test_profile_more_nav_links_to_season_and_games(self):
        status, _, body = self.owner.request("GET", "/profile/nav_owner")
        self.assertEqual(status, 200)
        self.assertIn('href="/season"', body)
        self.assertIn('href="/games"', body)

    def test_season_and_games_pages_open(self):
        for path in ("/season", "/games"):
            status, _, _ = self.owner.request("GET", path)
            self.assertEqual(status, 200, path)

    def test_guest_home_has_single_people_entry(self):
        guest = Client(self.port)
        status, _, body = guest.request("GET", "/")
        self.assertEqual(status, 200)
        # Рейка людей із входом «Усі» → /people на сторінці є…
        self.assertIn('href="/people"', body)
        # …і порожня стрічка не дублює його кнопкою «Знайти людей».
        self.assertNotIn("Знайти людей", body)


class SourceShapeTest(unittest.TestCase):
    """Захисна гілка в коді: кнопка «Знайти людей» повертається, якщо
    рейка людей колись виявиться порожньою (на практиці в рейці завжди
    є службовий ШІ-акаунт, тож перевіряємо саму умову в джерелі)."""

    def test_find_people_button_is_conditional_on_hero_people(self):
        source = (Path(__file__).resolve().parent.parent
                  / "app.py").read_text(encoding="utf-8")
        self.assertIn("'' if hero_people else", source)
        self.assertIn("'Знайти людей</a></p>')", source)


if __name__ == "__main__":
    unittest.main()
