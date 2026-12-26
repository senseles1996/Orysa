"""Sub-tick contacts, stroke response and deterministic live sports."""
import json
from math import hypot
import unittest

import chat_live_physics as physics


TICK = 1 / physics.HZ
REST = [None, None]


def court(sport):
    state = physics.new(sport)
    state.update(countdown=0., launch=False)
    return state


class SportRefinement(unittest.TestCase):
    def test_swept_swipe_is_detected_from_both_ends(self):
        # Both endpoints are outside the bat. The paths graze in between.
        for player, sign in enumerate((1, -1)):
            state = court('hockey')
            state['ball'].update(x=.746*sign, z=4.42*sign, vz=16.8*sign)
            targets = REST[:]
            targets[player] = [0., 0.]
            physics.step(state, TICK, targets)
            self.assertEqual(state['event']['kind'], 'strike')
            self.assertEqual(state['event']['by'], player)
            ball = state['ball']
            self.assertGreater(ball['vx']*sign, 0.)
            self.assertLessEqual(hypot(ball['vx'], ball['vz']), 17.201)
            self.assertLess(state['event']['z']*sign, ball['z']*sign)
            physics.step(state, TICK, targets)
            self.assertEqual(state['rally'], 1)

    def test_near_miss_does_not_impulse_the_puck(self):
        state = court('hockey')
        state['ball'].update(x=.753, z=4.42, vz=16.8)
        physics.step(state, TICK, [[0., 0.], None])
        self.assertIsNone(state['event'])
        self.assertEqual(state['rally'], 0)
        self.assertEqual(state['ball']['vx'], 0.)

    def test_bot_steps_in_for_slow_returns_only(self):
        def depth(speed):
            state = court('hockey')
            state['ball'].update(z=-2.5, vz=-speed)
            return physics._ai_target(state, 1)[1]
        self.assertLess(depth(4.), depth(12.))

    def test_edge_landing_is_judged_at_contact(self):
        for sign in (-1, 1):
            for start, inside in ((2.97, True), (2.999, False)):
                state = court('tennis')
                state['ball'].update(x=start*sign, vx=8.*sign, vy=-6., y=.157, z=-2.3, vz=-9.)
                physics.step(state, TICK, REST)
                if inside:
                    self.assertTrue(state['landed'])
                    self.assertEqual(state['event']['kind'], 'bump')
                    self.assertLess(abs(state['event']['x']), 3.)
                    self.assertGreater(abs(state['ball']['x']), 3.)
                    self.assertGreater(state['ball']['y'], physics._BALL)
                else:
                    self.assertEqual(state['scores'], [0, 1])

    def test_forward_stroke_kicks_lower_and_faster(self):
        for player, sign in enumerate((1, -1)):
            results = []
            for drive in (-5., 0., 11.):
                state = court('tennis')
                state['ball'].update(y=.87, z=4.3*sign)
                state['players'][player].update(vz=-drive*sign)
                physics._return_ball(state, player, 0.)
                self.assertAlmostEqual(state['topspin'], drive/(5 if drive < 0 else 11))
                # Identical incident velocity isolates the bounce response.
                state['ball'].update(y=.157, vy=-6., z=-2.*sign, vz=-9.*sign)
                physics.step(state, TICK, REST)
                self.assertEqual(state['topspin'], 0.)
                self.assertTrue(state['landed'])
                results.append(state['ball'])
            for slow, fast in zip(results, results[1:]):
                self.assertLess(fast['vy'], slow['vy'])
                self.assertGreater(abs(fast['vz']), abs(slow['vz']))

    def test_recovery_from_legacy_snapshot(self):
        state = court('tennis')
        del state['topspin']
        state['ball'].update(y=.16, vy=-3., z=-2., vz=-8.)
        other = json.loads(json.dumps(state))
        other['topspin'] = 0.
        physics.step(state, .1, REST)
        for _ in range(12):
            physics.step(other, TICK, REST)
        self.assertEqual(physics.view(state), physics.view(other))

    def test_bank_continues_after_the_cushion_contact(self):
        for sign in (-1,1):
            state = court("hockey")
            limit = physics._WIDTH-physics._PUCK
            state["ball"].update(x=sign*(limit-.02), vx=sign*12, z=.4, vz=3.)
            physics.step(state,TICK,REST)
            b, event = state["ball"], state["event"]
            self.assertEqual(event["kind"], "bump")
            self.assertAlmostEqual(event["x"]*sign, limit, places=3)
            self.assertLess(event["z"], b["z"])
            self.assertLess(sign*b["x"], limit-.065)
            self.assertGreater(sign*b["x"], limit-.08)
            self.assertLess(sign*b["vx"], 0.)

    def test_tennis_sweep_crossing_before_the_end_of_tick(self):
        # Ball enters the blade depth window while still inside the rim.
        # The rapidly moving racket has already passed it at the next tick.
        for i, sign in enumerate((1,-1)):
            for x, expected in ((.62, True),(.70,False)):
                state = court("tennis")
                state.update(landed=True, hitter=1-i)
                state["ball"].update(x=x*sign,z=4.26*sign,y=.87,vz=10.*sign)
                targets = REST[:]
                targets[i] = [-1., (4.56-3.55)/(5.21-3.55)]
                physics.step(state,TICK,targets)
                self.assertEqual(state["rally"],int(expected))
                if expected:
                    self.assertEqual(state["event"]["by"],i)
                    self.assertGreater(state["event"]["z"]*sign, state["ball"]["z"]*sign)
                    self.assertLess(state["ball"]["vz"]*sign,0.)
