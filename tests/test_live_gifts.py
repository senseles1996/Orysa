"""Public room reactions with isolated sessions and no currency."""
import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from test_app import Client, social_app
import live_gifts


class LiveGiftTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = tmp.name + "/test.db"
        server = social_app.make_server("127.0.0.1", 0, self.db)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.host, self.fan, self.audience, self.anon = [Client(server.server_port) for _ in range(4)]
        for client, name in zip((self.host, self.fan, self.audience), ("singer", "anastasia", "seagull")):
            status, _, _ = client.request("POST", "/register", data={
                "username": name, "display_name": name, "password": "temporary123",
                "date_of_birth": "1990-01-01", "rules_accepted": "1"})
            self.assertEqual(status, 303)
        code, _, body = self.host.post_json("/live/start", {"title": "Sunset"})
        self.assertEqual(code, 201)
        self.path = "/live/" + str(json.loads(body)["id"]) + "/gifts"
        self.data = {"kind": "wave", "nonce": "one_unique_request"}
        self.conn = social_app.connect(self.db)
        self.addCleanup(self.conn.close)

    def read(self, user, suffix=""):
        code, _, body = user.request("GET", self.path + suffix, headers={"Accept":"application/json"})
        return code, json.loads(body)

    def test_cinema_recovery_after_empty_first_poll(self):
        start = 1700000000000
        with (patch.object(live_gifts, "_clock", return_value=start) as now,
              patch.object(live_gifts, "has_firebird", return_value=True)):
            first = self.read(self.audience, "?after=0")[1]
            self.assertEqual(first["server_ms"], start)
            self.assertIs(first["firebird"], True)
            self.assertEqual(first["events"], [])
            since = "&since_ms=" + str(first["server_ms"])
            now.return_value = start + 1000
            self.assertEqual(self.fan.post_json(self.path, dict(self.data, kind="firebird"))[0], 201)
            now.return_value = start + 6000
            self.assertEqual(self.fan.post_json(self.path, dict(self.data, nonce="older_reaction"))[0], 201)
            now.return_value = start + 31000
            self.assertEqual(self.fan.post_json(self.path, dict(self.data, nonce="newer_reaction"))[0], 201)
            # A fresh join sees only the last 15 seconds. A returning viewer
            # can also catch the missed film, but not the expired reaction.
            fresh = self.read(self.host, "?after=0")[1]["events"]
            self.assertEqual([e["kind"] for e in fresh], ["wave"])
            recovered = self.read(self.audience, "?after=0" + since)[1]["events"]
            self.assertEqual([e["kind"] for e in recovered], ["firebird", "wave"])
            cursor = str(recovered[0]["id"])
            self.assertEqual(self.read(self.audience, "?after=" + cursor + since)[1]["events"], fresh)
            # Joining after that film was sent must not bring it back on poll two.
            later = "?after=0&since_ms=" + str(start + 2000)
            self.assertEqual(self.read(self.audience, later)[1]["events"], fresh)
            now.return_value = start + 61000
            self.assertEqual(len(self.read(self.host, "?after=0" + since)[1]["events"]), 1)
            self.audience.post_json("/users/anastasia/block")
            self.assertEqual(self.read(self.audience, "?after=0" + since)[1]["events"], [])
            now.return_value += 1
            self.assertEqual(self.read(self.host, "?after=0&since_ms=1")[1]["events"], [])

    def test_cinema_recovery_paginates_from_zero_in_order(self):
        start = 1700000000000
        with (patch.object(live_gifts, "_clock", return_value=start) as now,
              patch.object(live_gifts, "has_firebird", return_value=True)):
            first = self.read(self.host)[1]
            since = "&since_ms=" + str(first["server_ms"])
            self.assertEqual(self.fan.post_json(self.path, dict(self.data, kind="firebird"))[0], 201)
            for i in range(3):
                now.return_value = start + 20000 + i * 4500
                for sender in (self.fan, self.audience):
                    data = dict(self.data, nonce=f"room_reaction_{i}")
                    self.assertEqual(sender.post_json(self.path, data)[0], 201)
            page = self.read(self.host, "?after=0" + since)[1]["events"]
            self.assertEqual(len(page), 6)
            self.assertEqual(page[0]["kind"], "firebird")
            tail = self.read(self.host, "?after=" + str(page[-1]["id"]) + since)[1]["events"]
            self.assertEqual(len(tail), 1)
            ids = [e["id"] for e in page + tail]
            self.assertEqual(ids, sorted(set(ids)))
            self.assertEqual(self.read(self.host)[1]["events"], page[1:] + tail)

    def test_cinema_recovery_rejects_invalid_parameters(self):
        for query in ("since_ms=-1", "since_ms=0", "since_ms=abc", "since_ms=1.2",
                      "since_ms=10000000000000000", "since_ms=1&since_ms=2",
                      "after=-1", "after=1&after=2"):
            with self.subTest(query=query):
                self.assertEqual(self.read(self.host, "?" + query)[0], 404)

    def test_cinema_availability_and_room_cooldown(self):
        first = {"kind":"firebird", "nonce":"firebird_test_0001"}
        second = {"kind":"firebird", "nonce":"firebird_test_0002"}
        with patch.object(live_gifts, "has_firebird", return_value=False):
            self.assertEqual(self.fan.post_json(self.path, first)[0], 400)
        with patch.object(live_gifts, "has_firebird", return_value=True), patch.object(live_gifts, "_clock") as now:
            now.return_value=1700000000000
            self.assertEqual(self.fan.post_json(self.path, first)[0], 201)
            self.assertEqual(self.fan.post_json(self.path, first)[0], 200)
            self.assertEqual(self.audience.post_json(self.path, second)[0], 429)
            now.return_value+=30000
            self.assertEqual(self.audience.post_json(self.path, second)[0], 201)
            self.assertEqual(self.read(self.fan,"?hall=1")[1]["total"],0)

    def test_private_firebird_and_entry(self):
        from pathlib import Path
        import os
        path = self.path.replace('/gifts','/firebird')
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, ORYSA_PRIVATE_GIFTS=d, ORYSA_GIFT_WEBM="0"):
            Path(d,live_gifts.FIREBIRD_KEY).write_bytes(b'abcdef')
            self.assertEqual(self.anon.request("GET",path)[0],404)
            self.assertEqual(self.fan.request("GET","/static/firebird-v2.mp4")[0],404)
            code,headers,body=self.fan.request("GET",path,headers={"Range":"bytes=1-3"})
            self.assertEqual((code,body),(206,"bcd"))
            self.assertIn("private, no-store",headers["cache-control"])
            with self.conn:
                self.conn.execute("UPDATE users SET is_private=0")
                self.conn.execute("INSERT INTO coin_transactions(user_id,amount,reason,created_at) SELECT id,-50000,'gift',CURRENT_TIMESTAMP FROM users WHERE username='anastasia'")
            for _ in range(2):
                self.assertEqual(self.fan.post_json(self.path,{"kind":"enter","level":50})[0],200)
            rows=self.read(self.host)[1]["entrances"]
            self.assertEqual([r["level"] for r in rows],[26])
            with self.conn:
                self.conn.execute("UPDATE users SET is_private=1 WHERE username='anastasia'")
            self.assertFalse(self.read(self.host)[1]["entrances"])
            with self.conn:
                self.conn.execute("UPDATE live_sessions SET ended_at=CURRENT_TIMESTAMP")
            self.assertEqual(self.fan.request("GET",path)[0],404)

    def test_cinema_level_uses_gift_spend_and_respects_private_names(self):
        import os
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, ORYSA_PRIVATE_GIFTS=d, ORYSA_GIFT_WEBM="0"):
            Path(d, "orysa-whale.mp4").write_bytes(b"test")
            with self.conn:
                self.conn.execute("UPDATE users SET is_private=0")
                self.conn.execute("INSERT INTO coin_transactions(user_id,amount,reason,created_at) SELECT id,-320000,'gift',CURRENT_TIMESTAMP FROM users WHERE username='anastasia'")
            status, _, receipt = self.fan.post_json(self.path, dict(self.data,kind="whale",level=50))
            self.assertEqual(status, 201)
            self.assertEqual(json.loads(receipt)["level"], 35)
            event = self.read(self.audience)[1]["events"][0]
            self.assertEqual(event["level"],35)
            self.assertNotIn("spent",event)
            with self.conn:
                self.conn.execute("UPDATE users SET is_private=1 WHERE username='anastasia'")
            event = self.read(self.audience)[1]["events"][0]
            self.assertEqual(event["name"],"")
            self.assertNotIn("level",event)

    def test_cinema_catalog_and_access(self):
        from pathlib import Path
        import os
        url = self.path.replace("/gifts", "/firebird?film=")
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, ORYSA_PRIVATE_GIFTS=d, ORYSA_GIFT_WEBM="0"):
            self.assertEqual(self.read(self.fan)[1]["films"], [])
            for kind in live_gifts.PRIVATE_STORIES:
                self.assertEqual(self.fan.post_json(self.path, dict(self.data,kind=kind))[0],400)
            for kind in live_gifts.FILMS:
                self.assertIn(live_gifts.FILMS[kind],live_gifts.PRIVATE_FILES)
                self.assertIn(Path(live_gifts.FILMS[kind]).with_suffix(".webm").name,live_gifts.PRIVATE_FILES)
                Path(d, live_gifts.FILMS[kind]).write_bytes(kind.encode())
                self.assertEqual(self.anon.request("GET",url+kind)[0],404)
                code,_,body = self.fan.request("GET",url+kind,headers={"Range":"bytes=0-2"})
                self.assertEqual((code,body),(206,kind[:3]))
            for kind in ("wolf&film=dragon","other","../wolf"):
                self.assertEqual(self.fan.request("GET",url+kind)[0],404)
            self.assertEqual(self.read(self.fan)[1]["films"], ["wolf","lion","whale","panther","dragon","stag","irbis","orca"])
            self.assertEqual(self.fan.post_json(self.path,dict(self.data,kind="wolf"))[0],201)
            self.assertEqual(self.audience.post_json(self.path,dict(self.data,kind="firebird"))[0],429)
            for kind in ("dragon","whale","lion","panther","orca","stag","irbis"):
                self.assertEqual(self.audience.post_json(self.path,dict(self.data,kind=kind))[0],429)

    def test_bucket_firebird_range(self):
        import io, os
        path = self.path.replace('/gifts','/firebird')
        with (patch.dict(os.environ, ORYSA_PRIVATE_GIFTS="", ORYSA_S3_BUCKET="test-media"),
              patch.object(live_gifts, "_film_cache", (None, 0, {})),
              patch.object(live_gifts.media_bucket, "client") as make_client):
            client = make_client.return_value
            client.list_objects_v2.return_value = {"Contents": [
                {"Key": live_gifts.FIREBIRD_KEY, "Size": 6}]}
            client.get_object.return_value = {"ContentLength": 3, "ContentRange": "bytes 1-3/6",
                                             "Body": io.BytesIO(b"bcd")}
            self.assertEqual(self.anon.request("GET",path)[0],404)
            client.list_objects_v2.assert_not_called()
            code, headers, body = self.fan.request("GET",path,headers={"Range":"bytes=1-3"})
            self.assertEqual((code,body),(206,"bcd"))
            self.assertIn("private, no-store",headers["cache-control"])
            client.get_object.assert_called_once_with(Bucket="test-media",Key=live_gifts.FIREBIRD_KEY,Range="bytes=1-3")

    def test_private_bucket_catalog(self):
        import io, os
        path = self.path.replace('/gifts', '/firebird?film=')
        with (patch.dict(os.environ, ORYSA_PRIVATE_GIFTS="", ORYSA_S3_BUCKET="private"),
              patch.object(live_gifts, "_film_cache", (None, 0, {})),
              patch.object(live_gifts.media_bucket, "client") as make_client):
            client = make_client.return_value
            objects = [{"Key": key, "Size": 6} for key in live_gifts.FILMS.values()]
            objects.append({"Key":"orysa-extra.mp4", "Size":6})
            client.list_objects_v2.return_value = {"Contents":objects}
            self.assertEqual(len(live_gifts.FILMS), 9)
            for kind, key in live_gifts.FILMS.items():
                self.assertEqual(self.anon.request("GET",path + kind)[0],404)
                client.get_object.return_value = {"ContentLength":3, "ContentRange":"bytes 1-3/6",
                                                  "Body":io.BytesIO(b"bcd")}
                code, headers, body = self.fan.request("GET",path + kind,headers={"Range":"bytes=1-3"})
                self.assertEqual((code, body), (206, "bcd"))
                self.assertIn("private, no-store", headers["cache-control"])
                client.get_object.assert_called_with(Bucket="private", Key=key, Range="bytes=1-3")
            for bad in ("extra", "wolf&film=lion", "../secret"):
                self.assertEqual(self.fan.request("GET", path + bad)[0],404)
            self.assertEqual(client.get_object.call_count, 9)
            client.list_objects_v2.assert_called_once()
            objects[0]["Size"] = 0
            objects[1]["Size"] = 25_000_001
            self.assertEqual(len(live_gifts._bucket_films("another")), 7)
            client.list_objects_v2.side_effect = OSError()
            self.assertFalse(live_gifts._bucket_films("offline"))

    def test_spending_levels(self):
        self.assertEqual(len(live_gifts.LEVELS), 50)
        for i, threshold in enumerate(live_gifts.LEVELS):
            self.assertEqual(live_gifts.gifter_level(threshold-1), i)
            self.assertEqual(live_gifts.gifter_level(threshold), i+1)
        self.assertEqual(live_gifts.gifter_level(999999999), 50)
        def spent(client):
            return self.read(client, "?hall=1")[1]["total"]
        url = "/users/singer/gift"
        payload = {"gift_key":"star", "idem":"identical_paid_request"}
        self.assertEqual(self.fan.post_json(url, payload)[0], 400)
        self.assertEqual(self.fan.post_json(self.path, self.data)[0], 201)
        with self.conn:
            self.conn.execute("UPDATE users SET is_private=0")
            for name in ("anastasia", "seagull"):
                uid = self.conn.execute("SELECT id FROM users WHERE username=?", (name,)).fetchone()[0]
                social_app.earn_coins(self.conn, uid, "season")
        self.assertEqual(spent(self.fan), 0)
        self.assertEqual(self.fan.post_json(url, payload)[0], 201)
        self.assertEqual(self.fan.post_json(url, payload)[0], 200)
        for _ in range(5):
            self.assertEqual(self.audience.post_json(url, {"gift_key":"rose"})[0], 201)
        self.assertEqual(spent(self.fan), 50)
        self.assertEqual(spent(self.audience), 50)
        self.assertEqual(spent(self.host), 0)
        self.assertEqual(self.audience.post_json(url, {"gift_key":"rose"})[0], 201)
        rows = self.read(self.host, "?hall=1")[1]["hall"]["spent"]
        self.assertEqual([r["level"] for r in rows], [5, 4])
        self.assertNotIn("spent", rows[0])

    def test_free_rooms_do_not_charge_or_notify(self):
        self.assertEqual(self.read(self.anon)[0], 401)
        self.assertEqual(self.fan.post_json(self.path, self.data, csrf=False)[0], 403)
        self.assertEqual(self.host.post_json(self.path, self.data)[0], 404)
        self.assertEqual(self.fan.post_json(self.path, dict(self.data, kind="premium"))[0], 400)
        tables = ("wallets", "live_chat", "animated_gifts", "notifications")
        def counts():
            return [[tuple(row) for row in self.conn.execute("SELECT * FROM " + table)] for table in tables]
        before = counts()
        with patch.object(live_gifts, "_clock", return_value=1700000000000):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: self.fan.post_json(self.path, self.data), [0, 1]))
            self.assertEqual(sorted(result[0] for result in results), [200, 201])
            self.assertEqual(self.fan.post_json(self.path, dict(self.data, kind="heart"))[0], 409)
            code, headers, _ = self.fan.post_json(self.path, dict(self.data, nonce="second_request"))
            self.assertEqual(code, 429)
            self.assertIn("retry-after", headers)
            received = self.read(self.host)[1]["events"]
            self.assertEqual(received, self.read(self.audience)[1]["events"])
            self.assertEqual(len(received), 1)
            self.assertEqual(received[0]["kind"], "wave")
            self.assertEqual(received[0]["name"], "anastasia")
            self.assertTrue(self.read(self.fan)[1]["events"][0]["mine"])
            self.assertEqual(self.read(self.host, "?after=" + str(received[0]["id"]))[1]["events"], [])
        with patch.object(live_gifts, "_clock", return_value=1700000020000):
            self.assertEqual(self.read(self.host)[1]["events"], [])
        self.assertEqual(counts(), before)

    def test_room_audience_and_block_changes(self):
        self.host.post_json("/settings/privacy", {"is_private":"1"})
        self.assertEqual(self.fan.post_json(self.path, self.data)[0], 404)
        self.assertEqual(self.read(self.fan)[0], 404)
        self.host.post_json("/settings/privacy", {"is_private":"0"})
        self.fan.post_json("/settings/privacy", {"is_private":"1"})
        self.assertEqual(self.fan.post_json(self.path, self.data)[0], 201)
        self.assertEqual(self.read(self.audience)[1]["events"][0]["name"], "")
        self.audience.post_json("/users/anastasia/block")
        self.assertEqual(self.read(self.audience)[1]["events"], [])
        self.host.post_json("/users/anastasia/block")
        self.assertEqual(self.read(self.host)[1]["events"], [])
        self.assertEqual(self.fan.post_json(self.path, self.data)[0], 404)
        self.assertEqual(self.read(self.fan)[0], 404)
        self.host.post_json("/live/stop")
        self.assertEqual(self.read(self.host)[0], 404)
        self.assertEqual(self.audience.post_json(self.path, self.data)[0], 404)

    def test_moderated_or_underage_accounts_cannot_send(self):
        with self.conn:
            self.conn.execute("UPDATE users SET restricted_until='2099-01-01' WHERE username='anastasia'")
            self.conn.execute("UPDATE users SET age_band='16-17' WHERE username='seagull'")
        self.assertEqual(self.fan.post_json(self.path, self.data)[0], 403)
        self.assertEqual(self.audience.post_json(self.path, self.data)[0], 404)
        self.assertEqual(self.read(self.audience)[0], 404)
        self.assertEqual(self.read(self.host)[1]["events"], [])

    def test_burst_limit_resets_only_after_the_window(self):
        for i in range(9):
            with patch.object(live_gifts, "_clock", return_value=1700000000000 + 4200*i):
                response = self.fan.post_json(self.path, dict(self.data, nonce="gift_number_" + str(i)))
                self.assertEqual(response[0], 201 if i < 8 else 429)
        with patch.object(live_gifts, "_clock", return_value=1700000061000):
            self.assertEqual(self.fan.post_json(self.path, self.data)[0], 201)
