"""API v1: дописи/коментарі з ідемпотентністю, підписки, сповіщення, пошук."""

import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class ApiV1MoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.server = social_app.make_server(
            "127.0.0.1", 0, str(Path(cls.tmp.name) / "test.db"))
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": username,
                  "password": "secret123", "date_of_birth": "1990-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_api_flow(self):
        author = self.register("api_author")
        reader = self.register("api_reader")
        csrf = author.csrf()

        status, _, body = author.request(
            "POST", "/api/v1/posts",
            json_body={"body": "Привіт із API #orysa"},
            headers={"X-CSRF-Token": csrf, "Idempotency-Key": "post-1"})
        self.assertEqual(status, 201, body)
        post_id = json.loads(body)["data"]["id"]
        # Ідемпотентний повтор не створює другий допис.
        status, _, body = author.request(
            "POST", "/api/v1/posts",
            json_body={"body": "Привіт із API #orysa"},
            headers={"X-CSRF-Token": csrf, "Idempotency-Key": "post-1"})
        self.assertEqual(json.loads(body)["data"]["id"], post_id)

        status, _, body = reader.request(
            "POST", f"/api/v1/posts/{post_id}/comments",
            json_body={"body": "Гарний допис!"},
            headers={"X-CSRF-Token": reader.csrf()})
        self.assertEqual(status, 201, body)

        status, _, body = reader.request(
            "GET", f"/api/v1/posts/{post_id}/comments")
        self.assertEqual(status, 200, body)
        comments = json.loads(body)["data"]
        self.assertEqual(len(comments), 1)
        self.assertEqual(comments[0]["author"]["username"], "api_reader")

        status, _, body = reader.request(
            "POST", "/api/v1/users/api_author/follow", json_body={},
            headers={"X-CSRF-Token": reader.csrf()})
        self.assertEqual(json.loads(body)["data"]["state"], "following")

        status, _, body = author.request("GET", "/api/v1/notifications")
        kinds = [n["kind"] for n in json.loads(body)["data"]]
        self.assertIn("comment", kinds)
        self.assertIn("follow", kinds)

        status, _, body = reader.request(
            "GET", "/api/v1/search?q=" +
            "%D0%9F%D1%80%D0%B8%D0%B2%D1%96%D1%82")
        data = json.loads(body)["data"]
        self.assertEqual(len(data["posts"]), 1)

        # Public ID: стрічка віддає, допис відкривається за ним,
        # підроблений не відкриває нічого.
        status, _, body = reader.request("GET", "/api/v1/feed")
        pid = json.loads(body)["data"][0]["public_id"]
        self.assertEqual(pid, social_app.public_id("post", post_id))
        status, _, body = reader.request("GET", f"/api/v1/posts/{pid}")
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["data"]["public_id"], pid)
        status, _, _ = reader.request("GET", "/api/v1/posts/post_1dead")
        self.assertEqual(status, 404)
        status, _, body = reader.request("GET", "/api/v1/me")
        self.assertTrue(
            json.loads(body)["data"]["public_id"].startswith("usr_"))

        # Гість не пише й не читає сповіщення.
        guest = Client(self.port)
        status, _, _ = guest.request(
            "POST", "/api/v1/posts", json_body={"body": "x"})
        self.assertIn(status, (401, 403))
        status, _, _ = guest.request("GET", "/api/v1/notifications")
        self.assertEqual(status, 401)


class PublicIdTest(unittest.TestCase):
    def test_roundtrip_and_tamper(self):
        for row_id in (1, 2, 61, 62, 1000, 999999):
            pid = social_app.public_id("post", row_id)
            self.assertTrue(pid.startswith("post_"))
            self.assertEqual(social_app.parse_public_id("post", pid),
                             row_id)
        self.assertIsNone(social_app.parse_public_id("post", "post_1dead"))
        self.assertIsNone(social_app.parse_public_id(
            "user", social_app.public_id("post", 5)))
        self.assertEqual(social_app.parse_public_id("post", "42"), 42)
