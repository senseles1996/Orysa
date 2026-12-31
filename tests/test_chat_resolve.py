"""Private chat decisions exercised over the real board routes."""
import json
import tempfile
import threading
import unittest
from itertools import product

from test_app import Client, social_app
import chat_resolve


class Decisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server("127.0.0.1", 0, cls.tmp.name + "/decide.db")
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.users = []
        for i in range(3):
            user = Client(cls.server.server_port)
            name = f"decider_{i}"
            assert user.request("POST", "/register", data={
                "username": name, "display_name": name, "password": "temporary123",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
            user.token = user.csrf()
            cls.users.append(user)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def act(self, who, action, code=200, **kwargs):
        user = self.users[who]
        path = f"/messages/decider_{int(who == 0)}/board"
        status, _, text = user.request("POST", path, json_body=dict(kwargs, action=action),
                                       headers={"X-CSRF-Token": user.token})
        self.assertEqual(status, code, text[:300])
        if status < 400:
            return json.loads(text)

    def invite(self, game):
        return self.act(0, "invite", 201, game=game, client_message_id="round_" + game)["id"]

    def test_private_hands_and_crossed_moves(self):
        mid = self.invite("rps")
        self.act(2, "open", 409, id=mid)
        self.act(1, "solo", 400, game="rps")
        self.act(0, "move", 400, id=mid, revision=0, move={"pick": True})
        self.act(0, "move", 400, id=mid, revision=0, move={"pick": 2, "winner": 0})
        self.act(0, "move", id=mid, revision=0, move={"pick": 2})
        self.assertEqual(self.act(1, "open", id=mid)["board"]["board"], {"pick": None})
        self.act(0, "move", 409, id=mid, revision=1, move={"pick": 0})
        state = self.act(1, "move", id=mid, revision=0, move={"pick": 0})["board"]
        self.assertEqual(state["status"], "complete")
        self.assertEqual(state["board"], {"picks": [2, 0], "winner": 1, "done": True})
        self.assertEqual(self.act(0, "open", id=mid)["board"]["board"], state["board"])
        self.act(1, "move", 409, id=mid, revision=2, move={"pick": 2})

    def test_all_hands(self):
        for left, right in product(range(3), repeat=2):
            state = chat_resolve.new("rps")
            chat_resolve.move("rps", state, 1, {"pick": right})
            chat_resolve.move("rps", state, 0, {"pick": left})
            self.assertEqual(state["winner"], None if left==right else int((left,right) in {(0,1),(1,2),(2,0)}))

    def test_concealed_matches_and_coin(self):
        for game, result in (("matches", "long"), ("coin", "face")):
            with self.subTest(game=game):
                mid = self.invite(game)
                self.assertEqual(self.act(1, "invite", game=game, client_message_id="other_"+game)["id"], mid)
                self.assertEqual(self.act(0, "open", id=mid)["board"]["board"], {"pick": None, "taken": None})
                seen = self.act(1, "move", id=mid, revision=0, move={"pick": 0})["board"]["board"]
                self.assertEqual(seen, {"pick": 0, "taken": None})
                self.assertEqual(self.act(0, "open", id=mid)["board"]["board"], {"pick": None, "taken": 0})
                self.act(0, "move", 409, id=mid, revision=0, move={"pick": 0})
                final = self.act(0, "move", id=mid, revision=1, move={"pick": 1})["board"]["board"]
                self.assertEqual(final["picks"], [1, 0])
                self.assertEqual(final["winner"], final["picks"].index(final[result]))
                self.assertEqual(self.act(1, "open", id=mid)["board"]["board"], final)
