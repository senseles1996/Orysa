"""Free pyramid through physics, wire commands, practice and shared persistence."""
import copy
import json
import sqlite3
import unittest

import chat_boards as boards
import chat_pool as pool
import chat_solo


def strike(state, angle=900, power=48, **options):
    pool.move("pool", state, state["turn"], dict(angle=angle, power=power, **options))
    return state["last"]


def endgame(*balls):
    state = pool.new("pool", "free")
    state.update(last={"player": 0}, balls=list(balls)+[None]*(16-len(balls)),
                 scores=[7, 9-len(balls)])
    return state


class FreePyramid(unittest.TestCase):
    def test_break_selection_and_legacy_reject_extra_keys(self):
        for mode in ("quick", "eight", "nine", "pyramid"):
            with self.assertRaises(ValueError):
                strike(pool.new("pool", mode), cue=0)
        state = pool.new("pool", "free")
        self.assertEqual(state["balls"], pool.new("pool", "pyramid")["balls"])
        original = copy.deepcopy(state)
        for cue in (1, 15, -1, 16, True, False, 0.0, "0", [], {}, None):
            with self.subTest(cue=cue), self.assertRaises(ValueError):
                strike(state, cue=cue)
        self.assertEqual(state, original)
        strike(state, 0, 91)
        strike(original, 0, 91, cue=0)
        self.assertEqual(state, original)
        self.assertEqual(state["last"]["cue"], 0)
        self.assertFalse(state["last"]["foul"])
        self.assertLess(len(json.dumps(state)), 64000)

    def test_reject_unavailable_ball_and_forged_results_without_mutation(self):
        state = endgame([120, 210], [183, 210])
        original = copy.deepcopy(state)
        for data in (dict(cue=2), dict(cue=1, side=101), dict(cue=1, foul=False),
                     dict(cue=1, cuePotted=True), dict(cue=1, potted=[0, 1])):
            with self.assertRaises(ValueError):
                strike(state, **data)
        self.assertEqual(original, state)

    def test_selected_ball_is_zero_in_replay_and_new_layout(self):
        state = endgame([183, 210], [120, 210])
        original = state["balls"]
        shot = strike(state, cue=1)
        self.assertEqual(shot["frames"][0][:7], [0, 0, 1200, 2100, 1, 1830, 2100])
        self.assertEqual(original[:2], [[183, 210], [120, 210]])
        self.assertEqual(shot["cue"], 1)
        self.assertEqual(shot["potted"], [1])
        self.assertFalse(shot["cuePotted"] or shot["scratch"] or shot["foul"])
        self.assertIsNotNone(state["balls"][0])
        self.assertEqual(state["scores"], [7, 8])
        self.assertEqual(state["winner"], 1)
        self.assertRaises(LookupError, strike, state)

    def test_contact_then_cue_alone_scores_without_respot(self):
        state = endgame([218, 213], [204.5, 124], [64, 320])
        shot = strike(state, 1670, 36, cue=1)
        self.assertEqual(shot["potted"], [0])
        self.assertTrue(shot["cuePotted"])
        self.assertFalse(shot["scratch"] or shot["foul"])
        self.assertEqual(state["scores"], [7, 7])
        self.assertEqual(state["turn"], 1)
        self.assertFalse(state["done"])
        self.assertEqual(state["balls"][:3], [[196.372, 311.249], None, [64, 320]])
        self.assertEqual(state["balls"].count(None), sum(state["scores"]))

    def test_miss_and_scratch_pass_without_penalty(self):
        for power, scratch in ((1, False), (48, True)):
            state = endgame(list(pool.HOME), [120, 210])
            shot = strike(state, power=power, cue=1)
            self.assertTrue(shot["foul"])
            self.assertIs(shot["scratch"], scratch)
            self.assertIs(shot["cuePotted"], scratch)
            self.assertEqual(shot["potted"], [])
            self.assertEqual(state["turn"], 0)
            self.assertEqual(state["scores"], [7, 7])
            self.assertNotEqual(state["balls"][0], state["balls"][1])
            self.assertIsNotNone(state["balls"][0])

    def test_follow_pots_both_and_preserves_last_cue_at_seven_all(self):
        for extra in ([], [[80, 120]]):
            state = endgame([120, 210], [189, 210], *extra)
            shot = strike(state, power=100, top=100)
            self.assertTrue(shot["cuePotted"])
            self.assertFalse(shot["scratch"])
            self.assertEqual(shot["potted"], [1, 0] if extra else [1])
            self.assertTrue(state["done"])
            self.assertEqual(state["scores"], [7, 8])
            self.assertIsNotNone(state["balls"][0])
            self.assertEqual(state["balls"].count(None), 15)

    def test_solo_bot_can_pick_another_ball_even_before_first_pot(self):
        practice = chat_solo.Practice()
        def run(**data):
            return practice.action(None, 1, 2, 0, data)
        game = run(action="solo", game="pool", options={"mode": "free"})
        mid = game["id"]
        game = run(action="solo-move", id=mid, revision=0, move={"angle": 0, "power": 1})
        self.assertTrue(game["bot"])
        game = run(action="solo-bot", id=mid, revision=1)
        self.assertGreater(game["board"]["last"]["cue"], 0)
        self.assertEqual(game, run(action="solo-open", id=mid))

    def test_shared_invite_move_and_reopen(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""CREATE TABLE messages(id INTEGER PRIMARY KEY,sender_id,recipient_id,body,created_at);
            CREATE TABLE dm_hides(hider_id,message_id,user_id);""" + boards.SCHEMA)
        def run(actor, **data):
            return boards.change(db, actor, 3-actor, 0, json.loads(json.dumps(data)))
        game = run(1, action="invite", game="pool", options={"mode": "free"})
        mid = game["id"]
        command = dict(action="move", id=mid, revision=0, move=dict(cue=1, angle=0, power=1))
        with self.assertRaises(ValueError):
            run(2, **command)
        self.assertEqual(run(1, action="open", id=mid)["revision"], 0)
        run(2, action="move", id=mid, revision=0, move=dict(angle=0, power=1))
        command["revision"] = 1
        result = run(1, **command)
        self.assertEqual(result["board"]["last"]["cue"], 1)
        self.assertEqual(run(2, action="open", id=mid)["board"], result["board"])
        with self.assertRaises(LookupError):
            run(1, **command)
