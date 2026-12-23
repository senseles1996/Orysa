"""Geometric regression checks for the 120 Hz air hockey solver."""
from itertools import product
from math import hypot, sqrt
import unittest

import chat_live_physics as live


class HockeyStudio(unittest.TestCase):
    def test_crossing_the_post_between_two_clear_samples(self):
        radius = live._PUCK + .14
        for wing, side in product((-1, 1), repeat=2):
            with self.subTest(wing=wing, side=side):
                s = live.new('hockey')
                b = s['ball']
                b.update(x=wing*.85, z=side*5.37, vz=side*15.6)
                dx = 1.225-.85
                for z in (5.37, 5.37+15.6*.9991/live.HZ):
                    self.assertGreater(hypot(dx, z-5.43), radius)
                live._hockey(s)
                self.assertEqual(s['event']['kind'], 'bump')
                self.assertAlmostEqual(b['z']*side, 5.43-sqrt(radius**2-dx**2))
                self.assertLess(b['vx']*wing, 0)
                self.assertGreater(b['vz']*side, 0)
                self.assertEqual(s['scores'], [0, 0])

    def test_shot_just_clear_of_the_inside_edge_scores(self):
        for side in (-1, 1):
            s = live.new('hockey')
            s['ball'].update(x=.847, z=side*5.37, vz=side*15.6)
            live._hockey(s)
            self.assertIsNone(s['event'])
            live._hockey(s)
            self.assertEqual(s['event']['kind'], 'goal')
            self.assertEqual(s['scores'], [0, 1] if side > 0 else [1, 0])

    def test_outer_post_is_occluded_by_the_end_rail(self):
        for wing, side in product((-1, 1), repeat=2):
            s = live.new('hockey')
            b = s['ball']
            b.update(x=wing*1.55, z=side*5.15, vz=side*15.6)
            live._hockey(s)
            self.assertAlmostEqual(s['event']['z']*side, live._END-live._PUCK)
            self.assertAlmostEqual(b['vx'], 0)
            self.assertLess(b['vz']*side, 0)

    def test_corner_banks_resolve_in_order_of_arrival(self):
        for wing, side in product((-1, 1), repeat=2):
            for x, z, last in ((2.708, 5.145, 'x'), (2.758, 5.105, 'z')):
                with self.subTest(wing=wing, side=side, last=last):
                    s = live.new('hockey')
                    b = s['ball']
                    b.update(x=wing*x, z=side*z, vx=wing*10., vz=side*11.)
                    live._hockey(s)
                    rail = live._WIDTH if last == 'x' else live._END
                    self.assertAlmostEqual(abs(s['event'][last]), rail-live._PUCK)
                    self.assertLess(wing*b['vx'], 0)
                    self.assertLess(side*b['vz'], 0)
                    self.assertLess(abs(b['x']), live._WIDTH-live._PUCK)
                    self.assertLess(abs(b['z']), live._END-live._PUCK)

    def test_grazing_contact_preserves_tangential_speed(self):
        for wing in (-1, 1):
            s = live.new('hockey')
            b = s['ball']
            b.update(vx=wing*.015, vz=12.)
            live._impact(s, -wing, 0)
            self.assertLess(wing*b['vx'], 0)
            self.assertLess(12.-b['vz'], .006)
            self.assertLess(b['vz'], 12.)
            self.assertLess(abs(b['spin']), .05)
