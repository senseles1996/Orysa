"""Pool is authoritative on the server. The last shot replays on both clients."""
import itertools
import json
import math
import unittest

import chat_pool as pool


def shoot(state, angle, power):
    pool.move("pool", state, state["turn"], {"angle": angle, "power": power})


class ChatPool(unittest.TestCase):
    def test_validation_does_not_mutate_the_table(self):
        state = pool.new("pool")
        before = json.dumps(state)
        with self.assertRaises(ValueError):
            pool.new("other")
        for player in (0, True, 1., None, "1", 2):
            with self.assertRaises(LookupError):
                pool.move("pool", state, player, {"angle": 0, "power": 85})
        for data in ([], None, {}, {"power": 50}, {"angle": 90},
                     {"angle": 1, "power": 50, "scores": [0, 6]},
                     {"angle": 1, "power": 50, "balls": []}):
            with self.assertRaises(ValueError):
                pool.move("pool", state, 1, data)
        for bad in (True, 5.5, None, [], "45", -1, 3600):
            with self.assertRaises(ValueError):
                shoot(state, bad, 50)
        for bad in (False, 100.0, None, "75", -1, 0, 101):
            with self.assertRaises(ValueError):
                shoot(state, 0, bad)
        self.assertEqual(before, json.dumps(state))

    def test_complete_two_seat_match_and_turns(self):
        state = pool.new("pool")
        # Recorded legal shots. Seat 0 wins the last ball after a 3–3 tie.
        for actor, angle, power in [(1, 0, 85), (0, 1865, 65), (0, 730, 77),
                                    (1, 1011, 65), (1, 424, 65), (1, 1765, 90),
                                    (1, 2190, 77), (0, 16, 90), (0, 2046, 65),
                                    (0, 25, 100)]:
            self.assertFalse(state["done"])
            self.assertEqual(actor, state["turn"])
            shoot(state, angle, power)
            self.assertEqual(state["balls"].count(None), sum(state["scores"]))
            self.assertEqual(pool.view("pool", state, 0), pool.view("pool", state, 1))
            self.assertEqual(actor, state["last"]["player"])
            # Between shots the board goes through JSON persistence.
            state = json.loads(json.dumps(state))
        self.assertTrue(state["done"])
        self.assertEqual(0, state["winner"])
        self.assertEqual([4, 3], state["scores"])
        with self.assertRaises(LookupError):
            shoot(state, 0, 85)

    def test_break_replay_is_deterministic_compact_and_ends_at_the_board(self):
        for angle, power in [(0, 1), (0, 100), (59, 100), (3599, 100)]:
            a, b = pool.new("pool"), pool.new("pool")
            shoot(a, angle, power)
            shoot(b, angle, power)
            self.assertEqual(a, b)
            frames = a["last"]["frames"]
            self.assertLess(len(json.dumps(frames)), 4096)
            self.assertEqual(frames[0][0], 0)
            self.assertLessEqual(frames[-1][0], pool.MAX_STEPS)
            balls, previous = [None]*8, -1
            for frame in frames:
                self.assertGreater(frame[0], previous)
                previous = frame[0]
                self.assertEqual(len(frame) % 3, 1)
                for i in range(1, len(frame), 3):
                    index, x, y = frame[i:i+3]
                    balls[index] = None if x < 0 else (x/10, y/10)
            for i, final in enumerate(a["balls"]):
                if not final:
                    self.assertIsNone(balls[i])
                else:
                    self.assertLess(math.dist(final, balls[i]), .073)
            for p, q in itertools.combinations(filter(bool, balls), 2):
                self.assertGreater(math.dist(p, q), 2*pool.RADIUS-.15)

    def test_all_six_pockets_and_scratch_respot(self):
        for angle in (3303, 297, 2700, 900, 2097, 1503):
            final, potted, frames = pool._simulate([[120, 210]], angle, 50)
            self.assertEqual(potted, [0])
            self.assertEqual(final[0], list(pool.HOME))
            self.assertEqual(frames[-1][1:], [0, -1, -1])
        final, potted, _ = pool._simulate([[120, 210], list(pool.HOME)], 900, 55)
        self.assertEqual(potted, [0])
        self.assertGreater(math.dist(*final), 2*pool.RADIUS)
        state = pool.new("pool")
        shoot(state, 450, 45)
        self.assertTrue(state["last"]["scratch"])
        self.assertEqual(state["scores"], [0, 0])
        self.assertEqual(state["turn"], 0)

    def test_scratch_and_color_on_last_ball_scores_for_other_seat(self):
        state = pool.new("pool")
        state.update(scores=[3, 3], balls=[[204.5, 124], [218, 213]]+[None]*6)
        shoot(state, 1699, 96)
        self.assertTrue(state["last"]["scratch"])
        self.assertEqual(state["last"]["potted"], [1])
        self.assertEqual(state["scores"], [4, 3])
        self.assertEqual(state["winner"], 0)
        self.assertTrue(state["done"])

    def test_cut_shot_contact_normal_keeps_the_target_on_line(self):
        # Aiming the cue at (127.94, 223.89) sends the centre ball to
        # the upper left corner. Contact must not depend on tick phase.
        for power in (65, 75, 85, 95):
            _, potted, _ = pool._simulate([[115, 315], [120, 210]], 81, power)
            self.assertEqual(potted, [1])

    def test_rail_bounces_and_friction_stops_the_cue(self):
        final, potted, frames = pool._simulate([[120, 315]], 900, 85)
        positions = [frame[2]/10 for frame in frames]
        self.assertFalse(potted)
        self.assertEqual(min(positions), pool.RADIUS)
        self.assertEqual(max(positions), pool.WIDTH-pool.RADIUS)
        self.assertEqual(final[0][1], 315)
        self.assertLess(frames[-1][0], pool.MAX_STEPS)
        short, _, _ = pool._simulate([[120, 315]], 900, 1)
        self.assertTrue(120 < short[0][0] < 132)
