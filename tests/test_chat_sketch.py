import unittest

import chat_sketch as sketch


class SketchTests(unittest.TestCase):
    def test_limits_and_turns(self):
        s = sketch.new("sketch")
        for bad in (None, [], [1], [3, False], [-1, 4], [1, 256], [0]*130):
            with self.assertRaises(ValueError):
                sketch.move("sketch", s, 0, {"points": bad})
        for turn in range(24):
            player = (turn + 1) % 2
            sketch.move("sketch", s, player, {"points": [0, 255, 42, 80]})
            with self.assertRaises(ValueError):
                sketch.move("sketch", s, player, {"points": [0, 1]})
        self.assertTrue(s["done"])
        self.assertEqual(len(s["lines"]), 24)
        with self.assertRaises(ValueError):
            sketch.move("sketch", s, 1, {"points": [1, 2]})
