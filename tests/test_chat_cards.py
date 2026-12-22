"""Hands stay private; rules, scoring and complete two-seat play from public moves."""
import json
import unittest
from unittest.mock import patch

import chat_cards as cards


def durak(a, b, stock=()):
    return dict(hands=[a.split(), b.split()], trump="H", turn=0, attacker=0,
                table=[], stock=list(stock), taking=False, covered=0,
                limit=min(6, len(b.split())), done=False)


def deberts(a, b):
    return dict(hands=[a.split(), b.split()], trump="H", turn=0,
                table=[], score=[0, 0], last=[], done=False)


def sequence(game, state, *plays):
    for play in plays:
        cards.move(game, state, state["turn"], {"play": play})


class ChatCards(unittest.TestCase):
    def test_deal_privacy_validation_both_games(self):
        for game, size in (("durak", 6), ("deberts", 9)):
            state = cards.new(game)
            p = state["turn"]
            before = json.dumps(state)
            for seat in range(2):
                info = cards.view(game, state, seat)
                self.assertCountEqual(info["hand"], state["hands"][seat])
                self.assertEqual(len(info["hand"]), size)
                self.assertEqual(info["count"], size)
                self.assertNotIn("hands", info)
                for hidden in state["hands"][1-seat] + state.get("stock", [])[:-1]:
                    self.assertNotIn(json.dumps(hidden), json.dumps(info))
            self.assertFalse(cards.view(game, state, 1-p)["legal"])
            for value in (None, 1, False, [], {}, "", "ACD", "0Z", "pass "):
                with self.assertRaises(ValueError):
                    cards.move(game, state, p, {"play":value})
            for seat, play in ((p, "take"), (p, "pass"), (1-p, state["hands"][1-p][0]),
                               (p, state["hands"][1-p][0])):
                with self.assertRaises(LookupError):
                    cards.move(game, state, seat, {"play":play})
            self.assertEqual(before, json.dumps(state))

    def test_attack_defence_and_late_throw_ins(self):
        s = durak("8C 9D 8S 9H TC", "7C 9C AD 6H")
        sequence("durak", s, "8C")
        self.assertCountEqual(cards.view("durak", s, 1)["legal"], ["9C", "6H", "take"])
        sequence("durak", s, "9C")
        self.assertCountEqual(cards.view("durak", s, 0)["legal"], ["9D", "8S", "9H", "pass"])
        sequence("durak", s, "9D", "take", "8S")
        self.assertEqual(s["turn"], 0)
        self.assertEqual(s["covered"], 1)
        sequence("durak", s, "9H")  # Attack limit reached.
        self.assertEqual(s["table"], [])
        self.assertEqual(s["turn"], 0)
        self.assertCountEqual(s["hands"][1], "7C 9C AD 6H 8C 9D 8S 9H".split())

    def test_passing_and_taking(self):
        s = durak("8C 9D", "7C 9C AD")
        sequence("durak", s, "8C", "9C", "pass")
        self.assertEqual(s["turn"], 1)
        sequence("durak", s, "7C", "take")
        self.assertEqual(s["turn"], 1)
        self.assertEqual(s["hands"], [["9D", "7C"], ["AD"]])
        self.assertEqual(s["limit"], 2)
        self.assertFalse(s["done"])

    def test_order_of_draw_and_final_upcard(self):
        s = durak("8C 9D TS 8H 9H TD", "7C 9C AD", ["6D", "6H"])
        sequence("durak", s, "8C", "9C", "pass")
        self.assertEqual(s["hands"][0][-1], "6D")
        self.assertEqual(s["hands"][1][-1], "6H")
        self.assertIsNone(cards.view("durak", s, 1)["up"])
        self.assertEqual(s["turn"], 1)

    def test_empty_stock_outcomes(self):
        for a, b, reply, winner in (("6H", "7H", "7H", None), ("6H 7S", "7H", "7H", 1),
                                    ("6H", "7S", "take", 0)):
            s = durak(a, b)
            sequence("durak", s, "6H", reply)
            self.assertTrue(s["done"])
            self.assertEqual(s["winner"], winner)
            self.assertFalse(cards.view("durak", s, 0)["legal"])

    def test_deberts_follow_ruff_and_overtrump(self):
        s = deberts("AC 9D AH", "7C JH 9H")
        sequence("deberts", s, "AC")
        self.assertEqual(cards.view("deberts", s, 1)["legal"], ["7C"])
        with self.assertRaises(LookupError):
            sequence("deberts", s, "JH")
        sequence("deberts", s, "7C", "9D", "9H")
        self.assertEqual(s["turn"], 1)
        self.assertEqual(s["score"], [11, 14])
        sequence("deberts", s, "JH", "AH")
        self.assertEqual(s["score"], [11, 55])  # Final trick includes 10 more.
        self.assertTrue(s["done"])
        self.assertEqual(s["winner"], 1)
        s = deberts("9H TS", "AH JH")
        sequence("deberts", s, "9H")
        self.assertEqual(cards.view("deberts", s, 1)["legal"], ["JH"])
        s = deberts("7C QS", "AH 9D")
        sequence("deberts", s, "7C")
        self.assertEqual(cards.view("deberts", s, 1)["legal"], ["AH"])

    def test_whole_deals_using_only_public_actions(self):
        # Fixed card order keeps this deterministic without weakening real deals.
        with patch.object(cards.SystemRandom, "shuffle", lambda self, deck: None):
            for game in ("deberts", "durak"):
                s = cards.new(game)
                for i in range(250):
                    s = json.loads(json.dumps(s))
                    seat = s["turn"]
                    legal = cards.view(game, s, seat)["legal"]
                    sequence(game, s, legal[0])
                    if s["done"]:
                        break
                self.assertTrue(s["done"])
                if game == "deberts":
                    self.assertEqual(i, 17)
                    self.assertEqual(s["hands"], [[], []])
                for seat in range(2):
                    self.assertFalse(cards.view(game, s, seat)["legal"])
                    with self.assertRaises(LookupError):
                        cards.move(game, s, seat, {"play":"7D"})
