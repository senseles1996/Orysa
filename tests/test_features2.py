"""Тести функцій другої хвилі Orysa (черга TASKS.md, сесія 2026-12-14).

Запуск із кореня проєкту:  python3 -m unittest discover -s tests -v
"""

import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import app as social_app  # noqa: E402
import i18n  # noqa: E402
from test_app import Client  # noqa: E402


class Features2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, display_name=None):
        client = Client(self.port)
        status, _, body = client.request(
            "POST", "/register",
            data={"username": username,
                  "display_name": display_name or username.title(),
                  "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def post_form(self, client, path, data=None):
        payload = dict(data or {})
        payload["csrf_token"] = client.csrf()
        return client.request("POST", path, data=payload)

    def db(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return conn.execute(sql, params).fetchall()

    def db_write(self, sql, params=()):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(sql, params)
            conn.commit()

    def user_id(self, username):
        return self.db("SELECT id FROM users WHERE username = ?",
                       (username,))[0]["id"]

    def make_post(self, client, body="Привіт, Orysa!"):
        status, headers, page = self.post_form(client, "/posts",
                                               {"body": body})
        self.assertEqual(status, 303, page)
        rows = self.db("SELECT id FROM posts ORDER BY id DESC LIMIT 1")
        return rows[0]["id"]

    # -- i18n ---------------------------------------------------------------

    def test_i18n_more_languages_and_strings(self):
        # 40 мов (помічник №2), усі мають повний набір CORE_KEYS.
        self.assertGreaterEqual(len(i18n.LOCALES), 40)
        for code in ("pa", "mr", "te", "ta", "tl", "gu", "ps", "kn",
                     "ml", "ms"):
            self.assertTrue(i18n.is_supported(code), code)
        self.assertEqual(i18n.direction("ps"), "rtl")
        # 20 мов мають повні 100 ключів (CORE + розширені)
        full = [c for c, (_, _, s) in i18n.LOCALES.items() if len(s) >= 100]
        self.assertGreaterEqual(len(full), 20, full)
        for code, (name, direction, strings) in i18n.LOCALES.items():
            for key in i18n.CORE_KEYS:
                self.assertIn(key, strings, f"{code} missing {key}")
                self.assertTrue(strings[key].strip(), f"{code}:{key} empty")
        for code in ("bn", "nl", "sv", "cs", "el", "th", "sw", "ro",
                     "hu", "da"):
            self.assertTrue(i18n.is_supported(code), code)
        # Розширені ключі дій/форм є українською та англійською.
        for key in ("follow", "following_btn", "write_comment", "send",
                    "username", "password", "display_name_label"):
            self.assertNotEqual(i18n.translate(key, "uk"), key)
            self.assertNotEqual(i18n.translate(key, "en"), key)
        # Інтерфейс англійською: форма входу й кнопка підписки.
        guest = Client(self.port)
        status, _, body = guest.request(
            "GET", "/login", headers={"Accept-Language": "en"})
        self.assertEqual(status, 200)
        self.assertIn("Username or email", body)
        self.assertIn("Password", body)
        author = self.register("i18n_author")
        self.make_post(author, "Hello world")
        viewer = self.register("i18n_viewer")
        self.post_form(viewer, "/settings/language", {"language": "en"})
        status, _, body = viewer.request("GET", "/people")
        self.assertIn("Follow", body)
        status, _, body = viewer.request("GET", "/")
        self.assertIn("Write a comment", body)
        # Нова мова через cookie гостя.
        status, _, body = guest.request(
            "GET", "/", headers={"Accept-Language": "nl"})
        self.assertIn('lang="nl"', body)

    def test_duets_and_remixes(self):
        mp4 = (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2"
               + b"\x00" * 64)
        author = self.register("duet_author")
        status, _, body = author.post_multipart(
            "/posts", fields={"body": "Танець"}, file_field="image",
            filename="dance.mp4", file_bytes=mp4, file_type="video/mp4")
        self.assertEqual(status, 201, body)
        original_id = self.db(
            "SELECT id FROM posts ORDER BY id DESC LIMIT 1")[0]["id"]
        partner = self.register("duet_partner")
        # Дуєт без власного відео — відхилено
        status, _, _ = self.post_form(
            partner, "/posts", {"body": "без відео",
                                "duet_of": str(original_id)})
        self.assertEqual(status, 400)
        # Справжній дуєт: своє відео поруч з оригіналом
        status, _, body = partner.post_multipart(
            "/posts", fields={"body": "Дуєт!", "duet_of": str(original_id)},
            file_field="image", filename="mine.mp4", file_bytes=mp4,
            file_type="video/mp4")
        self.assertEqual(status, 201, body)
        duet = self.db("SELECT * FROM posts ORDER BY id DESC LIMIT 1")[0]
        self.assertEqual(duet["duet_of_id"], original_id)
        # У стрічці обидва відео поруч і посилання на автора оригіналу
        _, _, feed = partner.request("GET", "/")
        self.assertIn("duet-pair", feed)
        self.assertIn("duet_author", feed)
        # Автор оригіналу отримав сповіщення про дуєт
        kinds = [r["kind"] for r in self.db(
            "SELECT kind FROM notifications WHERE user_id = ?",
            (self.user_id("duet_author"),))]
        self.assertIn("duet", kinds)
        # Автор може заборонити дуети для свого відео
        status, _, body = author.post_multipart(
            "/posts", fields={"body": "Без дуетів", "duets_allowed": "0"},
            file_field="image", filename="solo.mp4", file_bytes=mp4,
            file_type="video/mp4")
        self.assertEqual(status, 201, body)
        solo_id = self.db(
            "SELECT id FROM posts ORDER BY id DESC LIMIT 1")[0]["id"]
        status, _, _ = partner.post_multipart(
            "/posts", fields={"body": "спроба", "duet_of": str(solo_id)},
            file_field="image", filename="x.mp4", file_bytes=mp4,
            file_type="video/mp4")
        self.assertEqual(status, 403)
        # Дуєт текстового допису неможливий
        text_id = self.make_post(author, "лише текст")
        status, _, _ = partner.post_multipart(
            "/posts", fields={"body": "спроба", "duet_of": str(text_id)},
            file_field="image", filename="x.mp4", file_bytes=mp4,
            file_type="video/mp4")
        self.assertEqual(status, 400)

    def test_media_metadata_stripped(self):
        import struct
        import zlib

        def png_chunk(kind, data):
            chunk = kind + data
            return (struct.pack(">I", len(data)) + chunk
                    + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF))

        ihdr = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        raw = zlib.compress(b"\x00\xff\x00\x00")
        png = (b"\x89PNG\r\n\x1a\n" + ihdr
               + png_chunk(b"tEXt", b"GPS\x0050.4501,30.5234 secret place")
               + png_chunk(b"eXIf", b"II*\x00gps-data-here")
               + png_chunk(b"IDAT", raw) + png_chunk(b"IEND", b""))
        user = self.register("exif_user")
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "фото"}, file_field="image",
            filename="photo.png", file_bytes=png, file_type="image/png")
        self.assertEqual(status, 201, body)
        import json as _json
        url = _json.loads(body)["image_url"]
        status, _, served = Client(self.port).request("GET", url)
        self.assertEqual(status, 200)
        self.assertNotIn("50.4501", served)
        self.assertNotIn("gps-data-here", served)
        self.assertIn("IDAT", served)

        # JPEG: APP1 EXIF сегмент вирізається, зображення лишається
        def jpeg_segment(marker, data):
            return b"\xff" + bytes([marker]) + struct.pack(
                ">H", len(data) + 2) + data

        sof = jpeg_segment(0xC0, struct.pack(">BHHB", 8, 1, 1, 3)
                           + b"\x01\x22\x00\x02\x11\x01\x03\x11\x01")
        jpeg = (b"\xff\xd8"
                + jpeg_segment(0xE1, b"Exif\x00\x00GPS:50.4501,30.5234")
                + jpeg_segment(0xFE, b"secret comment")
                + sof + b"\xff\xda" + struct.pack(">H", 12)
                + b"\x03\x01\x00\x02\x11\x03\x11\x00\x3f\x00"
                + b"\x00\x11\x22\xff\xd9")
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "jpeg"}, file_field="image",
            filename="photo.jpg", file_bytes=jpeg, file_type="image/jpeg")
        self.assertEqual(status, 201, body)
        url = _json.loads(body)["image_url"]
        _, _, served = Client(self.port).request("GET", url)
        self.assertNotIn("GPS:50.4501", served)
        self.assertNotIn("secret comment", served)

        # MP4: udta/meta бокси з геоданими вирізаються
        def mp4_box(kind, data):
            return struct.pack(">I", len(data) + 8) + kind + data

        mp4 = (mp4_box(b"ftyp", b"isom\x00\x00\x02\x00isomiso2")
               + mp4_box(b"udta", b"\xa9xyz+50.4501+030.5234/")
               + mp4_box(b"mdat", b"\x00" * 32))
        status, _, body = user.post_multipart(
            "/posts", fields={"body": "відео"}, file_field="image",
            filename="clip.mp4", file_bytes=mp4, file_type="video/mp4")
        self.assertEqual(status, 201, body)
        url = _json.loads(body)["image_url"]
        _, _, served = Client(self.port).request("GET", url)
        self.assertNotIn("50.4501", served)
        self.assertIn("mdat", served)
        # Прямі юніт-перевірки strip-функції для WebP/GIF
        webp = (b"RIFF" + struct.pack("<I", 0) + b"WEBP"
                + b"VP8X" + struct.pack("<I", 10)
                + bytes([0x2C]) + b"\x00\x00\x00\x00\x00\x00\x00\x00\x00"
                + b"EXIF" + struct.pack("<I", 8) + b"GPSDATA!")
        webp = webp[:4] + struct.pack("<I", len(webp) - 8) + webp[8:]
        stripped = social_app.strip_media_metadata(webp, "webp")
        self.assertNotIn(b"GPSDATA", stripped)
        self.assertEqual(struct.unpack("<I", stripped[4:8])[0],
                         len(stripped) - 8)

    def test_malformed_content_length_rejected(self):
        import socket

        def raw_request(headers):
            with socket.create_connection(("127.0.0.1", self.port),
                                          timeout=5) as sock:
                sock.sendall(headers)
                chunks = []
                while True:
                    data = sock.recv(4096)
                    if not data:
                        break
                    chunks.append(data)
                return b"".join(chunks).decode("utf-8", "replace")

        # Негативна довжина не вішає потік і відхиляється одразу
        response = raw_request(
            b"POST /login HTTP/1.1\r\nHost: x\r\n"
            b"Content-Type: application/x-www-form-urlencoded\r\n"
            b"Content-Length: -1\r\nConnection: close\r\n\r\n")
        self.assertIn(" 400", response.splitlines()[0])
        # Малформована довжина — 400, не 413 і не зависання
        response = raw_request(
            b"POST /login HTTP/1.1\r\nHost: x\r\n"
            b"Content-Length: abc\r\nConnection: close\r\n\r\n")
        self.assertIn(" 400", response.splitlines()[0])
        # Завелика довжина — 413 без читання тіла
        response = raw_request(
            b"POST /login HTTP/1.1\r\nHost: x\r\n"
            b"Content-Length: 999999999\r\nConnection: close\r\n\r\n")
        self.assertIn(" 413", response.splitlines()[0])
        # Сервер живий після цього
        status, _, _ = Client(self.port).request("GET", "/health")
        self.assertEqual(status, 200)
        # Таймаут з'єднання й ліміт потоків налаштовані
        self.assertGreater(social_app.SocialHandler.timeout, 0)
        self.assertTrue(hasattr(self.server, "request_slots"))

    def test_admin_assignment_is_safe(self):
        import subprocess
        # Службові імена не можна зайняти при реєстрації
        for name in ("admin", "orysa", "support", "moderator"):
            client = Client(self.port)
            status, _, _ = client.request(
                "POST", "/register",
                data={"username": name, "display_name": "X",
                      "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
            self.assertEqual(status, 400, name)
        # ADMIN_USERNAMES більше не видає права автоматично (гонка імені)
        owner = self.register("future_owner")
        os.environ["ADMIN_USERNAMES"] = "future_owner"
        try:
            social_app.init_db(self.db_path)
        finally:
            del os.environ["ADMIN_USERNAMES"]
        row = self.db("SELECT is_admin FROM users WHERE username = ?",
                      ("future_owner",))[0]
        self.assertEqual(row["is_admin"], 0)
        # Призначення й відкликання — лише CLI оператора сервера
        script = str(Path(__file__).resolve().parent.parent
                     / "scripts" / "admin.py")
        result = subprocess.run(
            [sys.executable, script, "--db", self.db_path,
             "grant", "future_owner"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.db("SELECT is_admin FROM users WHERE username = ?",
                      ("future_owner",))[0]
        self.assertEqual(row["is_admin"], 1)
        status, _, _ = owner.request("GET", "/moderation")
        self.assertEqual(status, 200)
        result = subprocess.run(
            [sys.executable, script, "--db", self.db_path,
             "revoke", "future_owner"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.db("SELECT is_admin FROM users WHERE username = ?",
                      ("future_owner",))[0]
        self.assertEqual(row["is_admin"], 0)
        status, _, _ = owner.request("GET", "/moderation")
        self.assertEqual(status, 403)

    def test_export_requires_post_and_password(self):
        user = self.register("export_user")
        self.make_post(user, "мої дані")
        # GET більше не віддає дамп
        status, _, _ = user.request("GET", "/settings/export")
        self.assertIn(status, (404, 405))
        # POST без пароля / з хибним паролем — відмова
        status, _, _ = self.post_form(user, "/settings/export", {})
        self.assertEqual(status, 403)
        status, _, _ = self.post_form(
            user, "/settings/export", {"password": "wrong-password"})
        self.assertEqual(status, 403)
        # POST із паролем — повний експорт + запис в аудит-лог
        status, headers, body = self.post_form(
            user, "/settings/export", {"password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 200, body)
        import json as _json
        payload = _json.loads(body)
        for key in ("stories", "gifts", "animated_gifts", "wallet",
                    "coin_transactions", "bookmarks", "blocks",
                    "poll_votes", "reports", "notifications", "live"):
            self.assertIn(key, payload)
        rows = self.db(
            "SELECT action FROM audit_log WHERE user_id = ?",
            (self.user_id("export_user"),))
        self.assertIn("data_export", [r["action"] for r in rows])

    def test_login_dummy_verify_and_iteration_cap(self):
        # Для неіснуючого користувача теж рахується PBKDF2 (dummy-хеш)
        dummy = social_app._dummy_password_hash()
        self.assertFalse(social_app.verify_password("whatever", dummy))
        self.assertTrue(dummy.startswith("pbkdf2_sha256$"))
        # Аномально велика кількість ітерацій у хеші не вішає сервер
        evil = "pbkdf2_sha256$999999999$00$00"
        self.assertFalse(social_app.verify_password("x", evil))
        # Поведінка входу незмінна: неіснуючий і хибний пароль — однаково 401
        self.register("timing_user")
        guest = Client(self.port)
        status, _, body = guest.request(
            "POST", "/login",
            data={"username": "no_such_user_xyz",
                  "password": "password-123"},
            headers={"Accept": "application/json"})
        self.assertEqual(status, 401)
        status2, _, body2 = guest.request(
            "POST", "/login",
            data={"username": "timing_user", "password": "wrong-password"},
            headers={"Accept": "application/json"})
        self.assertEqual(status2, 401)
        self.assertEqual(body, body2)

    def test_session_rotation_idle_and_device_list(self):
        user = self.register("session_user")
        old_cookie = user.cookies["session"]
        # Зміна пароля ротує поточну сесію: старий токен мертвий
        status, _, body = self.post_form(
            user, "/settings/password",
            {"current_password": "password-123",
             "new_password": "new-password-456"})
        self.assertEqual(status, 303, body)
        self.assertNotEqual(user.cookies["session"], old_cookie)
        stale = Client(self.port)
        stale.cookies["session"] = old_cookie
        status, _, _ = stale.request("GET", "/settings")
        self.assertEqual(status, 303)  # на /login
        # Список сесій у налаштуваннях і вихід з інших пристроїв
        other = Client(self.port)
        status, _, _ = other.request(
            "POST", "/login",
            data={"username": "session_user",
                  "password": "new-password-456"})
        self.assertEqual(status, 303)
        status, _, body = user.request("GET", "/settings")
        self.assertIn("Активні сесії", body)
        self.assertIn("Цей пристрій", body)
        status, _, _ = self.post_form(user, "/settings/sessions/revoke-others")
        self.assertEqual(status, 303)
        status, _, _ = other.request("GET", "/settings")
        self.assertEqual(status, 303)
        # Idle-таймаут: сесія, неактивна довше ліміту, не діє
        self.db(
            "UPDATE sessions SET last_seen_at = '2020-01-01T00:00:00+00:00'"
            " WHERE user_id = ?", (self.user_id("session_user"),))
        status, _, _ = user.request("GET", "/settings")
        self.assertEqual(status, 303)

    def test_cleanup_and_mail_token_scrub(self):
        user = self.register("cleanup_user")
        uid = self.user_id("cleanup_user")
        # Прострочена історія з файлом прибирається cleanup-ом
        upload_dir = Path(self.tmp.name) / "uploads"
        upload_dir.mkdir(exist_ok=True)
        story_file = upload_dir / ("a" * 32 + ".png")
        story_file.write_bytes(b"fake")
        with social_app.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO stories (user_id, body, image_name, media_kind,"
                " created_at, expires_at) VALUES (?, '', ?, 'image', ?, ?)",
                (uid, story_file.name, social_app.now_iso(),
                 "2020-01-01T00:00:00+00:00"))
            conn.execute(
                "INSERT INTO mail_outbox (recipient, subject, body,"
                " created_at) VALUES ('x@example.com', 'reset',"
                " 'link /reset-password?token=SECRETTOKEN123', ?)",
                ("2020-01-01T00:00:00+00:00",))
            conn.commit()
        social_app.cleanup_expired(self.db_path, str(upload_dir))
        self.assertFalse(story_file.exists())
        self.assertEqual(self.db(
            "SELECT COUNT(*) AS c FROM stories WHERE user_id = ?",
            (uid,))[0]["c"], 0)
        body = self.db("SELECT body FROM mail_outbox")[0]["body"]
        self.assertNotIn("SECRETTOKEN123", body)
        # Видалення акаунта прибирає медіа історій і листи
        png = (b"\x89PNG\r\n\x1a\n" + b"\x00" * 8)
        import struct
        import zlib

        def chunk(kind, data):
            c = kind + data
            return (struct.pack(">I", len(data)) + c
                    + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
               + chunk(b"IEND", b""))
        status, _, body = user.post_multipart(
            "/stories", fields={}, file_field="image", filename="s.png",
            file_bytes=png, file_type="image/png")
        self.assertEqual(status, 201, body)
        story_name = self.db(
            "SELECT image_name FROM stories WHERE user_id = ?",
            (uid,))[0]["image_name"]
        story_path = upload_dir / story_name
        self.assertTrue(story_path.exists())
        status, _, _ = self.post_form(
            user, "/settings/delete-account",
            {"confirm_username": "cleanup_user",
             "password": "password-123",
                  "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303)
        self.assertFalse(story_path.exists())

    def test_close_friends_audience(self):
        author = self.register("cf_author")
        friend = self.register("cf_friend")
        outsider = self.register("cf_outsider")
        # Додати друга до близького кола
        status, _, _ = self.post_form(
            author, "/close-friends/cf_friend/toggle")
        self.assertEqual(status, 303)
        rows = self.db("SELECT friend_id FROM close_friends WHERE owner_id = ?",
                       (self.user_id("cf_author"),))
        self.assertEqual([r["friend_id"] for r in rows],
                         [self.user_id("cf_friend")])
        # Допис лише для близьких
        status, _, body = self.post_form(
            author, "/posts",
            {"body": "секрет для своїх", "audience": "close"})
        self.assertEqual(status, 303, body)
        _, _, feed = friend.request("GET", "/")
        self.assertIn("секрет для своїх", feed)
        _, _, feed = outsider.request("GET", "/")
        self.assertNotIn("секрет для своїх", feed)
        _, _, feed = author.request("GET", "/")
        self.assertIn("секрет для своїх", feed)
        guest = Client(self.port)
        _, _, feed = guest.request("GET", "/?feed=all")
        self.assertNotIn("секрет для своїх", feed)
        # Пошук стороннього теж не бачить
        import urllib.parse
        _, _, page = outsider.request(
            "GET", "/search?q=" + urllib.parse.quote("секрет"))
        self.assertNotIn("секрет для своїх", page)
        # Прибрати з кола — доступ зникає
        self.post_form(author, "/close-friends/cf_friend/toggle")
        _, _, feed = friend.request("GET", "/")
        self.assertNotIn("секрет для своїх", feed)

    def test_creator_analytics(self):
        author = self.register("analytics_author")
        fan = self.register("analytics_fan")
        post_id = self.make_post(author, "популярний допис")
        # Перегляд стрічки фанатом рахується один раз на день
        for _ in range(2):
            _, _, html = fan.request("GET", "/?feed=all")
            view = re.search(fr'id="post-{post_id}" data-feed-view="([0-9a-f]{{32}})"', html)
            self.assertIsNotNone(view)
            self.assertEqual(fan.post_json("/feed/views", {
                "views": [{"id": post_id, "receipt": view[1]}]})[0], 200)
        self.assertFalse(self.db("SELECT 1 FROM post_impressions WHERE post_id=?", (post_id,)))
        views = self.db(
            "SELECT COUNT(*) AS c FROM post_views WHERE post_id = ?",
            (post_id,))[0]["c"]
        self.assertEqual(views, 1)
        # Власні перегляди не рахуються
        author.request("GET", "/")
        views = self.db(
            "SELECT COUNT(*) AS c FROM post_views WHERE post_id = ?",
            (post_id,))[0]["c"]
        self.assertEqual(views, 1)
        self.post_form(fan, f"/posts/{post_id}/like")
        self.post_form(fan, "/users/analytics_author/follow")
        status, _, body = author.request("GET", "/analytics")
        self.assertEqual(status, 200)
        self.assertIn("Аналітика", body)
        self.assertIn("популярний допис", body)
        # Гість не бачить аналітику
        status, _, _ = Client(self.port).request("GET", "/analytics")
        self.assertEqual(status, 303)

    def test_web_push_subscriptions_and_queue(self):
        import base64
        author = self.register("push_author")
        fan = self.register("push_fan")
        # Підписка на push
        status, _, body = author.post_json("/push/subscribe", {
            "endpoint": "https://push.example.com/sub/abc",
            "keys": {"p256dh": "BPublicKey", "auth": "authsecret"}})
        self.assertEqual(status, 201, body)
        rows = self.db("SELECT endpoint FROM push_subscriptions"
                       " WHERE user_id = ?", (self.user_id("push_author"),))
        self.assertEqual(len(rows), 1)
        # Некоректний endpoint відхиляється
        status, _, _ = author.post_json("/push/subscribe", {
            "endpoint": "http://insecure.example.com/x",
            "keys": {"p256dh": "k", "auth": "a"}})
        self.assertEqual(status, 400)
        # Лайк ставить push у чергу, коли соціальні пуші увімкнено
        # (типово P2-пуші вимкнені — план сповіщень помічника №18)
        author.post_json("/settings", {
            "notify_likes": "1", "notify_comments": "1",
            "notify_follows": "1", "notify_messages": "1",
            "notify_mentions": "1", "push_social": "1",
            "quiet_start": "0", "quiet_end": "0"})
        post_id = self.make_post(author, "push me")
        self.post_form(fan, f"/posts/{post_id}/like")
        queued = self.db("SELECT kind, status FROM push_outbox"
                         " WHERE user_id = ?", (self.user_id("push_author"),))
        self.assertTrue(any(r["kind"] == "like" for r in queued))
        # VAPID JWT: підпис перевіряється публічним ключем
        priv = bytes(range(1, 33))
        pub = social_app.vapid_public_key(priv)
        token = social_app.vapid_jwt(
            "https://push.example.com", "mailto:team@orysa.example", priv)
        header, payload, signature = token.split(".")
        sig = base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
        self.assertTrue(social_app.ecdsa_p256_verify(
            pub, f"{header}.{payload}".encode(), sig))
        # Відписка
        status, _, _ = author.post_json("/push/unsubscribe", {
            "endpoint": "https://push.example.com/sub/abc"})
        self.assertEqual(status, 200)
        rows = self.db("SELECT endpoint FROM push_subscriptions"
                       " WHERE user_id = ?", (self.user_id("push_author"),))
        self.assertEqual(len(rows), 0)
        # SW має push-обробник
        _, _, sw = Client(self.port).request("GET", "/sw.js")
        self.assertIn("addEventListener(\"push\"", sw)

    def test_voice_retry_receipt(self):
        sender = self.register("note_sender")
        self.register("note_partner")
        def send(key, data=b"audio"):
            return sender.post_multipart(
                "/messages/note_partner/voice",
                fields={"seconds": "2", "client_message_id": key}, file_field="voice",
                filename="voice.webm", file_type="audio/webm",
                file_bytes=bytes.fromhex("1a45dfa3") + data * 20)
        status, _, body = send("record-1")
        self.assertEqual(status, 201, body)
        status, _, retry = send("record-1")
        self.assertEqual(status, 200, retry)
        self.assertTrue(json.loads(retry)["replayed"])
        self.assertEqual(json.loads(retry)["id"], json.loads(body)["id"])
        self.assertEqual(send("record-1", b"other")[0], 409)
        self.assertEqual(send("record-2")[0], 201)
        self.assertEqual(len(self.db("SELECT id FROM messages WHERE sender_id = ?",
                                     (self.user_id("note_sender"),))), 2)

    def test_voice_messages(self):
        sender = self.register("voice_sender")
        partner = self.register("voice_partner")
        outsider = self.register("voice_outsider")
        webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 200
        status, _, body = sender.post_multipart(
            "/messages/voice_partner/voice",
            fields={"seconds": "7"}, file_field="voice",
            filename="voice.webm", file_type="audio/webm", file_bytes=webm)
        self.assertIn(status, (201, 303), body)
        row = self.db(
            "SELECT id, voice_name, voice_seconds FROM messages"
            " WHERE sender_id = ?", (self.user_id("voice_sender"),))[0]
        self.assertTrue(row["voice_name"].endswith(".webm"))
        self.assertEqual(row["voice_seconds"], 7)
        # Учасник слухає, сторонній — ні
        status, headers, _ = partner.request("GET", f"/voice/{row['id']}")
        self.assertEqual(status, 200)
        self.assertIn("audio/webm", str(headers.get("content-type", "")))
        status, headers, _ = partner.request(
            "GET", f"/voice/{row['id']}", headers={"Range": "bytes=0-3"})
        self.assertEqual(status, 206)
        self.assertEqual(headers["content-length"], ["4"])
        self.assertEqual(headers["cache-control"], ["private, no-store"])
        status, _, _ = outsider.request(
            "GET", f"/voice/{row['id']}", headers={"Range": "bytes=0-3"})
        self.assertEqual(status, 404)
        status, _, _ = outsider.request("GET", f"/voice/{row['id']}")
        self.assertEqual(status, 404)
        status, _, _ = Client(self.port).request("GET", f"/voice/{row['id']}")
        self.assertEqual(status, 404)
        # Плеєр у розмові
        _, _, page = partner.request("GET", "/messages/voice_sender")
        self.assertIn("<audio", page)
        self.assertIn("0:07", page)
        # Не аудіо відхиляється
        status, _, _ = sender.post_multipart(
            "/messages/voice_partner/voice",
            file_field="voice", filename="x.txt", file_type="text/plain",
            file_bytes=b"hello world")
        self.assertEqual(status, 400)

    def test_age_gate_rules_and_minor_privacy(self):
        # Молодше 13 — відмова
        kid = Client(self.port)
        status, _, body = kid.request("POST", "/register", data={
            "username": "too_young", "display_name": "Дитина",
            "password": "password-123", "date_of_birth": "2020-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 400)
        # Без прийняття правил — відмова
        status, _, _ = Client(self.port).request("POST", "/register", data={
            "username": "no_rules", "display_name": "Без правил",
            "password": "password-123", "date_of_birth": "1990-01-01"})
        self.assertEqual(status, 400)
        # Без дати народження — відмова
        status, _, _ = Client(self.port).request("POST", "/register", data={
            "username": "no_dob", "display_name": "Без дати",
            "password": "password-123", "rules_accepted": "1"})
        self.assertEqual(status, 400)
        # Підліток 15 років: приватний акаунт за замовчуванням
        import datetime as _dt
        dob = (_dt.date.today() - _dt.timedelta(days=365 * 15 + 30)).isoformat()
        teen = Client(self.port)
        status, _, body = teen.request("POST", "/register", data={
            "username": "teen_user", "display_name": "Підліток",
            "password": "password-123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        row = self.db(
            "SELECT age_band, is_private FROM users WHERE username = 'teen_user'")[0]
        self.assertEqual(row["age_band"], "13-15")
        self.assertEqual(row["is_private"], 1)
        # Точна дата народження не зберігається
        cols = [r["name"] for r in self.db("PRAGMA table_info(users)")]
        self.assertNotIn("date_of_birth", cols)
        self.assertNotIn("birth_date", cols)
        # Незнайомець-дорослий не може писати підлітку
        adult = self.register("adult_stranger")
        status, _, _ = self.post_form(
            adult, "/messages/teen_user", {"body": "привіт"})
        self.assertEqual(status, 403)
        # Дописи приватного підлітка не бачить незнайомець
        self.make_post(teen, "підлітковий секрет")
        _, _, feed = adult.request("GET", "/")
        self.assertNotIn("підлітковий секрет", feed)
        # Дорослий не може підписатися на дитину (вікова межа)
        status, _, body = self.post_form(adult, "/users/teen_user/follow")
        self.assertEqual(status, 403)
        _, _, feed = adult.request("GET", "/")
        # audit-sec7: схвалення дитини не відкриває дорослому її дописи
        self.assertNotIn("підлітковий секрет", feed)
        # Правила доступні
        status, _, body = Client(self.port).request("GET", "/rules")
        self.assertEqual(status, 200)
        self.assertIn("Правила спільноти", body)

    def test_moderation_categories_strikes_appeals(self):
        author = self.register("mod_author")
        reporter = self.register("mod_reporter")
        admin = self.register("mod_admin")
        self.db_write("UPDATE users SET is_admin = 1 WHERE username = 'mod_admin'")
        post_id = self.make_post(author, "образливий вміст")
        # Скарга з категорією
        status, _, body = reporter.post_json(f"/report/post/{post_id}", {
            "category": "bully", "reason": "цькування"})
        self.assertEqual(status, 201, body)
        report = self.db("SELECT * FROM reports WHERE target_id = ?",
                         (post_id,))[0]
        self.assertEqual(report["category"], "bully")
        self.assertGreater(report["priority"], 0)
        # Невідома категорія відхиляється
        status, _, _ = reporter.post_json(f"/report/post/{post_id}", {
            "category": "nonsense", "reason": "x"})
        self.assertEqual(status, 400)
        # Скарга на коментар (інший тип контенту)
        self.post_form(reporter, f"/posts/{post_id}/comments",
                       {"body": "коментар"})
        comment_id = self.db("SELECT id FROM comments")[0]["id"]
        status, _, _ = admin.post_json(f"/report/comment/{comment_id}", {
            "category": "spam", "reason": "спам"})
        self.assertEqual(status, 201)
        # Модератор: видалити допис у карантин + страйк + обмеження
        status, _, body = self.post_form(
            admin, f"/moderation/reports/{report['id']}/delete-post")
        self.assertEqual(status, 303, body)
        self.assertEqual(
            self.db("SELECT COUNT(*) AS c FROM posts WHERE id = ?",
                    (post_id,))[0]["c"], 0)
        evidence = self.db(
            "SELECT snapshot FROM moderation_evidence WHERE report_id = ?",
            (report["id"],))
        self.assertEqual(len(evidence), 1)
        self.assertIn("образливий вміст", evidence[0]["snapshot"])
        strikes = self.db("SELECT * FROM strikes WHERE user_id = ?",
                          (self.user_id("mod_author"),))
        self.assertEqual(len(strikes), 1)
        # Апеляція автора і скасування страйку іншим рішенням
        status, _, _ = self.post_form(author, "/appeals", {
            "strike_id": str(strikes[0]["id"]),
            "body": "Це була цитата з пісні, прошу переглянути."})
        self.assertEqual(status, 303)
        appeal = self.db("SELECT * FROM appeals")[0]
        status, _, _ = self.post_form(
            admin, f"/moderation/appeals/{appeal['id']}/overturn")
        self.assertEqual(status, 303)
        self.assertEqual(
            self.db("SELECT COUNT(*) AS c FROM strikes")[0]["c"], 0)
        self.assertEqual(
            self.db("SELECT status FROM appeals")[0]["status"], "overturned")
        # Аудит містить дії модерації
        actions = [r["action"] for r in self.db("SELECT action FROM audit_log")]
        self.assertTrue(any(a.startswith("moderation") for a in actions))

    def test_spam_filter_holds_link_posts(self):
        spammer = self.register("spam_user")
        watcher = self.register("spam_watcher")
        status, _, body = spammer.post_json("/posts", {
            "body": "купи http://a.example http://b.example http://c.example"})
        self.assertEqual(status, 201, body)
        _, _, feed = watcher.request("GET", "/")
        self.assertNotIn("купи http", feed)
        _, _, feed = spammer.request("GET", "/")
        self.assertIn("купи http", feed)

    def test_recommendations_stage1(self):
        import reco
        # Чисті функції: якість на показ > сирі лічильники
        viral = reco.Post(1, 1, 5, set(), "", likes=9000, comments=800,
                          saves=100, impressions=200000, completion=0.2,
                          author_followers=900000)
        loved = reco.Post(2, 2, 5, set(), "", likes=50, comments=5,
                          saves=90, impressions=1000, completion=0.9,
                          author_followers=500)
        self.assertGreater(reco.quality(loved), reco.quality(viral))
        self.assertAlmostEqual(reco.decay(1.0, 30), 0.5)
        # Інтеграція: збереження вчить інтереси, стрічка пояснює
        viewer = self.register("reco_viewer")
        dancer = self.register("reco_dancer")
        chef = self.register("reco_chef")
        dance_post = self.make_post(dancer, "новий танець #dance")
        self.post_form(viewer, f"/posts/{dance_post}/bookmark")
        interests = self.db(
            "SELECT key, weight FROM user_interests WHERE user_id = ?",
            (self.user_id("reco_viewer"),))
        self.assertTrue(any(r["key"] == "dance" and r["weight"] > 0
                            for r in interests))
        self.make_post(dancer, "ще танець #dance")
        self.make_post(chef, "рецепт борщу #cooking")
        status, _, feed = viewer.request("GET", "/?feed=foryou")
        self.assertEqual(status, 200)
        self.assertIn("Чому я це бачу", feed)
        impressions = self.db(
            "SELECT COUNT(*) AS c FROM post_impressions WHERE user_id = ?",
            (self.user_id("reco_viewer"),))[0]["c"]
        self.assertEqual(impressions, 0)
        self.assertIn("/static/feed-views.js", feed)
        post, receipt = re.search(r'id="post-(\d+)" data-feed-view="([0-9a-f]{32})"', feed).groups()
        packet = {"views": [{"id": int(post), "receipt": receipt}]}
        for _ in range(2):
            self.assertEqual(viewer.post_json("/feed/views", packet)[0], 200)
        self.assertEqual(len(self.db("SELECT id FROM post_impressions WHERE user_id=?",
                                     (self.user_id("reco_viewer"),))), 1)
        # Додивлення відео
        status, _, _ = viewer.post_json(
            f"/posts/{dance_post}/completion", {"fraction": 0.95})
        self.assertEqual(status, 200)
        row = self.db("SELECT fraction FROM post_completions"
                      " WHERE post_id = ?", (dance_post,))[0]
        self.assertAlmostEqual(row["fraction"], 0.95)
        # Скидання інтересів
        self.post_form(viewer, "/settings/interests/reset")
        self.assertEqual(self.db(
            "SELECT COUNT(*) AS c FROM user_interests WHERE user_id = ?",
            (self.user_id("reco_viewer"),))[0]["c"], 0)

    def test_theme_toggle(self):
        user = self.register("theme_user")
        status, headers, _ = user.request("GET", "/theme/light")
        self.assertEqual(status, 303)
        self.assertIn("orysa_theme=light", str(headers.get("set-cookie", "")))
        user.cookies["orysa_theme"] = "light"
        _, _, page = user.request("GET", "/")
        self.assertIn('data-theme="light"', page)
        user.cookies["orysa_theme"] = "dark"
        _, _, page = user.request("GET", "/")
        self.assertIn('data-theme="dark"', page)
        # Невідома тема відхиляється
        status, _, _ = user.request("GET", "/theme/neon")
        self.assertEqual(status, 404)
        # CSS: світлі токени з контрастом і сильний градієнт для тексту
        _, _, css = Client(self.port).request("GET", "/static/styles.css")
        self.assertIn('[data-theme="light"]', css)
        self.assertIn("--gradient-strong", css)
        self.assertIn("--dawn: #B2431F", css)

    def test_accessibility_fixes(self):
        author = self.register("a11y_author")
        # Допис із субтитрами/транскриптом
        status, _, body = author.post_json("/posts", {
            "body": "відео про образ",
            "captions": "Привіт! Сьогодні покажу новий образ."})
        self.assertEqual(status, 201, body)
        post_id = __import__("json").loads(body)["id"]
        status, headers, vtt = Client(self.port).request(
            "GET", f"/posts/{post_id}/captions.vtt")
        self.assertEqual(status, 200)
        self.assertIn("WEBVTT", vtt)
        self.assertIn("Привіт", vtt)
        _, _, feed = author.request("GET", "/")
        self.assertIn("Транскрипт", feed)
        self.assertIn('dir="auto"', feed)
        # Гардероб: aria-pressed і опис аватара, клавіатурний доступ
        _, _, page = author.request("GET", "/avatar")
        self.assertIn("aria-pressed", page)
        self.assertIn('tabindex="0"', page)
        self.assertIn("3D-аватар:", page)
        # aria-current у навігації
        _, _, page = author.request("GET", "/people")
        self.assertIn('href="/search" aria-current="location"', page)
        _, _, search = author.request("GET", "/search")
        self.assertIn('href="/search" aria-current="page"', search)
        # Чат: aria-live
        partner = self.register("a11y_partner")
        _, _, page = author.request("GET", "/messages/a11y_partner")
        self.assertIn('aria-live="polite"', page)
        # CSS: цілі 44px і логічні властивості
        _, _, css = Client(self.port).request("GET", "/static/styles.css")
        self.assertIn("min-height: 44px", css)
        self.assertIn("margin-inline-start", css)

    def test_monetization_readiness(self):
        user = self.register("money_user")
        creator = self.register("money_creator")
        uid = self.user_id("money_user")
        # Тестовий режим: монети лише зароблені; нарахуємо напряму для тесту
        self.db_write(
            "INSERT INTO wallets (user_id, balance) VALUES (?, 2000)"
            " ON CONFLICT(user_id) DO UPDATE SET balance = 2000", (uid,))
        # Orysa+ за зароблені монети, скасування в один дотик
        status, _, body = self.post_form(user, "/plus/subscribe")
        self.assertEqual(status, 303, body)
        sub = self.db("SELECT * FROM subscriptions WHERE user_id = ?",
                      (uid,))[0]
        self.assertEqual(sub["status"], "active")
        self.assertEqual(sub["plan"], "orysa_plus")
        _, _, profile = user.request("GET", "/profile/money_user")
        self.assertIn("Orysa+", profile)
        status, _, _ = self.post_form(user, "/plus/cancel")
        self.assertEqual(status, 303)
        sub = self.db("SELECT * FROM subscriptions WHERE user_id = ?",
                      (uid,))[0]
        self.assertEqual(sub["status"], "cancelled")
        # Сезонний пропуск: прогрес не згорає
        status, _, _ = self.post_form(user, "/season/pass")
        self.assertEqual(status, 303)
        passes = self.db("SELECT * FROM season_passes WHERE user_id = ?",
                         (uid,))
        self.assertEqual(len(passes), 1)
        self.assertEqual(passes[0]["expires_at"], None)
        # Подарунок автору: 70/30 облік
        status, _, body = user.post_json(
            "/users/money_creator/gift", {"gift_key": "rose"})
        self.assertIn(status, (200, 201, 303), body)
        ledger = self.db("SELECT * FROM gift_ledger WHERE recipient_id = ?",
                         (self.user_id("money_creator"),))
        self.assertEqual(len(ledger), 1)
        if ledger:
            row = ledger[0]
            self.assertEqual(
                row["author_share"] + row["platform_share"], row["coins"])
            self.assertGreaterEqual(row["author_share"], row["platform_share"])
        # Бізнес-сторінка
        status, _, _ = self.post_form(user, "/settings/business", {
            "is_business": "1", "business_name": "Крамниця образів",
            "business_category": "Мода"})
        self.assertEqual(status, 303)
        _, _, profile = user.request("GET", "/profile/money_user")
        self.assertIn("Крамниця образів", profile)
        # Прозора сторінка цін
        status, _, page = Client(self.port).request("GET", "/pricing")
        self.assertEqual(status, 200)
        self.assertIn("70%", page)
        self.assertIn("без платного гемблінгу", page)
        # A/B призначення стабільне
        import app as _app
        self.assertEqual(_app.experiment_variant("pricing_layout", uid),
                         _app.experiment_variant("pricing_layout", uid))

    def test_performance_wins(self):
        import gzip as gzip_module
        author = self.register("perf_author")
        post_id = self.make_post(author, "гарячий допис про місто")
        for i in range(10):
            self.post_form(author, f"/posts/{post_id}/comments",
                           {"body": f"коментар номер {i}"})
        _, _, feed = author.request("GET", "/")
        # У картці лише останні 3 коментарі + посилання на всі
        self.assertIn("коментар номер 9", feed)
        self.assertNotIn("коментар номер 0", feed)
        self.assertIn("Показати всі коментарі", feed)
        status, _, page = author.request(
            "GET", f"/posts/{post_id}/comments")
        self.assertEqual(status, 200)
        self.assertIn("коментар номер 0", page)
        # gzip
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        cookie = "; ".join(f"{k}={v}" for k, v in author.cookies.items())
        conn.request("GET", "/", headers={
            "Accept-Encoding": "gzip", "Cookie": cookie})
        response = conn.getresponse()
        raw = response.read()
        self.assertEqual(response.getheader("Content-Encoding"), "gzip")
        self.assertIn("гарячий допис",
                      gzip_module.decompress(raw).decode())
        self.assertEqual(response.version, 11)  # HTTP/1.1 keep-alive
        conn.close()
        # FTS5 пошук знаходить за словом
        import urllib.parse
        _, _, page = author.request(
            "GET", "/search?q=" + urllib.parse.quote("місто"))
        self.assertIn("гарячий допис", page)
        # Keyset-пагінація
        second = self.make_post(author, "другий допис")
        _, _, page = author.request("GET", f"/?before={second}")
        self.assertIn("гарячий допис", page)
        self.assertNotIn("другий допис", page)

    def test_limited_editions_marketplace(self):
        brand = self.register("brand_shop")
        buyer = self.register("market_buyer")
        reseller = self.register("market_reseller")
        self.post_form(brand, "/settings/business", {
            "is_business": "1", "business_name": "Brand",
            "business_category": "Мода"})
        for client, name in ((buyer, "market_buyer"),
                             (reseller, "market_reseller")):
            self.db_write(
                "INSERT INTO wallets (user_id, balance) VALUES (?, 5000)"
                " ON CONFLICT(user_id) DO UPDATE SET balance = 5000",
                (self.user_id(name),))
        # Бізнес створює лімітоване видання з прозорим тиражем
        status, _, body = brand.post_json("/marketplace/editions", {
            "field": "top", "value": "hoodie", "title": "Худі Brand #1",
            "edition_size": 2, "price_coins": 300, "royalty_percent": 5})
        self.assertEqual(status, 201, body)
        edition_id = __import__("json").loads(body)["id"]
        # UGC-творець теж може, з комісією 20%
        status, _, body = buyer.post_json("/marketplace/editions", {
            "field": "top", "value": "hoodie", "title": "UGC худі",
            "edition_size": 10, "price_coins": 10})
        self.assertEqual(status, 201, body)
        ugc = self.db("SELECT creator_type FROM limited_editions"
                      " WHERE title = 'UGC худі'")[0]
        self.assertEqual(ugc["creator_type"], "ugc")
        # Первинна купівля: серійний номер 1 з 2
        status, _, body = buyer.post_json(
            f"/marketplace/editions/{edition_id}/buy")
        self.assertEqual(status, 201, body)
        item = self.db("SELECT * FROM edition_items WHERE owner_id = ?",
                       (self.user_id("market_buyer"),))[0]
        self.assertEqual(item["serial"], 1)
        # Охолодження перепродажу: одразу не можна
        status, _, _ = buyer.post_json(
            f"/marketplace/items/{item['id']}/list", {"price_coins": 1000})
        self.assertEqual(status, 400)
        self.db_write(
            "UPDATE edition_items SET acquired_at ="
            " datetime('now', '-2 days') WHERE id = ?", (item["id"],))
        # Перепродаж: лістинг і купівля з комісією та роялті
        status, _, body = buyer.post_json(
            f"/marketplace/items/{item['id']}/list", {"price_coins": 1000})
        self.assertEqual(status, 201, body)
        listing_id = __import__("json").loads(body)["id"]
        brand_before = self.db(
            "SELECT COALESCE(balance,0) AS b FROM wallets WHERE user_id = ?",
            (self.user_id("brand_shop"),))
        status, _, body = reseller.post_json(
            f"/marketplace/listings/{listing_id}/buy")
        self.assertEqual(status, 200, body)
        item = self.db("SELECT * FROM edition_items WHERE id = ?",
                       (item["id"],))[0]
        self.assertEqual(item["owner_id"], self.user_id("market_reseller"))
        history = self.db(
            "SELECT kind, price_coins FROM ownership_history"
            " WHERE item_id = ? ORDER BY id", (item["id"],))
        self.assertEqual([h["kind"] for h in history], ["mint", "resale"])
        self.assertEqual(history[1]["price_coins"], 1000)
        # Роялті творцю нараховано (5% від 1000 = 50)
        brand_after = self.db(
            "SELECT balance FROM wallets WHERE user_id = ?",
            (self.user_id("brand_shop"),))[0]["balance"]
        before = brand_before[0]["b"] if brand_before else 0
        self.assertGreaterEqual(brand_after - before, 50)
        # Вітрина маркетплейсу показує тираж прозоро
        status, _, page = Client(self.port).request("GET", "/marketplace")
        self.assertEqual(status, 200)
        self.assertIn("Худі Brand #1", page)
        self.assertIn("1/2", page)
        # Рейтинги й гардероб у профілі
        _, _, profile = reseller.request("GET", "/profile/market_reseller")
        self.assertIn("Рейтинг стилю", profile)
        self.assertIn("Гардероб", profile)
