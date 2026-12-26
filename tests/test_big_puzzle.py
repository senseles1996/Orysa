"""Portrait and landscape photo puzzles over the real authenticated chat API."""
from concurrent.futures import ThreadPoolExecutor
import json
import unittest

import test_chat_boards as boards
from test_chat_attach import PNG_1PX


class BigPuzzleTests(unittest.TestCase):
    setUp = boards.ChatBoardTests.setUp
    post = boards.ChatBoardTests.post
    path, reverse = boards.ChatBoardTests.path, boards.ChatBoardTests.reverse

    def invite(self, size, status=201, **options):
        return self.post(0, "invite", status, game="puzzle", options=dict(size=size, **options),
                         client_message_id=f"photo-puzzle-{size}")

    def test_portrait_and_landscape_complete_without_turn_order(self):
        for size in (30, 40, 50):
            wide = size == 40
            s = self.invite(size, wide=wide)["board"]
            b = s["board"]
            self.assertEqual((b["cols"], b["rows"]), (8, 5) if wide else (5, size//5))
            self.assertEqual(sorted(b["tiles"]), list(range(size)))
            self.assertTrue(all(i != tile for i, tile in enumerate(b["tiles"])))
            while s["status"] == "active":
                tiles = s["board"]["tiles"]
                a = next(i for i, t in enumerate(tiles) if t != i)
                b = tiles.index(a)
                actor = (s["revision"]//3) % 2
                s = self.post(actor, "move", id=s["id"], revision=s["revision"],
                              move=dict(a=a, b=b, expect=[tiles[a], tiles[b]]))["board"]
                self.assertEqual(s["board"]["tiles"][a], a)
                self.assertLessEqual(s["revision"], size)
            self.assertEqual(s["status"], "complete")
            self.assertEqual(s["board"]["tiles"], list(range(size)))
            self.assertEqual(sum(s["board"]["scores"]), size)
            self.assertEqual(s["board"], self.post(1, "open", id=s["id"])["board"]["board"])
            self.post(0, "move", 409, id=s["id"], revision=s["revision"], move={"a": 0, "b": 1})

    def test_simultaneous_disjoint_drags_commit_once_each(self):
        s = self.invite(50)["board"]
        tiles = s["board"]["tiles"]

        def swap(player):
            a = player*2
            return self.post(player, "move", id=s["id"], revision=0,
                             move={"a": a, "b": a+1, "expect": tiles[a:a+2]})["board"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(swap, (0, 1)))
        self.assertCountEqual([r["revision"] for r in replies], [1, 2])
        board = self.post(1, "open", id=s["id"])["board"]["board"]
        self.assertEqual(board["tiles"], [tiles[1], tiles[0], tiles[3], tiles[2]]+tiles[4:])
        last = board["last"][0]
        self.post(0, "move", 409, id=s["id"], revision=1,
                  move=dict(a=last, b=4, expect=[tiles[last], tiles[4]]))
        self.post(0, "move", 409, id=s["id"], revision=1, move=dict(a=4, b=5))
        self.post(0, "move", 409, id=s["id"], revision=1,
                  move=dict(a=4, b=5, expect=tiles[6:8]))
        self.post(0, "move", 409, id=s["id"], revision=0,
                  move=dict(a=4, b=5, expect=tiles[4:6]))
        self.post(0, "close", 409, id=s["id"], revision=1)
        self.assertEqual(self.post(0, "open", id=s["id"])["board"]["revision"], 2)

    def test_validate_dimensions_sources_and_piece_identities(self):
        for invalid in (True, 9, 16, 25, 31, "40", 400, None):
            self.invite(invalid, 400)
        self.invite(30, 400, wide=1)
        self.invite(40, 400, image="local")
        self.invite(50, 400, image="data:image/png;base64,X")
        mid = self.invite(40)["id"]
        for expect in (True, None, [1], [0, 44], ["0", "1"], [False, True]):
            self.post(0, "move", 400, id=mid, revision=0, move=dict(a=0, b=1, expect=expect))
        self.post(0, "move", 400, id=mid, revision=0, move=dict(a=0, b=40))
        self.post(2, "open", 409, id=mid)
        self.assertEqual(self.post(1, "open", id=mid)["board"]["revision"], 0)

    def test_local_solo_sends_no_photo_and_creates_no_chat_message(self):
        s = self.post(0, "solo", game="puzzle", options={"image": "local", "size": 50})["board"]
        self.assertTrue(s["solo"])
        self.assertNotIn("photo", s["board"])
        self.assertEqual(s["board"]["image"], "local")
        self.post(1, "solo-open", 409, id=s["id"])
        self.post(0, "solo", 400, game="puzzle", options={"image": "local", "photo": 3})
        self.post(0, "solo-move", id=s["id"], revision=0, move={"a": 0, "b": 1})
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM chat_boards").fetchone()[0], 0)

    def test_hidden_photo_is_not_returned_to_other_viewer(self):
        code, _, raw = self.a.post_multipart(self.path+"/attach", file_field="file", file_bytes=PNG_1PX)
        self.assertEqual(code, 201)
        photo = json.loads(raw)["id"]
        s = self.invite(30, image="photo", photo=photo)["board"]
        self.assertEqual(s["board"]["photo"], photo)
        self.assertEqual(self.b.post_json(f"{self.reverse}/{photo}/delete", {"scope": "me"})[0], 200)
        hidden = self.post(1, "open", id=s["id"])["board"]["board"]
        self.assertNotIn("photo", hidden)
        self.assertEqual(hidden["image"], "journey")
        self.assertEqual(hidden["tiles"], s["board"]["tiles"])
