"""Server-side Miso health and love/trust (Stage 3, actions 6-7).

Health never fades on its own: it only drops through deterministic
colds when cleanliness stays under 30 for over a day AND the owner has
been absent at least 7 days — and even then the floor is 20 and warm
tea heals for free. Love/trust fades slowly (-1 per 6 hours) with a
floor of 30, so trust never reaches zero; petting (with the pet's own
boundaries) and care raise it again.
"""
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_low_love_wishes_for_server_petting(self):
        pet = self.seed(food=100, energy=100, mood=100, clean=100,
                        health=100, love=40)
        self.assertEqual(pet["wish"]["kind"], "cuddle")
        self.assertEqual(pet["wish"]["action"], "pet")

    def test_petting_raises_love_and_mood_without_rewards(self):
        self.seed(love=50, mood=50)
        stamp = int(time.time())
        pet = social_app.miso_state(self.conn, self.uid, stamp)
        result = self.apply("pet", pet)
        self.assertTrue(result["ok"])
        self.assertEqual(result["earned"], 0)
        self.assertEqual(result["pet"]["love"], 58)
        self.assertEqual(result["pet"]["mood"], 54)
        kinds = [e["kind"] for e in result["journal"]]
        self.assertIn("care_pet", kinds)

    def test_petting_has_boundaries(self):
        pet = self.seed(love=50)
        for i in range(3):
            social_app.care_for_miso(self.conn, self.uid, pet, "pet",
                                     self.stamp + i)
            pet = social_app.miso_state(self.conn, self.uid, self.stamp + i)
        self.assertEqual(pet["love"], 74)
        social_app.care_for_miso(self.conn, self.uid, pet, "pet",
                                 self.stamp + 3)
        pet = social_app.miso_state(self.conn, self.uid, self.stamp + 3)
        self.assertEqual(pet["love"], 74)  # 4th pat in 10 min gives nothing.
        kinds = [row["kind"] for row in self.conn.execute(
            "SELECT kind FROM world_miso_journal WHERE user_id=?", (self.uid,))]
        self.assertEqual(kinds.count("care_pet"), 3)
        self.assertEqual(kinds.count("care_pet_stop"), 1)

    def test_petting_blocked_while_sleeping(self):
        stamp = int(time.time())
        self.seed(sleep_until=stamp + 300)
        pet = social_app.miso_state(self.conn, self.uid, stamp)
        result = self.apply("pet", pet)
        self.assertTrue(result.get("replay"))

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

    def test_cold_persists_across_refresh_and_healing(self):
        start = self.stamp - 14 * DAY
        before = self.seed(health=90, clean=25, updated_at=start)
        self.assertLess(before["health"], 60)
        clock = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(self.stamp))
        with patch.object(social_app, "now_iso", return_value=clock):
            first = self.apply("state", before)
            again = self.apply("state", before)
            self.assertEqual(first["journal"], again["journal"])
            for result in (first, again):
                self.assertEqual(result["pet"]["health"], before["health"])
                self.assertEqual(result["pet"]["wish"]["action"], "heal")
            healed = self.apply("heal", again["pet"])
            self.assertEqual(healed["pet"]["health"], before["health"] + 25)
            self.assertEqual(self.apply("state", healed["pet"])["pet"], healed["pet"])

    def test_cold_window_excludes_previously_processed_days(self):
        start = self.stamp - 14 * DAY
        end = self.stamp + 7 * DAY
        all_times = social_app._miso_cold_times(self.uid, 25, start, end, start)
        new_times = social_app._miso_cold_times(self.uid, 25, start, end, self.stamp)
        self.assertEqual(new_times, [t for t in all_times if t > self.stamp])

    def test_rolled_back_sync_cannot_leave_a_health_penalty(self):
        self.seed(health=90, clean=25, updated_at=self.stamp - 14 * DAY)
        self.conn.execute("BEGIN IMMEDIATE")
        social_app.miso_journal_sync(self.conn, self.uid, self.stamp)
        sql = "SELECT health FROM world_miso WHERE user_id=?"
        self.assertLess(self.conn.execute(sql, (self.uid,)).fetchone()[0], 90)
        self.conn.rollback()
        self.assertEqual(self.conn.execute(sql, (self.uid,)).fetchone()[0], 90)
        self.assertEqual(social_app.miso_journal_list(self.conn, self.uid), [])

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
