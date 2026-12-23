"""Deterministic, CPU-only checks for the live court simulation."""
from copy import deepcopy
import json
from math import hypot
import random
import unittest

import chat_live_physics as game


SPORTS = ('tennis', 'hockey')
TICK = 1/game.HZ
REST = (None, None)


def in_play(sport):
    state = game.new(sport)
    state.update(countdown=0., launch=False)
    return state


class LivePhysicsTest(unittest.TestCase):
    def test_targets_are_positions_only_and_validation_is_atomic(self):
        self.assertRaises(ValueError, game.new, 'pool')
        s = game.new('tennis')
        before = deepcopy(s)
        for target in (False, {}, [], [True, .5], [0, 2], [1, 0, 1], [0, -1],
                       [2**4000, .2], [float('inf'), .2], [0, float('nan')], {'scores': [5,0]}):
            self.assertRaises(ValueError, game.step, s, .1, [[0,1],target])
        for dt in (None, False, -1, '50', float('nan'), float('inf')):
            self.assertRaises(ValueError, game.step, s, dt, REST)
        for bot in (True, -1, 2):
            self.assertRaises(ValueError, game.step, s, .1, REST, bot)
        self.assertEqual(before, s)
        view = game.view(s)
        view['ball']['x'] = view['players'][0]['x'] = view['scores'][1] = 5
        self.assertEqual(before, s)

    def test_fixed_timestep_jitter_and_long_gap(self):
        for sport in SPORTS:
            a, b = game.new(sport), game.new(sport)
            targets = [[.15,.34],None]
            for _ in range(5):
                for duration in (.001,.008,.006,.29,.695):
                    game.step(a,duration,targets,1)
                for _ in range(30):
                    game.step(b,1/30,targets,1)
            self.assertEqual(game.view(a), game.view(b))
            self.assertEqual(a['tick'],5*game.HZ)
            game.step(b, 3600, targets)
            self.assertEqual(b['tick'],6*game.HZ)

    def test_local_coordinates_speed_limit_and_resume(self):
        for sport in SPORTS:
            s = game.new(sport)
            t = [[1,0],[1,0]]
            initial = s['players'][0].copy()
            game.step(s,TICK,t)
            a,b = s['players']
            self.assertLessEqual(hypot(a['x'],a['z']-initial['z']),18*TICK+.00001)
            game.step(s,1,t)
            self.assertEqual(a['x'],-b['x'])
            self.assertEqual(a['z'],-b['z'])
            self.assertTrue(0 < a['x'] < 3 and 0 < a['z'] <= 5.4)
            game.step(s,.5,t)
            frozen = s['ball'].copy()
            self.assertNotEqual(frozen['vz'],0)
            s['countdown'] = 1.2
            game.step(s,1,REST)
            game.step(s,.2,REST)
            self.assertEqual(frozen,s['ball'])
            game.step(s,TICK,REST)
            self.assertNotEqual(frozen,s['ball'])

    def test_hockey_collision_is_relative_to_mallet_and_rails(self):
        def collision(moving):
            s = in_play('hockey')
            s['ball'].update(x=.18,z=3.8,vz=6.)
            game.step(s,TICK,[[0,0] if moving else None,None])
            self.assertEqual(s['event']['kind'],'strike')
            self.assertEqual(s['event']['by'],0)
            return s['ball']
        fixed, swipe = collision(False), collision(True)
        self.assertLess(swipe['vz'],fixed['vz'])
        self.assertLess(fixed['vz'],0.)
        self.assertGreater(fixed['vx'],0.)
        self.assertNotEqual(fixed['spin'],0)
        self.assertLessEqual(hypot(swipe['vx'],swipe['vz']),17.201)
        s = in_play('hockey')
        s['ball'].update(x=2.75,z=.95,vx=5.,vz=8.)
        game.step(s,TICK,REST)
        self.assertEqual(s['event']['kind'],'bump')
        self.assertLess(s['ball']['vx'],0)
        self.assertGreater(s['ball']['vz'],0)

    def test_posts_deflect_and_only_the_goal_scores(self):
        for direction in (-1,1):
            for x in (1.05, 1.35, 2.5):
                s = in_play('hockey')
                s['ball'].update(x=x,z=direction*5.12,vz=direction*9)
                game.step(s,.065,REST)
                self.assertEqual(s['scores'],[0,0])
                self.assertLess(s['ball']['vz']*direction,0)
            s = in_play('hockey')
            s['ball'].update(z=direction*5.28,vz=direction*9)
            game.step(s,.065,REST)
            self.assertEqual(s['scores'][int(direction > 0)],1)
            self.assertEqual(s['event']['kind'],'goal')
            self.assertGreater(s['countdown'],1)

    def test_serve_has_two_bounces_then_a_return_and_side_spin(self):
        s = game.new('tennis')
        bounces = []
        for _ in range(3*game.HZ):
            game.step(s,TICK,[None,[-.39,.55]])
            e = s['event']
            if e and e['tick']==s['tick'] and e['kind']=='bump':
                bounces.append(e['z'])
            if s['rally']:
                break
        self.assertEqual(s['rally'],1)
        self.assertEqual(len(bounces),2)
        self.assertGreater(bounces[0],0)
        self.assertLess(bounces[1],0)
        self.assertGreater(s['ball']['vz'],0)
        self.assertEqual(s['hitter'],1)
        for dx in (-1,1):
            s = in_play('tennis')
            s.update(landed=True,hitter=1)
            s['ball'].update(x=0.,z=4.28,y=.84,vz=9.)
            game.step(s,TICK,[[dx,.2],None])
            self.assertLess(s['ball']['vz'],-9.)
            self.assertGreater(dx*s['ball']['spin'],0.)

    def test_net_fault_double_bounce_and_out(self):
        for z,y,landed,scorer in ((.03,.53,False,1),(-3.,.15,True,0),(-5.53,.65,False,1)):
            s = in_play('tennis')
            s.update(hitter=0,landed=landed)
            s['ball'].update(z=z,y=y,vz=-9.,vy=-3.)
            game.step(s,TICK,REST)
            self.assertEqual(s['scores'][scorer],1)

    def test_solo_bot_finishes_and_result_survives_serialization(self):
        for sport in SPORTS:
            s=game.new(sport)
            for _ in range(150):
                game.step(s,1,REST,bot=1)
                if s['done']:
                    break
            self.assertTrue(s['done'])
            self.assertEqual(s['scores'][s['winner']],5)
            end=json.loads(json.dumps(s,allow_nan=False))
            game.step(s,.75,[[1,1],[0,0]],1)
            self.assertEqual(s,end)

    def test_fast_alternating_input_remains_finite(self):
        rng=random.Random(29)
        for sport in SPORTS:
            s=game.new(sport)
            for _ in range(500):
                targets=[[rng.uniform(-1,1),rng.random()] for __ in (0,1)]
                game.step(s,1/25,targets)
                view=game.view(s)
                json.dumps(view, allow_nan=False)
                for i,p in enumerate(view['players']):
                    self.assertLessEqual(abs(p['x']),2.75)
                    self.assertTrue(0 < (1-2*i)*p['z'] < 5.4)
                self.assertLess(abs(view['ball']['x']),3.4)
                self.assertLess(abs(view['ball']['z']),6.1)
