"""Isolated checks for the solo opponents and table-tennis set format."""
from copy import deepcopy
from itertools import product
import json
from math import hypot
import unittest

import chat_live_physics as court


LEVELS = ('rookie', 'club', 'master')
SPORTS = ('hockey', 'tennis')
REST = (None, None)


class SportsTiers(unittest.TestCase):
    def test_strict_options_and_snapshot(self):
        for invalid in (None, 0, False, [], {}, 'easy', 'Master'):
            self.assertRaises(ValueError, court.new, 'hockey', level=invalid)
        for invalid in (None, 1, '', 'false', []):
            self.assertRaises(ValueError, court.new, 'tennis', long_set=invalid)
        self.assertRaises(ValueError, court.new, 'hockey', long_set=True)
        for level, sport in product(LEVELS, SPORTS):
            for long_set in ([True, False] if sport == 'tennis' else [False]):
                frame = court.view(court.new(sport, level=level, long_set=long_set))
                self.assertEqual(frame['level'], level)
                self.assertEqual(frame['limit'], 11 if long_set else 5)
                self.assertNotIn('ai', frame)

    def test_old_frames_use_club_and_original_behavior(self):
        for game in SPORTS:
            default = court.new(game)
            old = court.new(game, level='club')
            del old['level']
            for state in (default, old):
                for _ in range(24):
                    court.step(state, 1, [[.27, .39], None], bot=1)
            self.assertEqual(court.view(old), court.view(default))
            # Snapshots from the original club opponent at t = 24 s.
            scores, rally = ([0, 1], 6) if game == 'hockey' else ([0, 4], 2)
            self.assertEqual(default['scores'], scores)
            self.assertEqual(default['rally'], rally)

    def test_tiers_never_change_human_physics(self):
        for game in SPORTS:
            snapshots = []
            for level in LEVELS:
                state = court.new(game, level=level)
                for n in range(130):
                    court.step(state, .05, [[(-1)**n, .37], [0., .52]])
                del state['level']
                snapshots.append(state)
            self.assertEqual(snapshots[0], snapshots[1])
            self.assertEqual(snapshots[1], snapshots[2])

    def test_limits_and_reaction_intervals(self):
        for sport, seat in product(SPORTS, (0, 1)):
            for level, reaction, speed in zip(LEVELS, (22, 12, 7), (4., 6.15, 8.3)):
                state = court.new(sport, level=level)
                initial = deepcopy(state['players'][seat])
                state['players'][seat]['x'] = initial['x'] = 2.2
                court.step(state, 1/court.HZ, REST, bot=seat)
                p = state['players'][seat]
                self.assertAlmostEqual(hypot(p['x']-initial['x'], p['z']-initial['z']),
                                       speed / court.HZ)
                first = state['ai'][:]
                self.assertEqual(first[0], 1+reaction)
                court.step(state, (reaction-1)/court.HZ, REST, bot=seat)
                self.assertEqual(state['ai'], first)
                court.step(state, 1/court.HZ, REST, bot=seat)
                self.assertEqual(state['ai'][0], 1+2*reaction)

    def test_ball_reading_does_not_create_impulses_or_events(self):
        for seat, wing in product((0, 1), (-1, 1)):
            side = 1-2*seat
            state = court.new('hockey', level='master')
            state['ball'].update(x=2.35*side*wing, vx=9.*side*wing, vz=7.*side, spin=8.)
            before = deepcopy(state)
            aim, _ = court._ai_target(state, seat)
            self.assertLess(aim*wing, .42)
            state['ai'] = None
            self.assertEqual(state, before)

    def test_master_serve_spin_comes_from_swing(self):
        state = court.new('tennis', level='master')
        twists = []
        for score in (2, 3):
            state.update(scores=[score, 0], serve=1)
            court._ready(state)
            court.step(state, 1., REST, bot=1)
            court.step(state, .2, REST, bot=1)
            self.assertTrue(state['launch'])
            court.step(state, 1/court.HZ, REST, bot=1)
            self.assertEqual(state['event']['by'], 1)
            twists.append(state['ball']['spin'])
            self.assertAlmostEqual(twists[-1], .41*state['players'][1]['vx'])
        self.assertLess(twists[0]*twists[1], 0)

    def test_identical_challenges_show_distinct_interception_rates(self):
        hockey, tennis = [], []
        for level in LEVELS:
            hits = 0
            for x, vx, vz in product((-2.25, 0., 2.25), (-11., -7., -3., 0., 3., 7., 11.),
                                     (7., 10., 13.)):
                state = court.new('hockey', level=level)
                state.update(launch=False, countdown=0.)
                state['ball'].update(z=-.5, x=x, vx=vx, vz=-vz)
                court.step(state, .86, REST, bot=1)
                hits += bool(state['rally'])
            hockey.append(hits)
            hits = 0
            for x, vx, spin, vz in product((-1.9, 0., 1.9), (-5., -2., 2., 5.),
                                           (-5., 0., 5.), (8., 12.)):
                state = court.new('tennis', level=level)
                state.update(launch=False, countdown=0.)
                state['players'][1]['x'] = x
                state['ball'].update(x=0., z=0., y=1.67, vz=-vz, vx=vx, vy=-4., spin=spin)
                court.step(state, .73, REST, bot=1)
                hits += bool(state['rally'])
            tennis.append(hits)
        for results, total in ((hockey, 63), (tennis, 72)):
            rookie, club, master = results
            self.assertTrue(0 < rookie < club < master < total, results)

    def test_quick_games_still_end_5_4(self):
        for game in SPORTS:
            state = court.new(game)
            state['scores'] = [4, 4]
            court._point(state, 1)
            self.assertTrue(state['done'])
            self.assertEqual(state['winner'], 1)

    def test_set_to_11_and_extended_deuce(self):
        for winner in (0, 1):
            state = court.new('tennis', long_set=True)
            for _ in range(11):
                court._point(state, winner)
            self.assertTrue(state['done'])
            self.assertEqual(state['winner'], winner)
            state = court.new('tennis', long_set=True)
            for point in range(20):
                self.assertEqual(state['serve'], (point//2) % 2)
                court._point(state, point % 2)
            self.assertEqual(state['scores'], [10, 10])
            for _ in range(4):
                for seat in (0, 1):
                    self.assertEqual(state['serve'], seat)
                    court._point(state, seat)
                    self.assertFalse(state['done'])
            court._point(state, winner)
            self.assertFalse(state['done'])
            self.assertEqual(state['serve'], 1)
            court._point(state, winner)
            self.assertTrue(state['done'])
            self.assertEqual(state['winner'], winner)
            self.assertEqual(state['scores'][winner], 16)
            frozen = json.loads(json.dumps(state))
            court.step(state, 1., REST, bot=1)
            self.assertEqual(state, frozen)

    def test_reconnect_and_clock_jitter_keep_bot_and_score(self):
        for sport, level in product(SPORTS, LEVELS):
            state = court.new(sport, level=level, long_set=sport == 'tennis')
            for _ in range(3):
                court.step(state, .55, REST, bot=1)
            restored = json.loads(json.dumps(state))
            for _ in range(15):
                court.step(state, 1., REST, bot=1)
                for duration in (.021, .101, .29, .588):
                    court.step(restored, duration, REST, bot=1)
            self.assertEqual(court.view(state), court.view(restored))


if __name__ == '__main__':
    unittest.main()
