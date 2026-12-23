"""Sealed kicks, server adjudication and bounded replay state."""
import json
import unittest

from chat_penalty import bot, move, new, view


class PenaltyTests(unittest.TestCase):
    def setUp(self):
        self.s = new("penalty")

    def play(self, x=90, y=50, power=50, keeper=10, height=50):
        side = self.s["shooter"]
        move("penalty", self.s, 1-side, dict(x=keeper, y=height))
        self.s = json.loads(json.dumps(self.s))
        move("penalty", self.s, side, dict(x=x, y=y, power=power))
        self.assertEqual(view("penalty", self.s, 0), view("penalty", self.s, 1))
        self.assertEqual(self.s["picks"], [None, None])
        return self.s["last"]["result"]

    def test_sealed_and_immutable_in_either_order(self):
        for first in (0, 1):
            before = json.dumps(view("penalty", self.s, 1-first))
            data = dict(x=20, y=60, power=44)
            move("penalty", self.s, first, data)
            self.assertEqual(before, json.dumps(view("penalty", self.s, 1-first)))
            self.assertEqual(view("penalty", self.s, first)["pick"], data)
            with self.assertRaises(LookupError):
                move("penalty", self.s, first, dict(data, power=90))
            move("penalty", self.s, 1-first, dict(x=50, y=20))
            self.assertEqual(self.s["last"]["shooter"], first)
            self.assertEqual(self.s["shooter"], 1-first)

    def test_validate_without_mutating_state(self):
        for player in (0, 1):
            valid = dict(x=50, y=60)
            if not player:
                valid["power"] = 0
            for key in valid:
                for bad in (False, None, [], {}, 0.0, "100", -1, 101, 10**200):
                    with self.assertRaises(ValueError):
                        move("penalty", self.s, player, dict(valid, **{key:bad}))
            for data in (None, 1, [], {}, {"x":21}, dict(valid, winner=0),
                         dict(x=23,y=21) if not player else dict(valid,power=1)):
                with self.assertRaises(ValueError):
                    move("penalty", self.s, player, data)
        for bad_player in (True, 3, -1, None):
            with self.assertRaises(ValueError):
                view("penalty", self.s, bad_player)
        self.assertEqual(self.s, new("penalty"))

    def test_trajectory_placement_power_and_reach(self):
        self.assertEqual(self.play(keeper=90), "save")
        self.assertEqual(self.play(), "goal")
        self.assertEqual(self.play(x=100, power=65), "post")
        self.assertEqual(self.play(y=100, power=100), "miss")
        self.assertEqual(self.play(x=100, power=100), "miss")
        self.assertEqual(self.play(x=90, power=50, keeper=81), "save")
        self.assertEqual(self.play(x=90, power=90, keeper=81), "goal")

    def test_correctly_read_corners_can_be_saved_even_at_maximum_speed(self):
        for side in (8, 92):
            self.assertEqual(self.play(side, 80, 100, side, 80), "save")
            last = self.s["last"]
            self.assertLess(last["velocity"][2], 0)
            self.assertAlmostEqual(last["seconds"] * -last["velocity"][2], 10.55, places=4)
            self.assertLessEqual(abs(last["keeper"][0]), 3.4)

    def test_replay_matches_calibrated_kick_at_goal_line(self):
        self.assertEqual(self.play(80, 70, 50, 10, 20), "goal")
        last = self.s["last"]
        t = last["seconds"]
        vx, vy, vz = last["velocity"]
        self.assertAlmostEqual(vx*t, 2.10, places=4)
        self.assertAlmostEqual(.11 + vy*t - 4.905*t*t, .11 + .0219*70, places=4)
        self.assertAlmostEqual(11 + vz*t, 0, places=4)
        self.assertEqual(self.s["history"], [True])

    def test_early_finish_both_sides(self):
        for winner in (0, 1):
            self.s = new("penalty")
            for _ in range(6):
                self.play(keeper=10 if self.s["shooter"] == winner else 90)
            self.assertTrue(self.s["done"])
            self.assertEqual(self.s["winner"], winner)
            with self.assertRaises(LookupError):
                move("penalty", self.s, 0, {"x":0, "y":0})

    def test_sudden_death_compares_pairs_and_history_is_bounded(self):
        for _ in range(22):
            self.play()
            self.assertFalse(self.s["done"])
            self.assertLessEqual(len(self.s["history"]), 10)
        self.play()
        self.assertFalse(self.s["done"])
        self.play(keeper=90)
        self.assertEqual(self.s["scores"], [12,11])
        self.assertEqual(self.s["winner"], 0)
        self.assertTrue(self.s["done"])

    def test_curved_shots_change_save_and_post_outcomes(self):
        for spin, expected in ((-100, "save"), (0, "goal"), (100, "post")):
            state = new("penalty")
            hidden = json.dumps(view("penalty", state, 1))
            move("penalty", state, 0, dict(x=91, y=50, power=50, spin=spin))
            self.assertEqual(hidden, json.dumps(view("penalty", state, 1)))
            state = json.loads(json.dumps(state))
            move("penalty", state, 1, dict(x=78, y=50))
            last = state["last"]
            self.assertEqual(expected, last["result"])
            self.assertEqual(last["spin"], spin)
            self.assertEqual(last["ax"], 13.5 * spin / 100)
            self.assertEqual(view("penalty", state, 0), view("penalty", state, 1))

    def test_curved_replay_reaches_the_same_point_as_server_physics(self):
        for spin in (-100, 100):
            state = new("penalty")
            move("penalty", state, 1, dict(x=0, y=50))
            move("penalty", state, 0, dict(x=50, y=50, power=50, spin=spin))
            last = state["last"]
            self.assertEqual(last["result"], "goal")
            t = last["seconds"]
            vx = last["velocity"][0]
            # The ball first travels across the chord, then curls back.
            self.assertLess(vx * spin, 0)
            x = vx*t + .5*last["ax"]*t**2
            self.assertAlmostEqual(x, .58*.5*(13.5 * spin / 100)*(11/25.5)**2, places=4)

    def test_rejects_bad_spin_or_keeper_spin(self):
        for spin in (True, False, 101, -101, 1.0, "1", None, [], {}, 10**100):
            with self.assertRaises(ValueError):
                move("penalty", self.s, 0, dict(x=20, y=45, power=50, spin=spin))
        with self.assertRaises(ValueError):
            move("penalty", self.s, 1, dict(x=60, y=44, spin=0))
        self.assertEqual(self.s, new("penalty"))

    def test_bot_needs_no_sealed_picks_and_always_returns_a_legal_move(self):
        # Only pass public fields, even after the opponent has committed.
        for _ in range(32):
            state = new("penalty")
            for first in (0, 1):
                for player in (first, 1-first):
                    public = {key: state[key] for key in ("shooter", "done")}
                    move("penalty", state, player, bot(public, player))
                self.assertEqual(state["last"]["shooter"], first)
        with self.assertRaises(LookupError):
            bot({"done": True, "shooter": 1}, 1)
        with self.assertRaises(ValueError):
            bot(self.s, False)
