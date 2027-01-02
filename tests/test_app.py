"""Інтеграційні тести Orysa: реальний HTTP-потік проти тимчасової бази.

Запуск із кореня проєкту:  python3 -m unittest discover -s tests -v
"""

import contextlib
import http.client
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")  # швидше в тестах
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402


class Client:
    """Мінімальний HTTP-клієнт із cookie, як у браузері."""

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
        return response.status, response_headers, raw.decode("utf-8", errors="replace")

    def csrf(self):
        status, _, body = self.request("GET", "/")
        assert status == 200, body
        match = re.search(r'name="csrf-token" content="([^"]+)"', body)
        assert match, "CSRF-токен не знайдено на сторінці"
        return match.group(1)

    def post_multipart(self, path, fields=None, file_field=None,
                       filename="photo.png", file_bytes=b"",
                       file_type="image/png", csrf=True):
        boundary = "----orysa-test-boundary"
        chunks = []
        data = dict(fields or {})
        if csrf and "session" in self.cookies:
            data["csrf_token"] = self.csrf()
        for name, value in data.items():
            chunks.append(
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="{name}"\r\n\r\n{value}\r\n'.encode())
        if file_field:
            chunks.append(
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="{file_field}"; filename="{filename}"\r\n'
                f"Content-Type: {file_type}\r\n\r\n".encode()
                + file_bytes + b"\r\n")
        chunks.append(f"--{boundary}--\r\n".encode())
        return self._raw("POST", path, b"".join(chunks),
                         f"multipart/form-data; boundary={boundary}")

    def _raw(self, method, path, body, content_type):
        hdrs = {"Content-Type": content_type, "Accept": "application/json"}
        if self.cookies:
            hdrs["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request(method, path, body=body, headers=hdrs)
        response = conn.getresponse()
        raw = response.read()
        headers = {}
        for key, value in response.getheaders():
            headers.setdefault(key.lower(), []).append(value)
        conn.close()
        return response.status, headers, raw.decode("utf-8", errors="replace")

    def post_json(self, path, payload=None, csrf=True):
        headers = {}
        if csrf and "session" in self.cookies:
            headers["X-CSRF-Token"] = self.csrf()
        return self.request("POST", path, json_body=payload or {}, headers=headers)


class SocialNetworkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        # Усі тести йдуть з однієї IP: піднімаємо ліміти, окрім тесту
        # rate limiting, який ставить власні жорсткі значення.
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

    def register(self, username, display_name, password="secret-password"):
        client = Client(self.port)
        status, headers, body = client.request(
            "POST", "/register",
            data={"username": username, "display_name": display_name, "password": password, "date_of_birth": "1990-01-01",
             "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        self.assertIn("session", client.cookies)
        return client, headers

    # ------------------------------------------------------------------

    def test_home_page_and_health(self):
        client = Client(self.port)
        status, headers, body = client.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Orysa", body)
        self.assertIn("Твоє життя. Твій образ. Твої люди.", body)
        self.assertIn("Content-Security-Policy", {k.title() for k in headers})
        status, _, body = client.request("GET", "/health")
        self.assertEqual(status, 200)
        health = json.loads(body)
        self.assertTrue(health["ok"])
        self.assertEqual(health["db"], "ok")
        # Сучасний вигляд: PWA-маніфест, нижня навігація, theme-color
        home = client.request("GET", "/")[2]
        self.assertIn('rel="manifest"', home)
        self.assertNotIn("bottom-nav", home)
        self.assertIn('href="/?feed=all"', home)
        self.assertNotIn('src="/static/app.js', home)
        self.assertNotIn('class="starter-looks"', home)
        public_feed = client.request("GET", "/?feed=all")[2]
        self.assertIn("bottom-nav", public_feed)
        self.assertNotIn('class="starter-looks"', public_feed)
        self.assertIn('name="theme-color"', home)
        status, headers, body = client.request("GET", "/static/manifest.json")
        self.assertEqual(status, 200)
        manifest = json.loads(body)
        self.assertEqual(manifest["short_name"], "Orysa")
        self.assertEqual(manifest["display"], "standalone")
        status, headers, _ = client.request("GET", "/static/icon-192.png")
        self.assertEqual(status, 200)
        self.assertIn("image/png", headers["content-type"][0])

    def test_entry_retry(self):
        guest = Client(self.port)
        for path in ("/login", "/register", "/forgot-password", "/reset-password"):
            page = guest.request("GET", path)[2]
            self.assertIn('/static/entry.css', page)
            self.assertNotIn('class="bottom-nav"', page)
            self.assertNotIn('clear-nav.js', page)
        status, _, page = guest.request("POST", "/register", data={
            "username": "!", "ref": "abc123", "acquisition_source": "brand",
            "starter_look": "model-9", "password": "private-pass"})
        self.assertEqual(status, 400)
        self.assertIn('name="ref" value="abc123"', page)
        self.assertRegex(page, r'name="acquisition_source"\s+value="brand"')
        self.assertRegex(page, r'value="model-16"[^>]+ checked')
        self.assertNotIn("private-pass", page)

    def test_featured_world_preferences(self):
        from html import unescape
        endpoint = "/world/choice"
        world = "/?world=sofia"
        guest = Client(self.port)
        home = guest.request("GET", "/")[2]
        self.assertIn('id="arrival"', home)
        self.assertNotIn("orysa-world.js", home)
        self.assertNotIn("sofia-feed", home)
        self.assertIn("orysa-world.js", guest.request("GET", world)[2])
        self.assertNotIn('id="arrival"', guest.request("GET", world)[2])
        self.assertNotIn('id="arrival"', guest.request("GET", "/?feed=all")[2])
        self.assertNotIn("orysa-world.js", guest.request("GET", "/?feed=all")[2])
        data = {"item": "coat", "value": 3}
        self.assertEqual(guest.post_json(endpoint, data)[0], 401)
        alice, _ = self.register("snow_visitor", "Alice")
        bob, _ = self.register("loft_visitor", "Bob")
        self.assertNotIn("orysa-world.js", alice.request("GET", "/")[2])
        self.assertNotIn('id="arrival"', alice.request("GET", "/")[2])
        self.assertEqual(alice.post_json(endpoint, data, csrf=False)[0], 403)
        for item, value in (("coat", 4), ("like", 2), ("bookmark", -1), ("like", True),
                            ("unknown", 1), ("coat", "2")):
            self.assertEqual(alice.post_json(endpoint, {"item": item, "value": value})[0], 400)
        for item, value in (("coat", 0), ("like", 1), ("bookmark", 1), ("coat", 3)):
            self.assertEqual(alice.post_json(endpoint, {"item": item, "value": value})[0], 200)
        def choices(client):
            doc = client.request("GET", world)[2]
            raw = doc.split('<meta name="orysa-world" content="')[1].split('"')[0]
            return json.loads(unescape(raw))
        self.assertEqual(choices(alice), {"coat": 3, "like": 1, "bookmark": 1})
        self.assertEqual(choices(bob), {})
        self.assertEqual(choices(guest), {})

    def test_reviewed_campaign_clips(self):
        from unittest.mock import patch
        guest = Client(self.port)
        with tempfile.TemporaryDirectory() as d, patch.object(social_app, "STATIC_DIR", Path(d)):
            meta = '<meta name="orysa-world"'
            def slots():
                return guest.request("GET", "/?world=sofia")[2].split(meta)[1].split(">")[0]
            self.assertNotIn("data-feed", slots())
            for name, scene in (("sofia-feed.mp4", "feed"), ("ss27-motion.mp4", "show")):
                url = "/static/" + name
                self.assertEqual(guest.request("GET", url)[0], 404)
                (Path(d) / name).write_bytes(b"0123456789")
                self.assertIn(f'data-{scene}="{url}?rev=', slots())
                status, headers, body = guest.request("GET", url, headers={"Range": "bytes=3-6"})
                self.assertEqual((status, body), (206, "3456"))
                self.assertEqual(headers["content-type"], ["video/mp4"])
                self.assertEqual(headers["content-range"], ["bytes 3-6/10"])
                self.assertEqual(guest.request("GET", url, headers={"Range": "bytes=10-"})[0], 416)

    def test_full_social_flow(self):
        andrii, reg_headers = self.register("andrii", "Андрій")
        # Cookie сесії має бути HttpOnly + SameSite=Lax
        set_cookie = reg_headers["set-cookie"][0]
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=Lax", set_cookie)

        olena, _ = self.register("olena", "Олена")

        # Допис Андрія
        status, _, body = andrii.post_json("/posts", {"body": "Привіт, Orysa! Це мій перший допис."})
        self.assertEqual(status, 201, body)
        post_id = json.loads(body)["id"]

        # Стрічка бачить допис (і для гостя теж)
        guest = Client(self.port)
        status, _, body = guest.request("GET", "/?feed=all")
        self.assertEqual(status, 200)
        self.assertIn("Привіт, Orysa!", body)
        self.assertIn("data-avatar-mini", body)  # міні-аватар поруч із дописом

        # Олена підписується на Андрія, лайкає й коментує
        status, _, body = olena.post_json("/users/andrii/follow")
        self.assertEqual(status, 200, body)
        data = json.loads(body)
        self.assertTrue(data["following"])
        self.assertEqual(data["follower_count"], 1)

        status, _, body = olena.post_json(f"/posts/{post_id}/like")
        self.assertEqual(status, 200, body)
        data = json.loads(body)
        self.assertTrue(data["liked"])
        self.assertEqual(data["like_count"], 1)

        # A stale client retrying a double-tap must never unlike a post.
        status, _, body = olena.post_json(f"/posts/{post_id}/like", {"active": True})
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body)["liked"])
        self.assertEqual(json.loads(body)["like_count"], 1)

        # Повторний лайк знімає його (toggle)
        status, _, body = olena.post_json(f"/posts/{post_id}/like")
        data = json.loads(body)
        self.assertFalse(data["liked"])
        self.assertEqual(data["like_count"], 0)
        olena.post_json(f"/posts/{post_id}/like")  # повертаємо лайк

        status, _, body = olena.post_json(f"/posts/{post_id}/comments",
                                           {"body": "Гарний початок!"})
        self.assertEqual(status, 201, body)
        comment_id = json.loads(body)["id"]

        # Профіль Андрія: підписник, допис, коментар, 3D-аватар
        status, _, body = guest.request("GET", "/profile/andrii")
        self.assertEqual(status, 200)
        self.assertIn("Андрій", body)
        self.assertIn("Гарний початок!", body)
        self.assertIn('class="loft-identity"', body)
        self.assertNotIn("data-avatar-hero", body)
        self.assertNotIn('class="loft-choose"', body)
        self.assertNotIn("data-collection=", body)
        self.assertIn("1", body)

        # Сторінка людей і пошук
        status, _, body = guest.request(
            "GET", "/people?q=" + urllib.parse.quote("Олен"))
        self.assertEqual(status, 200)
        self.assertIn("Олена", body)
        self.assertNotIn("@andrii", body)

        # Редагування власного профілю
        status, _, body = andrii.post_json(
            "/profile/edit", {"display_name": "Андрій", "bio": "Будую власну соцмережу"})
        self.assertEqual(status, 200, body)
        status, _, body = guest.request("GET", "/profile/andrii")
        self.assertIn("Будую власну соцмережу", body)

        # Чужий коментар видалити не можна, власний — можна
        status, _, _ = andrii.post_json(f"/comments/{comment_id}/delete")
        self.assertEqual(status, 403)
        status, _, _ = olena.post_json(f"/comments/{comment_id}/delete")
        self.assertEqual(status, 200)

        # Чужий допис видалити не можна, власний — можна
        status, _, _ = olena.post_json(f"/posts/{post_id}/delete")
        self.assertEqual(status, 403)
        status, _, _ = andrii.post_json(f"/posts/{post_id}/delete")
        self.assertEqual(status, 200)
        status, _, body = guest.request("GET", "/?feed=all")
        self.assertNotIn("Привіт, Orysa! Це мій перший допис.", body)

        # Відписка (toggle)
        status, _, body = olena.post_json("/users/andrii/follow")
        self.assertFalse(json.loads(body)["following"])

    def test_login_logout_and_wrong_password(self):
        self.register("petro", "Петро", password="correct-horse")
        client = Client(self.port)
        status, _, _ = client.request(
            "POST", "/login", data={"username": "petro", "password": "wrong-password"})
        self.assertEqual(status, 401)
        self.assertNotIn("session", client.cookies)

        status, _, _ = client.request(
            "POST", "/login", data={"username": "petro", "password": "correct-horse"})
        self.assertEqual(status, 303)
        self.assertIn("session", client.cookies)

        status, _, _ = client.post_json("/logout")
        self.assertEqual(status, 200)
        self.assertNotIn("session", client.cookies)
        # Після виходу писати не можна
        status, _, _ = client.request("POST", "/posts", json_body={"body": "тест"})
        self.assertEqual(status, 401)

    def test_unauthenticated_writes_rejected(self):
        guest = Client(self.port)
        for path, payload in [
            ("/posts", {"body": "спам"}),
            ("/posts/1/like", {}),
            ("/posts/1/comments", {"body": "спам"}),
            ("/posts/1/delete", {}),
            ("/users/andrii/follow", {}),
            ("/profile/edit", {"display_name": "Хакер", "bio": ""}),
            ("/avatar/save", {"avatar": {"top": "hoodie"}}),
        ]:
            status, _, _ = guest.request("POST", path, json_body=payload)
            self.assertEqual(status, 401, path)

    def test_validation_and_duplicate_username(self):
        client = Client(self.port)
        # Занадто короткий пароль
        status, _, _ = client.request(
            "POST", "/register",
            data={"username": "valid_name", "display_name": "Тест", "password": "short"})
        self.assertEqual(status, 400)
        # Недозволені символи в імені користувача
        status, _, _ = client.request(
            "POST", "/register",
            data={"username": "погане імʼя!", "display_name": "Тест",
                  "password": "long-enough"})
        self.assertEqual(status, 400)

        self.register("duplicate", "Перший")
        status, _, _ = Client(self.port).request(
            "POST", "/register",
            data={"username": "DUPLICATE", "display_name": "Другий",
                  "password": "long-enough"})
        self.assertEqual(status, 400)  # без урахування регістру

        # Порожній і завеликий дописи
        author, _ = self.register("author1", "Автор")
        status, _, _ = author.post_json("/posts", {"body": "   "})
        self.assertEqual(status, 400)
        status, _, _ = author.post_json("/posts", {"body": "а" * 1001})
        self.assertEqual(status, 400)
        # Підписка на себе заборонена
        status, _, _ = author.post_json("/users/author1/follow")
        self.assertEqual(status, 400)

    def test_xss_is_escaped_and_password_not_plaintext(self):
        client, _ = self.register("xss_user", "<b>Небезпечний</b>",
                                  password="plaintext-check")
        status, _, body = client.post_json(
            "/posts", {"body": "<script>alert('xss')</script>"})
        self.assertEqual(status, 201, body)
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertNotIn("<script>alert('xss')</script>", body)
        self.assertIn("&lt;script&gt;", body)
        self.assertNotIn("<b>Небезпечний</b>", body)

        with sqlite3.connect(self.db_path) as conn:
            stored = conn.execute(
                "SELECT password_hash FROM users WHERE username = 'xss_user'"
            ).fetchone()[0]
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))
        self.assertNotIn("plaintext-check", stored)

    def test_orysa_collection_is_wearable_at_signup(self):
        client, _ = self.register("orysa_drop", "Орися")
        for top in ("orysa_loop", "orysa_pulse", "orysa_grid"):
            with self.subTest(top=top):
                look = dict(social_app.DEFAULT_AVATAR, top=top, top_color="#22252a")
                status, _, body = client.post_json("/avatar/save", {"avatar": look})
                self.assertEqual(status, 200, body)
                _, _, body = client.request("GET", "/api/avatar/orysa_drop")
                self.assertEqual(json.loads(body)["avatar"], look)

    def test_avatar_save_load_and_validation(self):
        client, _ = self.register("avatar_user", "Аватар")

        # Сторінка гардероба доступна залогіненому, гостя веде на вхід
        status, _, body = client.request("GET", "/avatar")
        self.assertEqual(status, 200)
        self.assertIn("wardrobe-controls", body)
        self.assertIn("data-avatar-editor", body)
        status, headers, _ = Client(self.port).request("GET", "/avatar")
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"][0], "/login")

        # Значення за замовчуванням через публічне API
        status, _, body = Client(self.port).request("GET", "/api/avatar/avatar_user")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["avatar"]["top"], "tshirt")

        # Речі нового образу спочатку треба мати в колекції (як з ящика)
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='avatar_user'").fetchone()[0]
            social_app.grant_items(conn, uid, [
                ("hair_style", "long"), ("top", "hoodie"),
                ("bottoms", "skirt"), ("shoes", "boots"),
                ("accessory", "glasses")], "test")
            conn.commit()

        # Збереження нового образу
        new_look = {
            "body": "female", "skin_tone": "#c68642", "hair_style": "long", "hair_color": "#3b6fd4",
            "eye_color": "#3b2314",
            "top": "hoodie", "top_color": "#d64545", "bottoms": "skirt",
            "bottom_color": "#22252a", "shoes": "boots", "shoe_color": "#22252a",
            "accessory": "glasses", "accessory_color": "#f2c94c",
            "pose": "wave", "scene": "studio",
            "face_width": 1.0, "face_length": 1.0, "jaw_width": 1.0,
            "cheek_full": 1.0, "build": 1.0,
        }
        status, _, body = client.post_json("/avatar/save", {"avatar": new_look})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["avatar"], new_look)

        # Завантаження збереженого образу
        status, _, body = Client(self.port).request("GET", "/api/avatar/avatar_user")
        self.assertEqual(json.loads(body)["avatar"], new_look)
        # The outfit belongs to the owner's collection. Guests do not get
        # a second avatar or a copy of the editable wardrobe on the page.
        status, _, body = Client(self.port).request("GET", "/profile/avatar_user")
        self.assertEqual(status, 200)
        self.assertNotIn("data-collection=", body)
        self.assertNotIn("data-avatar-hero", body)
        status, _, body = client.request("GET", "/profile/avatar_user")
        self.assertEqual(status, 200)
        self.assertIn('&quot;top&quot;: &quot;hoodie&quot;', body)

        # Недозволені значення відхиляються і нічого не змінюють
        for bad in ({"top": "spacesuit"}, {"skin_tone": "red"},
                    {"hair_style": "<script>"}, {"accessory": 42}):
            status, _, _ = client.post_json("/avatar/save", {"avatar": bad})
            self.assertEqual(status, 400, bad)
        status, _, body = Client(self.port).request("GET", "/api/avatar/avatar_user")
        self.assertEqual(json.loads(body)["avatar"], new_look)

        # Без CSRF-токена збереження заборонене
        status, _, _ = client.request(
            "POST", "/avatar/save", json_body={"avatar": {"top": "jacket"}})
        self.assertEqual(status, 403)

        # Невідомий користувач
        status, _, _ = Client(self.port).request("GET", "/api/avatar/nobody_here")
        self.assertEqual(status, 404)


    def test_direct_messages(self):
        alice, _ = self.register("alice_dm", "Аліса")
        bob, _ = self.register("bob_dm", "Борис")
        eve, _ = self.register("eve_dm", "Єва")

        # Гість не бачить повідомлень і не може писати
        guest = Client(self.port)
        status, headers, _ = guest.request("GET", "/messages")
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"][0], "/login")
        status, _, _ = guest.request("POST", "/messages/bob_dm",
                                     json_body={"body": "привіт"})
        self.assertEqual(status, 401)

        # Аліса пише Борису
        status, _, body = alice.post_json("/messages/bob_dm",
                                          {"body": "Привіт, Борисе!"})
        self.assertEqual(status, 201, body)
        # Самому собі, порожнє й неіснуючому — не можна
        status, _, _ = alice.post_json("/messages/alice_dm", {"body": "я"})
        self.assertEqual(status, 400)
        status, _, _ = alice.post_json("/messages/bob_dm", {"body": "   "})
        self.assertEqual(status, 400)
        status, _, _ = alice.post_json("/messages/nobody_dm", {"body": "ау"})
        self.assertEqual(status, 404)

        # У Бориса діалог із бейджем непрочитаного; Єва нічого не бачить
        status, _, body = bob.request("GET", "/messages")
        self.assertEqual(status, 200)
        self.assertIn("Аліса", body)
        self.assertIn("Привіт, Борисе!", body)
        self.assertIn('class="badge">1<', body)
        status, _, body = eve.request("GET", "/messages")
        self.assertNotIn("Привіт, Борисе!", body)
        status, _, body = eve.request("GET", "/messages/alice_dm")
        self.assertNotIn("Привіт, Борисе!", body)

        # Борис відкриває розмову — повідомлення стає прочитаним, відповідає
        status, _, body = bob.request("GET", "/messages/alice_dm")
        self.assertEqual(status, 200)
        self.assertIn("Привіт, Борисе!", body)
        status, _, body = bob.request("GET", "/messages")
        self.assertNotIn('Повідомлення <span class="badge" aria-hidden="true">', body)
        status, _, _ = bob.post_json("/messages/alice_dm", {"body": "Привіт, Алісо!"})
        self.assertEqual(status, 201)

        # Аліса бачить відповідь і позначку прочитання свого повідомлення
        status, _, body = alice.request("GET", "/messages/bob_dm")
        self.assertIn("Привіт, Алісо!", body)
        self.assertIn("✓✓", body)

        # XSS у повідомленні екранується
        alice.post_json("/messages/bob_dm", {"body": "<script>alert(1)</script>"})
        status, _, body = bob.request("GET", "/messages/alice_dm")
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_notifications(self):
        author, _ = self.register("notif_author", "Авторка")
        fan, _ = self.register("notif_fan", "Фанат")
        status, _, body = author.post_json("/posts", {"body": "Допис для сповіщень"})
        post_id = json.loads(body)["id"]

        # Власний лайк не створює сповіщення
        author.post_json(f"/posts/{post_id}/like")
        status, _, body = author.request("GET", "/notifications")
        self.assertIn("Поки що тихо", body)

        # Фанат: підписка, лайк, коментар, повідомлення
        fan.post_json("/users/notif_author/follow")
        fan.post_json(f"/posts/{post_id}/like")
        fan.post_json(f"/posts/{post_id}/comments", {"body": "Клас!"})
        fan.post_json("/messages/notif_author", {"body": "Привіт!"})

        # Бейдж у навігації та список сповіщень
        status, _, body = author.request("GET", "/")
        self.assertIn('<span class="badge" aria-hidden="true">4</span>', body)
        status, _, body = author.request("GET", "/notifications")
        self.assertEqual(status, 200)
        for text in ("підписався", "вподобав", "прокоментував", "повідомлення"):
            self.assertIn(text, body)
        self.assertIn("Фанат", body)
        self.assertIn("notif-unread", body)

        # Після перегляду бейдж зникає; повторний перегляд без непрочитаних
        status, _, body = author.request("GET", "/")
        self.assertNotIn('Сповіщення <span class="badge" aria-hidden="true">', body)
        status, _, body = author.request("GET", "/notifications")
        self.assertNotIn("notif-unread", body)

        # Зняття лайка нового сповіщення не створює; гість — на вхід
        fan.post_json(f"/posts/{post_id}/like")
        status, _, body = author.request("GET", "/")
        self.assertNotIn('Сповіщення <span class="badge" aria-hidden="true">', body)
        status, headers, _ = Client(self.port).request("GET", "/notifications")
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"][0], "/login")

    def test_profile_creation_controls_are_private(self):
        owner, _ = self.register("creator_demo", "Автор")
        reader, _ = self.register("reader_demo", "Читач")
        for client in (owner, reader, Client(self.port)):
            status, _, page = client.request("GET", "/profile/creator_demo")
            self.assertEqual(status, 200)
            for marker in ('id="profile-publish"', 'id="profile-story"', 'class="composer-form"'):
                self.assertEqual(page.count(marker), int(client is owner))
            if client is owner:
                self.assertIn('action="/stories"', page)
                self.assertIn('href="/drafts"', page)
                self.assertIn('name="publish_at"', page)
                self.assertIn('name="duets_allowed"', page)

    def test_feed_modes_pagination_and_watch(self):
        star, _ = self.register("feed_star", "Зірка")
        quiet, _ = self.register("feed_quiet", "Тихий")
        viewer, _ = self.register("feed_viewer", "Глядач")
        _, _, body = star.post_json("/posts", {"body": "Популярний допис"})
        popular_id = json.loads(body)["id"]
        quiet.post_json("/posts", {"body": "Тихий допис"})
        # Популярність: лайки від двох користувачів
        viewer.post_json(f"/posts/{popular_id}/like")
        quiet.post_json(f"/posts/{popular_id}/like")
        viewer.post_json("/users/feed_quiet/follow")

        # «Для вас»: популярний вище за тихий, попри хронологію
        status, _, body = viewer.request("GET", "/api/feed?mode=foryou")
        posts = json.loads(body)["posts"]
        bodies = [p["body"] for p in posts]
        self.assertLess(bodies.index("Популярний допис"),
                        bodies.index("Тихий допис"))
        # «Найновіші»: тихий (пізніший) вище
        status, _, body = viewer.request("GET", "/api/feed?mode=latest")
        bodies = [p["body"] for p in json.loads(body)["posts"]]
        self.assertLess(bodies.index("Тихий допис"),
                        bodies.index("Популярний допис"))
        # «За підписками»: лише тихий автор і власні дописи глядача
        status, _, body = viewer.request("GET", "/?feed=following")
        self.assertEqual(status, 200)
        self.assertIn("Тихий допис", body)
        self.assertNotIn("Популярний допис", body)
        # Гостя з режиму підписок веде на вхід
        status, headers, _ = Client(self.port).request("GET", "/?feed=following")
        self.assertEqual(status, 303)

        # Відеострічка не показує текстові дописи, навіть популярні.
        status, _, body = viewer.request("GET", "/watch")
        self.assertEqual(status, 200)
        self.assertIn("watch-feed", body)
        self.assertIn("slide-rail", body)
        self.assertIn("data-autoplay-video", body)
        self.assertNotIn("Популярний допис", body)
        self.assertNotIn("watch-world", body)
        self.assertIn("Для вас", body)

        # Пагінація: друга сторінка API не повторює першу за наявності даних
        for i in range(25):
            quiet.post_json("/posts", {"body": f"Серія {i}"})
        _, _, body1 = viewer.request("GET", "/api/feed?mode=latest&page=1")
        _, _, body2 = viewer.request("GET", "/api/feed?mode=latest&page=2")
        ids1 = {p["id"] for p in json.loads(body1)["posts"]}
        ids2 = {p["id"] for p in json.loads(body2)["posts"]}
        self.assertTrue(ids1 and ids2)
        self.assertFalse(ids1 & ids2)
        status, _, body = viewer.request("GET", "/?feed=all&page=2")
        self.assertEqual(status, 200)
        self.assertIn("Новіш", body)  # посилання назад

    def test_inventory_and_collections(self):
        client, _ = self.register("collector", "Колекціонер")
        # Стартовий набір: звичайні речі вдягаються вільно
        status, _, body = client.post_json(
            "/avatar/save", {"avatar": {"top": "shirt", "bottoms": "trousers",
                                        "shoes": "sandals", "hair_style": "bun"}})
        self.assertEqual(status, 200, body)
        # Заблокована річ не вдягається, образ не змінюється
        status, _, body = client.post_json(
            "/avatar/save", {"avatar": {"top": "jacket"}})
        self.assertEqual(status, 403)
        self.assertIn("колекції", body)
        status, _, body = Client(self.port).request("GET", "/api/avatar/collector")
        self.assertEqual(json.loads(body)["avatar"]["top"], "shirt")
        # Гардероб показує замки й рідкість
        status, _, body = client.request("GET", "/avatar")
        self.assertIn("(замкнено)", body)
        self.assertIn("rarity-legendary", body)
        # Сторінка колекцій: прогрес і рідкість
        status, _, body = client.request("GET", "/collections")
        self.assertEqual(status, 200)
        self.assertIn("Мої колекції", body)
        self.assertIn("Легендарна", body)
        self.assertIn("Навушники", body)
        # Видача речі відкриває її для вдягання; дубль не рахується двічі
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username='collector'").fetchone()[0]
            granted = social_app.grant_items(
                conn, uid, [("top", "jacket")], "crate")
            again = social_app.grant_items(
                conn, uid, [("top", "jacket")], "crate")
            conn.commit()
        self.assertEqual(granted, [("top", "jacket")])
        self.assertEqual(again, [])
        status, _, _ = client.post_json("/avatar/save", {"avatar": {"top": "jacket"}})
        self.assertEqual(status, 200)
        # Гість колекції не бачить
        status, headers, _ = Client(self.port).request("GET", "/collections")
        self.assertEqual(status, 303)

    def test_missions_and_crates(self):
        hero, _ = self.register("mission_hero", "Герой")
        # До виконання місії нагороду не забрати, ящика немає
        status, _, _ = hero.post_json("/missions/first_post/claim")
        self.assertEqual(status, 400)
        status, _, _ = hero.post_json("/crates/open")
        self.assertEqual(status, 400)
        status, _, _ = hero.post_json("/missions/no_such/claim")
        self.assertEqual(status, 404)

        # Сторінка місій показує прогрес і прозорі ймовірності
        status, _, body = hero.request("GET", "/missions")
        self.assertEqual(status, 200)
        self.assertIn("Перший допис", body)
        self.assertIn("60%", body)
        self.assertIn("не продаються", body)

        # Виконуємо місію, забираємо ящик, повторно — не можна
        hero.post_json("/posts", {"body": "Мій перший допис"})
        status, _, body = hero.post_json("/missions/first_post/claim")
        self.assertEqual(status, 200, body)
        status, _, _ = hero.post_json("/missions/first_post/claim")
        self.assertEqual(status, 400)

        # Відкриття дає річ, якої не було, і вона одразу вдягається
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username='mission_hero'").fetchone()[0]
            before = social_app.owned_items(conn, uid)
        status, _, body = hero.post_json("/crates/open")
        self.assertEqual(status, 200, body)
        reward = json.loads(body)["reward"]
        self.assertIn(reward["rarity"], ("rare", "epic", "legendary"))
        self.assertNotIn((reward["field"], reward["value"]), before)
        status, _, _ = hero.post_json(
            "/avatar/save", {"avatar": {reward["field"]: reward["value"]}})
        self.assertEqual(status, 200)
        # Другого ящика немає
        status, _, _ = hero.post_json("/crates/open")
        self.assertEqual(status, 400)

        # Детермінований випадок: лишилася одна річ — ящик дає саме її
        lucky, _ = self.register("lucky_one", "Щасливчик")
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username='lucky_one'").fetchone()[0]
            all_items = [(f, v) for f in social_app.ITEM_FIELDS
                         for v in social_app.ITEM_RARITY[f]
                         if (f, v) != ("accessory", "headphones")]
            social_app.grant_items(conn, uid, all_items, "test")
            conn.execute(
                "INSERT INTO crates (user_id, source, created_at)"
                " VALUES (?, 'test', ?)", (uid, social_app.now_iso()))
            conn.commit()
        status, _, body = lucky.post_json("/crates/open")
        self.assertEqual(status, 200, body)
        reward = json.loads(body)["reward"]
        self.assertEqual((reward["field"], reward["value"]),
                         ("accessory", "headphones"))
        self.assertEqual(reward["rarity"], "legendary")

    def test_reports_blocks_and_moderation(self):
        troll, _ = self.register("troll_user", "Троль")
        victim, _ = self.register("victim_user", "Жертва")
        admin, _ = self.register("admin_user", "Адмін")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1 WHERE username='admin_user'")
            conn.commit()
        _, _, body = troll.post_json("/posts", {"body": "Образливий допис"})
        post_id = json.loads(body)["id"]
        victim.post_json("/users/troll_user/follow")

        # Скарга: створюється, дубль не плодить чергу, на своє — не можна
        status, _, _ = victim.post_json(f"/report/post/{post_id}",
                                        {"reason": "Образи"})
        self.assertEqual(status, 201)
        status, _, body = victim.post_json(f"/report/post/{post_id}",
                                           {"reason": "Ще раз"})
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["duplicate"])
        status, _, _ = troll.post_json(f"/report/post/{post_id}",
                                       {"reason": "сам на себе"})
        self.assertEqual(status, 400)

        # Модерація доступна лише адміну
        status, _, _ = victim.request("GET", "/moderation")
        self.assertEqual(status, 403)
        status, _, body = admin.request("GET", "/moderation")
        self.assertEqual(status, 200)
        self.assertIn("Образливий допис", body)
        self.assertIn("Образи", body)
        with sqlite3.connect(self.db_path) as conn:
            report_id = conn.execute(
                "SELECT id FROM reports WHERE status='open'").fetchone()[0]
            open_count = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE status='open'").fetchone()[0]
        self.assertEqual(open_count, 1)
        # Не-адмін не може модерувати
        status, _, _ = victim.post_json(f"/moderation/reports/{report_id}/delete-post")
        self.assertEqual(status, 403)
        # Адмін видаляє допис і закриває скаргу
        status, _, _ = admin.post_json(f"/moderation/reports/{report_id}/delete-post")
        self.assertEqual(status, 200)
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertNotIn("Образливий допис", body)

        # Блокування: дописи зникають зі стрічки, повідомлення й підписка — ні
        _, _, body = troll.post_json("/posts", {"body": "Ще один допис троля"})
        status, _, body = victim.request("GET", "/")
        self.assertIn("Ще один допис троля", body)
        status, _, body = victim.post_json("/users/troll_user/block")
        self.assertTrue(json.loads(body)["blocked"])
        status, _, body = victim.request("GET", "/")
        self.assertNotIn("Ще один допис троля", body)
        status, _, _ = troll.post_json("/messages/victim_user", {"body": "ау"})
        self.assertEqual(status, 403)
        status, _, _ = troll.post_json("/users/victim_user/follow")
        self.assertEqual(status, 403)
        # Розблокування повертає видимість
        status, _, body = victim.post_json("/users/troll_user/block")
        self.assertFalse(json.loads(body)["blocked"])
        status, _, body = victim.request("GET", "/")
        self.assertIn("Ще один допис троля", body)

    def test_hashtags_trending_and_search(self):
        author, _ = self.register("tag_author", "Тегер")
        author.post_json("/posts", {"body": "Мій образ сьогодні #Orysa #стиль"})
        author.post_json("/posts", {"body": "Ще один #orysa допис"})
        author.post_json("/posts", {"body": "Без тегів, просто текст про котів"})

        # Хештеги у стрічці — посилання, регістр не має значення
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertIn('href="/tags/orysa"', body)
        status, _, body = Client(self.port).request("GET", "/tags/orysa")
        self.assertEqual(status, 200)
        self.assertIn("Мій образ сьогодні", body)
        self.assertIn("Ще один", body)
        self.assertNotIn("про котів", body)
        # Український тег
        status, _, body = Client(self.port).request(
            "GET", "/tags/" + urllib.parse.quote("стиль"))
        self.assertIn("Мій образ сьогодні", body)
        # Тренди рахують використання. Агрегати — офлайн: свіжість
        # лише за часом, тож оновлюємо їх явно (як scripts/refresh_trends.py
        # і test_trend_aggregates_offline), а не GET-перерахунком.
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            social_app.SocialHandler.refresh_trend_aggregates(conn)
        status, _, body = Client(self.port).request("GET", "/trending")
        self.assertEqual(status, 200)
        self.assertIn("#orysa", body)
        self.assertIn("· 1 людина", body)
        # Пошук дописів
        status, _, body = Client(self.port).request(
            "GET", "/search?q=" + urllib.parse.quote("котів"))
        self.assertIn("про котів", body)
        self.assertNotIn("Мій образ", body)
        status, _, body = Client(self.port).request(
            "GET", "/search?q=" + urllib.parse.quote("нематакого"))
        self.assertIn("Нічого не знайдено", body)

    def test_wellbeing_controls(self):
        author, _ = self.register("calm_author", "Спокійний")
        fan, _ = self.register("calm_fan", "Фанат")
        _, _, body = author.post_json("/posts", {"body": "Тихий допис спокою"})
        post_id = json.loads(body)["id"]

        # Вимикаємо сповіщення про лайки, лишаємо коментарі, ставимо нагадування
        status, _, _ = author.post_json("/settings", {
            "notify_comments": "1", "notify_follows": "1",
            "notify_messages": "1", "time_reminder_minutes": 30})
        self.assertEqual(status, 200)
        fan.post_json(f"/posts/{post_id}/like")
        fan.post_json(f"/posts/{post_id}/comments", {"body": "Гарно"})
        status, _, body = author.request("GET", "/notifications")
        self.assertNotIn("вподобав", body)       # лайк не сповістив
        self.assertIn("прокоментував", body)     # коментар сповістив
        # Нагадування про час присутнє на сторінках
        status, _, body = author.request("GET", "/")
        self.assertIn('name="time-reminder" content="30"', body)
        # Сторінка налаштувань відображає вибір
        status, _, body = author.request("GET", "/settings")
        self.assertIn("Нагадування про час", body)
        self.assertIn('value="30" selected', body)

        # «Показувати менше такого» прибирає автора з «Для вас»,
        # але не з хронології
        status, _, _ = fan.post_json(f"/posts/{post_id}/show-less")
        self.assertEqual(status, 200)
        _, _, body = fan.request("GET", "/api/feed?mode=foryou")
        self.assertNotIn("Тихий допис спокою",
                         [p["body"] for p in json.loads(body)["posts"]])
        _, _, body = fan.request("GET", "/api/feed?mode=latest")
        self.assertIn("Тихий допис спокою",
                      [p["body"] for p in json.loads(body)["posts"]])
        # Гість налаштувань не бачить
        status, headers, _ = Client(self.port).request("GET", "/settings")
        self.assertEqual(status, 303)

    def test_season_challenge(self):
        user, _ = self.register("season_user", "Сезонний")
        status, _, body = user.request("GET", "/season")
        self.assertEqual(status, 200)
        self.assertIn("Сезонний челендж", body)
        self.assertIn("0 / 3", body)
        # До виконання нагороду не забрати
        status, _, _ = user.post_json("/season/claim")
        self.assertEqual(status, 400)
        for i in range(3):
            user.post_json("/posts", {"body": f"Сезонний допис {i}"})
        status, _, body = user.request("GET", "/season")
        self.assertIn("3 / 3", body)
        status, _, body = user.post_json("/season/claim")
        self.assertEqual(status, 200, body)
        # Повторно — ні; ящик справді видано
        status, _, _ = user.post_json("/season/claim")
        self.assertEqual(status, 400)
        status, _, body = user.post_json("/crates/open")
        self.assertEqual(status, 200, body)
        self.assertIn("reward", json.loads(body))

    def test_email_verification_and_password_reset(self):
        def outbox_token(recipient, marker):
            with sqlite3.connect(self.db_path) as conn:
                rows = conn.execute(
                    "SELECT body FROM mail_outbox WHERE recipient = ?"
                    " ORDER BY id DESC", (recipient,)).fetchall()
            for (body,) in rows:
                match = re.search(re.escape(marker) + r"\?token=([\w-]+)", body)
                if match:
                    return match.group(1)
            return None

        # Реєстрація з email: лист у черзі, токен у базі лише хешем
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": "mail_user", "display_name": "Пошта",
            "email": "Mail@Example.com", "password": "first-password",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        token = outbox_token("mail@example.com", "/verify-email")
        self.assertTrue(token)
        with sqlite3.connect(self.db_path) as conn:
            stored = conn.execute(
                "SELECT token_hash FROM auth_tokens").fetchall()
            verified = conn.execute(
                "SELECT email_verified_at FROM users"
                " WHERE username = 'mail_user'").fetchone()[0]
        self.assertIsNone(verified)
        self.assertNotIn(token, [row[0] for row in stored])

        # Дубль email та некоректна адреса відхиляються
        status, _, _ = Client(self.port).request("POST", "/register", data={
            "username": "mail_clone", "display_name": "Клон",
            "email": "mail@example.com", "password": "long-enough"})
        self.assertEqual(status, 400)
        status, _, _ = Client(self.port).request("POST", "/register", data={
            "username": "mail_bad", "display_name": "Поганий",
            "email": "not-an-email", "password": "long-enough"})
        self.assertEqual(status, 400)

        # До підтвердження вхід за email і скидання пароля не працюють
        status, _, _ = Client(self.port).request("POST", "/login", data={
            "username": "mail@example.com", "password": "first-password"})
        self.assertEqual(status, 401)
        status, _, body = Client(self.port).request(
            "POST", "/forgot-password", json_body={"email": "mail@example.com"})
        self.assertEqual(status, 200)
        self.assertIsNone(outbox_token("mail@example.com", "/reset-password"))

        # Підтвердження одноразове
        status, _, body = Client(self.port).request(
            "GET", f"/verify-email?token={token}")
        self.assertEqual(status, 200)
        self.assertIn("підтверджено", body)
        status, _, _ = Client(self.port).request(
            "GET", f"/verify-email?token={token}")
        self.assertEqual(status, 400)
        status, _, body = client.request("GET", "/settings")
        self.assertIn("mail@example.com", body)
        self.assertIn("підтверджено", body)

        # Тепер вхід за email працює
        by_email = Client(self.port)
        status, _, _ = by_email.request("POST", "/login", data={
            "username": "MAIL@example.com", "password": "first-password"})
        self.assertEqual(status, 303)

        # Запит скидання: відповідь однакова для існуючої й неіснуючої адреси
        _, _, known = Client(self.port).request(
            "POST", "/forgot-password", json_body={"email": "mail@example.com"})
        _, _, unknown = Client(self.port).request(
            "POST", "/forgot-password", json_body={"email": "ghost@example.com"})
        self.assertEqual(json.loads(known)["message"],
                         json.loads(unknown)["message"])
        reset_token = outbox_token("mail@example.com", "/reset-password")
        self.assertTrue(reset_token)
        status, _, body = Client(self.port).request(
            "GET", f"/reset-password?token={reset_token}")
        self.assertEqual(status, 200)
        self.assertIn("Новий пароль", body)

        # Скидання: старий пароль і старі сесії більше не діють
        status, _, _ = Client(self.port).request("POST", "/reset-password",
            json_body={"token": reset_token, "password": "second-password"})
        self.assertEqual(status, 200)
        status, _, _ = Client(self.port).request("POST", "/reset-password",
            json_body={"token": reset_token, "password": "third-password"})
        self.assertEqual(status, 400)  # одноразовий
        status, _, _ = Client(self.port).request("POST", "/login", data={
            "username": "mail_user", "password": "first-password"})
        self.assertEqual(status, 401)
        status, _, _ = Client(self.port).request("POST", "/login", data={
            "username": "mail_user", "password": "second-password"})
        self.assertEqual(status, 303)
        status, _, _ = client.request(
            "POST", "/posts", json_body={"body": "стара сесія"})
        self.assertEqual(status, 401)

        # Зміна email вимагає пароль і нового підтвердження
        fresh = Client(self.port)
        fresh.request("POST", "/login", data={
            "username": "mail_user", "password": "second-password"})
        status, _, _ = fresh.post_json("/settings/email", {
            "email": "new@example.com", "password": "wrong-password"})
        self.assertEqual(status, 403)
        status, _, body = fresh.post_json("/settings/email", {
            "email": "new@example.com", "password": "second-password"})
        self.assertEqual(status, 200, body)
        self.assertFalse(json.loads(body)["verified"])
        new_token = outbox_token("new@example.com", "/verify-email")
        self.assertTrue(new_token)

        # Зміна пароля з налаштувань
        status, _, _ = fresh.post_json("/settings/password", {
            "current_password": "second-password",
            "new_password": "third-password"})
        self.assertEqual(status, 200)
        status, _, _ = Client(self.port).request("POST", "/login", data={
            "username": "mail_user", "password": "third-password"})
        self.assertEqual(status, 303)

    def test_photo_posts_and_upload_validation(self):
        import base64
        # Справжній PNG 1x1
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        self.assertEqual(social_app.inspect_image(png)[:2],
                         ("png", "image/png"))
        self.assertIsNone(social_app.inspect_image(b"<svg onload=alert(1)>"))
        self.assertIsNone(social_app.inspect_image(b"not an image at all........"))

        author, _ = self.register("photo_author", "Фотограф")
        # Фото без тексту, з описом для доступності; ім'я файлу від клієнта
        # ігнорується (жодних шляхів назовні)
        status, _, body = author.post_multipart(
            "/posts", fields={"body": "", "image_alt": "Прозорий піксель"},
            file_field="image", filename="../../evil.png", file_bytes=png)
        self.assertEqual(status, 201, body)
        data = json.loads(body)
        image_url = data["image_url"]
        self.assertRegex(image_url, r"^/media/[a-f0-9]{32}\.png$")
        post_id = data["id"]

        # Фото видно у стрічці й API, файл віддається з правильним типом
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertIn(image_url, body)
        self.assertIn('alt="Прозорий піксель"', body)
        _, _, body = Client(self.port).request("GET", "/api/feed")
        urls = [p["image_url"] for p in json.loads(body)["posts"]]
        self.assertIn(image_url, urls)
        status, headers, _ = Client(self.port).request("GET", image_url)
        self.assertEqual(status, 200)
        self.assertIn("image/png", headers["content-type"][0])
        # Спроба вийти за межі каталогу медіа
        status, _, _ = Client(self.port).request("GET", "/media/../app.py")
        self.assertEqual(status, 404)

        # Підроблене «фото» та SVG відхиляються, допис не створюється
        for payload, name in [(b"plain text pretending to be a photo", "x.png"),
                              (b'<svg xmlns="http://www.w3.org/2000/svg">'
                               b'<script>alert(1)</script></svg>', "x.svg")]:
            status, _, _ = author.post_multipart(
                "/posts", fields={"body": "підробка"}, file_field="image",
                filename=name, file_bytes=payload)
            self.assertEqual(status, 400, name)
        # Гість завантажити не може
        status, _, _ = Client(self.port).post_multipart(
            "/posts", fields={"body": "спам"}, file_field="image",
            filename="x.png", file_bytes=png, csrf=False)
        self.assertEqual(status, 401)

        # Видалення допису прибирає і файл
        status, _, _ = author.post_json(f"/posts/{post_id}/delete")
        self.assertEqual(status, 200)
        status, _, _ = Client(self.port).request("GET", image_url)
        self.assertEqual(status, 404)

    def test_groups_communities(self):
        owner, _ = self.register("group_owner", "Власниця")
        member, _ = self.register("group_member", "Учасник")
        outsider, _ = self.register("group_outsider", "Гість спільноти")

        # Створення з авто-адресою з української назви
        status, _, body = owner.post_json("/groups", {
            "name": "Український стріт-стайл",
            "description": "Образи, скіни й вулична мода"})
        self.assertEqual(status, 201, body)
        slug = json.loads(body)["slug"]
        self.assertEqual(slug, "ukrayinskyy-strit-stayl")
        # Дубль адреси та погана адреса
        status, _, _ = member.post_json("/groups", {
            "name": "Копія", "slug": slug})
        self.assertEqual(status, 400)
        status, _, _ = member.post_json("/groups", {
            "name": "Погана", "slug": "Ні!"})
        self.assertEqual(status, 400)
        # Гість не створює
        status, _, _ = Client(self.port).request(
            "POST", "/groups", json_body={"name": "Спам"})
        self.assertEqual(status, 401)

        # Список і пошук, сторінка спільноти для гостя
        status, _, body = Client(self.port).request("GET", "/groups")
        self.assertIn("Український стріт-стайл", body)
        status, _, body = Client(self.port).request(
            "GET", "/groups?q=" + urllib.parse.quote("стріт"))
        self.assertIn(slug, body)
        status, _, body = Client(self.port).request("GET", f"/groups/{slug}")
        self.assertEqual(status, 200)
        self.assertIn("1 учасник", body)
        self.assertIn("Власниця", body)
        status, _, _ = Client(self.port).request("GET", "/groups/no-such-group")
        self.assertEqual(status, 404)

        # Неучасник не публікує у спільноті
        status, _, _ = outsider.post_json(
            "/posts", {"body": "Чужий допис", "group_slug": slug})
        self.assertEqual(status, 403)
        # Вступ, допис учасника, видимість у спільноті й чип у стрічці
        status, _, body = member.post_json(f"/groups/{slug}/join")
        self.assertTrue(json.loads(body)["member"])
        status, _, body = member.post_json(
            "/posts", {"body": "Мій образ для спільноти", "group_slug": slug})
        self.assertEqual(status, 201, body)
        status, _, body = Client(self.port).request("GET", f"/groups/{slug}")
        self.assertIn("Мій образ для спільноти", body)
        self.assertIn("2 учасники", body)
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertIn("Мій образ для спільноти", body)
        self.assertIn(f'href="/groups/{slug}"', body)

        # Власник не може покинути, учасник — може, і тоді знову не публікує
        status, _, _ = owner.post_json(f"/groups/{slug}/leave")
        self.assertEqual(status, 400)
        status, _, body = member.post_json(f"/groups/{slug}/leave")
        self.assertFalse(json.loads(body)["member"])
        status, _, _ = member.post_json(
            "/posts", {"body": "Після виходу", "group_slug": slug})
        self.assertEqual(status, 403)

        # Видалити може лише власник; дописи лишаються у стрічці
        status, _, _ = outsider.post_json(f"/groups/{slug}/delete")
        self.assertEqual(status, 403)
        status, _, _ = owner.post_json(f"/groups/{slug}/delete")
        self.assertEqual(status, 200)
        status, _, _ = Client(self.port).request("GET", f"/groups/{slug}")
        self.assertEqual(status, 404)
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertIn("Мій образ для спільноти", body)

    def test_data_export_and_account_deletion(self):
        import base64
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        user, _ = self.register("leaving_user", "Йде геть",
                                password="leaving-password")
        other, _ = self.register("staying_user", "Лишається")
        _, _, body = user.post_multipart(
            "/posts", fields={"body": "Останній допис #bye"},
            file_field="image", filename="x.png", file_bytes=png)
        image_url = json.loads(body)["image_url"]
        user.post_json("/messages/staying_user", {"body": "Бувай!"})
        other.post_json("/posts", {"body": "Допис того, хто лишається"})

        # Експорт: свої дані є, хеша пароля немає, чужих дописів немає
        status, headers, body = user.post_json(
            "/settings/export", {"password": "leaving-password"})
        self.assertEqual(status, 200)
        self.assertIn("attachment", headers["content-disposition"][0])
        data = json.loads(body)
        self.assertEqual(data["profile"]["username"], "leaving_user")
        self.assertNotIn("password", json.dumps(data))
        self.assertTrue(any("Останній допис" in p["body"]
                            for p in data["posts"]))
        self.assertTrue(any(m["body"] == "Бувай!" for m in data["messages"]))
        self.assertTrue(data["inventory"])  # стартовий набір
        self.assertNotIn("Допис того, хто лишається", body)
        # Гість експорт не отримає
        status, headers, _ = Client(self.port).request("GET", "/settings/export")
        self.assertEqual(status, 404)  # GET-експорту більше немає (S3)

        # Видалення вимагає точного імені й пароля
        status, _, _ = user.post_json("/settings/delete-account", {
            "confirm_username": "someone_else", "password": "leaving-password"})
        self.assertEqual(status, 400)
        status, _, _ = user.post_json("/settings/delete-account", {
            "confirm_username": "leaving_user", "password": "wrong-password"})
        self.assertEqual(status, 403)
        status, _, _ = Client(self.port).request("GET", "/profile/leaving_user")
        self.assertEqual(status, 200)  # акаунт ще живий

        status, _, body = user.post_json("/settings/delete-account", {
            "confirm_username": "leaving_user", "password": "leaving-password"})
        self.assertEqual(status, 200, body)
        self.assertNotIn("session", user.cookies)
        # Профіль, допис, фото й вхід зникли; інший користувач не постраждав
        status, _, _ = Client(self.port).request("GET", "/profile/leaving_user")
        self.assertEqual(status, 404)
        status, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertNotIn("Останній допис", body)
        self.assertIn("Допис того, хто лишається", body)
        status, _, _ = Client(self.port).request("GET", image_url)
        self.assertEqual(status, 404)
        status, _, _ = Client(self.port).request("POST", "/login", data={
            "username": "leaving_user", "password": "leaving-password"})
        self.assertEqual(status, 401)
        status, _, body = other.request("GET", "/messages")
        self.assertNotIn("Бувай!", body)

    def test_profile_badges(self):
        user, _ = self.register("badge_user", "Бейджовий")
        status, _, body = user.request("GET", "/profile/badge_user")
        self.assertIn("Бейджі", body)
        self.assertIn("Перший допис", body)
        self.assertNotIn("badge earned", body)
        user.post_json("/posts", {"body": "Перший!"})
        user.post_json("/groups", {"name": "Бейдж-клуб"})
        status, _, body = Client(self.port).request("GET", "/profile/badge_user")
        self.assertIn("badge earned", body)
        self.assertIn("Засновник спільноти", body)
        self.assertIn("(2 з 12)", body)

    def test_onboarding_welcome(self):
        veteran, _ = self.register("welcome_veteran", "Ветеран")
        veteran.post_json("/groups", {"name": "Клуб новачків"})
        # Реєстрація формою веде на онбординг
        client = Client(self.port)
        status, headers, _ = client.request("POST", "/register", data={
            "username": "welcome_newbie", "display_name": "Новачок",
            "password": "newbie-password", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"][0], "/welcome")
        # Сторінка: образ, люди, спільноти, перший допис
        status, _, body = client.request("GET", "/welcome")
        self.assertEqual(status, 200)
        self.assertIn("Ласкаво просимо до Orysa, Новачок!", body)
        self.assertIn("welcome_veteran", body)
        self.assertIn("Клуб новачків", body)
        self.assertIn('href="/me?tab=wardrobe"', body)
        self.assertNotIn('href="/avatar"', body)
        self.assertNotIn('data-avatar-hero', body)
        # Підписка з онбордингу працює
        status, _, body = client.post_json("/users/welcome_veteran/follow")
        self.assertTrue(json.loads(body)["following"])
        # Завершення: далі /welcome веде у стрічку
        status, _, body = client.post_json("/welcome/finish")
        self.assertTrue(json.loads(body)["onboarded"])
        status, headers, _ = client.request("GET", "/welcome")
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"][0], "/")
        self.assertEqual(client.request("GET", "/welcome?preview=1")[0], 200)
        self.assertEqual(Client(self.port).request("GET", "/welcome?preview=1")[0], 303)
        # Only a named internal destination is accepted.
        for destination, expected in (("world", "/me?tab=world"), ("https://example.org", "/")):
            status, headers, _ = client.request("POST", "/welcome/finish", data={
                "csrf_token": client.csrf(), "destination": destination})
            self.assertEqual((status, headers["location"][0]), (303, expected))
        # Гість — на вхід
        status, headers, _ = Client(self.port).request("GET", "/welcome")
        self.assertEqual(headers["location"][0], "/login")

    def test_accessibility_landmarks(self):
        user, _ = self.register("a11y_user", "Доступний")
        for path in ("/", "/people", "/groups", "/avatar", "/settings",
                     "/profile/a11y_user"):
            status, _, body = user.request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertIn('<html lang="uk" dir="ltr" data-theme="dark">', body, path)
            self.assertIn('class="skip-link" href="#main"', body, path)
            self.assertIn('<main class="container" id="main"', body, path)
            self.assertIn('aria-label="Головна навігація"', body, path)
            self.assertIn('aria-label="Основна навігація"', body, path)
            self.assertEqual(body.count("<h1"), 1, path)
        status, _, css = Client(self.port).request(
            "GET", "/static/styles.css")
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn(".skip-link", css)

    def test_mentions_notify_and_link(self):
        author, _ = self.register("mention_author", "Автор згадок")
        target, _ = self.register("mention_target", "Ціль")
        quiet, _ = self.register("mention_quiet", "Тиха")
        # Тиха вимикає сповіщення про згадки
        quiet.post_json("/settings", {
            "notify_likes": "1", "notify_comments": "1",
            "notify_follows": "1", "notify_messages": "1",
            "time_reminder_minutes": "0"})
        _, _, body = author.post_json("/posts", {
            "body": "Привіт @mention_target і @mention_quiet, "
                    "а також @mention_author (я сам) та @nobody_here!"})
        post_id = json.loads(body)["id"]
        # Посилання у стрічці
        _, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertIn('href="/profile/mention_target"', body)
        self.assertIn('class="mention"', body)
        # Сповіщення: ціль отримала, тиха й автор — ні
        _, _, body = target.request("GET", "/notifications")
        self.assertIn("згадав(ла) вас", body)
        _, _, body = quiet.request("GET", "/notifications")
        self.assertNotIn("згадав(ла) вас", body)
        _, _, body = author.request("GET", "/notifications")
        self.assertNotIn("згадав(ла) вас", body)
        # Згадка в коментарі теж сповіщає
        target.post_json(f"/posts/{post_id}/comments",
                         {"body": "Дякую, @mention_author!"})
        _, _, body = author.request("GET", "/notifications")
        self.assertIn("згадав(ла) вас", body)

    def test_bookmarks_saved_posts(self):
        author, _ = self.register("bookmark_author", "Автор")
        reader, _ = self.register("bookmark_reader", "Читач")
        _, _, body = author.post_json("/posts", {"body": "Допис для закладки"})
        post_id = json.loads(body)["id"]
        # Гість не зберігає і не бачить сторінку
        status, _, _ = Client(self.port).request(
            "POST", f"/posts/{post_id}/bookmark", json_body={})
        self.assertEqual(status, 401)
        status, headers, _ = Client(self.port).request("GET", "/saved")
        self.assertEqual(headers["location"][0], "/login")
        # Збереження, сторінка, стан кнопки у стрічці
        status, _, body = reader.post_json(f"/posts/{post_id}/bookmark")
        self.assertTrue(json.loads(body)["saved"])
        status, _, body = reader.request("GET", "/saved")
        self.assertIn("Допис для закладки", body)
        self.assertIn("M6.5 3.5h11V21", body)  # SVG-закладка, не емодзі
        # Чуже збережене не видно
        status, _, body = author.request("GET", "/saved")
        self.assertNotIn("Допис для закладки", body)
        # Прибирання
        status, _, body = reader.post_json(f"/posts/{post_id}/bookmark")
        self.assertFalse(json.loads(body)["saved"])
        status, _, body = reader.request("GET", "/saved")
        self.assertNotIn("Допис для закладки", body)
        status, _, _ = reader.post_json("/posts/999999/bookmark")
        self.assertEqual(status, 404)

    def test_reposts_and_quotes(self):
        author, _ = self.register("repost_author", "Оригінал")
        sharer, _ = self.register("repost_sharer", "Поширювач")
        _, _, body = author.post_json("/posts", {"body": "Думка дня #orysa"})
        post_id = json.loads(body)["id"]
        # Чистий репост без тексту й цитата з коментарем
        status, _, body = sharer.post_json("/posts", {"repost_of": post_id})
        self.assertEqual(status, 201, body)
        repost_id = json.loads(body)["id"]
        status, _, _ = sharer.post_json("/posts", {
            "body": "Повністю згоден!", "repost_of": post_id})
        self.assertEqual(status, 201)
        # Репост репосту вказує на корінь: у стрічці оригінал один рівень
        status, _, body = author.post_json("/posts", {"repost_of": repost_id})
        self.assertEqual(status, 201)
        _, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertIn("Повністю згоден!", body)
        self.assertIn("Оригінал:", body)
        self.assertIn("@repost_author", body)
        self.assertGreaterEqual(body.count("Думка дня"), 3)
        # Автор отримав сповіщення про репост
        _, _, body = author.request("GET", "/notifications")
        self.assertIn("поділився(лася) вашим дописом", body)
        # Неіснуючий оригінал
        status, _, _ = sharer.post_json("/posts", {"repost_of": 999999})
        self.assertEqual(status, 404)
        # Після видалення оригіналу репости лишаються з позначкою
        author.post_json(f"/posts/{post_id}/delete")
        _, _, body = sharer.request("GET", "/profile/repost_sharer")
        self.assertIn("Оригінальний допис видалено", body)

    def test_polls_in_posts(self):
        author, _ = self.register("poll_author", "Опитувач")
        voter, _ = self.register("poll_voter", "Виборець")
        status, _, body = author.post_json("/posts", {
            "body": "Голосуємо!",
            "poll_question": "Найкращий образ сезону?",
            "poll_options": ["Неон", "Класика", "Спорт"]})
        self.assertEqual(status, 201, body)
        post_id = json.loads(body)["id"]
        # Некоректні опитування
        status, _, _ = author.post_json("/posts", {
            "body": "x", "poll_question": "Один варіант?",
            "poll_options": ["Так"]})
        self.assertEqual(status, 400)
        status, _, _ = author.post_json("/posts", {
            "body": "x", "poll_question": "Дублі?",
            "poll_options": ["Так", "так"]})
        self.assertEqual(status, 400)
        # Рендер у стрічці
        _, _, body = voter.request("GET", "/")
        self.assertIn("Найкращий образ сезону?", body)
        self.assertIn("Неон", body)
        self.assertIn("0 голосів", body)
        # Голосування: знаходимо option_id з форми
        import re as _re
        option_ids = _re.findall(
            rf'action="/posts/{post_id}/poll/vote".*?name="option_id" value="(\d+)"',
            body, _re.S)
        self.assertEqual(len(option_ids), 3)
        status, _, body = voter.post_json(
            f"/posts/{post_id}/poll/vote", {"option_id": int(option_ids[0])})
        data = json.loads(body)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["options"][0]["votes"], 1)
        # Зміна голосу не плодить голосів
        status, _, body = voter.post_json(
            f"/posts/{post_id}/poll/vote", {"option_id": int(option_ids[1])})
        data = json.loads(body)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["options"][0]["votes"], 0)
        self.assertEqual(data["options"][1]["votes"], 1)
        _, _, body = voter.request("GET", "/")
        self.assertIn("100%", body)
        self.assertIn("1 голос", body)
        # Гість і чужий варіант
        status, _, _ = Client(self.port).request(
            "POST", f"/posts/{post_id}/poll/vote",
            json_body={"option_id": int(option_ids[0])})
        self.assertEqual(status, 401)
        status, _, _ = voter.post_json(
            f"/posts/{post_id}/poll/vote", {"option_id": 999999})
        self.assertEqual(status, 404)

    def test_arrival_locale_onboarding_and_sound(self):
        client = Client(self.port)
        self.assertEqual(set(social_app.i18n.ARRIVAL), set(social_app.i18n.LOCALES))
        headers = {"Accept-Language": "en-US"}
        home = client.request("GET", "/", headers=headers)[2]
        self.assertIn('Your world.', home)
        self.assertIn('href="/language/uk"', home)
        self.assertIn('aria-pressed="false" hidden', home)
        self.assertNotIn("<audio", home)
        status, audio, _ = client.request("GET", "/static/arrival.mp3",
                                          headers={"Range": "bytes=0-3"})
        self.assertEqual(status, 206)
        self.assertEqual(audio["content-type"], ["audio/mpeg"])
        self.assertEqual(audio["content-length"], ["4"])
        self.assertEqual(client.request("GET", "/language/pl")[0], 303)
        self.assertIn('lang="pl"', client.request("GET", "/register", headers=headers)[2])
        login = {"username": "arrival_visitor", "password": "temporary123"}
        signup = dict(login, display_name="Guest", rules_accepted="1", date_of_birth="1990-01-01")
        self.assertEqual(client.request("POST", "/register", data=signup, headers=headers)[0], 303)
        self.assertEqual(client.post_json("/welcome/finish")[0], 200)
        self.assertEqual(client.post_json("/logout")[0], 200)
        self.assertEqual(client.request("GET", "/language/auto")[0], 303)
        self.assertNotIn("lang", client.cookies)
        self.assertIn('Your world.', client.request("GET", "/", headers=headers)[2])
        self.assertEqual(client.request("POST", "/login", data=login)[0], 303)
        self.assertIn('<html lang="pl"', client.request("GET", "/", headers=headers)[2])

    def test_arrival_language_applies_to_auth_errors(self):
        client = Client(self.port)
        login = {"username": "arrival_unknown", "password": "temporary123"}
        self.assertEqual(client.request("GET", "/language/en")[0], 303)
        status, _, body = client.request("POST", "/login", data=login)
        self.assertEqual(status, 401)
        self.assertIn('id="form-error" tabindex="-1">Incorrect username or password.</p>', body)
        self.assertNotIn(login["password"], body)
        signup = dict(login, display_name="Guest", rules_accepted="1", date_of_birth="1990-01-01")
        for field, value, expected in (
            ("username", "bad-name", "Use 3–30 letters (A–Z), digits or underscores for your username."),
            ("password", "xyz", f"Use at least {social_app.LIMITS['password_min']} characters for your password."),
            ("display_name", "", f"Your name must be 1–{social_app.LIMITS['display_name']} characters long."),
            ("email", "invalid", "Check your email address."),
            ("date_of_birth", "", "Enter your date of birth."),
        ):
            with self.subTest(field=field):
                status, _, body = client.request("POST", "/register", data={**signup, field: value})
                self.assertEqual(status, 400)
                self.assertIn(f'id="form-error" tabindex="-1">{expected}</p>', body)
        self.assertEqual(client.request("GET", "/language/uk")[0], 303)
        status, _, body = client.request("POST", "/login", data=login,
                                         headers={"Accept-Language": "en-US"})
        self.assertEqual(status, 401)
        self.assertIn("Невірне ім&#x27;я користувача або пароль.", body)

    def test_language_switching_and_rtl(self):
        user, _ = self.register("lang_user", "Мовний")
        _, _, body = user.request("GET", "/")
        self.assertIn('<html lang="uk" dir="ltr" data-theme="dark">', body)
        self.assertIn("Стрічка", body)
        # Перемикання на англійську зберігається
        status, _, body = user.post_json("/settings/language",
                                         {"language": "en"})
        self.assertEqual(json.loads(body)["language"], "en")
        _, _, body = user.request("GET", "/")
        self.assertIn('<html lang="en" dir="ltr" data-theme="dark">', body)
        self.assertIn(">Feed<", body)
        self.assertIn("Your life. Your look. Your people.", body)
        self.assertIn("For you", body)
        self.assertIn("What&#x27;s new", body)
        self.assertIn(">Publish<", body)
        # Арабська — RTL
        user.post_json("/settings/language", {"language": "ar"})
        _, _, body = user.request("GET", "/")
        self.assertIn('<html lang="ar" dir="rtl" data-theme="dark">', body)
        # Непідтримувана мова
        status, _, _ = user.post_json("/settings/language",
                                      {"language": "xx"})
        self.assertEqual(status, 400)
        # Гість: cookie-перемикач і захист від open redirect
        guest = Client(self.port)
        status, headers, _ = guest.request(
            "GET", "/language/de?next=https://evil.example/")
        self.assertEqual(headers["location"][0], "/")
        self.assertIn("lang", guest.cookies)
        _, _, body = guest.request("GET", "/")
        self.assertIn('<html lang="de" dir="ltr" data-theme="dark">', body)
        status, _, _ = guest.request("GET", "/language/xx")
        self.assertEqual(status, 404)
        # Налаштування містять селектор усіх мов
        _, _, body = user.request("GET", "/settings")
        self.assertIn('name="language"', body)
        self.assertIn("Українська", body)
        self.assertIn("العربية", body)

    def test_viewer_language_per_request(self):
        user, _ = self.register("room_lang", "Room")
        visitor, _ = self.register("room_reader", "Reader")
        visitor.post_json("/users/room_lang/follow")
        user.post_json("/posts", {"body": "Hello"})
        user.cookies["lang"] = "en"
        visitor.post_json("/settings/language", {"language": "en"})
        visitor.cookies["lang"] = "uk"
        path = "/profile/room_lang"
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)) as conn:
            def page(client, language, route=path):
                cookie = "; ".join(f"{k}={v}" for k, v in client.cookies.items())
                conn.request("GET", route, headers={"Cookie": cookie, "Accept-Language": language})
                response = conn.getresponse()
                body = response.read().decode()
                self.assertEqual(response.status, 200)
                return body

            body = page(user, "en-US")
            sock = conn.sock
            self.assertIsNotNone(sock)
            for label in ('lang="uk"', 'data-world-title="Мій світ"', 'data-loft-back>Профіль',
                          'aria-label="Дописи"', 'aria-label="Збережене"'):
                self.assertIn(label, body)
            self.assertRegex(body, r'data-countup>1</strong>\s+допис<')
            self.assertRegex(body, r'data-follower-count>1</strong>\s+підписник<')
            # The dock now exposes Search and supplies the localized People
            # label to the discovery view. Check both on this same connection.
            home = page(user, "en", "/")
            self.assertIn('data-people-label="Люди"', home)
            self.assertIn('<span>Пошук</span></a>', home)
            home = page(visitor, "uk", "/")
            self.assertIn('data-people-label="People"', home)
            self.assertIn('<span>Search</span></a>', home)
            body = page(visitor, "uk")
            self.assertIn('lang="en"', body)
            self.assertIn('data-loft-back>Profile', body)
            self.assertRegex(body, r'data-follower-count>1</strong>\s+follower<')
            self.assertIn('data-loft-back>Профіль', page(Client(self.port), "uk"))
            self.assertIn('data-loft-back>Profile', page(Client(self.port), "en"))
            user.post_json("/settings/language", {"language": "en"})
            self.assertIn('data-world-title="My World"', page(user, "uk"))
            self.assertIs(conn.sock, sock)

    def test_profile_follow_intents(self):
        owner, _ = self.register("room_private", "Private")
        reader, _ = self.register("room_friend", "Friend")
        owner.post_json("/settings/privacy", {"is_private": "1"})
        path = "/users/room_private/follow"

        def follow(intent):
            status, _, body = reader.post_json(path, {"intent": intent})
            self.assertEqual(status, 200)
            return json.loads(body)

        for _ in range(2):
            self.assertTrue(follow("follow")["requested"])
        body = reader.request("GET", "/profile/room_private")[2]
        self.assertIn('data-requested="1"', body)
        self.assertIn('Скасувати запит', body)
        self.assertNotIn('data-collection=', body)
        for _ in range(2):
            self.assertFalse(follow("cancel")["requested"])
        self.assertNotIn('Скасувати запит', reader.request("GET", "/profile/room_private")[2])
        self.assertTrue(follow("follow")["requested"])
        settings = owner.request("GET", "/settings")[2]
        approve = re.search(r'action="(/follow-requests/\d+/approve)"', settings)[1]
        self.assertEqual(owner.post_json(approve)[0], 200)
        # A stale cancel in another tab must not remove an approved follow.
        self.assertTrue(follow("cancel")["following"])
        self.assertEqual(follow("follow")["follower_count"], 1)
        for _ in range(2):
            self.assertFalse(follow("unfollow")["following"])
        self.assertNotIn('Скасувати запит', reader.request("GET", "/profile/room_private")[2])
        self.assertEqual(reader.post_json(path, {"intent": "invalid"})[0], 400)
        owner.post_json("/settings/privacy", {"is_private": "0"})
        for _ in range(2):
            self.assertEqual(follow("follow")["follower_count"], 1)
        self.assertEqual(follow("unfollow")["follower_count"], 0)
        self.assertTrue(json.loads(reader.post_json(path)[2])["following"])

    def test_video_posts(self):
        user, _ = self.register("video_user", "Відеограф")
        mp4 = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
                + b"\x00" * 64)
        webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 20 + b"webm" + b"\x00" * 32
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "Моє відео", "image_alt": "Танець аватара"},
            file_field="image", filename="clip.mp4", file_bytes=mp4)
        self.assertEqual(status, 201, body)
        video_url = json.loads(body)["image_url"]
        self.assertTrue(video_url.endswith(".mp4"))
        # Плеєр у стрічці й автоплей у вертикальній
        _, _, body = user.request("GET", "/")
        self.assertIn("<video", body)
        self.assertIn('aria-label="Танець аватара"', body)
        _, _, body = user.request("GET", "/watch")
        self.assertIn('muted loop playsinline preload="none" data-autoplay-video', body)
        # Content-Type і Range для перемотування
        status, headers, _ = Client(self.port).request("GET", video_url)
        self.assertEqual(headers["content-type"][0], "video/mp4")
        status, headers, body = Client(self.port).request(
            "GET", video_url, headers={"Range": "bytes=0-9"})
        self.assertEqual(status, 206)
        self.assertEqual(len(body.encode("utf-8", "surrogateescape"))
                         if isinstance(body, str) else len(body), 10)
        self.assertIn("bytes 0-9/", headers["content-range"][0])
        # Розумний автоплей у JS: видимість, reduced-motion, Save-Data
        _, _, js = Client(self.port).request("GET", "/static/app.js")
        self.assertIn("data-autoplay-video", js)
        self.assertIn("IntersectionObserver", js)
        self.assertIn("prefers-reduced-motion", js)
        self.assertIn("saveData", js)
        # WebM приймається, підробка — ні
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "WebM"},
            file_field="image", filename="x.webm", file_bytes=webm)
        self.assertEqual(status, 201, body)
        status, _, _ = user.post_multipart(
            "/posts", fields={"body": "Фейк"},
            file_field="image", filename="fake.mp4",
            file_bytes=b"not a video at all........")
        self.assertEqual(status, 400)

    def test_pwa_offline_shell(self):
        client = Client(self.port)
        status, headers, body = client.request("GET", "/sw.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["content-type"][0])
        self.assertIn("orysa-shell", body)
        self.assertIn("/offline", body)
        status, _, body = client.request("GET", "/offline")
        self.assertEqual(status, 200)
        self.assertIn("Ви офлайн", body)
        status, _, body = client.request("GET", "/static/app.js")
        self.assertIn('serviceWorker.register("/sw.js")', body)

    def test_avatar_room_scenes(self):
        user, _ = self.register("scene_user", "Сценічний")
        _, _, body = user.request("GET", "/avatar")
        self.assertIn("Кімната / сцена", body)
        self.assertIn("Неонове місто", body)
        self.assertNotIn("Космос", body)
        # Епічна сцена заблокована, доки її не відкрито з ящика
        import copy
        config = {
            "skin_tone": "#f1c27d", "hair_style": "short",
            "hair_color": "#4a2c14", "top": "tshirt", "top_color": "#3b6fd4",
            "bottoms": "jeans", "bottom_color": "#2e4a7a",
            "shoes": "sneakers", "shoe_color": "#ffffff",
            "accessory": "none", "accessory_color": "#22252a",
            "pose": "idle", "scene": "neon",
        }
        status, _, _ = user.post_json("/avatar/save", {"avatar": config})
        self.assertEqual(status, 403)
        config["scene"] = "penthouse"
        status, _, _ = user.post_json("/avatar/save", {"avatar": config})
        self.assertEqual(status, 403)
        config["scene"] = "riviera"
        status, _, _ = user.post_json("/avatar/save", {"avatar": config})
        self.assertEqual(status, 200)
        config["scene"] = "studio"
        status, _, _ = user.post_json("/avatar/save", {"avatar": config})
        self.assertEqual(status, 200)

    def test_retired_scenes_preserve_outfits_and_reject_new_writes(self):
        user, _ = self.register("scene_owner", "Сцени")
        uid = self._seed_coins("scene_owner")
        status, _, body = user.request("GET", "/api/v1/catalog/avatar")
        self.assertEqual(status, 200)
        active = {s["value"] for s in json.loads(body)["data"]["scene"]}
        self.assertEqual(active, {"studio", "penthouse", "riviera", "sunset",
                                  "neon", "dawn_studio", "warm_paper", "plum_night",
                                  "wardrobe_room", "balcony"})
        self.assertEqual(active, set(social_app.ITEM_RARITY["scene"]))
        retired = social_app.catalogs.RETIRED_SCENES
        self.assertEqual(len(retired), 17)
        expected = dict(social_app.DEFAULT_AVATAR, top="shirt", hair_style="bun",
                        face_width=1.03, build=.96)
        for key in retired:
            with self.subTest(scene=key):
                config = dict(expected, scene=key)
                self.assertIsNone(social_app.validate_avatar_config(config))
                row = {"avatar_config": json.dumps(config)}
                self.assertEqual(social_app.avatar_config_of(row), expected)

        legacy = dict(expected, scene="forest")
        now = social_app.now_iso()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET avatar_config=? WHERE id=?",
                         (json.dumps(legacy), uid))
            conn.execute("INSERT INTO inventory(user_id,field,value,source,acquired_at)"
                         " VALUES(?, 'scene','forest','shop',?)", (uid, now))
            conn.execute("INSERT INTO crates(user_id,source,created_at,opened_at,"
                         " reward_field,reward_value,reward_rarity)"
                         " VALUES(?, 'mission', ?, ?, 'scene','forest','rare')", (uid, now, now))
            look = conn.execute("INSERT INTO saved_looks(user_id,name,config,created_at)"
                                " VALUES (?, 'Старий образ', ?, ?)",
                                (uid, json.dumps(legacy), now)).lastrowid
            edition = conn.execute(
                "INSERT INTO limited_editions(creator_id,field,value,title,edition_size,"
                " price_coins,created_at) VALUES(?, 'scene','forest','LegacyRoom',10,500,?)",
                (uid, now)).lastrowid
        for path in ("/avatar", "/profile/scene_owner", "/shop?cat=rooms", "/missions",
                     "/collections", f"/looks/{look}", "/marketplace?cat=rooms",
                     "/search?q=LegacyRoom&tab=things"):
            status, _, body = user.request("GET", path)
            self.assertEqual(status, 200, path)
            self.assertFalse('data-piece="forest"' in body, path)
            self.assertFalse("<strong>LegacyRoom</strong>" in body, path)
        _, _, body = user.request("GET", "/api/avatar/scene_owner")
        self.assertEqual(json.loads(body)["avatar"], expected)
        self.assertEqual(user.post_json("/avatar/save", {"avatar": legacy})[0], 400)
        self.assertEqual(user.post_json("/shop/buy", {"field": "scene", "value": "forest"})[0], 400)
        self.assertEqual(user.post_json(f"/marketplace/editions/{edition}/buy")[0], 404)
        status, _, body = user.post_json(f"/looks/{look}/apply")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["avatar"], expected)
        self.assertEqual(json.loads(body)["missing_items"], [])
        status, _, body = user.post_json("/avatar/save", {
            "avatar": dict(expected, scene="riviera"), "previous": expected})
        self.assertEqual(status, 200, body)
        with sqlite3.connect(self.db_path) as conn:
            self.assertTrue(conn.execute("SELECT 1 FROM inventory WHERE user_id=?"
                                         " AND field='scene' AND value='forest'", (uid,)).fetchone())

    def test_group_events_and_contest(self):
        from datetime import datetime, timedelta, timezone
        starts_at = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        owner, _ = self.register("event_owner", "Організатор")
        member, _ = self.register("event_member", "Учасниця")
        outsider, _ = self.register("event_outsider", "Чужий")
        owner.post_json("/groups", {"name": "Модний клуб", "slug": "modny-klub"})
        member.post_json("/groups/modny-klub/join")
        # Чужий не створює подій
        status, _, _ = outsider.post_json("/groups/modny-klub/events", {
            "kind": "contest", "title": "Спам",
            "starts_at": starts_at})
        self.assertEqual(status, 403)
        status, _, body = owner.post_json("/groups/modny-klub/events", {
            "kind": "contest", "title": "Найкращий образ зими",
            "description": "Покажіть свій лук",
            "starts_at": starts_at})
        self.assertEqual(status, 201, body)
        event_id = json.loads(body)["id"]
        # RSVP перемикається
        _, _, body = member.post_json(f"/events/{event_id}/rsvp")
        self.assertTrue(json.loads(body)["attending"])
        # Заявки образів
        _, _, body = owner.post_json(f"/events/{event_id}/enter")
        self.assertTrue(json.loads(body)["entered"])
        member.post_json(f"/events/{event_id}/enter")
        _, _, body = member.request("GET", "/groups/modny-klub")
        self.assertIn("Турнір образів", body)
        self.assertIn("Найкращий образ зими", body)
        self.assertIn("Організатор", body)
        # Голосування: чужий образ можна, власний — ні
        import re as _re
        entry_ids = _re.findall(r"/contest-entries/(\d+)/vote", body)
        self.assertEqual(len(entry_ids), 1)  # лише чужа заявка має форму
        status, _, body = member.post_json(
            f"/contest-entries/{entry_ids[0]}/vote")
        data = json.loads(body)
        self.assertTrue(data["voted"])
        self.assertEqual(data["vote_count"], 1)
        # Повторний голос знімається
        _, _, body = member.post_json(f"/contest-entries/{entry_ids[0]}/vote")
        self.assertFalse(json.loads(body)["voted"])
        # Погана дата
        status, _, _ = owner.post_json("/groups/modny-klub/events", {
            "kind": "meetup", "title": "Без дати", "starts_at": "колись"})
        self.assertEqual(status, 400)

    def test_gift_cosmetic_items(self):
        sender, _ = self.register("gift_sender", "Дарувальник")
        friend, _ = self.register("gift_friend", "Друг")
        # Видаємо рідкісну річ напряму (як із ящика)
        with social_app.connect(self.db_path) as conn:
            social_app.grant_items(conn, conn.execute(
                "SELECT id FROM users WHERE username = 'gift_sender'"
            ).fetchone()[0], [("accessory", "sunglasses")], "crate")
            conn.commit()
        # Звичайні речі дарувати не можна, чужі — теж
        status, _, _ = sender.post_json("/gifts", {
            "field": "top", "value": "tshirt", "username": "gift_friend"})
        self.assertEqual(status, 400)
        status, _, _ = friend.post_json("/gifts", {
            "field": "accessory", "value": "sunglasses",
            "username": "gift_sender"})
        self.assertEqual(status, 403)
        # Подарунок переходить другу, сповіщення приходить
        status, _, body = sender.post_json("/gifts", {
            "field": "accessory", "value": "sunglasses",
            "username": "@gift_friend", "message": "Тобі личитиме!"})
        self.assertEqual(status, 200, body)
        _, _, body = friend.request("GET", "/collections")
        self.assertIn("Сонцезахисні окуляри", body)
        _, _, body = friend.request("GET", "/notifications")
        self.assertIn("подарував(ла) вам річ", body)
        # У дарувальника речі більше немає: повторний подарунок неможливий
        status, _, _ = sender.post_json("/gifts", {
            "field": "accessory", "value": "sunglasses",
            "username": "gift_friend"})
        self.assertEqual(status, 403)
        # Друг може вдягнути подароване
        _, _, body = friend.request("GET", "/avatar")
        self.assertIn("Сонцезахисні окуляри", body)

    def test_gift_by_link_escrow_claim_and_cancel(self):
        sender, _ = self.register("link_sender", "Дарувальник")
        friend, _ = self.register("link_friend", "Друг")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'link_sender'"
            ).fetchone()[0]
            social_app.grant_items(
                conn, uid, [("accessory", "sunglasses"),
                            ("accessory", "cap")], "crate")
            conn.commit()
        # Створення: річ іде в ескроу, токен у базі лише хешем
        status, _, body = sender.post_json("/gift-link", {
            "field": "accessory", "value": "sunglasses",
            "message": "Забирай!"})
        self.assertEqual(status, 200, body)
        url = json.loads(body)["url"]
        self.assertTrue(url.startswith("/gift/"))
        with social_app.connect(self.db_path) as conn:
            row = conn.execute("SELECT * FROM gift_tickets").fetchone()
            self.assertNotIn(url.rsplit("/", 1)[1], row["token_hash"])
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) FROM inventory WHERE user_id = ?"
                " AND value = 'sunglasses'", (uid,)).fetchone()[0], 0)
        # Гість бачить подарунок і запрошення, забрати не може
        guest = Client(self.port)
        status, _, body = guest.request("GET", url)
        self.assertEqual(status, 200)
        self.assertIn("Сонцезахисні окуляри", body)
        self.assertIn("Зареєструйтесь", body)
        # Власник не забирає сам, друг забирає один раз
        status, _, _ = sender.post_json(url + "/claim")
        self.assertEqual(status, 400)
        status, _, body = friend.post_json(url + "/claim")
        self.assertEqual(status, 200, body)
        status, _, _ = friend.post_json(url + "/claim")
        self.assertEqual(status, 400)
        _, _, body = friend.request("GET", "/collections")
        self.assertIn("Сонцезахисні окуляри", body)
        # Скасування повертає річ дарувальнику
        status, _, body = sender.post_json("/gift-link", {
            "field": "accessory", "value": "cap"})
        self.assertEqual(status, 200, body)
        url2 = json.loads(body)["url"]
        status, _, _ = friend.post_json(url2 + "/cancel")
        self.assertEqual(status, 400)
        status, _, body = sender.post_json(url2 + "/cancel")
        self.assertEqual(status, 200, body)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(conn.execute(
                "SELECT COUNT(*) FROM inventory WHERE user_id = ?"
                " AND value = 'cap'", (uid,)).fetchone()[0], 1)

    def test_audit_sec6_money4_regressions(self):
        adult, _ = self.register("sec6_adult", "Дорослий")
        teen = Client(self.port)
        status, _, body = teen.request(
            "POST", "/register",
            data={"username": "sec6_teen", "display_name": "Підліток",
                  "password": "teen-password-6",
                  "date_of_birth": "2012-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        # Група дитини невидима дорослому й аноніму за прямим посиланням
        status, _, body = teen.post_json(
            "/groups", {"name": "Дитячий клуб", "slug": "sec6-kids"})
        self.assertIn(status, (200, 201), body)
        for client in (adult, Client(self.port)):
            status, _, _ = client.request("GET", "/groups/sec6-kids")
            self.assertEqual(status, 404)
        status, _, _ = teen.request("GET", "/groups/sec6-kids")
        self.assertEqual(status, 200)
        # Close-friends дорослий<->дитина заборонені в обидва боки
        status, _, _ = adult.post_json("/close-friends/sec6_teen/toggle")
        self.assertEqual(status, 403)
        status, _, _ = teen.post_json("/close-friends/sec6_adult/toggle")
        self.assertEqual(status, 403)
        # Офлайн-мітап дитина не створює
        status, _, _ = teen.post_json("/groups/sec6-kids/events", {
            "kind": "meetup", "title": "Зустріч",
            "starts_at": "2030-01-01T18:00:00+00:00"})
        self.assertEqual(status, 403)
        # Тиражну річ не можна подарувати в обхід серійника
        friend, _ = self.register("sec6_friend", "Друг")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'sec6_adult'"
            ).fetchone()[0]
            social_app.grant_items(
                conn, uid, [("accessory", "sunglasses")], "edition")
            cur = conn.execute(
                "INSERT INTO limited_editions (creator_id, field, value,"
                " title, edition_size, minted, price_coins, created_at)"
                " VALUES (?, 'accessory', 'sunglasses', 'Ліміт', 1, 1,"
                " 1000, ?)", (uid, social_app.now_iso()))
            conn.execute(
                "INSERT INTO edition_items (edition_id, serial, owner_id,"
                " price_paid, acquired_at) VALUES (?, 1, ?, 1000, ?)",
                (cur.lastrowid, uid, social_app.now_iso()))
            conn.commit()
        status, _, _ = adult.post_json("/gifts", {
            "field": "accessory", "value": "sunglasses",
            "username": "sec6_friend"})
        self.assertEqual(status, 400)
        status, _, _ = adult.post_json("/gift-link", {
            "field": "accessory", "value": "sunglasses"})
        self.assertEqual(status, 400)

    def test_stories_24h(self):
        import base64
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        user, _ = self.register("story_user", "Історійник")
        other, _ = self.register("story_viewer", "Глядач")
        status, _, body = user.post_multipart(
            "/stories", fields={"body": "Мій день"},
            file_field="image", filename="s.png", file_bytes=png)
        self.assertEqual(status, 201, body)
        story_id = json.loads(body)["id"]
        # Кільце історій у стрічці й сторінка історії
        _, _, body = other.request("GET", "/")
        self.assertIn('href="/stories/story_user"', body)
        _, _, body = other.request("GET", "/stories/story_user")
        self.assertIn("Мій день", body)
        self.assertIn("/media/", body)
        # Чужий не видаляє, гість не створює
        status, _, _ = other.post_json(f"/stories/{story_id}/delete")
        self.assertEqual(status, 403)
        status, _, _ = Client(self.port).post_multipart(
            "/stories", file_field="image", filename="s.png",
            file_bytes=png, csrf=False)
        self.assertEqual(status, 401)
        # Прострочена історія зникає
        with social_app.connect(self.db_path) as conn:
            conn.execute("UPDATE stories SET expires_at = '2000-01-01'"
                         " WHERE id = ?", (story_id,))
            conn.commit()
        _, _, body = other.request("GET", "/stories/story_user")
        self.assertIn("Активних історій немає", body)
        _, _, body = other.request("GET", "/")
        self.assertNotIn('href="/stories/story_user"', body)

    def test_runway_checkout(self):
        guest = Client(self.port)
        self.assertEqual(guest.request("GET", "/shop/runway")[0], 200)
        user, _ = self.register("ss27_buyer", "Buyer")
        path = "/shop/checkout"
        order = {"items": ["sweater", "cargo", "shoes"], "total": 270, "idem": "same"}
        self.assertNotEqual(guest.post_json(path, order)[0], 200)
        self.assertEqual(user.request("POST", path, json_body=order)[0], 403)
        self.assertEqual(user.post_json(path, order)[0], 409)
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='ss27_buyer'").fetchone()[0]
            conn.execute("INSERT OR REPLACE INTO wallets(user_id,balance) VALUES (?,1000)", (uid,))
            conn.commit()
        for items in ([], ["cargo", "cargo"], ["tshirt"], ["glasses"], [None], "cargo"):
            self.assertEqual(user.post_json(path, dict(order, items=items))[0], 400)
        self.assertEqual(user.post_json(path, dict(order, total=1))[0], 409)
        self.assertEqual(user.post_json(path, dict(order, items=["hoodie"], total=90))[0], 409)
        for replay in (False, True):
            status, _, body = user.post_json(path, order)
            self.assertEqual(status, 200, body)
            result = json.loads(body)
            self.assertEqual(result["balance"], 730)
            self.assertEqual(result["replay"], replay)
            self.assertCountEqual(result["owned"], order["items"])
        # Order is immaterial, substituting a second cart is not a retry.
        reordered = dict(order, items=list(reversed(order["items"])))
        self.assertEqual(user.post_json(path, reordered)[0], 200)
        other = dict(order, items=["hoodie"], total=100)
        self.assertEqual(user.post_json(path, other)[0], 409)
        mixed = {"items": ["cargo", "hoodie", "boots"], "total": 450}
        self.assertEqual(user.post_json(path, mixed)[0], 409)
        with social_app.connect(self.db_path) as conn:
            self.assertNotIn(("top", "hoodie"), social_app.owned_items(conn, uid))
            self.assertEqual(social_app.coin_balance(conn, uid), 730)
        self.assertIn('data-avatar-value="sweater" aria-pressed="true"',
                      user.request("GET", "/avatar?runway=1")[2])
        self.assertNotIn('data-avatar-value="sweater" aria-pressed="true"',
                         user.request("GET", "/avatar")[2])

    def test_shop_concurrent_retries_and_transferred_item(self):
        from concurrent.futures import ThreadPoolExecutor
        buyer, _ = self.register("retryshop", "Buyer")
        self.register("retryreceiver", "Recipient")
        self._seed_coins("retryshop")
        order = dict(field="top", value="sweater", total=100, idem="sweater-retry")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='retryshop'").fetchone()[0]
            before = social_app.coin_balance(conn, uid)
        token = buyer.csrf()
        barrier = threading.Barrier(20)

        def buy(_):
            client = Client(self.port)
            client.cookies = buyer.cookies.copy()
            barrier.wait(timeout=10)
            return client.post_json("/shop/buy", dict(order, csrf_token=token), csrf=False)

        with ThreadPoolExecutor(max_workers=20) as pool:
            replies = list(pool.map(buy, range(20)))
        self.assertEqual([status for status, _, _ in replies], [200] * 20)
        receipts = [json.loads(body) for _, _, body in replies]
        self.assertEqual(sum(bool(r.get("replay")) for r in receipts), 19)
        for result in receipts:
            self.assertEqual(result["balance"], before - 100)
            self.assertEqual(result["price"], 100)
        self.assertEqual(buyer.post_json("/shop/buy", dict(order, value="hoodie"))[0], 409)
        self.assertEqual(buyer.post_json("/shop/buy", dict(order, total=99))[0], 409)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM coin_transactions"
                                          " WHERE user_id=? AND reason='shop'", (uid,)).fetchone()[0], 1)
        self.assertEqual(buyer.post_json("/gifts", dict(field="top", value="sweater",
                                                       username="retryreceiver"))[0], 200)
        self.assertEqual(buyer.post_json("/shop/buy", order)[0], 409)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(social_app.coin_balance(conn, uid), before - 100)
            self.assertNotIn(("top", "sweater"), social_app.owned_items(conn, uid))

    def test_shop_earned_currency(self):
        user, _ = self.register("shop_user", "Покупець")
        other, _ = self.register("shop_other", "Інший")
        # Монети за допис і коментар чужому
        user.post_json("/posts", {"body": "Перший допис"})
        _, _, body = other.post_json("/posts", {"body": "Чужий допис"})
        other_post = json.loads(body)["id"]
        user.post_json(f"/posts/{other_post}/comments", {"body": "Гарно!"})
        _, _, body = user.request("GET", "/shop")
        self.assertIn("balance-pill", body)
        self.assertIn("> 7</span>", body)  # 5 + 2
        self.assertIn("<h1>Магазин</h1>", body)
        # Не вистачає на рідкісну річ (100)
        status, _, _ = user.post_json("/shop/buy", {
            "field": "accessory", "value": "glasses"})
        self.assertEqual(status, 400)
        # Звичайні речі не продаються
        status, _, _ = user.post_json("/shop/buy", {
            "field": "top", "value": "tshirt"})
        self.assertEqual(status, 400)
        # Донараховуємо як за місії й купуємо
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'shop_user'"
            ).fetchone()[0]
            social_app.earn_coins(conn, uid, "mission")
            social_app.earn_coins(conn, uid, "mission")
            conn.commit()
        status, _, body = user.post_json("/shop/buy", {
            "field": "accessory", "value": "glasses"})
        data = json.loads(body)
        self.assertEqual(status, 200, body)
        self.assertEqual(data["price"], 100)
        self.assertEqual(data["balance"], 7)
        # Повторна купівля неможлива, річ у колекції
        status, _, _ = user.post_json("/shop/buy", {
            "field": "accessory", "value": "glasses"})
        self.assertEqual(status, 400)
        _, _, body = user.request("GET", "/collections")
        self.assertIn("Окуляри", body)
        # Денний ліміт монет за дописи: 5 дописів = 25, далі 0
        for i in range(6):
            user.post_json("/posts", {"body": f"Фарм {i}"})
        _, _, body = user.request("GET", "/shop")
        self.assertIn("> 27</span>", body)  # 7 + 20 (один допис уже був сьогодні)

    def test_unified_search(self):
        user, _ = self.register("search_hero", "Герой Пошуку")
        user.post_json("/groups", {"name": "Герої стилю", "slug": "heroyi-stylyu"})
        user.post_json("/posts", {"body": "Геройський образ #герой"})
        _, _, body = Client(self.port).request(
            "GET", "/search?q=" + urllib.parse.quote("геро"))
        self.assertIn("<h2>Люди</h2>", body)
        self.assertIn("search_hero", body)
        self.assertIn("<h2>Спільноти</h2>", body)
        self.assertIn("heroyi-stylyu", body)
        self.assertIn("<h2>Дописи</h2>", body)
        self.assertIn("Геройський образ", body)
        _, _, body = Client(self.port).request(
            "GET", "/search?q=" + urllib.parse.quote("#герой"))
        self.assertIn("<h2>Теги</h2>", body)
        _, _, body = Client(self.port).request(
            "GET", "/search?q=zzzznothinghere")
        self.assertIn("Нічого не знайдено", body)

    def test_animated_gifts(self):
        sender, _ = self.register("anim_gift_sender", "Щедрий")
        friend, _ = self.register("anim_gift_friend", "Зірка")
        # Без монет подарунок недоступний
        status, _, _ = sender.post_json("/users/anim_gift_friend/gift",
                                        {"gift_key": "rose"})
        self.assertEqual(status, 400)
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'anim_gift_sender'"
            ).fetchone()[0]
            social_app.earn_coins(conn, uid, "season")  # +100
            conn.commit()
        status, _, body = sender.post_json("/users/anim_gift_friend/gift", {
            "gift_key": "star", "message": "Сяй!"})
        data = json.loads(body)
        self.assertEqual(status, 201, body)
        self.assertEqual(data["emoji"], "⭐")
        self.assertEqual(data["balance"], 50)
        # Стіна подарунків у профілі + анімаційні класи
        _, _, body = friend.request("GET", "/profile/anim_gift_friend")
        self.assertIn("gift-card gift-rare", body)
        self.assertIn("gift-icon", body)
        self.assertIn("Сяй!", body)
        self.assertIn("@anim_gift_sender", body)
        # Сповіщення отримувачу
        _, _, body = friend.request("GET", "/notifications")
        self.assertIn("подарував(ла) вам річ", body)
        # Собі й неіснуючий подарунок — ні
        status, _, _ = sender.post_json("/users/anim_gift_sender/gift",
                                        {"gift_key": "rose"})
        self.assertEqual(status, 400)
        status, _, _ = sender.post_json("/users/anim_gift_friend/gift",
                                        {"gift_key": "yacht"})
        self.assertEqual(status, 400)
        # CSS анімацій на місці
        _, _, css = Client(self.port).request("GET", "/static/styles.css")
        self.assertIn("@keyframes gift-float", css)
        self.assertIn("gift-legendary", css)

    def test_animations_everywhere(self):
        client = Client(self.port)
        _, _, css = client.request("GET", "/static/styles.css")
        for marker in ("@keyframes page-in", "@keyframes card-in",
                       "@keyframes like-pop", "@keyframes heart-burst",
                       "prefers-reduced-motion"):
            self.assertIn(marker, css)
        _, _, js = client.request("GET", "/static/app.js")
        self.assertIn("heart-burst", js)
        self.assertIn('"jump"', js)
        # Нові емоції аватара доступні в гардеробі
        user, _ = self.register("anim_user", "Аніматор")
        _, _, body = user.request("GET", "/avatar")
        self.assertIn("Стрибає від радості", body)
        self.assertIn("Вклоняється", body)

    def test_security_headers_and_csrf(self):
        client = Client(self.port)
        status, headers, _ = client.request("GET", "/")
        self.assertEqual(headers["x-content-type-options"][0], "nosniff")
        self.assertEqual(headers["x-frame-options"][0], "DENY")
        csp = headers["content-security-policy"][0]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("media-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(headers["cross-origin-opener-policy"][0],
                         "same-origin")
        # Запис без CSRF-токена відхиляється навіть із сесією
        user, _ = self.register("csrf_user", "CSRF")
        status, _, _ = user.request(
            "POST", "/posts", json_body={"body": "Без токена"},
            headers={"Accept": "application/json"})
        self.assertIn(status, (400, 403))
        # Cookie сесії: HttpOnly + SameSite
        fresh = Client(self.port)
        status, headers, _ = fresh.request("POST", "/register", data={
            "username": "cookie_user", "display_name": "Кукі",
            "password": "cookie-password", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        cookie = headers["set-cookie"][0]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        # XSS у дописі екранується
        user.post_json("/posts", {"body": "<script>alert(1)</script>"})
        _, _, body = Client(self.port).request("GET", "/?feed=all")
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_static_etag_and_indexes(self):
        client = Client(self.port)
        status, headers, body = client.request("GET", "/static/styles.css")
        self.assertEqual(status, 200)
        etag = headers["etag"][0]
        status, _, body = client.request(
            "GET", "/static/styles.css", headers={"If-None-Match": etag})
        self.assertEqual(status, 304)
        self.assertEqual(body, "")
        # Gzip-кеш: велике тіло стискається один раз, байти стабільні.
        import gzip as _gzip
        packed = []
        for _ in range(2):
            conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                              timeout=10)
            conn.request("GET", "/static/styles.css",
                         headers={"Accept-Encoding": "gzip"})
            resp = conn.getresponse()
            self.assertEqual(resp.getheader("Content-Encoding"), "gzip")
            packed.append(resp.read())
            conn.close()
        self.assertEqual(packed[0], packed[1])
        self.assertIn("::selection",
                      _gzip.decompress(packed[0]).decode())
        with social_app.connect(self.db_path) as conn:
            indexes = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'")}
        for name in ("idx_posts_author", "idx_posts_group", "idx_likes_post",
                     "idx_follows_following", "idx_inventory_user"):
            self.assertIn(name, indexes)

    def test_live_streams_and_signaling(self):
        host, _ = self.register("live_host", "Ведучий")
        viewer, _ = self.register("live_viewer", "Глядач ефіру")
        status, _, body = host.post_json("/live/start",
                                         {"title": "Показую образ"})
        self.assertEqual(status, 201, body)
        live_id = json.loads(body)["id"]
        _, _, body = viewer.request("GET", "/live")
        self.assertIn("Показую образ", body)
        _, _, body = viewer.request("GET", "/live/live_host")
        self.assertIn("Чат ефіру", body)
        self.assertIn("data-avatar-3d", body)
        status, _, _ = viewer.post_json(f"/live/{live_id}/chat",
                                        {"body": "Привіт з чату!"})
        self.assertEqual(status, 201)
        _, _, body = host.request("GET", "/live/live_host")
        self.assertIn("Привіт з чату!", body)
        # WebRTC-сигналізація: offer -> poll один раз
        status, _, _ = viewer.post_json("/live/signal", {
            "to": "live_host", "kind": "offer",
            "payload": {"sdp": "fake-offer"}})
        self.assertEqual(status, 201)
        _, _, body = host.request("GET", "/live/signal",
                                  headers={"Accept": "application/json"})
        signals = json.loads(body)["signals"]
        self.assertEqual(len(signals), 1)
        self.assertEqual(signals[0]["kind"], "offer")
        self.assertEqual(signals[0]["payload"]["sdp"], "fake-offer")
        _, _, body = host.request("GET", "/live/signal",
                                  headers={"Accept": "application/json"})
        self.assertEqual(json.loads(body)["signals"], [])
        # Завершення ефіру
        host.post_json("/live/stop")
        _, _, body = viewer.request("GET", "/live/live_host")
        self.assertIn("зараз не в ефірі", body)
        status, _, _ = viewer.post_json(f"/live/{live_id}/chat",
                                        {"body": "Ще тут?"})
        self.assertEqual(status, 404)

    def test_rate_limiting(self):
        # Одинична логіка ковзного вікна
        limiter = social_app.RateLimiter()
        self.assertTrue(limiter.allow("k", 2, 60, now=1000.0)[0])
        self.assertTrue(limiter.allow("k", 2, 60, now=1001.0)[0])
        allowed, retry_after = limiter.allow("k", 2, 60, now=1002.0)
        self.assertFalse(allowed)
        self.assertGreater(retry_after, 0)
        # Заблокована спроба не подовжує вікно; після нього знову можна
        self.assertTrue(limiter.allow("k", 2, 60, now=1061.0)[0])
        limiter.reset("k")
        self.assertTrue(limiter.allow("k", 1, 60, now=1062.0)[0])

        # Інтеграція: тимчасово жорсткі ліміти на спільному тестовому сервері
        limits = self.server.rate_limits
        saved = dict(limits)
        self.server.rate_limiter.clear()
        try:
            limits["login"] = (3, 300)
            limits["write"] = (3, 60)
            self.register("limited_user", "Ліміт", password="correct-horse")
            attacker = Client(self.port)
            for _ in range(3):
                status, _, _ = attacker.request(
                    "POST", "/login",
                    data={"username": "limited_user", "password": "wrong-password"})
                self.assertEqual(status, 401)
            status, headers, _ = attacker.request(
                "POST", "/login",
                data={"username": "limited_user", "password": "correct-horse"})
            self.assertEqual(status, 429)  # навіть правильний пароль — зачекати
            self.assertIn("retry-after", headers)

            writer, _ = self.register("limited_writer", "Письменник")
            for i in range(3):
                status, _, _ = writer.post_json("/posts", {"body": f"допис {i}"})
                self.assertEqual(status, 201)
            status, headers, _ = writer.post_json("/posts", {"body": "зайвий"})
            self.assertEqual(status, 429)
            self.assertIn("retry-after", headers)
        finally:
            limits.update(saved)
            self.server.rate_limiter.clear()


    def test_brand_product_3d_pipeline_and_authenticity(self):
        import base64
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        brand, _ = self.register("brand_3d", "Бренд 3D")
        buyer, _ = self.register("buyer_3d", "Покупець")
        admin, _ = self.register("admin_3d", "Модератор")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1"
                         " WHERE username = 'admin_3d'")
            conn.execute("INSERT INTO wallets (user_id, balance)"
                         " SELECT id, 1000 FROM users"
                         " WHERE username = 'buyer_3d'"
                         " ON CONFLICT(user_id) DO UPDATE SET balance = 1000")

        def submit(client, photos, **fields):
            boundary = "----orysa-product-boundary"
            chunks = []
            data = {"title": "Кросівки Orysa Air", "slot": "sneakers",
                    "color": "#d64545", "edition_size": "10",
                    "price_coins": "50", "rights_confirmed": "1",
                    "csrf_token": client.csrf()}
            data.update(fields)
            for name, value in data.items():
                chunks.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; "
                    f'name="{name}"\r\n\r\n{value}\r\n'.encode())
            for i in range(photos):
                chunks.append(
                    f"--{boundary}\r\nContent-Disposition: form-data; "
                    f'name="photo{i + 1}"; filename="p{i}.png"\r\n'
                    "Content-Type: image/png\r\n\r\n".encode()
                    + png + b"\r\n")
            chunks.append(f"--{boundary}--\r\n".encode())
            return client._raw(
                "POST", "/brand/products", b"".join(chunks),
                f"multipart/form-data; boundary={boundary}")

        # Не бізнес — не можна; без прав — не можна
        status, _, _ = submit(buyer, 4)
        self.assertEqual(status, 403)
        brand.post_json("/settings/business", {
            "is_business": "1", "business_name": "Orysa Air",
            "business_category": "Взуття"})
        status, _, _ = submit(brand, 4, rights_confirmed="0")
        self.assertEqual(status, 400)
        # Мало фото — needs_photos із прозорим звітом якості
        status, _, body = submit(brand, 2)
        self.assertEqual(status, 201, body)
        data = json.loads(body)
        self.assertEqual(data["status"], "needs_photos")
        self.assertTrue(data["quality"]["warnings"])
        # Повний комплект — на ревью; посадка поза межами — відмова
        status, _, _ = submit(brand, 4, fit='{"scale": 3}')
        self.assertEqual(status, 400)
        status, _, body = submit(brand, 4, fit='{"scale": 1.1}')
        self.assertEqual(status, 201, body)
        data = json.loads(body)
        self.assertEqual(data["status"], "in_review")
        submission_id = data["id"]
        # Превʼю посадки: чужий не бачить, бренд бачить конфіг із річчю
        status, _, _ = buyer.request(
            "GET", f"/brand/products/{submission_id}/preview")
        self.assertEqual(status, 403)
        status, _, body = brand.request(
            "GET", f"/brand/products/{submission_id}/preview")
        preview = json.loads(body)
        self.assertEqual(preview["avatar_config"]["shoes"], "sneakers")
        self.assertEqual(preview["fit"]["scale"], 1.1)
        # Ревʼю лише модерація; approve публікує дроп
        status, _, _ = brand.post_json(
            f"/brand/products/{submission_id}/review",
            {"decision": "approve"})
        self.assertEqual(status, 403)
        status, _, body = admin.post_json(
            f"/brand/products/{submission_id}/review",
            {"decision": "approve"})
        self.assertEqual(status, 201, body)
        edition_id = json.loads(body)["edition_id"]
        # Купівля дає код автентичності; реєстр і перевірка працюють
        status, _, body = buyer.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 201, body)
        bought = json.loads(body)
        self.assertEqual(bought["serial"], 1)
        code = bought["authenticity_code"]
        status, _, body = Client(self.port).request(
            "GET", bought["verify_url"])
        self.assertEqual(status, 200)
        self.assertIn("#1/10", body)
        self.assertIn("@buyer_3d", body)
        status, _, body = Client(self.port).request(
            "POST", bought["verify_url"], json_body={"code": code})
        self.assertTrue(json.loads(body)["genuine"])
        status, _, body = Client(self.port).request(
            "POST", bought["verify_url"], json_body={"code": "FAKEFAKE"})
        self.assertFalse(json.loads(body)["genuine"])
        # Ротація коду власником: старий мертвий, новий живий
        status, _, body = buyer.post_json(
            f"/marketplace/items/{bought['item_id']}/authenticity/rotate")
        self.assertEqual(status, 200, body)
        new_code = json.loads(body)["authenticity_code"]
        status, _, body = Client(self.port).request(
            "POST", bought["verify_url"], json_body={"code": code})
        self.assertFalse(json.loads(body)["genuine"])
        status, _, body = Client(self.port).request(
            "POST", bought["verify_url"], json_body={"code": new_code})
        self.assertTrue(json.loads(body)["genuine"])


    def test_totp_2fa_flow(self):
        import time as time_module
        user, _ = self.register("totp_user", "Захищений",
                                password="totp-password-1")
        # Setup вимагає пароль
        status, _, _ = user.post_json("/settings/2fa/setup",
                                      {"password": "wrong"})
        self.assertEqual(status, 403)
        status, _, body = user.post_json(
            "/settings/2fa/setup", {"password": "totp-password-1"})
        self.assertEqual(status, 200, body)
        secret = json.loads(body)["secret"]
        self.assertIn("otpauth://totp/", json.loads(body)["otpauth_uri"])
        # Невірний код не вмикає
        status, _, _ = user.post_json("/settings/2fa/confirm",
                                      {"code": "000000"})
        self.assertEqual(status, 400)
        counter = int(time_module.time() // 30)
        code = social_app.totp_code_at(secret, counter)
        status, _, body = user.post_json("/settings/2fa/confirm",
                                         {"code": code})
        self.assertEqual(status, 200, body)
        recovery = json.loads(body)["recovery_codes"]
        self.assertEqual(len(recovery), 8)
        # Вхід без коду — requires_2fa; той самий код повторно — replay
        fresh = Client(self.port)
        status, _, body = fresh.request(
            "POST", "/login", json_body={
                "username": "totp_user", "password": "totp-password-1"})
        self.assertEqual(status, 401)
        self.assertTrue(json.loads(body)["requires_2fa"])
        status, _, page = fresh.request("POST", "/login", data={
            "username": "totp_user", "password": "totp-password-1"})
        self.assertEqual(status, 401)
        self.assertIn("<details open>", page)
        self.assertNotIn("totp-password-1", page)
        status, _, _ = fresh.request(
            "POST", "/login", json_body={
                "username": "totp_user", "password": "totp-password-1",
                "totp_code": code})
        self.assertEqual(status, 401)  # код уже використано при confirm
        # Наступний крок працює
        next_code = social_app.totp_code_at(secret, counter + 1)
        status, _, body = fresh.request(
            "POST", "/login", json_body={
                "username": "totp_user", "password": "totp-password-1",
                "totp_code": next_code})
        self.assertEqual(status, 200, body)
        # Резервний код: один раз
        fresh2 = Client(self.port)
        status, _, _ = fresh2.request(
            "POST", "/login", json_body={
                "username": "totp_user", "password": "totp-password-1",
                "totp_code": recovery[0]})
        self.assertEqual(status, 200)
        fresh3 = Client(self.port)
        status, _, _ = fresh3.request(
            "POST", "/login", json_body={
                "username": "totp_user", "password": "totp-password-1",
                "totp_code": recovery[0]})
        self.assertEqual(status, 401)
        # Вимкнення: пароль + резервний код
        status, _, _ = user.post_json("/settings/2fa/disable", {
            "password": "totp-password-1", "code": recovery[1]})
        self.assertEqual(status, 200)
        fresh4 = Client(self.port)
        status, _, _ = fresh4.request(
            "POST", "/login", json_body={
                "username": "totp_user", "password": "totp-password-1"})
        self.assertEqual(status, 200)


    def test_drafts_scheduled_and_pinned(self):
        from datetime import datetime, timedelta, timezone
        author, _ = self.register("draft_author", "Автор чернеток")
        guest = Client(self.port)
        # Чернетка: не у стрічці гостя, є в /drafts автора
        status, _, body = author.post_json("/posts", {
            "body": "Секретна чернетка #таємниця", "status": "draft"})
        self.assertEqual(status, 201, body)
        draft_id = json.loads(body)["id"]
        self.assertEqual(json.loads(body)["status"], "draft")
        _, _, body = guest.request("GET", "/?feed=all")
        self.assertNotIn("Секретна чернетка", body)
        _, _, body = guest.request("GET", "/search?q=" +
                                   urllib.parse.quote("чернетка"))
        self.assertNotIn("Секретна чернетка", body)
        _, _, body = author.request("GET", "/drafts")
        self.assertIn("Секретна чернетка", body)
        # Публікація чернетки: зʼявляється, тег працює
        status, _, _ = author.post_json(f"/posts/{draft_id}/publish")
        self.assertEqual(status, 200)
        _, _, body = guest.request("GET", "/?feed=all")
        self.assertIn("Секретна чернетка", body)
        # Запланований у минуле — відмова; у майбутнє — ховається до часу
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        status, _, _ = author.post_json("/posts", {
            "body": "Запізнілий", "status": "scheduled",
            "publish_at": past})
        self.assertEqual(status, 400)
        future = (datetime.now(timezone.utc)
                  + timedelta(hours=2)).isoformat()
        status, _, body = author.post_json("/posts", {
            "body": "Майбутній допис", "status": "scheduled",
            "publish_at": future})
        self.assertEqual(status, 201, body)
        scheduled_id = json.loads(body)["id"]
        _, _, body = guest.request("GET", "/?feed=all")
        self.assertNotIn("Майбутній допис", body)
        # Час настав (симулюємо в базі) — автопублікація при читанні стрічки
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE posts SET publish_at = ? WHERE id = ?",
                         ((datetime.now(timezone.utc)
                           - timedelta(minutes=1)).isoformat(),
                          scheduled_id))
        _, _, body = guest.request("GET", "/?feed=all")
        self.assertIn("Майбутній допис", body)
        # Закріплення: один у профілі, першим; повторне знімає
        status, _, body = author.post_json("/posts", {"body": "Звичайний"})
        plain_id = json.loads(body)["id"]
        status, _, body = author.post_json(f"/posts/{draft_id}/pin")
        self.assertTrue(json.loads(body)["pinned"])
        _, _, body = guest.request("GET", "/profile/draft_author")
        self.assertLess(body.index("Секретна чернетка"),
                        body.index("Звичайний"))
        author.post_json(f"/posts/{plain_id}/pin")
        with sqlite3.connect(self.db_path) as conn:
            pinned = [r[0] for r in conn.execute(
                "SELECT id FROM posts WHERE pinned = 1")]
        self.assertEqual(pinned, [plain_id])
        status, _, body = author.post_json(f"/posts/{plain_id}/pin")
        self.assertFalse(json.loads(body)["pinned"])


    def test_post_reactions(self):
        author, _ = self.register("react_author", "Автор")
        fan, _ = self.register("react_fan", "Фан")
        _, _, body = author.post_json("/posts", {"body": "Реагуй!"})
        post_id = json.loads(body)["id"]
        status, _, body = fan.post_json(
            f"/posts/{post_id}/reactions", {"emoji": "🔥"})
        self.assertEqual(status, 200, body)
        data = json.loads(body)
        self.assertEqual(data["mine"], "🔥")
        self.assertEqual(data["counts"], {"🔥": 1})
        # Перемикання на іншу — одна реакція на користувача
        _, _, body = fan.post_json(
            f"/posts/{post_id}/reactions", {"emoji": "❤️"})
        data = json.loads(body)
        self.assertEqual(data["counts"], {"❤️": 1})
        # Повторна та сама — знімається
        _, _, body = fan.post_json(
            f"/posts/{post_id}/reactions", {"emoji": "❤️"})
        data = json.loads(body)
        self.assertIsNone(data["mine"])
        self.assertEqual(data["counts"], {})
        # Невідомий емодзі — відмова; панель у стрічці
        status, _, _ = fan.post_json(
            f"/posts/{post_id}/reactions", {"emoji": "💩"})
        self.assertEqual(status, 400)
        fan.post_json(f"/posts/{post_id}/reactions", {"emoji": "👏"})
        _, _, body = fan.request("GET", "/")
        self.assertIn("reaction-bar", body)
        self.assertIn('data-emoji="👏"', body)


    def test_comment_threads(self):
        author, _ = self.register("thread_author", "Автор")
        guest_user, _ = self.register("thread_guest", "Гість")
        _, _, body = author.post_json("/posts", {"body": "Обговорюємо"})
        post_id = json.loads(body)["id"]
        _, _, body = guest_user.post_json(
            f"/posts/{post_id}/comments", {"body": "Перший коментар"})
        root_id = json.loads(body)["id"]
        status, _, body = author.post_json(
            f"/posts/{post_id}/comments",
            {"body": "Відповідь у гілці", "parent_id": root_id})
        self.assertEqual(status, 201, body)
        self.assertEqual(json.loads(body)["parent_id"], root_id)
        reply_id = json.loads(body)["id"]
        # Відповідь на відповідь лишається у тій самій гілці (2 рівні)
        _, _, body = guest_user.post_json(
            f"/posts/{post_id}/comments",
            {"body": "Ще відповідь", "parent_id": reply_id})
        self.assertEqual(json.loads(body)["parent_id"], root_id)
        # Чужий/неіснуючий батько — відмова
        status, _, _ = author.post_json(
            f"/posts/{post_id}/comments",
            {"body": "Сирота", "parent_id": 999999})
        self.assertEqual(status, 404)
        # Сторінка коментарів: гілка з відступом і форма відповіді
        _, _, body = guest_user.request("GET", f"/posts/{post_id}/comments")
        self.assertIn('data-depth="1"', body)
        self.assertIn('name="parent_id"', body)
        self.assertLess(body.index("Перший коментар"),
                        body.index("Відповідь у гілці"))


    def test_group_chats(self):
        owner, _ = self.register("chat_owner", "Власник")
        friend, _ = self.register("chat_friend", "Друг")
        outsider, _ = self.register("chat_outsider", "Чужий")
        status, _, body = owner.post_json("/chats", {
            "title": "Команда Orysa", "usernames": "chat_friend"})
        self.assertEqual(status, 201, body)
        chat_id = json.loads(body)["id"]
        # Чужий не бачить і не пише
        status, _, _ = outsider.request("GET", f"/chats/{chat_id}")
        self.assertEqual(status, 404)
        status, _, _ = outsider.post_json(
            f"/chats/{chat_id}/messages", {"body": "Я тут зайвий"})
        self.assertEqual(status, 404)
        # Учасники спілкуються; список чатів і непрочитані
        status, _, _ = owner.post_json(
            f"/chats/{chat_id}/messages", {"body": "Привіт, командо!"})
        self.assertEqual(status, 201)
        _, _, body = friend.request("GET", "/messages")
        self.assertIn("Команда Orysa", body)
        _, _, body = friend.request("GET", f"/chats/{chat_id}")
        self.assertIn("Привіт, командо!", body)
        friend.post_json(f"/chats/{chat_id}/messages",
                         {"body": "Привіт!"})
        # Власник додає учасника, не власник — ні
        status, _, _ = friend.post_json(
            f"/chats/{chat_id}/members", {"username": "chat_outsider"})
        self.assertEqual(status, 403)
        status, _, _ = owner.post_json(
            f"/chats/{chat_id}/members", {"username": "chat_outsider"})
        self.assertEqual(status, 200)
        _, _, body = outsider.request("GET", f"/chats/{chat_id}")
        self.assertIn("Привіт, командо!", body)
        # Власник іде — власність переходить найдавнішому учаснику
        owner.post_json(f"/chats/{chat_id}/leave")
        with sqlite3.connect(self.db_path) as conn:
            new_owner = conn.execute(
                "SELECT u.username FROM chat_groups c"
                " JOIN users u ON u.id = c.owner_id WHERE c.id = ?",
                (chat_id,)).fetchone()[0]
        self.assertEqual(new_owner, "chat_friend")


    def test_inbox_favorites(self):
        owner, _ = self.register("fav_owner", "Host")
        friend, _ = self.register("fav_peer", "Reader")
        stranger, _ = self.register("fav_out", "Guest")
        endpoint = "/messages/favorites/set"
        self.assertEqual(owner.post_json("/messages/fav_peer", {"body": "Привіт"})[0], 201)
        def listing(c):
            return c.request("GET", "/messages")[2]
        initial = listing(friend)
        peer = int(re.search(r'data-inbox-id="(\d+)"', initial)[1])
        direct = dict(kind="direct", target=peer, selected=True)
        self.assertEqual(friend.request("POST", endpoint, json_body=direct)[0], 403)
        self.assertEqual(friend.post_json(endpoint, dict(direct, selected=1))[0], 400)
        self.assertEqual(stranger.post_json(endpoint, direct)[0], 404)
        for _ in range(2):
            self.assertEqual(friend.post_json(endpoint, direct)[0], 200)
        starred = listing(friend)
        self.assertNotEqual(re.search('data-snapshot="([^"]+)"', initial)[1],
                            re.search('data-snapshot="([^"]+)"', starred)[1])
        self.assertIn('data-starred="1"', starred)
        self.assertNotIn('data-starred="1"', listing(owner))
        self.assertEqual(friend.post_json(endpoint, dict(direct, selected=False))[0], 200)
        self.assertNotIn('data-starred="1"', listing(friend))
        for kind in ("group", "channel"):
            code, _, body = owner.post_json("/chats", {"title": "Club", "kind": kind, "usernames": "fav_peer"})
            self.assertEqual(code, 201)
            chat = json.loads(body)["id"]
            req = dict(kind="group", target=chat, selected=True)
            self.assertEqual(stranger.post_json(endpoint, req)[0], 404)
            self.assertEqual(friend.post_json(endpoint, req)[0], 200)
            self.assertIn('data-starred="1"', listing(friend))
            self.assertEqual(friend.post_json(f"/chats/{chat}/leave", {})[0], 200)
            self.assertEqual(friend.post_json(endpoint, req)[0], 404)
            with sqlite3.connect(self.db_path) as db:
                self.assertFalse(db.execute("SELECT 1 FROM inbox_favorites WHERE chat_id=?", (chat,)).fetchone())
        self.assertEqual(friend.post_json("/users/fav_owner/block")[0], 200)
        self.assertEqual(friend.post_json(endpoint, direct)[0], 404)

    def test_group_inbox_preview(self):
        owner, _ = self.register("preview_host", "Ведуча")
        friend, _ = self.register("preview_peer", "Читач")
        outsider, _ = self.register("preview_out", "Гість")

        def create(kind):
            code, _, body = owner.post_json("/chats", {
                "title": "Клуб " + kind, "kind": kind, "usernames": "preview_peer"})
            self.assertEqual(code, 201, body)
            return "/chats/" + str(json.loads(body)["id"])

        def row(client, path):
            code, _, html = client.request("GET", "/messages")
            self.assertEqual(code, 200)
            return html.split(f'href="{path}"', 1)[1].split("</a>", 1)[0]

        group, channel = create("group"), create("channel")
        self.assertIn("Учасників · 2", row(friend, group))
        self.assertIn("Канал · 2", row(friend, channel))
        text = "**Зустріч** <літня> ||" + "таємниця " * 20 + "|| о 18"
        self.assertEqual(owner.post_json(group + "/messages", {"body": text})[0], 201)
        code, _, body = owner.post_json(group + "/topics", {"title": "Плани"})
        self.assertEqual(code, 201, body)
        self.assertEqual(owner.post_json(group + "/messages", {
            "topic": json.loads(body)["topic"], "body": "Тільки для теми"})[0], 201)
        preview = row(friend, group)
        self.assertIn('class="muted dialog-preview">Ведуча · Зустріч &lt;літня&gt; ••• о 18', preview)
        self.assertNotIn("таємниця", preview)
        self.assertNotIn("Тільки для теми", preview)
        self.assertRegex(preview, r'class="dialog-side"><span class="muted">[^<]+</span><span class="badge">2</span>')
        self.assertIn("Ви · Зустріч", row(owner, group))
        self.assertEqual(owner.post_json(channel + "/messages", {"body": "Випуск дня"})[0], 201)
        post = row(friend, channel)
        self.assertIn('data-reader="1"', post)
        self.assertIn('class="muted dialog-preview">Випуск дня</span>', post)
        self.assertNotIn("Ведуча", post)
        self.assertNotIn("preview_host", post)
        self.assertEqual(owner.post_json(group + "/commands", {
            "command": "brief", "label": "Довідка", "response": "План дня"})[0], 200)
        self.assertEqual(friend.post_json(group + "/messages", {"body": "/brief"})[0], 201)
        self.assertIn("Бот · Довідка · План дня", row(owner, group))
        _, _, html = outsider.request("GET", "/messages")
        for private in ("Клуб group", "Клуб channel", "План дня", "Випуск дня"):
            self.assertNotIn(private, html)

    def test_rss_and_api_tokens(self):
        author, _ = self.register("rss_author", "Автор RSS")
        author.post_json("/posts", {"body": "Допис для RSS #новини"})
        author.post_json("/posts", {"body": "Чернетка не в RSS",
                                    "status": "draft"})
        guest = Client(self.port)
        status, headers, body = guest.request("GET", "/feed.xml")
        self.assertEqual(status, 200)
        self.assertIn("application/rss+xml", headers["content-type"][0])
        self.assertIn("Допис для RSS", body)
        self.assertNotIn("Чернетка не в RSS", body)
        _, _, body = guest.request("GET", "/profile/rss_author/feed.xml")
        self.assertIn("Допис для RSS", body)
        _, _, body = guest.request(
            "GET", "/tags/" + urllib.parse.quote("новини") + "/feed.xml")
        self.assertIn("Допис для RSS", body)
        # API-токен read: читає following-стрічку як автор, писати не може
        status, _, body = author.post_json("/settings/api-tokens", {
            "name": "Тест", "scope": "read"})
        self.assertEqual(status, 201, body)
        token = json.loads(body)["token"]
        self.assertTrue(token.startswith("orysa_"))
        api = Client(self.port)
        status, _, body = api.request(
            "GET", "/api/feed?mode=following",
            headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(status, 200, body)
        status, _, _ = api.request(
            "POST", "/posts", json_body={"body": "Через read-токен"},
            headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(status, 401)
        # Write-токен публікує без CSRF; відкликання вбиває доступ
        _, _, body = author.post_json("/settings/api-tokens", {
            "name": "Письменник", "scope": "write"})
        write_token = json.loads(body)["token"]
        write_id = json.loads(body)["id"]
        status, _, body = api.request(
            "POST", "/posts", json_body={"body": "Через API"},
            headers={"Authorization": f"Bearer {write_token}"})
        self.assertEqual(status, 201, body)
        author.post_json(f"/settings/api-tokens/{write_id}/revoke")
        status, _, _ = api.request(
            "POST", "/posts", json_body={"body": "Після відкликання"},
            headers={"Authorization": f"Bearer {write_token}"})
        self.assertEqual(status, 401)


    def test_contest_finalization(self):
        from datetime import datetime, timedelta, timezone
        owner, _ = self.register("contest_owner", "Власник")
        rival, _ = self.register("contest_rival", "Суперник")
        voter, _ = self.register("contest_voter", "Виборець")
        owner.post_json("/groups", {"name": "Стиль", "slug": "styl-contest"})
        rival.post_json("/groups/styl-contest/join")
        voter.post_json("/groups/styl-contest/join")
        starts = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        ends = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        status, _, body = owner.post_json("/groups/styl-contest/events", {
            "kind": "contest", "title": "Найкращий образ",
            "starts_at": starts, "ends_at": ends})
        self.assertEqual(status, 201, body)
        event_id = json.loads(body)["id"]
        owner.post_json(f"/events/{event_id}/enter")
        rival.post_json(f"/events/{event_id}/enter")
        with sqlite3.connect(self.db_path) as conn:
            entries = dict(conn.execute(
                "SELECT u.username, ce.id FROM contest_entries ce"
                " JOIN users u ON u.id = ce.user_id WHERE ce.event_id = ?",
                (event_id,)).fetchall())
        voter.post_json(f"/contest-entries/{entries['contest_rival']}/vote")
        # Дедлайн минув — сторінка спільноти фіналізує турнір
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE group_events SET ends_at = ? WHERE id = ?",
                         ((datetime.now(timezone.utc)
                           - timedelta(minutes=1)).isoformat(), event_id))
        _, _, body = owner.request("GET", "/groups/styl-contest")
        self.assertIn("Переможець", body)
        self.assertIn("Суперник", body)
        with sqlite3.connect(self.db_path) as conn:
            status_row = conn.execute(
                "SELECT status, winner_entry_id FROM group_events"
                " WHERE id = ?", (event_id,)).fetchone()
            crates = conn.execute(
                "SELECT COUNT(*) FROM crates c JOIN users u"
                " ON u.id = c.user_id WHERE u.username = 'contest_rival'"
                " AND c.source = 'contest_win'").fetchone()[0]
        self.assertEqual(status_row[0], "finished")
        self.assertEqual(status_row[1], entries["contest_rival"])
        self.assertEqual(crates, 1)
        # Після фіналу: ні заявок, ні голосів; повторна фіналізація без дублів
        status, _, _ = voter.post_json(f"/events/{event_id}/enter")
        self.assertEqual(status, 400)
        status, _, _ = voter.post_json(
            f"/contest-entries/{entries['contest_owner']}/vote")
        self.assertEqual(status, 400)
        owner.request("GET", "/groups/styl-contest")
        with sqlite3.connect(self.db_path) as conn:
            crates = conn.execute(
                "SELECT COUNT(*) FROM crates WHERE source = 'contest_win'"
            ).fetchone()[0]
        self.assertEqual(crates, 1)


    def test_search_tabs_suggest_and_things(self):
        brand, _ = self.register("search_brand", "Бренд Пошуку")
        brand.post_json("/settings/business", {
            "is_business": "1", "business_name": "Кросівки Пошук",
            "business_category": "Взуття"})
        brand.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers",
            "title": "Кросівки Пошук Air", "edition_size": 10,
            "price_coins": 50})
        brand.post_json("/posts", {"body": "Нові кросівки вже тут"})
        guest = Client(self.port)
        # Автодоповнення: людина, річ бренду
        status, _, body = guest.request(
            "GET", "/api/search/suggest?q=" +
            urllib.parse.quote("кросівки"))
        self.assertEqual(status, 200, body)
        types = {item["type"]
                 for item in json.loads(body)["suggestions"]}
        self.assertIn("thing", types)
        _, _, body = guest.request("GET", "/api/search/suggest?q=search_br")
        labels = [i["label"] for i in json.loads(body)["suggestions"]]
        self.assertIn("@search_brand", labels)
        # Вкладки: речі окремо від дописів
        _, _, body = guest.request(
            "GET", "/search?q=" + urllib.parse.quote("кросівки") +
            "&tab=things")
        self.assertIn("Кросівки Пошук Air", body)
        self.assertNotIn("Нові кросівки вже тут", body)
        _, _, body = guest.request(
            "GET", "/search?q=" + urllib.parse.quote("кросівки") +
            "&tab=posts")
        self.assertIn("Нові кросівки вже тут", body)
        # Намір @username відкриває вкладку людей
        _, _, body = guest.request("GET", "/search?q=%40search_brand")
        self.assertIn("Бренд Пошуку", body)


    def test_analytics_events_and_owner_metrics(self):
        author, _ = self.register("metrics_author", "Автор")
        teen = Client(self.port)
        teen.request("POST", "/register", data={
            "username": "metrics_teen", "display_name": "Підліток",
            "password": "password123", "date_of_birth": "2011-01-01",
            "rules_accepted": "1"})
        _, _, body = author.post_json("/posts", {"body": "Метрики!"})
        post_id = json.loads(body)["id"]
        author.post_json(f"/posts/{post_id}/bookmark")
        author.post_json(f"/posts/{post_id}/bookmark")  # toggle off/on
        author.post_json(f"/posts/{post_id}/bookmark")
        with sqlite3.connect(self.db_path) as conn:
            events = dict(conn.execute(
                "SELECT event, COUNT(*) FROM analytics_events"
                " GROUP BY event").fetchall())
            teen_events = conn.execute(
                "SELECT COUNT(*) FROM analytics_events e"
                " JOIN users u ON u.id = e.user_id"
                " WHERE u.username = 'metrics_teen'").fetchone()[0]
        self.assertEqual(events.get("post_created"), 1)
        # Дедуплікація: збереження одного допису рахується один раз
        self.assertEqual(events.get("meaningful_action"), 2)  # create+save
        # Жодного профілювання неповнолітніх
        self.assertEqual(teen_events, 0)
        # Дашборд лише адміну
        status, _, _ = author.request("GET", "/owner/metrics")
        self.assertEqual(status, 403)
        admin, _ = self.register("metrics_admin", "Оператор")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1"
                         " WHERE username = 'metrics_admin'")
        status, _, body = admin.request("GET", "/owner/metrics")
        self.assertEqual(status, 200, body)
        self.assertIn("WMEU", body)
        self.assertIn("Анти-метрики", body)


    def test_denormalized_counters(self):
        author, _ = self.register("counter_author", "Автор")
        fan, _ = self.register("counter_fan", "Фан")
        _, _, body = author.post_json("/posts", {"body": "Лічильники"})
        post_id = json.loads(body)["id"]
        fan.post_json("/users/counter_author/follow")
        fan.post_json(f"/posts/{post_id}/like")
        fan.post_json(f"/posts/{post_id}/comments", {"body": "Коментар"})
        with sqlite3.connect(self.db_path) as conn:
            post = conn.execute(
                "SELECT like_count, comment_count FROM posts WHERE id = ?",
                (post_id,)).fetchone()
            user = conn.execute(
                "SELECT follower_count, following_count FROM users"
                " WHERE username = 'counter_author'").fetchone()
        self.assertEqual(post, (1, 1))
        self.assertEqual(user, (1, 0))
        # Зняття теж рахується тригерами
        fan.post_json(f"/posts/{post_id}/like")
        fan.post_json("/users/counter_author/follow")
        with sqlite3.connect(self.db_path) as conn:
            post = conn.execute(
                "SELECT like_count FROM posts WHERE id = ?",
                (post_id,)).fetchone()
            user = conn.execute(
                "SELECT follower_count FROM users"
                " WHERE username = 'counter_author'").fetchone()
        self.assertEqual(post[0], 0)
        self.assertEqual(user[0], 0)
        # Стрічка показує лічильник без підзапитів
        _, _, body = fan.request("GET", "/api/feed")
        self.assertEqual(json.loads(body)["posts"][0]["like_count"], 0)


    def test_notification_classes_quiet_hours_bundling(self):
        author, _ = self.register("notif2_author", "Автор")
        fan1, _ = self.register("notif2_fan1", "Фан Один")
        fan2, _ = self.register("notif2_fan2", "Фан Два")
        _, _, body = author.post_json("/posts", {"body": "Сповіщення"})
        post_id = json.loads(body)["id"]
        # Push-підписка автора (тестова) + тихі години вимкнено
        with sqlite3.connect(self.db_path) as conn:
            author_id = conn.execute(
                "SELECT id FROM users WHERE username = 'notif2_author'"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO push_subscriptions (user_id, endpoint,"
                " p256dh, auth, created_at) VALUES (?, 'https://push.test/x',"
                " 'k', 'a', '2026-01-01')", (author_id,))
            conn.execute(
                "INSERT INTO user_prefs (user_id, quiet_start, quiet_end)"
                " VALUES (?, 0, 0) ON CONFLICT(user_id) DO UPDATE SET"
                " quiet_start = 0, quiet_end = 0", (author_id,))
        # P2 лайк: пуш типово вимкнений, сповіщення в застосунку є
        fan1.post_json(f"/posts/{post_id}/like")
        fan2.post_json(f"/posts/{post_id}/like")
        with sqlite3.connect(self.db_path) as conn:
            pushes = conn.execute(
                "SELECT COUNT(*) FROM push_outbox WHERE user_id = ?",
                (author_id,)).fetchone()[0]
        self.assertEqual(pushes, 0)
        # Бандлінг: один рядок «і ще 1 людей»
        _, _, body = author.request("GET", "/notifications")
        self.assertIn("і ще 1 людей", body)
        # P1 повідомлення: пуш у черзі
        fan1.post_json("/messages/notif2_author", {"body": "Привіт!"})
        with sqlite3.connect(self.db_path) as conn:
            pushes = conn.execute(
                "SELECT kind FROM push_outbox WHERE user_id = ?",
                (author_id,)).fetchall()
        self.assertEqual([p[0] for p in pushes], ["message"])
        # Тихі години на весь день: пушів немає
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE user_prefs SET quiet_start = 0, quiet_end = 24"
                " WHERE user_id = ?", (author_id,))
        fan2.post_json("/messages/notif2_author", {"body": "Тихо?"})
        with sqlite3.connect(self.db_path) as conn:
            pushes = conn.execute(
                "SELECT COUNT(*) FROM push_outbox WHERE user_id = ?",
                (author_id,)).fetchone()[0]
        self.assertEqual(pushes, 1)


    def test_i18n_all_locales_full_coverage(self):
        import i18n as i18n_module
        self.assertEqual(len(i18n_module.LOCALES), 40)
        for code, (_name, _dir, strings) in i18n_module.LOCALES.items():
            self.assertEqual(len(strings), 100, code)
            self.assertTrue(all(strings.values()), code)


    def test_community_cover_rechecks_access(self):
        from shutil import which
        if which("ffmpeg") is None:
            self.skipTest("ffmpeg required for still-image decoding")
        owner, _ = self.register("group_cover", "Група")
        member, _ = self.register("cover_member", "Учасник")
        guest = Client(self.port)
        teen = Client(self.port)
        self.assertEqual(teen.request("POST", "/register", data={
            "username": "cover_teen", "display_name": "Підліток", "password": "secret-password",
            "date_of_birth": "2012-01-01", "rules_accepted": "1"})[0], 303)
        photo = (social_app.STATIC_DIR / "arrival-wide.webp").read_bytes()
        status, _, body = owner.post_multipart(
            "/groups", {"name": "Cover"}, "cover", "photo.webp", photo, "image/webp")
        self.assertEqual(status, 201, body)
        path = "/groups/cover"
        page = owner.request("GET", path)[2]
        url = re.search(r'/groups/cover/cover/[0-9a-f]{32}\.jpg', page).group(0)
        status, headers, _ = guest.request("GET", url)
        self.assertEqual(status, 200)
        self.assertIn("no-store", headers["cache-control"][0])
        self.assertEqual(teen.request("GET", url)[0], 404)
        self.assertEqual(member.post_json(path + "/join")[0], 200)
        self.assertEqual(owner.post_json(path + "/settings", {"privacy": "private"})[0], 200)
        self.assertEqual(guest.request("GET", url)[0], 404)
        self.assertEqual(member.request("GET", url)[0], 200)
        self.assertEqual(member.post_json(path + "/settings", {"remove_cover": "1"})[0], 403)
        self.assertEqual(owner.post_json("/users/cover_member/block")[0], 200)
        self.assertEqual(member.request("GET", url)[0], 404)
        self.assertEqual(owner.post_json(path + "/settings", {"description": "Зміна"})[0], 200)
        self.assertEqual(guest.request("GET", url)[0], 404)
        self.assertEqual(owner.request("GET", url)[0], 200)
        self.assertEqual(owner.post_json(path + "/settings", {"remove_cover": "1"})[0], 200)
        self.assertEqual(owner.request("GET", url)[0], 404)

    def test_community_privacy_roles_rules(self):
        owner, _ = self.register("comm_owner", "Власник")
        member, _ = self.register("comm_member", "Учасник")
        outsider, _ = self.register("comm_outsider", "Чужий")
        owner.post_json("/groups", {"name": "Закритий клуб",
                                    "slug": "closed-club"})
        member.post_json("/groups/closed-club/join")
        status, _, body = owner.post_json("/groups/closed-club/settings", {
            "privacy": "private", "rules": "Без спаму й образ.",
            "description": "Клуб своїх"})
        self.assertEqual(status, 200, body)
        # Чужий бачить правила, але не дописи; вступ — за запитом
        owner.post_json("/posts", {"body": "Секрет клубу",
                                   "group_slug": "closed-club"})
        _, _, body = outsider.request("GET", "/groups/closed-club")
        self.assertIn("Без спаму", body)
        self.assertNotIn("Секрет клубу", body)
        status, _, body = outsider.post_json("/groups/closed-club/join")
        self.assertTrue(json.loads(body)["requested"])
        with sqlite3.connect(self.db_path) as conn:
            outsider_id = conn.execute(
                "SELECT id FROM users WHERE username = 'comm_outsider'"
            ).fetchone()[0]
        # Учасник не схвалює, власник схвалює
        status, _, _ = member.post_json(
            f"/groups/closed-club/requests/{outsider_id}/approve")
        self.assertEqual(status, 403)
        status, _, _ = owner.post_json(
            f"/groups/closed-club/requests/{outsider_id}/approve")
        self.assertEqual(status, 200)
        _, _, body = outsider.request("GET", "/groups/closed-club")
        self.assertIn("Секрет клубу", body)
        # Модератор може видаляти дописи спільноти
        owner.post_json("/groups/closed-club/members/comm_member/promote")
        _, _, body = outsider.post_json("/posts", {
            "body": "Спам у клубі", "group_slug": "closed-club"})
        spam_id = json.loads(body)["id"]
        status, _, body = member.post_json(f"/posts/{spam_id}/delete")
        self.assertEqual(status, 200, body)
        self.assertTrue(json.loads(body)["moderated"])


    def test_brand_cabinet_registry_phygital(self):
        from datetime import datetime, timedelta, timezone
        brand, _ = self.register("cabinet_brand", "Бренд")
        buyer, _ = self.register("cabinet_buyer", "Покупець")
        brand.post_json("/settings/business", {
            "is_business": "1", "business_name": "Cabinet Co",
            "business_category": "Одяг"})
        future = (datetime.now(timezone.utc)
                  + timedelta(days=3)).isoformat()
        _, _, body = brand.post_json("/marketplace/editions", {
            "field": "top", "value": "hoodie", "title": "Худі Cabinet",
            "edition_size": 5, "price_coins": 40,
            "release_at": future})
        edition_id = json.loads(body)["id"]
        # До дропу купити не можна; реєстр показує дату без тиску
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO wallets (user_id, balance) SELECT id, 500"
                " FROM users WHERE username = 'cabinet_buyer'"
                " ON CONFLICT(user_id) DO UPDATE SET balance = 500")
        status, _, _ = buyer.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 400)
        _, _, body = Client(self.port).request("GET", "/registry")
        self.assertIn("Худі Cabinet", body)
        self.assertIn("0/5", body)
        # QR-коди: бренд генерує, покупець активує один раз
        status, _, body = brand.post_json(
            f"/brand/editions/{edition_id}/codes", {"count": 2})
        self.assertEqual(status, 201, body)
        codes = json.loads(body)["codes"]
        status, _, body = buyer.post_json("/phygital/redeem",
                                          {"code": codes[0]})
        self.assertEqual(status, 201, body)
        self.assertEqual(json.loads(body)["serial"], 1)
        status, _, _ = buyer.post_json("/phygital/redeem",
                                       {"code": codes[0]})
        self.assertEqual(status, 400)
        # Кабінет і звіт
        status, _, body = brand.request("GET", "/brand")
        self.assertEqual(status, 200)
        self.assertIn("Кабінет бренду", body)
        status, _, body = brand.request("GET", "/brand/report.json")
        report = json.loads(body)
        self.assertEqual(report["editions"][0]["minted"], 1)
        status, _, _ = buyer.request("GET", "/brand")
        self.assertEqual(status, 403)


    def test_wallet_ledger_and_finance(self):
        import pricing as pricing_module
        self.assertLess(pricing_module.price_for("orysa_plus_month", "UA"),
                        pricing_module.price_for("orysa_plus_month", "US"))
        self.assertEqual(
            pricing_module.price_for("orysa_plus_month", "US"), 4.99)
        user, _ = self.register("wallet_user", "Гаманець")
        user.post_json("/posts", {"body": "Монети за допис"})
        status, _, body = user.request("GET", "/wallet")
        self.assertEqual(status, 200)
        self.assertIn("Ledger-звірка", body)
        self.assertIn("баланс дорівнює сумі записів", body)
        status, _, _ = user.request("GET", "/owner/finance")
        self.assertEqual(status, 403)
        admin, _ = self.register("finance_admin", "Оператор")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_admin = 1"
                         " WHERE username = 'finance_admin'")
        status, _, body = admin.request("GET", "/owner/finance")
        self.assertEqual(status, 200, body)
        self.assertIn("драбина цін", body)
        self.assertIn("UA", body)


    def test_dark_brand_theme_and_avatar_poster(self):
        client = Client(self.port)
        _, _, body = client.request("GET", "/")
        self.assertIn('data-theme="dark"', body)
        _, _, js = client.request("GET", "/static/app.js")
        self.assertIn("makeAvatarPoster", js)
        hero = (Path(__file__).resolve().parent.parent
                / "static" / "avatar3d.js").read_text(encoding="utf-8")
        self.assertIn("webglcontextlost", hero)
        _, _, css = client.request("GET", "/static/styles.css")
        self.assertIn(".avatar-poster", css)
        self.assertIn(':root[data-theme="system"]', css)


    def test_trends_unique_people_and_tag_follow(self):
        spammer, _ = self.register("trend_spammer", "Спам")
        for i in range(6):
            spammer.post_json("/posts", {"body": f"#накрутка {i}"})
        a, _ = self.register("trend_a", "А")
        b, _ = self.register("trend_b", "Б")
        a.post_json("/posts", {"body": "#справжня тема"})
        b.post_json("/posts", {"body": "#справжня ще"})
        # Агрегати трендів оновлює офлайн-скрипт, не GET: явний refresh.
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            social_app.SocialHandler.refresh_trend_aggregates(conn)
        _, _, body = a.request("GET", "/trending")
        self.assertIn("Як рахуються тренди", body)
        self.assertLess(body.index("#справжня"), body.index("#накрутка")
                        if "#накрутка" in body else len(body))
        status, _, body = a.post_json("/tags/" + urllib.parse.quote("справжня") + "/follow")
        self.assertTrue(json.loads(body)["following"])
        _, _, body = a.request("GET", "/tags/" + urllib.parse.quote("справжня"))
        self.assertIn("Відписатися від теми", body)
        status, _, body = a.post_json("/tags/" + urllib.parse.quote("справжня") + "/follow")
        self.assertFalse(json.loads(body)["following"])


    def test_redesign_tokens_and_profile_alias(self):
        client = Client(self.port)
        _, _, css = client.request("GET", "/static/styles.css")
        self.assertIn("--bg: #12101A", css)
        self.assertIn("--dawn: #FF9E7A", css)
        self.assertNotIn("#22d3ee", css.lower())
        self.assertIn(".ring-story", css)
        self.assertIn("--ease-pulse", css)
        user, _ = self.register("alias_user", "Аліас")
        status, headers, _ = client.request("GET", "/u/alias_user")
        self.assertEqual(status, 303)
        self.assertIn("/profile/alias_user", headers.get("location", ""))
        _, _, body = user.request("GET", "/")
        self.assertIn('class="logo"', body)
        self.assertIn("<svg", body)

    def test_realistic_hero_avatar(self):
        user, _ = self.register("hero_user", "Герой")
        status, _, body = user.request("GET", "/avatar")
        self.assertEqual(status, 200)
        self.assertIn('data-avatar-hero="1"', body)
        status, _, js = user.request("GET", "/static/app.js")
        self.assertIn("/static/avatar3d.js", js)
        self.assertIn("viewer.setConfig({ ...(editorConfig || cfg) })", js)
        status, _, avatar_js = user.request("GET", "/static/avatar3d.js")
        self.assertEqual(status, 200)
        for marker in ("setConfig", "body-female", "body-male",
                       "hair-long", "top-hoodie", "bottoms-skirt",
                       "shoes-boots", "top_color", "bottom_color"):
            self.assertIn(marker, avatar_js)
        for name, budget in [("body-female", 1_000_000), ("body-male", 1_000_000),
                             ("hair-long", 400_000), ("top-hoodie", 200_000),
                             ("bottoms-skirt", 200_000),
                             ("shoes-boots", 200_000)]:
            status, headers, data = user.request(
                "GET", f"/static/models/{name}.glb")
            self.assertEqual(status, 200, name)
            self.assertTrue(data.startswith("glTF"), name)
            self.assertLessEqual(len(data.encode("latin1", "ignore"))
                                 if isinstance(data, str) else len(data),
                                 budget * 2, name)
        status, _, _ = user.request("GET", "/static/models/../app.py")
        self.assertEqual(status, 404)

    def test_api_v1_me_user_post_like_idempotent(self):
        author, _ = self.register("api_v1_author", "API автор")
        fan, _ = self.register("api_v1_fan", "API фан")
        author.post_json("/posts", {"body": "API допис"})
        _, _, body = fan.request("GET", "/api/v1/me")
        self.assertEqual(json.loads(body)["data"]["username"], "api_v1_fan")
        _, _, body = fan.request("GET", "/api/v1/users/api_v1_author")
        self.assertEqual(json.loads(body)["data"]["display_name"], "API автор")
        _, _, body = fan.request("GET", "/api/v1/feed?limit=5")
        post = next(p for p in json.loads(body)["data"]
                    if p["body"] == "API допис")
        _, _, body = fan.request("GET", f"/api/v1/posts/{post['id']}")
        self.assertEqual(json.loads(body)["data"]["id"], post["id"])
        headers = {"Idempotency-Key": "like-1",
                   "X-CSRF-Token": fan.csrf()}
        _, _, first = fan.request(
            "POST", f"/api/v1/posts/{post['id']}/like",
            json_body={}, headers=headers)
        _, _, second = fan.request(
            "POST", f"/api/v1/posts/{post['id']}/like",
            json_body={}, headers=headers)
        self.assertEqual(json.loads(first), json.loads(second))
        self.assertTrue(json.loads(first)["data"]["liked"])
        status, _, body = Client(self.port).request("GET", "/api/v1/me")
        self.assertEqual(status, 401)
        self.assertIn("problem", body)

    def test_community_channels_and_scene(self):
        owner, _ = self.register("channel_owner", "Власниця каналів")
        status, _, body = owner.post_json("/groups", {"name": "Канали тест"})
        slug = json.loads(body)["slug"]
        status, _, _ = owner.request(
            "POST", f"/groups/{slug}/channels",
            {"csrf_token": owner.csrf(), "name": "образи", "kind": "looks"})
        self.assertIn(status, (200, 302, 303))
        _, _, body = owner.request("GET", f"/groups/{slug}")
        self.assertIn("Сцена спільноти", body)
        self.assertIn("Канали", body)
        import re as _re
        channel_id = _re.search(rf"/groups/{slug}/channels/(\d+)", body).group(1)
        status, _, _ = owner.request(
            "POST", f"/groups/{slug}/channels/{channel_id}/messages",
            {"csrf_token": owner.csrf(), "body": "Перший образ каналу"})
        self.assertIn(status, (200, 302, 303))
        _, _, body = owner.request(
            "GET", f"/groups/{slug}/channels/{channel_id}")
        self.assertIn("Перший образ каналу", body)

    def test_accessibility_live_fixes(self):
        client, _ = self.register("a11y_live_user", "Доступність")
        _, _, watch = client.request("GET", "/watch")
        self.assertIn('<h1 class="visually-hidden">', watch)
        self.assertIn('aria-current="page"', watch)
        self.assertIn('aria-live="polite"', watch)
        _, _, shop = client.request("GET", "/shop")
        # Shop is a child of Search. Only exact destinations get aria-current=page.
        self.assertIn('href="/search" aria-current="location"', shop)
        self.assertNotIn('href="/search" aria-current="page"', shop)
        guest = Client(self.port)
        _, _, home = guest.request("GET", "/?feed=all")
        self.assertLess(home.index("<h1"), home.index("<h2"))
        _, _, js = client.request("GET", "/static/app.js")
        self.assertIn("aria-invalid", js)
        self.assertIn("alertBox.focus()", js)
        _, _, css = client.request("GET", "/static/styles.css")
        self.assertIn("min-height:44px", css)
        self.assertIn("::selection", css)
        self.assertIn("@media print", css)

    def test_creator_studio_edit_graph(self):
        author, _ = self.register("studio_author", "Автор")
        other, _ = self.register("studio_other", "Інший")
        author.post_json("/posts", {"body": "Відео для студії"})
        status, _, body = author.request("GET", "/studio")
        self.assertEqual(status, 200)
        self.assertIn("Студія автора", body)
        import re as _re
        post_id = _re.search(r"/studio/edit/(\d+)", body).group(1)
        status, _, _ = author.request(
            "POST", f"/studio/edit/{post_id}",
            {"csrf_token": author.csrf(), "trim_start": "1", "trim_end": "9",
             "cover_at": "2", "captions": "Привіт", "ai_label": "1"})
        self.assertIn(status, (200, 302, 303))
        _, _, body = author.request("GET", "/studio")
        self.assertIn("Привіт", body)
        status, _, _ = other.request(
            "POST", f"/studio/edit/{post_id}",
            {"csrf_token": other.csrf(), "trim_start": "0"})
        self.assertEqual(status, 404)

    def test_studio_edit_applies_in_feed(self):
        author, _ = self.register("edit_apply", "Монтажер")
        mp4 = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
               + b"\x00" * 64)
        author.post_multipart(
            "/posts", {"body": "Кліп", "image_alt": "кліп"},
            file_field="image", filename="clip.mp4", file_bytes=mp4,
            file_type="video/mp4")
        import re as _re
        _, _, body = author.request("GET", "/studio")
        post_id = _re.search(r"/studio/edit/(\d+)", body).group(1)
        author.request("POST", f"/studio/edit/{post_id}", {
            "csrf_token": author.csrf(), "trim_start": "1.5",
            "trim_end": "8", "speed": "1.5", "filter": "dawn",
            "avatar_overlay": "1", "overlay_pos": "bl",
            "text_overlay": "Світанок <b>Orysa</b>"})
        _, _, body = author.request("GET", "/")
        self.assertIn('data-trim-start="1.5"', body)
        self.assertIn('data-trim-end="8.0"', body)
        self.assertIn('data-speed="1.5"', body)
        self.assertIn("filter-dawn", body)
        self.assertIn("video-avatar-overlay pos-bl", body)
        self.assertIn("Світанок &lt;b&gt;Orysa&lt;/b&gt;", body)
        # Невалідні значення не потрапляють у граф.
        author.request("POST", f"/studio/edit/{post_id}", {
            "csrf_token": author.csrf(), "speed": "99",
            "filter": "evil", "overlay_pos": "xx"})
        _, _, body = author.request("GET", "/")
        self.assertNotIn("filter-evil", body)
        self.assertNotIn('data-speed="99', body)

    def test_composer_filter_shows_on_the_video(self):
        author, _ = self.register("clip_grade", "Колір")
        mp4 = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2" + b"\x00" * 64)
        author.post_multipart(
            "/posts", {"body": "Нічний кліп", "image_alt": "ніч", "video_filter": "night"},
            file_field="image", filename="night.mp4", file_bytes=mp4, file_type="video/mp4")
        _, _, feed = author.request("GET", "/")
        self.assertIn("filter-night", feed)
        self.assertIn('id="grade-night"', feed)
        author.post_multipart(
            "/posts", {"body": "Звичайний кліп", "image_alt": "кліп", "video_filter": "evil"},
            file_field="image", filename="plain.mp4", file_bytes=mp4, file_type="video/mp4")
        _, _, feed = author.request("GET", "/")
        self.assertNotIn("filter-evil", feed)
        _, _, studio = author.request("GET", "/studio")
        self.assertIn("Вицвілий", studio)
        _, _, editor = author.request("GET", "/static/local-video.js")
        self.assertIn("video-filters", editor)
        self.assertIn("url(#grade-night)", editor)

    def test_hdr_video_is_rejected(self):
        from tests.test_hdr import nclx
        author, _ = self.register("hdr_author", "Світло")
        status, _, body = author.post_multipart(
            "/posts", {"body": "HDR", "image_alt": "hdr"},
            file_field="image", filename="hdr.mp4",
            file_bytes=nclx(16, 9), file_type="video/mp4")
        self.assertEqual(status, 400)
        self.assertIn("PQ", body)
        status, _, body = author.post_multipart(
            "/posts", {"body": "SDR", "image_alt": "sdr"},
            file_field="image", filename="sdr.mp4",
            file_bytes=nclx(1, 1), file_type="video/mp4")
        self.assertIn(status, (200, 201, 302, 303))

    def test_public_edit_templates(self):
        author, _ = self.register("tpl_author", "Шаблонер")
        guest, _ = self.register("tpl_guest", "Гість")
        author.post_json("/posts", {"body": "Кліп автора"})
        import re as _re
        _, _, body = author.request("GET", "/studio")
        post_id = _re.search(r"/studio/edit/(\d+)", body).group(1)
        author.request("POST", f"/studio/edit/{post_id}", {
            "csrf_token": author.csrf(), "filter": "plum",
            "captions": "Секретні підписи", "text_overlay": "Мій текст",
            "template_name": "Сливовий стиль"})
        _, _, body = author.request("GET", "/studio")
        tpl_id = _re.search(r"/studio/template/(\d+)/publish", body).group(1)
        # Приватний шаблон гостю недоступний.
        guest.post_json("/posts", {"body": "Кліп гостя"})
        _, _, body = guest.request("GET", "/studio")
        guest_post = _re.search(r"/studio/edit/(\d+)", body).group(1)
        self.assertNotIn("Сливовий стиль", body)
        author.request("POST", f"/studio/template/{tpl_id}/publish",
                       {"csrf_token": author.csrf()})
        _, _, body = guest.request("GET", "/studio")
        self.assertIn("Сливовий стиль", body)
        self.assertIn("@tpl_author", body)
        guest.request("POST", f"/studio/template/apply/{guest_post}", {
            "csrf_token": guest.csrf(), "template_id": tpl_id})
        _, _, body = guest.request("GET", "/studio")
        self.assertIn("plum", body)
        self.assertNotIn("Секретні підписи", body)
        self.assertNotIn("Мій текст", body)
        _, _, body = author.request("GET", "/studio")
        self.assertIn("використань: 1", body)
        # Чужий шаблон не можна опублікувати/зняти.
        status, _, _ = guest.request(
            "POST", f"/studio/template/{tpl_id}/publish",
            {"csrf_token": guest.csrf()})
        self.assertEqual(status, 404)

    def test_analytics_what_works(self):
        author, _ = self.register("an_author", "Аналітик")
        author.post_json("/posts", {"body": "Текстовий допис"})
        status, _, body = author.request("GET", "/analytics")
        self.assertEqual(status, 200)
        self.assertIn("Що працює у вас", body)
        self.assertIn("шаблони монтажу застосували", body)
        self.assertIn("Ваші образи приміряли", body)

    def test_games_style_battle(self):
        a, _ = self.register("game_a", "Гравець А")
        b, _ = self.register("game_b", "Гравець Б")
        for client in (a, b):
            status, _, _ = client.request("POST", "/games/enter", {"csrf_token": client.csrf()})
            self.assertIn(status, (200, 302, 303))
        status, _, body = b.request("GET", "/games")
        self.assertEqual(status, 200)
        self.assertIn("Битва образів", body)
        self.assertIn("game_a", body)
        import re as _re
        entry_ids = _re.findall(r"/games/vote/(\d+)", body)
        self.assertTrue(entry_ids)
        status, _, _ = b.request("POST", f"/games/vote/{entry_ids[0]}", {"csrf_token": b.csrf()})
        self.assertIn(status, (200, 302, 303))
        _, _, body = b.request("GET", "/games")
        self.assertIn("Ваш голос", body)

    def test_ar_tryon_local_camera(self):
        user, _ = self.register("tryon_user", "Примірка")
        status, _, body = user.request("GET", "/tryon")
        self.assertEqual(status, 200)
        self.assertIn("Кадр ніколи не покидає ваш телефон", body)
        self.assertIn('data-testid="tryon-start"', body)
        _, _, js = user.request("GET", "/static/app.js")
        self.assertIn("getUserMedia", js)
        self.assertIn("FaceDetector", js)

    def test_help_center(self):
        client = Client(self.port)
        status, _, body = client.request("GET", "/help")
        self.assertEqual(status, 200)
        self.assertIn("Як змінити образ", body)
        status, _, body = client.request("GET", "/help/change-look")
        self.assertEqual(status, 200)
        status, _, _ = client.request("GET", "/help/nope")
        self.assertEqual(status, 404)
        user, _ = self.register("help_user", "Допомога")
        status, _, _ = user.post_json("/help/contact", {
            "priority": "P1", "subject": "Не працює", "body": "Деталі"})
        self.assertIn(status, (200, 303))
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT priority, subject FROM support_tickets").fetchone()
        self.assertEqual(row, ("P1", "Не працює"))

    def test_api_v1_feed_cursor(self):
        author, _ = self.register("api_user", "API")
        for i in range(3):
            author.post_json("/posts", {"body": f"допис {i}"})
        status, headers, body = author.request("GET", "/api/v1/feed?limit=2")
        self.assertEqual(status, 200)
        import json as _json
        data = _json.loads(body)
        self.assertEqual(len(data["data"]), 2)
        self.assertIsNotNone(data["next_cursor"])
        status, _, body = author.request(
            "GET", f"/api/v1/feed?limit=2&cursor={data['next_cursor']}")
        data2 = _json.loads(body)
        ids1 = {p["id"] for p in data["data"]}
        ids2 = {p["id"] for p in data2["data"]}
        self.assertTrue(ids2)
        self.assertFalse(ids1 & ids2)
        status, headers, body = author.request("GET", "/api/v1/feed?cursor=x")
        self.assertEqual(status, 400)
        self.assertIn("problem+json", headers.get("content-type", [""])[0])

    def test_video_enqueues_media_job(self):
        user, _ = self.register("video_job", "Відео")
        mp4 = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
               + b"\x00" * 64)
        status, _, _ = user.post_multipart(
            "/posts", {"body": "кліп"}, file_field="image",
            filename="clip.mp4", file_bytes=mp4, file_type="video/mp4")
        self.assertIn(status, (200, 201, 303))
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT kind, status FROM media_jobs").fetchone()
        self.assertEqual(row, ("video", "queued"))

    def _seed_coins(self, username, amount=100000):
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username=?",
                               (username,)).fetchone()[0]
            conn.execute("INSERT INTO wallets(user_id,balance) VALUES(?,?)"
                         " ON CONFLICT(user_id) DO UPDATE"
                         " SET balance=excluded.balance", (uid, amount))
        return uid

    def test_security2_economy_gates(self):
        import threading
        creator, _ = self.register("sec_creator", "Творець")
        buyer, _ = self.register("sec_buyer", "Покупець")
        self._seed_coins("sec_creator"); self._seed_coins("sec_buyer")
        # фейковий бренд без верифікації = ugc
        creator.post_json("/settings/business",
                          {"is_business": "1", "business_name": "Nike Official"})
        status, _, body = creator.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers", "title": "Кросівки",
            "edition_size": 10, "price_coins": 100})
        self.assertEqual(status, 201, body)
        edition_id = json.loads(body)["id"]
        with sqlite3.connect(self.db_path) as conn:
            self.assertEqual(conn.execute(
                "SELECT creator_type FROM limited_editions WHERE id=?",
                (edition_id,)).fetchone()[0], "ugc")
        # самовикуп заборонено
        status, _, _ = creator.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 400)
        # гонка ліміту на руки: 8 паралельних -> 1 екземпляр
        results = []
        def buy():
            c = Client(self.port); c.cookies = dict(buyer.cookies)
            results.append(c.post_json(
                f"/marketplace/editions/{edition_id}/buy")[0])
        threads = [threading.Thread(target=buy) for _ in range(8)]
        [th.start() for th in threads]; [th.join() for th in threads]
        self.assertEqual(results.count(201), 1, results)
        # ціна 10^30 -> 400, не 500
        status, _, _ = creator.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers", "title": "Дорого",
            "edition_size": 1, "price_coins": 10**30})
        self.assertEqual(status, 400)
        # phygital: кодів не більше залишку тиражу, творець не гасить
        status, _, _ = creator.post_json(
            f"/brand/editions/{edition_id}/codes", {"count": 1000})
        self.assertEqual(status, 400)
        status, _, body = creator.post_json(
            f"/brand/editions/{edition_id}/codes", {"count": 2})
        self.assertEqual(status, 201, body)
        code = json.loads(body)["codes"][0]
        status, _, _ = creator.post_json("/phygital/redeem", {"code": code})
        self.assertEqual(status, 400)
        # неповнолітній: економіка закрита
        teen = Client(self.port)
        status, _, body = teen.request("POST", "/register", data={
            "username": "sec_teen", "display_name": "Підліток",
            "password": "teen-password-1", "date_of_birth": "2011-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        self._seed_coins("sec_teen")
        for path, payload in (("/world/daily", {"action": "spin"}),
                              ("/shop/buy", {"field": "shoes",
                                             "value": "sneakers"}),
                              ("/marketplace/editions",
                               {"field": "shoes", "value": "sneakers",
                                "title": "X", "edition_size": 1,
                                "price_coins": 10}),
                              (f"/marketplace/editions/{edition_id}/buy", {}),
                              ("/gifts", {"username": "sec_buyer",
                                          "field": "shoes",
                                          "value": "sneakers"})):
            status, _, _ = teen.post_json(path, payload)
            self.assertEqual(status, 403, path)
        # /api/users: анонім 401, підлітка не видно
        status, _, _ = Client(self.port).request("GET", "/api/users?q=sec")
        self.assertEqual(status, 401)
        status, _, body = buyer.request("GET", "/api/users?q=sec_teen")
        self.assertEqual(json.loads(body)["users"], [])
        # Bearer write: економіка й сесії недоступні, пости доступні
        _, _, body = buyer.post_json("/settings/api-tokens",
                                     {"name": "T", "scope": "write"})
        token = json.loads(body)["token"]
        api = Client(self.port)
        hdr = {"Authorization": f"Bearer {token}"}
        status, _, _ = api.request("POST", "/gifts", json_body={
            "username": "sec_creator", "field": "shoes",
            "value": "sneakers"}, headers=hdr)
        self.assertEqual(status, 401)  # Bearer allowlist audit-sec5
        status, _, _ = api.request(
            "POST", "/settings/sessions/revoke-others",
            json_body={}, headers=hdr)
        self.assertEqual(status, 401)  # Bearer allowlist audit-sec5
        status, _, _ = api.request("POST", "/posts",
                                   json_body={"body": "через токен"},
                                   headers=hdr)
        self.assertEqual(status, 201)

    def test_security2_resale_removes_wardrobe(self):
        creator, _ = self.register("sec2_creator", "Творець")
        seller, _ = self.register("sec2_seller", "Продавець")
        buyer, _ = self.register("sec2_buyer", "Покупець")
        for u in ("sec2_creator", "sec2_seller", "sec2_buyer"):
            self._seed_coins(u)
        _, _, body = creator.post_json("/marketplace/editions", {
            "field": "shoes", "value": "boots", "title": "Черевики",
            "edition_size": 5, "price_coins": 100})
        edition_id = json.loads(body)["id"]
        _, _, body = seller.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        item_id = json.loads(body)["item_id"]
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE edition_items SET acquired_at="
                         "'2020-01-01T00:00:00+00:00' WHERE id=?", (item_id,))
        status, _, body = seller.post_json(
            f"/marketplace/items/{item_id}/list", {"price_coins": 200})
        self.assertEqual(status, 201, body)
        listing_id = json.loads(body)["id"]
        status, _, body = buyer.post_json(
            f"/marketplace/listings/{listing_id}/buy")
        self.assertEqual(status, 200, body)
        with sqlite3.connect(self.db_path) as conn:
            seller_inv = conn.execute(
                "SELECT COUNT(*) FROM inventory i JOIN users u"
                " ON u.id=i.user_id WHERE u.username='sec2_seller'"
                " AND i.field='shoes' AND i.value='boots'"
            ).fetchone()[0]
            buyer_inv = conn.execute(
                "SELECT COUNT(*) FROM inventory i JOIN users u"
                " ON u.id=i.user_id WHERE u.username='sec2_buyer'"
                " AND i.field='shoes' AND i.value='boots'"
            ).fetchone()[0]
        self.assertEqual((seller_inv, buyer_inv), (0, 1))

    def test_resale_keeps_independent_rights_and_updates_equipped_items(self):
        for index, (value, source, via_offer) in enumerate((
                ("sneakers", "starter", False), ("boots", "shop", True),
                ("boots", None, False), ("boots", None, True))):
            with self.subTest(value=value, source=source, via_offer=via_offer):
                names = [f"resale{index}_{role}" for role in ("creator", "seller", "buyer")]
                creator, seller, buyer = [self.register(name, name)[0] for name in names]
                for name in names:
                    self._seed_coins(name)
                with social_app.connect(self.db_path) as conn:
                    uid = conn.execute("SELECT id FROM users WHERE username=?", (names[1],)).fetchone()[0]
                    if source == "shop":
                        social_app.grant_items(conn, uid, [("shoes", value)], source)
                status, _, body = creator.post_json("/marketplace/editions", {
                    "field": "shoes", "value": value, "title": "Взуття",
                    "edition_size": 5, "price_coins": 100})
                self.assertEqual(status, 201, body)
                edition_id = json.loads(body)["id"]
                _, _, body = seller.post_json(f"/marketplace/editions/{edition_id}/buy")
                item_id = json.loads(body)["item_id"]
                look = dict(social_app.DEFAULT_AVATAR, shoes=value, pose="wave")
                self.assertEqual(seller.post_json("/avatar/save", {"avatar": look})[0], 200)
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("UPDATE edition_items SET acquired_at="
                                 "'2020-01-01T00:00:00+00:00' WHERE id=?", (item_id,))
                status, _, body = seller.post_json(
                    f"/marketplace/items/{item_id}/list", {"price_coins": 200})
                self.assertEqual(status, 201, body)
                listing_id = json.loads(body)["id"]
                route = f"/marketplace/listings/{listing_id}"
                if via_offer:
                    status, _, body = buyer.post_json(route + "/offer", {"price_coins": 150})
                    self.assertEqual(status, 201, body)
                    offer_id = json.loads(body)["id"]
                    status, _, body = seller.post_json(f"/marketplace/offers/{offer_id}/accept")
                else:
                    status, _, body = buyer.post_json(route + "/buy")
                self.assertEqual(status, 200, body)
                with social_app.connect(self.db_path) as conn:
                    owner = conn.execute("SELECT username FROM users u JOIN edition_items i"
                                         " ON i.owner_id=u.id WHERE i.id=?", (item_id,)).fetchone()[0]
                    self.assertEqual(owner, names[2])
                    buyer_id = conn.execute("SELECT id FROM users WHERE username=?", (names[2],)).fetchone()[0]
                    self.assertIn(("shoes", value), social_app.owned_items(conn, buyer_id))
                    self.assertEqual(("shoes", value) in social_app.owned_items(conn, uid), bool(source))
                    row = conn.execute("SELECT avatar_config FROM users WHERE id=?", (uid,)).fetchone()
                    expected = look if source else dict(look, shoes="sneakers")
                    self.assertEqual(social_app.avatar_config_of(row), expected)
                self.assertEqual(seller.post_json("/avatar/save", {"avatar": look})[0],
                                 200 if source else 403)

    def test_search_by_style(self):
        owner, _ = self.register("style_owner", "Стильний")
        self._seed_coins("style_owner")
        status, _, body = owner.post_json("/shop/buy",
                                          {"field": "accessory",
                                           "value": "glasses"})
        self.assertIn(status, (200, 201), body)
        status, _, body = owner.request(
            "GET", "/search?q=glasses&tab=style")
        self.assertEqual(status, 200)
        self.assertIn("style_owner", body)
        self.assertIn("Образи за стилем", body)

    def test_ai_characters_labeled_and_guarded(self):
        owner, _ = self.register("ai_owner", "Власник")
        status, _, body = owner.post_json("/ai/create", {
            "username": "orysa_stylist", "display_name": "Орися Стилістка",
            "ai_disclosure": "Віртуальна стилістка Orysa, створена ШІ",
            "no_impersonation": "1"})
        self.assertEqual(status, 201, body)
        char_id = json.loads(body)["id"]
        # без підтвердження не-імперсонації не створюється
        status, _, _ = owner.post_json("/ai/create", {
            "username": "ai_fake", "display_name": "Хтось",
            "ai_disclosure": "довге розкриття про персонажа"})
        self.assertEqual(status, 400)
        status, _, body = owner.post_json(f"/ai/{char_id}/post",
                                          {"body": "Новий образ дня #стиль"})
        self.assertEqual(status, 201, body)
        self.assertTrue(json.loads(body)["ai_generated"])
        status, _, body = owner.request("GET", "/profile/orysa_stylist")
        self.assertEqual(status, 200)
        self.assertIn("ШІ-персонаж, не реальна людина", body)
        self.assertIn("Створено за допомогою ШІ", body)
        self.assertNotIn("/messages/orysa_stylist", body)
        status, _, body = owner.request("GET", "/ai")
        self.assertIn("badge-ai", body)
        # DM до ШІ заборонено, чужий не публікує від імені ШІ
        status, _, _ = owner.post_json("/messages/orysa_stylist",
                                       {"body": "привіт"})
        self.assertEqual(status, 403)
        stranger, _ = self.register("ai_stranger", "Чужий")
        status, _, _ = stranger.post_json(f"/ai/{char_id}/post",
                                          {"body": "чужий допис"})
        self.assertEqual(status, 404)
        # ШІ-ефір маркований
        status, _, body = owner.post_json(f"/ai/{char_id}/live",
                                          {"title": "Показ образів"})
        self.assertEqual(status, 201, body)
        status, _, body = owner.request("GET", "/live/orysa_stylist")
        self.assertIn("Ефір ШІ-персонажа", body)
        # неповнолітній не створює ШІ
        teen = Client(self.port)
        status, _, body = teen.request("POST", "/register", data={
            "username": "ai_teen", "display_name": "Підліток",
            "password": "password-123", "date_of_birth": "2012-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, _ = teen.post_json("/ai/create", {
            "username": "teen_ai", "display_name": "ШІ",
            "ai_disclosure": "довге розкриття про персонажа",
            "no_impersonation": "1"})
        self.assertEqual(status, 403)

    def test_migration_import_card_and_share(self):
        friend, _ = self.register("mig_friend", "Друг")
        private, _ = self.register("mig_private", "Приватний")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE users SET is_private=1 WHERE username='mig_private'")
        user, _ = self.register("mig_user", "Мігрант")
        archive = json.dumps({"following": ["mig_friend", "mig_private", "ghost"],
                              "posts": ["Мій старий допис #переїзд"]})
        status, _, body = user.post_json("/migrate/preview", {
            "archive": archive, "own_archive": "1"})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["people"],
                         ["mig_friend", "mig_private"])
        status, _, body = user.post_json("/migrate/import", {
            "archive": archive,
            "follow": ["mig_friend", "mig_private"],
            "import_posts": "1"})
        self.assertEqual(status, 200, body)
        result = json.loads(body)
        self.assertEqual((result["followed"], result["requested"],
                          result["imported_posts"]), (1, 1, 1))
        # повторний імпорт без дублів
        status, _, body = user.post_json("/migrate/import", {
            "archive": archive, "follow": ["mig_friend"],
            "import_posts": "1"})
        self.assertEqual(json.loads(body)["imported_posts"], 0)
        status, _, body = user.request("GET", "/card/mig_user")
        self.assertEqual(status, 200)
        self.assertIn("картка образу", body)
        status, headers, body = user.request("GET", "/card/mig_user.svg")
        self.assertEqual(status, 200)
        self.assertIn("image/svg+xml", headers["content-type"][0])
        self.assertIn("@mig_user", body)
        status, _, body = user.request("GET", "/")
        self.assertIn("t.me/share/url", body)
        self.assertIn("Картка образу", body)

    def test_community_locality_and_drop(self):
        owner, _ = self.register("commc_owner", "Власник")
        member, _ = self.register("commc_member", "Учасник")
        outsider, _ = self.register("commc_out", "Сторонній")
        status, _, body = owner.post_json("/groups", {
            "name": "Київський стиль", "slug": "kyiv-style",
            "language": "uk", "city": "Київ", "category": "стиль"})
        self.assertEqual(status, 201, body)
        status, _, body = owner.request("GET", "/groups?lang=uk&city=%D0%9A%D0%B8%D1%97%D0%B2")
        self.assertIn("Київський стиль", body)
        status, _, body = owner.request("GET", "/groups?city=%D0%9B%D1%8C%D0%B2%D1%96%D0%B2")
        self.assertNotIn("Київський стиль", body)
        member.post_json("/groups/kyiv-style/join")
        self._seed_coins("commc_member"); self._seed_coins("commc_out")
        status, _, body = owner.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers", "title": "Київські кросівки",
            "edition_size": 10, "price_coins": 100,
            "group_slug": "kyiv-style", "community_share_percent": 10})
        self.assertEqual(status, 201, body)
        edition_id = json.loads(body)["id"]
        status, _, _ = outsider.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 403)
        status, _, body = member.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 201, body)
        status, _, body = member.request("GET", "/groups/kyiv-style")
        self.assertIn('href="/groups/kyiv-style?tab=drops"', body)
        self.assertNotIn("Київські кросівки", body)
        self.assertNotIn("/marketplace/editions/", body)
        status, _, body = member.request("GET", "/groups/kyiv-style?tab=drops")
        self.assertEqual(status, 200)
        self.assertIn("Дропи спільноти", body)
        self.assertIn("Київські кросівки", body)

    def test_api_token_rotation_and_webhooks(self):
        user, _ = self.register("api_rot", "Ротація", password="password-123")
        anon = Client(self.port)
        status, _, body = anon.post_json("/api/v1/auth/token", {
            "username": "api_rot", "password": "password-123",
            "scope": "read"}, csrf=False)
        self.assertEqual(status, 201, body)
        pair = json.loads(body)
        status, _, body = anon.request(
            "GET", "/api/v1/me",
            headers={"Authorization": f"Bearer {pair['access_token']}"})
        self.assertEqual(status, 200, body)
        # refresh не працює як access
        status, _, _ = anon.request(
            "GET", "/api/v1/me",
            headers={"Authorization": f"Bearer {pair['refresh_token']}"})
        self.assertEqual(status, 401)
        status, _, body = anon.post_json("/api/v1/auth/refresh", {
            "refresh_token": pair["refresh_token"]}, csrf=False)
        self.assertEqual(status, 201, body)
        pair2 = json.loads(body)
        self.assertNotEqual(pair2["refresh_token"], pair["refresh_token"])
        # повторне використання старого refresh гасить всю сім'ю
        status, _, _ = anon.post_json("/api/v1/auth/refresh", {
            "refresh_token": pair["refresh_token"]}, csrf=False)
        self.assertEqual(status, 401)
        status, _, _ = anon.request(
            "GET", "/api/v1/me",
            headers={"Authorization": f"Bearer {pair2['access_token']}"})
        self.assertEqual(status, 401)
        # вебхук: лише https, секрет один раз, подія в outbox при продажу
        status, _, _ = user.post_json("/settings/webhooks", {
            "url": "http://example.com/hook", "events": "edition.sale"})
        self.assertEqual(status, 400)
        status, _, body = user.post_json("/settings/webhooks", {
            "url": "https://example.com/hook", "events": "edition.sale"})
        self.assertEqual(status, 201, body)
        self.assertTrue(json.loads(body)["secret"].startswith("whsec_"))
        buyer, _ = self.register("api_hook_buyer", "Покупець")
        self._seed_coins("api_hook_buyer")
        status, _, body = user.post_json("/marketplace/editions", {
            "field": "shoes", "value": "sneakers", "title": "Хук-кросівки",
            "edition_size": 5, "price_coins": 100})
        edition_id = json.loads(body)["id"]
        status, _, body = buyer.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 201, body)
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT event, payload, status FROM webhook_outbox").fetchone()
        self.assertEqual(row[0], "edition.sale")
        self.assertIn("api_hook_buyer", row[1])
        self.assertEqual(row[2], "pending")

    def test_tryon_stage2_photo_and_items(self):
        user, _ = self.register("tryon2_user", "Примірка")
        status, _, body = user.request("GET", "/tryon")
        self.assertEqual(status, 200)
        for marker in ("tryon-file", "hoodie", "sneakers",
                       "фото не надсилається на сервер"):
            self.assertIn(marker, body)
        teen = Client(self.port)
        teen.request("POST", "/register", data={
            "username": "tryon2_teen", "display_name": "Підліток",
            "password": "password-123", "date_of_birth": "2012-01-01",
            "rules_accepted": "1"})
        status, _, body = teen.request("GET", "/tryon")
        self.assertIn("лише повнолітнім", body)
        self.assertNotIn("tryon-file", body)

    def test_gift_and_fashion_catalogs(self):
        import catalogs
        self.assertEqual(len(catalogs.GIFT_CATALOG), 60)
        self.assertEqual(len(catalogs.FASHION_COLLECTIONS), 12)
        self.assertTrue(all(len(c["items"]) == 8
                            for c in catalogs.FASHION_COLLECTIONS))
        self.assertEqual(catalogs.GIFT_CATALOG["rose"]["price"], 10)
        self.assertEqual(catalogs.GIFT_CATALOG["sunrise_orysa"]["rarity"],
                         "legendary")
        sender, _ = self.register("cat_sender", "Каталог")
        friend, _ = self.register("cat_friend", "Отримувач")
        _, _, body = sender.request("GET", "/profile/cat_friend")
        self.assertIn("Світанок Orysa", body)
        self.assertIn("автору 7000", body)
        _, _, body = sender.request("GET", "/collections")
        self.assertIn("Колекції моди", body)
        self.assertIn("Вишиванка", body)
        self.assertIn("collection-ukraine.jpg", body)
        self.assertIn("collection-dawn.jpg", body)
        self.assertIn("Міфічна", body)

    def test_pet_outfits(self):
        owner, _ = self.register("pet_tailor", "Owner")
        other, _ = self.register("pet_viewer", "Viewer")
        uid = self._seed_coins("pet_tailor", 0)
        def act(action="state", status=200, client=owner, **kwargs):
            req = dict(action=action, day=social_app.now_iso()[:10], **kwargs)
            code, _, body = client.post_json("/world/daily", req)
            self.assertEqual(code, status, body)
            return json.loads(body)
        def closet(state):
            return state["wardrobes"]["miso"]
        def wear(key, rev, status=200, **kwargs):
            return act("wear_pet", status, value=key, revision=rev, pet="miso", **kwargs)
        state = act()
        self.assertEqual([i["owned"] for i in closet(state)["items"]], [True] + [False]*10)
        for i in closet(state)["items"][1:]:
            self.assertGreater(i["price"], 0)
            wear(i["id"], 0, 400, owned=True)
        act("wear_pet", 400, value="natural", pet="dog", revision=0)
        def target(value, previous="", status=200):
            return act("pet_goal", status, pet="miso", value=value, previous=previous)
        target("natural", status=400)
        target("unknown", status=400)
        wish = target("nebula")
        self.assertEqual(closet(wish)["goal"], "nebula")
        self.assertEqual(wish["balance"], state["balance"])
        self.assertEqual(wish["journey"], state["journey"])
        self.assertEqual(closet(wish)["equipped"], "natural")
        self.assertTrue(target("aurora")["stale"])
        self.assertEqual(closet(act(client=other))["goal"], "")
        self.assertEqual(closet(target("", "nebula"))["goal"], "")
        target("moon")
        order = dict(field="pet_outfit", value="miso:aurora", total=1800, idem="aurora-001")
        def pay(status, **params):
            code, _, body = owner.post_json("/shop/buy", dict(order, **params))
            self.assertEqual(code, status, body)
            return json.loads(body)
        pay(400)
        pay(409, total=360)
        pay(400, value="dog:aurora")
        for step in range(6):
            goal = state["journey"]["stages"][step%3]
            state = act("journey", step=step, game=goal["game"], goal=goal["goal"],
                        revision=state["pet"]["revision"])
            self.assertEqual([i["owned"] for i in closet(state)["items"]], [True] + [False]*10)
        self._seed_coins("pet_tailor", 5000)
        # Old XP/swatches and pre-upgrade route unlocks no longer grant paid items.
        with sqlite3.connect(self.db_path) as db:
            db.execute("UPDATE world_journey SET xp=9000,routes=4 WHERE user_id=?", (uid,))
            db.execute("INSERT INTO world_awards(user_id,fur) VALUES(?,'nebula')", (uid,))
            db.execute("INSERT INTO world_pet_wear(user_id,pet,outfit,revision) VALUES(?,'miso','moon',1)", (uid,))
        self.assertEqual(closet(act())["equipped"], "natural")
        self.assertEqual(act()["journey"]["equipped"]["fur"], "")
        act("award", 400, slot="fur", value="nebula", revision=0)
        wear("moon", 1, 400)
        pay(200, value="miso:moon", total=300, idem="moon-001")
        self.assertEqual(closet(act())["equipped"], "natural")
        self.assertEqual(closet(act())["goal"], "")
        target("moon", status=400)
        self.assertTrue(wear("moon", 1)["stale"])
        lagoon = dict(value="miso:lagoon", total=500, idem="lagoon-001")
        pay(400, **lagoon, routes=999)
        pay(400, value="miso:ember", total=850)
        pay(400, value="miso:nebula", total=1200)
        self.assertEqual(act()["balance"], 4700)
        with sqlite3.connect(self.db_path) as db:
            db.execute("UPDATE world_journey SET routes=5 WHERE user_id=?", (uid,))
        wear("lagoon", 2, 400)
        pay(200, **lagoon)
        self.assertEqual(closet(wear("lagoon", 2))["equipped"], "lagoon")
        pay(409, total=1)
        pay(400, idem="")
        self.assertFalse(pay(200)["replay"])
        self.assertTrue(pay(200)["replay"])
        pay(400, idem="aurora-002")
        self.assertEqual(act()["balance"], 2400)
        self.assertTrue(wear("aurora", 1)["stale"])
        self.assertEqual(closet(wear("aurora", 3))["equipped"], "aurora")
        self.assertEqual(closet(act())["equipped"], "aurora")
        self.assertEqual(closet(act(client=other))["equipped"], "natural")
        wear("aurora", 0, 400, client=other)
        self.assertEqual(closet(wear("natural", closet(act())["revision"]))["equipped"], "natural")

    def test_daily_care_and_decor(self):
        from unittest.mock import patch
        from concurrent.futures import ThreadPoolExecutor
        user, _ = self.register("daily_care", "Owner")
        uid = self._seed_coins("daily_care", 0)
        def daily(action, status=200, **params):
            code, _, body = user.post_json("/world/daily", dict(
                {"action": action, "day": social_app.now_iso()[:10]}, **params))
            self.assertEqual(code, status, body)
            return json.loads(body)
        self.assertEqual(daily("state")["cases"], 0)
        self.assertTrue(daily("feed", day="2099-01-01")["expired"])
        daily("place", 400, value="alba")
        daily("unknown", 400)
        self.assertEqual(daily("feed", amount=10000)["earned"], 5)
        self.assertTrue(daily("feed")["replay"])
        self.assertEqual(daily("play")["cases"], 1)
        day = social_app.now_iso()[:10]
        def race(action):
            token = user.csrf()
            barrier = threading.Barrier(6)
            def send(_):
                client = Client(self.port)
                client.cookies = user.cookies.copy()
                barrier.wait(timeout=10)
                code, _, body = client.post_json("/world/daily", dict(
                    action=action, day=day, opened=0, csrf_token=token), csrf=False)
                self.assertEqual(code, 200, body)
                return json.loads(body)
            with ThreadPoolExecutor(max_workers=6) as pool:
                replies = list(pool.map(send, range(6)))
            fresh = [r for r in replies if not r.get("replay")]
            self.assertEqual(len(fresh), 1)
            return fresh[0]
        spin = race("spin")["earned"]
        self.assertIn(spin, (5, 10, 15, 20))
        case = race("case")
        self.assertEqual(case["balance"], 10 + spin)
        prize = case["prize"]
        self.assertEqual(daily("place", value=prize)["placed"], prize)
        self.assertEqual(daily("state")["placed"], prize)
        missing = [r for r in case["decor"] if not r[-1]]
        order = dict(field="decor", value=missing[0][0], total=missing[0][3], idem="vase-test")
        self.assertEqual(user.post_json("/shop/buy", order)[0], 400)
        self._seed_coins("daily_care", 500)
        self.assertEqual(user.post_json("/shop/buy", dict(order, total=0))[0], 409)
        for _ in range(2):
            self.assertEqual(user.post_json("/shop/buy", order)[0], 200)
        self.assertEqual(daily("state")["balance"], 500 - order["total"])
        with social_app.connect(self.db_path) as conn:
            for n in (1, 3, 6):
                with patch.object(social_app, "now_iso", return_value=f"2031-01-0{n}T01:00:00+00:00"):
                    with social_app.immediate(conn):
                        def act(action):
                            return social_app.apply_daily(conn, uid, dict(
                                action=action, day=social_app.now_iso()[:10], opened=1))
                        self.assertFalse(act("state")["spin"])
                        act("play")
                        self.assertEqual(act("feed")["cases"], int(n == 6))
                        if n == 6:
                            self.assertEqual(act("case")["prize"], missing[1][0])
            self.assertEqual(conn.execute("SELECT count(*) FROM coin_transactions"
                " WHERE user_id=? AND reason='world_spin'", (uid,)).fetchone()[0], 1)

    def test_daily_journey(self):
        from unittest.mock import patch
        self.register("trail_owner", "Owner")
        uid = self._seed_coins("trail_owner", 0)
        with social_app.connect(self.db_path) as conn:
            day = "2031-05-01"
            def act(action, **data):
                with patch.object(social_app, "now_iso", return_value=day+"T12:00:00+00:00"), social_app.immediate(conn):
                    return social_app.apply_daily(conn, uid, dict({"action":action, "day":day}, **data))
            def submit(state):
                route = state["journey"]
                step = route["step"]
                return dict(step=step, revision=state["pet"]["revision"], **route["stages"][step%3])
            state = act("feed")
            self.assertIsNone(act("award", revision=0, slot="wear", value="surf"))
            self.assertIsNone(act("place", value="tide"))
            first = submit(state)
            self.assertEqual(first["game"], "express")
            for change in (dict(step=True),dict(step=1),dict(game="islands"),dict(goal=0),dict(revision=0)):
                self.assertTrue(act("journey", **dict(first, **change))["stale"])
            self.assertEqual(act("state")["journey"]["xp"], 0)
            for i,total in enumerate((20,50,100,110,125,150)):
                turn = submit(state)
                state = act("journey", **dict(turn, xp=50000, amount=5000))
                self.assertTrue(act("journey", **turn)["stale"])
                self.assertEqual(state["journey"]["xp"], total)
                self.assertEqual(state["journey"]["step"], i+1)
                self.assertEqual(state["journey"]["level"], 1+total//100)
                self.assertEqual((state["days"],state["balance"],state["cases"]), (1,10,1))
            self.assertTrue(act("journey", **submit(state))["stale"])
            self.assertEqual(act("state")["journey"]["routes"], 2)
            self.assertEqual([a["key"] for a in state["journey"]["awards"] if a["owned"]],
                             ["tide", "surf", "solar"])
            for slot, key in [("wear","ember"), ("wear","lagoon"), ("fur","surf"),
                              ("fur","nebula"), ("decor","solar"), ("fur",None)]:
                self.assertIsNone(act("award", revision=0, slot=slot, value=key))
            self.assertIsNone(act("place", value="moon"))
            self.assertIsNone(act("place", value="surf"))
            self.assertEqual(act("place", value="tide")["placed"], "tide")
            self.assertEqual(act("award", slot="wear", value="surf", revision=0)["balance"], 10)
            self.assertTrue(act("award", slot="wear", value="", revision=0)["stale"])
            self.assertIsNone(act("award", slot="fur", value="lagoon", revision=1))
            gear = act("state")["journey"]["equipped"]
            self.assertEqual(gear, dict(wear="surf",fur="",revision=1))
            state = act("case", opened=0)
            self.assertIn(state["prize"], social_app.WORLD_DECOR)
            self.assertEqual(state["placed"], "tide")
            day = "2031-05-02"
            self.assertTrue(act("journey", day="2031-05-01", **turn)["expired"])
            state = act("play")
            self.assertEqual(state["journey"]["step"], 0)
            self.assertEqual(state["journey"]["equipped"], gear)
            self.assertEqual(state["placed"], "tide")
            self.assertEqual(act("award", slot="wear", value="", revision=1)["journey"]["equipped"]["wear"], "")
            self.assertEqual(submit(state)["game"], "meadow")
            self.assertEqual(submit(state)["goal"], 6)
            state = act("journey", **submit(state))
            self.assertEqual((state["journey"]["xp"],state["balance"]), (170,15))
            day = "2031-05-06"
            self.assertEqual(act("state")["journey"]["xp"], 170)
            patterns = set()
            for n in range(1, 22):
                plan = social_app.journey_state(conn, uid, f"2031-06-{n:02d}")
                self.assertEqual(plan["step"], 0)
                self.assertEqual({stage["game"] for stage in plan["stages"]}, {"express","bay","meadow"})
                patterns.add(tuple((stage["game"],stage["goal"]) for stage in plan["stages"]))
            self.assertEqual(len(patterns), 21)

    def test_miso_care_and_repeat_play(self):
        from unittest.mock import patch
        self.register("tracks_cat", "Owner")
        uid = self._seed_coins("tracks_cat", 0)
        with social_app.connect(self.db_path) as conn:
            def act(action, minute=0, **data):
                now = f"2031-02-03T12:{minute:02}:00+00:00"
                with patch.object(social_app, "now_iso", return_value=now), social_app.immediate(conn):
                    return social_app.apply_daily(conn, uid, dict(action=action, day=now[:10], **data))
            self.assertEqual(act("feed")["pet"]["food"], 100)
            self.assertEqual(act("play")["balance"], 10)
            pet = act("state")["pet"]
            self.assertTrue(act("snack", revision=pet["revision"])["replay"])
            self.assertNotIn("pattern", pet)
            self.assertIsNone(act("memory", revision=pet["revision"], value="123"))
            conn.execute("UPDATE world_miso SET wins=7 WHERE user_id=?", (uid,))
            conn.commit()
            for _ in range(10):
                turn = dict(revision=pet["revision"])
                pet = act("fetch", **turn)["pet"]
                self.assertTrue(act("fetch", **turn)["stale"])
            self.assertEqual(conn.execute("SELECT wins FROM world_miso WHERE user_id=?", (uid,)).fetchone()[0], 7)
            self.assertEqual(pet["energy"], 0)
            self.assertEqual(pet["mood"], 100)
            pet = act("snack", revision=pet["revision"])["pet"]
            self.assertEqual(pet["food"], 100)
            nap = act("sleep", revision=pet["revision"])["pet"]
            self.assertEqual(nap["rest"], 600)
            self.assertEqual(act("state", 5)["pet"]["rest"], 300)
            saved = act("state", 30)
            self.assertEqual(saved["pet"]["rest"], 0)
            self.assertEqual(saved["pet"]["energy"], 46)
            self.assertEqual(saved["pet"]["food"], 98)
            self.assertEqual((saved["balance"], saved["days"], saved["cases"]), (10, 1, 1))

    def test_paid_room_and_existing_owners(self):
        user, _ = self.register("world_premium", "Owner")
        uid = self._seed_coins("world_premium", 500)
        order = dict(field="scene", value="penthouse", total=300, idem="premium-test")
        self.assertEqual(user.post_json("/shop/buy", dict(order, total=1))[0], 409)
        for _ in range(2):
            status, _, body = user.post_json("/shop/buy", order)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["balance"], 200)
        self.assertEqual(user.post_json("/shop/buy", dict(order, idem="other"))[0], 400)
        config = dict(social_app.DEFAULT_AVATAR, scene="penthouse")
        self.assertEqual(user.post_json("/avatar/save", {"avatar": config})[0], 200)
        legacy, _ = self.register("world_legacy", "Owner")
        old = self._seed_coins("world_legacy", 0)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(social_app.coin_balance(conn, uid), 200)
            social_app.grant_items(conn, old, [("scene", "penthouse")], "starter")
        self.assertEqual(legacy.post_json("/avatar/save", {"avatar": config})[0], 200)

    def test_dances_and_rooms(self):
        user, _ = self.register("dance_user", "Танцівник")
        _, _, body = user.request("GET", "/avatar")
        self.assertIn("Пульс Orysa", body)
        self.assertNotIn("Кільце світанку", body)
        self.assertIn("Світанкова студія", body)
        # Active common rooms are free starters, archived rooms are not granted.
        with sqlite3.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username="
                               "'dance_user'").fetchone()[0]
            owned = {(r[0], r[1]) for r in conn.execute(
                "SELECT field, value FROM inventory WHERE user_id=?", (uid,))}
        self.assertIn(("scene", "dawn_studio"), owned)
        self.assertNotIn(("scene", "penthouse"), owned)
        self.assertIn(("scene", "riviera"), owned)
        self.assertNotIn(("scene", "dawn_ring"), owned)
        _, _, js = Client(self.port).request("GET", "/static/app.js")
        self.assertIn('startsWith("dance_")', js)

    def test_i18n_plural_rules(self):
        import i18n
        cases = {("uk", 1): "one", ("uk", 3): "few", ("uk", 11): "many",
                 ("uk", 21): "one", ("en", 1): "one", ("en", 2): "other",
                 ("ar", 0): "zero", ("ar", 2): "two", ("ar", 5): "few",
                 ("ar", 20): "many", ("ja", 1): "other", ("pl", 3): "few",
                 ("pl", 5): "many", ("cs", 3): "few", ("fr", 0): "one",
                 ("he", 2): "two", ("ro", 0): "few"}
        for (lang, n), expected in cases.items():
            self.assertEqual(i18n.plural_category(lang, n), expected,
                             f"{lang} {n}")
        for lang in i18n.LOCALES:
            for n in (0, 1, 2, 5, 21, 100):
                self.assertIn(i18n.plural_category(lang, n),
                              ("zero", "one", "two", "few", "many", "other"))
        self.assertEqual(i18n.plural_word("uk", 3, "coins"), "монети")
        self.assertEqual(i18n.plural_word("en", 1, "posts"), "post")

    def test_video_hls_worker_and_serving(self):
        import os, shutil, subprocess, sys
        if shutil.which("ffmpeg") is None:
            self.skipTest("ffmpeg не встановлено")
        stem = "a" * 32
        upload = Path(self.tmp.name) / "uploads"
        upload.mkdir(parents=True, exist_ok=True)
        src = upload / f"{stem}.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i",
             "testsrc=duration=2:size=320x240:rate=10",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)],
            capture_output=True, check=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO users (username, display_name, password_hash,"
                " age_band, created_at) VALUES ('hls_owner', 'HLS', 'x',"
                " '18+', '2026-12-14T00:00:00+00:00')")
            uid = conn.execute(
                "SELECT id FROM users WHERE username = 'hls_owner'"
            ).fetchone()[0]
            conn.execute(
                "INSERT INTO posts (author_id, body, image_name, created_at)"
                " VALUES (?, '', ?, '2026-12-14T00:00:00+00:00')",
                (uid, src.name))
            conn.execute(
                "INSERT INTO media_jobs(post_id, source_name, kind, status,"
                " created_at) VALUES (NULL, ?, 'video', 'queued',"
                " '2026-12-14T00:00:00+00:00')", (src.name,))
            conn.commit()
        env = {**os.environ, "DATABASE_PATH": self.db_path,
               "UPLOAD_DIR": str(upload)}
        subprocess.run([sys.executable, "scripts/media_worker.py"],
                       env=env, check=True, capture_output=True,
                       cwd=str(Path(social_app.__file__).parent))
        client = Client(self.port)
        status, headers, body = client.request(
            "GET", f"/media/{stem}-hls/index.m3u8")
        self.assertEqual(status, 200, body[:200])
        self.assertIn("#EXTM3U", body)
        self.assertIn("seg240-000.ts", body)  # драбина без апскейлу
        status, _, _ = client.request(
            "GET", f"/media/{stem}-hls/seg240-000.ts")
        self.assertEqual(status, 200)
        status, _, body = client.request(
            "GET", f"/media/{stem}-hls/master.m3u8")
        self.assertEqual(status, 200)
        status, _, _ = client.request("GET", f"/media/{stem}.poster.jpg")
        self.assertEqual(status, 200)
        status, _, _ = client.request(
            "GET", f"/media/{stem}-hls/../{stem}.mp4")
        self.assertIn(status, (400, 404))


    def test_photo3d_on_device_params_only(self):
        """Фото→3D (№54): аналіз на пристрої, сервер бачить лише
        параметри; 18+, явна згода, фото на сервер відхиляється."""
        client, _ = self.register("photo3d_adult", "Фото Дорослий")
        status, _, body = client.request("GET", "/photo3d")
        self.assertEqual(status, 200)
        self.assertIn("/static/photo3d.js", body)
        self.assertIn("тільки на вашому пристрої", body)
        self.assertNotIn("multipart/form-data", body)
        status, _, body = client.request("GET", "/static/photo3d.js")
        self.assertEqual(status, 200)
        self.assertIn("estimateFromPixels", body)
        self.assertNotIn("http://", body)
        self.assertNotIn("https://", body)

        params = {"skin_tone": "#c68642", "hair_color": "#1a1a1a",
                  "hair_style": "long", "face_width": "1.10",
                  "face_length": "0.90", "jaw_width": "9",
                  "source": "local-estimator-v2"}
        status, _, _ = client.request(
            "POST", "/photo3d",
            data={**params, "csrf_token": client.csrf()},
            headers={"Accept": "application/json"})
        self.assertEqual(status, 400)
        status, _, body = client.post_multipart(
            "/photo3d", {"consent": "1", "own_photo": "1"},
            file_field="photo", file_bytes=b"\x89PNG....")
        self.assertEqual(status, 400, body)
        status, _, body = client.request(
            "POST", "/photo3d",
            data={**params, "consent": "1", "own_photo": "1",
                  "csrf_token": client.csrf()},
            headers={"Accept": "application/json"})
        self.assertEqual(status, 200, body)
        result = json.loads(body)
        self.assertFalse(result["photo_stored"])
        self.assertFalse(result["photo_sent_to_server"])
        self.assertFalse(result["hair_style_applied"])
        avatar = result["avatar"]
        self.assertEqual(avatar["skin_tone"], "#c68642")
        self.assertEqual(avatar["face_width"], 1.10)
        self.assertEqual(avatar["jaw_width"], 1.15)
        with social_app.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT detail FROM audit_log WHERE action ="
                " 'photo3d_consent' ORDER BY id DESC").fetchone()
        detail = json.loads(row["detail"])
        self.assertEqual(detail, {"source": "local-estimator-v2",
                                  "photo_stored": False,
                                  "photo_sent_to_server": False})
        status, _, body = client.request(
            "POST", "/photo3d",
            data={"reset": "1", "csrf_token": client.csrf()},
            headers={"Accept": "application/json"})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["avatar"]["face_width"], 1.0)

        teen = Client(self.port)
        status, _, body = teen.request(
            "POST", "/register",
            data={"username": "photo3d_teen", "display_name": "Підліток",
                  "password": "teen-password-9",
                  "date_of_birth": "2011-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, body = teen.request("GET", "/photo3d")
        self.assertEqual(status, 200)
        self.assertIn("лише повнолітнім", body)
        self.assertNotIn("photo3d-file", body)
        status, _, _ = teen.request(
            "POST", "/photo3d",
            data={**params, "consent": "1", "own_photo": "1",
                  "csrf_token": teen.csrf()},
            headers={"Accept": "application/json"})
        self.assertEqual(status, 403)

        script = """
const {estimateFromPixels, variantParams} =
  require(process.argv[1]);
const w = 200, h = 240, data = new Uint8ClampedArray(w * h * 4);
const paint = (x0, x1, y0, y1, rgb) => {
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
    const i = (y * w + x) * 4;
    data[i] = rgb[0]; data[i+1] = rgb[1]; data[i+2] = rgb[2]; data[i+3] = 255;
  }
};
paint(0, w, 0, h, [240, 240, 240]);
paint(55, 145, 20, 70, [26, 26, 26]);
paint(55, 75, 70, 200, [26, 26, 26]);
paint(125, 145, 70, 200, [26, 26, 26]);
paint(75, 125, 70, 190, [198, 134, 66]);
const est = estimateFromPixels(data, w, h, {
  skin_tone: ["#ffe0bd", "#f1c27d", "#e0ac69", "#c68642", "#8d5524"],
  hair_color: ["#1a1a1a", "#4a2c14", "#d9b36c"]});
const soft = variantParams(est, 0.5);
console.log(JSON.stringify({est, soft}));
"""
        proc = subprocess.run(
            ["node", "-e", script,
             str(Path(social_app.__file__).parent / "static" / "photo3d.js")],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        est = out["est"]
        self.assertEqual(est["skin_tone"], "#c68642")
        self.assertEqual(est["hair_color"], "#1a1a1a")
        self.assertEqual(est["hair_style"], "long")
        self.assertTrue(est["face_found"])
        self.assertLess(est["face_width"], 1.0)
        self.assertGreater(est["face_length"], 1.0)
        self.assertAlmostEqual(
            out["soft"]["face_width"] - 1,
            (est["face_width"] - 1) / 2, places=6)



    def test_studio_timed_captions_translation_templates(self):
        """Субтитри з таймкодами, переклад EN, шаблони монтажу."""
        author, _ = self.register("caption_author", "Субтитри")
        author.post_json("/posts", {"body": "Відео з субтитрами"})
        author.post_json("/posts", {"body": "Друге відео"})
        _, _, body = author.request("GET", "/studio")
        post_ids = re.findall(r"/studio/edit/(\d+)", body)
        self.assertGreaterEqual(len(post_ids), 2)
        first, second = post_ids[0], post_ids[1]
        status, _, _ = author.request(
            "POST", f"/studio/edit/{first}",
            {"csrf_token": author.csrf(), "trim_start": "0",
             "trim_end": "30", "cover_at": "1",
             "captions": "[00:01] Привіт\n[00:04-00:07] Це Orysa",
             "captions_en": "[00:01] Hello\n[00:04] This is Orysa",
             "template_name": "Мій стиль"})
        self.assertIn(status, (200, 302, 303))
        status, _, vtt = author.request(
            "GET", f"/posts/{first}/captions.vtt")
        self.assertEqual(status, 200)
        self.assertIn("00:00:01.000 --> 00:00:04.000", vtt)
        self.assertIn("00:00:04.000 --> 00:00:07.000", vtt)
        self.assertIn("Це Orysa", vtt)
        status, _, vtt_en = author.request(
            "GET", f"/posts/{first}/captions.vtt?lang=en")
        self.assertEqual(status, 200)
        self.assertIn("Hello", vtt_en)
        self.assertIn("00:00:04.000 --> 00:00:08.000", vtt_en)
        # Шаблон видно у студії й застосовується до другого допису.
        _, _, body = author.request("GET", "/studio")
        self.assertIn("Мій стиль", body)
        template_id = re.search(
            r'<option value="(\d+)">Мій стиль</option>', body).group(1)
        status, _, _ = author.request(
            "POST", f"/studio/template/apply/{second}",
            {"csrf_token": author.csrf(), "template_id": template_id})
        self.assertIn(status, (200, 302, 303))
        status, _, vtt2 = author.request(
            "GET", f"/posts/{second}/captions.vtt")
        self.assertEqual(status, 200)
        self.assertIn("Це Orysa", vtt2)
        # Чужий шаблон не застосовується.
        other, _ = self.register("caption_other", "Чужий")
        other.post_json("/posts", {"body": "Чуже відео"})
        _, _, body = other.request("GET", "/studio")
        other_post = re.search(r"/studio/edit/(\d+)", body).group(1)
        status, _, _ = other.request(
            "POST", f"/studio/template/apply/{other_post}",
            {"csrf_token": other.csrf(), "template_id": template_id})
        self.assertEqual(status, 404)


    def test_saved_look_preview_purchase_and_stale_confirmation(self):
        author, _ = self.register("lookdesign", "Design")
        buyer, _ = self.register("lookclient", "Client")
        uid = self._seed_coins("lookclient", 500)
        with social_app.connect(self.db_path) as conn:
            aid = conn.execute("SELECT id FROM users WHERE username='lookdesign'").fetchone()[0]
            social_app.grant_items(conn, aid, [("top", "hoodie"), ("bottoms", "cargo")], "test")
        style = dict(social_app.DEFAULT_AVATAR, top="hoodie", bottoms="cargo", pose="wave")
        self.assertEqual(author.post_json("/avatar/save", {"avatar": style})[0], 200)
        look = json.loads(author.post_json("/looks/save", {"name": "Two pieces"})[2])["id"]
        url = f"/looks/{look}"
        author.post_json(url + "/publish")

        def current():
            return json.loads(buyer.request("GET", "/api/avatar/lookclient")[2])["avatar"]

        def quote():
            doc = buyer.request("GET", url)[2]
            return re.search(r'name="look_quote" value="([^"]+)"', doc)[1]

        before = current()
        preview = json.loads(buyer.post_json(url + "/apply")[2])
        self.assertEqual(preview["avatar"]["pose"], "wave")
        self.assertEqual(current(), before)
        self.assertIn("180 OC", buyer.request("GET", url)[2])
        self.assertEqual((preview["subtotal"], preview["total"]), (200, 180))
        self.assertEqual(quote().split(".")[1], preview["look_quote"].split(".")[1])
        old = preview["look_quote"]
        self.assertEqual(buyer.post_json(url + "/buy", {})[0], 409)
        with social_app.connect(self.db_path) as conn:
            social_app.grant_items(conn, uid, [("top", "hoodie")], "gift")
        self.assertEqual(buyer.post_json(url + "/buy", {"look_quote": old})[0], 409)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(social_app.coin_balance(conn, uid), 500)
        fresh = quote()
        status, _, body = buyer.post_json(url + "/buy", {"look_quote": fresh})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["balance"], 400)
        self.assertEqual(current(), before)
        self.assertNotEqual(buyer.post_json(url + "/buy", {"look_quote": fresh})[0], 200)
        status, _, html = buyer.request("POST", url + "/apply", data={"csrf_token":buyer.csrf()})
        self.assertEqual(status, 200)
        self.assertIn('data-avatar-value="hoodie" aria-pressed="true"', html)
        self.assertIn('data-avatar-previous=', html)
        self.assertEqual(current(), before)
        buyer.post_json("/avatar/save", {"avatar":dict(before, build=1.04)})
        self.assertEqual(buyer.post_json("/avatar/save", {"avatar":style, "previous":before})[0], 409)
        self.assertEqual(current()["build"], 1.04)
        self.register("lookrecipient", "Friend")
        gift = {"username": "lookrecipient", "field": "bottoms", "value": "cargo"}
        self.assertEqual(buyer.post_json("/gifts", gift)[0], 200)
        self.assertEqual(buyer.post_json(url + "/buy", {"look_quote": fresh})[0], 409)
        with social_app.connect(self.db_path) as conn:
            self.assertEqual(social_app.coin_balance(conn, uid), 400)
            self.assertNotIn(("bottoms", "cargo"), social_app.owned_items(conn, uid))

    def test_look_studio_save_publish_try(self):
        author, _ = self.register("look_author", "Стиліст")
        guest, _ = self.register("look_guest", "Гість образу")
        # Автор має рідкісне худі, якого у гостя немає, й інший тон шкіри.
        conn = sqlite3.connect(self.db_path)
        author_id = conn.execute(
            "SELECT id FROM users WHERE username = 'look_author'"
        ).fetchone()[0]
        conn.execute(
            "INSERT OR IGNORE INTO inventory"
            " (user_id, field, value, source, acquired_at)"
            " VALUES (?, 'top', 'hoodie', 'test', '2026-12-14')",
            (author_id,))
        conn.commit(); conn.close()
        status, _, body = author.post_json("/avatar/save", {"avatar": {
            "top": "hoodie", "skin_tone": "#5c3a21",
            "hair_style": "short", "bottoms": "jeans",
            "shoes": "sneakers", "accessory": "none", "scene": "studio"}})
        self.assertEqual(status, 200, body)
        status, _, body = author.post_json("/looks/save",
                                           {"name": "Світанок <b>міста</b>"})
        self.assertEqual(status, 201, body)
        look_id = json.loads(body)["id"]
        # Приватний образ гостю недоступний.
        status, _, _ = guest.request("GET", f"/looks/{look_id}")
        self.assertEqual(status, 404)
        status, _, _ = guest.post_json(f"/looks/{look_id}/apply")
        self.assertEqual(status, 404)
        # Чужий образ не можна опублікувати/видалити.
        status, _, _ = guest.post_json(f"/looks/{look_id}/publish")
        self.assertEqual(status, 404)
        # Автор публікує — гість бачить у студії з автором, назва екранована.
        author.post_json(f"/looks/{look_id}/publish")
        _, _, body = guest.request("GET", "/looks")
        self.assertIn("Світанок &lt;b&gt;міста&lt;/b&gt;", body)
        self.assertIn("@look_author", body)
        # Примірка: ідентичність гостя не змінюється, uses росте.
        _, _, before = guest.request("GET", "/avatar")
        status, _, body = guest.post_json(f"/looks/{look_id}/apply")
        self.assertEqual(status, 200, body)
        result = json.loads(body)
        self.assertTrue(result["ok"])
        self.assertIn("Худі", result["missing_items"])
        self.assertNotEqual(result["avatar"]["top"], "hoodie")
        # Тон шкіри автора не переноситься на гостя.
        self.assertNotEqual(result["avatar"]["skin_tone"], "#5c3a21")
        _, _, body = author.request("GET", "/looks")
        self.assertIn("Примірянь: 1", body)
        # Порожня назва — помилка; видалення працює лише власнику.
        status, _, _ = author.post_json("/looks/save", {"name": "  "})
        self.assertEqual(status, 400)
        # Фотосесія: кнопка постера у гардеробі й генератор у app.js.
        _, _, body = author.request("GET", "/avatar")
        self.assertIn('data-testid="avatar-poster"', body)
        _, _, js = author.request("GET", "/static/app.js")
        self.assertIn("orysa-look-poster.png", js)
        # Образ дня у студії та вітрина образів у профілі автора.
        _, _, body = guest.request("GET", "/looks")
        self.assertIn("Образ дня", body)
        _, _, body = guest.request("GET", "/profile/look_author")
        self.assertIn("Образи автора", body)
        self.assertIn("Приміряти образ", body)
        author.post_json(f"/looks/{look_id}/delete")
        status, _, _ = guest.request("GET", f"/looks/{look_id}")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
