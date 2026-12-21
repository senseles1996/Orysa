"""HTTP integration for chat invitations, resume, shared results and privacy."""
import html
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sqlite3
import tempfile
import threading
import unittest

from test_app import Client, social_app
from duel_physics import replay


class DuelChatTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "duels.db")
        server = social_app.make_server("127.0.0.1", 0, self.db, str(Path(tmp.name) / "media"))
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        self.port = server.server_port
        self.a, self.b, self.c = (Client(self.port) for _ in range(3))
        for i, client in enumerate((self.a, self.b, self.c)):
            code, _, body = client.request("POST", "/register", data={
                "username": f"diver{i}", "display_name": f"Diver {i}", "password": "duel-test-only",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})
            self.assertEqual(code, 303, body)

    def duel(self, client, action="open", code=200, peer=None, **fields):
        target = peer or ("diver0" if client is self.b else "diver1")
        status, headers, response = client.post_json(f"/messages/{target}/duel", dict(fields, action=action))
        self.assertEqual(status, code, response)
        self.assertIn("no-store", headers["cache-control"][0])
        return json.loads(response)

    def invite(self, key="round-1"):
        return self.duel(self.a, "invite", 201, client_message_id=key)["state"]

    def poll(self, after=0, revision=0):
        code, _, raw = self.b.request("GET", f"/messages/diver0/poll?after={after}&revision={revision}")
        self.assertEqual(code, 200)
        return json.loads(raw)

    def cards(self, peer="diver0"):
        code, _, page = self.b.request("GET", f"/messages/{peer}")
        self.assertEqual(code, 200)
        return json.loads(html.unescape(re.search(r'data-duels="([^"]*)"', page)[1]))

    def test_dm_permissions_and_invalid_invites(self):
        self.duel(Client(self.port), code=401)
        payload = {"action": "invite", "client_message_id": "round"}
        self.assertEqual(self.a.post_json("/messages/diver1/duel", payload, csrf=False)[0], 403)
        for peer in ("diver0", "orysa_assistant", "no_such_peer"):
            self.duel(self.a, peer=peer, code=403, **payload)
        for key in ("", "a" * 97, True, "bad/key"):
            self.duel(self.a, "invite", 400, client_message_id=key)
        for invalid in (0, 2**63, True, "1"):
            self.duel(self.a, "open", 400, id=invalid)
            self.duel(self.a, "invite", 400, rematch=invalid, client_message_id="bad-id")
        self.duel(self.a, "award", 400)
        self.assertIsNone(self.duel(self.a)["state"])
        mid = self.invite()["id"]
        for action in ("open", "close", "shot"):
            self.duel(self.c, action, 404, id=mid, index=0, shot=[0])
        self.duel(self.c, "invite", 404, rematch=mid, client_message_id="stranger")
        self.assertEqual(self.cards("diver2"), [])
        self.assertEqual(self.a.post_json(f"/messages/diver1/{mid}/edit", {"body": "Other game"})[0], 403)
        self.assertEqual(self.b.post_json(f"/messages/diver0/{mid}/delete")[0], 403)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE users SET age_band='13-15' WHERE username='diver2'")
            db.execute("UPDATE users SET restricted_until='2999-01-01' WHERE username='diver0'")
        self.duel(self.b, "invite", 403, peer="diver2", client_message_id="minor")
        self.duel(self.a, "shot", 403, id=mid, index=0, shot=[0])

    def test_plain_message_cannot_be_used_as_duel(self):
        code, _, response = self.a.post_json("/messages/diver1", {
            "body": social_app.pearl_duels.TITLE, "client_message_id": "round-1"})
        self.assertEqual(code, 201, response)
        mid = json.loads(response)["id"]
        self.assertEqual(self.cards(), [])
        self.assertEqual(self.poll()["duels"], [])
        self.duel(self.b, "open", 404, id=mid)
        # Text and invitations use separate idempotency scopes.
        self.assertNotEqual(self.invite()["id"], mid)

    def test_concurrent_invites_lost_ack_and_simultaneous_shots(self):
        # Two independent browsers can race for the same card or shot index.
        def issue(client):
            return client.post_json("/messages/diver0/duel" if client is self.b else "/messages/diver1/duel",
                                    {"action": "invite", "client_message_id": "same-key"})
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(issue, (self.a, self.b)))
        self.assertEqual(sorted(r[0] for r in replies), [200, 201])
        mid = json.loads(replies[0][2])["id"]
        self.assertEqual(json.loads(replies[1][2])["id"], mid)
        for client in (self.a, self.b):
            response = self.duel(client, "invite", client_message_id="same-key")
            self.assertTrue(response["replayed"])
            self.assertEqual(response["id"], mid)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM messages WHERE id=?", (mid,)).fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM notifications WHERE message_id=?", (mid,)).fetchone()[0], 1)
        self.assertEqual(len(self.cards()), 1)
        other = Client(self.port)
        other.cookies = self.a.cookies.copy()
        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(self.duel, c, "shot", id=mid, index=0, shot=s)
                       for c, s in ((self.a, [0]), (other, [200]))]
            states = [result.result()["state"] for result in pending]
        self.assertEqual(states[0]["shots"], states[1]["shots"])
        self.assertEqual(states[0]["mine"]["used"], 1)
        resumed = self.duel(other)["state"]
        self.assertIn(resumed["shots"], ([[0]], [[200]]))
        self.assertEqual(resumed["mine"], replay(resumed["reef"], resumed["shots"]))
        self.assertEqual(resumed["revision"], 1)

    def test_only_verified_shots_are_recorded(self):
        match = self.invite()
        mid = match["id"]
        for index, shot, code in [(False, [0], 400), (6, [0], 400), (1, [0], 409),
                                  (0, [False], 400), (0, [0, 1199, 1], 400), (0, [0, 11, 362], 400),
                                  (0, [1500], 400), (0, None, 400)]:
            self.duel(self.a, "shot", code, id=mid, shot=shot, index=index)
        self.assertEqual(self.duel(self.a)["state"]["shots"], [])
        saved = self.duel(self.a, "shot", id=mid, index=0, shot=[0, 12, 65],
                          score=999999, done=True, pearls=999, reef=5, look="aurora")["state"]
        self.assertEqual(saved["mine"], replay(match["reef"], [[0, 12, 65]]))
        self.assertEqual(saved["look"], "natural")
        self.assertEqual(self.duel(self.a, "shot", id=mid, index=0, shot=[0, 12, 65])["state"]["revision"], 1)
        self.assertEqual(self.duel(self.b)["state"]["shots"], [])

    def test_no_extra_shots_after_early_clear(self):
        mid = self.invite()["id"]
        # On the second reef one well aimed launch collects all four pearls.
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE pearl_duels SET reef=1 WHERE message_id=?", (mid,))
        won = self.duel(self.a, "shot", id=mid, index=0, shot=[-1000])["state"]
        self.assertEqual(won["mine"], {"score": 915, "used": 1, "pearls": 4, "done": True})
        self.assertEqual(self.duel(self.b)["state"]["other"], {"done": True})
        self.duel(self.a, "shot", 409, id=mid, index=1, shot=[-1000])
        self.assertEqual(self.duel(self.a)["state"]["revision"], 1)

    def test_card_updates_and_rematch_without_rewards(self):
        def balances():
            states = [json.loads(c.post_json("/world/daily", {"action": "state"})[2]) for c in (self.a, self.b)]
            return [(s["balance"], s["journey"], s["wardrobes"], s["played"]) for s in states]

        before = balances()
        match = self.invite()
        mid = match["id"]
        self.assertEqual(match["expires"] - match["now"], 86400)
        first = self.poll()
        self.assertEqual([m["id"] for m in first["messages"]], [mid])
        self.assertEqual(first["duels"][0]["reef"], match["reef"])
        self.assertFalse(first["duels"][0]["sent"])
        self.assertNotIn("shots", first["duels"][0])
        for i in range(6):
            saved = self.duel(self.a, "shot", id=mid, index=i, shot=[0])["state"]
        self.assertTrue(saved["mine"]["done"])
        self.assertEqual(saved["status"], "active")
        second = self.poll(mid, first["revision"])
        self.assertEqual(second["messages"], [])
        self.assertEqual(second["duels"][0]["other"], {"done": True})
        self.assertEqual(self.cards()[0]["other"], {"done": True})
        self.assertNotIn("shots", self.cards()[0])
        self.assertEqual(self.duel(self.b, id=mid)["state"]["other"], {"done": True})
        self.assertEqual(self.poll(mid, second["revision"])["duels"], [])
        for i in range(6):
            result = self.duel(self.b, "shot", id=mid, index=i, shot=[300])["state"]
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["mine"], replay(match["reef"], [[300]] * 6))
        self.assertEqual(result["other"], replay(match["reef"], [[0]] * 6))
        self.assertEqual(self.duel(self.a, id=mid)["state"]["other"], result["mine"])
        self.assertEqual(self.cards()[0]["other"], result["other"])
        self.assertEqual(self.poll(mid, second["revision"])["duels"][0]["status"], "complete")
        self.assertIsNone(self.duel(self.b)["state"])
        self.assertEqual(self.duel(self.a, "shot", id=mid, shot=[0], index=5)["state"]["status"], "complete")
        new = self.duel(self.b, "invite", 201, rematch=mid, client_message_id="again")["state"]
        self.assertNotEqual(new["id"], mid)
        self.assertNotEqual(new["reef"], match["reef"])
        self.assertEqual(self.duel(self.a, id=mid)["state"]["status"], "complete")
        self.assertEqual(before, balances())

    def test_expiry_close_block_delete(self):
        mid = self.invite()["id"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE pearl_duels SET expires=1 WHERE message_id=?", (mid,))
        self.assertIsNone(self.duel(self.b)["state"])
        self.assertEqual(self.cards()[0]["status"], "expired")
        self.duel(self.a, "shot", 409, id=mid, index=0, shot=[0])
        self.duel(self.b, "invite", 409, rematch=mid, client_message_id="expired-retry")
        second = self.invite("second")["id"]
        self.assertEqual(self.duel(self.b, "close", id=second)["state"]["status"], "closed")
        self.duel(self.a, "shot", 409, id=second, index=0, shot=[0])
        third = self.invite("third")["id"]
        self.assertEqual(self.duel(self.b, "invite", client_message_id="overlap")["id"], third)
        self.duel(self.a, "close", id=second)
        self.assertEqual(self.duel(self.a)["id"], third)
        self.assertEqual(self.b.post_json("/users/diver0/block")[0], 200)
        self.duel(self.a, "shot", 403, id=third, index=0, shot=[0])
        self.duel(self.b, "open", 403, id=third)
        self.assertEqual(self.b.post_json("/users/diver0/block")[0], 200)
        self.assertEqual(self.duel(self.a, id=third)["state"]["status"], "closed")
        revision = self.poll()["revision"]
        self.assertEqual(self.a.post_json(f"/messages/diver1/{third}/delete")[0], 200)
        deleted = self.poll(third, revision)
        self.assertEqual(deleted["duels"], [])
        self.assertEqual([m["id"] for m in deleted["changes"] if m["deleted"]], [third])
        self.duel(self.b, "open", 404, id=third)
        self.duel(self.a, "invite", 409, client_message_id="third")
        self.duel(self.b, "invite", 409, client_message_id="overlap")
        self.assertNotIn(third, [card["id"] for card in self.cards()])
        self.assertIsNone(self.duel(self.b)["state"])

    def test_account_removal_only_erases_matches_with_that_peer(self):
        mid = self.invite()["id"]
        self.duel(self.b, "shot", id=mid, index=0, shot=[0])
        self.duel(self.b, "invite", client_message_id="round-1")
        other = self.duel(self.a, "invite", 201, peer="diver2", client_message_id="round-1")
        code, _, response = self.b.post_json("/settings/delete-account", {
            "confirm_username": "diver1", "password": "duel-test-only"})
        self.assertEqual(code, 200, response)
        self.duel(self.a, "open", 403, id=mid)
        self.assertEqual(self.duel(self.a, peer="diver2")["id"], other["id"])
        with sqlite3.connect(self.db) as db:
            self.assertIsNone(db.execute("SELECT 1 FROM pearl_duels WHERE message_id=?", (mid,)).fetchone())
            self.assertIsNone(db.execute("SELECT 1 FROM message_requests WHERE message_id=?", (mid,)).fetchone())


if __name__ == "__main__":
    unittest.main()
