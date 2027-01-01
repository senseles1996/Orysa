"""HTTP regressions for receipts, message ownership, live changes and metrics."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import sqlite3
import tempfile
import threading
import unittest
from urllib.parse import quote
from pathlib import Path

from test_app import Client, social_app


class MessengerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = str(Path(tmp.name) / "chat.db")
        server = social_app.make_server("127.0.0.1", 0, self.db_path)
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        self.port = server.server_port
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.db = sqlite3.connect(self.db_path)
        self.addCleanup(self.db.close)

    def register(self, name):
        client = Client(self.port)
        code, _, html = client.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "secret123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(code, 303, html)
        return client

    def test_lost_ack(self):
        alice, bob = self.register("alice"), self.register("bob")
        payload = {"body": "Тест", "client_message_id": "single-id"}
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: alice.post_json("/messages/bob", payload), range(4)))
        self.assertEqual(sorted(r[0] for r in results), [200, 200, 200, 201])
        ids = {json.loads(r[2])["id"] for r in results}
        self.assertEqual(len(ids), 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM notifications WHERE message_id=?",
                                         tuple(ids)).fetchone()[0], 1)
        self.assertEqual(alice.post_json("/messages/bob", dict(payload, body="Інше"))[0], 409)
        self.assertEqual(alice.post_json("/messages/bob", dict(payload, client_message_id="2"))[0], 201)
        self.assertEqual(alice.post_json("/messages/bob", dict(payload, client_message_id="?"))[0], 400)
        self.assertEqual(bob.post_json("/messages/alice", payload)[0], 201)
        _, _, raw = alice.post_json("/chats", {"title": "Команда Orysa", "usernames": "bob"})
        path = f'/chats/{json.loads(raw)["id"]}/messages'
        self.assertEqual(alice.post_json(path, payload)[0], 201)
        self.assertEqual(alice.post_json(path, payload)[0], 200)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM chat_group_messages").fetchone()[0], 1)

    def test_changes_and_privacy(self):
        a, b, c = [self.register(n) for n in ("alice", "bob", "carol")]
        payload = {"body": "Початок", "client_message_id": "a"}
        mid = json.loads(a.post_json("/messages/bob", payload)[2])["id"]
        own, their = f"/messages/bob/{mid}", f"/messages/alice/{mid}"
        self.assertEqual(b.post_json(their + "/edit", payload)[0], 403)
        self.assertEqual(b.post_json(their + "/delete")[0], 403)
        self.assertEqual(c.post_json(their + "/save", {"saved": True})[0], 404)
        self.assertEqual(a.post_json(own + "/edit", {"body": " "})[0], 400)
        self.assertEqual(a.post_json(own + "/edit", {"body": "Новий текст"})[0], 200)
        self.assertEqual(b.post_json(their + "/react", {"emoji": "🔥"})[0], 200)
        self.assertEqual(b.post_json(their + "/pin")[0], 200)
        self.assertEqual(b.post_json(their + "/save", {"saved": True})[0], 200)
        self.assertIn("Новий текст", b.request("GET", "/messages/alice?saved=1")[2])
        self.assertNotIn("Новий текст", a.request("GET", "/messages/bob?saved=1")[2])
        poll = f"/messages/alice/poll?after={mid}&revision=0"
        changed = json.loads(b.request("GET", poll)[2])
        self.assertEqual(changed["changes"], [{"id": mid, "body": "Новий текст", "edited": True,
                                              "pinned": True, "deleted": False, "my_reaction": "🔥", "reactions": ["🔥 1"]}])
        self.assertEqual(json.loads(c.request("GET", poll)[2])["changes"], [])
        b.post_json("/messages/alice", {"body": "Цитата", "reply_to": mid})
        self.assertEqual(a.post_json(own + "/delete")[0], 200)
        self.assertTrue(json.loads(b.request("GET", poll)[2])["changes"][0]["deleted"])
        self.assertEqual(a.post_json("/messages/bob", payload)[0], 409)
        self.assertEqual(self.db.execute("SELECT body, reply_to_id FROM messages").fetchall(),
                         [("Цитата", None)])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM message_saves").fetchone()[0], 0)

    def test_scheduling(self):
        a, b = self.register("alice"), self.register("bob")
        path = "/messages/bob"
        due = datetime.now(timezone.utc) + timedelta(hours=1)
        payload = {"client_message_id": "future", "body": "Завтра", "send_at": due.isoformat()}
        self.assertEqual(a.post_json(path, payload)[0], 201)
        self.assertTrue(json.loads(a.post_json(path, payload)[2])["scheduled"])
        self.assertEqual(json.loads(b.request("GET", "/messages/alice/scheduled")[2])["scheduled"], [])
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 0)
        self.assertEqual(a.post_json(path, dict(payload, client_message_id="past", send_at="2000-01-01"))[0], 400)
        sid = json.loads(a.post_json(path, dict(payload, client_message_id="cancel"))[2])["id"]
        self.assertEqual(b.post_json(f"/messages/alice/scheduled/{sid}/cancel")[0], 404)
        self.assertEqual(a.post_json(f"{path}/scheduled/{sid}/cancel")[0], 200)
        with social_app.connect(self.db_path) as conn:
            later = (due + timedelta(minutes=1)).isoformat()
            deliver = social_app.SocialHandler.deliver_scheduled
            self.assertEqual(len(deliver(conn, later)), 2)
            self.assertEqual(deliver(conn, later), [])
            self.assertFalse(json.loads(a.post_json(path, payload)[2])["scheduled"])
            self.assertEqual(a.post_json(path, {"body": "Тихо", "silent": True})[0], 201)
            self.assertEqual(a.post_json(path, dict(payload, client_message_id="block"))[0], 201)
            with conn:
                conn.execute("INSERT INTO blocks(blocker_id,blocked_id,created_at)"
                             " SELECT sender_id,recipient_id,created_at FROM messages LIMIT 1")
            self.assertEqual(deliver(conn, later), [])
            self.assertEqual(conn.execute("SELECT failed FROM scheduled_dms").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0], 2)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM notifications WHERE kind='message'").fetchone()[0], 1)

    def test_group_actions_and_quote_access(self):
        a, b, other = [self.register(name) for name in ("alice", "bob", "outside")]
        chat = json.loads(a.post_json("/chats", {"title": "Книги", "usernames": "bob"})[2])["id"]
        page = f"/chats/{chat}"
        path = page + "/messages"
        mid = json.loads(b.post_json(path, {"body": "Я читаю книжку ||фінал||"})[2])["id"]
        url = path + "/" + str(mid)
        for action in ("edit", "delete", "save", "react", "pin"):
            self.assertEqual(other.post_json(url + "/" + action, {"body": "Тест"})[0], 404)
        self.assertEqual(a.post_json(url + "/edit", {"body": "Ні"})[0], 403)
        self.assertEqual(b.post_json(url + "/pin")[0], 403)
        self.assertEqual(a.post_json(url + "/pin")[0], 200)
        self.assertEqual(b.post_json(url + "/react", {"emoji": "👏"})[0], 200)
        self.assertEqual(a.post_json(url + "/save", {"saved": True})[0], 200)
        self.assertIn("книжку", a.request("GET", "/messages/saved/all")[2])
        self.assertNotIn("фінал", a.request("GET", "/messages/saved/all")[2])
        self.assertNotIn("книжку", b.request("GET", "/messages/saved/all")[2])
        for text in ("читаю", "інше"):
            self.assertEqual(a.post_json(path, {"body": "Цікаво", "quote_text": text, "reply_to": mid})[0], 201)
        content = a.request("GET", page)[2]
        self.assertIn(">читаю</blockquote>", content)
        self.assertNotIn(">інше</blockquote>", content)
        self.assertIn("👏 1", content)
        self.assertEqual(b.post_json(url + "/edit", {"body": "Прочитано"})[0], 200)
        self.assertNotIn("читаю", a.request("GET", page)[2])
        self.assertEqual(b.post_json(url + "/delete")[0], 200)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM group_saves").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM group_reactions").fetchone()[0], 0)

    def test_saved_search_across_pages(self):
        alice, bob = self.register("alice"), self.register("bob")
        users = dict(self.db.execute("SELECT username,id FROM users"))
        with self.db:
            for i in range(52):
                text = "Перша **зустріч**" if i == 0 else "Кава ||Таємниця||"
                mid = self.db.execute(
                    "INSERT INTO messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)",
                    (users["bob"], users["alice"], text, social_app.now_iso())).lastrowid
                self.db.execute("INSERT INTO message_saves(user_id,message_id) VALUES(?,?)",
                                (users["alice"], mid))
        archive = "/messages/saved/all"
        self.assertNotIn("Перша", alice.request("GET", archive)[2])
        url = archive + "?q=" + quote("ЗУСТРІЧ")
        self.assertIn("Перша зустріч", alice.request("GET", url)[2])
        self.assertNotIn("Перша зустріч", bob.request("GET", url)[2])
        self.assertNotIn('class="saved-entry"', alice.request("GET", archive + "?q=" + quote("таємниця"))[2])
        page_two = alice.request("GET", archive + "?q=" + quote("кава") + "&page=2")[2]
        self.assertEqual(page_two.count('class="saved-entry"'), 1)
        self.assertIn("?page=1&amp;q=" + quote("кава"), page_two)

    def test_presence_delivery(self):
        a, b = self.register("alice"), self.register("bob")
        payload = {"body":"Зустріч", "send_at":"online", "client_message_id":"visit"}
        self.assertEqual(a.post_json("/messages/bob", payload)[0], 403)
        a.post_json("/users/bob/follow")
        b.post_json("/users/alice/follow")
        self.assertTrue(json.loads(a.post_json("/messages/bob", payload)[2])["scheduled"])
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 0)
        for _ in range(2):
            reply = json.loads(b.request("GET", "/messages/alice/poll?after=0")[2])
            self.assertEqual([m["body"] for m in reply["messages"]], ["Зустріч"])
        mid = reply["messages"][0]["id"]
        b.post_json("/messages/alice", {"body":"Коли?", "reply_to":mid, "quote_text":"стріч"})
        resp = json.loads(a.request("GET", "/messages/bob/poll?after=0")[2])
        self.assertEqual(resp["messages"][-1]["quote_text"], "стріч")
        self.assertEqual(a.post_json("/messages/bob/"+str(mid)+"/delete")[0], 200)
        self.assertIsNone(self.db.execute("SELECT quote_text FROM messages").fetchone()[0])

    def test_foreground_sound_claim_respects_silent_mute_and_concurrent_polls(self):
        a, b = self.register("alice"), self.register("bob")
        def send(silent=False):
            code, _, raw = a.post_json("/messages/bob", {"body": "Test", "silent": silent})
            self.assertEqual(code, 201)
            return json.loads(raw)["id"]

        def poll():
            return json.loads(b.request("GET", "/messages/alice/poll?after=0")[2])

        normal, silent = send(), send(True)
        with ThreadPoolExecutor(2) as pool:
            polls = list(pool.map(lambda _: poll(), range(2)))
        self.assertEqual([i for data in polls for i in data.get("sound_ids", [])], [normal])
        self.assertTrue(all({normal, silent} <= {m["id"] for m in data["messages"]} for data in polls))
        self.assertFalse(poll().get("sound_ids"))
        a_id, b_id = (self.db.execute("SELECT id FROM users WHERE username=?", (name,)).fetchone()[0]
                      for name in ("alice", "bob"))
        send()
        with self.db:
            self.db.execute("INSERT INTO dm_preferences(user_id,peer_id,choice) VALUES(?,?,'mute')", (b_id, a_id))
        self.assertFalse(poll().get("sound_ids"))
        with self.db:
            self.db.execute("DELETE FROM dm_preferences WHERE user_id=? AND peer_id=?", (b_id, a_id))
        send()
        with self.db:
            self.db.execute("INSERT INTO user_prefs(user_id,notify_messages) VALUES(?,0)"
                            " ON CONFLICT(user_id) DO UPDATE SET notify_messages=0", (b_id,))
        self.assertFalse(poll().get("sound_ids"))

    def test_unread_across_conversations(self):
        a, b = self.register("alice"), self.register("bob")

        def counts():
            data = json.loads(b.request("GET", "/api/poll", headers={"X-Orysa-Inbox": "1"})[2])
            return data["unread_messages"], data["unread_notifications"], data["unread_total"]

        self.assertEqual(counts(), (0, 0, 0))
        for silent in (False, True):
            self.assertEqual(a.post_json("/messages/bob", {"body": "Кава", "silent": silent})[0], 201)
        self.assertEqual(counts(), (2, 1, 2))
        group, channel = ["/chats/" + str(json.loads(a.post_json("/chats", {
            "title": kind, "kind": kind, "usernames": "bob"})[2])["id"]) for kind in ("group", "channel")]
        topics = [json.loads(a.post_json(group + "/topics", {"title": name})[2])["topic"]
                  for name in ("Книги", "Поезія")]
        for path, topic in [(channel, 0), (group, 0), (group, topics[0]), (group, topics[1])]:
            self.assertEqual(a.post_json(path + "/messages", {"body": "Кава", "topic": topic})[0], 201)
        for url in ("/messages", "/messages/alice?q=" + quote("Кава"), group + "?q=" + quote("Кава")):
            self.assertEqual(b.request("GET", url)[0], 200)
            self.assertEqual(counts(), (6, 1, 6))
        for url, remaining in [(group, 5), (group + "?topic=" + str(topics[1]), 4), (channel, 3)]:
            self.assertEqual(b.request("GET", url)[0], 200)
            self.assertEqual(counts(), (remaining, 1, remaining))
        b.request("GET", "/messages/alice")
        self.assertEqual(counts(), (1, 0, 1))
        b.request("GET", group + "?topic=" + str(topics[0]))
        self.assertEqual(counts(), (0, 0, 0))

    def test_block_and_unfollow_cancel_pending_sends(self):
        a, b = self.register("alice"), self.register("bob")
        a.post_json("/users/bob/follow")
        b.post_json("/users/alice/follow")
        online = {"body": "До зустрічі", "send_at": "online"}
        self.assertEqual(a.post_json("/messages/bob", online)[0], 201)
        b.post_json("/users/alice/follow")
        b.post_json("/users/alice/follow")
        self.assertEqual(self.db.execute("SELECT failed FROM scheduled_dms").fetchone(), (1,))
        due = datetime.now(timezone.utc) + timedelta(hours=1)
        self.assertEqual(b.post_json("/messages/alice", dict(online, send_at=due.isoformat()))[0], 201)
        self.assertEqual(a.post_json("/messages/bob", {"body": "Недоступний текст"})[0], 201)
        self.assertEqual(a.post_json("/messages/bob", online)[0], 201)
        self.assertEqual(b.post_json("/users/alice/block")[0], 200)
        self.assertNotIn("Недоступний текст", b.request("GET", "/messages")[2])
        self.assertEqual(json.loads(b.request("GET", "/api/poll")[2])["unread_total"], 0)
        self.assertEqual(self.db.execute("SELECT sum(failed) FROM scheduled_dms").fetchone(), (3,))
        b.post_json("/users/alice/block")
        a.post_json("/users/bob/follow")
        b.post_json("/users/alice/follow")
        b.request("GET", "/messages/alice/poll?after=0")
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(social_app.SocialHandler.deliver_scheduled(
                conn, (due + timedelta(minutes=1)).isoformat()), [])
        self.assertEqual(self.db.execute("SELECT body FROM messages").fetchall(), [("Недоступний текст",)])

    def test_channel_permissions(self):
        a, b, c = [self.register(n) for n in ("alice", "bob", "carl")]
        status, _, data = a.post_json("/chats", {"title": "Оголошення", "kind": "channel"})
        self.assertEqual(status, 201)
        path = "/chats/" + str(json.loads(data)["id"])
        self.assertEqual(a.post_json(path+"/members", {"username":"bob"})[0], 200)
        self.assertEqual(c.request("GET", path)[0], 404)
        self.assertEqual(c.post_json(path+"/leave")[0], 404)
        self.assertEqual(b.post_json(path+"/messages", {"body":"Не можна"})[0], 403)
        self.assertEqual(a.post_json(path+"/topics", {"title":"test"})[0], 403)
        mid = json.loads(a.post_json(path+"/messages", {"body":"Вітаю!"})[2])["id"]
        self.assertIn("reader-mode", b.request("GET", path)[2])
        msg = path+"/messages/"+str(mid)
        self.assertEqual(b.post_json(msg+"/edit", {"body":"Інший текст"})[0], 403)
        self.assertEqual(b.post_json(msg+"/react", {"emoji":"🔥"})[0], 200)
        self.assertEqual(b.post_json(msg+"/save", {"saved":True})[0], 200)
        self.assertEqual(b.post_json(path+"/leave")[0], 200)
        self.assertNotIn("Вітаю!", b.request("GET", "/messages/saved/all")[2])

    def test_topic_boundaries_reads_and_bots(self):
        a, b = self.register("alice"), self.register("bob")
        def group(name):
            return "/chats/" + str(json.loads(a.post_json("/chats", {"title":name,"usernames":"bob"})[2])["id"])
        path, other = group("Кава"), group("Хобі")
        self.assertEqual(b.post_json(path+"/topics", {"title":"Вечір"})[0], 403)
        topic = json.loads(a.post_json(path+"/topics", {"title":"Вечір"})[2])["topic"]
        self.assertEqual(a.post_json(path+"/topics", {"title":"ВЕЧІР"})[0], 400)
        self.assertEqual(a.request("GET", other+"?topic="+str(topic))[0], 404)
        self.assertEqual(a.post_json(other+"/messages", {"topic":topic, "body":"Ні"})[0], 403)
        url = path+"/messages"
        first = json.loads(a.post_json(url, {"body":"Окрема репліка"})[2])["id"]
        cmd = {"command":"/info", "label":"Організатор", "response":"Субота о 12"}
        self.assertEqual(b.post_json(path+"/commands", cmd)[0], 403)
        self.assertEqual(a.post_json(path+"/commands", cmd)[0], 200)
        payload = {"body":"/info","topic":topic,"client_message_id":"one","reply_to":first}
        result = b.post_json(url, payload)
        mid = json.loads(result[2])["id"]
        self.assertEqual(b.post_json(url,payload)[0], 200)
        self.assertIsNone(self.db.execute("SELECT reply_to_id FROM chat_group_messages WHERE id=?", (mid,)).fetchone()[0])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM chat_group_messages WHERE bot_label IS NOT NULL").fetchone()[0],1)
        self.assertNotIn("Субота", b.request("GET",path)[2])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM topic_reads").fetchone()[0],1)
        page = path+"?topic="+str(topic)
        self.assertIn("Субота", a.request("GET",page)[2])
        self.assertNotIn("Окрема репліка", a.request("GET",page)[2])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM topic_reads").fetchone()[0],2)
        self.assertEqual(b.post_json(url+f"/{mid}/save",{"saved":True})[0],200)
        self.assertIn(f"topic={topic}#msg-{mid}", b.request("GET","/messages/saved/all")[2])
        self.assertEqual(a.post_json(path+"/status", {"topic":topic,"closed":1})[0],200)
        self.assertEqual(b.post_json(url,{"topic":topic,"body":"Зачинено"})[0],403)
        self.assertEqual(b.post_json(url+f"/{mid}/edit",{"body":"Зачинено"})[0],403)
        self.assertEqual(a.post_json(path+"/status", {"topic":topic,"closed":0})[0],200)
        self.assertEqual(a.post_json(path+"/commands", {"command":"/info","remove":"1"})[0],200)
        self.assertEqual(b.post_json(url,{"topic":topic,"body":"/info"})[0],201)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM chat_group_messages WHERE bot_label IS NOT NULL").fetchone()[0],1)

    def test_bot_capability_scope_revocation_and_cleanup(self):
        a, b, service = self.register("alice"), self.register("bob"), Client(self.port)
        group = json.loads(a.post_json("/chats", {"title":"Книги","usernames":"bob"})[2])["id"]
        url = f"/chats/{group}"
        keys = {}
        for command in ("info", "place"):
            a.post_json(url+"/commands", {"label":"Клуб","command":command,"response":"Вітаю"})
            self.assertEqual(b.post_json(url+"/connect", {"command":command})[0],403)
            keys[command] = json.loads(a.post_json(url+"/connect", {"command":command})[2])["token"]
        self.assertNotIn(keys["info"], a.request("GET",url)[2])

        def bot(cmd, payload=None):
            return service.request("GET" if payload is None else "POST",
                "/api/v1/bot/updates" if payload is None else "/api/v1/bot/reply",
                json_body=payload,headers={"Authorization":"Bearer "+keys[cmd]})

        self.assertEqual(a.request("GET","/api/v1/bot/updates")[0],401)
        for text in ("Текст розмови","/info нотатка","/info"):
            b.post_json(url+"/messages", {"body":text})
        result = json.loads(bot("info")[2])
        self.assertEqual(set(result), {"ok", "command", "updates"})
        self.assertEqual(len(result["updates"]), 1)
        self.assertEqual(json.loads(bot("place")[2])["updates"],[])
        response = {"ticket":result["updates"][0], "body":"Виставка в п’ятницю"}
        self.assertEqual(bot("place",response)[0],404)
        self.assertEqual(bot("info",response)[0],201)
        self.assertEqual(bot("info",response)[0],404)
        self.assertIn("Виставка в п’ятницю", b.request("GET",url)[2])
        mid = json.loads(b.post_json(url+"/messages",{"body":"/info"})[2])["id"]
        self.assertEqual(b.post_json(url+f"/messages/{mid}/edit",{"body":"Інше"})[0],200)
        self.assertEqual(json.loads(bot("info")[2])["updates"],[])
        b.post_json(url+"/messages", {"body":"/info"})
        ticket = json.loads(bot("info")[2])["updates"][0]
        self.assertEqual(b.post_json(url+"/leave")[0], 200)
        self.assertEqual(bot("info", dict(response, ticket=ticket))[0], 404)
        self.assertEqual(a.post_json(url+"/members", {"username":"bob"})[0], 200)
        a.post_json(url+"/disconnect", {"command":"info"})
        self.assertEqual(bot("info")[0],401)
        a.post_json(url+"/leave")
        self.assertEqual(bot("place")[0],401)

    def test_secret_access_and_lifecycle(self):
        import base64
        a, b, c = [self.register(n) for n in ("alice", "bob", "carl")]
        path, peer = "/messages/bob/secret", "/messages/alice/secret"
        self.assertEqual(a.request("GET", path)[0],403)
        a.post_json("/users/bob/follow")
        b.post_json("/users/alice/follow")
        self.assertEqual(a.post_json(path, {"action":"join","public":"bad"})[0],400)
        def public(n):
            return base64.b64encode(bytes([4])+bytes([n])*64).decode()
        join = {"action":"join","public":public(1)}
        self.assertEqual(a.post_json(path, join, csrf=False)[0],403)
        self.assertEqual(a.post_json(path, join)[0],200)
        state = json.loads(b.request("GET",peer+"/state")[2])
        room = state["room"]["id"]
        self.assertEqual(a.post_json(path,dict(join,room=room,public=public(2)))[0],409)
        self.assertEqual(c.request("GET",peer+"/state")[0],403)
        self.assertEqual(b.post_json(peer,dict(join,room=room,public=public(2)))[0],200)
        self.assertEqual(a.post_json(path,{"action":"send","room":room,"body":"plaintext"})[0],400)
        packet = {"action":"send","room":room,"nonce":"A"*16,"packet":"A"*32}
        for _ in range(2):
            self.assertEqual(a.post_json(path,packet)[0],200)
        self.assertEqual(a.post_json(path,dict(packet,packet="B"*32))[0],409)
        state = json.loads(b.request("GET",peer+"/state")[2])
        self.assertEqual(len(state["messages"]), 1)
        self.assertEqual(json.loads(b.request("GET", "/api/poll")[2])["unread_messages"], 1)
        read = {"action": "read", "room": room, "through": state["messages"][0]["id"]}
        self.assertEqual(a.post_json(path, read)[0], 400)
        self.assertEqual(b.post_json(peer, dict(read, through=999))[0], 400)
        self.assertEqual(b.post_json(peer, read)[0], 200)
        self.assertEqual(json.loads(b.request("GET", "/api/poll")[2])["unread_messages"], 0)
        self.assertEqual(json.loads(a.request("GET", path+"/state")[2])["seen"], 0)
        self.assertEqual(b.post_json(peer,{"action":"close","room":room})[0],200)
        self.assertFalse(self.db.execute("SELECT 1 FROM sealed_packets").fetchone())
        self.assertEqual(a.post_json(path,packet)[0],409)
        b.post_json("/users/alice/follow")
        self.assertEqual(a.request("GET",path+"/state")[0],403)

    def test_metrics(self):
        admin = self.register("operator")
        users = [self.register(f"person{i}") for i in range(6)]
        with self.db:
            self.db.execute("UPDATE users SET is_admin=1 WHERE username='operator'")
            for i, hours in enumerate([167, 168, 191, 192, 0, 169]):
                created = datetime.now(timezone.utc) - timedelta(hours=171 if i == 5 else 250)
                uid = self.db.execute("SELECT id FROM users WHERE username=?", (f"person{i}",)).fetchone()[0]
                self.db.execute("UPDATE users SET created_at=?,acquisition_source='paid_social_ua_pl' WHERE id=?",
                                (created.isoformat(timespec="seconds"), uid))
                self.db.execute("INSERT INTO analytics_events(user_id,event,props_json,created_at)"
                                " VALUES(?,'meaningful_action','{}',?)",
                                (uid, (created + timedelta(hours=hours)).isoformat(timespec="seconds")))
        def page():
            return admin.request("GET", "/owner/metrics")[2]
        self.assertIn("2 / 40.0%", page())
        self.assertGreaterEqual(page().count("40.0%"), 2)
        # Verify each edge independently, with an ISO T and a month boundary.
        start = datetime(2024, 2, 25, 15, 30, 0, tzinfo=timezone.utc)
        with self.db:
            self.db.execute("UPDATE users SET created_at=? WHERE username LIKE 'person%'",
                            (start.isoformat(),))
            self.db.execute("DELETE FROM analytics_events WHERE event='meaningful_action'")
        for seconds, expected in [(168*3600-1, 0), (168*3600, 1), (192*3600-1, 1), (192*3600, 0)]:
            with self.subTest(seconds=seconds), self.db:
                self.db.execute("INSERT OR REPLACE INTO analytics_events"
                                "(user_id,event,props_json,dedupe_key,created_at)"
                                " SELECT id,'meaningful_action','{}','one',? FROM users WHERE username='person0'",
                                ((start+timedelta(seconds=seconds)).isoformat(),))
                self.db.commit()
                self.assertIn(f"2024-02-25</td><td>6</td><td>{expected} /", page())
        post = json.loads(users[0].post_json("/posts", {"body": "Зустрінемось?"})[2])["id"]
        for i, person in enumerate(users[1:]):
            self.assertEqual(person.post_json(f"/posts/{post}/comments", {"body": f"Я теж {i}"})[0], 201)
            for _ in range(2):
                self.assertEqual(person.post_json(f"/posts/{post}/show-less")[0], 200)
            if i == 3:
                self.assertIn("«Показувати менше»: —", page())
        self.assertIn("«Показувати менше»: 5", page())
        self.assertIn("<strong>1</strong>", page())
