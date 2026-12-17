"""QA-регресійні тести Orysa (помічник №1, 2026-12-14).

Головна сесія: покласти у tests/ поруч із test_app.py. Тести описують
БАЖАНУ поведінку; ті, що зараз падають, відтворюють баги з REPORT.md
(номери пунктів у docstring кожного тесту). Після фіксів усі мають бути
зеленими. Самодостатні: власний міні-клієнт і тимчасова БД.
"""

import http.client
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
# Якщо файл лежить не в tests/, а в orysa-helpers/qa/ — шлях до коду:
if not (Path(__file__).resolve().parent.parent / "app.py").exists():
    sys.path.insert(0, str(Path.home() / "workspace" / "social-network"))

import app as social_app  # noqa: E402
import i18n  # noqa: E402


class Client:
    def __init__(self, port):
        self.port = port
        self.cookies = {}

    def request(self, method, path, data=None, json_body=None, headers=None):
        body = None
        hdrs = dict(headers or {})
        if json_body is not None:
            body = json.dumps(json_body)
            hdrs.setdefault("Content-Type", "application/json")
            hdrs.setdefault("Accept", "application/json")
        elif data is not None:
            body = urllib.parse.urlencode(data)
            hdrs.setdefault("Content-Type", "application/x-www-form-urlencoded")
        if self.cookies:
            hdrs["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request(method, path, body=body, headers=hdrs)
        response = conn.getresponse()
        raw = response.read()
        response_headers = {}
        for key, value in response.getheaders():
            response_headers.setdefault(key.lower(), []).append(value)
            if key.lower() == "set-cookie":
                pair = value.split(";", 1)[0]
                if "=" in pair:
                    name, val = pair.split("=", 1)
                    if val:
                        self.cookies[name.strip()] = val.strip()
                    else:
                        self.cookies.pop(name.strip(), None)
        conn.close()
        return response.status, response_headers, raw.decode("utf-8", "replace")

    def csrf(self):
        status, _, body = self.request("GET", "/")
        assert status == 200, body
        match = re.search(r'name="csrf-token" content="([^"]+)"', body)
        assert match
        return match.group(1)

    def post_json(self, path, payload=None):
        headers = {}
        if "session" in self.cookies:
            headers["X-CSRF-Token"] = self.csrf()
        return self.request("POST", path, json_body=payload or {}, headers=headers)

    def clone(self):
        other = Client(self.port)
        other.cookies = dict(self.cookies)
        return other


class QaRegressionTest(unittest.TestCase):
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
        cls.counter = 0

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, prefix="user"):
        type(self).counter += 1
        username = f"{prefix}{self.counter}"
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "password123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client, username

    def uid(self, username):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)).fetchone()[0]

    def sql(self, query, params=()):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(query, params).fetchall()
            conn.commit()
            return rows

    # -- P0.2: блокування — межа доступу ------------------------------------

    def test_blocked_user_cannot_like_or_comment(self):
        alice, _ = self.register("alice")
        bob, bob_name = self.register("bob")
        _, _, body = alice.post_json("/posts", {"body": "hello"})
        post_id = json.loads(body)["id"]
        alice.post_json(f"/users/{bob_name}/block", {})
        # Невидимий допис = 404: блокування не підтверджує існування.
        status, _, _ = bob.post_json(f"/posts/{post_id}/like", {})
        self.assertEqual(status, 404)
        status, _, _ = bob.post_json(
            f"/posts/{post_id}/comments", {"body": "still here"})
        self.assertEqual(status, 404)

    def test_repost_embed_hides_blocked_original(self):
        alice, _ = self.register("alice")
        bob, bob_name = self.register("bob")
        carol, _ = self.register("carol")
        _, _, body = alice.post_json("/posts", {"body": "secret-original"})
        post_id = json.loads(body)["id"]
        alice.post_json(f"/users/{bob_name}/block", {})
        carol.post_json("/posts", {"body": "quote", "repost_of": post_id})
        _, _, feed = bob.request("GET", "/")
        self.assertNotIn("secret-original", feed)

    def test_embedded_video_respects_current_access(self):
        author, name = self.register("creator")
        sharer, handle = self.register("sharer")
        follower, _ = self.register("follower")
        other, _ = self.register("other")
        guest = Client(self.port)
        self.assertEqual(follower.post_json(f"/users/{name}/follow", {})[0], 200)
        _, _, body = author.post_json("/posts", {"body": "original-caption"})
        original = json.loads(body)["id"]
        filename = "7" * 32 + ".mp4"
        self.sql("UPDATE posts SET media_kind='video', image_name=?, edit_graph=? WHERE id=?",
                 (filename, json.dumps({"text_overlay": "original-overlay"}), original))
        status, _, body = sharer.post_json("/posts", {"body": "shared-post", "repost_of": original})
        self.assertEqual(status, 201)
        paths = (f"/profile/{handle}", "/search?q=shared-post")

        def check(client, allowed):
            for path in paths:
                status, _, html = client.request("GET", path)
                self.assertEqual(status, 200, path)
                self.assertIn("shared-post", html)
                for token in ("original-caption", "original-overlay", filename):
                    self.assertEqual(token in html, allowed, (path, token))

        check(guest, True)
        self.sql("UPDATE users SET is_private=1 WHERE username=?", (name,))
        check(guest, False)
        check(other, False)
        check(follower, True)
        self.sql("UPDATE posts SET held=1 WHERE id=?", (original,))
        check(follower, False)

    def test_search_hides_blocked_commenter(self):
        alice, _ = self.register("alice")
        bob, bob_name = self.register("bob")
        _, _, body = alice.post_json("/posts", {"body": "findme-post"})
        post_id = json.loads(body)["id"]
        bob.post_json(f"/posts/{post_id}/comments", {"body": "bobcomment"})
        alice.post_json(f"/users/{bob_name}/block", {})
        _, _, page = alice.request("GET", "/search?q=findme-post")
        self.assertNotIn("bobcomment", page)

    def test_live_signal_respects_block(self):
        alice, alice_name = self.register("alice")
        bob, bob_name = self.register("bob")
        alice.post_json(f"/users/{bob_name}/block", {})
        status, _, _ = bob.post_json(
            "/live/signal",
            {"kind": "offer", "to": alice_name, "payload": {"sdp": "x"}})
        self.assertIn(status, (403, 404))

    # -- P0.4: open redirect -------------------------------------------------

    def test_language_next_backslash_not_open_redirect(self):
        client = Client(self.port)
        status, headers, _ = client.request(
            "GET", "/language/en?next=" + urllib.parse.quote("/\\evil.example/x"))
        self.assertEqual(status, 303)
        location = headers["location"][0]
        self.assertNotIn("evil.example", location)
        self.assertFalse(location.startswith("/\\"))

    # -- P0.1: гонки ----------------------------------------------------------

    def test_crate_opened_once_under_concurrency(self):
        carol, carol_name = self.register("carol")
        uid = self.uid(carol_name)
        for _ in range(3):
            self.sql("DELETE FROM crates WHERE user_id = ?", (uid,))
            self.sql(
                "INSERT INTO crates (user_id, source, created_at)"
                " VALUES (?, 'test', ?)", (uid, social_app.now_iso()))
            before = self.sql(
                "SELECT COUNT(*) FROM inventory WHERE user_id = ?",
                (uid,))[0][0]
            results = []

            def open_crate():
                results.append(carol.clone().post_json("/crates/open", {})[0])

            threads = [threading.Thread(target=open_crate) for _ in range(8)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            after = self.sql(
                "SELECT COUNT(*) FROM inventory WHERE user_id = ?",
                (uid,))[0][0]
            self.assertEqual(results.count(200), 1, results)
            self.assertEqual(after - before, 1)

    def test_gift_item_not_duplicated_under_concurrency(self):
        carol, carol_name = self.register("carol")
        alice, alice_name = self.register("alice")
        bob, bob_name = self.register("bob")
        self.sql(
            "INSERT OR IGNORE INTO inventory"
            " (user_id, field, value, source, acquired_at)"
            " VALUES (?, 'top', 'hoodie', 'test', ?)",
            (self.uid(carol_name), social_app.now_iso()))
        results = []

        def gift(to):
            results.append(carol.clone().post_json(
                "/gifts",
                {"field": "top", "value": "hoodie", "username": to})[0])

        threads = [threading.Thread(target=gift, args=(name,))
                   for name in (alice_name, bob_name)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        owners = self.sql(
            "SELECT user_id FROM inventory WHERE field = 'top'"
            " AND value = 'hoodie' AND user_id IN (?, ?, ?)",
            (self.uid(carol_name), self.uid(alice_name), self.uid(bob_name)))
        self.assertEqual(results.count(200), 1, results)
        self.assertEqual(len(owners), 1)

    def test_reset_token_single_use_under_concurrency(self):
        carol, carol_name = self.register("carol")
        uid = self.uid(carol_name)
        self.sql(
            "UPDATE users SET email = ?, email_verified_at = ? WHERE id = ?",
            (f"{carol_name}@example.com", social_app.now_iso(), uid))
        with social_app.connect(self.db_path) as conn:
            token = social_app.issue_auth_token(
                conn, uid, "reset_password", f"{carol_name}@example.com")
            conn.commit()
        results = []

        def reset(i):
            results.append(Client(self.port).request(
                "POST", "/reset-password",
                data={"token": token, "password": f"newpassword{i}"},
                headers={"Accept": "application/json"})[0])

        threads = [threading.Thread(target=reset, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count(200), 1, results)

    # -- P1.5/6: фарм і пошук --------------------------------------------------

    def test_coin_farm_by_deleting_posts(self):
        dave, dave_name = self.register("dave")
        for i in range(6):
            _, _, body = dave.post_json("/posts", {"body": f"farm{i}"})
            dave.post_json(f"/posts/{json.loads(body)['id']}/delete", {})
        balance = self.sql(
            "SELECT COALESCE((SELECT balance FROM wallets WHERE user_id = ?), 0)",
            (self.uid(dave_name),))[0][0]
        self.assertLess(balance, 25,
                        "видалені дописи не мають давати повний денний кап")

    def test_search_wildcards_escaped(self):
        alice, alice_name = self.register("alice")
        alice.post_json("/posts", {"body": "ordinary text"})
        _, _, body = alice.request(
            "GET", "/api/users?q=" + urllib.parse.quote("_" + alice_name[1:]))
        self.assertNotIn(alice_name, body)

    # -- P1.9: турнір ------------------------------------------------------------

    def test_contest_vote_requires_membership(self):
        alice, _ = self.register("alice")
        bob, _ = self.register("bob")
        carol, _ = self.register("carol")
        type(self).counter += 1
        slug = f"club{self.counter}"
        alice.post_json("/groups", {"name": "Club", "slug": slug})
        alice.post_json(f"/groups/{slug}/events",
                        {"kind": "contest", "title": "T",
                         "starts_at": "2030-01-01T10:00"})
        event_id = self.sql(
            "SELECT id FROM group_events ORDER BY id DESC LIMIT 1")[0][0]
        alice.post_json(f"/events/{event_id}/enter", {})
        entry_id = self.sql(
            "SELECT id FROM contest_entries WHERE event_id = ?",
            (event_id,))[0][0]
        status, _, _ = carol.post_json(f"/contest-entries/{entry_id}/vote", {})
        self.assertEqual(status, 403)

    # -- P2: i18n ----------------------------------------------------------------

    def test_i18n_regional_codes_and_q0(self):
        self.assertTrue(i18n.is_supported("en-US"))
        self.assertNotEqual(i18n.negotiate("fr;q=0"), "fr")
        client = Client(self.port)
        status, _, _ = client.request("GET", "/language/en-US")
        self.assertEqual(status, 303)

    # -- P1.11: експорт ------------------------------------------------------------

    def test_export_is_complete(self):
        alice, _ = self.register("alice")
        alice.post_json("/posts", {"body": "hi"})
        # S3: експорт лише POST + пароль
        _, _, body = alice.post_json(
            "/settings/export", {"password": "password123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        payload = json.loads(body)
        for key in ("stories", "gifts", "animated_gifts", "wallet",
                    "coin_transactions", "bookmarks", "blocks"):
            self.assertIn(key, payload)


if __name__ == "__main__":
    unittest.main()
