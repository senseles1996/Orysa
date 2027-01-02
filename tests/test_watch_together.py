"""Private media rooms over authenticated HTTP. No calls to media providers."""
from concurrent.futures import ThreadPoolExecutor
import html
import json
import re
import unittest
from unittest.mock import patch

import test_chat_archive as archive
from test_app import Client
import radio_library
import watch_together as rooms


VIDEO = "Xz_18-04ax9"
LINK = "https://www.youtube.com/watch?v=" + VIDEO + "&t=1m2s&si=private"
INVITE = dict(action="invite", kind="youtube", url=LINK, client_id="watch-1")
RADIO = dict(action="invite", kind="radio", station="midnight", client_id="radio-1")
DIRECT = dict(action="invite", kind="link", url="https://media.example.com/film.mp4", client_id="video-1")


class SourceTests(unittest.TestCase):
    def test_direct_files_are_normalized_offline(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("No DNS lookup")):
            for name in ("film.mp4", "film.WEBM", "My%20film.mov", "%D0%9A%D1%96%D1%82.mp4"):
                url = "https://Media.Example.COM:443/demo/" + name
                validated = rooms.parse_link(url)
                self.assertEqual(validated, "https://media.example.com/demo/" + name)
                self.assertEqual(rooms.parse_link(validated), validated)

    def test_public_watch_links_keep_query_and_provider_paths(self):
        urls = (
            "https://www.tiktok.com/@creator/video/1234567890123456789?is_from_webapp=1",
            "https://vimeo.com/123456789?share=copy",
            "https://www.instagram.com/reel/AbC_123/?igsh=share",
            "https://media.example.com/live/index.m3u8?quality=720",
            "https://cdn.example.org/play?id=42&download=1",
            "https://media.example.com/video.mp4?quality=720#t=5",
            "https://example.org/",
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(rooms.parse_watch_link(url), url)
                self.assertEqual(rooms.parse_watch_link(rooms.parse_watch_link(url)), url)
        for url in (
            None, "http://example.org/video", "https://127.0.0.1/video",
            "https://localhost/video", "https://nas.local/video",
            "https://evil.com@media.example.org/video", "https://media.example.org:444/video",
            "https://media.example.org/%2e%2e/video", "https://media.example.org/a%2Fb",
            "https://media.example.org/video?%74oken=secret",
            "https://media.example.org/video?signature=secret",
            "https://media.example.org/video?private=1",
            "https://media.example.org/video#access_token=secret",
            "https://media.example.org/video?value=%0a", "https://media.example.org/%zz",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                rooms.parse_watch_link(url)

    def test_direct_link_rejects_unsafe_hosts_paths_and_tracking(self):
        for host in ("localhost", "a.localhost", "nas", "nas.home.arpa", "lan.local", "host.internal",
                     "192.168.1.2", "8.8.8.8", "0x7f000001", "127.1", "2130706433", "[::1]",
                     "user@host.com", "a:b@host.com", "host.com:8080", "host.com:", "host.com.",
                     "host..com", "-host.com", "example.com\\@localhost", "host%2Ecom"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                rooms.parse_link("https://" + host + "/video.mp4")
        for url in (None, [], "", "http://example.com/file.mp4", "data:video/mp4,file.mp4",
                    "https://example.com/" + "a" * 2048 + ".mp4", "https://example.com",
                    "https://example.com/film.mp4.html", "https://example.com/../film.mp4",
                    "https://example.com/%2e%2e/film.mp4", "https://example.com/%FF.mp4",
                    "https://example.com/a%3Fb.mp4", "https://example.com/a%2Fb.mp4",
                    DIRECT["url"] + "?sig=secret", DIRECT["url"] + "#t=1", DIRECT["url"] + "?",
                    DIRECT["url"] + "#", DIRECT["url"] + "\n"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                rooms.parse_link(url)

    def test_known_forms_and_start_offsets(self):
        for path, seconds in (
            ("youtube.com/watch?v=" + VIDEO, 0),
            ("www.youtube.com/shorts/" + VIDEO + "?t=30", 30),
            ("m.youtube.com/live/" + VIDEO + "#t=2h3m7s", 7387),
            ("music.youtube.com/watch?v=" + VIDEO + "&list=skip", 0),
            ("www.youtube-nocookie.com/embed/" + VIDEO + "?start=147", 147),
            ("youtu.be/" + VIDEO + "?si=private&t=12s", 12),
        ):
            self.assertEqual(rooms.parse_youtube("https://" + path), (VIDEO, seconds * 1000))

    def test_unknown_hosts_malformed_ids_and_ambiguous_links(self):
        for url in (
            None, [], "", "http://youtu.be/" + VIDEO, "https://youtube.com.evil.test/watch?v=" + VIDEO,
            "https://youtube.com@evil.test/watch?v=" + VIDEO, "https://a@youtu.be/" + VIDEO,
            "https://youtu.be:8080/" + VIDEO, "https://youtu.be/bad", LINK + "&v=" + VIDEO,
            LINK + "&start=12", LINK + "#t=47", LINK + "\n", "https://youtu.be/" + VIDEO + "?t=24h",
            "https://youtube.com/watch?v=", "https://youtu.be/" + VIDEO + "/more",
            "https://youtube.com/playlist?list=" + VIDEO, "https://example.test/?" + LINK,
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                rooms.parse_youtube(url)


class TogetherTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    path = "/messages/archive1"
    reverse = "/messages/archive0"

    def post(self, client, payload, code=200, path=None):
        chat = path or (self.reverse if client is self.b else self.path)
        status, headers, raw = client.post_json(chat + "/together", payload)
        self.assertEqual(status, code, raw)
        self.assertIn("no-store", headers["cache-control"][0])
        return json.loads(raw).get("together")

    def act(self, client, state, action, code=200, **fields):
        args = {k: state[k] for k in ("session", "id", "version")}
        return self.post(client, dict(args, action=action, **fields), code)

    def poll(self, client):
        path = self.reverse if client is self.b else self.path
        status, _, raw = client.request("GET", path + "/poll?after=0&revision=0")
        self.assertEqual(status, 200, raw)
        return json.loads(raw)["together"]

    def radio_state(self, client, code=200, path=None):
        chat = path or (self.reverse if client is self.b else self.path)
        status, headers, raw = client.request("GET", chat + "/together", headers={"Accept": "application/json"})
        self.assertEqual(status, code, raw)
        self.assertIn("no-store", headers["cache-control"][0])
        data = json.loads(raw)
        if code != 200:
            self.assertNotIn("together", data)
            return None
        self.assertEqual(set(data), {"together"})
        return data["together"]

    def test_away_from_chat_refreshes_only_joined_live_radio_without_read_receipts(self):
        for invitation in (INVITE, dict(RADIO, station="tide", client_id="score")):
            room = self.post(self.a, invitation, 201)
            self.assertIsNone(self.radio_state(self.a))
            self.act(self.a, room, "end")
        host = self.post(self.a, RADIO, 201)
        self.assertEqual(self.radio_state(self.a)["session"], host["session"])
        self.assertIsNone(self.radio_state(self.b))
        self.assertIsNone(self.radio_state(self.c))
        both = self.act(self.b, host, "join")
        tuned = self.act(self.a, both, "tune", station="ltbr")
        self.act(self.a, tuned, "listening", station="ltbr", listener="f" * 32, active=True)
        self.assertEqual(self.a.post_json(self.path, {"body": "Непрочитане повідомлення"})[0], 201)

        def receipts():
            return [self.db.execute(f"SELECT id,read_at FROM {table} ORDER BY id").fetchall()
                    for table in ("messages", "notifications")]

        before = receipts()
        self.assertIsNone(before[0][-1][1])
        state = self.radio_state(self.b)
        self.assertEqual(state["station"], "ltbr")
        self.assertTrue(state["peerListening"])
        self.assertEqual(state["version"], tuned["version"])
        self.assertNotIn("Непрочитане", json.dumps(state, ensure_ascii=False))
        self.assertEqual(receipts(), before)
        self.act(self.b, state, "leave")
        self.assertIsNone(self.radio_state(self.b))
        self.assertFalse(self.radio_state(self.a)["peerJoined"])

    def test_away_from_chat_rechecks_access_lock_and_block(self):
        self.radio_state(Client(self.a.port), 401)
        for name in ("archive0", "no_such_user", "orysa_assistant"):
            self.radio_state(self.a, 403, "/messages/" + name)
        host = self.post(self.a, RADIO, 201)
        with self.db:
            self.db.execute("UPDATE users SET restricted_until='2099-01-01' WHERE id=?", (self.ids[0],))
        self.radio_state(self.a, 403)
        with self.db:
            self.db.execute("UPDATE users SET restricted_until=NULL WHERE id=?", (self.ids[0],))
        hide = dict(action="hide", kind="direct", target=self.ids[1])
        self.assertEqual(self.a.post_json("/messages/inbox/organize", hide)[0], 200)
        self.radio_state(self.a, 423)
        self.assertEqual(self.a.post_json("/messages/lock/password", {"password": "test-chat-archive"})[0], 200)
        self.assertEqual(self.radio_state(self.a)["id"], host["id"])
        self.assertEqual(self.a.post_json("/messages/lock/close")[0], 200)
        self.radio_state(self.a, 423)
        self.assertEqual(self.a.post_json("/users/archive1/block")[0], 200)
        self.radio_state(self.b, 403)

    def test_away_from_chat_drops_changed_deleted_cleared_and_expired_invites(self):
        for action in ("edit", "delete", "clear", "expire"):
            host = self.post(self.a, dict(RADIO, client_id=action), 201)
            self.act(self.b, host, "join")
            if action == "expire":
                with patch.object(rooms, "clock", return_value=host["expires"] + 60_000):
                    self.assertIsNone(self.radio_state(self.a))
                    self.assertIsNone(self.radio_state(self.b))
                continue
            if action == "clear":
                clear = dict(action="delete", kind="direct", target=self.ids[1], through=host["id"])
                self.assertEqual(self.a.post_json("/messages/inbox/organize", clear)[0], 200)
            else:
                path = f"{self.path}/{host['id']}/{action}"
                self.assertEqual(self.a.post_json(path, {"body": "Інший текст"})[0], 200)
            self.assertIsNone(self.radio_state(self.a))
            self.assertIsNone(self.radio_state(self.b))

    def test_consent_clock_control_leave_and_return(self):
        with patch.object(rooms, "clock", return_value=1_800_000_000_000) as clock:
            host = self.post(self.a, INVITE, 201)
            self.assertTrue(host["host"] and host["joined"])
            self.assertFalse(host["peerJoined"] or host["playing"])
            self.assertEqual(host["video"], VIDEO)
            self.assertEqual(host["position"], 62000)
            self.act(self.a, host, "play", 409)
            self.act(self.b, host, "play", 409)
            clock.return_value += 5100
            guest = self.poll(self.b)
            self.assertTrue(guest["peerJoined"])
            self.assertFalse(guest["host"] or guest["joined"])
            self.assertEqual(guest["position"], 62000)
            joined = self.act(self.b, guest, "join")
            self.assertTrue(joined["joined"] and joined["peerJoined"])
            self.assertFalse(joined["playing"])
            self.assertEqual(self.act(self.b, joined, "join"), joined)
            self.act(self.a, host, "end", 409)
            live = self.act(self.a, joined, "play")
            clock.return_value += 2700
            self.assertEqual(self.poll(self.b)["position"], 64700)
            for pos in (True, -1, rooms.MAX_MS, 1.2, None, "0"):
                self.act(self.b, live, "seek", 400, position=pos)
            moved = self.act(self.b, live, "seek", position=500)
            self.act(self.a, live, "pause", 409)
            clock.return_value += 310
            paused = self.act(self.a, moved, "pause")
            self.assertEqual(paused["position"], 810)
            clock.return_value += 500
            self.assertEqual(self.poll(self.b)["position"], 810)
            live = self.act(self.b, paused, "play", position=1000)
            clock.return_value += 1500
            left = self.act(self.a, live, "leave")
            self.assertFalse(left["joined"] or left["playing"])
            self.assertEqual(left["position"], 2500)
            self.act(self.b, left, "play", 409)
            back = self.act(self.a, left, "join")
            self.assertFalse(back["playing"])
            self.assertIsNone(self.act(self.b, back, "end"))
            self.assertIsNone(self.poll(self.a))
            self.post(self.a, INVITE, 409)

    def test_link_invitation_is_private_idempotent_and_synchronized(self):
        a, b = self.ids[:2]
        with self.db:
            self.db.executemany("INSERT INTO follows VALUES (?,?,CURRENT_TIMESTAMP)", [(a, b), (b, a)])
        self.post(self.a, dict(DIRECT, url=DIRECT["url"] + "?private=1"), 400)
        self.post(self.a, dict(DIRECT, id=1), 400)
        self.assertFalse(self.db.execute("SELECT 1 FROM dm_together").fetchone())
        with patch.object(rooms, "clock", return_value=1_800_000_000_000) as clock:
            host = self.post(self.a, DIRECT, 201)
            self.assertEqual(host, self.post(self.a, DIRECT))
            self.assertEqual(host["kind"], "link")
            self.assertEqual(host["src"], DIRECT["url"])
            self.assertIsNone(host["video"])
            self.assertIsNone(host["station"])
            self.assertFalse(host["playing"] or host["peerJoined"])
            body, = self.db.execute("SELECT body FROM messages WHERE id=?", (host["id"],)).fetchone()
            self.assertEqual(body, rooms.LINK_INVITE)
            self.assertNotIn("https", body)
            self.post(self.a, dict(DIRECT, url="https://media.example.com/other.mov"), 409)
            self.act(self.a, host, "play", 409)
            guest = self.poll(self.b)
            self.assertFalse(guest["joined"])
            self.assertEqual(guest["src"], host["src"])
            joined = self.act(self.b, guest, "join")
            live = self.act(self.a, joined, "play", countdown=True)
            self.assertEqual(live["startsAt"], clock.return_value + rooms.VIDEO_COUNTDOWN_MS)
            clock.return_value = live["startsAt"] + 200
            self.assertEqual(self.poll(self.b)["position"], 200)
            moved = self.act(self.b, live, "seek", position=2900)
            self.assertEqual(self.act(self.a, moved, "pause")["position"], 2900)
            with self.db:
                self.db.execute("UPDATE dm_together SET media='link:https://localhost/private.mp4'")
            self.assertIsNone(self.poll(self.a))
            self.assertIsNone(self.poll(self.b))
            with self.db:
                self.db.execute("UPDATE dm_together SET media=?", ("link:" + DIRECT["url"],))
                self.db.execute("UPDATE messages SET body='edited' WHERE id=?", (host["id"],))
            self.assertIsNone(self.poll(self.b))

    def test_public_page_invite_keeps_source_pair_scoped(self):
        a, b = self.ids[:2]
        with self.db:
            self.db.executemany("INSERT INTO follows VALUES (?,?,CURRENT_TIMESTAMP)", [(a, b), (b, a)])
        url = "https://www.tiktok.com/@creator/video/1234567890123456789?is_from_webapp=1"
        host = self.post(self.a, dict(DIRECT, url=url), 201)
        self.assertEqual(host["src"], url)
        self.assertEqual(self.poll(self.b)["src"], url)
        self.assertFalse(self.poll(self.b)["joined"])
        body, = self.db.execute("SELECT body FROM messages WHERE id=?", (host["id"],)).fetchone()
        self.assertNotIn(url, body)

    def test_shared_countdown_uses_server_time_and_freezes_until_start(self):
        with patch.object(rooms, "clock", return_value=1_800_000_000_000) as clock:
            host = self.post(self.a, INVITE, 201)
            self.act(self.a, host, "play", 409, countdown=True)
            joined = self.act(self.b, host, "join")
            live = self.act(self.a, joined, "play", countdown=True, startsAt=1)
            deadline = clock.return_value + rooms.VIDEO_COUNTDOWN_MS
            self.assertEqual(live["startsAt"], deadline)
            clock.return_value += 720
            peer = self.poll(self.b)
            self.assertEqual((peer["startsAt"], peer["position"]), (deadline, 62000))
            # A seek changes only the target frame, not the agreed start time.
            moved = self.act(self.b, peer, "seek", position=4000)
            self.assertEqual(moved["startsAt"], deadline)
            clock.return_value = deadline + 450
            for client in (self.a, self.b):
                state = self.poll(client)
                self.assertIsNone(state["startsAt"])
                self.assertEqual(state["position"], 4450)
            stopped = self.act(self.a, moved, "pause")
            for action in ("pause", "leave"):
                pending = self.act(self.b, stopped, "play", countdown=True)
                clock.return_value += 500
                stopped = self.act(self.a, pending, action)
                clock.return_value = pending["startsAt"] + 1000
                state = self.poll(self.b)
                self.assertFalse(state["playing"])
                self.assertIsNone(state["startsAt"])
                self.assertEqual(state["position"], 4450)

    def test_retries_never_duplicate_or_revive_an_invitation(self):
        clone = Client(self.a.port)
        clone.cookies = self.a.cookies.copy()
        with ThreadPoolExecutor(max_workers=2) as workers:
            replies = list(workers.map(lambda c: c.post_json(self.path + "/together", INVITE), [self.a, clone]))
        self.assertEqual(sorted(res[0] for res in replies), [200, 201])
        room = self.post(self.a, INVITE)
        self.assertEqual({json.loads(res[2])["id"] for res in replies}, {room["id"]})
        row = self.db.execute("SELECT body FROM messages WHERE id=?", (room["id"],)).fetchone()
        self.assertEqual(row[0], "https://youtu.be/" + VIDEO + "?t=62")
        self.assertEqual(self.db.execute("SELECT count(*) FROM notifications WHERE message_id=?",
                                         (room["id"],)).fetchone()[0], 1)
        self.post(self.a, dict(INVITE, url=LINK.replace("1m2s", "42")), 409)
        self.post(self.b, dict(INVITE, client_id="other"), 409)
        status, _, page = self.b.request("GET", self.reverse)
        self.assertEqual(status, 200)
        embedded = json.loads(html.unescape(re.search('data-together="([^"]+)"', page)[1]))
        self.assertEqual(embedded["session"], room["session"])
        self.assertFalse(embedded["joined"])
        self.assertEqual(self.a.post_json(f"{self.path}/{room['id']}/delete")[0], 200)
        self.assertIsNone(self.poll(self.b))
        self.post(self.a, INVITE, 409)
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_together").fetchone()[0], 0)

    def test_existing_link_is_pair_scoped_and_invalidated_on_edit_or_clear(self):
        status, _, sent = self.a.post_json(self.path, {"body": LINK})
        self.assertEqual(status, 201)
        mid = json.loads(sent)["id"]
        prior = dict(INVITE, id=mid)
        self.post(self.c, prior, 409)
        self.post(self.b, dict(prior, url=LINK.replace("1m2s", "20s")), 409)
        host = self.post(self.b, prior)
        self.assertTrue(host["host"])
        self.assertEqual(host["id"], mid)
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 1)
        self.assertEqual(self.a.post_json(f"{self.path}/{mid}/edit", {"body": "Changed"})[0], 200)
        self.assertIsNone(self.poll(self.b))
        self.act(self.a, host, "join", 409)
        new = self.post(self.a, INVITE, 201)
        clear = dict(action="delete", kind="direct", target=self.ids[1], through=new["id"])
        self.assertEqual(self.a.post_json("/messages/inbox/organize", clear)[0], 200)
        self.assertIsNone(self.poll(self.b))
        self.post(self.a, INVITE, 409)
        replay = dict(INVITE, id=new["id"], url="https://youtu.be/" + VIDEO + "?t=62", client_id="again")
        self.post(self.a, replay, 409)
        self.post(self.b, replay, 409)

    def test_station_allowlist_expiry_and_stale_session(self):
        data = dict(action="invite", kind="radio", client_message_id="listen", station="dusk")
        for station in (None, 1, [], "https://example.test", "music"):
            self.post(self.a, dict(data, station=station), 400)
        with patch.object(rooms, "clock", return_value=1_800_000_000_000) as clock:
            first = self.post(self.b, data, 201)
            self.assertEqual(first["station"], "dusk")
            self.assertIsNone(first["video"])
            clock.return_value = first["expires"]
            self.assertIsNone(self.poll(self.a))
            self.post(self.b, data, 409)
            second = self.post(self.a, dict(data, station="bloom"), 201)
            self.act(self.b, dict(second, session=first["session"]), "join", 409)
            joined = self.act(self.b, second, "join")
            live = self.act(self.a, joined, "play", countdown=True)
            self.assertIsNone(live["startsAt"])
            clock.return_value = live["expires"]
            self.assertIsNone(self.poll(self.b))
            self.act(self.a, live, "pause", 409)

    def test_live_radio_presence_requires_playback_and_is_independent(self):
        host = self.post(self.a, RADIO, 201)
        self.assertEqual(host["station"], "midnight")
        self.assertFalse(host["playing"] or host["peerListening"])
        body = self.db.execute("SELECT body FROM messages WHERE id=?", (host["id"],)).fetchone()[0]
        self.assertEqual(body, "Midnight Radio · Прямий ефір")
        tab = dict(listener="a" * 32, active=True)
        guest = self.poll(self.b)
        self.assertFalse(guest["peerListening"] or guest["joined"])
        self.act(self.b, guest, "listening", 409, **tab)
        self.act(self.a, host, "listening", **tab)
        guest = self.poll(self.b)
        self.assertTrue(guest["peerListening"])
        self.assertNotIn(tab["listener"], json.dumps(guest))
        both = self.act(self.b, guest, "join")
        self.assertTrue(both["peerListening"])
        # The host can still report presence if the guest joins in flight.
        updated = self.act(self.a, host, "listening", **tab)
        self.assertEqual(updated["version"], both["version"])
        self.assertFalse(updated["peerListening"])
        self.act(self.b, both, "listening", **tab)
        self.assertTrue(self.poll(self.a)["peerListening"])
        for action in ("play", "pause", "seek"):
            self.act(self.a, both, action, 400, position=0)
        # Stopping on one tab cannot silence another tab or the other user.
        self.act(self.a, both, "listening", listener="b" * 32, active=True)
        self.act(self.a, both, "listening", listener=tab["listener"], active=False)
        self.assertTrue(self.poll(self.b)["peerListening"])
        self.act(self.a, both, "listening", listener="b" * 32, active=False)
        self.assertFalse(self.poll(self.b)["peerListening"])
        self.assertTrue(self.poll(self.a)["peerListening"])
        left = self.act(self.b, both, "leave")
        self.assertFalse(self.poll(self.a)["peerListening"])
        self.act(self.b, both, "listening", 409, **tab)
        self.act(self.a, left, "listening", **tab)
        self.assertIsNone(self.act(self.a, left, "end"))
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_live_listeners").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM messages").fetchone()[0], 1)

    def test_tuning_preserves_the_original_invite_and_requires_fresh_presence(self):
        host = self.post(self.a, RADIO, 201)
        tab = dict(listener="a" * 32, active=True)
        self.act(self.a, host, "listening", **tab)
        both = self.act(self.b, host, "join")
        self.act(self.b, both, "listening", **tab)
        self.assertTrue(self.poll(self.a)["peerListening"])
        tuned = self.act(self.b, both, "tune", station="ltbr")
        self.assertEqual(tuned["station"], "ltbr")
        self.assertEqual(tuned["version"], both["version"] + 1)
        self.assertEqual(tuned["tuneVersion"], tuned["version"])
        self.assertTrue(tuned["joined"] and tuned["peerJoined"])
        for client in (self.a, self.b):
            current = self.poll(client)
            self.assertEqual(current["station"], "ltbr")
            self.assertEqual(current["session"], host["session"])
            self.assertFalse(current["peerListening"])
        self.act(self.a, both, "tune", 409, station="airfm")
        self.act(self.a, both, "listening", 409, station="midnight", **tab)
        self.act(self.a, tuned, "listening", 409, **tab)
        self.act(self.a, tuned, "listening", 409, station="airfm", **tab)
        self.act(self.a, tuned, "listening", station="ltbr", **tab)
        self.assertTrue(self.poll(self.b)["peerListening"])
        same = self.act(self.a, tuned, "tune", station="ltbr")
        self.assertEqual(same["version"], tuned["version"])
        self.assertTrue(self.poll(self.b)["peerListening"])
        # Replaying the invite must succeed only with its original media.
        self.assertEqual(self.post(self.a, RADIO)["station"], "ltbr")
        self.post(self.a, dict(RADIO, station="ltbr"), 409)
        self.assertEqual(self.db.execute("SELECT id, body FROM messages").fetchall(),
                         [(host["id"], "Midnight Radio · Прямий ефір")])
        self.assertEqual(self.db.execute("SELECT count(*) FROM notifications WHERE message_id=?",
                                         (host["id"],)).fetchone()[0], 1)
        back = self.act(self.a, tuned, "tune", station="midnight")
        self.act(self.a, both, "listening", 409, **tab)
        self.assertFalse(self.poll(self.b)["peerListening"])
        self.act(self.b, back, "end")
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_live_tuning").fetchone()[0], 0)

    def test_live_selection_is_confined_to_joined_listeners_and_curated_stations(self):
        room = self.post(self.b, dict(RADIO, station="airfm"), 201)
        self.assertEqual(room["station"], "airfm")
        self.assertFalse(self.poll(self.a)["joined"])
        self.assertNotIn("https://", json.dumps(room))
        self.act(self.a, room, "tune", 409, station="ltbr")
        self.act(self.c, room, "tune", 409, station="ltbr")
        for station in (None, 1, [], {}, "https://example.test/live", "dusk", "unknown"):
            self.act(self.b, room, "tune", 400, station=station)
        tuned = self.act(self.b, room, "tune", station="ltbr")
        self.assertFalse(tuned["peerJoined"])
        self.act(self.a, room, "join", 409)
        joined = self.act(self.a, tuned, "join")
        self.act(self.b, tuned, "listening", station="ltbr", listener="f" * 32, active=True)
        self.assertTrue(self.poll(self.a)["peerListening"])
        left = self.act(self.a, joined, "leave")
        self.act(self.a, left, "tune", 409, station="airfm")
        self.act(self.b, left, "end")
        for invitation in (INVITE, dict(RADIO, station="tide", client_id="composition")):
            other = self.post(self.a, invitation, 201)
            self.act(self.a, other, "tune", 400, station="midnight")
            self.act(self.a, other, "end")

    def test_approved_station_invite_and_presence_use_only_the_catalog(self):
        proposal = dict(action="suggest", name="Наш ефір", url="https://radio.example.org/live.mp3")
        with self.db:
            pending = radio_library.change(self.db, self.ids[0], proposal)["suggestions"][0]
        for station in (pending["url"], pending["id"], "custom_" + pending["id"], pending):
            self.post(self.a, dict(RADIO, station=station), 400)
        with self.db:
            station = radio_library.approve(self.db, pending["id"], self.ids[2])
        invite = dict(RADIO, station=station)
        for key in ("url", "name", "site", "stream"):
            self.post(self.a, dict(invite, **{key: "https://other.example.org/live"}), 400)
        host = self.post(self.a, invite, 201)
        self.assertEqual(self.db.execute("SELECT body FROM messages").fetchall(), [("Наш ефір · Прямий ефір",)])
        self.assertEqual(self.poll(self.b)["station"], station)
        self.assertNotIn(pending["url"], json.dumps(self.poll(self.b)))
        self.act(self.b, host, "tune", 409, station="midnight")
        joined = self.act(self.b, host, "join")
        tab = dict(listener="a" * 32, active=True)
        self.act(self.a, joined, "listening", 409, **tab)
        self.act(self.a, joined, "listening", 400, station=station, url=pending["url"], **tab)
        self.act(self.a, joined, "listening", station=station, **tab)
        self.assertTrue(self.poll(self.b)["peerListening"])
        self.act(self.b, joined, "play", 400)
        tuned = self.act(self.b, joined, "tune", station="airfm")
        self.assertFalse(tuned["peerListening"])
        self.assertEqual(self.post(self.a, invite)["station"], "airfm")
        with self.db:
            radio_library.withdraw_approved(self.db, station)
        self.assertIsNone(self.poll(self.b))
        self.assertIsNone(self.radio_state(self.b))
        self.act(self.a, tuned, "tune", 409, station="midnight")
        self.post(self.a, invite, 400)
        self.post(self.b, RADIO, 201)

    def test_withdrawing_tuned_station_invalidates_live_room_and_stale_actions(self):
        proposal = dict(action="suggest", name="Тиха хвиля", url="https://wave.example.org/live")
        host = self.post(self.a, RADIO, 201)
        with self.db:
            entry = radio_library.change(self.db, self.ids[1], proposal)["suggestions"][0]
        for station in (entry["url"], entry["id"], "custom_" + entry["id"], entry):
            self.act(self.a, host, "tune", 400, station=station)
        with self.db:
            station = radio_library.approve(self.db, entry["id"], self.ids[2])
        self.act(self.a, host, "tune", 400, station=station, stream=entry["url"])
        tuned = self.act(self.a, host, "tune", station=station)
        self.assertEqual(tuned["version"], host["version"] + 1)
        self.assertEqual(self.poll(self.b)["station"], station)
        self.act(self.a, host, "tune", 409, station="midnight")
        tab = dict(station=station, listener="a" * 32, active=True)
        self.act(self.a, tuned, "listening", **tab)
        self.assertTrue(self.poll(self.b)["peerListening"])
        with self.db:
            radio_library.withdraw_approved(self.db, station)
        for client in (self.a, self.b):
            self.assertIsNone(self.poll(client))
            self.assertIsNone(self.radio_state(client))
        self.act(self.a, tuned, "listening", 409, **tab)
        self.act(self.b, tuned, "join", 409)
        self.post(self.a, RADIO, 409)
        fresh = self.post(self.a, dict(RADIO, client_id="new"), 201)
        self.assertNotEqual(fresh["session"], host["session"])
        self.act(self.a, fresh, "tune", 400, station=station)
        self.assertFalse(self.poll(self.b)["peerListening"])

    def test_tuning_race_allows_one_change_per_version(self):
        room = self.act(self.b, self.post(self.a, RADIO, 201), "join")
        action = {key: room[key] for key in ("session", "id", "version")}
        with ThreadPoolExecutor(max_workers=2) as workers:
            calls = [workers.submit(client.post_json, path + "/together",
                                    dict(action, action="tune", station=station))
                     for client, path, station in ((self.a, self.path, "ltbr"), (self.b, self.reverse, "airfm"))]
            results = [call.result() for call in calls]
        self.assertEqual(sorted(result[0] for result in results), [200, 409])
        winner = next(json.loads(body)["together"] for status, _, body in results if status == 200)
        self.assertEqual(self.poll(self.a)["station"], winner["station"])
        self.assertEqual(self.poll(self.b)["station"], winner["station"])
        self.assertEqual(winner["version"], room["version"] + 1)
        self.assertEqual(self.a.post_json(f"{self.path}/{room['id']}/delete")[0], 200)
        self.assertIsNone(self.poll(self.b))
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_live_tuning").fetchone()[0], 0)

    def test_live_radio_presence_timeout_and_room_renewal(self):
        with patch.object(rooms, "clock", return_value=1_800_000_000_000) as clock:
            host = self.post(self.b, RADIO, 201)
            tab = dict(listener="0" * 32, active=True)
            clock.return_value = host["expires"] - 10
            renewed = self.act(self.b, host, "listening", **tab)
            clock.return_value += 10_000
            self.assertTrue(self.poll(self.a)["peerListening"])
            renewed = self.act(self.b, renewed, "listening", **tab)
            clock.return_value += rooms.LISTENING_MS - 1
            self.assertTrue(self.poll(self.a)["peerListening"])
            clock.return_value += 1
            self.assertFalse(self.poll(self.a)["peerListening"])
            clock.return_value = renewed["expires"]
            self.assertIsNone(self.poll(self.a))
            self.act(self.b, renewed, "listening", 409, **tab)
            new = self.post(self.b, dict(RADIO, client_id="radio-2"), 201)
            self.assertFalse(self.poll(self.a)["peerListening"])
            self.act(self.b, dict(new, session=host["session"]), "listening", 409, **tab)

    def test_live_radio_validates_tab_membership_and_station(self):
        tab = dict(listener="f" * 32, active=True)
        song = self.post(self.a, dict(RADIO, station="dusk", client_id="score"), 201)
        self.assertNotIn("peerListening", song)
        self.act(self.a, song, "listening", 400, **tab)
        self.act(self.a, song, "end")
        room = self.post(self.a, RADIO, 201)
        self.act(self.c, room, "listening", 409, **tab)
        for invalid in ("z" * 32, "", "a" * 33, True, [], None):
            self.act(self.a, room, "listening", 400, listener=invalid, active=True)
        for invalid in (None, 1, "false", []):
            self.act(self.a, room, "listening", 400, listener=tab["listener"], active=invalid)
        self.act(self.a, dict(room, version=room["version"] + 1), "listening", 409, **tab)
        for n in range(rooms.MAX_LISTENERS_PER_USER):
            self.act(self.a, room, "listening", listener=f"{n:032x}", active=True)
        self.act(self.a, room, "listening", 409, **tab)
        self.act(self.a, room, "listening", listener="0" * 32, active=True)
        self.assertTrue(self.poll(self.b)["peerListening"])
        self.assertEqual(self.b.post_json("/users/archive0/block")[0], 200)
        self.act(self.a, room, "listening", 403, **tab)
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_live_listeners").fetchone()[0], 0)

    def test_auth_hidden_chat_and_block(self):
        self.post(Client(self.a.port), INVITE, 401)
        self.assertEqual(self.a.post_json(self.path + "/together", INVITE, csrf=False)[0], 403)
        for peer in ("archive0", "orysa_assistant", "unknown_peer"):
            self.post(self.a, INVITE, 403, "/messages/" + peer)
        for invalid in ("", True, "/", "a" * 97):
            self.post(self.a, dict(INVITE, client_id=invalid), 400)
        host = self.post(self.b, INVITE, 201)
        self.act(self.c, host, "join", 409)
        hide = dict(action="hide", kind="direct", target=self.ids[1])
        self.assertEqual(self.a.post_json("/messages/inbox/organize", hide)[0], 200)
        self.act(self.a, host, "join", 423)
        self.assertNotIn(host["session"], self.a.request("GET", self.path)[2])
        self.assertEqual(self.a.post_json("/messages/lock/password", {"password": "test-chat-archive"})[0], 200)
        self.act(self.a, host, "join")
        self.assertEqual(self.b.post_json("/users/archive0/block")[0], 200)
        self.post(self.a, INVITE, 403)
        self.assertEqual(self.db.execute("SELECT count(*) FROM dm_together").fetchone()[0], 0)
