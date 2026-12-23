"""Miso's life journal: a warm history instead of reproach (pet brief, ch. 3).

Stage 2 of the pet plan. Two sources of entries: real care actions
(source='care', written by care_for_miso) and "life while the owner was
away" (source='life') — a deterministic event simulation the server replays
on the owner's return from the generated_until watermark. Generation is a
pure function of (user, window start): the same seed tells the same story
on every device, repeated fetches never duplicate entries, event kinds
agree with the time of day and the pet's needs, and no entry ever blames
the owner for being away.
"""
import sys
import tempfile
import time
import unittest
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app

DAY_KINDS = {"sun_nap", "window", "play_ball", "found_toy", "groom", "daydream"}


def at(day, hour):
    return int(datetime(2031, 1, day, hour, tzinfo=timezone.utc).timestamp())


class MisoJournalGeneratorTests(unittest.TestCase):
    def gen(self, start, end, **kw):
        args = dict(energy=80, food=80, sleep_until=0, tz_offset=0)
        args.update(kw)
        return social_app.miso_journal_events(7, start, end, **args)

    def test_generation_is_deterministic(self):
        first = self.gen(at(5, 8), at(5, 20))
        second = self.gen(at(5, 8), at(5, 20))
        self.assertEqual(first, second)
        self.assertTrue(first)

    def test_night_is_for_sleeping(self):
        events = self.gen(at(5, 1), at(5, 4))
        self.assertTrue(events)
        self.assertEqual({kind for _, kind in events}, {"sleep_night"})

    def test_daytime_events_are_daytime_kinds(self):
        events = self.gen(at(5, 10), at(5, 15))
        self.assertTrue(events)
        self.assertLessEqual({kind for _, kind in events}, DAY_KINDS)

    def test_owner_timezone_moves_the_night(self):
        # 20:00-23:00 UTC is 01:00-04:00 for an owner at UTC+5.
        events = self.gen(at(5, 20), at(5, 23), tz_offset=300)
        self.assertTrue(events)
        self.assertEqual({kind for _, kind in events}, {"sleep_night"})

    def test_low_energy_brings_naps(self):
        events = self.gen(at(5, 9), at(5, 21), energy=20)
        kinds = {kind for _, kind in events}
        self.assertTrue(kinds & {"sun_nap", "sleep"})

    def test_low_food_brings_the_spare_bowl(self):
        # Hunger is told through the pet's own action, never as reproach:
        # the room always has a spare bowl (brief, ch. 3).
        events = self.gen(at(5, 8), at(5, 22), food=20)
        self.assertIn("bowl", {kind for _, kind in events})

    def test_long_absence_ends_with_a_welcome(self):
        events = self.gen(at(5, 8), at(5, 20))
        kinds = [kind for _, kind in events]
        self.assertIn("waited", kinds)
        self.assertEqual(kinds[-1], "welcome")
        self.assertEqual(events[-1][0], at(5, 20))

    def test_daily_cap_keeps_the_journal_from_spamming(self):
        events = self.gen(at(5, 0), at(7, 0))
        per_day = {}
        for stamp, kind in events:
            if kind in ("welcome", "waited"):
                continue  # Return entries are exempt from the daily cap.
            day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
            per_day[day] = per_day.get(day, 0) + 1
        self.assertTrue(per_day)
        self.assertLessEqual(max(per_day.values()),
                             social_app.MISO_JOURNAL_DAILY_CAP)


class MisoJournalSyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "journal.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash, created_at)"
            " VALUES('journal_owner', 'Owner', 'x', '2031-01-01T00:00:00+00:00')")
        self.uid = cur.lastrowid
        self.conn.commit()
        self.stamp = at(5, 20)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed_pet(self, updated_at):
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,wins,revision,"
            "updated_at,sleep_until) VALUES(?,80,80,80,80,0,0,?,0)"
            " ON CONFLICT(user_id) DO UPDATE SET updated_at=excluded.updated_at",
            (self.uid, updated_at))
        self.conn.commit()

    def race_profile(self):
        # Pause at the first BEGIN, after the optimistic read and immediately
        # before taking the SQLite writer lock. A second profile finishes in
        # that gap. No sleeps, thread scheduling assumptions or mock database.
        winners = []

        def before_write(sql):
            if not winners and sql.startswith("BEGIN"):
                with closing(social_app.connect(self.db_path)) as other:
                    state = social_app.daily_state(other, self.uid, "2031-01-05", self.stamp)
                    # Reproduce a request's normal commit on the old code too.
                    other.commit()
                    winners.append(state)

        self.conn.set_trace_callback(before_write)
        try:
            result = social_app.daily_state(self.conn, self.uid, "2031-01-05", self.stamp)
        finally:
            self.conn.set_trace_callback(None)
        self.assertEqual(len(winners), 1)
        self.assertFalse(self.conn.in_transaction)
        self.assertEqual(result["journal"], winners[0]["journal"])
        return winners[0], result

    def test_simultaneous_first_profiles_create_one_watermark(self):
        first, second = self.race_profile()
        self.assertEqual(first["journal"], [])
        rows = self.conn.execute(
            "SELECT generated_until FROM world_miso_journal_meta WHERE user_id=?",
            (self.uid,)).fetchall()
        self.assertEqual([row[0] for row in rows], [self.stamp])

    def test_simultaneous_return_generates_once_and_greets_once(self):
        self.conn.execute(
            "INSERT INTO world_miso_journal_meta(user_id,generated_until) VALUES(?,?)",
            (self.uid, self.stamp - 5 * 3600))
        self.conn.commit()
        first, second = self.race_profile()
        self.assertTrue(first["journal"])
        self.assertEqual(first["pet"]["activity"]["kind"], "welcome")
        self.assertNotEqual(second["pet"]["activity"]["kind"], "welcome")
        count = self.conn.execute(
            "SELECT COUNT(*) FROM world_miso_journal WHERE user_id=?",
            (self.uid,)).fetchone()[0]
        self.assertEqual(count, len(first["journal"]))

    def test_first_profile_commits_and_fresh_read_stays_read_only(self):
        social_app.miso_journal_sync(self.conn, self.uid, self.stamp)
        self.assertFalse(self.conn.in_transaction)
        with closing(social_app.connect(self.db_path)) as reader:
            reader.execute("PRAGMA query_only = ON")
            social_app.miso_journal_sync(reader, self.uid, self.stamp + 1799)
            self.assertFalse(reader.in_transaction)

    def test_caller_transaction_owns_both_watermark_and_entries(self):
        self.seed_pet(self.stamp - 5 * 3600)
        self.conn.execute("BEGIN IMMEDIATE")
        social_app.miso_journal_sync(self.conn, self.uid, self.stamp)
        self.assertTrue(self.conn.in_transaction)
        self.assertTrue(social_app.miso_journal_list(self.conn, self.uid))
        self.conn.rollback()
        self.assertEqual(social_app.miso_journal_list(self.conn, self.uid), [])
        self.assertIsNone(self.conn.execute(
            "SELECT generated_until FROM world_miso_journal_meta WHERE user_id=?",
            (self.uid,)).fetchone())

    def test_first_fetch_only_sets_the_watermark(self):
        state = social_app.daily_state(self.conn, self.uid, "2031-01-05", self.stamp)
        self.assertEqual(state["journal"], [])

    def test_return_generates_life_and_never_duplicates(self):
        self.seed_pet(updated_at=self.stamp - 5 * 3600)
        state = social_app.daily_state(self.conn, self.uid, "2031-01-05", self.stamp)
        journal = state["journal"]
        self.assertTrue(journal)
        self.assertTrue(all(e["source"] == "life" for e in journal))
        self.assertTrue(all(e["ua"] and e["en"] for e in journal))
        # The same fetch again: identical journal, no duplicates.
        again = social_app.daily_state(self.conn, self.uid, "2031-01-05", self.stamp)
        self.assertEqual(again["journal"], journal)
        rows = self.conn.execute(
            "SELECT COUNT(*) c FROM world_miso_journal WHERE user_id=?",
            (self.uid,)).fetchone()["c"]
        self.assertEqual(rows, len(journal))
        # A later return adds a new chapter, keeping the old one.
        later = social_app.daily_state(
            self.conn, self.uid, "2031-01-06", self.stamp + 10 * 3600)
        self.assertGreater(len(later["journal"]), len(journal))

    def test_care_actions_are_written_to_the_journal(self):
        day = social_app.now_iso()[:10]
        stamp = int(time.time())
        result = social_app.apply_daily(
            self.conn, self.uid, {"action": "feed", "day": day})
        self.assertTrue(result["ok"])
        kinds = [(e["kind"], e["source"]) for e in result["journal"]]
        self.assertIn(("care_feed", "care"), kinds)
        pet = social_app.miso_state(self.conn, self.uid, stamp)
        washed = social_app.apply_daily(
            self.conn, self.uid,
            {"action": "bath", "day": day, "revision": pet["revision"]})
        self.assertTrue(washed["ok"])
        kinds = [(e["kind"], e["source"]) for e in washed["journal"]]
        self.assertIn(("care_bath", "care"), kinds)
        # A replayed bath writes nothing twice.
        replay = social_app.apply_daily(
            self.conn, self.uid,
            {"action": "bath", "day": day,
             "revision": washed["pet"]["revision"]})
        self.assertTrue(replay.get("replay"))
        baths = self.conn.execute(
            "SELECT COUNT(*) c FROM world_miso_journal"
            " WHERE user_id=? AND kind='care_bath'",
            (self.uid,)).fetchone()["c"]
        self.assertEqual(baths, 1)


if __name__ == "__main__":
    unittest.main()
