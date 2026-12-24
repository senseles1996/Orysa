"""Server-side Miso health and love/trust (Stage 3, actions 6-7).

Health never fades on its own: it only drops through deterministic
colds when cleanliness stays under 30 for over a day AND the owner has
been absent at least 7 days — and even then the floor is 20 and warm
tea heals for free. Love/trust fades slowly (-1 per 6 hours) with a
floor of 30. The first meal and first game each day earn trust.
"""
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app

DAY = 86400


class MisoHealthLoveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "health.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash, created_at)"
            " VALUES('health_owner', 'Owner', 'x', '2031-01-01T00:00:00+00:00')")
        self.uid = cur.lastrowid
        self.conn.commit()
        self.stamp = 1_900_000_000

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed(self, food=65, energy=75, mood=70, clean=80, health=90, love=70,
             sleep_until=0, updated_at=None):
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,health,love,"
            "wins,revision,updated_at,sleep_until) VALUES(?,?,?,?,?,?,?,0,0,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET food=excluded.food,"
            "energy=excluded.energy,mood=excluded.mood,clean=excluded.clean,"
            "health=excluded.health,love=excluded.love,"
            "updated_at=excluded.updated_at,sleep_until=excluded.sleep_until",
            (self.uid, food, energy, mood, clean, health, love,
             self.stamp if updated_at is None else updated_at, sleep_until))
        self.conn.commit()
        return social_app.miso_state(self.conn, self.uid, self.stamp)

    def apply(self, action, pet):
        day = social_app.now_iso()[:10]
        return social_app.apply_daily(
            self.conn, self.uid,
            {"action": action, "day": day, "revision": pet["revision"]})

    # -- базові значення -------------------------------------------------
    def test_new_pet_starts_with_neutral_health_and_love(self):
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["health"], 90)
        self.assertEqual(pet["love"], 70)
        self.assertFalse(pet["sick"])

    # -- любов/довіра ----------------------------------------------------
    def test_love_fades_one_per_six_hours(self):
        pet = self.seed(love=70, updated_at=self.stamp - 12 * 3600)
        self.assertEqual(pet["love"], 68)

    def test_love_never_reaches_zero(self):
        pet = self.seed(love=35, updated_at=self.stamp - 400 * 21600)
        self.assertEqual(pet["love"], social_app.MISO_LOVE_FLOOR)

    def test_low_love_does_not_require_a_gesture(self):
        pet = self.seed(food=100, energy=100, mood=100, clean=100,
                        health=100, love=40)
        self.assertEqual(pet["wish"]["kind"], "content")
        self.assertIsNone(pet["wish"]["action"])
        self.assertEqual(self.seed(mood=40, love=35)["wish"]["action"], "play")

    def test_first_meal_and_game_build_love_once_per_day(self):
        self.seed(love=50)
        for offset, action, expected in [(0, "feed", 54), (0, "play", 58),
                                         (0, "fetch", 58), (0, "bath", 58),
                                         (DAY, "feed", 58), (DAY, "play", 62)]:
            # One point fades per six hours. A new day also resets credit.
            stamp = self.stamp + offset
            pet = social_app.miso_state(self.conn, self.uid, stamp)
            social_app.care_for_miso(self.conn, self.uid, pet, action, stamp)
            self.assertEqual(social_app.miso_state(
                self.conn, self.uid, stamp)["love"], expected, action)

    def test_love_capped_at_100(self):
        pet = self.seed(love=99)
        social_app.care_for_miso(self.conn, self.uid, pet, "play", self.stamp)
        state = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(state["love"], 100)

    def test_old_gestures_have_no_effect_while_awake_or_asleep(self):
        for until in (0, self.stamp + 300):
            pet = self.seed(sleep_until=until)
            before = self.conn.total_changes
            for action in ("pet", "cuddle"):
                self.assertIsNone(self.apply(action, pet))
                social_app.care_for_miso(self.conn, self.uid, pet, action, self.stamp)
            self.assertEqual(self.conn.total_changes, before)

    # -- здоров'я ---------------------------------------------------------
    def test_health_does_not_fade_on_its_own(self):
        pet = self.seed(health=90, clean=100, updated_at=self.stamp - 12 * 3600)
        self.assertEqual(pet["health"], 90)

    def test_short_absence_never_causes_a_cold(self):
        # Filthy for 3 days, but the owner was away only those 3 days.
        pet = self.seed(health=90, clean=25,
                        updated_at=self.stamp - 3 * DAY)
        self.assertEqual(pet["health"], 90)

    def test_long_neglect_causes_deterministic_colds(self):
        updated = self.stamp - 10 * DAY
        colds = social_app._miso_cold_times(self.uid, 25, updated,
                                            self.stamp, updated)
        self.assertGreaterEqual(len(colds), 1)
        pet = self.seed(health=90, clean=25, updated_at=updated)
        self.assertEqual(pet["health"], max(20, 90 - 10 * len(colds)))
        self.assertTrue(pet["sick"] or pet["health"] >= 60)

    def test_health_floor_holds(self):
        pet = self.seed(health=25, clean=20,
                        updated_at=self.stamp - 30 * DAY)
        self.assertGreaterEqual(pet["health"], social_app.MISO_HEALTH_FLOOR)

    def test_cold_is_counted_once_after_care_writes_state(self):
        updated = self.stamp - 10 * DAY
        pet = self.seed(health=90, clean=25, updated_at=updated)
        before = pet["health"]
        social_app.care_for_miso(self.conn, self.uid, pet, "feed", self.stamp)
        after = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(after["health"], before)

    def test_unwell_wish_asks_for_healing_first(self):
        pet = self.seed(health=50, food=30)
        self.assertEqual(pet["wish"]["kind"], "heal")
        self.assertEqual(pet["wish"]["action"], "heal")

    def test_healing_restores_health_for_free_and_journals_recovery(self):
        self.seed(health=50)
        stamp = int(time.time())
        pet = social_app.miso_state(self.conn, self.uid, stamp)
        result = self.apply("heal", pet)
        self.assertTrue(result["ok"])
        self.assertEqual(result["earned"], 0)
        self.assertEqual(result["pet"]["health"], 75)
        kinds = [e["kind"] for e in result["journal"]]
        self.assertIn("care_heal", kinds)
        # Healing stacks until the pet is well again (75 -> 100)...
        second = self.apply("heal", result["pet"])
        self.assertEqual(second["pet"]["health"], 100)
        # ...and a healthy pet cannot be healed further.
        again = self.apply("heal", second["pet"])
        self.assertTrue(again.get("replay"))

    def test_journal_records_sneezes_for_colds(self):
        start = self.stamp - 14 * DAY
        self.seed(clean=25, health=90, updated_at=start)
        self.conn.execute(
            "INSERT INTO world_miso_journal_meta(user_id,generated_until)"
            " VALUES(?,?)", (self.uid, start))
        self.conn.commit()
        social_app.miso_journal_sync(self.conn, self.uid, self.stamp)
        kinds = [row["kind"] for row in self.conn.execute(
            "SELECT kind FROM world_miso_journal WHERE user_id=?"
            " AND source='life'", (self.uid,))]
        self.assertIn("sneeze", kinds)

    # -- міграція ---------------------------------------------------------
    def test_old_database_gains_health_and_love_columns(self):
        legacy = str(Path(self.tmp.name) / "legacy.db")
        raw = sqlite3.connect(legacy)
        raw.execute(
            "CREATE TABLE world_miso ("
            " user_id INTEGER PRIMARY KEY, food INTEGER NOT NULL,"
            " energy INTEGER NOT NULL, mood INTEGER NOT NULL,"
            " clean INTEGER NOT NULL DEFAULT 80,"
            " wins INTEGER NOT NULL, revision INTEGER NOT NULL,"
            " updated_at INTEGER NOT NULL, sleep_until INTEGER NOT NULL)")
        raw.execute(
            "INSERT INTO world_miso VALUES(1, 65, 75, 70, 80, 0, 0, ?, 0)",
            (self.stamp,))
        raw.commit()
        raw.close()
        social_app.init_db(legacy)
        conn = social_app.connect(legacy)
        try:
            pet = social_app.miso_state(conn, 1, self.stamp)
        finally:
            conn.close()
        self.assertEqual(pet["health"], 90)
        self.assertEqual(pet["love"], 70)


if __name__ == "__main__":
    unittest.main()
