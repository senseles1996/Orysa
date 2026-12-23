"""The optional pool audio track is server-derived and never changes a shot."""
import unittest

import chat_pool as pool


class PoolImpactTests(unittest.TestCase):
    def test_track_does_not_change_geometry_or_events(self):
        for mode in ("quick", "eight", "nine", "pyramid", "free"):
            board = pool.new("pool", mode)
            radius = 12.5 if mode in ("pyramid", "free") else pool.POCKET
            layout = board["balls"]
            events, recorded, impacts = [], [], []
            expected = pool._simulate(layout, 11, 100, radius, events=events, top=75)
            actual = pool._simulate(layout, 11, 100, radius, events=recorded, top=75, impacts=impacts)
            self.assertEqual(expected, actual)
            self.assertEqual(events, recorded)
            self.assertTrue(0 < len(impacts) <= 24)
            previous = -4
            for tick, x, y, strength in impacts:
                self.assertGreaterEqual(tick - previous, 4)
                self.assertIn(tick, [row[0] for row in actual[2]])
                self.assertTrue(0 <= x <= 10 * pool.WIDTH and 0 <= y <= 10 * pool.LENGTH)
                self.assertGreaterEqual(strength, 18)
                previous = tick

    def test_impact_is_at_contact_point_not_ball_centre(self):
        board = pool.new("pool")
        with self.assertRaises(ValueError):
            pool.move("pool", board, 1, dict(angle=0, power=95, impacts=[[123, 0, 0, 999]]))
        pool.move("pool", board, 1, dict(angle=0, power=95))
        self.assertEqual(board["last"]["impacts"][0][1:3], [1200, 1320])

    def test_soft_miss_has_no_clack(self):
        board = pool.new("pool")
        pool.move("pool", board, 1, dict(angle=0, power=1))
        self.assertEqual(board["last"]["impacts"], [])
