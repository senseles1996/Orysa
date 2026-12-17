"""Гості в ефірі: запрошення, прийняття, права публікації, ліміт, зняття."""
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
from test_live_sfu import ENV, decode  # noqa: E402


class LiveGuestsTest(unittest.TestCase):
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
                (method, payload)) or True)
        self.addCleanup(setattr, social_app.SocialHandler,
                        "_livekit_admin", original)
        self.addCleanup(self.restore)

    def restore(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def register(self, name, dob="1990-01-01"):
        c = Client(self.port)
        s, _, b = c.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "password123",
            "date_of_birth": dob, "rules_accepted": "1"})
        self.assertEqual(s, 303, b)
        return c

    def live(self, host_name):
        host = self.register(host_name)
        s, _, b = host.post_json("/live/start", {"title": "Guests"})
        return host, json.loads(b)["id"]

    def invite(self, host, live_id, name):
        return host.post_json(f"/live/{live_id}/moderate",
                              {"action": "invite", "username": name})

    def test_guest_flow_grants_publish_only_after_accept(self):
        host, live_id = self.live("gu_host")
        guest = self.register("gu_guest")
        self.assertEqual(self.invite(host, live_id, "gu_guest")[0], 200)
        # Запрошений ще не публікує.
        _, _, b = guest.post_json(f"/live/{live_id}/token", {})
        self.assertFalse(json.loads(b)["publish"])
        # Сторінка показує запрошення лише йому.
        _, _, page = guest.request("GET", "/live/gu_host")
        self.assertIn('data-state="invited"', page)
        s, _, b = guest.post_json(f"/live/{live_id}/guest", {"action": "accept"})
        self.assertEqual(s, 200, b)
        s, _, b = guest.post_json(f"/live/{live_id}/token", {})
        data = json.loads(b)
        self.assertTrue(data["publish"] and data["guest"])
        self.assertTrue(decode(data["token"])["video"]["canPublish"])
        # Чужі глядачі й далі лише дивляться.
        other = self.register("gu_other")
        _, _, page = other.request("GET", "/live/gu_host")
        self.assertNotIn("live-guest-box", page)
        _, _, b = other.post_json(f"/live/{live_id}/token", {})
        self.assertFalse(json.loads(b)["publish"])
        # Гість не може запросити сам і не може прийняти двічі.
        self.assertEqual(self.invite(guest, live_id, "gu_other")[0], 404)
        self.assertEqual(guest.post_json(f"/live/{live_id}/guest",
                                         {"action": "accept"})[0], 404)

    def test_host_removes_guest_and_guest_leaves(self):
        host, live_id = self.live("gu_host2")
        guest = self.register("gu_guest2")
        self.invite(host, live_id, "gu_guest2")
        guest.post_json(f"/live/{live_id}/guest", {"action": "accept"})
        s, _, _ = host.post_json(f"/live/{live_id}/moderate",
                                 {"action": "remove_guest", "username": "gu_guest2"})
        self.assertEqual(s, 200)
        self.assertEqual(self.calls[-1], ("RemoveParticipant", {
            "room": f"orysa-live-{live_id}", "identity": "gu_guest2"}))
        _, _, b = guest.post_json(f"/live/{live_id}/token", {})
        self.assertFalse(json.loads(b)["publish"])
        # Новий цикл: запросили, гість іде сам.
        self.invite(host, live_id, "gu_guest2")
        guest.post_json(f"/live/{live_id}/guest", {"action": "accept"})
        s, _, _ = guest.post_json(f"/live/{live_id}/guest", {"action": "leave"})
        self.assertEqual(s, 200)
        _, _, b = guest.post_json(f"/live/{live_id}/token", {})
        self.assertFalse(json.loads(b)["publish"])

    def test_decline_limit_and_restrictions(self):
        host, live_id = self.live("gu_host3")
        names = [f"gu_many{i}" for i in range(4)]
        users = [self.register(n) for n in names]
        for n in names[:3]:
            self.assertEqual(self.invite(host, live_id, n)[0], 200)
        self.assertEqual(self.invite(host, live_id, names[3])[0], 409)
        s, _, _ = users[0].post_json(f"/live/{live_id}/guest", {"action": "decline"})
        self.assertEqual(s, 200)
        self.assertEqual(self.invite(host, live_id, names[3])[0], 200)
        minor = self.register("gu_minor", "2011-06-01")
        self.assertEqual(self.invite(host, live_id, "gu_minor")[0], 403)
        # Бан знімає гостя й не дає запросити знову.
        host.post_json(f"/live/{live_id}/moderate",
                       {"action": "ban", "username": names[1]})
        self.assertEqual(self.invite(host, live_id, names[1])[0], 403)
        _, _, b = users[1].post_json(f"/live/{live_id}/guest", {"action": "accept"})
        self.assertIn("недійсне", b)

    def test_invite_button_only_for_host(self):
        host, live_id = self.live("gu_host4")
        viewer = self.register("gu_viewer4")
        viewer.post_json(f"/live/{live_id}/chat", {"body": "hello"})
        _, _, page = host.request("GET", "/live/gu_host4")
        self.assertIn('class="live-invite"', page)
        _, _, page = viewer.request("GET", "/live/gu_host4")
        self.assertNotIn("live-invite", page)


if __name__ == "__main__":
    unittest.main()
