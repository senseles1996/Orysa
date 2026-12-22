"""No network or third-party keys are needed for these checks."""
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
import tempfile
import threading
import unittest
from unittest.mock import patch

import app
import discovery


class ChannelVideosTest(unittest.TestCase):
    def setUp(self):
        self.first = discovery._Channel("channelA", "A", "uk", "science")
        self.second = discovery._Channel("channelB", "B", "en", "nature")
        catalog = patch.object(discovery, "_catalog", (self.first, self.second))
        catalog.start()
        self.addCleanup(catalog.stop)
        self.first.due = self.second.due = discovery.time.monotonic() + 120

    def test_player_policy_and_files_do_not_follow_keepalive_to_the_next_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            server = app.make_server("127.0.0.1", 0, tmp + "/channel.db")
            threading.Thread(target=server.serve_forever, daemon=True).start()
            http = HTTPConnection("127.0.0.1", server.server_port, timeout=8)
            try:
                for path, embeds, covers in [("/watch?mode=channels", True, True),
                                             ("/watch", False, False),
                                             ("/live", True, False),
                                             ("/install", False, False)]:
                    http.request("GET", path)
                    res = http.getresponse()
                    html = res.read().decode()
                    self.assertEqual(res.status, 200)
                    self.assertFalse(res.will_close)
                    csp = res.getheader("Content-Security-Policy")
                    self.assertEqual("i.ytimg.com" in csp, covers)
                    self.assertEqual("youtube-nocookie.com" in csp, embeds)
                    self.assertEqual("/static/channel-player.js" in html, embeds)
            finally:
                http.close()
                server.shutdown()
                server.server_close()

    @staticmethod
    def entry(channel, key, age=0):
        date = (datetime.now(timezone.utc) - timedelta(days=age)).isoformat()
        return f"""<entry><channelId>{channel}</channelId><videoId>{key}</videoId>
            <title>Science &amp; nature</title><published>{date}</published>
            <link href="https://example.org/other"/></entry>"""

    def test_rotation_scope_and_cache(self):
        feed = ("<feed>" + self.entry("channelA", "first-video", 11)
                + self.entry("channelA", "third-video", 15)
                + self.entry("channelB", "wrong-owner")
                + self.entry("channelA", "stale-video", 46)
                + self.entry("channelA", "bad-id")
                + "</feed>").encode()
        other = ("<feed>" + self.entry("channelB", "other-video")
                 + self.entry("channelB", "first-video", 1) + "</feed>").encode()
        with patch.object(discovery, "_read", side_effect=[feed, other, TimeoutError()]):
            self.first.refresh()
            self.second.refresh()
            with self.assertLogs(level="WARNING"):
                self.first.refresh()
        data = discovery.video_edition()
        self.assertFalse(data["pending"])
        self.assertEqual([c["link"] for c in data["items"]],
                         ["https://www.youtube.com/watch?v=" + code
                          for code in ("first-video", "other-video", "third-video")])
        self.assertEqual([c["topic"] for c in data["items"]], ["science", "nature", "science"])
        self.assertNotIn("topic", self.first.cards[0])
        self.assertEqual(data["retryAfter"], 300)

    def test_same_refresh_is_shared_and_expired_items_disappear(self):
        self.first.due = 0
        self.first.cards = [{"date": (datetime.now(timezone.utc) - timedelta(days=46)).isoformat()}]
        with patch.object(discovery._workers, "submit") as submit:
            for _ in range(5):
                result = discovery.video_edition()
                self.assertTrue(result["pending"])
                self.assertEqual(result["items"], [])
                self.assertEqual(result["retryAfter"], 3)
            submit.assert_called_once_with(self.first.refresh)


if __name__ == "__main__":
    unittest.main()
