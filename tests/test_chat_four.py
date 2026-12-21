"""Real private-game endpoints plus complete gravity and win checks."""
from concurrent.futures import ThreadPoolExecutor
import json
import sqlite3
import unittest

import test_chat_archive as archive
import chat_four


class FourGame(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    path = "/messages/archive1"

    def request(self, player, action, status=200, **kwargs):
        client = [self.a, self.b, self.c][player]
        path = self.path if player == 0 else "/messages/archive0"
        code, _, raw = client.post_json(path + "/four", {"action": action, **kwargs})
        self.assertEqual(code, status, raw)
        return json.loads(raw)

    def invite(self, key="a", **kwargs):
        return self.request(0, "invite", 201, client_message_id=key, **kwargs)["four"]

    def test_opposite_invites_share_one_message_and_retries(self):
        def send(player):
            client, path = (self.a, self.path) if not player else (self.b, "/messages/archive0")
            code, _, raw = client.post_json(path + "/four", {"action":"invite","client_message_id":"round"})
            return code, json.loads(raw)["id"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            a, b = pool.map(send, (0, 1))
        self.assertEqual(sorted((a[0], b[0])), [200, 201])
        self.assertEqual(a[1], b[1])
        self.assertEqual(send(0), (200, a[1]))
        self.assertEqual(send(1), (200, b[1]))
        self.assertEqual(self.db.execute("SELECT count(*) FROM chat_four").fetchone()[0], 1)

    def test_turns_replay_rematch_and_delete(self):
        game = self.invite()
        mid = game["id"]
        self.assertFalse(game["turn"])
        self.request(0, "move", 409, id=mid, revision=0, column=6)
        self.request(0, "invite", 409, client_message_id="early", rematch=mid)
        for invalid in (True, -1, 7, "1", 0.5, None):
            self.request(1, "move", 400, id=mid, revision=0, column=invalid)
        for index, col in enumerate((2, 3, 2, 3, 2, 3, 2)):
            game = self.request(1-index%2, "move", id=mid, revision=index, column=col)["four"]
            if not index:
                self.request(1, "move", 409, id=mid, revision=index, column=4)
                self.request(1, "move", 409, id=mid, revision=1, column=4)
        self.assertEqual(game["result"], "won")
        self.assertEqual(game["win"], [16, 23, 30, 37])
        self.assertEqual(self.request(0, "open")["four"]["result"], "lost")
        replay = self.request(1, "move", id=mid, revision=6, column=2)["four"]
        self.assertEqual(replay["moves"], "2323232")
        self.request(0, "move", 409, id=mid, revision=7, column=4)
        other = self.invite("second", rematch=mid)
        self.assertTrue(other["turn"])
        self.assertNotEqual(other["id"], mid)
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/edit", {"body":"changed"})[0], 403)
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/delete")[0], 200)
        self.request(1, "open", 409, id=mid)
        self.request(0, "invite", 409, client_message_id="a")

    def test_privacy_expiry_and_cancel(self):
        mid = self.invite()["id"]
        self.request(2, "open", 409, id=mid)
        self.request(2, "move", 409, id=mid, column=5, revision=0)
        self.db.row_factory = sqlite3.Row
        args = self.db, *self.ids[:2]
        self.assertIsNone(chat_four.snapshot(*args, mid))
        self.assertEqual(chat_four.cards(*args, [mid], mid), [])
        with self.db:
            self.db.execute("UPDATE chat_four SET expires=1")
        self.assertEqual(self.request(1, "open")["four"]["status"], "expired")
        self.request(1, "move", 409, id=mid, column=0, revision=0)
        next_id = self.invite("again")["id"]
        self.request(1, "close", id=next_id, revision=0)
        self.assertEqual(self.request(0, "open")["four"]["status"], "closed")
        self.request(1, "move", 409, id=next_id, column=1, revision=0)

    def test_full_column_draw_and_all_directions(self):
        self.db.row_factory = sqlite3.Row
        a, b = self.ids[:2]
        def play(order):
            mid = self.db.execute("SELECT max(message_id) FROM chat_four").fetchone()[0]
            for i, c in enumerate(order):
                uid, pid = (a,b) if i%2 else (b,a)
                game = chat_four.change(self.db, uid, pid, 0,
                    dict(action="move", id=mid, revision=i, column=int(c)))
            return game

        mid = self.invite()["id"]
        with self.db:
            play("000000")
            with self.assertRaises(LookupError):
                chat_four.change(self.db,b,a,0,dict(action="move",id=mid,revision=6,column=0))
            chat_four.close_pair(self.db, a, b)
            for order in ("0616263","0112522343343","6554144323323","146660203633536103043506522512202545444111"):
                chat_four.change(self.db, a,b,0,dict(action="invite"))
                game = play(order)
                self.assertEqual(game["status"], "complete")
                self.assertEqual(game["result"], "draw" if len(order)==42 else "won")
