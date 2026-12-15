"""Наступні кроки dir-growth і dir-moderation (2026-12-14):
реферальні набори — фіксований прозорий набір обом дорослим сторонам,
без випадковості й монет, зі стелею антиферми; другий локальний
прохід модерації сірої зони — обфускація (гомогліфи, zero-width,
розтягнуті повтори) не знижує ризик, доброзичливий текст не страждає.
"""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
import moderation  # noqa: E402
from test_app import Client  # noqa: E402


class SecondPassModerationTest(unittest.TestCase):
    def test_homoglyph_threat_is_held(self):
        result = moderation.classify_text("i will kіll you")
        self.assertEqual(result["action"], "hold")
        self.assertIn("threat", result["categories"])
        self.assertIn("другий прохід", result["reasons"])

    def test_zero_width_scam_escalates(self):
        result = moderation.classify_text(
            "fr\u200bee m\u200boney crypto giveaway")
        self.assertGreaterEqual(result["score"], 55)
        self.assertIn("scam", result["categories"])

    def test_benign_text_unaffected(self):
        for text in ("Гарний день, сонце, кава й друзі",
                     "sooo happy today, frieends!",
                     "Дивись, який кіт смішний на фото"):
            result = moderation.classify_text(text)
            self.assertEqual(result["action"], "allow", text)
            self.assertEqual(result["score"], 0, text)

    def test_self_harm_stays_review_not_hold(self):
        result = moderation.classify_text("kill myself")
        self.assertEqual(result["action"], "review")
        self.assertEqual(result["categories"], ["self_harm"])


class ReferralTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def _register(self, username, dob="1990-01-01", ref=""):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "test-password-123",
                  "date_of_birth": dob, "rules_accepted": "1",
                  "ref": ref})
        self.assertEqual(status, 303, body)
        return client

    def _inventory(self, username):
        with social_app.connect(self.db_path) as conn:
            return {(r[0], r[1]) for r in conn.execute(
                "SELECT i.field, i.value FROM inventory i"
                " JOIN users u ON u.id = i.user_id WHERE u.username = ?",
                (username,))}

    def test_both_adults_get_fixed_set(self):
        referrer = self._register("ref_alice")
        status, _, body = referrer.request("GET", "/referrals")
        self.assertEqual(status, 200)
        self.assertIn("/register?ref=ORF-", body)
        with social_app.connect(self.db_path) as conn:
            code = conn.execute(
                "SELECT code FROM referral_codes").fetchone()[0]
        self._register("ref_bob", ref=code)
        for username in ("ref_alice", "ref_bob"):
            items = self._inventory(username)
            for item in social_app.REFERRAL_SET:
                self.assertIn(item, items, username)
        with social_app.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT rewarded FROM referrals").fetchone()
            self.assertEqual(row[0], 1)
            note = conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE kind = 'referral'"
            ).fetchone()[0]
            self.assertEqual(note, 1)

    def test_minor_referred_gets_no_reward(self):
        referrer = self._register("ref_carol")
        referrer.request("GET", "/referrals")
        with social_app.connect(self.db_path) as conn:
            code = conn.execute(
                "SELECT c.code FROM referral_codes c JOIN users u"
                " ON u.id = c.user_id WHERE u.username = 'ref_carol'"
            ).fetchone()[0]
        self._register("ref_kid", dob="2012-01-01", ref=code)
        items = self._inventory("ref_kid")
        for item in social_app.REFERRAL_SET:
            self.assertNotIn(item, items)
        with social_app.connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM referrals r JOIN users u"
                " ON u.id = r.referred_id WHERE u.username = 'ref_kid'"
            ).fetchone()[0]
            self.assertEqual(count, 0)

    def test_unknown_code_is_silent(self):
        self._register("ref_dave", ref="ORF-NOPE0000")
        with social_app.connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM referrals r JOIN users u"
                " ON u.id = r.referred_id WHERE u.username = 'ref_dave'"
            ).fetchone()[0]
            self.assertEqual(count, 0)

    def test_minor_has_no_referral_page_offer(self):
        kid = self._register("ref_minor", dob="2011-06-01")
        status, _, body = kid.request("GET", "/referrals")
        self.assertEqual(status, 200)
        self.assertNotIn("/register?ref=ORF-", body)
        with social_app.connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM referral_codes c JOIN users u"
                " ON u.id = c.user_id WHERE u.username = 'ref_minor'"
            ).fetchone()[0]
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
