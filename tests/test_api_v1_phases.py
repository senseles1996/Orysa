"""API v1 фази 2–3: конфіг, каталоги, гаманець, закладки,
PUT/DELETE-семантика замість toggle, видалення власного контенту,
дописи автора; i18n-фрагменти з підстановками; план публікацій."""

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
import i18n  # noqa: E402
from test_app import Client  # noqa: E402


class ApiV1PhasesTest(unittest.TestCase):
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

    def create_post(self, client, body="Допис для API фаз"):
        status, _, raw = client.request(
            "POST", "/api/v1/posts", json_body={"body": body},
            headers={"X-CSRF-Token": client.csrf()})
        self.assertEqual(status, 201, raw)
        return json.loads(raw)["data"]["id"]

    def test_config_and_catalogs(self):
        anon = Client(self.port)
        status, _, raw = anon.request("GET", "/api/v1/config")
        self.assertEqual(status, 200, raw)
        data = json.loads(raw)["data"]
        self.assertEqual(data["crate_odds"],
                         {"rare": 60, "epic": 30, "legendary": 10})
        self.assertGreaterEqual(data["languages"], 40)

        status, headers, raw = anon.request("GET", "/api/v1/catalog/avatar")
        self.assertEqual(status, 200, raw)
        etag = headers["etag"][0]
        self.assertIn("skin_tone", json.loads(raw)["data"])
        status, _, _ = anon.request(
            "GET", "/api/v1/catalog/avatar",
            headers={"If-None-Match": etag})
        self.assertEqual(status, 304)

        status, _, raw = anon.request("GET", "/api/v1/catalog/gifts")
        self.assertEqual(status, 200, raw)
        gifts = json.loads(raw)["data"]
        self.assertTrue(all(g["price"] > 0 for g in gifts))

    def test_wallet_requires_auth_and_shows_own(self):
        anon = Client(self.port)
        status, _, raw = anon.request("GET", "/api/v1/me/wallet")
        self.assertEqual(status, 401, raw)
        self.assertIn("application/problem+json",
                      anon.request("GET", "/api/v1/me/wallet")[1]
                      .get("content-type", [""])[0])

        user = self.register("phase_wallet")
        status, _, raw = user.request("GET", "/api/v1/me/wallet")
        self.assertEqual(status, 200, raw)
        data = json.loads(raw)["data"]
        self.assertIn("balance", data)
        self.assertIsInstance(data["transactions"], list)

    def test_put_delete_like_bookmark_follow(self):
        author = self.register("phase_author")
        reader = self.register("phase_reader")
        post_id = self.create_post(author)
        pub = social_app.public_id("post", post_id)
        csrf = reader.csrf()

        # PUT лайк ідемпотентний: двічі — один лайк.
        for _ in range(2):
            status, _, raw = reader.request(
                "PUT", f"/api/v1/posts/{pub}/like", json_body={},
                headers={"X-CSRF-Token": csrf})
            self.assertEqual(status, 200, raw)
            self.assertTrue(json.loads(raw)["data"]["liked"])
        self.assertEqual(json.loads(raw)["data"]["like_count"], 1)
        status, _, raw = reader.request(
            "DELETE", f"/api/v1/posts/{pub}/like",
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(status, 200, raw)
        self.assertFalse(json.loads(raw)["data"]["liked"])
        self.assertEqual(json.loads(raw)["data"]["like_count"], 0)

        # Закладки PUT/DELETE + список /me/bookmarks.
        status, _, raw = reader.request(
            "PUT", f"/api/v1/posts/{pub}/bookmark", json_body={},
            headers={"X-CSRF-Token": csrf})
        self.assertTrue(json.loads(raw)["data"]["saved"])
        status, _, raw = reader.request("GET", "/api/v1/me/bookmarks")
        saved = json.loads(raw)["data"]
        self.assertEqual([p["public_id"] for p in saved], [pub])
        status, _, raw = reader.request(
            "DELETE", f"/api/v1/posts/{pub}/bookmark",
            headers={"X-CSRF-Token": csrf})
        self.assertFalse(json.loads(raw)["data"]["saved"])

        # Підписка PUT/DELETE: кінцевий стан відомий, не toggle.
        for _ in range(2):
            status, _, raw = reader.request(
                "PUT", "/api/v1/users/phase_author/follow", json_body={},
                headers={"X-CSRF-Token": csrf})
            self.assertEqual(json.loads(raw)["data"]["state"], "following")
        status, _, raw = reader.request(
            "DELETE", "/api/v1/users/phase_author/follow",
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(json.loads(raw)["data"]["state"], "none")

        # PUT на не-API шлях — 405.
        status, _, _ = reader.request("PUT", "/posts", json_body={},
                                      headers={"X-CSRF-Token": csrf})
        self.assertEqual(status, 405)

    def test_user_posts_and_delete_own(self):
        author = self.register("phase_writer")
        other = self.register("phase_other")
        post_id = self.create_post(author, "Публічний допис автора")
        pub = social_app.public_id("post", post_id)

        status, _, raw = other.request(
            "GET", "/api/v1/users/phase_writer/posts")
        self.assertEqual(status, 200, raw)
        posts = json.loads(raw)["data"]
        self.assertEqual([p["public_id"] for p in posts], [pub])

        # Чужий DELETE — 404 без оракула існування.
        status, _, raw = other.request(
            "DELETE", f"/api/v1/posts/{pub}",
            headers={"X-CSRF-Token": other.csrf()})
        self.assertEqual(status, 404, raw)
        status, _, raw = author.request(
            "DELETE", f"/api/v1/posts/{pub}",
            headers={"X-CSRF-Token": author.csrf()})
        self.assertEqual(status, 200, raw)
        status, _, raw = other.request("GET", f"/api/v1/posts/{pub}")
        self.assertEqual(status, 404, raw)

    def test_delete_own_comment(self):
        author = self.register("phase_commenter")
        post_id = self.create_post(author)
        status, _, raw = author.request(
            "POST", f"/api/v1/posts/{post_id}/comments",
            json_body={"body": "Мій коментар"},
            headers={"X-CSRF-Token": author.csrf()})
        self.assertEqual(status, 201, raw)
        comment_id = json.loads(raw)["data"]["id"]
        status, _, raw = author.request(
            "DELETE", f"/api/v1/comments/{comment_id}",
            headers={"X-CSRF-Token": author.csrf()})
        self.assertEqual(status, 200, raw)
        status, _, raw = author.request(
            "GET", f"/api/v1/posts/{post_id}/comments")
        self.assertEqual(json.loads(raw)["data"], [])

    def test_content_plan_on_drafts_page(self):
        from datetime import datetime, timedelta
        day = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        author = self.register("phase_planner")
        status, _, raw = author.request(
            "POST", "/posts",
            data={"body": "Запланований допис", "status": "scheduled",
                  "publish_at": f"{day}T10:00",
                  "csrf_token": author.csrf()})
        self.assertIn(status, (200, 303), raw)
        status, _, raw = author.request("GET", "/drafts")
        self.assertEqual(status, 200, raw)
        self.assertIn('data-testid="content-plan"', raw)
        self.assertIn(day, raw)


class TaggedFragmentsTest(unittest.TestCase):
    def test_new_fragments_localize(self):
        html = ("<p>Щонайменше 8 символів</p>"
                "<p>Тираж 3/50 · власників 2 · перепродажів 1</p>"
                "<p>Апеляцій: 4, з них задоволено: 1</p>"
                "<p>Сезон: 01.01 — 31.03. Без поспіху: нагорода нікуди"
                " не зникне до кінця сезону.</p>"
                "<p>від 22 <span>до</span> 7</p>")
        en = i18n.localize_text_nodes(html, "en")
        self.assertIn("At least 8 characters", en)
        self.assertIn("Edition 3/50 · owners 2 · resales 1", en)
        self.assertIn("Appeals: 4, of them granted: 1", en)
        self.assertIn("Season: 01.01 — 31.03.", en)
        self.assertIn("<span>to</span>", en)
        # Українська лишається без змін.
        self.assertEqual(i18n.localize_text_nodes(html, "uk"), html)


if __name__ == "__main__":
    unittest.main()
