"""Чат-полірування: проба «є старіші» замість len==100, лінк до
найновіших на сторінках історії, розмітка фото під переглядач,
видалення власних вкладень і статичні гачки вибору/клавіатури."""

import base64
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
os.environ.setdefault("DISK_MIN_FREE_MB", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
TS = "2026-12-14T00:00:00+00:00"


class ChatPolishTest(unittest.TestCase):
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

    def register(self, username):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def user_id(self, username):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)).fetchone()[0]
        finally:
            conn.close()

    def fill_dm(self, sender_name, recipient_name, count, body="повідомлення"):
        a_id, b_id = self.user_id(sender_name), self.user_id(recipient_name)
        conn = sqlite3.connect(self.db_path)
        try:
            ids = []
            for i in range(count):
                cur = conn.execute(
                    "INSERT INTO messages (sender_id, recipient_id, body,"
                    " created_at) VALUES (?, ?, ?, ?)",
                    (b_id, a_id, f"{body} {i}", TS))
                ids.append(cur.lastrowid)
            conn.commit()
            return ids
        finally:
            conn.close()

    def test_older_link_probe_dm(self):
        anna = self.register("pol_anna")
        self.register("pol_boris")
        self.fill_dm("pol_anna", "pol_boris", 100)
        status, _, body = anna.request("GET", "/messages/pol_boris")
        self.assertEqual(status, 200)
        # Рівно 100 і старіших немає — кнопки бути не повинно.
        self.assertNotIn("Раніші повідомлення", body)
        self.fill_dm("pol_anna", "pol_boris", 1)
        status, _, body = anna.request("GET", "/messages/pol_boris")
        self.assertEqual(status, 200)
        self.assertIn("Раніші повідомлення", body)

    def test_before_page_links_back_to_newest(self):
        anna = self.register("pol_cara")
        self.register("pol_danylo")
        ids = self.fill_dm("pol_cara", "pol_danylo", 101)
        status, _, body = anna.request(
            "GET", f"/messages/pol_danylo?before={ids[1]}")
        self.assertEqual(status, 200)
        self.assertIn("Найновіші повідомлення", body)
        self.assertIn('href="/messages/pol_danylo"', body)
        # Глибше історії немає — «Раніші» тут теж не показуємо.
        self.assertNotIn("Раніші повідомлення", body)

    def test_older_link_probe_search_and_saved(self):
        anna = self.register("pol_emma")
        self.register("pol_fedir")
        ids = self.fill_dm("pol_emma", "pol_fedir", 100, body="знахідка")
        status, _, body = anna.request(
            "GET", "/messages/pol_fedir?q=" + urllib.parse.quote("знахідка"))
        self.assertEqual(status, 200)
        self.assertNotIn("Раніші повідомлення", body)
        # Збережені: той самий поріг через пробу.
        a_id = self.user_id("pol_emma")
        conn = sqlite3.connect(self.db_path)
        try:
            conn.executemany(
                "INSERT INTO message_saves (user_id, message_id)"
                " VALUES (?, ?)", [(a_id, mid) for mid in ids])
            conn.commit()
        finally:
            conn.close()
        status, _, body = anna.request("GET", "/messages/pol_fedir?saved=1")
        self.assertEqual(status, 200)
        self.assertNotIn("Раніші повідомлення", body)
        extra = self.fill_dm("pol_emma", "pol_fedir", 1, body="знахідка")
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT INTO message_saves (user_id, message_id)"
                " VALUES (?, ?)", (a_id, extra[0]))
            conn.commit()
        finally:
            conn.close()
        status, _, body = anna.request(
            "GET", "/messages/pol_fedir?q=" + urllib.parse.quote("знахідка"))
        self.assertIn("Раніші повідомлення", body)
        status, _, body = anna.request("GET", "/messages/pol_fedir?saved=1")
        self.assertIn("Раніші повідомлення", body)

    def test_older_link_probe_group(self):
        alice = self.register("pol_galia")
        self.register("pol_hrystia")
        _, _, raw = alice.post_json(
            "/chats", {"title": "Полірування", "usernames": "pol_hrystia"})
        chat_id = json.loads(raw)["id"]
        a_id = self.user_id("pol_galia")
        conn = sqlite3.connect(self.db_path)
        try:
            for i in range(100):
                conn.execute(
                    "INSERT INTO chat_group_messages"
                    " (chat_id, sender_id, body, created_at)"
                    " VALUES (?, ?, ?, ?)",
                    (chat_id, a_id, f"групове {i}", TS))
            conn.commit()
        finally:
            conn.close()
        status, _, body = alice.request("GET", f"/chats/{chat_id}")
        self.assertEqual(status, 200)
        self.assertNotIn("Раніші повідомлення", body)
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT INTO chat_group_messages"
                " (chat_id, sender_id, body, created_at)"
                " VALUES (?, ?, ?, ?)", (chat_id, a_id, "групове 100", TS))
            conn.commit()
        finally:
            conn.close()
        status, _, body = alice.request("GET", f"/chats/{chat_id}")
        self.assertEqual(status, 200)
        self.assertIn("Раніші повідомлення", body)

    def test_photo_markup_and_delete_own_attachment(self):
        anna = self.register("pol_iryna")
        boris = self.register("pol_jurij")
        self.assertEqual(
            anna.post_json("/users/pol_jurij/follow", {})[0], 200)
        self.assertEqual(
            boris.post_json("/users/pol_iryna/follow", {})[0], 200)
        status, _, body = anna.post_multipart(
            "/messages/pol_jurij/attach", file_field="file",
            filename="sun.png", file_bytes=PNG_1PX, file_type="image/png")
        self.assertEqual(status, 201, body)
        message_id = json.loads(body)["id"]
        status, _, page = anna.request("GET", "/messages/pol_jurij")
        self.assertEqual(status, 200)
        self.assertIn('class="chat-photo-link"', page)
        self.assertIn(f'href="/attach/{message_id}"', page)
        self.assertIn(f'src="/attach/{message_id}"', page)
        # Чуже вкладення видалити не можна, власне — можна (раніше
        # сервер дозволяв видаляти лише власний голий текст).
        status, _, _ = boris.post_json(
            f"/messages/pol_iryna/{message_id}/delete", {})
        self.assertEqual(status, 403)
        status, _, _ = anna.post_json(
            f"/messages/pol_jurij/{message_id}/delete", {})
        self.assertEqual(status, 200)
        conn = sqlite3.connect(self.db_path)
        try:
            self.assertIsNone(conn.execute(
                "SELECT id FROM messages WHERE id = ?",
                (message_id,)).fetchone())
        finally:
            conn.close()

    def test_static_hooks(self):
        app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        clear_js = (ROOT / "static" / "clear-chat.js").read_text(
            encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        app_py = (ROOT / "app.py").read_text(encoding="utf-8")
        # Переглядач фото в чаті.
        self.assertIn("chat-photo-viewer", app_js)
        self.assertIn("openChatPhoto", app_js)
        self.assertIn(".chat-photo-link", css)
        # Множинний вибір повідомлень.
        self.assertIn("enterSelect", clear_js)
        self.assertIn("Вибрати повідомлення", clear_js)
        # Клавіатура: вміст перебудовується, а не перекривається.
        self.assertIn("interactive-widget=resizes-content", app_py)
        self.assertIn("positionComposer", app_js)
        self.assertIn("--chat-inset", app_js)


if __name__ == "__main__":
    unittest.main()
