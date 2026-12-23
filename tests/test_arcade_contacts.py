import unittest

import chat_live_physics as live
import chat_pool
import chat_sky


class Contacts(unittest.TestCase):
    def test_rail_separating_after_ball_collision(self):
        for axis, limit in enumerate((chat_pool.WIDTH, chat_pool.LENGTH)):
            for side in (-1, 1):
                ball = [100, 100, 0, 0]
                ball[axis] = 7.9 if side < 0 else limit-7.9
                ball[axis+2] = -side*80
                self.assertFalse(chat_pool._wall(ball))
                self.assertEqual(ball[axis+2], -side*80)
                self.assertEqual(ball[axis], 8 if side < 0 else limit-8)

    def test_front_of_post_rebounds_before_flat_rail(self):
        for side in (-1, 1):
            for post in (-1.225, 1.225):
                s = live.new('hockey')
                s['ball'].update(x=post, z=side*5.04, vz=side*6)
                live._hockey(s)
                self.assertLess(side*s['ball']['vz'], 0)
                self.assertAlmostEqual(side*s['ball']['z'], 5.43-.14-live._PUCK)

    def test_net_height_at_crossing(self):
        for vy, fault in ((4, True), (-4, False)):
            s = live.new('tennis')
            s.update(hitter=0, landed=False)
            s['ball'].update(x=0, z=.01, vz=-10, y=.64+live._BALL-vy*.004, vy=vy)
            live._tennis(s)
            self.assertEqual(sum(s['scores']), int(fault))

    def test_skip_is_in_replay(self):
        s = dict(field=[315]*201, pilots=[[72,301,100],[700,301,100]], wind=0, water=460)
        for power in range(10, 25):
            flight = chat_sky._flight(s,[0,2,14,power])
            self.assertTrue(flight['skip'])
            self.assertIn(309, [y for x,y in flight['path'][:-1]])
