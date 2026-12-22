"""Вкладення в особистих повідомленнях: меню «+» (фото, документ,
файл), перевірка за сигнатурою, ліміти розміру, доступ лише
учасникам розмови."""

import base64
import shutil
import subprocess
import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
# Тестовий /tmp може бути маленьким tmpfs: не спрацьовувати на
# дисковий запобіжник _media_guard (його окремо тестує test_beta_deploy).
os.environ.setdefault("DISK_MIN_FREE_MB", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402

# Справжній 1x1 PNG (проходить inspect_image за сигнатурою й розмірами).
PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
ZIP_BYTES = b"PK\x03\x04" + b"\x14\x00\x06\x00" + b"\x00" * 64


class ChatAttachTest(unittest.TestCase):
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

    def pair(self, a_name, b_name):
        a = self.register(a_name)
        b = self.register(b_name)
        self.assertEqual(a.post_json(f"/users/{b_name}/follow", {})[0], 200)
        self.assertEqual(b.post_json(f"/users/{a_name}/follow", {})[0], 200)
        return a, b

    def send(self, client, partner, filename, payload, file_type):
        return client.post_multipart(
            f"/messages/{partner}/attach", file_field="file",
            filename=filename, file_bytes=payload, file_type=file_type)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_private_video_note(self):
        sender, recipient = self.pair("note_from", "note_to")
        outsider = self.register("note_other")
        clip = subprocess.check_output([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=320x240:d=1",
            "-f", "lavfi", "-i", "sine=d=1", "-c:v", "libvpx", "-c:a", "libopus",
            "-f", "webm", "pipe:1"])
        def send(payload):
            return sender.post_multipart("/messages/note_to/attach",
                fields={"circle":"1", "client_message_id":"note-1"}, file_field="file",
                filename="camera.webm", file_bytes=payload, file_type="video/webm")
        self.assertEqual(send(clip[:70])[0], 400)
        status, _, result = send(clip)
        self.assertEqual(status, 201, result)
        mid = json.loads(result)["id"]
        self.assertTrue(json.loads(send(clip)[2])["replayed"])
        path = f"/attach/{mid}"
        for user in (sender, recipient):
            status, headers, _ = user.request("GET", path, headers={"Range":"bytes=0-80"})
            self.assertEqual(status, 206)
            self.assertIn("video/mp4", headers["content-type"])
            self.assertIn("private, no-store", headers["cache-control"])
        self.assertEqual(outsider.request("GET", path, headers={"Range":"bytes=0-80"})[0], 404)
        page = recipient.request("GET", "/messages/note_from")[2]
        self.assertIn('class="chat-circle-video"', page)
        self.assertIn('video-notes.js', page)
        with social_app.connect(self.server.RequestHandlerClass.db_path) as db:
            name = db.execute("SELECT attach_name FROM messages WHERE id=?", (mid,)).fetchone()[0]
        self.assertEqual(sender.request("GET", "/media/" + name)[0], 404)
        target = Path(self.server.RequestHandlerClass.upload_dir) / name
        frame = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(target), "-frames:v", "1",
                                         "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"])
        self.assertEqual(len(frame), 480 * 480 * 3)
        self.assertLess(max(frame[:3]), 15)
        self.assertGreater(frame[(480*240+240)*3], 200)
        self.assertEqual(sender.post_json(f"/messages/note_to/{mid}/delete", {})[0], 200)
        self.assertFalse(target.exists())
        self.assertEqual(recipient.request("GET", path)[0], 404)
        self.assertEqual(send(clip)[0], 409)

    def test_my_reaction_matches_history_and_updates(self):
        a, b = self.pair("react_from", "react_to")
        mid = json.loads(a.post_json("/messages/react_to", {"body":"test"})[2])["id"]
        path = f"/messages/react_from/{mid}/react"
        for _ in range(2):
            result = json.loads(b.post_json(path, {"emoji":"❤️", "active":True})[2])
            self.assertEqual(result["reactions"], ["❤️ 1"])
        for user, target, chosen in [(a, "react_to", ""), (b, "react_from", "❤️")]:
            data = json.loads(user.request("GET", f"/messages/{target}/poll?after=0&revision=0")[2])
            self.assertEqual(data["messages"][0]["my_reaction"], chosen)
            self.assertEqual(data["changes"][0]["my_reaction"], chosen)
            self.assertIn(f'data-dm-reaction="{chosen}"', user.request("GET", f"/messages/{target}")[2])
        self.assertEqual(json.loads(b.post_json(path, {"emoji":"🔥"})[2])["reactions"], ["🔥 1"])
        self.assertEqual(json.loads(b.post_json(path, {"emoji":"🔥"})[2])["reactions"], [])
        self.assertEqual(b.post_json(path, {"emoji":"😻"})[0], 200)
        for client, target in ((a,"react_to"),(b,"react_from")):
            poll = json.loads(client.request("GET", f"/messages/{target}/poll?after=0&revision=0")[2])
            self.assertEqual(poll["messages"][0]["reactions"], ["😻 1"])

    def test_photo_attachment_flow(self):
        anna, boris = self.pair("att_anna", "att_boris")
        status, _, body = self.send(anna, "att_boris", "sunset.png",
                                    PNG_1PX, "image/png")
        self.assertEqual(status, 201, body)
        message_id = json.loads(body)["id"]
        # Фото показується в розмові картинкою в обох учасників.
        for client in (anna, boris):
            status, _, page = client.request("GET", "/messages/att_boris"
                                             if client is anna else
                                             "/messages/att_anna")
            self.assertEqual(status, 200)
            self.assertIn(f'src="/attach/{message_id}"', page)
            self.assertIn('class="chat-photo"', page)
        # Віддача фото — лише учасникам, inline і з типом картинки.
        status, headers, _ = boris.request("GET", f"/attach/{message_id}")
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"][0], "image/png")
        stranger = self.register("att_stranger")
        status, _, _ = stranger.request("GET", f"/attach/{message_id}")
        self.assertEqual(status, 404)
        # Poll API несе вкладення для живого рендеру без перезавантаження.
        status, _, body = boris.request(
            "GET", "/messages/att_anna/poll?after=0")
        self.assertEqual(status, 200)
        messages = json.loads(body)["messages"]
        mine = [m for m in messages if m["id"] == message_id]
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]["attach"]["kind"], "image")
        self.assertEqual(mine[0]["attach"]["label"], "sunset.png")

    def test_attachment_receipt_and_inbox(self):
        anna, bob = self.pair("retry_ann", "retry_bob")

        def upload(name, data):
            return anna.post_multipart(
                "/messages/retry_bob/attach", fields={"client_message_id":"picture_1"},
                file_field="file", filename=name, file_bytes=data, file_type="image/png")

        status, _, result = upload("lake.png", PNG_1PX)
        self.assertEqual(status, 201)
        status, _, replay = upload("lake.png", PNG_1PX)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(replay)["replayed"])
        self.assertEqual(json.loads(replay)["id"], json.loads(result)["id"])
        self.assertEqual(upload("other.png", PNG_1PX)[0], 409)
        self.assertEqual(upload("notes.pdf", PDF_BYTES)[0], 409)
        self.assertIn('dialog-preview">Фото</span>', bob.request("GET", "/messages")[2])

    def test_document_and_file_cards(self):
        anna, boris = self.pair("att2_anna", "att2_boris")
        status, _, body = self.send(anna, "att2_boris", "Звіт.pdf",
                                    PDF_BYTES, "application/pdf")
        self.assertEqual(status, 201, body)
        pdf_id = json.loads(body)["id"]
        status, _, body = self.send(anna, "att2_boris", "notes.txt",
                                    "привіт, це нотатки".encode("utf-8"),
                                    "text/plain")
        self.assertEqual(status, 201, body)
        txt_id = json.loads(body)["id"]
        status, _, page = boris.request("GET", "/messages/att2_anna")
        self.assertEqual(status, 200)
        # Файли — карткою з назвою й розміром, не картинкою.
        self.assertIn('class="chat-file"', page)
        self.assertIn("Звіт.pdf", page)
        self.assertIn("notes.txt", page)
        self.assertIn("КБ", page)
        # Завантаження документа — attachment із типом PDF.
        status, headers, raw = boris.request("GET", f"/attach/{pdf_id}")
        self.assertEqual(status, 200)
        self.assertEqual(headers["content-type"][0], "application/pdf")
        self.assertIn("attachment", headers["content-disposition"][0])
        # Кирилична назва не ламає заголовок і їде як filename*.
        self.assertIn("filename*=UTF-8''", headers["content-disposition"][0])
        self.assertEqual(raw.encode("utf-8", "surrogateescape")
                         if isinstance(raw, str) else raw, PDF_BYTES)
        status, _, _ = anna.request("GET", f"/attach/{txt_id}")
        self.assertEqual(status, 200)

    def test_rejects_bad_types_and_oversize(self):
        anna, _boris = self.pair("att3_anna", "att3_boris")
        # Виконуваний файл поза білим списком.
        status, _, _ = self.send(anna, "att3_boris", "evil.exe",
                                 b"MZ" + b"\x00" * 128,
                                 "application/octet-stream")
        self.assertEqual(status, 400)
        # Розширення .pdf, а вміст — не PDF.
        status, _, _ = self.send(anna, "att3_boris", "fake.pdf",
                                 PNG_1PX, "application/pdf")
        self.assertEqual(status, 400)
        # Розширення .png, а вміст — не картинка.
        status, _, _ = self.send(anna, "att3_boris", "fake.png",
                                 PDF_BYTES, "image/png")
        self.assertEqual(status, 400)
        # DOCX — це ZIP-контейнер: сигнатура PK проходить.
        status, _, body = self.send(anna, "att3_boris", "doc.docx",
                                    ZIP_BYTES,
                                    "application/vnd.openxmlformats-"
                                    "officedocument.wordprocessingml."
                                    "document")
        self.assertEqual(status, 201, body)
        # Порожній запит без файла.
        status, _, _ = anna.post_multipart("/messages/att3_boris/attach")
        self.assertEqual(status, 400)
        # Понад ліміт вкладення (10 МБ) — 413, як у голосових.
        big = b"a" * (10 * 1024 * 1024 + 1)
        status, _, _ = self.send(anna, "att3_boris", "big.txt", big,
                                 "text/plain")
        self.assertEqual(status, 413)

    def test_conversation_has_attach_menu(self):
        anna, _boris = self.pair("att4_anna", "att4_boris")
        status, _, page = anna.request("GET", "/messages/att4_boris")
        self.assertEqual(status, 200)
        # Один-єдиний плюс: меню вкладень живе всередині форми
        # повідомлення, біля поля введення.
        self.assertEqual(page.count('class="attach-menu"'), 1)
        self.assertEqual(page.count("attach-plus"), 1)
        form_at = page.index('class="comment-form message-form"')
        menu_at = page.index('class="attach-menu"')
        form_end = page.index("</form>", form_at)
        self.assertTrue(form_at < menu_at < form_end)
        # Шит: три пункти без кнопок «Надіслати» й без емодзі —
        # вибраний файл надсилається одразу.
        sheet = page[menu_at:page.index("</details>", menu_at)]
        self.assertNotIn("attach-send", sheet)
        self.assertNotIn("<button", sheet)
        for emoji in ("🖼", "📄", "📎"):
            self.assertNotIn(emoji, sheet)
        self.assertEqual(sheet.count('class="attach-input"'), 3)
        self.assertIn("image/png,image/jpeg,image/gif,image/webp", sheet)
        self.assertIn(".pdf,.doc,.docx", sheet)
        # Точка надсилання одна на все меню.
        self.assertIn('data-action="/messages/att4_boris/attach"', page)
        # Без JS — компактний фолбек із реальною формою на /attach.
        self.assertIn('class="attach-fallback"', page)
        self.assertIn('action="/messages/att4_boris/attach"', page)

    def test_attach_respects_dm_safety(self):
        # Ті самі правила пари, що й для голосових: дорослий не пише
        # (і не шле вкладень) дитині 13–15 років.
        adult = self.register("att5_adult")
        teen_dob = (datetime.now(timezone.utc)
                    - timedelta(days=int(14 * 365.25))).strftime("%Y-%m-%d")
        teen = Client(self.port)
        status, _, body = teen.request(
            "POST", "/register",
            data={"username": "att5_teen", "display_name": "att5_teen",
                  "password": "secret123", "date_of_birth": teen_dob,
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        status, _, _ = self.send(adult, "att5_teen", "a.txt",
                                 b"hello", "text/plain")
        self.assertEqual(status, 403)
        # І навпаки: заблокованому користувачу вкладення не проходить.
        anna, boris = self.pair("att5_anna", "att5_boris")
        status, _, _ = boris.post_json("/users/att5_anna/block", {})
        self.assertEqual(status, 200)
        status, _, _ = self.send(anna, "att5_boris", "a.txt",
                                 b"hello", "text/plain")
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
