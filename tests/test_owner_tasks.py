"""Задачі власника: зміна ніка, ШІ-помічник, мобільні формати."""
import http.client
import json
import os
import re
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class OwnerTasksServer(unittest.TestCase):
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

    def _client(self, username, dob="1990-01-01"):
        cookies = {}

        def req(method, path, data=None, payload=None, headers=None):
            hdrs = dict(headers or {})
            body = None
            if payload is not None:
                body = json.dumps(payload)
                hdrs["Content-Type"] = "application/json"
                hdrs["Accept"] = "application/json"
            elif data is not None:
                body = urllib.parse.urlencode(data)
                hdrs["Content-Type"] = "application/x-www-form-urlencoded"
            if cookies:
                hdrs["Cookie"] = "; ".join(
                    f"{k}={v}" for k, v in cookies.items())
            conn = http.client.HTTPConnection(
                "127.0.0.1", self.port, timeout=10)
            conn.request(method, path, body=body, headers=hdrs)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
            for k, v in resp.getheaders():
                if k.lower() == "set-cookie" and "=" in v.split(";", 1)[0]:
                    n, val = v.split(";", 1)[0].split("=", 1)
                    if val:
                        cookies[n.strip()] = val.strip()
            conn.close()
            return resp.status, raw

        status, body = req("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "test-password-123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        _, home = req("GET", "/")
        csrf = re.search(
            r'name="csrf-token" content="([^"]+)"', home).group(1)

        def post(path, payload):
            return req("POST", path, payload=payload,
                       headers={"X-CSRF-Token": csrf})

        return req, post


class UsernameChangeTest(OwnerTasksServer):
    def test_change_username_flow(self):
        req, post = self._client("nick_old")
        self._client("nick_taken")
        status, body = post("/settings/username",
                            {"username": "nick_taken"})
        self.assertEqual(status, 400, body)
        status, body = post("/settings/username", {"username": "admin"})
        self.assertEqual(status, 400, body)
        status, body = post("/settings/username", {"username": "nick_new"})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["username"], "nick_new")
        status, _ = req("GET", "/profile/nick_new")
        self.assertEqual(status, 200)
        status, _ = req("GET", "/profile/nick_old")
        self.assertEqual(status, 404)
        # Кулдаун: друга зміна поспіль заборонена.
        status, body = post("/settings/username",
                            {"username": "nick_third"})
        self.assertEqual(status, 400, body)
        # Старий нік звільнено: його може зайняти інша людина.
        self._client("nick_old")

    def test_settings_page_has_username_form(self):
        req, _post = self._client("form_user")
        status, body = req("GET", "/settings")
        self.assertEqual(status, 200)
        self.assertIn('action="/settings/username"', body)


class AssistantTest(OwnerTasksServer):
    def test_assistant_seeded_and_labeled(self):
        with social_app.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT is_ai, is_assistant, ai_disclosure FROM users"
                " WHERE username = ?",
                (social_app.ASSISTANT_USERNAME,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["is_ai"], 1)
        self.assertEqual(row["is_assistant"], 1)
        self.assertTrue(row["ai_disclosure"])

    def test_assistant_answers_in_dm(self):
        _req, post = self._client("asker_adult")
        status, body = post(
            f"/messages/{social_app.ASSISTANT_USERNAME}",
            {"body": "Як змінити нік?"})
        self.assertEqual(status, 201, body)
        self.assertIn("Налаштування", json.loads(body)["reply"])
        with social_app.connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM messages m JOIN users u "
                "ON u.id IN (m.sender_id, m.recipient_id) "
                "WHERE u.username = 'asker_adult'").fetchone()["c"]
        self.assertEqual(count, 2)  # питання + відповідь

    def test_assistant_minor_gets_reference_only(self):
        _req, post = self._client("asker_teen", dob="2011-06-01")
        status, body = post(
            f"/messages/{social_app.ASSISTANT_USERNAME}",
            {"body": "розкажи про себе, давай дружити"})
        self.assertEqual(status, 201, body)
        reply = json.loads(body)["reply"]
        self.assertIn("лише на питання про застосунок", reply)
        # Довідкова тема доступна й неповнолітньому.
        status, body = post(
            f"/messages/{social_app.ASSISTANT_USERNAME}",
            {"body": "як поскаржитися на допис?"})
        self.assertEqual(status, 201, body)
        self.assertIn("Скарга", json.loads(body)["reply"])

    def test_regular_ai_still_cannot_dm(self):
        with social_app.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO users (username, display_name, password_hash,"
                " age_band, is_ai, ai_disclosure, created_at) VALUES"
                " ('fake_ai', 'Fake', 'x', '18+', 1, 'ШІ',"
                " '2026-01-01T00:00:00+00:00')")
            conn.commit()
        _req, post = self._client("asker_two")
        status, _body = post("/messages/fake_ai", {"body": "привіт"})
        self.assertEqual(status, 403)

    def test_assistant_appears_after_first_message_without_auto_pin(self):
        req, post = self._client("list_user")
        path = f"/messages/{social_app.ASSISTANT_USERNAME}"
        status, body = req("GET", "/messages")
        self.assertEqual(status, 200)
        self.assertNotIn(f'href="{path}"', body)
        status, body = req("GET", path)
        self.assertEqual(status, 200)
        self.assertIn("не реальна людина", body)
        self.assertIn("assistant-chips", body)
        self.assertEqual(post(path, {"body": "Як змінити нік?"})[0], 201)
        status, body = req("GET", "/messages")
        self.assertEqual(status, 200)
        self.assertEqual(body.count(f'href="{path}"'), 1)
        self.assertRegex(body, rf'<a\b[^>]*href="{re.escape(path)}"[^>]*data-pinned="0"')


class SimplificationTest(OwnerTasksServer):
    def test_profile_has_three_world_tabs_and_compact_more(self):
        req, _post = self._client("simple_user")
        status, body = req("GET", "/profile/simple_user")
        self.assertEqual(status, 200)
        tabs = re.search(r'<nav class="world-tabs".*?</nav>', body, re.S)
        self.assertIsNotNone(tabs)
        self.assertEqual(tabs.group(0).count('class="chip'), 3)
        self.assertNotIn('#world-looks', tabs.group(0))
        self.assertNotIn('#world-items', tabs.group(0))
        more = re.search(r'<nav class="more-grid".*?</nav>', body, re.S)
        self.assertIsNotNone(more)
        self.assertCountEqual(re.findall(r'<a\b[^>]*\bhref="([^"]+)"', more.group(0)), [
            "#wardrobe", "/studio", "/play", "/model", "/settings",
            "/settings#privacy", "/saved", "/missions", "/wallet"])
        # Редагування профілю сховане в компактні деталі.
        self.assertIn('<details class="card more-details">', body)


class MobileFormatsTest(unittest.TestCase):
    def test_mobile_breakpoints_present(self):
        for marker in ("@media (max-width:380px)",
                       "@media (min-width:600px) and (max-width:1100px)",
                       "max-height:500px",
                       ".assistant-chips"):
            self.assertIn(marker, CSS)
        self.assertIn("viewport-fit=cover", APP)
        self.assertIn("env(safe-area-inset-bottom)", CSS)


if __name__ == "__main__":
    unittest.main()
