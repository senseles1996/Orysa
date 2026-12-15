"""Онлайн-максимум: confirm-шит, подвійний submit, швидкий FTS, ідемпотентність."""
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
JS = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class OnlineMaxTest(unittest.TestCase):
    def test_confirm_is_sheet_not_system_dialog(self):
        self.assertIn("function confirmSheet", JS)
        self.assertIn('dlg.className = "confirm-sheet"', JS)
        self.assertIn(".confirm-sheet", CSS)
        # Системний confirm лишився тільки fallback без <dialog>.
        self.assertEqual(JS.count("confirm(form.dataset.confirm)"), 0)

    def test_double_submit_guard(self):
        self.assertIn("form.dataset.submitting", JS)
        self.assertIn('b.setAttribute("aria-busy", "true")', JS)

    def test_fts_fresh_first_not_rank_scan(self):
        self.assertIn('" ORDER BY rowid DESC LIMIT 50"', APP)
        self.assertNotIn("ORDER BY rank", APP)


class IdempotentGiftTest(unittest.TestCase):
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
        cls.server.shutdown(); cls.server.server_close(); cls.tmp.cleanup()

    def _client(self, username):
        cookies = {}
        def req(method, path, data=None, payload=None, headers=None):
            hdrs = dict(headers or {}); body = None
            if payload is not None:
                body = json.dumps(payload)
                hdrs["Content-Type"] = "application/json"
                hdrs["Accept"] = "application/json"
            elif data is not None:
                body = urllib.parse.urlencode(data)
                hdrs["Content-Type"] = "application/x-www-form-urlencoded"
            if cookies:
                hdrs["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            conn.request(method, path, body=body, headers=hdrs)
            resp = conn.getresponse(); raw = resp.read().decode("utf-8", "replace")
            for k, v in resp.getheaders():
                if k.lower() == "set-cookie" and "=" in v.split(";", 1)[0]:
                    n, val = v.split(";", 1)[0].split("=", 1)
                    if val: cookies[n.strip()] = val.strip()
            conn.close(); return resp.status, raw
        status, body = req("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "test-password-123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        _, home = req("GET", "/")
        csrf = re.search(r'name="csrf-token" content="([^"]+)"', home).group(1)
        return lambda path, payload: req(
            "POST", path, payload=payload, headers={"X-CSRF-Token": csrf})

    def test_gift_replay_no_double_charge(self):
        sender = self._client("idem_sender")
        self._client("idem_friend")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username="
                               "'idem_sender'").fetchone()[0]
            social_app.earn_coins(conn, uid, "season"); conn.commit()
        payload = {"gift_key": "star", "idem": "same-key-1"}
        status, body = sender("/users/idem_friend/gift", payload)
        self.assertEqual(status, 201, body)
        self.assertEqual(json.loads(body)["balance"], 50)
        status, body = sender("/users/idem_friend/gift", payload)
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body).get("replay"))
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(social_app.coin_balance(conn, uid), 50)
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) FROM animated_gifts").fetchone()[0], 1)

    def test_csam_report_holds_post_and_duplicate_escalates(self):
        author = self._client("mod_author")
        reporter = self._client("mod_reporter")
        status, body = author("/posts", {"body": "звичайний допис"})
        self.assertIn(status, (200, 201), body)
        with social_app.connect(self.db_path) as conn:
            post_id = conn.execute("SELECT id FROM posts WHERE body="
                                   "'звичайний допис'").fetchone()[0]
        status, _ = reporter("/report/post/%d" % post_id,
                             {"category": "spam", "reason": "спам"})
        self.assertEqual(status, 201)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(conn.execute(
                "SELECT held FROM posts WHERE id=?",
                (post_id,)).fetchone()[0], 0)
        # Той самий скаржник, тяжча категорія: ескалація + hold.
        status, body = reporter("/report/post/%d" % post_id,
                                {"category": "csam", "reason": "тривога"})
        self.assertEqual(status, 200, body)
        with social_app.connect(self.db_path) as conn:
            row = conn.execute("SELECT held FROM posts WHERE id=?",
                               (post_id,)).fetchone()
            self.assertEqual(row[0], 1)
            rep = conn.execute("SELECT category, priority FROM reports"
                               " WHERE target_id=?", (post_id,)).fetchone()
            self.assertEqual(tuple(rep), ("csam", 100))

    def test_registration_order_and_secret_field(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request("GET", "/register")
        body = conn.getresponse().read().decode("utf-8", "replace")
        conn.close()
        self.assertLess(body.index('name="username"'),
                        body.index('name="display_name"'))
        self.assertLess(body.index('name="password"'),
                        body.index('name="rules_accepted"'))


if __name__ == "__main__":
    unittest.main()
