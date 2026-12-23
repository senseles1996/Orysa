"""Exercise the private game protocol through real HTTP requests."""
from concurrent.futures import ThreadPoolExecutor
import json
import unittest

import test_chat_archive as archive
from test_chat_attach import PNG_1PX


class ChatBoardTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    get = archive.ChatArchiveTests.get
    path = "/messages/archive1"
    reverse = "/messages/archive0"

    def post(self, player, action, status=200, **data):
        client = (self.a, self.b, self.c)[player]
        path = self.reverse if player else self.path
        code, _, raw = client.post_json(path + "/board", {"action": action, **data})
        self.assertEqual(code, status, raw)
        if code < 300:
            return json.loads(raw)

    def puzzle(self, player=0, status=201, **options):
        return self.post(player, "invite", status, game="puzzle", client_message_id="puzzle-1",
                         options={"size": 3, "image": "journey", **options})

    def test_shared_puzzle_through_completion(self):
        game = self.puzzle()["board"]
        mid, tiles = game["id"], game["board"]["tiles"]
        self.assertEqual(sorted(tiles), list(range(9)))
        self.assertTrue(all(i != tile for i, tile in enumerate(tiles)))
        peer = self.puzzle(1, 200)["board"]
        self.assertEqual((peer["id"], peer["me"], peer["board"]), (mid, 1, game["board"]))
        self.assertTrue(self.puzzle(status=200)["replayed"])
        self.puzzle(status=409, size=4)
        scores = [0, 0]
        revision = 0
        for a in range(9):
            if tiles[a] == a:
                continue
            b, player = tiles.index(a), revision % 2
            tiles[a], tiles[b] = tiles[b], tiles[a]
            scores[player] += 1 + (tiles[b] == b)
            game = self.post(player, "move", id=mid, revision=revision, move=dict(a=a, b=b))["board"]
            revision += 1
            self.assertEqual(game["revision"], revision)
            self.assertEqual(game["board"]["tiles"], tiles)
            self.assertEqual(game["board"]["scores"], scores)
            if revision == 1:
                self.post(1, "move", 409, id=mid, revision=1, move=dict(a=a, b=b))
        self.assertEqual(game["status"], "complete")
        self.assertEqual(self.post(1, "open", id=mid)["board"]["board"], game["board"])
        self.post(0, "move", 409, id=mid, revision=revision, move=dict(a=0, b=1))

    def test_invalid_moves_stale_requests_and_close(self):
        mid = self.puzzle()["id"]
        for slot in (True, "1", -1, 9, None):
            self.post(1, "move", 400, id=mid, revision=0, move=dict(a=0, b=slot))
        self.post(1, "move", 409, id=mid, revision=0, move=dict(a=0, b=0))
        self.post(1, "move", id=mid, revision=0, move=dict(a=0, b=1))
        self.post(0, "move", 409, id=mid, revision=0, move=dict(a=2, b=3))
        self.post(0, "close", 409, id=mid, revision=0)
        card, = json.loads(self.get("/poll?changes_only=1&revision=0"))["board_cards"]
        self.assertEqual((card["id"], card["revision"], card["board"]["last"]), (mid, 1, [0, 1]))
        self.post(0, "close", id=mid, revision=1)
        game = self.post(1, "open", id=mid)["board"]
        self.assertEqual((game["status"], game["revision"], game["board"]), ("closed", 2, None))
        self.post(1, "move", 409, id=mid, revision=2, move=dict(a=2, b=3))

    def test_private_invitation_and_removal_for_one_then_both(self):
        mid = self.puzzle()["id"]
        self.puzzle(1, 200)
        self.post(2, "open", 409, id=mid)
        self.post(2, "move", 409, id=mid, revision=0, move=dict(a=0, b=1))
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/edit", {"body": "edited"})[0], 403)
        self.assertEqual(self.b.post_json(f"{self.reverse}/{mid}/delete", {"scope": "me"})[0], 200)
        self.post(1, "open", 409, id=mid)
        self.puzzle(1, 409)
        poll = json.loads(self.get("/poll?after=0&revision=0", client=self.b, path=self.reverse))
        self.assertEqual(poll["board_cards"], [])
        self.assertEqual(self.post(0, "open", id=mid)["board"]["status"], "closed")
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete", {"scope": "both"})[0], 200)
        self.post(0, "open", 409, id=mid)
        self.puzzle(status=409)
        self.assertEqual(json.loads(self.get("/poll?after=0&revision=0"))["board_cards"], [])

    def test_locked_chat_blocks_moves_and_poll(self):
        mid = self.puzzle()["id"]
        close = dict(action="close", id=mid, revision=0)
        self.assertEqual(self.a.post_json(self.path + "/board", close, csrf=False)[0], 403)
        hide = dict(kind="direct", target=self.ids[1], action="hide")
        self.assertEqual(self.a.post_json("/messages/inbox/organize", hide)[0], 200)
        self.post(0, "open", 423, id=mid)
        self.post(0, "move", 423, id=mid, revision=0, move=dict(a=0, b=1))
        self.get("/poll?after=0", status=423)
        self.assertEqual(self.post(1, "open", id=mid)["board"]["revision"], 0)

    def test_photo_requires_own_message_and_respects_each_viewer(self):
        code, _, raw = self.a.post_multipart(self.path + "/attach", file_field="file", file_bytes=PNG_1PX)
        self.assertEqual(code, 201, raw)
        photo = json.loads(raw)["id"]
        self.puzzle(1, 409, image="photo", photo=photo)
        self.puzzle(2, 409, image="photo", photo=photo)
        mid = self.puzzle(image="photo", photo=photo)["id"]

        def picture(player):
            return self.post(player, "open", id=mid)["board"]["board"]

        self.assertEqual(picture(1)["photo"], photo)
        self.assertEqual(self.b.post_json(f"{self.reverse}/{photo}/delete", {"scope": "me"})[0], 200)
        self.assertEqual(picture(0)["photo"], photo)
        self.assertNotIn("photo", picture(1))
        card, = json.loads(self.get("/poll?after=0", client=self.b, path=self.reverse))["board_cards"]
        self.assertNotIn("photo", card["board"])
        self.assertEqual(card["board"]["image"], "journey")
        self.assertEqual(self.a.post_json(f"{self.path}/{photo}/delete", {"scope": "both"})[0], 200)
        self.assertNotIn("photo", picture(0))
        self.assertEqual(picture(0)["image"], "journey")

    def test_race_sealed_picks_and_crossed_requests(self):
        game = self.post(0, "invite", 201, game="race", client_message_id="race-1")["board"]
        mid = game["id"]
        self.post(0, "move", id=mid, revision=0, move={"pick": 2})
        self.post(0, "move", 409, id=mid, revision=1, move={"pick": 1})
        card, = json.loads(self.get("/poll?after=0", client=self.b, path=self.reverse))["board_cards"]
        self.assertEqual(card["board"], game["board"])
        self.post(1, "move", id=mid, revision=0, move={"pick": 0})
        self.post(1, "move", 409, id=mid, revision=0, move={"pick": 0})

        def choose(player):
            return self.post(player, "move", id=mid, revision=2, move={"pick": player})["board"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(choose, (0, 1)))
        self.assertCountEqual([r["revision"] for r in results], [3, 4])
        for player in (0, 1):
            board = self.post(player, "open", id=mid)["board"]["board"]
            self.assertEqual((board["lap"], board["last"]["picks"], board["pick"]), (2, [0, 1], None))

    def test_penalty_dive_is_sealed_and_each_pair_resolves_once(self):
        game = self.post(0, "invite", 201, game="penalty", client_message_id="arena-penalty")["board"]
        mid = game["id"]
        dive, shot = {"x": 5, "y": 70}, {"x": 90, "y": 65, "power": 50}
        self.post(1, "move", id=mid, revision=0, move=dive)
        self.assertEqual(self.post(0, "open", id=mid)["board"]["board"], game["board"])
        self.post(1, "move", 409, id=mid, revision=1, move=dive)
        result = self.post(0, "move", id=mid, revision=0, move=shot)["board"]
        self.assertEqual(result["board"]["shot"], 1)
        self.assertEqual(result["board"]["scores"], [1,0])
        self.post(0, "move", 409, id=mid, revision=0, move=shot)

        def play(player):
            return self.post(player,"move", id=mid, revision=2, move=shot if player else dive)["board"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(play, (0,1)))
        self.assertCountEqual([r["revision"] for r in results],[3,4])
        for player in (0,1):
            board = self.post(player,"open",id=mid)["board"]["board"]
            self.assertEqual(board["scores"],[1,1])
            self.assertEqual(board["shot"],2)
            self.assertIsNone(board["pick"])

    def test_arena_turns_access_and_duplicate_invites(self):
        for game,move in (("pool",dict(angle=0,power=85)),("tower",dict(phase=4053)),
                          ("tennis",dict(aim=70,power=50,spin=1)),("hockey",dict(aim=0,power=50,spin=-1))):
            with self.subTest(game=game):
                mid = self.post(0,"invite",201,game=game,client_message_id="arena-"+game)["id"]
                self.assertEqual(self.post(1,"invite",game=game,client_message_id="join-"+game)["id"],mid)
                self.post(2,"open",409,id=mid)
                self.post(0,"move",409,id=mid,revision=0,move=move)
                self.post(1,"move",400,id=mid,revision=0,move={"winner":1})
                result = self.post(1,"move",id=mid,revision=0,move=move)["board"]
                self.assertEqual(result["revision"],1)
                self.post(1,"move",409,id=mid,revision=0,move=move)
                self.assertEqual(self.post(0,"open",id=mid)["board"]["board"],result["board"])
                self.post(1,"close",id=mid,revision=1)
                self.assertIsNone(self.post(0,"open",id=mid)["board"]["board"])
