"""Orysa Live поверх LiveKit: токени, права ведучого/глядача, доступ, CSP."""
import base64
import hashlib
import hmac
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

ENV = {"LIVEKIT_URL": "wss://demo.livekit.cloud",
       "LIVEKIT_API_KEY": "APItest", "LIVEKIT_API_SECRET": "s" * 40}


def decode(token):
    head, payload, sig = token.split(".")
    pad = lambda v: v + "=" * (-len(v) % 4)
    want = hmac.new(ENV["LIVEKIT_API_SECRET"].encode(),
                    f"{head}.{payload}".encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(pad(sig)) == want, "bad signature"
    return json.loads(base64.urlsafe_b64decode(pad(payload)))


class LiveSfuTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = str(Path(cls.tmp.name) / "t.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db)
        for b in cls.server.rate_limits:
            cls.server.rate_limits[b] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in ENV}
        os.environ.update(ENV)
        self.addCleanup(self.restore)

    def restore(self):
        for key, value in self.saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def register(self, name, dob="1990-01-01"):
        c = Client(self.port)
        s, _, b = c.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "password123",
            "date_of_birth": dob, "rules_accepted": "1"})
        self.assertEqual(s, 303, b)
        return c

    def start(self, name):
        host = self.register(name)
        s, _, b = host.post_json("/live/start", {"title": "SFU"})
        self.assertEqual(s, 201, b)
        return host, json.loads(b)["id"]

    def test_host_publishes_viewer_only_subscribes(self):
        host, live_id = self.start("sfu_host")
        viewer = self.register("sfu_viewer")
        s, _, b = host.post_json(f"/live/{live_id}/token", {})
        self.assertEqual(s, 200, b)
        data = json.loads(b)
        self.assertTrue(data["publish"])
        self.assertEqual(data["url"], ENV["LIVEKIT_URL"])
        grants = decode(data["token"])["video"]
        self.assertEqual(grants["room"], f"orysa-live-{live_id}")
        self.assertTrue(grants["canPublish"])
        s, _, b = viewer.post_json(f"/live/{live_id}/token", {})
        self.assertEqual(s, 200, b)
        data = json.loads(b)
        self.assertFalse(data["publish"])
        grants = decode(data["token"])["video"]
        self.assertFalse(grants["canPublish"])
        self.assertFalse(grants["canPublishData"])
        self.assertTrue(grants["canSubscribe"])

    def test_access_rules(self):
        host, live_id = self.start("sfu_host2")
        minor = self.register("sfu_minor", "2011-06-01")
        s, _, _ = minor.post_json(f"/live/{live_id}/token", {})
        self.assertEqual(s, 403)
        blocked = self.register("sfu_blocked")
        host.post_json("/users/sfu_blocked/block")
        s, _, _ = blocked.post_json(f"/live/{live_id}/token", {})
        self.assertEqual(s, 403)
        anon = Client(self.port)
        s, _, _ = anon.post_json(f"/live/{live_id}/token", {})
        self.assertIn(s, (401, 403))
        s, _, _ = host.post_json("/live/99999/token", {})
        self.assertEqual(s, 404)

    def test_private_host_needs_follow(self):
        host, live_id = self.start("sfu_private")
        with social_app.connect(self.db) as conn:
            conn.execute("UPDATE users SET is_private = 1 WHERE username = ?",
                         ("sfu_private",))
        stranger = self.register("sfu_stranger")
        s, _, _ = stranger.post_json(f"/live/{live_id}/token", {})
        self.assertEqual(s, 404)

    def test_without_livekit_falls_back(self):
        host, live_id = self.start("sfu_host3")
        for key in ENV:
            os.environ.pop(key, None)
        s, _, _ = host.post_json(f"/live/{live_id}/token", {})
        self.assertEqual(s, 404)
        _, _, page = host.request("GET", "/live/sfu_host3")
        self.assertNotIn('data-sfu="1"', page)

    def test_page_marker_and_csp(self):
        host, _ = self.start("sfu_host4")
        _, headers, page = host.request("GET", "/live/sfu_host4")
        self.assertIn('data-sfu="1"', page)
        csp = str(next(v for k, v in headers.items()
                       if k.lower() == "content-security-policy"))
        self.assertIn("wss://demo.livekit.cloud", csp)
        self.assertNotIn("script-src 'self' https", csp)

    def test_partial_config_keeps_direct_video(self):
        host, live_id = self.start("sfu_partial")
        for key in ENV:
            with self.subTest(missing=key):
                os.environ[key] = " "
                status, _, page = host.request("GET", "/live/sfu_partial")
                self.assertEqual(status, 200)
                self.assertNotIn('data-sfu="1"', page)
                self.assertEqual(host.post_json(f"/live/{live_id}/token", {})[0], 404)
                os.environ[key] = ENV[key]

    def test_live_entry_and_limits(self):
        host = self.register("live_entry")
        minor = self.register("live_young", "2011-06-01")
        _, _, guest_page = Client(self.port).request("GET", "/live")
        self.assertIn("Увійти, щоб почати ефір", guest_page)
        self.assertNotIn('action="/live/start"', guest_page)
        self.assertNotIn('class="btn btn-primary live-open"', guest_page)
        _, _, minor_page = minor.request("GET", "/live")
        self.assertIn("з 18 років", minor_page)
        self.assertNotIn('action="/live/start"', minor_page)
        self.assertNotIn('class="btn btn-primary live-open"', minor_page)
        self.assertEqual(minor.post_json("/live/start", {})[0], 403)
        _, _, page = host.request("GET", "/live")
        self.assertLess(page.index('id="new-live"'), page.index('class="discover-grid live-grid"'))
        self.assertEqual(page.count('class="btn btn-primary live-open" href="#new-live"'), 1)
        self.assertIn('aria-controls="new-live">+ Ефір</a>', page)
        self.assertIn('class="card live-setup" id="new-live"', page)
        self.assertIn('action="/live/start"', page)
        status, headers, _ = host.request("POST", "/live/start", data={
            "title": "Прямий ефір", "csrf_token": host.csrf()})
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"], ["/live/live_entry"])
        self.assertEqual(host.post_json("/posts", {"body": "Прямий ефір"})[0], 201)
        _, _, page = host.request("GET", "/")
        self.assertIn('class="rail-card rail-live" href="/live/live_entry"', page)
        _, _, page = host.request("GET", "/live")
        self.assertIn('aria-controls="new-live">Мій ефір</a>', page)
        self.assertIn('action="/live/stop"', page)
        self.assertNotIn('action="/live/start"', page)

    def test_vendored_sdk_served(self):
        c = Client(self.port)
        s, _, body = c.request("GET", "/static/livekit-client.umd.js")
        self.assertEqual(s, 200)
        self.assertIn("LivekitClient", body)


if __name__ == "__main__":
    unittest.main()
