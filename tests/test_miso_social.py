"""Social Miso (Stage 5): guests, pet friendship, profile card, network joy.

The owner picks who may visit (nobody / mutual-follow friends / everyone)
and whether guests may feed. A guest can only pet or offer a treat, once
a day, with a soft positive-only effect — no harm is possible. Visits land
in the owner's life journal with the guest's name; five shared visit
actions make the two pets friends. New followers and gifts become at
most one warm journal summary per day each.
"""
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as social_app

DAY = 86400


class MisoSocialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmp.name) / "social.db")
        social_app.init_db(self.db_path)
        self.conn = social_app.connect(self.db_path)
        self.owner = self._user("owner_pet", "Власник")
        self.guest = self._user("guest_olya", "Оля")
        self.stranger = self._user("stranger_pet", "Чужий")
        self.stamp = 1_900_000_000
        self.day = datetime.fromtimestamp(
            self.stamp, timezone.utc).strftime("%Y-%m-%d")
        self._seed_pet(self.owner["id"])

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    # -- helpers ---------------------------------------------------------
    def _user(self, username, name, age_band="18+", is_ai=0):
        cur = self.conn.execute(
            "INSERT INTO users(username, display_name, password_hash,"
            " age_band, is_ai, created_at) VALUES(?,?, 'x', ?, ?,"
            " '2031-01-01T00:00:00+00:00')",
            (username, name, age_band, is_ai))
        self.conn.commit()
        return self.conn.execute(
            "SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()

    def _seed_pet(self, uid, food=65, energy=75, mood=70, clean=80,
                  health=90, love=70, sleep_until=0):
        self.conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,health,love,"
            "wins,revision,updated_at,sleep_until) VALUES(?,?,?,?,?,?,?,0,0,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET food=excluded.food,"
            "energy=excluded.energy,mood=excluded.mood,clean=excluded.clean,"
            "health=excluded.health,love=excluded.love,"
            "updated_at=excluded.updated_at,sleep_until=excluded.sleep_until",
            (uid, food, energy, mood, clean, health, love,
             self.stamp, sleep_until))
        self.conn.commit()

    def _follow(self, follower_id, following_id, created_at=None):
        self.conn.execute(
            "INSERT OR IGNORE INTO follows(follower_id, following_id, created_at)"
            " VALUES(?,?,?)", (follower_id, following_id,
                              created_at or "2031-01-01T00:00:00+00:00"))
        self.conn.commit()

    def _befriend(self):
        self._follow(self.owner["id"], self.guest["id"])
        self._follow(self.guest["id"], self.owner["id"])

    def _set_access(self, access, feed_ok=1):
        self.conn.execute(
            "INSERT INTO world_miso_social(user_id,access,feed_ok) VALUES(?,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET access=excluded.access,"
            " feed_ok=excluded.feed_ok", (self.owner["id"], access, feed_ok))
        self.conn.commit()

    def _guest_state(self, guest=None, owner=None):
        return social_app.miso_guest_state(
            self.conn, owner or self.owner, guest or self.guest,
            self.stamp, self.day)

    def _guest_care(self, action, guest=None, owner=None, stamp=None, day=None):
        return social_app.miso_guest_care(
            self.conn, owner or self.owner, guest or self.guest, action,
            self.stamp if stamp is None else stamp, day or self.day)

    def _journal(self, uid):
        return social_app.miso_journal_list(self.conn, uid, limit=50)

    # -- settings --------------------------------------------------------
    def test_default_settings_are_friends_with_feeding(self):
        settings = social_app.miso_social_settings(self.conn, self.owner["id"])
        self.assertEqual(settings, dict(access="friends", feed_ok=True))

    def test_owner_changes_settings_via_daily_actions(self):
        result = social_app.apply_daily(
            self.conn, self.owner["id"],
            {"action": "pet_access", "value": "all", "day": self._today()})
        self.assertTrue(result["ok"])
        self.assertEqual(result["pet"]["social"]["access"], "all")
        result = social_app.apply_daily(
            self.conn, self.owner["id"],
            {"action": "pet_feed", "value": 0, "day": self._today()})
        self.assertEqual(result["pet"]["social"]["feed_ok"], False)
        # Invalid values are rejected outright (apply_daily -> None).
        self.assertIsNone(social_app.apply_daily(
            self.conn, self.owner["id"],
            {"action": "pet_access", "value": "enemies", "day": self._today()}))
        self.assertIsNone(social_app.apply_daily(
            self.conn, self.owner["id"],
            {"action": "pet_feed", "value": 2, "day": self._today()}))

    def _today(self):
        return social_app.now_iso()[:10]

    # -- access ----------------------------------------------------------
    def test_friends_access_needs_mutual_follow(self):
        self.assertFalse(self._guest_state()["allowed"])
        self._follow(self.guest["id"], self.owner["id"])  # one-way is not enough
        state = self._guest_state()
        self.assertFalse(state["allowed"])
        self.assertEqual(state["reason"], "friends")
        self._follow(self.owner["id"], self.guest["id"])
        self.assertTrue(self._guest_state()["allowed"])

    def test_none_access_blocks_even_friends(self):
        self._befriend()
        self._set_access("none")
        state = self._guest_state()
        self.assertFalse(state["allowed"])
        self.assertEqual(state["reason"], "none")

    def test_all_access_allows_strangers_but_not_blocked_or_minors(self):
        self._set_access("all")
        self.assertTrue(self._guest_state(guest=self.stranger)["allowed"])
        minor = self._user("minor_guest", "Малий", age_band="16-17")
        self.assertFalse(self._guest_state(guest=minor)["allowed"])
        self.conn.execute(
            "INSERT INTO blocks(blocker_id, blocked_id, created_at)"
            " VALUES(?,?,?)", (self.owner["id"], self.stranger["id"],
                               "2031-01-01T00:00:00+00:00"))
        self.conn.commit()
        state = self._guest_state(guest=self.stranger)
        self.assertFalse(state["allowed"])
        self.assertEqual(state["reason"], "blocked")

    # -- guest state privacy ----------------------------------------------
    def test_guest_state_hides_exact_needs(self):
        self._befriend()
        state = self._guest_state()
        for key in ("food", "energy", "mood", "clean", "health", "love"):
            self.assertNotIn(key, state)
        self.assertIn(state["mood_word"]["ua"],
                      ("Чудовий", "Добрий", "Спокійний", "Тихий"))
        self.assertEqual(state["stage"]["kind"], "baby")
        self.assertTrue(state["can_act"])

    # -- guest care --------------------------------------------------------
    def test_guest_pet_soft_effect_and_journal_with_name(self):
        self._befriend()
        result = self._guest_care("pet")
        self.assertTrue(result["ok"])
        pet = social_app.miso_state(self.conn, self.owner["id"], self.stamp)
        self.assertEqual(pet["love"], 73)
        self.assertEqual(pet["mood"], 74)
        entries = [e for e in self._journal(self.owner["id"])
                   if e["kind"] == "guest_pet"]
        self.assertEqual(len(entries), 1)
        self.assertIn("Оля", entries[0]["ua"])
        self.assertEqual(entries[0]["source"], "guest")

    def test_guest_daily_limit_is_one_action(self):
        self._befriend()
        self.assertTrue(self._guest_care("pet")["ok"])
        second = self._guest_care("feed")
        self.assertFalse(second["ok"])
        self.assertTrue(second["replay"])
        pet = social_app.miso_state(self.conn, self.owner["id"], self.stamp)
        self.assertEqual(pet["food"], 65)  # the feed never happened
        # Tomorrow the same guest may visit again.
        tomorrow = datetime.fromtimestamp(
            self.stamp + DAY, timezone.utc).strftime("%Y-%m-%d")
        self.assertTrue(self._guest_care(
            "feed", stamp=self.stamp + DAY, day=tomorrow)["ok"])

    def test_guest_feed_respects_owner_toggle(self):
        self._befriend()
        self._set_access("friends", feed_ok=0)
        result = self._guest_care("feed")
        self.assertFalse(result["ok"])
        self.assertTrue(result["denied"])
        self.assertTrue(self._guest_care("pet")["ok"])

    def test_guest_feed_is_a_small_treat(self):
        self._befriend()
        self.assertTrue(self._guest_care("feed")["ok"])
        pet = social_app.miso_state(self.conn, self.owner["id"], self.stamp)
        self.assertEqual(pet["food"], 75)   # +10, not the owner's +40 meal
        self.assertEqual(pet["mood"], 75)
        kinds = [e["kind"] for e in self._journal(self.owner["id"])]
        self.assertIn("guest_feed", kinds)

    def test_guest_cannot_act_on_sleeping_pet_or_without_access(self):
        self._befriend()
        self._seed_pet(self.owner["id"], sleep_until=self.stamp + 600)
        result = self._guest_care("pet")
        self.assertFalse(result["ok"])
        self.assertTrue(result["replay"])
        self._seed_pet(self.owner["id"])
        result = self._guest_care("pet", guest=self.stranger)
        self.assertFalse(result["ok"])
        self.assertTrue(result["denied"])
        # A guest can never trigger owner-only care kinds.
        result = self._guest_care("heal")
        self.assertFalse(result["ok"])
        self.assertTrue(result["denied"])

    def test_guest_visit_does_not_touch_economy(self):
        self._befriend()
        before = social_app.daily_state(self.conn, self.owner["id"], self._today())
        self._guest_care("feed")
        after = social_app.daily_state(self.conn, self.owner["id"], self._today())
        self.assertEqual(before["balance"], after["balance"])
        self.assertEqual(before["days"], after["days"])

    # -- pet friendship ----------------------------------------------------
    def test_pets_become_friends_at_threshold(self):
        self._befriend()
        self._set_access("all")  # both directions visit freely
        for i in range(4):
            day = datetime.fromtimestamp(
                self.stamp + i * DAY, timezone.utc).strftime("%Y-%m-%d")
            self.assertTrue(self._guest_care(
                "pet", stamp=self.stamp + i * DAY, day=day)["ok"])
        friendship = social_app.miso_pet_friendship(
            self.conn, self.owner["id"], self.guest["id"])
        self.assertEqual(friendship["visits"], 4)
        self.assertFalse(friendship["friends"])
        # The fifth shared visit, in the other direction, crosses it.
        self._seed_pet(self.guest["id"])
        day = datetime.fromtimestamp(
            self.stamp + 4 * DAY, timezone.utc).strftime("%Y-%m-%d")
        result = social_app.miso_guest_care(
            self.conn, self.guest, self.owner, "pet", self.stamp + 4 * DAY, day)
        self.assertTrue(result["ok"])
        self.assertTrue(result["friendship"]["friends"])
        for uid in (self.owner["id"], self.guest["id"]):
            kinds = [e["kind"] for e in self._journal(uid)]
            self.assertEqual(kinds.count("pet_friends"), 1)
        # A sixth visit does not repeat the celebration.
        day = datetime.fromtimestamp(
            self.stamp + 5 * DAY, timezone.utc).strftime("%Y-%m-%d")
        social_app.miso_guest_care(
            self.conn, self.guest, self.owner, "pet", self.stamp + 5 * DAY, day)
        kinds = [e["kind"] for e in self._journal(self.owner["id"])]
        self.assertEqual(kinds.count("pet_friends"), 1)
        # The owner's room lists the friend pet's owner.
        social = social_app.miso_owner_social(self.conn, self.owner["id"])
        self.assertEqual([f["username"] for f in social["friends"]],
                         ["guest_olya"])

    # -- profile card ------------------------------------------------------
    def test_pet_card_follows_owner_permissions(self):
        owner_row = self.owner
        self.assertFalse(social_app.miso_pet_card_visible(
            self.conn, owner_row, self.stranger))          # friends: stranger no
        self.assertTrue(social_app.miso_pet_card_visible(
            self.conn, owner_row, self.owner))             # owner always
        self._befriend()
        self.assertTrue(social_app.miso_pet_card_visible(
            self.conn, owner_row, self.guest))             # friends: mutual yes
        self._set_access("all")
        self.assertTrue(social_app.miso_pet_card_visible(
            self.conn, owner_row, self.stranger))
        self.assertTrue(social_app.miso_pet_card_visible(
            self.conn, owner_row, None))                   # all: even logged out
        self._set_access("none")
        self.assertFalse(social_app.miso_pet_card_visible(
            self.conn, owner_row, self.guest))
        self.assertFalse(social_app.miso_pet_card_visible(
            self.conn, owner_row, self.owner))

    # -- network reactions ---------------------------------------------------
    def test_new_followers_become_one_warm_entry_per_day(self):
        today_iso = datetime.fromtimestamp(
            self.stamp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
        self._follow(self.guest["id"], self.owner["id"], created_at=today_iso)
        self._follow(self.stranger["id"], self.owner["id"], created_at=today_iso)
        social_app.miso_social_reactions(self.conn, self.owner["id"], self.stamp)
        social_app.miso_social_reactions(self.conn, self.owner["id"], self.stamp)
        kinds = [e["kind"] for e in self._journal(self.owner["id"])]
        self.assertEqual(kinds.count("social_followers"), 1)
        self.assertNotIn("social_gift", kinds)

    def test_gift_becomes_one_warm_entry_per_day(self):
        today_iso = datetime.fromtimestamp(
            self.stamp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
        self.conn.execute(
            "INSERT INTO animated_gifts(sender_id, recipient_id, gift_key,"
            " message, created_at) VALUES(?,?, 'rose', '', ?)",
            (self.guest["id"], self.owner["id"], today_iso))
        self.conn.commit()
        social_app.miso_social_reactions(self.conn, self.owner["id"], self.stamp)
        social_app.miso_social_reactions(self.conn, self.owner["id"], self.stamp)
        kinds = [e["kind"] for e in self._journal(self.owner["id"])]
        self.assertEqual(kinds.count("social_gift"), 1)

    def test_quiet_day_adds_no_social_entries(self):
        social_app.miso_social_reactions(self.conn, self.owner["id"], self.stamp)
        kinds = [e["kind"] for e in self._journal(self.owner["id"])]
        self.assertNotIn("social_followers", kinds)
        self.assertNotIn("social_gift", kinds)

    def test_daily_state_carries_owner_social_block(self):
        self._befriend()
        self._guest_care("pet")
        state = social_app.daily_state(self.conn, self.owner["id"], self._today())
        social = state["pet"]["social"]
        self.assertEqual(social["access"], "friends")
        self.assertEqual(social["visitors"][0]["username"], "guest_olya")
        self.assertEqual(social["visitors"][0]["action"], "pet")


class MisoSocialHttpTests(unittest.TestCase):
    """HTTP-рівень: сторінка візиту, дія гостя й картка в профілі."""

    @classmethod
    def setUpClass(cls):
        import http.client
        import json
        import re
        import threading
        cls._http = http.client
        cls._json = json
        cls._re = re
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "http.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def _client(self):
        test = self

        class Client:
            def __init__(self):
                self.cookies = {}

            def request(self, method, path, data=None, json_body=None):
                import urllib.parse
                body, headers = None, {}
                if json_body is not None:
                    body = test._json.dumps(json_body)
                    headers["Content-Type"] = "application/json"
                    headers["Accept"] = "application/json"
                elif data is not None:
                    body = urllib.parse.urlencode(data)
                    headers["Content-Type"] = "application/x-www-form-urlencoded"
                if self.cookies:
                    headers["Cookie"] = "; ".join(
                        f"{k}={v}" for k, v in self.cookies.items())
                conn = test._http.HTTPConnection("127.0.0.1", test.port, timeout=10)
                conn.request(method, path, body=body, headers=headers)
                response = conn.getresponse()
                raw = response.read().decode("utf-8", errors="replace")
                for key, value in response.getheaders():
                    if key.lower() == "set-cookie":
                        pair = value.split(";", 1)[0]
                        if "=" in pair:
                            name, val = pair.split("=", 1)
                            if val:
                                self.cookies[name.strip()] = val.strip()
                conn.close()
                return response.status, raw

            def csrf(self):
                status, body = self.request("GET", "/")
                assert status == 200, body
                return test._re.search(
                    r'name="csrf-token" content="([^"]+)"', body).group(1)

            def post_json(self, path, payload):
                body = test._json.dumps(payload)
                headers = {"Content-Type": "application/json",
                           "Accept": "application/json",
                           "X-CSRF-Token": self.csrf(),
                           "X-Requested-With": "fetch"}
                if self.cookies:
                    headers["Cookie"] = "; ".join(
                        f"{k}={v}" for k, v in self.cookies.items())
                conn = test._http.HTTPConnection("127.0.0.1", test.port, timeout=10)
                conn.request("POST", path, body=body, headers=headers)
                response = conn.getresponse()
                raw = response.read().decode("utf-8", errors="replace")
                conn.close()
                return response.status, test._json.loads(raw or "{}")

        return Client()

    def _register(self, username, name):
        client = self._client()
        status, _ = client.request(
            "POST", "/register",
            data={"username": username, "display_name": name,
                  "password": "test-password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303)
        return client

    def test_visit_page_action_and_profile_card(self):
        owner = self._register("http_owner", "Господар")
        guest = self._register("http_guest", "Гостя")
        conn = social_app.connect(self.db_path)
        ids = {row["username"]: row["id"] for row in conn.execute(
            "SELECT id, username FROM users WHERE username IN"
            " ('http_owner','http_guest')")}
        stamp = int(datetime.now(timezone.utc).timestamp())
        conn.execute(
            "INSERT INTO world_miso(user_id,food,energy,mood,clean,health,love,"
            "wins,revision,updated_at,sleep_until)"
            " VALUES(?,65,75,70,80,90,70,0,0,?,0)", (ids["http_owner"], stamp))
        for a, b in (("http_owner", "http_guest"), ("http_guest", "http_owner")):
            conn.execute(
                "INSERT OR IGNORE INTO follows(follower_id,following_id,created_at)"
                " VALUES(?,?,?)", (ids[a], ids[b], "2031-01-01T00:00:00+00:00"))
        conn.commit()
        conn.close()

        # The visit page renders the simplified room with the pet action.
        status, body = guest.request("GET", "/world/visit/http_owner")
        self.assertEqual(status, 200, body[:400])
        self.assertIn("В гостях у Місо", body)
        self.assertIn('data-visit-action="pet"', body)

        # One guest action succeeds; the second hits the daily limit.
        status, data = guest.post_json(
            "/world/visit", {"owner": "http_owner", "action": "pet"})
        self.assertEqual(status, 200, data)
        self.assertTrue(data["visit"]["ok"])
        status, data = guest.post_json(
            "/world/visit", {"owner": "http_owner", "action": "feed"})
        self.assertTrue(data["visit"]["replay"])

        # The profile card shows for a friend and links to the visit page.
        status, body = guest.request("GET", "/profile/http_owner")
        self.assertEqual(status, 200)
        self.assertIn("miso-pet-card", body)
        self.assertIn("/world/visit/http_owner", body)

        # Anonymous visitors are sent to login, not into the room.
        anon = self._client()
        status, _ = anon.request("GET", "/world/visit/http_owner")
        self.assertIn(status, (301, 302, 303))


if __name__ == "__main__":
    unittest.main()
