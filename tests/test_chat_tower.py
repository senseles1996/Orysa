import json
import unittest

import chat_tower as t


class TowerTests(unittest.TestCase):
    def test_overhang_in_both_directions(self):
        # Three individually supported steps, but an unstable lower joint.
        for sign in (-1,1):
            for axis in (0,1):
                floors = [[d*sign if j == axis else 0 for j in (0,1)] for d in (.6,1.3,2.0)]
                self.assertEqual(t.support(floors[:2])[0], 2)
                self.assertEqual(t.support(floors)[0], 0)

    def test_validate_and_replay(self):
        state = t.new("tower")
        for invalid in (True, -1, 4096, 3.5, None, "15"):
            with self.assertRaises(ValueError):
                t.move("tower",state,1,dict(phase=invalid))
        with self.assertRaises(LookupError):
            t.move("tower",state,0,dict(phase=10))
        for i in range(12):
            # The second player releases near the edge, the first in the centre.
            t.move("tower",state,state["turn"],dict(phase=4053 if i%2 else 1024, scores=[999,0]))
            state=json.loads(json.dumps(state))
            self.assertEqual(state["last"]["points"],3 if i%2 else 0)
            self.assertEqual(len(state["levels"]),(i+1)//2)
            self.assertEqual(state["done"],i==11)
        self.assertEqual(state["winner"], 0)
        self.assertEqual(state["scores"], [18,0])
        with self.assertRaises(LookupError):
            t.move("tower",state,1,dict(phase=0))
