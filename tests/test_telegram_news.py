"""Dedicated Telegram news bot. All HTTP traffic in these tests is simulated."""
from datetime import datetime, timezone
import json
import os
import threading
import time
import unittest
from unittest.mock import patch

import telegram_news as news

TOKEN = "12345678:" + "x" * 35
CHANNELS = "@News_Room:-1001234567890,@other_channel:-1009876543210:en"
CHAT = dict(id=-1001234567890, type="channel", username="NEWS_ROOM")
NOW = 1_800_000_000


def update(uid=1, mid=5, *, edit=False, **changes):
    post = dict(chat=CHAT, message_id=mid, date=NOW, text="Новина\n\nЦілий текст.\nНаступний абзац.")
    post.update(changes)
    return {"update_id": uid, "edited_channel_post" if edit else "channel_post": post}


class TelegramNewsTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, ORYSA_NEWS_TELEGRAM_TOKEN=TOKEN, ORYSA_NEWS_TELEGRAM_CHANNELS=CHANNELS)
        env.start()
        self.addCleanup(env.stop)
        cache = patch.object(news, "_feed", None)
        cache.start()
        self.addCleanup(cache.stop)
        network = patch.object(news, "HTTPSConnection")
        self.https = network.start()
        self.addCleanup(network.stop)
        self.feed = news._Feed(news._config())

    def test_default_off_and_invalid_settings_never_connect(self):
        for token, channels in [("", ""), ("", CHANNELS), (TOKEN, ""), ("bad/path", CHANNELS),
                                (TOKEN, "@news_room"), (TOKEN, "-1001234567890"),
                                (TOKEN, CHANNELS + ",@renamed:-1001234567890"),
                                (TOKEN, CHANNELS + ",@News_Room:-1001111111111"),
                                (TOKEN, CHANNELS + ",@news.evil:-1001111111111")]:
            with patch.dict(os.environ, ORYSA_NEWS_TELEGRAM_TOKEN=token, ORYSA_NEWS_TELEGRAM_CHANNELS=channels):
                self.assertFalse(news.enabled())
                self.assertEqual(news.edition(), [])
        self.https.assert_not_called()

    def test_public_identity_text_and_caption_only(self):
        other = dict(id=-1009876543210, type="channel", username="other_channel")
        posts, offset = self.feed.merge([
            update(1, entities=[{"type":"text_link", "url":"https://untrusted.invalid"}]),
            update(2, text=None, caption="World\nNews today", chat=other, video={"file_id":"private"}),
            {"update_id":3, "message":update()["channel_post"]}], NOW)
        self.assertEqual(offset, 4)
        self.assertEqual(posts[CHAT["id"], 5][1], dict(
            title="Новина", source="@news_room · Telegram", lang="uk", video=False,
            date=datetime.fromtimestamp(NOW, timezone.utc).isoformat(), link="https://t.me/news_room/5",
            body=["Цілий текст.", "Наступний абзац."]))
        self.assertEqual(posts[other["id"], 5][1]["lang"], "en")
        self.assertEqual(posts[other["id"], 5][1]["body"], ["News today"])
        self.https.assert_not_called()

    def test_unapproved_private_spoiler_and_forwarded_posts_ignored(self):
        for fields in [dict(chat=dict(CHAT, id=-1000000001234)), dict(chat=dict(CHAT, username="renamed")),
                       dict(chat=dict(CHAT, type="group")), dict(chat=dict(CHAT, username=None)),
                       dict(chat=dict(CHAT, has_protected_content=True)), dict(has_protected_content=True),
                       dict(forward_origin={"type":"channel"}), dict(forward_from_chat=CHAT),
                       dict(is_automatic_forward=True), dict(is_paid_post=True), dict(text=None),
                       dict(entities=[{"type":"spoiler"}]), dict(text=" " * 50), dict(text="x" * 4097),
                       dict(date=NOW + 301), dict(date=NOW - 86401), dict(date="invalid")]:
            with self.subTest(fields=fields):
                self.assertEqual(self.feed.merge([update(**fields)], NOW), ({}, 2))

    def test_edits_deduplication_and_retractions(self):
        edited = update(3, edit=True, text="Зміна\nВиправлений текст")
        self.feed.posts, self.feed.offset = self.feed.merge([edited, update(1), update(1)], NOW)
        self.assertEqual(len(self.feed.posts), 1)
        self.assertEqual(next(iter(self.feed.posts.values()))[1]["body"], ["Виправлений текст"])
        self.assertEqual(self.feed.merge([update(1)], NOW), (self.feed.posts, 4))
        self.assertEqual(self.feed.merge([update(4, edit=True, has_protected_content=True)], NOW), ({}, 5))
        self.assertEqual(self.feed.merge([update(5, 9, chat=dict(CHAT, username=None))], NOW), ({}, 6))

    def test_cursor_limits_failure_backoff_and_expiry(self):
        response = self.https.return_value.getresponse.return_value
        response.status = 200
        updates = [update(n, n, date=NOW - n, text=f"News {n}") for n in range(1, news._BATCH + 1)]
        response.read.return_value = json.dumps(dict(ok=True, result=updates)).encode()
        news._feed = self.feed
        with patch.object(news.time, "time", return_value=NOW):
            self.feed.refresh()
            self.https.assert_called_once_with("api.telegram.org", timeout=5)
            method, path, payload, headers = self.https.return_value.request.call_args.args
            self.assertEqual((method, path, headers["Content-Type"]), ("POST", f"/bot{TOKEN}/getUpdates", "application/json"))
            self.assertEqual(json.loads(payload), dict(offset=0, limit=news._BATCH, timeout=2,
                             allowed_updates=["channel_post", "edited_channel_post"]))
            response.read.assert_called_once_with(news._MAX_BYTES + 1)
            self.assertEqual(self.feed.offset, news._BATCH + 1)
            cards = news.edition()
            self.assertEqual(len(cards), news._MAX_POSTS)
            self.assertEqual(cards[0]["title"], "News 1")
            self.assertNotIn(TOKEN, json.dumps(cards))
            cards[0]["body"].clear()
            with self.assertNoLogs(level="DEBUG"):
                for status, data in [(302, b""), (200, b"{}"), (200, b"["), (200, b"x" * (news._MAX_BYTES+1))]:
                    response.status = status
                    response.read.return_value = data
                    self.feed.refresh()
                response.read.side_effect = TimeoutError(TOKEN)
                self.feed.refresh()
            self.assertEqual(json.loads(self.https.return_value.request.call_args.args[2])["offset"], news._BATCH+1)
            self.assertGreater(self.feed.due, time.monotonic()+50)
            self.assertEqual(news.edition()[0]["body"], ["News 1"])
        with patch.object(news.time, "time", return_value=NOW+86401):
            self.assertEqual(news.edition(), [])

    def test_no_parallel_polls_and_no_leak_after_revoking_consent(self):
        started, release = threading.Event(), threading.Event()
        workers = []

        def paused(token, offset):
            workers.append(threading.current_thread())
            started.set()
            release.wait(3)
            return [update(date=int(time.time()))]

        with patch.object(news, "_updates", side_effect=paused) as fetch:
            try:
                self.assertTrue(news.enabled())
                self.assertEqual(news.edition(), [])
                self.assertTrue(started.wait(2))
                self.assertTrue(news._feed.loading)
                self.assertEqual(news.edition(), [])
                fetch.assert_called_once()
                os.environ.pop("ORYSA_NEWS_TELEGRAM_CHANNELS")
                self.assertEqual(news.edition(), [])
            finally:
                release.set()
                for worker in workers:
                    worker.join(2)
            self.assertIsNone(news._feed)
            self.assertEqual(news.edition(), [])


if __name__ == "__main__":
    unittest.main()
