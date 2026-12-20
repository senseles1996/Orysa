"""Розрив чату з Telegram, топ-5: налаштування діалогів
(chat_prefs: закріплення, mute, архів), «Збережені повідомлення»
(чат із собою), форматування й клікабельні згадки/хештеги в
рендері, підтвердження запланованих і безшумних повідомлень,
вкладка спільних медіа діалогу. Плюс міграція таблиці messages
без CHECK (sender_id <> recipient_id)."""

import base64
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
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


class ChatTelegramGapsTest(unittest.TestCase):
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

    def sql(self, query, params=()):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute(query, params).fetchall()
        finally:
            conn.close()

    def user_id(self, username):
        return self.sql(
            "SELECT id FROM users WHERE username = ?",
            (username,))[0][0]

    # -- 1. chat_prefs: закріплення, mute, архів ---------------------

    def test_dialog_prefs_pin_mute_archive(self):
        anna = self.register("tg_anna")
        boris = self.register("tg_boris")
        cara = self.register("tg_cara")
        boris_id = self.user_id("tg_boris")
        cara_id = self.user_id("tg_cara")
        self.assertEqual(boris.post_json(
            "/messages/tg_anna", {"body": "від боріса"})[0], 201)
        self.assertEqual(cara.post_json(
            "/messages/tg_anna", {"body": "від кари"})[0], 201)
        # Кара свіжіша — її діалог перший; закріплення боріса
        # піднімає його діалог над кариним.
        status, _, body = anna.request("GET", "/messages")
        self.assertEqual(status, 200)
        self.assertLess(body.index('href="/messages/tg_cara"'),
                        body.index('href="/messages/tg_boris"'))
        self.assertIn('action="/dialogs/prefs"', body)
        status, _, _ = anna.post_json("/dialogs/prefs", {
            "kind": "dm", "peer_id": boris_id, "pinned": 1})
        self.assertEqual(status, 200)
        status, _, body = anna.request("GET", "/messages")
        self.assertLess(body.index('href="/messages/tg_boris"'),
                        body.index('href="/messages/tg_cara"'))
        self.assertEqual(self.sql(
            "SELECT pinned FROM chat_prefs WHERE kind = 'dm'"
            " AND peer_id = ?", (boris_id,)), [(1,)])
        # Mute: нове повідомлення від боріса не створює сповіщення.
        before = self.sql(
            "SELECT count(*) FROM notifications WHERE kind = 'message'"
            " AND actor_id = ?", (boris_id,))[0][0]
        self.assertEqual(before, 1)
        self.assertEqual(anna.post_json("/dialogs/prefs", {
            "kind": "dm", "peer_id": boris_id, "muted": 1})[0], 200)
        self.assertEqual(boris.post_json(
            "/messages/tg_anna", {"body": "ще одне"})[0], 201)
        after = self.sql(
            "SELECT count(*) FROM notifications WHERE kind = 'message'"
            " AND actor_id = ?", (boris_id,))[0][0]
        self.assertEqual(after, 1)
        # Архів: діалог іде в окремий розділ, розархівування повертає.
        self.assertEqual(anna.post_json("/dialogs/prefs", {
            "kind": "dm", "peer_id": boris_id, "archived": 1})[0], 200)
        status, _, body = anna.request("GET", "/messages")
        self.assertLess(body.index("Архів"),
                        body.index('href="/messages/tg_boris"'))
        self.assertEqual(anna.post_json("/dialogs/prefs", {
            "kind": "dm", "peer_id": boris_id, "archived": 0})[0], 200)
        status, _, body = anna.request("GET", "/messages")
        self.assertNotIn("Розархівувати", body)
        # Валідація: невідомий користувач, погане значення, група
        # для не-учасника.
        self.assertEqual(anna.post_json("/dialogs/prefs", {
            "kind": "dm", "peer_id": 999999, "pinned": 1})[0], 404)
        self.assertEqual(anna.post_json("/dialogs/prefs", {
            "kind": "dm", "peer_id": cara_id, "pinned": 2})[0], 400)
        dora = self.register("tg_dora")
        _, _, raw = cara.post_json(
            "/chats", {"title": "Група Кари", "usernames": "tg_anna"})
        chat_id = json.loads(raw)["id"]
        self.assertEqual(dora.post_json("/dialogs/prefs", {
            "kind": "group", "peer_id": chat_id, "pinned": 1})[0], 404)
        self.assertEqual(cara.post_json("/dialogs/prefs", {
            "kind": "group", "peer_id": chat_id, "pinned": 1})[0], 200)
        status, _, body = cara.request("GET", "/messages")
        self.assertIn("📌", body)

    # -- 2. Збережені повідомлення -----------------------------------

    def test_self_chat_saved_messages(self):
        solo = self.register("tg_solo")
        solo_id = self.user_id("tg_solo")
        status, _, body = solo.post_json(
            "/messages/tg_solo", {"body": "нотатка собі"})
        self.assertEqual(status, 201, body)
        status, _, page = solo.request("GET", "/messages/tg_solo")
        self.assertEqual(status, 200)
        self.assertIn("Збережені повідомлення", page)
        self.assertIn("нотатка собі", page)
        # Запис угорі списку діалогів, із аватаром (рост пересилання
        # бере діалоги саме за a.dialog + .avatar-mini).
        status, _, inbox = solo.request("GET", "/messages")
        self.assertIn('class="person dialog dialog-self"', inbox)
        self.assertIn('href="/messages/tg_solo"', inbox)
        # Фото собі — як звичайне вкладення.
        status, _, body = solo.post_multipart(
            "/messages/tg_solo/attach", file_field="file",
            filename="sun.png", file_bytes=PNG_1PX,
            file_type="image/png")
        self.assertEqual(status, 201, body)
        # Власні повідомлення одразу прочитані, сповіщень собі немає.
        rows = self.sql(
            "SELECT read_at FROM messages WHERE sender_id = ?"
            " AND recipient_id = ?", (solo_id, solo_id))
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r[0] for r in rows))
        self.assertEqual(self.sql(
            "SELECT count(*) FROM notifications WHERE user_id = ?",
            (solo_id,)), [(0,)])
        # Заплановане собі: доставляється, теж без сповіщень.
        due = datetime.now(timezone.utc) + timedelta(hours=1)
        status, _, body = solo.post_json("/messages/tg_solo", {
            "client_message_id": "self-future", "body": "на потім",
            "send_at": due.isoformat()})
        self.assertEqual(status, 201, body)
        self.assertTrue(json.loads(body)["scheduled"])
        with social_app.connect(self.db_path) as conn:
            delivered = social_app.SocialHandler.deliver_scheduled(
                conn, (due + timedelta(minutes=1)).isoformat())
        self.assertIn(solo_id, delivered)
        status, _, page = solo.request("GET", "/messages/tg_solo")
        self.assertIn("на потім", page)
        self.assertEqual(self.sql(
            "SELECT count(*) FROM notifications WHERE user_id = ?",
            (solo_id,)), [(0,)])
        # Секретний чат із собою й далі заборонений.
        status, _, _ = solo.request("GET", "/messages/tg_solo/secret")
        self.assertEqual(status, 403)

    # -- 3. Форматування: статичні гачки + XSS ------------------------

    def test_formatting_hooks_preview_and_xss(self):
        clear_js = (ROOT / "static" / "clear-chat.js").read_text(
            encoding="utf-8")
        # *курсив* однією зірочкою поруч із **жирним**.
        self.assertIn(r"(\*\*|\*|__|\+\+|~~|\x60|>>)", clear_js)
        # Клікабельні @згадки у профіль і #хештеги у пошук по чату,
        # зібрані DOM-вузлами.
        self.assertIn('"/profile/"', clear_js)
        self.assertIn("chat-hashtag", clear_js)
        self.assertIn('"?q="', clear_js)
        # Превʼю списку діалогів знімає й одинарну зірочку, а
        # спойлер не показує взагалі.
        self.assertEqual(social_app.chat_preview("a *b* c"), "a b c")
        self.assertEqual(
            social_app.chat_preview("привіт **усім**"), "привіт усім")
        self.assertNotIn(
            "секрет", social_app.chat_preview("дивись ||секрет||"))
        # HTML із тіла повідомлення на сторінці розмови — лише
        # екранований текст, не розмітка.
        anna = self.register("tg_xanna")
        boris = self.register("tg_xboris")
        payload = "<script>alert(1)</script>"
        self.assertEqual(anna.post_json(
            "/messages/tg_xboris", {"body": payload})[0], 201)
        status, _, page = boris.request("GET", "/messages/tg_xanna")
        self.assertEqual(status, 200)
        self.assertNotIn(payload, page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)

    # -- 4. Заплановані й безшумні (були раніше; підтвердження) -------

    def test_scheduled_and_silent_dm(self):
        anna = self.register("tg_qanna")
        boris = self.register("tg_qboris")
        boris_id = self.user_id("tg_qboris")
        # Безшумне: повідомлення є, сповіщення немає.
        self.assertEqual(anna.post_json("/messages/tg_qboris", {
            "body": "тихо", "silent": True})[0], 201)
        self.assertEqual(self.sql(
            "SELECT count(*) FROM notifications WHERE user_id = ?"
            " AND kind = 'message'", (boris_id,)), [(0,)])
        self.assertEqual(anna.post_json(
            "/messages/tg_qboris", {"body": "гучно"})[0], 201)
        self.assertEqual(self.sql(
            "SELECT count(*) FROM notifications WHERE user_id = ?"
            " AND kind = 'message'", (boris_id,)), [(1,)])
        # Заплановане: у черзі, не в повідомленнях; доставка за часом.
        due = datetime.now(timezone.utc) + timedelta(hours=2)
        status, _, body = anna.post_json("/messages/tg_qboris", {
            "client_message_id": "tg-future", "body": "за розкладом",
            "send_at": due.isoformat()})
        self.assertEqual(status, 201, body)
        self.assertTrue(json.loads(body)["scheduled"])
        status, _, raw = anna.request(
            "GET", "/messages/tg_qboris/scheduled")
        scheduled = json.loads(raw)["scheduled"]
        self.assertEqual([s["body"] for s in scheduled],
                         ["за розкладом"])
        self.assertEqual(self.sql(
            "SELECT count(*) FROM messages WHERE body = 'за розкладом'"),
            [(0,)])
        with social_app.connect(self.db_path) as conn:
            social_app.SocialHandler.deliver_scheduled(
                conn, (due + timedelta(minutes=1)).isoformat())
        self.assertEqual(self.sql(
            "SELECT count(*) FROM messages WHERE body = 'за розкладом'"),
            [(1,)])

    # -- 5. Спільні медіа діалогу --------------------------------------

    def test_conversation_media_tab(self):
        anna = self.register("tg_manna")
        boris = self.register("tg_mboris")
        outsider = self.register("tg_moutsider")
        self.assertEqual(anna.post_json("/messages/tg_mboris", {
            "body": "дивись https://example.com/page тут"})[0], 201)
        status, _, body = anna.post_multipart(
            "/messages/tg_mboris/attach", file_field="file",
            filename="sun.png", file_bytes=PNG_1PX,
            file_type="image/png")
        self.assertEqual(status, 201, body)
        photo_id = json.loads(body)["id"]
        status, _, body = anna.post_multipart(
            "/messages/tg_mboris/attach", file_field="file",
            filename="note.txt", file_bytes=b"plain text note",
            file_type="text/plain")
        self.assertEqual(status, 201, body)
        file_id = json.loads(body)["id"]
        # Лінк на вкладку — у шапці розмови.
        status, _, page = anna.request("GET", "/messages/tg_mboris")
        self.assertIn('href="/messages/tg_mboris/media"', page)
        status, _, media = boris.request(
            "GET", "/messages/tg_manna/media")
        self.assertEqual(status, 200)
        self.assertIn("Медіа та файли", media)
        self.assertIn("Фото", media)
        self.assertIn("Файли", media)
        self.assertIn("Посилання", media)
        self.assertIn(f'href="/attach/{photo_id}"', media)
        self.assertIn(f'href="/attach/{file_id}"', media)
        self.assertIn("https://example.com/page", media)
        # Чужий бачить лише власну (порожню) розмову з цим ніком —
        # доступ рівно той самий, що й у сторінки розмови
        # (_dm_partner): чужі вкладення й посилання не потрапляють.
        status, _, alien = outsider.request(
            "GET", "/messages/tg_manna/media")
        self.assertEqual(status, 200)
        self.assertNotIn(f'href="/attach/{photo_id}"', alien)
        self.assertNotIn(f'href="/attach/{file_id}"', alien)
        self.assertNotIn("https://example.com/page", alien)
        self.assertIn("ще немає спільних медіа", alien)

    # -- Міграція messages без CHECK -----------------------------------

    def test_messages_migration_drops_self_check(self):
        anna = self.register("tg_ganna")
        self.register("tg_gboris")
        anna_id = self.user_id("tg_ganna")
        self.assertEqual(anna.post_json(
            "/messages/tg_gboris", {"body": "старе повідомлення"})[0],
            201)
        mid = self.sql(
            "SELECT id FROM messages WHERE body = 'старе повідомлення'"
            )[0][0]
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT INTO message_reactions"
                " (message_id, user_id, emoji, created_at)"
                " VALUES (?, ?, '❤️', '2026-12-20T00:00:00+00:00')",
                (mid, anna_id))
            conn.execute(
                "INSERT INTO message_saves (user_id, message_id)"
                " VALUES (?, ?)", (anna_id, mid))
            sql = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type = 'table'"
                " AND name = 'messages'").fetchone()[0]
            self.assertNotIn("sender_id <> recipient_id", sql)
            # Імітуємо стару базу: та сама таблиця, але з CHECK.
            old_sql = (sql.rstrip()[:-1]
                       + ", CHECK (sender_id <> recipient_id))")
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("PRAGMA legacy_alter_table = ON")
            conn.executescript(f"""
                ALTER TABLE messages RENAME TO messages_old;
                {old_sql};
                INSERT INTO messages SELECT * FROM messages_old;
                DROP TABLE messages_old;
            """)
            conn.commit()
        finally:
            conn.close()
        # init_db має перебудувати таблицю назад без CHECK.
        social_app.init_db(self.db_path)
        conn = sqlite3.connect(self.db_path)
        try:
            sql = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type = 'table'"
                " AND name = 'messages'").fetchone()[0]
            self.assertNotIn("sender_id <> recipient_id", sql)
            self.assertEqual(conn.execute(
                "SELECT body FROM messages WHERE id = ?",
                (mid,)).fetchone()[0], "старе повідомлення")
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM message_reactions"
                " WHERE message_id = ?", (mid,)).fetchone()[0], 1)
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM message_saves"
                " WHERE message_id = ?", (mid,)).fetchone()[0], 1)
            self.assertEqual(
                conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            conn.close()
        # І чат із собою після міграції працює.
        self.assertEqual(anna.post_json(
            "/messages/tg_ganna", {"body": "після міграції"})[0], 201)


if __name__ == "__main__":
    unittest.main()
