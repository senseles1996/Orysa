"""Test player-visible views, simultaneous choices, six sectors and three clues."""
import json
import unittest

from chat_adventures import move, new, view


class AdventureGames(unittest.TestCase):
    def test_sealed_moves_and_bad_input(self):
        for game in ("race", "detective"):
            state = new(game)
            before = json.dumps(view(game, state, 0))
            for bad in (None, [], {}, {"pick": False}, {"pick": -1}, {"pick": 2.0},
                        {"pick": "0"}, {"pick": 3 if game == "race" else 4}):
                with self.assertRaises(ValueError):
                    move(game, state, 1, bad)
            move(game, state, 1, {"pick": 0})
            with self.assertRaises(LookupError):
                move(game, state, 1, {"pick": 1})
            self.assertEqual(before, json.dumps(view(game, state, 0)))
            self.assertEqual(view(game, state, 1)["pick"], 0)

    def test_race_scores_and_finish(self):
        for advantage in (0, 1, 2):
            state = new("race")
            self.assertCountEqual(view("race", state, 0)["track"], [0, 1, 2] * 2)
            for lap in range(6):
                self.assertFalse(state["done"])
                pick = state["track"][lap]
                move("race", state, 0, {"pick": pick})
                move("race", state, 1, {"pick": (pick + advantage) % 3})
                state = json.loads(json.dumps(state))
                score = [[3, 3], [3, 4], [5, 2]][advantage]
                for player in (0, 1):
                    info = view("race", state, player)
                    self.assertIsNone(info["pick"])
                    self.assertEqual(info["last"]["gain"], score)
                    self.assertEqual(info["scores"], [x * (lap + 1) for x in score])
            self.assertTrue(state["done"])
            with self.assertRaises(LookupError):
                move("race", state, 1, {"pick": 0})

    def test_solve_from_clues_only(self):
        for _ in range(40):
            state = new("detective")
            for step in range(3):
                candidates = []
                for player in (1, 0):
                    info = view("detective", state, player)
                    self.assertNotIn("answer", info)
                    self.assertNotIn("first_clue", info)
                    self.assertEqual(len(info["trail"]), step)
                    kind, value = info["clue"]
                    matches = set()
                    for i, (a, b, c) in enumerate(info["rows"]):
                        clues = ((b, c % 2), (b, c >= 5), (a > c, b % 2))[step]
                        if clues[kind] == value:
                            matches.add(i)
                    self.assertEqual(len(matches), 2)
                    candidates.append(matches)
                answer, = candidates[0] & candidates[1]
                for player in (0, 1):
                    move("detective", state, player, {"pick": answer})
                    state = json.loads(json.dumps(state))
                self.assertEqual(view("detective", state, 0)["trail"][step], info["rows"][answer])
            self.assertTrue(state["done"])
            self.assertEqual(state["lives"], 3)

    def test_loss_and_reveal(self):
        state = new("detective")
        for round_no in range(3):
            self.assertNotIn("answer", view("detective", state, 1))
            move("detective", state, 1, {"pick": 0})
            move("detective", state, 0, {"pick": 1})
            self.assertEqual(view("detective", state, 1)["lives"], 2 - round_no)
        self.assertTrue(state["done"])
        self.assertEqual(view("detective", state, 1)["answer"], state["answer"])
        with self.assertRaises(LookupError):
            move("detective", state, 0, {"pick": 0})
