"""Replay genuine, single-shot inputs through the solo session boundary."""
import itertools
import json
import math
import unittest

import chat_pool
import chat_pool_drills as drills
import chat_solo

# angle in tenths of a degree, power, optional horizontal and vertical tip
SOLUTIONS = (
    (2700, 40), (876, 46), (3232, 52), (339, 65), (2110, 68),
    (2977, 55), (1209, 68), (3477, 68), (3502, 68), (1858, 84),
    (900, 90, 0, 90), (3217, 90, 0, -90), (159, 64, 0, 90),
    (2033, 90, 0, -90), (2363, 90, 90, 0),
    (2934, 70), (1331, 78), (222, 70), (1955, 78), (587, 70),
    (1205, 78), (3034, 70), (2406, 78), (1391, 70), (3325, 78),
    (2700, 50), (1322, 55), (162, 84), (3203, 68), (1663, 84),
)


class Drills(unittest.TestCase):
    def test_all_thirty_lessons_solvable(self):
        self.assertEqual(drills.COUNT, len(SOLUTIONS))
        practice = chat_solo.Practice()
        layouts = set()
        for level, solution in enumerate(SOLUTIONS, 1):
            with self.subTest(level=level):
                shot = dict(zip(("angle", "power", "side", "top"), solution))
                game = practice.action(None, 1, 2, 0, dict(
                    action="solo", game="pool", options=dict(mode="drill", level=level)))
                self.assertFalse(game["bot"])
                board = game["board"]
                layouts.add(json.dumps(board["balls"]))
                for pair in itertools.combinations(board["balls"], 2):
                    self.assertGreater(math.dist(*pair), 2*chat_pool.RADIUS)
                for field in ("title", "objective"):
                    self.assertEqual(len(board["drill"][field]), 2)
                self.assertFalse(set(shot).intersection(board["drill"]))
                command = dict(action="solo-move", id=game["id"], revision=0, move=shot)
                result = practice.action(None, 1, 2, 0, command)
                self.assertEqual(result["status"], "complete")
                self.assertEqual(result["board"]["drill"]["stars"], 3)
                self.assertEqual(result["board"]["winner"], 0)
                self.assertEqual(result["board"]["scores"], [3, 0])
                self.assertFalse(result["bot"])
                self.assertRaises(LookupError, practice.action, None, 1, 2, 0, command)
                reopen = dict(action="solo-open", id=game["id"])
                self.assertRaises(LookupError, practice.action, None, 2, 1, 0, reopen)
                self.assertEqual(practice.action(None, 1, 2, 0, reopen), result)
                replay = json.loads(json.dumps(board))
                drills.move(replay, shot)
                self.assertEqual(replay, result["board"])
        self.assertEqual(len(layouts), 30)

    def test_levels_and_shot_validation(self):
        for level in (True, 1.0, None, -1, 0, "1", 31):
            self.assertRaises(ValueError, drills.new, level)
        self.assertRaises(ValueError, chat_pool.new, "pool", "drill")
        practice = chat_solo.Practice()
        for options in [dict(mode="drill"), dict(mode="drill", level=1, stars=3)]:
            self.assertRaises(ValueError, practice.action, None, 1, 2, 0,
                              dict(action="solo", game="pool", options=options))
        board = drills.new(1)
        for key in ("events", "pocket", "winner", "level", "stars"):
            bad = {"angle": 2700, "power": 50, key: 1}
            self.assertRaises(ValueError, drills.move, board, bad)
            self.assertEqual(board, drills.new(1))

    def test_stopping_distance_and_scratch(self):
        for power, expected in [(40, 1), (45, 2), (55, 3)]:
            board = drills.new(6)
            drills.move(board, dict(angle=2977, power=power))
            self.assertEqual(board["drill"]["stars"], expected)
        for angle, power in [(900, 60), (2700, 11)]:
            board = drills.new(1)
            drills.move(board, dict(angle=angle, power=power))
            self.assertEqual(board["last"]["scratch"], angle == 900)
            self.assertTrue(board["done"])
            self.assertEqual(board["winner"], 1)
            self.assertEqual(board["drill"]["stars"], 0)

    def test_shot_type_and_pocket_must_match(self):
        # A real, direct 1-ball pot must not pass a different exercise.
        for level in (2, 16, 21, 26, 30):
            board = drills.new(level)
            board["balls"] = drills.new(1)["balls"]
            if level != 2:
                board["drill"]["pocket"] = [0, 210]
            drills.move(board, dict(angle=2700, power=45))
            self.assertIn(1, board["last"]["potted"])
            self.assertEqual(board["drill"]["stars"], 0)
