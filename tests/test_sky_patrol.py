import copy
import json
import math
import random
import unittest
from unittest.mock import patch

import chat_sky
import chat_tower
import chat_live_physics
import test_realtime


class Patrol(unittest.TestCase):
    def test_shots_are_mutually_sealed_and_order_independent(self):
        s = chat_sky.new("sky")
        s.update(wind=0, field=[315]*201)
        for p in s["pilots"]:
            p[1]=301
        twin = copy.deepcopy(s)
        for state, order in ((s, [0, 1]), (twin, [1, 0])):
            shots = [dict(pilot=2, charge=0, angle=42, power=27),
                     dict(pilot=5, charge=0, angle=138, power=27)]
            with patch.object(chat_sky, "RNG", random.Random(245)):
                chat_sky.move("sky",state,order[0],shots[order[0]])
                view = chat_sky.view("sky",state,order[1])
                self.assertIsNone(view["pick"])
                self.assertNotIn("picks",view)
                self.assertIsNone(view["last"])
                self.assertRaises(LookupError,chat_sky.move,"sky",state,order[0],shots[order[0]])
                chat_sky.move("sky",state,order[1],shots[order[1]])
            self.assertGreater(max(state["field"]),315)
            self.assertLess(state["scores"][0],300)
            self.assertEqual(state["scores"][0],state["scores"][1])
        self.assertEqual(s,twin)

    def test_skip_wind_and_no_client_results(self):
        s = chat_sky.new("sky")
        shot = dict(pilot=0, charge=2, angle=14, power=10)
        for changes in ({"pilot":3},{"pilot":-1},{"power":True},{"charge":3},{"angle":226},
                        {"power":1.5},{"scores":[3,0]},{"power":0}):
            self.assertRaises(ValueError,chat_sky.move,"sky",s,0,shot|changes)
            self.assertEqual(s["picks"],[None,None])
        s["field"]=[315]*201
        s["pilots"]=[[72,301,100],[700,301,100]]
        s["wind"]=0
        a=chat_sky._flight(s,list(shot.values()))
        s["wind"]=38
        b=chat_sky._flight(s,list(shot.values()))
        self.assertTrue(a["skip"])
        self.assertGreater(b["path"][-1][0],a["path"][-1][0])

    def test_round_bound_and_payload(self):
        with patch.object(chat_sky,"RNG",random.Random(212)):
            for _ in range(14):
                s=chat_sky.new("sky")
                for n in range(12):
                    if s["done"]:
                        break
                    ai=chat_sky.bot(s)
                    first=next(i for i,p in enumerate(s["pilots"][:3]) if p[2])
                    chat_sky.move("sky",s,0,dict(pilot=first,charge=n%3,angle=31+n,power=44))
                    chat_sky.move("sky",s,1,ai)
                    self.assertEqual(s["round"],n+1)
                    self.assertTrue(all(0<=v<=300 for v in s["scores"]))
                    self.assertLess(len(json.dumps(s, allow_nan=False)),6500)
                self.assertTrue(s["done"])
                self.assertRaises(LookupError,chat_sky.move,"sky",s,0,{})

    def test_tower_side_impulse_and_cancelled_swing(self):
        state=chat_tower.dual()
        self.assertRaises(ValueError,chat_tower.move,"tower",state,0,dict(index=0,phase=0,nudge=101))
        for i in (0,1):
            chat_tower.move("tower",state,i,dict(index=0,phase=0,nudge=100*i))
        a,b=state["lanes"]
        axis=a["last"]["axis"]
        self.assertAlmostEqual(b["levels"][0][axis]-a["levels"][0][axis],.7*chat_tower.FALL,places=3)
        for sport in ("hockey","tennis"):
            court=chat_live_physics.new(sport)
            for i in range(2):
                chat_live_physics.step(court,1/120,[[.03,.64],None])
            p=court["players"][0]
            self.assertTrue(0<p["vx"]<=18)
            chat_live_physics.step(court,.3,[[.03,.64],None])
            self.assertEqual(math.hypot(p["vx"],p["vz"]),0)


class PatrolAPI(unittest.TestCase):
    setUp=test_realtime.RealtimeTest.setUp

    def test_crossed_revisions_and_solo(self):
        a,b="/messages/maks_demo/board","/messages/lilia_demo/board"
        status,_,result=self.a.post_json(a,dict(action="invite",game="sky",client_message_id="sky-invite-test-01"))
        self.assertEqual(status,201)
        mid=json.loads(result)["board"]["id"]
        shot=dict(pilot=1,power=51,angle=45,charge=0)
        first=dict(action="move",id=mid,revision=0,move=shot)
        self.assertEqual(self.a.post_json(a,first,csrf=False)[0],403)
        self.assertEqual(self.a.post_json(a,first)[0],200)
        self.assertEqual(self.a.post_json(a,first)[0],409)
        status,_,result=self.b.post_json(b,dict(action="open",id=mid))
        self.assertEqual(status,200)
        self.assertIsNone(json.loads(result)["board"]["board"]["pick"])
        second=first|dict(move=shot|dict(pilot=4,angle=145))
        status,_,result=self.b.post_json(b,second)
        self.assertEqual(status,200)
        self.assertEqual(json.loads(result)["board"]["revision"],2)
        self.assertEqual(self.b.post_json(b,second)[0],409)
        status,_,result=self.a.post_json("/play",dict(action="solo",game="sky"))
        self.assertEqual(status,200)
        solo=json.loads(result)["board"]["id"]
        status,_,result=self.a.post_json("/play",dict(action="solo-move",id=solo,revision=0,move=shot))
        self.assertEqual(status,200)
        self.assertEqual(json.loads(result)["board"]["board"]["round"],1)
