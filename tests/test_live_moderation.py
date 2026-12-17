"""Модерація ефіру: бан/розбан глядача ведучим, блокування токена й чату."""
import json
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

ENV = {"LIVEKIT_URL": "wss://demo.livekit.cloud",
       "LIVEKIT_API_KEY": "APItest", "LIVEKIT_API_SECRET": "s" * 40}


class LiveModerationTest(unittest.TestCase):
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
        self.calls = []
        orig_call = social_app.SocialHandler._livekit_call
        social_app.SocialHandler._livekit_call = staticmethod(
            lambda service, method, payload: {"participants": []})
        self.addCleanup(setattr, social_app.SocialHandler,
                        "_livekit_call", orig_call)
        original = social_app.SocialHandler._livekit_admin
        social_app.SocialHandler._livekit_admin = staticmethod(
            lambda service, method, payload: self.calls.append(
                (service, method, payload)) or True)
        self.addCleanup(setattr, social_app.SocialHandler, "_livekit_admin", original)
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

    def test_ban_disconnects_and_blocks_rejoin(self):
        host = self.register("mod_host")
        viewer = self.register("mod_viewer")
        other = self.register("mod_other")
        s, _, b = host.post_json("/live/start", {"title": "Mod"})
        live_id = json.loads(b)["id"]
        self.assertEqual(viewer.post_json(f"/live/{live_id}/chat", {"body": "hi"})[0], 201)
        # Ведучий бачить кнопку видалення, глядач ні.
        _, _, page = host.request("GET", "/live/mod_host")
        self.assertIn('data-user="mod_viewer"', page)
        _, _, page = other.request("GET", "/live/mod_host")
        self.assertNotIn("live-ban", page)
        # Не-ведучий не може модерувати.
        s, _, _ = other.post_json(f"/live/{live_id}/moderate",
                                  {"action": "ban", "username": "mod_viewer"})
        self.assertEqual(s, 404)
        s, _, b = host.post_json(f"/live/{live_id}/moderate",
                                 {"action": "ban", "username": "mod_viewer"})
        self.assertEqual(s, 200, b)
        self.assertEqual(self.calls[-1][1], "RemoveParticipant")
        self.assertEqual(self.calls[-1][2], {"room": f"orysa-live-{live_id}",
                                             "identity": "mod_viewer"})
        self.assertEqual(viewer.post_json(f"/live/{live_id}/token", {})[0], 403)
        self.assertEqual(viewer.post_json(f"/live/{live_id}/chat", {"body": "x"})[0], 403)
        # Інші глядачі не зачеплені.
        self.assertEqual(other.post_json(f"/live/{live_id}/token", {})[0], 200)
        s, _, _ = host.post_json(f"/live/{live_id}/moderate",
                                 {"action": "unban", "username": "mod_viewer"})
        self.assertEqual(s, 200)
        self.assertEqual(viewer.post_json(f"/live/{live_id}/token", {})[0], 200)

    def test_validation(self):
        host = self.register("mod_host2")
        s, _, b = host.post_json("/live/start", {"title": "Mod"})
        live_id = json.loads(b)["id"]
        for payload in ({"action": "ban", "username": "mod_host2"},
                        {"action": "ban", "username": "nobody_here"},
                        {"action": "explode", "username": "mod_host2"}):
            s, _, _ = host.post_json(f"/live/{live_id}/moderate", payload)
            self.assertEqual(s, 400, payload)

    def test_kick_does_not_ban(self):
        host = self.register("mod_host3")
        viewer = self.register("mod_viewer3")
        s, _, b = host.post_json("/live/start", {"title": "Mod"})
        live_id = json.loads(b)["id"]
        s, _, _ = host.post_json(f"/live/{live_id}/moderate",
                                 {"action": "kick", "username": "mod_viewer3"})
        self.assertEqual(s, 200)
        self.assertEqual(self.calls[-1][1], "RemoveParticipant")
        self.assertEqual(viewer.post_json(f"/live/{live_id}/token", {})[0], 200)


if __name__ == "__main__":
    unittest.main()
