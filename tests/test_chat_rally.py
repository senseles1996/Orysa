"""Contact, bank shots, service rules and the integrity of the two-player state."""
from copy import deepcopy
import json
from random import Random
import unittest

import chat_rally as rally


class ChatRallyTests(unittest.TestCase):
    def strike(self, game, s, aim=0, power=None, spin=0):
        rally.move(game, s, s["turn"], dict(aim=aim, spin=spin,
                                          power=s["contact"] if power is None else power))
        return rally.view(game, s, 0)["last"]

    def test_unknown_game_wrong_turn_and_untrusted_results(self):
        self.assertRaises(ValueError, rally.new, "pong")
        for game in ("hockey", "tennis"):
            s = rally.new(game)
            before = deepcopy(s)
            valid = dict(aim=25, spin=0, power=77)
            self.assertRaises(LookupError, rally.move, game, s, 0, valid)
            self.assertRaises(ValueError, rally.move, game, s, True, valid)
            for bad in [None, [], {}, {"scores": [0,3]}, {"aim": None}, {"spin": False},
                        {"spin": 2}, {"spin": 1.0}, {"power": True}, {"power": 101},
                        {"power": -1}, {"aim": 101}, {"aim": -101}, {"aim": 2**120},
                        {"power": 50, "won": True}, {"path": []}]:
                data = {**valid, **bad} if isinstance(bad, dict) and bad else bad
                self.assertRaises(ValueError, rally.move, game, s, 1, data)
                self.assertEqual(s, before)
            state = rally.view(game, s, 1)
            state['pressure'][0] = 5
            self.assertEqual(before, s)

    def test_direct_and_banked_puck_contacts(self):
        for spin in [-1, 0, 1]:
            for aim in [-100, 0, 100]:
                s = rally.new("hockey")
                shot = self.strike("hockey", s, aim, spin=spin)
                path = shot["path"]
                self.assertEqual(len(path), 3 if spin else 2)
                if spin:
                    _, x, z, _ = path[1]
                    self.assertEqual(x, spin*92)
                    self.assertTrue(-136 < z < 136)
                    self.assertAlmostEqual(x/(136-z), (shot['end']-x)/(-184-z), delta=.035)
                self.assertEqual(path[-1], [1000,-s['at'],-136,0])
                miss = self.strike("hockey", s, power=0 if s['contact'] >= 50 else 100)
                self.assertEqual(miss["result"], "miss")
                self.assertEqual(miss["path"][-1], [1000,shot["end"],-184,0])
                self.assertEqual(s["scores"], [0,1])
                self.assertEqual(s["turn"], 0)

    def test_topspin_bounce_and_rotating_the_receivers_view(self):
        s = rally.new("tennis")
        serve = self.strike("tennis", s, 100, spin=-1)
        self.assertEqual(serve['path'][6][2:], [84,0])
        self.assertEqual(serve['path'][18][2:], [-84,0])
        self.assertLess(serve['path'][12][1], 77/2)
        self.assertEqual(s['at'], -77)
        reply = self.strike("tennis", s, 100, spin=1)
        self.assertEqual(reply["start"], -77)
        self.assertEqual([z for _,_,z,h in reply["path"] if not h], [-84])
        self.assertGreater(reply['path'][12][1], 0)
        for shot in (serve, reply):
            self.assertGreater(shot['path'][12][-1], 18)
            self.assertEqual(shot['path'][24][1:], [77, -168, 22])

    def test_pressure_winner_and_no_shots_after_end(self):
        for game in ("hockey", "tennis"):
            s=rally.new(game)
            for _ in range(3):
                if s['turn']==0:
                    self.strike(game, s, power=0)
                self.strike(game, s, aim=84)
                self.strike(game, s)
                shot = self.strike(game, s, spin=1)
                self.assertEqual(shot['result'], 'finish')
                self.assertEqual(s['pressure'], [0, 0])
            self.assertTrue(s['done'])
            self.assertEqual((s['scores'], s['winner']), ([0,3], 1))
            self.assertRaises(LookupError, self.strike, game, s)

    def test_bounded_matches_serialize_and_keep_views_consistent(self):
        rng = Random(42)
        for game in ("hockey", "tennis"):
            for _ in range(64):
                s=rally.new(game)
                for turn in range(45):
                    pressure = rng.choice([None,None,None,rng.randint(0,100)])
                    self.strike(game, s, rng.randint(-100,100), pressure, rng.randint(-1,1))
                    s=json.loads(json.dumps(s))
                    self.assertNotIn('path',s['last'])
                    a,b=[rally.view(game,s,p) for p in (0,1)]
                    self.assertEqual(a,b)
                    self.assertTrue(0 <= s["contact"]-s["window"] < s["contact"]+s["window"] <= 100)
                    self.assertLessEqual(len(a["last"]["path"]),29)
                    self.assertTrue(all(0 <= y <= 40 and -224 <= z <= 168 for t,x,z,y in a["last"]["path"]))
                    if s["done"]:
                        break
                self.assertTrue(s["done"])
                self.assertEqual(s["scores"][s["winner"]], 3)
