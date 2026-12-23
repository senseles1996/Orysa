"""Server-side Miso life stages and character (Stage 4, actions 8-9).

Stages follow the pet brief's level thresholds (baby 1-4, junior 5-9,
adult 10-19, wise 20+) over a combined score: journey XP + 25 per care
day, so daily care grows the pet too. Existing accounts keep their real
progress: the first daily_state silently records the current stage as
the baseline, and only later transitions become a journal celebration.
Character is three axes (playfulness, calm, affection) formed by the
STYLE of care — each action raises its axis and slightly lowers the
other two — and it lightly steers the shared deterministic life core,
so the journal and pet.activity never diverge.
"""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app

DAY = 86400


def at(day, hour=12):
    return int(datetime(2031, 3, day, hour, tzinfo=timezone.utc).timestamp())


class MisoLifeStagesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "stages.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash, created_at)"
            " VALUES('stages_owner', 'Owner', 'x', '2031-01-01T00:00:00+00:00')")
        self.uid = cur.lastrowid
        self.conn.commit()
        self.stamp = at(10)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def seed_pet(self, play=50, calm=50, bond=50, stage_seen=None,
                 updated_at=None):
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,health,love,"
            "char_play,char_calm,char_bond,stage_seen,wins,revision,updated_at,"
            "sleep_until) VALUES(?,80,80,80,90,95,80,?,?,?,?,0,0,?,0)"
            " ON CONFLICT(user_id) DO UPDATE SET char_play=excluded.char_play,"
            "char_calm=excluded.char_calm,char_bond=excluded.char_bond,"
            "stage_seen=excluded.stage_seen,updated_at=excluded.updated_at",
            (self.uid, play, calm, bond,
             "" if stage_seen is None else stage_seen,
             self.stamp if updated_at is None else updated_at))
        self.conn.commit()

    def seed_progress(self, xp=0, care_days=0):
        self.conn.execute(
            "INSERT INTO world_journey(user_id,first_day,day,step,xp,routes)"
            " VALUES(?,'2031-01-01','2031-03-10',0,?,0)"
            " ON CONFLICT(user_id) DO UPDATE SET xp=excluded.xp",
            (self.uid, xp))
        self.conn.execute(
            "INSERT INTO world_daily(user_id,day,care_days)"
            " VALUES(?,'2031-03-10',?)"
            " ON CONFLICT(user_id) DO UPDATE SET care_days=excluded.care_days",
            (self.uid, care_days))
        self.conn.commit()

    def daily(self, stamp=None):
        stamp = self.stamp if stamp is None else stamp
        day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
        return social_app.daily_state(self.conn, self.uid, day, stamp)

    def journal_kinds(self):
        return [row["kind"] for row in self.conn.execute(
            "SELECT kind FROM world_miso_journal WHERE user_id=?",
            (self.uid,)).fetchall()]

    # -- стадії: пороги ---------------------------------------------------
    def test_new_pet_is_a_baby(self):
        stage = social_app.miso_stage(self.conn, self.uid)
        self.assertEqual(stage["kind"], "baby")
        self.assertEqual(stage["level"], 1)
        self.assertEqual(stage["next"]["kind"], "junior")
        self.assertFalse(stage["celebration"])

    def test_stage_thresholds_follow_brief_levels(self):
        for xp, kind in ((399, "baby"), (400, "junior"), (899, "junior"),
                         (900, "adult"), (1899, "adult"), (1900, "wise")):
            self.seed_progress(xp=xp)
            self.assertEqual(
                social_app.miso_stage(self.conn, self.uid)["kind"], kind,
                f"xp={xp}")

    def test_care_days_grow_the_pet_too(self):
        self.seed_progress(xp=350, care_days=2)  # 350 + 2*25 = 400 -> junior
        stage = social_app.miso_stage(self.conn, self.uid)
        self.assertEqual(stage["kind"], "junior")
        self.assertEqual(stage["score"], 400)

    def test_wise_is_the_final_stage(self):
        self.seed_progress(xp=5000)
        stage = social_app.miso_stage(self.conn, self.uid)
        self.assertEqual(stage["kind"], "wise")
        self.assertIsNone(stage["next"])
        self.assertEqual(stage["progress"], 1.0)

    def test_stage_progress_within_stage(self):
        self.seed_progress(xp=200)
        self.assertEqual(
            social_app.miso_stage(self.conn, self.uid)["progress"], 0.5)

    def test_pet_state_carries_stage_and_character(self):
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(set(pet["stage"]),
                         {"kind", "ua", "en", "level", "score", "progress",
                          "next", "celebration"})
        self.assertEqual(set(pet["character"]),
                         {"play", "calm", "bond", "kind", "ua", "en"})

    # -- наявні акаунти: без стрибків заднім числом ------------------------
    def test_existing_account_baseline_is_silent(self):
        self.seed_pet()  # stage_seen = '' (ще не зафіксовано)
        self.seed_progress(xp=1000)  # дорослий за фактичним прогресом
        state = self.daily()
        self.assertEqual(state["pet"]["stage"]["kind"], "adult")
        self.assertFalse(state["pet"]["stage"]["celebration"])
        self.assertNotIn("stage_adult", self.journal_kinds())
        seen = self.conn.execute(
            "SELECT stage_seen FROM world_miso WHERE user_id=?",
            (self.uid,)).fetchone()["stage_seen"]
        self.assertEqual(seen, "adult")
        again = self.daily()
        self.assertFalse(again["pet"]["stage"]["celebration"])

    def test_real_transition_celebrates_once(self):
        self.seed_pet(stage_seen="baby")
        self.seed_progress(xp=400)
        state = self.daily()
        self.assertEqual(state["pet"]["stage"]["kind"], "junior")
        self.assertTrue(state["pet"]["stage"]["celebration"])
        self.assertEqual(self.journal_kinds().count("stage_junior"), 1)
        entry = [j for j in state["journal"] if j["kind"] == "stage_junior"]
        self.assertEqual(len(entry), 1)
        self.assertTrue(entry[0]["ua"] and entry[0]["en"])
        again = self.daily()
        self.assertFalse(again["pet"]["stage"]["celebration"])
        self.assertEqual(self.journal_kinds().count("stage_junior"), 1)

    # -- характер: осі від стилю догляду -----------------------------------
    def test_new_pet_character_is_neutral(self):
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(
            (pet["character"]["play"], pet["character"]["calm"],
             pet["character"]["bond"]), (50, 50, 50))
        self.assertEqual(pet["character"]["kind"], "balanced")

    def care(self, action, stamp=None):
        pet = social_app.miso_state(self.conn, self.uid,
                                    self.stamp if stamp is None else stamp)
        social_app.care_for_miso(self.conn, self.uid, pet, action,
                                 self.stamp if stamp is None else stamp)
        self.conn.commit()
        return social_app.miso_state(self.conn, self.uid,
                                     self.stamp if stamp is None else stamp)

    def test_play_forms_playfulness(self):
        self.seed_pet()
        pet = None
        for _ in range(3):
            pet = self.care("play")
        self.assertEqual(pet["character"]["play"], 59)
        self.assertLess(pet["character"]["calm"], 50)
        self.assertLess(pet["character"]["bond"], 50)

    def test_petting_forms_affection_and_sleep_forms_calm(self):
        self.seed_pet()
        pet = self.care("pet")
        self.assertEqual(pet["character"]["bond"], 53)
        self.assertEqual(pet["character"]["kind"], "balanced")
        pet = self.care("sleep")
        # Сон: спокій +3, але пестощі перед тим уже зсунули осі на -1.
        self.assertEqual(pet["character"]["calm"], 52)
        self.assertEqual(pet["character"]["bond"], 52)

    def test_stopped_petting_does_not_form_character(self):
        self.seed_pet()
        for _ in range(3):
            self.care("pet")
        before = social_app.miso_state(
            self.conn, self.uid, self.stamp)["character"]
        pet = self.care("pet")  # 4-ті за 10 хв Місо м'яко зупиняє.
        self.assertEqual(pet["character"], before)

    def test_axes_regress_slowly_to_neutral(self):
        self.seed_pet(play=80, updated_at=self.stamp - 5 * DAY)
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["character"]["play"], 75)
        self.seed_pet(play=20, updated_at=self.stamp - 5 * DAY)
        pet = social_app.miso_state(self.conn, self.uid, self.stamp)
        self.assertEqual(pet["character"]["play"], 25)

    def test_character_labels(self):
        self.assertEqual(social_app.miso_character(70, 50, 50)["ua"],
                         "Грайливий")
        self.assertEqual(social_app.miso_character(50, 50, 75)["kind"],
                         "bond")
        combo = social_app.miso_character(70, 68, 50)
        self.assertIn("Грайливий", combo["ua"])
        self.assertIn("Спокійний", combo["ua"])
        self.assertEqual(social_app.miso_character(50, 50, 50)["kind"],
                         "balanced")

    # -- вплив характеру: журнал і активність не розходяться ----------------
    def test_neutral_character_keeps_history_identical(self):
        start, end = at(1), at(2)
        plain = social_app.miso_journal_events(7, start, end, 80, 80, 0, 0)
        neutral = social_app.miso_journal_events(
            7, start, end, 80, 80, 0, 0, play=50, calm=50)
        self.assertEqual(plain, neutral)

    def test_playful_character_plays_with_the_ball_more(self):
        start, end = at(1), at(31)
        plain = social_app.miso_journal_events(7, start, end, 80, 80, 0, 0)
        playful = social_app.miso_journal_events(
            7, start, end, 80, 80, 0, 0, play=90)
        count = lambda evts: sum(1 for _t, k in evts if k == "play_ball")
        self.assertGreater(count(playful), count(plain))

    def test_activity_matches_journal_with_character(self):
        # Той самий генератор, ті самі осі: заняття в моменті — це
        # інтервал хронології журналу, а не друга вигадана логіка.
        anchor = at(5, 8)
        events = social_app.miso_journal_events(
            7, anchor, anchor + 13 * 3600, 80, 80, 0, 0, play=90)
        mapped = social_app._MISO_ACTIVITY_FROM_JOURNAL
        playable = [(t, k) for t, k in events if k in mapped]
        self.assertTrue(playable)
        t, kind = playable[0]
        # Перший інтервал хронології: [anchor, t) має вид першої події,
        # і активність у ньому — той самий вид із тим самим початком.
        stamp = anchor + 900  # у межах години: без welcome-пріоритету
        self.assertLess(stamp, t)
        result = social_app.miso_activity(
            7, stamp, 80, 80, 80, 0, 0, anchor=anchor, play=90)
        self.assertEqual(result["kind"], mapped[kind])
        self.assertEqual(result["since"], anchor)


if __name__ == "__main__":
    unittest.main()
