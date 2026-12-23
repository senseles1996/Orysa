"""Cue tip validation, server physics and replay for the billiards club."""
import copy
import json
import math
import unittest

import chat_pool as pool


def shoot(board, angle=0, power=80, **spin):
    pool.move("pool", board, board["turn"], dict(angle=angle, power=power, **spin))
    return board["last"]


class CueSpinTests(unittest.TestCase):
    def test_reject_bad_offsets_and_forged_events_without_changing_board(self):
        board = pool.new("pool", "nine")
        before = copy.deepcopy(board)
        for key in ("side", "top"):
            for bad in (-101, 101, True, 10.0, None, "10", [1], {}, float("nan")):
                with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                    shoot(board, **{key: bad})
        with self.assertRaises(ValueError):
            shoot(board, top=10, events=[["pot", 9, 0, 0]])
        self.assertEqual(board, before)

    def test_center_hit_preserves_legacy_frames_in_all_modes(self):
        for mode in ("quick", "eight", "nine", "pyramid"):
            before = pool.new("pool", mode)
            after = copy.deepcopy(before)
            last = shoot(before)
            self.assertTrue(last.keys().isdisjoint({"top", "side", "events"}))
            explicit = shoot(after, side=0, top=0)
            self.assertEqual(explicit.pop("side"), 0)
            self.assertEqual(explicit.pop("top"), 0)
            self.assertEqual(before, after)

    def test_clamp_corner_and_reproduce_shot_from_normalized_tip(self):
        board = pool.new("pool", "eight")
        replay = copy.deepcopy(board)
        shot = shoot(board, angle=5, side=-100, top=100)
        self.assertEqual((shot["side"], shot["top"]), (-70, 70))
        shoot(replay, **{k: shot[k] for k in ("angle", "power", "side", "top")})
        self.assertEqual(board, json.loads(json.dumps(replay, allow_nan=False)))
        self.assertEqual(pool.view("pool", board, 0), pool.view("pool", board, 1))
        self.assertLess(shot["frames"][-1][0], pool.MAX_STEPS)

    def test_follow_and_draw_change_position_after_the_same_pot(self):
        end_x = []
        for top in (-100, -50, 0, 50, 100):
            board = pool.new("pool")
            board["balls"] = [[80, 210], [155, 210]] + [None]*6
            shot = shoot(board, angle=900, power=70, top=top)
            self.assertEqual(shot["side"], 0)
            self.assertEqual(shot["potted"], [1])
            self.assertFalse(shot["scratch"])
            self.assertEqual(board["balls"][0][1], 210)
            end_x.append(board["balls"][0][0])
        self.assertTrue(all(a < b for a, b in zip(end_x, end_x[1:])))
        self.assertGreater(end_x[2]-end_x[0], 2*pool.RADIUS)
        self.assertGreater(end_x[-1]-end_x[2], 2*pool.RADIUS)

    def test_side_spin_is_mirrored_and_acts_at_the_rail(self):
        paths = []
        for side in (-100, 100):
            events = []
            final, potted, frames = pool._simulate([[120, 160]], 0, 60, side=side, events=events)
            self.assertEqual(events, [["rail", 0]])
            self.assertFalse(potted)
            contact = next(i for i, f in enumerate(frames) if f[3] == 10*pool.RADIUS)
            self.assertTrue(all(f[2] == 1200 for f in frames[:contact+1]))
            paths.append(final[0])
        self.assertLess(paths[0][0], 120)
        self.assertAlmostEqual(paths[0][0]+paths[1][0], pool.WIDTH)
        self.assertEqual(paths[0][1], paths[1][1])

    def test_rail_dissipates_energy_even_at_grazing_angles(self):
        for axis in (0, 1):
            for outward in (-1, 1):
                for tangent in (-480., 0., 480.):
                    for side in (-100, 100):
                        spin = pool._CueSpin(500, side, 0)
                        cue = [120., 120., tangent, tangent]
                        cue[axis] = 0 if outward < 0 else (pool.WIDTH, pool.LENGTH)[axis]
                        cue[2+axis] = outward * (5. if tangent else 500.)
                        prior = math.hypot(*cue[2:])
                        rotation = abs(spin.side)
                        self.assertTrue(pool._wall(cue, spin))
                        self.assertLessEqual(math.hypot(*cue[2:]), prior+1e-9)
                        self.assertLess(abs(spin.side), rotation)
                        self.assertLess(outward*cue[axis+2], 0)
                        self.assertGreater((cue[3-axis]-tangent)*side*outward*(1-2*axis), 0)
                        after = cue[:]
                        self.assertFalse(pool._wall(cue, spin))
                        self.assertEqual(cue, after)

    def test_drills_receive_ordered_events_only_when_requested_by_server(self):
        state = pool.new("pool")
        state.update(mode="drill", balls=[[80, 210], [155, 210]])
        result = shoot(state, angle=900, power=70, side=0, top=-70)
        self.assertEqual(result["events"], [["hit", 0, 1], ["pot", 1, 240, 210]])
        self.assertNotIn("events", shoot(pool.new("pool"), side=-20))

    def test_drill_pocket_centres(self):
        for angle, x, y in [(3303, 0, 0), (297, 240, 0), (2700, 0, 210),
                            (900, 240, 210), (2097, 0, 420), (1503, 240, 420)]:
            events = []
            pool._simulate([[120, 210]], angle, 50, events=events)
            self.assertEqual(events, [["pot", 0, x, y]])

    def test_spin_dissipates_in_flight_and_cannot_be_reused(self):
        spin = pool._CueSpin(400, 60, 80)
        cue = [120., 300., 0., -400.]
        for _ in range(pool.HZ):
            spin.advance(cue)
        self.assertTrue(0 < spin.side < 400*.62*.60)
        self.assertTrue(0 < spin.top < .80)
        spin.strike(cue, 0, -1, 400)
        self.assertGreater(spin.pending, 0)
        spin.strike(cue, 0, -1, 400)
        self.assertEqual(spin.pending, 0)
