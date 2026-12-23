"""Protocols, membership, scoring and solo isolation on a temporary app."""
import json
import time
import unittest
from unittest.mock import patch

import chat_sockets
import chat_solo
import realtime
import test_realtime


class Sessions(unittest.TestCase):
    setUp = test_realtime.RealtimeTest.setUp

    def post(self, action, path="/play", client=None, status=200, **data):
        code, _, raw = (client or self.a).post_json(path, {"action": action, **data})
        self.assertEqual(code, status, raw)
        if code < 300:
            return json.loads(raw)["board"]

    def test_practice_is_private_and_limits_moves(self):
        for game in ("fleet", "durak", "deberts", "sketch", "penalty", "tower", "hockey",
                     "tennis", "pool", "puzzle", "race", "detective"):
            s = self.post("solo", game=game)
            self.assertLess(s["id"], 0)
            self.assertTrue(s["solo"])
            self.post("solo-open", client=self.b, status=409, id=s["id"])
            self.post("solo-open", path="/messages/maks_demo/board", status=409, id=s["id"])
            if game in ("tennis", "hockey"):
                self.post("solo-move", status=400, id=s["id"], revision=0, move={"scores":[4, 0]})
        self.post("invite", status=400, game="pool")
        self.post("solo", status=400, game="puzzle", options={"image":"photo", "photo":1})
        self.assertEqual(self.a.post_json("/play", {"action":"solo", "game":"tennis"},csrf=False)[0],403)
        with test_realtime.social_app.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM chat_boards").fetchone()[0],0)

    def test_bots_play_according_to_rules(self):
        for game in ("durak", "deberts", "fleet", "pool"):
            rule = chat_solo.boards.RULES[game]
            state = rule.new(game)
            for _ in range(350):
                if state["done"]:
                    break
                if state["turn"] == 1:
                    rule.move(game,state,1,chat_solo._bot(game,state))
                else:
                    view = rule.view(game,state,0)
                    if game == "pool":
                        action = chat_solo._pool_shot(state["balls"])
                    elif game == "fleet":
                        action = {"cell":view["target"].index("-")}
                    else:
                        action = {"play":view["legal"][0]}
                    chat_solo._move(game,state,action)
            if game != "pool":
                self.assertTrue(state["done"],game)

    def test_parallel_lanes_are_independent(self):
        path, rev = "/messages/maks_demo/board", "/messages/lilia_demo/board"
        s = self.post("invite", path, game="tower", options={"quick":True},
                      client_message_id="tower-both-01", status=201)
        mid = s["id"]
        for i in range(12):
            a = self.post("move",path,id=mid,revision=i,move={"index":i,"phase":30})
            self.assertEqual(a["board"]["other"],0)
            self.post("move",path,status=409,id=mid,revision=i,move={"index":i,"phase":0})
        self.assertEqual(a["status"],"active")
        for i in range(12):
            b = self.post("move",rev,self.b,id=mid,revision=0 if not i else 12+i,
                          move={"index":i,"phase":1024})
        self.assertEqual(b["status"],"complete")
        self.assertEqual(b["board"]["winner"],0)
        self.assertEqual(b["board"]["scores"][1],0)


@unittest.skipUnless(realtime.ServerProtocol, "optional websockets dependency")
class ArenaSocket(unittest.TestCase):
    setUp = test_realtime.RealtimeTest.setUp
    post = Sessions.post
    path = "/messages/maks_demo/board"

    def stream(self, client, origin=None):
        from websockets.sync.client import connect
        headers = {"Cookie":"session="+client.cookies["session"]} if client else {}
        return connect(self.base.replace("http:", "ws:")+"/api/arena", origin=origin or self.base,
                       additional_headers=headers, proxy=None, open_timeout=4, close_timeout=1)

    def test_solo_ticket_owns_level_and_format_on_reconnect(self):
        for game, options in (("tennis", {"longSet": 1}), ("hockey", {"longSet": True}),
                              ("tennis", {"level": "cheat"}), ("hockey", {"level": []}),
                              ("hockey", {"limit": 1}), ("tennis", {"live": 0})):
            self.post("solo", game=game, options=options, status=400)
        for game, level, long_set in (("tennis", "master", True), ("hockey", "rookie", False)):
            board = self.post("solo", game=game, options={"level": level, "longSet": long_set})
            for _ in range(2):
                with self.stream(self.a) as ws:
                    ws.send(json.dumps(dict(peer="", id=board["id"], csrf=self.a.csrf(),
                                            level="club", longSet=not long_set)))
                    frame = json.loads(ws.recv(timeout=2))["frame"]
                    self.assertEqual((frame["level"], frame["limit"]), (level, 11 if long_set else 5))
                    self.assertEqual(frame["game"], game)
                    self.assertEqual(frame["scores"], [0, 0])

    def test_guards(self):
        from websockets.exceptions import InvalidStatus, ConnectionClosed
        for client, origin, expected in [(None, None, 401), (self.a,"https://example.org",403)]:
            with self.assertRaises(InvalidStatus) as err:
                self.stream(client,origin)
            self.assertEqual(err.exception.response.status_code,expected)
        for bad in (None, [True,0], [0,1.01], [0, float("nan")], [1,0,1], {"score":5}):
            with self.assertRaises(ValueError):
                chat_sockets.target(bad)
        mid = self.post("solo",game="hockey")["id"]
        for client, peer, csrf in [(self.a,"","invalid"),(self.b,"",self.b.csrf()),
                                   (self.a,"maks_demo",self.a.csrf()),(self.a,"","⚽")]:
            with self.stream(client) as socket:
                socket.send(json.dumps(dict(peer=peer,id=mid,csrf=csrf)))
                with self.assertRaises(ConnectionClosed):
                    socket.recv(timeout=2)
                self.assertEqual(socket.close_code,1008)

    def test_live_match_persists_points_and_rejects_replays(self):
        import chat_live_physics
        s = self.post("invite",self.path,status=201,game="tennis",options={"live":True},
                      client_message_id="test-live-sport-01")
        mid=s["id"]
        self.post("move",self.path,status=400,id=mid,revision=0,move={"scores":[5,0]})
        def score(state, seconds, targets, bot=None):
            state["scores"][0]+=1
            if state["scores"][0] == 5:
                state.update(done=True,winner=0)
        with self.stream(self.a) as a, self.stream(self.b) as b:
            a.send(json.dumps(dict(peer="maks_demo",id=mid,csrf=self.a.csrf())))
            self.assertFalse(json.loads(a.recv(timeout=2))["active"])
            b.send(json.dumps(dict(peer="lilia_demo",id=mid,csrf=self.b.csrf())))
            # Exercise the real socket loop, DB transaction and receipt path.
            # Fixed physics itself is exercised separately by test_live_physics.
            with patch.object(chat_live_physics,"step",score):
                for stream in (a,b):
                    for _ in range(30):
                        if json.loads(stream.recv(timeout=2))["frame"]["done"]:
                            break
                    else:
                        self.fail("missing final frame")
        result = self.post("open",self.path,id=mid)
        self.assertEqual((result["status"],result["revision"]),("complete",5))
        self.assertEqual(result["board"]["scores"],[5,0])

    def test_lock_and_revocation_pause_the_stream(self):
        from websockets.exceptions import ConnectionClosed
        mid=self.post("solo",game="hockey")["id"]
        with self.stream(self.a) as sock:
            sock.send(json.dumps(dict(peer="",id=mid,csrf=self.a.csrf())))
            self.assertTrue(json.loads(sock.recv(timeout=2))["active"])
            with test_realtime.social_app.connect(self.db) as conn:
                conn.execute("DELETE FROM sessions")
            until=time.monotonic()+4
            with self.assertRaises(ConnectionClosed):
                while time.monotonic()<until:
                    sock.recv(timeout=1)
            self.assertEqual(sock.close_code,1008)
