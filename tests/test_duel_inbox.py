"""Private inbox shortcuts and read-only best-shot playback over HTTP."""
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import threading
import unittest

from test_app import Client, social_app


class DuelInboxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "inbox.db")
        server = social_app.make_server("127.0.0.1", 0, self.db, str(Path(tmp.name) / "media"))
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .05}, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.a, self.b, self.other = (Client(server.server_port) for _ in range(3))
        for i, client in enumerate((self.a, self.b, self.other)):
            status, _, body = client.request("POST", "/register", data={
                "username": f"player{i}", "display_name": f"Player {i}", "password": "test-duel-only",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})
            self.assertEqual(status, 303, body)

    def duel(self, client, action, expected=200, **data):
        peer = "player0" if client is self.b else "player1"
        status, headers, raw = client.post_json(f"/messages/{peer}/duel", dict(data, action=action))
        self.assertEqual(status, expected, raw)
        self.assertIn("no-store", headers["cache-control"][0])
        response = json.loads(raw)
        if status >= 400:
            self.assertNotIn("replay", response)
        return response

    def invite(self, reef, key="first"):
        mid = self.duel(self.a, "invite", 201, client_message_id=key)["id"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE pearl_duels SET reef=? WHERE message_id=?", (reef, mid))
        return mid

    def play(self, client, mid, shots):
        for i, shot in enumerate(shots):
            self.duel(client, "shot", id=mid, index=i, shot=shot)

    def shortcuts(self, client):
        status, _, body = client.request("GET", "/messages")
        self.assertEqual(status, 200)
        links = {}
        for tag in re.findall(r'<a\b[^>]+data-match-id="[^"]+"[^>]*>', body):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
            self.assertTrue(0 < int(attrs["data-match-left"]) <= 86400)
            self.assertEqual({k for k in attrs if k.startswith("data-match-")},
                             {"data-match-id", "data-match-state", "data-match-left"})
            links[attrs["href"]] = (int(attrs["data-match-id"]), attrs["data-match-state"])
        return links

    def test_shortcut_per_participant_survives_a_long_chat(self):
        mid = self.invite(1)
        with sqlite3.connect(self.db) as db:
            db.executemany("""INSERT INTO messages(sender_id,recipient_id,body,created_at)
                SELECT sender_id,recipient_id,?,created_at FROM messages WHERE id=?""",
                           [(f"Follow-up {n}", mid) for n in range(105)])
        self.assertNotIn(f'id="msg-{mid}"', self.a.request("GET", "/messages/player1")[2])
        self.assertEqual(self.shortcuts(self.b), {"/messages/player0": (mid, "ready")})
        self.play(self.a, mid, [[-200]])
        self.assertEqual(self.shortcuts(self.a), {"/messages/player1": (mid, "continue")})
        self.play(self.b, mid, [[-1000]])
        self.assertEqual(self.shortcuts(self.b), {"/messages/player0": (mid, "waiting")})
        self.assertEqual(self.shortcuts(self.a), {"/messages/player1": (mid, "continue")})
        for client in (self.a, self.b):
            for mine in (True, False):
                self.duel(client, "replay", 409, id=mid, mine=mine)
        for i, shot in enumerate(([-1000, 12, 180], [1000]), 1):
            self.duel(self.a, "shot", id=mid, index=i, shot=shot)
        self.assertEqual(self.shortcuts(self.a), {"/messages/player1": (mid, "result")})
        self.assertEqual(self.shortcuts(self.b), {"/messages/player0": (mid, "result")})
        self.assertEqual(self.shortcuts(self.other), {})
        second = self.duel(self.b, "invite", 201, rematch=mid, client_message_id="again")["id"]
        self.assertEqual(self.shortcuts(self.a), {"/messages/player1": (second, "ready")})
        self.duel(self.a, "close", id=second)
        self.assertEqual(self.shortcuts(self.a), {})
        self.duel(self.b, "replay", 409, id=second, mine=True)

    def test_verified_highlights_are_read_only_and_perspective_correct(self):
        mid = self.invite(1)
        # 10, 220, 205. Clearing the board gives 150 extra, outside shot scoring.
        self.play(self.a, mid, [[-200], [-1000, 12, 180], [1000]])
        self.play(self.b, mid, [[-1000]])

        def snapshot():
            with sqlite3.connect(self.db) as db:
                return [db.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
                        for table in ("pearl_duels", "dm_changes", "messages", "notifications", "wallets")]

        before = snapshot()
        for client in (self.a, self.b):
            for mine in (True, False):
                clip = self.duel(client, "replay", id=mid, mine=mine, index=99, gain=999)["replay"]
                expected = (dict(index=1, gain=220, hits=2, shots=[[-200], [-1000, 12, 180]], peer="Player 0")
                            if (client is self.a) == mine else
                            dict(index=0, gain=665, hits=4, shots=[[-1000]], peer="Player 1"))
                self.assertEqual(clip, dict(expected, id=mid, reef=1, mine=mine, look="natural"))
        self.assertEqual(snapshot(), before)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE pearl_duels SET expires=1 WHERE message_id=?", (mid,))
        self.assertEqual(self.shortcuts(self.a), {})
        self.duel(self.a, "replay", id=mid, mine=False)

    def test_ties_prefer_more_pearls_then_the_earliest_shot(self):
        mid = self.invite(0)
        self.play(self.a, mid, [[-200], [-300, 12, 180], [600], [1100], [-600]])
        self.play(self.b, mid, [[-900], [500, 12, 180], [800], [500], [-1200], [0]])
        for client, index in ((self.a, 0), (self.b, 5)):
            clip = self.duel(client, "replay", id=mid, mine=True)["replay"]
            self.assertEqual((clip["index"], clip["gain"], clip["hits"]), (index, 50, 1))

    def test_replay_permissions_and_invalidation(self):
        mid = self.invite(1)
        for client in (self.a, self.b):
            self.play(client, mid, [[-1000]])
        self.duel(self.other, "replay", 404, id=mid, mine=False)
        for fields in ({}, {"id": mid}, {"id": mid, "mine": 1}, {"id": mid, "mine": "false"},
                       {"id": True, "mine": False}, {"id": str(mid), "mine": True}):
            self.duel(self.b, "replay", 400, **fields)
        self.assertEqual(self.a.post_json("/messages/player1/duel", {
            "action": "replay", "id": mid, "mine": False}, csrf=False)[0], 403)
        self.assertEqual(self.a.post_json("/users/player1/block")[0], 200)
        for client in (self.a, self.b):
            self.assertEqual(self.shortcuts(client), {})
            self.duel(client, "replay", 403, id=mid, mine=True)
        self.assertEqual(self.a.post_json("/users/player1/block")[0], 200)
        self.assertEqual(self.a.post_json(f"/messages/player1/{mid}/delete")[0], 200)
        self.assertEqual(self.shortcuts(self.b), {})
        self.duel(self.b, "replay", 404, id=mid, mine=False)
        expired = self.invite(0, "next")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE pearl_duels SET expires=1 WHERE message_id=?", (expired,))
        self.assertEqual(self.shortcuts(self.b), {})
        self.duel(self.a, "replay", 409, id=expired, mine=True)


if __name__ == "__main__":
    unittest.main()
