"""Цитати в особистих чатах у відповіді poll і після оновлення сторінки."""
import json
import tempfile
import threading
import unittest
from pathlib import Path

import test_app
import app


class QuoteLinksTest(unittest.TestCase):
    register = test_app.SocialNetworkTest.register

    @classmethod
    def setUpClass(cls):
        folder = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.db_path = str(Path(folder) / "messages.db")
        server = app.make_server("127.0.0.1", 0, cls.db_path)
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.port = server.server_address[1]

    def send(self, client, peer, body, reply_to=None):
        status, _, raw = client.post_json(
            "/messages/" + peer, {"body": body, "reply_to": reply_to})
        self.assertEqual(status, 201, raw)
        return json.loads(raw)["id"]

    def poll(self, client, peer, after=0):
        status, _, raw = client.request("GET", f"/messages/{peer}/poll?after={after}")
        self.assertEqual(status, 200, raw)
        return json.loads(raw)["messages"]

    def test_reply_before_cursor_and_in_history(self):
        anna, _ = self.register("quoteanna", "Анна")
        ivan, _ = self.register("quoteivan", "Іван")
        first = self.send(anna, "quoteivan", "<Привіт>")
        second = self.send(anna, "quoteivan", "<Привіт>")
        answer = self.send(ivan, "quoteanna", "Вітаю", first)
        self.send(ivan, "quoteanna", "Ще одне", answer)
        incoming = self.poll(anna, "quoteivan", second)
        self.assertEqual([m["reply_to_id"] for m in incoming], [first, answer])
        self.assertEqual([m["reply_to_id"] for m in self.poll(ivan, "quoteanna")],
                         [None, None, first, answer])
        status, _, page = anna.request("GET", "/messages/quoteivan")
        self.assertEqual(status, 200)
        self.assertIn(f'<blockquote class="bubble-quote" data-reply-to="{first}">'
                      '&lt;Привіт&gt;</blockquote>', page)
        self.assertNotIn(f'data-reply-to="{second}"', page)

    def test_reply_to_voice(self):
        lesia, _ = self.register("quotelesia", "Леся")
        ira, _ = self.register("quoteira", "Іра")
        status, _, raw = ira.post_multipart(
            "/messages/quotelesia/voice", file_field="voice", filename="note.wav",
            file_bytes=b"RIFF\x04\x00\x00\x00WAVE", file_type="audio/wav")
        self.assertEqual(status, 201, raw)
        voice = json.loads(raw)["id"]
        self.send(lesia, "quoteira", "Почула", voice)
        self.assertEqual(self.poll(ira, "quotelesia", voice)[0]["reply_to_id"], voice)
        status, _, page = ira.request("GET", "/messages/quotelesia")
        self.assertEqual(status, 200)
        self.assertIn(f'data-reply-to="{voice}">Голосове повідомлення</blockquote>', page)

    def test_no_reference_to_other_chat(self):
        maks, _ = self.register("quotemaks", "Макс")
        olha, _ = self.register("quoteolha", "Оля")
        self.register("quoteinna", "Інна")
        private = self.send(maks, "quoteinna", "Приватне")
        public_id = self.send(maks, "quoteolha", "Привіт", private)
        self.assertIsNone(self.poll(olha, "quotemaks")[0]["reply_to_id"])
        # Навіть помилкове посилання в старій базі не розкриває чужу розмову.
        with app.connect(self.db_path) as conn:
            conn.execute("UPDATE messages SET reply_to_id = ? WHERE id = ?",
                         (private, public_id))
        self.assertIsNone(self.poll(olha, "quotemaks")[0]["reply_to_id"])
        status, _, page = olha.request("GET", "/messages/quotemaks")
        self.assertEqual(status, 200)
        self.assertNotIn("Приватне", page)
        self.assertNotIn('class="bubble-quote"', page)
