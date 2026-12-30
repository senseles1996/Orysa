"""Owner-only aggregate DM metrics, independent of WMEU and D7."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

from test_app import Client, social_app


DAY = 86400
NOW = datetime(2026, 3, 3, 17, 15, tzinfo=timezone.utc)


class SocialReturnTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "metrics.db")
        social_app.init_db(self.path)
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.started = {}

    def member(self, age=7 * DAY, *, band="18+", admin=0, ai=0, assistant=0):
        start = NOW - timedelta(seconds=age)
        uid = self.db.execute(
            """INSERT INTO users(username, display_name, password_hash, created_at,
                                 age_band, is_admin, is_ai, is_assistant)
               VALUES (?, 'private-name', '', ?, ?, ?, ?, ?)""",
            (f"member{len(self.started)}", start.isoformat(), band, admin, ai, assistant)
        ).lastrowid
        self.started[uid] = start
        return uid

    def exchange(self, member, peer, sent, received):
        for sender, recipient, offset in ((member, peer, sent), (peer, member, received)):
            stamp = self.started[member] + timedelta(seconds=offset)
            self.db.execute(
                """INSERT INTO messages(sender_id, recipient_id, body, created_at)
                   VALUES (?, ?, 'private-content', ?)""",
                (sender, recipient, stamp.isoformat()))

    def stats(self):
        return social_app.SocialHandler._social_return(self.db, NOW.isoformat())

    def test_same_peer_two_way_bins_no_day_one_requirement(self):
        a, b, c, d, e = [self.member() for _ in range(5)]
        x, y = self.member(31 * DAY), self.member(32 * DAY)
        for peer in (x, y):  # Multiple peers count once per person.
            self.exchange(a, peer, 0, DAY - 1)
            self.exchange(a, peer, DAY + 5, DAY)
        self.exchange(b, x, DAY, DAY + 1)
        self.exchange(b, x, 7 * DAY - 2, 7 * DAY - 1)
        self.exchange(c, x, 10, 20)
        self.exchange(c, y, DAY, DAY + 1)
        self.exchange(d, x, DAY - 1, DAY)  # Opposite directions in different bins.
        self.exchange(d, y, DAY, DAY - 1)
        self.exchange(e, x, 0, 1)
        self.exchange(e, x, 2, 3)
        self.exchange(e, x, -2, -1)
        self.exchange(e, x, 7 * DAY, 7 * DAY + 1)
        self.assertEqual(self.stats(), ("3 з 5 (60,0%)", "2 з 5 (40,0%)"))

    def test_maturity_and_privacy_thresholds_are_independent(self):
        for _ in range(4):
            self.member(30 * DAY)
        self.member(30 * DAY + 1)
        self.member(DAY - 1)
        self.assertEqual(self.stats(), ("Недостатньо даних",) * 2)
        self.member(DAY)
        self.member(7 * DAY - 1)
        self.assertEqual(self.stats(), ("0 з 6 (0,0%)", "Недостатньо даних"))
        self.member(7 * DAY)
        self.assertEqual(self.stats(), ("0 з 7 (0,0%)", "0 з 5 (0,0%)"))

    def test_no_private_content_or_writes_and_both_parties_must_qualify(self):
        people = [self.member() for _ in range(5)]
        for peer in (self.member(band="16-17"), self.member(admin=1),
                     self.member(ai=1), self.member(assistant=1)):
            self.exchange(people[0], peer, 0, 10)
            self.exchange(people[0], peer, DAY, DAY + 10)
        self.exchange(people[1], people[2], 0, 1)
        self.db.commit()

        def metadata_only(action, table, column, *_):
            if action == sqlite3.SQLITE_READ:
                allowed = {"cohort": {""},  # COUNT(*) on the registration CTE
                           "users": {"id", "age_band", "is_admin", "is_ai", "is_assistant", "created_at"},
                           "messages": {"sender_id", "recipient_id", "created_at"}}
                if column not in allowed.get(table, set()):
                    return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        self.db.execute("PRAGMA query_only = ON")
        self.db.set_authorizer(metadata_only)
        self.assertEqual(self.stats(), ("2 з 5 (40,0%)", "0 з 5 (0,0%)"))

    def test_budget_exhaustion_shows_no_partial_result_and_restores_connection(self):
        for _ in range(600):
            self.member()
        self.db.commit()
        with patch.object(social_app, "time") as clock:
            clock.monotonic.side_effect = [0, 1]
            self.assertEqual(self.stats(), ("Час підрахунку вичерпано",) * 2)
            self.db.execute("SELECT COUNT(*) FROM users CROSS JOIN users").fetchone()

    def test_dashboard_access_and_no_private_details(self):
        server = social_app.make_server("127.0.0.1", 0, self.path)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        client = Client(server.server_port)
        self.assertEqual(client.request("POST", "/register", data={
            "username": "operator", "display_name": "Operator", "password": "password-123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0], 303)
        self.assertEqual(client.request("GET", "/owner/metrics")[0], 403)
        with self.db:
            self.db.execute("UPDATE users SET is_admin=1 WHERE username='operator'")
            people = [self.member() for _ in range(5)]
            self.exchange(people[0], people[1], 0, 5)
        with patch.object(social_app, "now_iso", return_value=NOW.isoformat()):
            status, _, body = client.request("GET", "/owner/metrics")
        self.assertEqual(status, 200)
        self.assertIn('id="social-return"', body)
        self.assertIn("2 з 5 (40,0%)", body)
        self.assertIn("0 з 5 (0,0%)", body)
        self.assertNotIn("private-content", body)
        self.assertNotIn("private-name", body)
