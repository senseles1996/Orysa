"""Чати №84: typing, реакції, відповідь-цитата."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class ChatReactionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_fast_confirmation_preserves_order_and_incoming_calls(self):
        a, b = self.register("quickfox"), self.register("quickowl")
        for client, peer in [(a, "quickowl"), (b, "quickfox")]:
            self.assertEqual(client.post_json(f"/users/{peer}/follow", {})[0], 200)
        path = "/messages/quickowl"
        def send(text, after):
            status, _, raw = a.post_json(path, {"body": text, "after": after})
            self.assertEqual(status, 201)
            return json.loads(raw)
        first = send(" hi ", 0)
        self.assertEqual(first["message"]["body"], "hi")
        self.assertEqual(first["message"]["id"], first["id"])
        self.assertTrue(first["message"]["mine"])
        b.post_json("/messages/quickfox", {"body": "incoming"})
        second = send("reply", first["id"])
        self.assertNotIn("message", second)
        self.assertEqual(b.post_json("/calls", {"to":"quickfox", "mode":"audio"})[0], 201)
        poll = json.loads(a.request("GET", path + "/poll?after=" + str(first["id"]))[2])
        self.assertEqual([m["body"] for m in poll["messages"]], ["incoming", "reply"])
        self.assertTrue(poll["ringing"])
        self.assertIsNone(json.loads(b.request("GET", "/messages/quickfox/poll")[2])["ringing"])

    def test_live_presence_and_room_card_are_scoped_to_the_chat(self):
        sender = self.register("worldanna")
        reader = self.register("worldivan")
        observer = self.register("worldoleh")

        def poll(client, username, after=0):
            status, _, raw = client.request("GET", f"/messages/{username}/poll?after={after}")
            self.assertEqual(status, 200, raw)
            return json.loads(raw)

        self.assertFalse(poll(sender, "worldivan")["online"])
        self.assertFalse(poll(reader, "worldanna")["online"])
        for user, peer in [(reader, "worldanna"), (sender, "worldivan"),
                           (sender, "worldoleh"), (observer, "worldanna")]:
            self.assertEqual(user.post_json(f"/users/{peer}/follow", {})[0], 200)
        self.assertFalse(poll(sender, "worldivan")["online"])
        self.assertTrue(poll(reader, "worldanna")["online"])
        self.assertFalse(poll(observer, "worldanna")["online"])
        with self.server._chat_lock:
            for pair in self.server._chat_visits:
                self.server._chat_visits[pair] -= 20
        self.assertFalse(poll(reader, "worldanna")["online"])

        self.assertEqual(sender.post_json("/messages/worldivan/typing")[0], 200)
        self.assertTrue(poll(reader, "worldanna")["typing"])
        status, _, raw = sender.post_json("/messages/worldivan", {
            "share_world": True, "body": "https://example.org", "sender_id": 999})
        self.assertEqual(status, 201, raw)
        card = json.loads(raw)["id"]
        self.assertIsNone(poll(sender, "worldivan")["read_through"])
        received = poll(reader, "worldanna")
        self.assertFalse(received["typing"])
        self.assertTrue(received["messages"][0]["world"])
        self.assertEqual(received["messages"][0]["body"], "Мій світ")
        self.assertEqual(poll(sender, "worldivan", card)["read_through"], card)
        self.assertFalse(poll(observer, "worldanna")["messages"])
        self.assertEqual(sender.post_json("/messages/worldivan", {"body": "Мій світ"})[0], 201)
        self.assertFalse(poll(reader, "worldanna", card)["messages"][0]["world"])
        _, _, html = reader.request("GET", "/messages/worldanna")
        self.assertEqual(html.count('class="world-invite"'), 1)
        self.assertIn('href="/profile/worldanna#world-room"', html)
        self.assertNotIn("https://example.org", html)

    def test_apple_countdown_requires_two_distinct_participants(self):
        a,b,c = [self.register("duo_"+n) for n in "abc"]
        url = "https://music.apple.com/ua/album/example/123456?i=987654"
        path, reverse = "/messages/duo_b", "/messages/duo_a"
        def send(body):
            return json.loads(a.post_json(path,{"body":body})[2])["id"]
        def snapshot(client, path):
            return json.loads(client.request("GET", path+"/poll")[2])["apple_cue"]
        mid = send(url)
        ready = {"action":"apple-ready","id":mid,"url":url}
        for bad_url in [url.replace(".com/",".com.invalid/"),url.replace("987654","bad"),url.replace("/album/","/playlist/")]:
            bad = dict(ready, id=send(bad_url), url=bad_url)
            self.assertEqual(a.post_json(path+"/listen",bad)[0],400)
        for bad in (dict(ready,id=send("text")),dict(ready,id=False)):
            self.assertEqual(a.post_json(path+"/listen",bad)[0],400)
        self.assertEqual(c.post_json(path+"/listen",ready)[0],400)
        self.assertEqual(a.post_json(path+"/listen",ready,csrf=False)[0],403)
        for attempt in range(2):
            self.assertEqual(a.post_json(path+"/listen",ready)[0],200)
            own = snapshot(a,path)
            self.assertTrue(own["host"])
            self.assertIsNone(own["until"])
        with social_app.connect(self.db_path) as conn:
            pair = conn.execute("SELECT low_id, high_id FROM dm_apple_cues WHERE message_id=?", (mid,)).fetchone()
            self.assertLessEqual(own["remaining"], 90000)
            future = social_app.listening.clock() + 90001
            self.assertIsNone(social_app.listening.read_cue(conn, tuple(pair), pair[0], future))
        self.assertIsNone(snapshot(c,path))
        invite = snapshot(b,reverse)
        self.assertFalse(invite["host"])
        self.assertEqual(invite["session"],own["session"])
        self.assertEqual(b.post_json(reverse+"/listen",dict(ready,session="stale"))[0],409)
        self.assertEqual(b.post_json(reverse+"/listen",dict(ready,session=invite["session"]))[0],200)
        countdown = snapshot(a,path)
        self.assertTrue(0 < countdown["until"] <= 5000)
        self.assertLessEqual(snapshot(b,reverse)["until"],countdown["until"])
        cancel = {"action":"apple-cancel","id":mid,"session":invite["session"]}
        self.assertEqual(a.post_json(path+"/listen",cancel)[0],200)
        self.assertIsNone(snapshot(b,reverse))
        self.assertEqual(a.post_json(path+"/listen",ready)[0],200)
        self.assertEqual(a.post_json(path+"/listen",cancel)[0],409)
        self.assertEqual(a.post_json(f"{path}/{mid}/edit",{"body":url+"1"})[0],200)
        self.assertIsNone(snapshot(b,reverse))
        self.assertEqual(a.post_json(path+"/listen",ready)[0],409)
        mid = send(url)
        self.assertEqual(a.post_json(path+"/listen",dict(ready,id=mid))[0],200)
        self.assertEqual(a.post_json(f"{path}/{mid}/delete")[0],200)
        self.assertIsNone(snapshot(b,reverse))
        self.assertEqual(a.post_json(path+"/listen",dict(ready,id=send(url)))[0],200)
        self.assertEqual(b.post_json("/users/duo_a/block")[0],200)
        self.assertEqual(a.post_json(path+"/listen",ready)[0],403)
        with social_app.connect(self.db_path) as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM dm_apple_cues").fetchone())

    def test_typing_can_stop_without_sending(self):
        a, b = self.register("dots_a"), self.register("dots_b")
        path = "/messages/dots_b/typing"
        for active in (True, False):
            self.assertEqual(a.post_json(path, {"active":active})[0], 200)
            poll = json.loads(b.request("GET", "/messages/dots_a/poll")[2])
            self.assertIs(poll["typing"], active)
            self.assertFalse(poll["messages"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires ffmpeg")
    def test_shared_music_privacy_and_playback(self):
        a, b, outsider = [self.register("tune_" + x) for x in "abc"]
        path, reverse = "/messages/tune_b", "/messages/tune_a"
        def upload(blob, key):
            return a.post_multipart(path+"/voice", fields={"music_title":"Summer <waves>", "client_message_id":key},
                                    file_field="voice", filename="song.mp3", file_type="audio/mpeg", file_bytes=blob)
        def status():
            return json.loads(b.request("GET",reverse+"/poll")[2])["listening"]
        self.assertEqual(upload(b"ID3"+bytes(64),"broken")[0],400)
        audio = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i","sine=d=8","-f","mp3","pipe:1"])
        code, _, body = upload(audio,"tune")
        self.assertEqual(code,201,body)
        mid = json.loads(body)["id"]
        self.assertEqual(json.loads(upload(audio,"tune")[2])["id"],mid)
        self.assertIsNone(status())
        source = "/voice/" + str(mid)
        self.assertEqual(b.request("GET",source,headers={"Range":"bytes=1-8"})[0],206)
        self.assertEqual(outsider.request("GET",source)[0],404)
        self.assertIn("Summer &lt;waves&gt;",b.request("GET",reverse)[2])
        start = {"action":"start","id":mid}
        self.assertEqual(outsider.post_json(reverse+"/listen",start)[0],400)
        self.assertEqual(a.post_json(path+"/listen",start,csrf=False)[0],403)
        self.assertEqual(a.post_json(path+"/listen",start)[0],200)
        live = status()
        self.assertTrue(live["playing"])
        self.assertEqual(live["id"],mid)
        self.assertIsNone(json.loads(outsider.request("GET",reverse+"/poll")[2])["listening"])
        pause = {"action":"pause","version":live["version"]}
        self.assertEqual(b.post_json(reverse+"/listen",pause)[0],200)
        self.assertEqual(a.post_json(path+"/listen",pause)[0],409)
        paused = status()
        self.assertFalse(paused["playing"])
        seek = {"action":"seek","version":paused["version"]}
        for bad in (True,-1,"4",900000):
            self.assertEqual(b.post_json(reverse+"/listen",dict(seek,position=bad))[0],400)
        self.assertEqual(b.post_json(reverse+"/listen",dict(seek,position=3000))[0],200)
        self.assertEqual(status()["position"],3000)
        with social_app.connect(self.db_path) as conn:
            conn.execute("UPDATE dm_listening SET expires_ms=0 WHERE message_id=?",(mid,))
        self.assertIsNone(status())
        self.assertEqual(a.post_json(path+"/listen",start)[0],200)
        self.assertEqual(a.post_json(path+f"/{mid}/delete")[0],200)
        self.assertIsNone(status())
        self.assertEqual(b.request("GET",source)[0],404)
        self.assertEqual(upload(audio,"tune")[0],409)
        other = json.loads(upload(audio,"second")[2])["id"]
        self.assertEqual(a.post_json(path+"/listen",dict(start,id=other))[0],200)
        self.assertEqual(b.post_json("/users/tune_a/block")[0],200)
        self.assertEqual(a.post_json(path+"/listen",dict(start,id=other))[0],403)
        self.assertEqual(b.request("GET",f"/voice/{other}")[0],404)
        with social_app.connect(self.db_path) as conn:
            self.assertIsNone(conn.execute("SELECT 1 FROM dm_listening WHERE message_id=?",(other,)).fetchone())

    def test_typing_reaction_reply(self):
        a = self.register("chata")
        b = self.register("chatb")
        status, _, body = a.post_json(
            "/messages/chatb", {"body": "Привіт!"})
        self.assertEqual(status, 201, body)
        msg_id = json.loads(body)["id"]
        status, _, _ = b.post_json("/messages/chata/typing")
        self.assertEqual(status, 200)
        status, _, body = a.request("GET", "/messages/chatb")
        self.assertIn("друкує…", body)
        status, _, _ = b.post_json(
            f"/messages/chata/{msg_id}/react", {"emoji": "🔥"})
        self.assertEqual(status, 200)
        status, _, body = b.post_json(
            "/messages/chata", {"body": "І тобі!", "reply_to": msg_id})
        self.assertEqual(status, 201, body)
        status, _, body = a.request("GET", "/messages/chatb")
        self.assertIn("bubble-quote", body)
        self.assertIn("🔥 1", body)
        # Чужа реакція на чуже повідомлення заборонена.
        c = self.register("chatc")
        status, _, _ = c.post_json(
            f"/messages/chata/{msg_id}/react", {"emoji": "🔥"})
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
