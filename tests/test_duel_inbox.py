"""Silent game invitations and read-only best-shot playback over HTTP."""
import json
from pathlib import Path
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

    def inbox(self, client):
        status, _, body = client.request("GET", "/messages")
        self.assertEqual(status, 200)
        self.assertNotIn("data-match-", body)
        return body

    def test_games_do_not_add_shortcuts_in_any_state(self):
        mid = self.invite(1)
        with sqlite3.connect(self.db) as db:
            db.executemany("""INSERT INTO messages(sender_id,recipient_id,body,created_at)
                SELECT sender_id,recipient_id,?,created_at FROM messages WHERE id=?""",
                           [(f"Follow-up {n}", mid) for n in range(105)])
        self.assertNotIn(f'id="msg-{mid}"', self.a.request("GET", "/messages/player1")[2])
        self.inbox(self.b)
        self.play(self.a, mid, [[-200]])
        self.inbox(self.a)
        self.play(self.b, mid, [[-1000]])
        self.inbox(self.b)
        self.inbox(self.a)
        for client in (self.a, self.b):
            for mine in (True, False):
                self.duel(client, "replay", 409, id=mid, mine=mine)
        for i, shot in enumerate(([-1000, 12, 180], [1000]), 1):
            self.duel(self.a, "shot", id=mid, index=i, shot=shot)
        for client in (self.a, self.b):
            self.assertIn("Follow-up 104", self.inbox(client))
        self.inbox(self.other)
        second = self.duel(self.b, "invite", 201, rematch=mid, client_message_id="again")["id"]
        self.inbox(self.a)
        self.duel(self.a, "close", id=second)
        self.inbox(self.a)
        self.duel(self.b, "replay", 409, id=second, mine=True)

    def test_finished_games_never_resurface_on_later_inbox_updates(self):
        for key in ("first", "next"):
            mid = self.invite(1, key)
            self.inbox(self.b)
            for client in (self.a, self.b):
                self.play(client, mid, [[-1000]])
            self.inbox(self.b)
            self.assertEqual(self.a.post_json("/messages/player1", {"body": key})[0], 201)
            for client in (self.a, self.b):
                self.inbox(client)
                self.assertEqual(self.duel(client, "replay", id=mid, mine=True)["replay"]["id"], mid)

    def test_game_invites_do_not_notify_or_fake_reads(self):
        ids = [self.invite(1)]
        for kind, extra in (("four", {}), ("board", {"game":"puzzle", "options":{}})):
            code, _, raw = self.a.post_json(f"/messages/player1/{kind}",
                {"action":"invite", "client_message_id":kind, **extra})
            self.assertEqual(code, 201, raw)
            ids.append(json.loads(raw)["id"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM notifications WHERE kind='message'").fetchone()[0], 0)
            # Simulate a pre-update alert without changing the user's read state.
            db.execute("""INSERT INTO notifications(user_id,actor_id,kind,message_id,created_at)
                SELECT recipient_id,sender_id,'message',id,created_at FROM messages WHERE id=?""", (ids[0],))

        def check_counts(expected):
            result = json.loads(self.b.request("GET", "/api/poll")[2])
            for key in ("unread_messages", "unread_notifications", "unread_total"):
                self.assertEqual(result[key], expected, key)
            alerts = json.loads(self.b.request("GET", "/api/v1/notifications")[2])["data"]
            self.assertEqual(len(alerts), expected)
            row = self.inbox(self.b).split('href="/messages/player0"', 1)[1].split('</a>', 1)[0]
            self.assertEqual('class="badge"' in row, bool(expected))
            if expected:
                self.assertIn(f'class="badge">{expected}</span>', row)

        check_counts(0)
        # A real DM with identical text still notifies.
        self.assertEqual(self.a.post_json("/messages/player1", {"body":social_app.pearl_duels.TITLE})[0], 201)
        check_counts(1)
        with sqlite3.connect(self.db) as db:
            for mid in ids:
                self.assertIsNone(db.execute("SELECT read_at FROM messages WHERE id=?", (mid,)).fetchone()[0])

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
        self.inbox(self.a)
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
            self.inbox(client)
            self.duel(client, "replay", 403, id=mid, mine=True)
        self.assertEqual(self.a.post_json("/users/player1/block")[0], 200)
        self.assertEqual(self.a.post_json(f"/messages/player1/{mid}/delete")[0], 200)
        self.inbox(self.b)
        self.duel(self.b, "replay", 404, id=mid, mine=False)
        expired = self.invite(0, "next")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE pearl_duels SET expires=1 WHERE message_id=?", (expired,))
        self.inbox(self.b)
        self.duel(self.a, "replay", 409, id=expired, mine=True)


if __name__ == "__main__":
    unittest.main()
