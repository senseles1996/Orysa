"""Подарунки в ефірі: подія для всіх глядачів і лічильник глядачів."""
import json
import os
import sqlite3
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
from test_live_sfu import ENV  # noqa: E402


class LiveGiftsTest(unittest.TestCase):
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
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in ENV}
        os.environ.update(ENV)
        self.participants = []
        original = social_app.SocialHandler._livekit_call
        social_app.SocialHandler._livekit_call = staticmethod(
            lambda service, method, payload: {"participants": self.participants})
        social_app.SocialHandler._viewer_cache.clear()
        self.addCleanup(setattr, social_app.SocialHandler,
                        "_livekit_call", original)
        self.addCleanup(self.restore)

    def restore(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def register(self, name):
        c = Client(self.port)
        s, _, b = c.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "password123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(s, 303, b)
        return c

    def give_coins(self, name, amount=500):
        conn = sqlite3.connect(self.db)
        uid = conn.execute("SELECT id FROM users WHERE username = ?",
                           (name,)).fetchone()[0]
        conn.execute("INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
                     " ON CONFLICT(user_id) DO UPDATE SET balance = ?",
                     (uid, amount, amount))
        conn.commit()
        conn.close()

    def live(self, name):
        host = self.register(name)
        s, _, b = host.post_json("/live/start", {"title": "Gifts"})
        return host, json.loads(b)["id"]

    def test_gift_appears_in_chat_for_everyone(self):
        host, live_id = self.live("lg_host")
        fan = self.register("lg_fan")
        watcher = self.register("lg_watcher")
        self.give_coins("lg_fan")
        s, _, b = fan.post_json("/users/lg_host/gift", {
            "gift_key": "rose", "live_id": live_id, "idem": "k1"})
        self.assertEqual(s, 201, b)
        for who in (watcher, host, fan):
            _, _, page = who.request("GET", "/live/lg_host")
            self.assertIn('class="live-chat-item live-gift"', page)
            self.assertIn('data-emoji="🌹"', page)
            self.assertIn("lg_fan", page)
        # Повтор з тим самим idem не дублює подію.
        fan.post_json("/users/lg_host/gift", {
            "gift_key": "rose", "live_id": live_id, "idem": "k1"})
        _, _, page = watcher.request("GET", "/live/lg_host")
        self.assertEqual(page.count('class="live-chat-item live-gift"'), 1)

    def test_gift_without_live_or_for_other_host_is_not_an_event(self):
        host, live_id = self.live("lg_host2")
        other, other_live = self.live("lg_host3")
        fan = self.register("lg_fan2")
        self.give_coins("lg_fan2")
        # live_id чужого ефіру: подарунок проходить, події в ефірі немає.
        s, _, _ = fan.post_json("/users/lg_host2/gift", {
            "gift_key": "spark", "live_id": other_live, "idem": "a"})
        self.assertEqual(s, 201)
        s, _, _ = fan.post_json("/users/lg_host2/gift", {
            "gift_key": "spark", "live_id": "abc", "idem": "b"})
        self.assertEqual(s, 201)
        _, _, page = fan.request("GET", "/live/lg_host2")
        self.assertNotIn("live-gift", page)
        _, _, page = fan.request("GET", "/live/lg_host3")
        self.assertNotIn("live-gift", page)

    def test_banned_sender_gets_no_event(self):
        host, live_id = self.live("lg_host4")
        fan = self.register("lg_fan4")
        self.give_coins("lg_fan4")
        host.post_json(f"/live/{live_id}/moderate",
                       {"action": "ban", "username": "lg_fan4"})
        s, _, _ = fan.post_json("/users/lg_host4/gift", {
            "gift_key": "spark", "live_id": live_id, "idem": "z"})
        self.assertEqual(s, 201)
        _, _, page = host.request("GET", "/live/lg_host4")
        self.assertNotIn("live-gift", page)

    def test_viewer_counter_excludes_host_and_guests(self):
        host, live_id = self.live("lg_host5")
        self.participants = [{"identity": "lg_host5"}, {"identity": "a"},
                             {"identity": "b"}]
        _, _, page = host.request("GET", "/live/lg_host5")
        self.assertIn('data-count="2"', page)
        # Кеш на 10 с: зміна учасників одразу не видна.
        self.participants = []
        _, _, page = host.request("GET", "/live/lg_host5")
        self.assertIn('data-count="2"', page)

    def test_counter_hidden_without_livekit_or_on_failure(self):
        host, live_id = self.live("lg_host6")
        social_app.SocialHandler._livekit_call = staticmethod(
            lambda *a: None)
        social_app.SocialHandler._viewer_cache.clear()
        _, _, page = host.request("GET", "/live/lg_host6")
        self.assertNotIn("live-viewers", page)
        for key in ENV:
            os.environ.pop(key, None)
        _, _, page = host.request("GET", "/live/lg_host6")
        self.assertNotIn("live-viewers", page)


if __name__ == "__main__":
    unittest.main()
