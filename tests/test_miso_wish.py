"""Server-side Miso wish: one active wish derived from server needs.

Stage 1 of the pet plan: the timestamp needs model already lives on the
server, so the wish does too. The client only displays pet.wish.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app


class MisoWishTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "wish.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash, created_at)"
            " VALUES('wish_owner', 'Owner', 'x', '2031-01-01T00:00:00+00:00')")
        self.uid = cur.lastrowid
        self.conn.commit()
        self.stamp = 1_900_000_000

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed(self, food=65, energy=75, mood=70, sleep_until=0, updated_at=None):
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,wins,revision,"
            "updated_at,sleep_until) VALUES(?,?,?,?,0,0,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET food=excluded.food,"
            "energy=excluded.energy,mood=excluded.mood,"
            "updated_at=excluded.updated_at,sleep_until=excluded.sleep_until",
            (self.uid, food, energy, mood,
             self.stamp if updated_at is None else updated_at, sleep_until))
        self.conn.commit()
        return social_app.miso_state(self.conn, self.uid, self.stamp)

    def test_content_pet_leaves_the_daily_routine_up_to_the_player(self):
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["wish"]["kind"], "content")
        self.assertIsNone(pet["wish"]["action"])

    def test_hungry_wish_wins_over_play(self):
        pet = self.seed(food=30, mood=30)
        self.assertEqual(pet["wish"]["kind"], "eat")
        self.assertEqual(pet["wish"]["action"], "feed")
        self.assertEqual(pet["wish"]["ua"], "Місо хоче їсти")

    def test_tired_wish_after_food_is_fine(self):
        pet = self.seed(food=80, energy=20, mood=30)
        self.assertEqual(pet["wish"]["kind"], "sleep")
        self.assertEqual(pet["wish"]["action"], "sleep")

    def test_bored_wish_asks_to_play(self):
        pet = self.seed(food=80, energy=80, mood=40)
        self.assertEqual(pet["wish"]["kind"], "play")
        self.assertEqual(pet["wish"]["action"], "play")
        self.assertEqual(pet["wish"]["en"], "Miso wants to play")

    def test_sleeping_pet_has_no_actionable_wish(self):
        pet = self.seed(food=25, energy=10, mood=25,
                        sleep_until=self.stamp + 300)
        self.assertEqual(pet["wish"]["kind"], "sleeping")
        self.assertIsNone(pet["wish"]["action"])

    def test_wish_follows_time_decay(self):
        # Saved full and content 10 hours ago: hunger decays to the floor
        # first, so the wish must be about food, never death or panic.
        pet = self.seed(food=100, energy=100, mood=100,
                        updated_at=self.stamp - 10 * 3600)
        self.assertEqual(pet["food"], 60)
        self.assertEqual(pet["wish"]["kind"], "content")
        pet = self.seed(food=50, energy=100, mood=100,
                        updated_at=self.stamp - 10 * 3600)
        self.assertEqual(pet["food"], 20)
        self.assertEqual(pet["wish"]["kind"], "eat")

    def test_feeding_answers_the_eat_wish(self):
        from unittest.mock import patch
        with social_app.immediate(self.conn):
            pet = self.seed(food=30, mood=80)
            self.assertEqual(pet["wish"]["kind"], "eat")
            social_app.care_for_miso(self.conn, self.uid, pet, "feed", self.stamp)
            after = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(after["food"], 70)
        self.assertNotEqual(after["wish"]["kind"], "eat")


if __name__ == "__main__":
    unittest.main()
