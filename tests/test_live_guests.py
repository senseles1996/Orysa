"""Guest permissions and signaling using the real live-session HTTP routes."""
import json
import tempfile
import threading
import unittest

from test_app import Client, social_app as app


class GuestStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = cls.tmp.name + "/guest.db"
        cls.server = app.make_server("127.0.0.1", 0, cls.db)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.users = []
        for n in range(7):
            c = Client(cls.server.server_port)
            name = f"live_guest{n}"
            assert c.request("POST", "/register", data={
                "username": name, "display_name": name, "password": "temporary123",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
            c.token = c.csrf()
            cls.users.append(c)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def sql(self, cmd):
        conn = app.connect(self.db)
        try:
            with conn:
                conn.execute(cmd)
        finally:
            conn.close()

    def setUp(self):
        self.sql("DELETE FROM blocks")
        self.sql("UPDATE users SET is_private=0,age_band='18+' WHERE username LIKE 'live_guest%'")
        status, _, data = self.users[0].post_json("/live/start", {"title":"Live"})
        self.assertEqual(201, status)
        self.url = f"/live/{json.loads(data)['id']}/guests"

    def query(self, n, action=None, ticket=None, status=200, **kwargs):
        c = self.users[n]
        if action:
            result = c.request("POST", self.url, headers={"X-CSRF-Token":c.token},
                               json_body=dict(action=action, ticket=ticket, **kwargs))
        else:
            result = c.request("GET", self.url, headers={"Accept":"application/json"})
        self.assertEqual(status, result[0], result[2][:140])
        return json.loads(result[2])

    def request(self):
        self.query(1, "request")
        return self.query(0)["requests"][0]["ticket"]

    def join(self):
        ticket = self.request()
        self.query(0, "invite", ticket)
        return ticket, self.query(1, "join", ticket, mode="video")["publisher"]

    def test_consent_and_visibility(self):
        self.assertEqual(403, self.users[1].post_json(self.url, {"action":"request"}, csrf=False)[0])
        self.query(0, "request", status=403)
        ticket = self.request()
        self.query(2, "invite", ticket, status=403)
        self.query(1, "join", ticket, mode="audio", status=409)
        self.query(2, "request")
        other = self.query(2)["mine"]["ticket"]
        self.query(0, "invite", ticket)
        self.query(0, "invite", other, status=409)
        self.assertNotIn("seat", self.query(2))
        self.assertNotIn("requests", self.query(2))
        self.assertEqual("invited", self.query(1)["mine"]["state"])
        self.query(2, "join", ticket, mode="video", status=409)
        self.query(1, "join", ticket, mode="audio")
        self.assertEqual("audio", self.query(2)["seat"]["state"])
        self.assertNotIn("publisher", self.query(0)["seat"])
        self.query(1, "publish", ticket, status=403)
        self.query(1, "leave", ticket)
        self.query(0, "invite", other)
        self.query(2, "leave", other)
        self.assertNotIn("seat", self.query(0))

    def test_reserved_host_slot_and_private_signals(self):
        ticket, token = self.join()
        def peer(n):
            return f"guest-device-id-{n}"
        for n in (2,3,4,5,6,0):
            self.query(n, "watch", ticket, peer=peer(n), sdp="v=0\r\n",
                       status=429 if n == 6 else 200)
        links = self.query(1, "publish", ticket, publisher=token)["links"]
        self.assertEqual(5,len(links))
        self.query(1, "answer", ticket, publisher=token, peer=peer(2),sdp="v=0\r\nanswer")
        self.query(3, "listen", ticket, peer=peer(2), status=409)
        self.assertTrue(self.query(2, "listen", ticket, peer=peer(2))["answer"])
        self.query(2, "listen", ticket, peer=peer(2), connected=True)
        self.assertFalse(self.query(2, "listen", ticket, peer=peer(2))["answer"])
        self.sql("INSERT INTO blocks SELECT a.id,b.id,'now' FROM users a, users b "
                 "WHERE a.username='live_guest2' AND b.username='live_guest1'")
        self.query(2, "listen", ticket, peer=peer(2), status=403)
        self.assertNotIn("seat", self.query(2))
        links = self.query(1, "publish", ticket, publisher=token)["links"]
        self.assertNotIn(peer(2), [link["peer"] for link in links])
        self.query(0, "remove", ticket)
        self.query(1, "publish", ticket, publisher=token, status=409)
        self.query(3, "listen", ticket, peer=peer(3), status=409)

    def test_eligibility_timeout_and_session_rollover(self):
        self.sql("UPDATE users SET is_private=1 WHERE username='live_guest2'")
        self.query(2, "request", status=403)
        self.sql("UPDATE users SET age_band='16-17' WHERE username='live_guest2'")
        self.query(2, status=403)
        ticket, token = self.join()
        self.sql("UPDATE live_guest_seats SET expires=0")
        self.query(1, "publish", ticket, publisher=token, status=409)
        self.assertNotIn("seat", self.query(0))
        ticket, token = self.join()
        self.sql("UPDATE users SET is_private=1 WHERE username='live_guest1'")
        self.query(1, "publish", ticket, publisher=token, status=409)
        self.assertNotIn("seat", self.query(0))
        self.assertEqual(201,self.users[0].post_json("/live/start", {"title":"New"})[0])
        self.query(1, "publish", ticket, publisher=token, status=403)
        conn = app.connect(self.db)
        try:
            self.assertIsNone(conn.execute("SELECT 1 FROM live_guest_seats WHERE ticket=?", (ticket,)).fetchone())
        finally:
            conn.close()
