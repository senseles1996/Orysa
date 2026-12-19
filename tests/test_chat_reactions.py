"""Чати №84: typing, реакції, відповідь-цитата."""
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class ChatReactionsTest(unittest.TestCase):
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_fast_confirmation_preserves_order_and_incoming_calls(self):
        a, b = self.register("quickfox"), self.register("quickowl")
        for client, peer in [(a, "quickowl"), (b, "quickfox")]:
            self.assertEqual(client.post_json(f"/users/{peer}/follow", {})[0], 200)
        path = "/messages/quickowl"
        def send(text, after):
            status, _, raw = a.post_json(path, {"body": text, "after": after})
            self.assertEqual(status, 201)
            return json.loads(raw)
        first = send(" hi ", 0)
        self.assertEqual(first["message"]["body"], "hi")
        self.assertEqual(first["message"]["id"], first["id"])
        self.assertTrue(first["message"]["mine"])
        b.post_json("/messages/quickfox", {"body": "incoming"})
        second = send("reply", first["id"])
        self.assertNotIn("message", second)
        self.assertEqual(b.post_json("/calls", {"to":"quickfox", "mode":"audio"})[0], 201)
        poll = json.loads(a.request("GET", path + "/poll?after=" + str(first["id"]))[2])
        self.assertEqual([m["body"] for m in poll["messages"]], ["incoming", "reply"])
        self.assertTrue(poll["ringing"])
        self.assertIsNone(json.loads(b.request("GET", "/messages/quickfox/poll")[2])["ringing"])

    def test_live_presence_and_room_card_are_scoped_to_the_chat(self):
        sender = self.register("worldanna")
        reader = self.register("worldivan")
        observer = self.register("worldoleh")

        def poll(client, username, after=0):
            status, _, raw = client.request("GET", f"/messages/{username}/poll?after={after}")
            self.assertEqual(status, 200, raw)
            return json.loads(raw)

        self.assertFalse(poll(sender, "worldivan")["online"])
        self.assertFalse(poll(reader, "worldanna")["online"])
        for user, peer in [(reader, "worldanna"), (sender, "worldivan"),
                           (sender, "worldoleh"), (observer, "worldanna")]:
            self.assertEqual(user.post_json(f"/users/{peer}/follow", {})[0], 200)
        self.assertFalse(poll(sender, "worldivan")["online"])
        self.assertTrue(poll(reader, "worldanna")["online"])
        self.assertFalse(poll(observer, "worldanna")["online"])
        with self.server._chat_lock:
            for pair in self.server._chat_visits:
                self.server._chat_visits[pair] -= 20
        self.assertFalse(poll(reader, "worldanna")["online"])

        self.assertEqual(sender.post_json("/messages/worldivan/typing")[0], 200)
        self.assertTrue(poll(reader, "worldanna")["typing"])
        status, _, raw = sender.post_json("/messages/worldivan", {
            "share_world": True, "body": "https://example.org", "sender_id": 999})
        self.assertEqual(status, 201, raw)
        card = json.loads(raw)["id"]
        self.assertIsNone(poll(sender, "worldivan")["read_through"])
        received = poll(reader, "worldanna")
        self.assertFalse(received["typing"])
        self.assertTrue(received["messages"][0]["world"])
        self.assertEqual(received["messages"][0]["body"], "Мій світ")
        self.assertEqual(poll(sender, "worldivan", card)["read_through"], card)
        self.assertFalse(poll(observer, "worldanna")["messages"])
        self.assertEqual(sender.post_json("/messages/worldivan", {"body": "Мій світ"})[0], 201)
        self.assertFalse(poll(reader, "worldanna", card)["messages"][0]["world"])
        _, _, html = reader.request("GET", "/messages/worldanna")
        self.assertEqual(html.count('class="world-invite"'), 1)
        self.assertIn('href="/profile/worldanna#world-room"', html)
        self.assertNotIn("https://example.org", html)

    def test_typing_reaction_reply(self):
        a = self.register("chata")
        b = self.register("chatb")
        status, _, body = a.post_json(
            "/messages/chatb", {"body": "Привіт!"})
        self.assertEqual(status, 201, body)
        msg_id = json.loads(body)["id"]
        status, _, _ = b.post_json("/messages/chata/typing")
        self.assertEqual(status, 200)
        status, _, body = a.request("GET", "/messages/chatb")
        self.assertIn("друкує…", body)
        status, _, _ = b.post_json(
            f"/messages/chata/{msg_id}/react", {"emoji": "🔥"})
        self.assertEqual(status, 200)
        status, _, body = b.post_json(
            "/messages/chata", {"body": "І тобі!", "reply_to": msg_id})
        self.assertEqual(status, 201, body)
        status, _, body = a.request("GET", "/messages/chatb")
        self.assertIn("bubble-quote", body)
        self.assertIn("🔥 1", body)
        # Чужа реакція на чуже повідомлення заборонена.
        c = self.register("chatc")
        status, _, _ = c.post_json(
            f"/messages/chata/{msg_id}/react", {"emoji": "🔥"})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
