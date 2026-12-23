import itertools
import json
import math
import unittest

import chat_pool as pool
import chat_solo


def strike(s, angle=900, power=48):
    pool.move('pool', s, s['turn'], dict(angle=angle, power=power))


def setup(mode, number):
    s = pool.new('pool', mode)
    s['balls'] = [[120, 210]] + [None]*(len(s['balls'])-1)
    s['balls'][number] = [183, 210]
    return s


class Club(unittest.TestCase):
    def test_break_and_replay(self):
        for mode, count in [('quick',8),('eight',16),('nine',10),('pyramid',16)]:
            s = pool.new('pool', mode)
            self.assertEqual(len(s['balls']),count)
            for a,b in itertools.combinations(s['balls'],2):
                self.assertGreater(math.dist(a,b),16)
            other = json.loads(json.dumps(s))
            strike(s,0,93)
            strike(other,0,93)
            self.assertEqual(s,other)
            self.assertEqual(len(s['last']['frames'][0]),1+3*count)
            self.assertLess(len(json.dumps(s)),64000)

    def test_invalid_mode_and_legacy(self):
        for mode in [None, True, [], 'fake']:
            self.assertRaises(ValueError,pool.new,'pool',mode)
        s=pool.new('pool')
        del s['mode']
        strike(s,0)

    def test_eight_ball(self):
        for already, winner in [(0,0),(7,1)]:
            s=setup('eight',8)
            s['scores'][1]=already
            strike(s)
            self.assertEqual(s['winner'],winner)
        for number, turn in [(3,0),(13,1)]:
            s=setup('eight',number)
            strike(s)
            self.assertEqual(s['turn'],turn)
            self.assertEqual(s['scores'][turn],1)

    def test_scratch_on_black(self):
        s=setup('eight',8)
        s['scores'][1]=7
        s['balls'][0]=[204.5,124]
        s['balls'][8]=[218,213]
        strike(s,1699,96)
        self.assertTrue(s['last']['scratch'])
        self.assertEqual(s['winner'],0)

    def test_nine_first_contact(self):
        s=setup('nine',9)
        strike(s)
        self.assertEqual(s['winner'],1)
        s=setup('nine',9)
        s['balls'][1]=[120,110]
        strike(s)
        self.assertEqual(s['last']['first'],9)
        self.assertTrue(s['last']['foul'])
        self.assertFalse(s['done'])
        self.assertGreater(math.dist(s['balls'][9],s['balls'][1]),16)
        self.assertEqual(s['turn'],0)

    def test_pyramid(self):
        s=setup('pyramid',15)
        s['scores'][1]=7
        strike(s)
        self.assertEqual(s['winner'],1)
        self.assertEqual(s['scores'],[0,8])

    def test_practice_and_bot(self):
        for mode in ['quick','eight','nine','pyramid']:
            practice=chat_solo.Practice()
            result=practice.action(None,1,2,0,dict(action='solo',game='pool',options=dict(mode=mode)))
            s=result['board']
            self.assertEqual(s['mode'],mode)
            strike(s,0,88)
            if not s['done']:
                pool.move('pool',s,s['turn'],chat_solo._bot('pool',s))

    def test_shared_table_and_resume(self):
        import sqlite3
        import chat_boards as boards
        for mode in ['quick','eight','nine','pyramid']:
            db=sqlite3.connect(':memory:')
            db.row_factory=sqlite3.Row
            db.executescript("""CREATE TABLE messages(id INTEGER PRIMARY KEY,sender_id,recipient_id,body,created_at);
                CREATE TABLE dm_hides(hider_id,message_id,user_id);"""+boards.SCHEMA)
            invited=boards.change(db,1,2,0,dict(action='invite',game='pool',options=dict(mode=mode)))
            mid=invited['id']
            resume=boards.change(db,2,1,0,dict(action='invite',game='pool',options=dict(mode='quick')))
            self.assertFalse(resume['created'])
            self.assertEqual(resume['board']['mode'],mode)
            result=boards.change(db,2,1,0,dict(action='move',id=mid,revision=0,move=dict(angle=0,power=95)))
            opened=boards.change(db,1,2,0,dict(action='open',id=mid))
            self.assertEqual(result['board'],opened['board'])
            db.close()
