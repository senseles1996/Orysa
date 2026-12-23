"""Miso's autonomous activity: what the pet is doing right now (pet brief).

Stage 2, action 5. The server answers «чим Місо займається просто зараз»
(pet.activity) from the SAME deterministic life timeline the journal uses —
one chronology for «what you see now» and «what the journal will write
about this time». Priority rules (server sleep, the owner's return, local
night, hunger, tiredness) read the current needs and never argue with the
journal; the daytime rotation is the timeline itself. The client only
forwards the kind to the renderer when it grows a setActivity method
(Codex's zone), so old responses without activity keep the room exactly
as it is today.
"""
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app

ROTATION_KINDS = {"morning_groom", "window", "play_ball", "stroll",
                  "groom", "daydream", "sun_nap"}
ALL_KINDS = ROTATION_KINDS | {"sleeping", "welcome", "night_sleep",
                              "bowl", "dozing"}


def at(day, hour, minute=0):
    return int(datetime(2031, 1, day, hour, minute, tzinfo=timezone.utc).timestamp())


def act(stamp, **kw):
    args = dict(energy=80, food=80, clean=80, sleep_until=0, tz_offset=0,
                anchor=None)
    args.update(kw)
    return social_app.miso_activity(7, stamp, **args)


class MisoActivityPureTests(unittest.TestCase):
    def test_deterministic_same_inputs_same_activity(self):
        first = act(at(5, 14, 20), anchor=at(5, 8))
        second = act(at(5, 14, 20), anchor=at(5, 8))
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"kind", "since", "until", "ua", "en"})
        self.assertTrue(first["ua"] and first["en"])

    def test_server_sleep_wins_over_everything(self):
        stamp = at(5, 14)
        result = act(stamp, energy=5, food=5, sleep_until=stamp + 600,
                     anchor=stamp - 7200)
        self.assertEqual(result["kind"], "sleeping")
        self.assertEqual(result["until"], stamp + 600)
        self.assertEqual(result["since"], stamp)

    def test_local_night_is_night_sleep(self):
        self.assertEqual(act(at(5, 2), anchor=at(5, 1, 30))["kind"], "night_sleep")
        self.assertEqual(act(at(5, 23, 30), anchor=at(5, 23))["kind"],
                         "night_sleep")

    def test_owner_timezone_moves_the_night(self):
        # 20:30 UTC is 01:30 for an owner at UTC+5 — night there…
        result = act(at(5, 20, 30), tz_offset=300, anchor=at(5, 20))
        self.assertEqual(result["kind"], "night_sleep")
        # …but plain daytime at UTC, so no night_sleep without the offset.
        self.assertNotEqual(act(at(5, 20, 30), anchor=at(5, 20))["kind"],
                            "night_sleep")

    def test_hunger_sits_by_the_bowl(self):
        self.assertEqual(act(at(5, 12), food=34, anchor=at(5, 11, 30))["kind"],
                         "bowl")
        self.assertNotEqual(act(at(5, 12), food=35, anchor=at(5, 11, 30))["kind"],
                            "bowl")

    def test_tiredness_naps_in_sun_by_day_dozes_by_evening(self):
        self.assertEqual(act(at(5, 12), energy=34, anchor=at(5, 11, 30))["kind"],
                         "sun_nap")
        self.assertEqual(act(at(5, 20), energy=34, anchor=at(5, 19, 30))["kind"],
                         "dozing")

    def test_daytime_rotation_stays_in_the_daytime_set(self):
        kinds = set()
        for hour in range(6, 23):
            result = act(at(5, hour, 15), anchor=at(5, hour, 15) - 900)
            kinds.add(result["kind"])
            self.assertNotEqual(result["kind"], "night_sleep")
            self.assertNotEqual(result["kind"], "sleeping")
        self.assertLessEqual(kinds, ROTATION_KINDS | {"welcome"})
        # No ball games in the small hours: night is always night_sleep.
        for hour in (23, 0, 1, 2, 3, 4):
            day = 6 if hour < 5 else 5
            stamp = at(day, hour, 15)
            self.assertEqual(act(stamp, anchor=stamp - 900)["kind"],
                             "night_sleep")

    def test_welcome_needs_an_hour_away(self):
        stamp = at(5, 14)
        self.assertEqual(act(stamp, anchor=stamp - 3600)["kind"], "welcome")
        self.assertEqual(act(stamp, anchor=stamp - 7200)["kind"], "welcome")
        self.assertNotEqual(act(stamp, anchor=stamp - 3599)["kind"], "welcome")
        self.assertNotEqual(act(stamp, anchor=stamp)["kind"], "welcome")
        self.assertNotEqual(act(stamp)["kind"], "welcome")

    def test_activity_agrees_with_the_journal_timeline(self):
        # The interval the owner sees at an event's moment is the very
        # interval the journal records for that time (shared chronology).
        start, end = at(5, 8), at(5, 11)
        events = social_app.miso_journal_events(
            7, start, end, energy=80, food=80, sleep_until=0, tz_offset=0)
        # Only the first hour is checked: after an hour away the welcome
        # rule (correctly) outranks the rotation on the returning fetch.
        events = [(t, k) for t, k in events
                  if k in social_app._MISO_ACTIVITY_FROM_JOURNAL
                  and t - start < 3600]
        self.assertTrue(events)
        for stamp, journal_kind in events:
            result = act(stamp, anchor=start)
            self.assertEqual(
                result["kind"],
                social_app._MISO_ACTIVITY_FROM_JOURNAL[journal_kind],
                f"at {stamp}: journal {journal_kind} != activity {result}")

    def test_intervals_tile_without_gaps_or_overlaps(self):
        start = at(5, 6)
        previous_until = None
        for step in range(0, 12 * 3600, 1800):
            stamp = start + step
            result = act(stamp, anchor=start)
            self.assertLessEqual(result["since"], stamp)
            if result["until"] is not None:
                self.assertLess(stamp, result["until"])
            if previous_until is not None and result["since"] > start:
                self.assertGreaterEqual(result["since"], start)
            if result["until"] is not None:
                previous_until = result["until"]
        # Neighbouring fetches inside one interval report the same bounds.
        one = act(at(5, 10, 5), anchor=start)
        two = act(at(5, 10, 25), anchor=start)
        if one["until"] is not None and at(5, 10, 25) < one["until"]:
            self.assertEqual((one["since"], one["until"], one["kind"]),
                             (two["since"], two["until"], two["kind"]))


class MisoActivityIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "activity.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash, created_at)"
            " VALUES('activity_owner', 'Owner', 'x', '2031-01-01T00:00:00+00:00')")
        self.uid = cur.lastrowid
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed_pet(self, food=80, energy=80, updated_at=None, sleep_until=0):
        stamp = int(time.time())
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,wins,revision,"
            "updated_at,sleep_until) VALUES(?,?,?,?,80,0,0,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET food=excluded.food,"
            " energy=excluded.energy,updated_at=excluded.updated_at,"
            " sleep_until=excluded.sleep_until",
            (self.uid, food, energy, 80, updated_at or stamp, sleep_until))
        self.conn.commit()
        return stamp

    def test_daily_state_carries_a_full_activity(self):
        stamp = self.seed_pet()
        day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
        state = social_app.daily_state(self.conn, self.uid, day, stamp)
        activity = state["pet"]["activity"]
        self.assertEqual(set(activity), {"kind", "since", "until", "ua", "en"})
        self.assertIn(activity["kind"], ALL_KINDS)
        self.assertTrue(activity["ua"] and activity["en"])

    def test_hungry_pet_waits_by_the_bowl_until_fed(self):
        # Pin the owner's clock to local midday, whenever the suite runs:
        # at night the night rule would (correctly) outrank the bowl.
        utc_hour = datetime.now(timezone.utc).hour
        self.conn.execute(
            "INSERT INTO user_prefs(user_id,tz_offset_minutes) VALUES(?,?)",
            (self.uid, (12 - utc_hour) * 60))
        self.conn.commit()
        stamp = self.seed_pet(food=30)
        day = social_app.now_iso()[:10]
        state = social_app.daily_state(self.conn, self.uid, day, stamp)
        self.assertEqual(state["pet"]["activity"]["kind"], "bowl")
        fed = social_app.apply_daily(
            self.conn, self.uid, {"action": "feed", "day": day})
        self.assertTrue(fed["ok"])
        self.assertNotEqual(fed["pet"]["activity"]["kind"], "bowl")

    def test_return_after_hours_greets_with_welcome(self):
        stamp = self.seed_pet(updated_at=int(time.time()) - 3 * 3600)
        day = social_app.now_iso()[:10]
        state = social_app.daily_state(self.conn, self.uid, day, int(time.time()))
        self.assertEqual(state["pet"]["activity"]["kind"], "welcome")
        # The greeting is for the returning fetch only: the watermark has
        # moved on, so the next poll shows the ordinary current activity.
        again = social_app.daily_state(self.conn, self.uid, day, int(time.time()))
        self.assertNotEqual(again["pet"]["activity"]["kind"], "welcome")


if __name__ == "__main__":
    unittest.main()
