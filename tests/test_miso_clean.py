"""Server-side Miso cleanliness: a real need next to food/energy/mood.

Stage 1, action 3 of the pet plan: cleanliness used to live only in a
device's localStorage (bathAt, device clock). It now fades on the server
clock (-1 per 30 minutes, faster after food and play, floor of 20), the
bath is a server care action, and the server wish can ask for a bath.
The device value remains only a display cache; a bath grants no
currency, XP or care day, exactly as the local bath never did.
"""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app


class MisoCleanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "clean.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash, created_at)"
            " VALUES('clean_owner', 'Owner', 'x', '2031-01-01T00:00:00+00:00')")
        self.uid = cur.lastrowid
        self.conn.commit()
        self.stamp = 1_900_000_000

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed(self, food=65, energy=75, mood=70, clean=80, sleep_until=0,
             updated_at=None):
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,wins,revision,"
            "updated_at,sleep_until) VALUES(?,?,?,?,?,0,0,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET food=excluded.food,"
            "energy=excluded.energy,mood=excluded.mood,clean=excluded.clean,"
            "updated_at=excluded.updated_at,sleep_until=excluded.sleep_until",
            (self.uid, food, energy, mood, clean,
             self.stamp if updated_at is None else updated_at, sleep_until))
        self.conn.commit()
        return social_app.miso_state(self.conn, self.uid, self.stamp)

    def test_new_pet_starts_neutral_clean(self):
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["clean"], 80)
        self.assertEqual(pet["wish"]["kind"], "content")

    def test_cleanliness_fades_one_per_half_hour(self):
        pet = self.seed(clean=100, updated_at=self.stamp - 10 * 3600)
        self.assertEqual(pet["clean"], 80)

    def test_cleanliness_never_drops_below_floor(self):
        pet = self.seed(clean=30, updated_at=self.stamp - 100 * 3600)
        self.assertEqual(pet["clean"], 20)

    def test_grubby_pet_wishes_for_a_bath(self):
        pet = self.seed(food=100, energy=100, mood=100, clean=50,
                        updated_at=self.stamp - 10 * 3600)
        self.assertEqual(pet["clean"], 30)
        self.assertEqual(pet["wish"]["kind"], "bath")
        self.assertEqual(pet["wish"]["action"], "bath")
        self.assertEqual(pet["wish"]["ua"], "Місо хоче купатись")

    def test_bath_wish_priority_after_eat_and_sleep(self):
        pet = self.seed(food=30, clean=30)
        self.assertEqual(pet["wish"]["kind"], "eat")
        pet = self.seed(food=80, energy=20, clean=30)
        self.assertEqual(pet["wish"]["kind"], "sleep")
        # Bath still outranks play: hygiene before fun, per the brief.
        pet = self.seed(food=80, energy=80, mood=40, clean=30)
        self.assertEqual(pet["wish"]["kind"], "bath")

    def test_feed_and_play_grub_the_coat_faster(self):
        pet = self.seed(clean=80)
        social_app.care_for_miso(self.conn, self.uid, pet, "feed", self.stamp)
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["clean"], 77)
        social_app.care_for_miso(self.conn, self.uid, pet, "play", self.stamp)
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["clean"], 72)

    def test_bath_action_restores_cleanliness_without_rewards(self):
        self.seed(clean=35)
        day = social_app.now_iso()[:10]
        import time
        stamp = int(time.time())
        pet = social_app.miso_state(self.conn, self.uid, stamp)
        result = social_app.apply_daily(
            self.conn, self.uid,
            {"action": "bath", "day": day, "revision": pet["revision"]})
        self.assertTrue(result["ok"])
        self.assertEqual(result["earned"], 0)
        self.assertEqual(result["pet"]["clean"], 100)
        # A second bath while spotless is a replay, not another wash.
        again = social_app.apply_daily(
            self.conn, self.uid,
            {"action": "bath", "day": day,
             "revision": result["pet"]["revision"]})
        self.assertTrue(again.get("replay"))
        # A stale revision changes nothing.
        stale = social_app.apply_daily(
            self.conn, self.uid,
            {"action": "bath", "day": day, "revision": 999})
        self.assertTrue(stale.get("stale"))

    def test_bath_blocked_while_sleeping(self):
        import time
        stamp = int(time.time())
        self.seed(clean=35, sleep_until=stamp + 300)
        day = social_app.now_iso()[:10]
        pet = social_app.miso_state(self.conn, self.uid, stamp)
        result = social_app.apply_daily(
            self.conn, self.uid,
            {"action": "bath", "day": day, "revision": pet["revision"]})
        self.assertTrue(result.get("replay"))
        self.assertLess(result["pet"]["clean"], 100)

    def test_old_database_gains_clean_column_with_neutral_start(self):
        legacy = str(Path(self.tmp.name) / "legacy.db")
        raw = sqlite3.connect(legacy)
        raw.execute(
            "CREATE TABLE world_miso ("
            " user_id INTEGER PRIMARY KEY, food INTEGER NOT NULL,"
            " energy INTEGER NOT NULL, mood INTEGER NOT NULL,"
            " wins INTEGER NOT NULL, revision INTEGER NOT NULL,"
            " updated_at INTEGER NOT NULL, sleep_until INTEGER NOT NULL)")
        raw.execute(
            "INSERT INTO world_miso VALUES(1, 65, 75, 70, 0, 0, ?, 0)",
            (self.stamp,))
        raw.commit()
        raw.close()
        social_app.init_db(legacy)
        conn = social_app.connect(legacy)
        try:
            pet = social_app.miso_state(conn, 1, self.stamp)
        finally:
            conn.close()
        self.assertEqual(pet["clean"], 80)


if __name__ == "__main__":
    unittest.main()
