"""A dormant phone must not leave both lines busy after a missed call."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from threading import Barrier
import unittest

import test_chat_archive as archive


class CallExpiryTests(unittest.TestCase):
    def setUp(self):
        archive.ChatArchiveTests.setUp(self)
        with self.db:
            self.db.executemany("INSERT INTO follows VALUES (?, ?, '2026')",
                                [(self.ids[a], self.ids[b]) for a, b in ((0, 1), (1, 0), (0, 2), (2, 0))])

    def ring(self):
        code, _, body = self.a.post_json("/calls", {"to": "archive1"})
        self.assertEqual(code, 201, body)
        return json.loads(body)["id"]

    def age(self, call):
        stamp = datetime.now(timezone.utc) - timedelta(seconds=70)
        with self.db:
            self.db.execute("UPDATE calls SET created_at=? WHERE id=?",
                            (stamp.isoformat(timespec="seconds"), call))

    def test_caller_poll_expires_ring_without_recipient(self):
        call = self.ring()
        self.age(call)
        status = self.a.request("GET", f"/calls/{call}")[2]
        self.assertEqual(json.loads(status)["status"], "missed")
        self.assertIsNotNone(self.db.execute("SELECT ended_at FROM calls WHERE id=?", (call,)).fetchone()[0])

    def test_redial_after_both_phones_slept(self):
        call = self.ring()
        self.age(call)
        self.assertNotEqual(self.ring(), call)
        self.assertEqual(self.b.post_json(f"/calls/{call}/accept")[0], 400)
        self.assertEqual(self.db.execute("SELECT status FROM calls WHERE id=?", (call,)).fetchone()[0], "missed")

    def test_history_does_not_show_infinite_ringing(self):
        call = self.ring()
        self.age(call)
        self.assertIn("пропущено", self.a.request("GET", "/calls")[2])

    def test_late_answer_cannot_revive_expired_ring(self):
        call = self.ring()
        self.age(call)
        self.assertEqual(self.b.post_json(f"/calls/{call}/accept")[0], 400)
        self.assertEqual(self.db.execute("SELECT status, answered_at FROM calls WHERE id=?", (call,)).fetchone(),
                         ("missed", None))

    def test_active_call_is_not_a_stale_ring(self):
        call = self.ring()
        self.assertEqual(self.b.post_json(f"/calls/{call}/accept")[0], 200)
        self.age(call)
        self.assertEqual(self.c.post_json("/calls", {"to": "archive0"})[0], 409)
        self.assertEqual(json.loads(self.a.request("GET", f"/calls/{call}")[2])["status"], "accepted")

    def test_competing_starts_only_reserve_the_line_once(self):
        ready = Barrier(2)

        def dial(client):
            csrf = client.csrf()
            ready.wait(timeout=5)
            return client.request("POST", "/calls", json_body={"to": "archive0"},
                                  headers={"X-CSRF-Token": csrf})[0]

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(dial, (self.b, self.c))), [201, 409])

    def test_only_one_of_two_tabs_can_answer(self):
        call = self.ring()
        headers = {"X-CSRF-Token": self.b.csrf()}
        ready = Barrier(2)

        def answer(_):
            ready.wait(timeout=5)
            return self.b.request("POST", f"/calls/{call}/accept", json_body={}, headers=headers)[0]

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(answer, range(2))), [200, 400])
