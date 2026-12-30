"""SQLite integration tests for named pets sharing a single daily economy."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import threading
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
from test_app import Client


@patch.object(app, "COMPANIONS", app.COMPANION_ARCHIVE)
class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "pets.db")
        self.now = datetime(2031, 1, 5, 15, 10, tzinfo=timezone.utc)
        self.clock = patch.object(app, "now_iso", side_effect=lambda: self.now.isoformat())
        self.clock.start()
        self.addCleanup(self.clock.stop)
        app.init_db(self.path)
        self.db = app.connect(self.path)
        self.addCleanup(self.db.close)
        self.uid = self.owner("pet_keeper")

    def owner(self, name):
        with self.db:
            return self.db.execute(
                "INSERT INTO users(username,display_name,password_hash,created_at)"
                " VALUES(?,?,?,?)", (name, name, "x", self.now.isoformat())).lastrowid

    def request(self, action, state=None, **extra):
        data = dict(action=action, day=self.now.date().isoformat())
        if state is not None:
            data.update(companion=state["companion"], companionRevision=state["companionRevision"],
                        revision=state["pet"]["revision"])
        return dict(data, **extra)

    def submit(self, data, uid=None, db=None):
        db = db or self.db
        with app.immediate(db):
            return app.apply_daily(db, uid or self.uid, data)

    def act(self, action="state", state=None, **extra):
        return self.submit(self.request(action, state, **extra))

    def switch(self, state, target):
        return self.act("switch_companion", state, value=target)

    def journey(self, state):
        plan = state["journey"]
        step = plan["step"]
        return self.act("journey", state, step=step, **plan["stages"][step % 3])

    def test_migration_keeps_miso_history_equipment_progress_and_cursor(self):
        # Recreate the pre-switch journal layout in the disposable database.
        stamp = int(self.now.timestamp())
        uid = self.uid
        day = self.now.date().isoformat()
        with self.db as db:
            db.execute("DROP TABLE world_miso_journal")
            db.execute("CREATE TABLE world_miso_journal(id INTEGER PRIMARY KEY AUTOINCREMENT,"
                       " user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,"
                       " kind TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'life',at INTEGER NOT NULL)")
            db.execute("INSERT INTO world_miso_journal VALUES(74,?,'care_bath','care',?)", (uid, stamp))
            db.execute("INSERT INTO world_miso_journal_meta VALUES(?,?)", (uid, stamp - 17))
            db.execute("INSERT INTO world_miso(user_id,food,energy,mood,char_bond,wins,revision,"
                       " updated_at,sleep_until,stage_seen) VALUES(?,71,43,58,75,7,14,?,?,'junior')",
                       (uid, stamp, stamp + 90))
            db.execute("INSERT INTO world_daily(user_id,day,fed,played,care_days,opened)"
                       " VALUES(?,?,1,1,4,1)", (uid, day))
            db.execute("INSERT INTO world_journey VALUES(?,?,?,1,340,3)", (uid, day, day))
            db.execute("INSERT INTO world_pet_goals VALUES(?,'miso','moon')", (uid,))
        app.init_db(self.path)
        before = self.act()
        self.assertEqual((before["companion"], before["companionRevision"]), ("miso", 0))
        self.assertEqual(before["pet"]["friendship"], dict(days=4, score=440))
        self.assertEqual(before["pet"]["care"], dict(fed=True, played=True, washed=True))
        self.assertEqual(before["pet"]["rest"], 90)
        self.assertEqual(before["journal"][0]["kind"], "care_bath")
        luna = self.switch(before, "luna")
        self.assertEqual(luna["pet"]["friendship"], dict(days=0, score=0))
        self.assertEqual(luna["journal"], [])
        self.assertEqual(luna["wardrobes"]["miso"]["goal"], "moon")
        luna = self.journey(luna)
        self.assertEqual(luna["pet"]["friendship"]["score"], 30)
        app.init_db(self.path)
        self.assertEqual(self.act()["companion"], "luna")
        back = self.switch(luna, "miso")
        self.assertEqual(back["pet"], before["pet"])
        self.assertEqual(back["journal"], before["journal"])
        self.assertEqual(back["journey"]["xp"], 370)
        self.assertEqual(self.db.execute("SELECT wins FROM world_miso WHERE user_id=?", (uid,)).fetchone()[0], 7)
        self.assertEqual(app._journal_cursor(self.db, uid, "miso"), stamp - 17)
        self.assertEqual(self.db.execute("SELECT companion FROM world_miso_journal WHERE id=74").fetchone()[0], "miso")
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_dachshund_round_trip(self):
        miso = self.act("feed")
        dog = self.switch(miso, "dachshund")
        self.assertIn("Бруно", dog["pet"]["wish"]["ua"])
        self.assertFalse(any(dog["pet"]["care"].values()))
        dog = self.act("snack", dog)
        dog = self.act("play", dog)
        self.assertEqual(dog["pet"]["friendship"]["days"], 1)
        back = self.switch(dog, "miso")
        self.assertFalse(back["pet"]["care"]["played"])
        again = self.switch(back, "dachshund")
        self.assertEqual(again["pet"]["friendship"], dog["pet"]["friendship"])

    def test_switch_keeps_separate_needs_journals_names_and_care(self):
        miso = self.act("feed")  # legacy Miso-only client
        self.assertEqual([c["id"] for c in miso["companions"]], ["miso", "luna", "leo", "dachshund"])
        luna = self.switch(miso, "luna")
        self.assertEqual(luna["pet"]["character"]["kind"], "calm")
        self.assertIn("Луна", luna["pet"]["wish"]["ua"])
        self.assertFalse(any(luna["pet"]["care"].values()))
        luna = self.act("snack", luna)
        luna = self.act("play", luna)
        luna = self.act("bath", luna)
        self.assertEqual(luna["pet"]["love"], 78)
        self.assertEqual(luna["journal"][0]["kind"], "care_bath")
        self.assertTrue(all(luna["pet"]["care"].values()))
        self.assertEqual(luna["pet"]["friendship"], dict(days=1, score=25))
        luna = self.act("sleep", luna)
        self.assertEqual(luna["pet"]["activity"]["en"], "Luna is sleeping")
        self.assertTrue(all("Місо" not in j["ua"] and "Miso" not in j["en"] for j in luna["journal"]))
        leo = self.switch(luna, "leo")
        self.assertEqual(leo["pet"]["character"]["kind"], "play")
        self.assertEqual(leo["pet"]["rest"], 0)
        self.assertEqual(leo["journal"], [])
        leo = self.act("fetch", leo)
        self.assertEqual(leo["journal"][0]["kind"], "care_fetch")
        self.assertIn("Лео", leo["pet"]["wish"]["ua"])
        self.assertEqual(leo["pet"]["love"], 74)
        self.assertEqual(self.act("fetch", leo)["pet"]["love"], 74)
        self.now += timedelta(seconds=30)
        back = self.switch(leo, "luna")
        self.assertEqual(back["pet"]["rest"], 570)
        self.assertEqual(back["journal"], luna["journal"])
        back = self.switch(back, "miso")
        self.assertEqual(back["pet"]["care"], miso["pet"]["care"])
        self.assertEqual(back["journal"], miso["journal"])
        self.assertEqual(back["pet"]["friendship"]["days"], 0)
        self.assertEqual(self.act("fetch", back)["pet"]["friendship"]["days"], 1)

    def test_retired_daily_flag_is_ignored_and_old_diary_preserved(self):
        with self.db:
            self.db.execute("INSERT INTO world_companion_care(user_id,companion,day,fed,played,"
                            "washed,loved,days,xp) VALUES(?,'miso',?,0,0,0,1,4,120)",
                            (self.uid, self.now.date().isoformat()))
            self.db.execute("INSERT INTO world_miso_journal(user_id,kind,source,at)"
                            " VALUES(?,'care_pet','care',?)", (self.uid, int(self.now.timestamp())))
        initial = self.act()
        self.assertEqual(initial["pet"]["care"], dict(fed=False, played=False, washed=False))
        self.assertEqual(initial["companions"][0]["done"], 0)
        self.assertEqual(initial["pet"]["friendship"], {"days": 4, "score": 220})
        self.assertEqual(initial["journal"][0]["kind"], "care_pet")
        for action in ("pet", "cuddle"):
            self.assertIsNone(self.act(action, initial))
        switched = self.switch(initial, "luna")
        self.assertIsNone(self.act("pet", initial))
        self.assertEqual(self.act()["companion"], "luna")
        back = self.switch(switched, "miso")
        self.assertEqual(back["journal"], initial["journal"])
        for index, action in enumerate(("feed", "play", "bath"), start=1):
            back = self.act(action, back)
            self.assertEqual(back["companions"][0]["done"], index)
        self.assertEqual(back["pet"]["friendship"], {"days": 5, "score": 245})
        self.assertEqual(self.db.execute("SELECT loved FROM world_companion_care "
                                        "WHERE user_id=? AND companion='miso'", (self.uid,)).fetchone()[0], 1)

    def test_picker_distinguishes_sleep_from_missing_daily_actions(self):
        asleep = self.act("sleep", self.act())
        for action in ("feed", "play", "snack", "fetch"):
            reply = self.act(action, asleep)
            self.assertEqual(reply["balance"], 0)
            self.assertTrue(reply["replay"])
            self.assertEqual(reply["pet"], asleep["pet"])
        switched = self.switch(asleep, "luna")
        self.assertTrue(switched["companions"][0]["sleeping"])
        self.assertFalse(switched["companions"][1]["sleeping"])
        self.now += timedelta(minutes=10)
        self.assertFalse(self.act()["companions"][0]["sleeping"])

    def test_picker_counters_are_immediate_and_do_not_adopt_or_advance_other_cats(self):
        def picker(state):
            return {item["id"]: item for item in state["companions"]}

        initial = self.act()
        baseline = self.db.total_changes
        self.assertFalse(any(c["done"] or c["days"] for c in self.act()["companions"]))
        self.assertEqual(self.db.total_changes, baseline)
        self.assertIsNone(app._journal_cursor(self.db, self.uid, "luna"))
        self.assertIsNone(app._journal_cursor(self.db, self.uid, "leo"))
        state = self.act("play", initial)
        self.assertEqual(picker(state)["miso"]["done"], 1)
        state = self.switch(state, "luna")
        for index, action in enumerate(("feed", "fetch", "bath"), start=1):
            state = self.act(action, state)
            item = picker(state)["luna"]
            self.assertEqual(item["done"], index)
            self.assertEqual(item["care"], state["pet"]["care"])
            self.assertEqual(item["days"], int(index >= 2))
        self.assertEqual(picker(state)["miso"]["days"], 0)
        self.assertEqual(picker(state)["miso"]["done"], 1)
        self.assertIsNone(app._journal_cursor(self.db, self.uid, "leo"))
        cursor = app._journal_cursor(self.db, self.uid, "luna")
        state = self.switch(state, "miso")
        self.now += timedelta(days=1)
        state = self.act()
        self.assertEqual(picker(state)["luna"]["days"], 1)
        self.assertEqual(picker(state)["luna"]["done"], 0)
        self.assertEqual(app._journal_cursor(self.db, self.uid, "luna"), cursor)
        self.assertIsNone(app._journal_cursor(self.db, self.uid, "leo"))

    def test_invalid_ids_foreign_accounts_stale_revisions_and_aba(self):
        other = self.owner("second_keeper")
        first = self.act()
        self.assertTrue(self.act("switch_companion", value="leo")["stale"])
        for bad in ("", "Luna", "dog", "../leo", {}, [], 1, True, None):
            self.assertIsNone(self.switch(first, bad))
        self.assertTrue(self.switch(first, "miso")["replay"])
        self.assertEqual(self.act()["companionRevision"], 0)
        luna = self.act("switch_companion", first, value="luna", user_id=other, xp=5000)
        self.assertEqual(luna["pet"]["id"], "luna")
        self.assertEqual(self.submit(self.request("state"), uid=other)["companion"], "miso")
        self.assertEqual(first["pet"]["revision"], luna["pet"]["revision"])
        self.assertTrue(self.act("feed", luna, companionRevision=True)["stale"])
        self.assertTrue(self.act("bath", luna, companion="leo")["stale"])
        self.assertTrue(self.act("feed", luna, revision=13)["stale"])
        self.assertTrue(self.act("spin", first)["stale"])
        self.assertTrue(self.act("switch_companion", luna, day="2030-01-01", value="leo")["expired"])
        for action in app.COMPANION_ACTIONS:
            self.assertTrue(self.act(action, first, value="leo")["stale"], action)
        self.assertTrue(self.act("feed")["stale"])
        back = self.switch(luna, "miso")
        self.assertTrue(self.act("feed", first)["stale"])
        self.assertTrue(self.act("feed")["stale"])
        self.assertFalse(back["fed"])
        self.assertEqual(back["balance"], 0)
        self.assertEqual(self.act("feed", back)["earned"], app.WORLD_CARE)

    def test_one_account_daily_economy_across_switches_and_midnight(self):
        state = self.act("feed")
        state = self.act("spin", state)
        spin = state["spin"]
        for i, target in enumerate(("luna", "leo", "miso", "leo", "luna", "miso")):
            state = self.switch(state, target)
            self.assertTrue(self.act("feed", state)["replay"])
            self.assertTrue(self.act("spin", state)["replay"])
            if not state["pet"]["care"]["fed"]:
                state = self.act("snack", state)
            old = state
            state = self.journey(state)
            self.assertTrue(self.journey(old)["stale"])
            self.assertEqual(state["journey"]["step"], i + 1)
            self.assertEqual(state["balance"], 2 * app.WORLD_CARE + spin)
            self.assertEqual((state["days"], state["cases"]), (1, 1))
        self.assertEqual(state["journey"]["xp"], sum(app.JOURNEY_XP))
        self.assertTrue(self.journey(state)["stale"])
        state = self.act("case", state, opened=0)
        for target, score in (("luna", 60), ("leo", 65), ("miso", 100)):
            state = self.switch(state, target)
            self.assertEqual(state["pet"]["friendship"], dict(days=1, score=score))
            self.assertTrue(self.act("case", state, opened=0)["replay"])
            self.assertEqual(state["cases"], 0)
            self.assertTrue(self.journey(state)["stale"])
            again = self.act("fetch", state)
            self.assertEqual(again["pet"]["friendship"]["days"], 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM coin_transactions WHERE user_id=?",
                                         (self.uid,)).fetchone()[0], 3)
        self.now += timedelta(days=1)
        state = self.act()
        self.assertFalse(any(state["pet"]["care"].values()))
        self.assertEqual(state["journey"]["step"], 0)
        self.assertEqual(state["journey"]["xp"], 150)
        self.assertEqual(self.act("feed", state)["earned"], app.WORLD_CARE)

    def test_new_pet_grows_once_and_journal_retention_is_scoped(self):
        state = self.switch(self.act(), "luna")
        celebrations = 0
        for day in range(3):
            if day:
                self.now += timedelta(days=1)
                state = self.act()
            state = self.act("feed", state)
            for _ in range(6):
                state = self.journey(state)
                celebrations += state["pet"]["stage"]["celebration"]
        self.assertEqual(celebrations, 1)
        self.assertEqual(state["pet"]["stage"]["kind"], "junior")
        self.assertEqual(state["pet"]["stage"]["ua"], "Юніорка")
        self.assertEqual(state["pet"]["friendship"], dict(days=3, score=525))
        self.assertEqual([j["kind"] for j in state["journal"]].count("stage_junior"), 1)
        leo = self.switch(state, "leo")
        self.assertEqual(leo["pet"]["stage"]["kind"], "baby")
        stamp = int(self.now.timestamp())
        with self.db:
            self.db.executemany(
                "INSERT INTO world_miso_journal(user_id,companion,kind,at) VALUES(?,'leo','sleep',?)",
                [(self.uid, stamp)] * (app.MISO_JOURNAL_KEEP + 20))
        self.now += timedelta(hours=7)
        self.act()
        self.assertEqual(len(app.miso_journal_list(self.db, self.uid, 1000, "leo")), app.MISO_JOURNAL_KEEP)
        self.assertEqual(app._journal_cursor(self.db, self.uid, "luna"), stamp)
        self.assertIn("stage_junior", [r["kind"] for r in app.miso_journal_list(self.db, self.uid, 1000, "luna")])
        self.assertEqual(self.switch(leo, "miso")["pet"]["stage"]["score"], 0)

    def test_concurrent_selection_and_reward_commit_only_once(self):
        def run(data):
            db = app.connect(self.path)
            try:
                return self.submit(data, db=db)
            finally:
                db.close()

        initial = self.act()
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [self.request("switch_companion", initial, value=target)
                        for target in ("luna", "leo")]
            replies = list(pool.map(run, requests))
            self.assertEqual(sum(bool(r.get("stale")) for r in replies), 1)
            current = self.act()
            self.assertEqual(current["companionRevision"], 1)
            self.assertEqual({r["companion"] for r in replies}, {current["companion"]})
            replies = list(pool.map(run, [self.request("feed", current)] * 2))
            self.assertEqual(sum(r.get("earned", 0) for r in replies), app.WORLD_CARE)
            self.assertEqual(self.act()["balance"], app.WORLD_CARE)
            self.assertEqual(self.act()["pet"]["revision"], 1)



    def test_retired_pet_data_preserved(self):
        old = self.switch(self.act(), 'luna')
        with patch.object(app, 'COMPANIONS', {k: app.COMPANION_ARCHIVE[k] for k in ('miso','dachshund')}):
            self.assertEqual(self.act()['companion'], 'miso')
            self.assertTrue(self.act('feed', old)['stale'])
            self.assertIsNotNone(app._companion_row(self.db, self.uid, 'luna'))
            self.switch(self.act(), 'dachshund')

class CompanionHTTPTests(unittest.TestCase):
    def test_authenticated_selection_and_stale_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = app.make_server("127.0.0.1", 0, str(Path(tmp) / "http.db"))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                client = Client(server.server_address[1])
                status, _, _ = client.request("POST", "/register", data={
                    "username": "companion_http", "display_name": "Owner", "password": "secret-password",
                    "date_of_birth": "1990-01-01", "rules_accepted": "1"})
                self.assertEqual(status, 303)

                def post(data, expected=200, csrf=True):
                    code, _, body = client.post_json("/world/daily", data, csrf=csrf)
                    self.assertEqual(code, expected, body)
                    return json.loads(body)

                initial = post({"action": "state"})
                selection = dict(action="switch_companion", day=initial["day"], value="dachshund",
                                 companion="miso", companionRevision=initial["companionRevision"])
                self.assertEqual([c["id"] for c in initial["companions"]], ["miso", "dachshund"])
                for retired in ("luna", "leo"):
                    post(dict(selection, value=retired), 400)
                post(selection, 403, csrf=False)
                post(dict(selection, value="unknown"), 400)
                post(dict(selection, action="pet"), 400)
                switched = post(selection)
                post(dict(selection, action="pet"), 400)
                self.assertEqual(switched["pet"]["id"], "dachshund")
                code, _, profile = client.request("GET", "/profile/companion_http")
                self.assertEqual(code, 200)
                self.assertIn('class="miso-pet-line"><strong>Бруно</strong>', profile)
                self.assertEqual(switched["pet"]["moodWord"]["ua"], app.miso_mood_word(switched["pet"]["mood"])[0])
                self.assertEqual(switched["companionRevision"], 1)
                self.assertTrue(post(selection)["stale"])
                self.assertEqual(post({"action": "state"})["companion"], "dachshund")
                self.assertTrue(post(dict(selection, action="feed"))["stale"])
                fed = post(dict(action="feed", day=initial["day"], companion="dachshund",
                                companionRevision=1, revision=switched["pet"]["revision"]))
                self.assertEqual(fed["earned"], app.WORLD_CARE)
                self.assertEqual(fed["journal"][0]["kind"], "care_feed")
                self.assertEqual(fed["companions"][1]["done"], 1)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
