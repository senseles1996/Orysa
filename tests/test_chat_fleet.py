"""Compact naval duel. The service serializes moves and authenticates the seat."""
import json
import unittest

import chat_fleet as fleet


class FleetTests(unittest.TestCase):
    def test_layout_and_hidden_ships(self):
        for _ in range(40):
            state = json.loads(json.dumps(fleet.new("fleet")))
            for seat, ships in enumerate(state["fleets"]):
                self.assertEqual(list(map(len, ships)), [3, 2, 2, 1])
                for i, ship in enumerate(ships):
                    self.assertTrue(all(0 <= n < 36 for n in ship))
                    self.assertTrue(len({n // 6 for n in ship}) == 1 or len({n % 6 for n in ship}) == 1)
                    self.assertTrue(ship in [list(range(ship[0], ship[0] + len(ship) * d, d)) for d in (1, 6)])
                    for prev in ships[:i]:
                        self.assertTrue(all(max(abs(a // 6 - b // 6), abs(a % 6 - b % 6)) > 1
                                            for a in ship for b in prev))
                board = fleet.view("fleet", state, seat)
                self.assertEqual(board["target"], "-" * 36)
                self.assertEqual(board["mine"].count("s"), 8)
                self.assertEqual(set(board), {"mine", "target", "turn", "ownLeft", "enemyLeft", "last", "winner"})
                self.assertEqual(board["turn"], seat == 1)

    def test_miss_turn_and_rejections(self):
        state = fleet.new("fleet")
        before = json.dumps(state)
        for bad in (None, True, 0.0, "1", -1, 36, [], {}):
            with self.assertRaises(ValueError):
                fleet.move("fleet", state, 1, {"cell": bad})
        with self.assertRaises(LookupError):
            fleet.move("fleet", state, 0, {"cell": 0})
        self.assertEqual(json.dumps(state), before)
        for seat in (1, 0):
            water = fleet.view("fleet", state, 1 - seat)["mine"].index("-")
            fleet.move("fleet", state, seat, {"cell": water})
            self.assertEqual(fleet.view("fleet", state, seat)["target"][water], "o")
            self.assertTrue(fleet.view("fleet", state, 1 - seat)["turn"])
            with self.assertRaises(LookupError):
                fleet.move("fleet", state, seat, {"cell": (water + 1) % 36})
        with self.assertRaises(LookupError):
            fleet.move("fleet", state, 1, {"cell": state["shots"][1][0]})

    def test_sink_and_finish(self):
        state = fleet.new("fleet")
        for i, ship in enumerate(state["fleets"][0]):
            for j, cell in enumerate(ship):
                self.assertTrue(fleet.view("fleet", state, 1)["turn"])
                fleet.move("fleet", state, 1, {"cell": cell})
                board = fleet.view("fleet", state, 1)
                self.assertEqual(board["last"], [1, cell])
                self.assertNotIn("s", board["target"])
                self.assertEqual(board["target"][cell], "x" if j + 1 == len(ship) else "h")
            self.assertTrue(all(board["target"][cell] == "x" for cell in ship))
            self.assertEqual(board["enemyLeft"], 3 - i)
            if i == 0:
                with self.assertRaises(LookupError):
                    fleet.move("fleet", state, 1, {"cell": board["target"].index(".")})
        self.assertTrue(state["done"])
        self.assertEqual(board["winner"], 1)
        self.assertFalse(board["turn"])
        self.assertEqual(fleet.view("fleet", state, 0)["ownLeft"], 0)
        with self.assertRaises(LookupError):
            fleet.move("fleet", state, 1, {"cell": 0})
