"""Temporal order of tennis impacts and transfer of pace across the blade."""
import unittest

import chat_live_physics as court


class TennisStudio(unittest.TestCase):
    @staticmethod
    def low_ball(receiver, z, landed):
        side = 1-2*receiver
        state = court.new('tennis')
        state.update(countdown=0., launch=False, landed=landed, hitter=1-receiver)
        state['ball'].update(y=.171, vy=-4., z=z*side, vz=10.*side)
        court.step(state, 1/court.HZ, [None, None])
        return state

    def test_low_return_and_second_bounce_in_same_tick_are_ordered(self):
        for receiver in (0, 1):
            saved = self.low_ball(receiver, 4.29, True)
            self.assertEqual(saved['scores'], [0, 0])
            self.assertEqual(saved['event']['kind'], 'strike')
            self.assertEqual(saved['event']['by'], receiver)
            self.assertAlmostEqual(saved['event']['y'], .165, places=3)
            late = self.low_ball(receiver, 4.23, True)
            self.assertEqual(late['event']['kind'], 'goal')
            self.assertEqual(late['event']['by'], 1-receiver)
            self.assertEqual(late['event']['y'], .147)

    def test_first_bounce_limits_the_legal_part_of_the_swing(self):
        for receiver in (0, 1):
            scoop = self.low_ball(receiver, 4.29, False)
            self.assertEqual(scoop['event']['kind'], 'strike')
            self.assertAlmostEqual(scoop['event']['y'], .147, places=3)
            # The ball was next to the paddle earlier this tick but already
            # behind it when it first bounced. A volley would be illegal.
            passed = self.low_ball(receiver, 4.66, False)
            self.assertEqual(passed['event']['kind'], 'bump')
            self.assertTrue(passed['landed'])

    def test_net_fault_is_located_at_the_tape(self):
        state = court.new('tennis')
        state.update(countdown=0., launch=False)
        state['ball'].update(z=.031, vz=-10., y=.52, vy=.7)
        court.step(state, 1/court.HZ, [None, None])
        self.assertEqual(state['scores'], [0, 1])
        self.assertEqual(state['event']['z'], 0.)
        self.assertAlmostEqual(state['event']['y'], .522, places=3)

    def test_block_inherits_pace_and_spin_but_loses_power_at_the_rim(self):
        def block(speed, spin=0., offset=0.):
            state = court.new('tennis')
            state['ball'].update(x=offset, z=4.305, vz=speed, y=.87, spin=spin)
            court._return_ball(state, 0, offset)
            return state['ball']

        self.assertGreater(abs(block(12.)['vz']), abs(block(8.)['vz']))
        self.assertLess(abs(block(9., offset=.66)['vz']), abs(block(9.)['vz']))
        self.assertGreater(block(9., spin=5.)['spin'], 0.)
        self.assertAlmostEqual(block(9., spin=5.)['spin'], -block(9., spin=-5.)['spin'])
