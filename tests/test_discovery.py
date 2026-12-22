"""Exercise independent RSS caches and safe headline links without a network."""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import unittest
from unittest.mock import patch

import discovery


def item(link, title="Earth &amp; Moon", *, category="Новини", age=0, photo=""):
    date = datetime.now(timezone.utc) - timedelta(hours=age)
    return f"""<item><title>{title}</title><pubDate>{format_datetime(date)}</pubDate>
        <link>{link}</link><category>{category}</category>
        <content:encoded><![CDATA[<img src="{photo}">]]></content:encoded></item>"""


def feed(*items):
    return ('<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
            + "".join(items) + '</channel></rss>').encode()


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.nasa = discovery._Feed("www.nasa.gov", "NASA", "en")
        self.tech = discovery._Feed("mezha.ua", "Межа", "uk", "/news/")
        sources = patch.object(discovery, "_feeds", (self.tech, self.nasa))
        sources.start()
        self.addCleanup(sources.stop)
        self.tech.due = self.nasa.due = discovery.time.monotonic() + 1800

    def test_feed(self):
        photo = "https://www.nasa.gov/wp-content/uploads/2026/earth.jpg?w=1200"
        earth = item("https://www.nasa.gov/article/earth/", photo=photo)
        rss = feed(earth, earth, earth.replace("www.nasa.gov", "www.nasa.gov.example"))
        with patch.object(discovery, "_read", side_effect=[rss, b"\xff\xd8\xffdata", TimeoutError()]) as read:
            self.nasa.refresh()
            cards = discovery.edition()["items"]
            self.assertEqual([c["title"] for c in cards], ["Earth & Moon"])
            self.assertEqual(read.call_args.args[:2], ("www.nasa.gov", "/wp-content/uploads/2026/earth.jpg?w=800"))
            self.assertEqual(discovery.photo(cards[0]["image"].split("=")[-1]), b"\xff\xd8\xffdata")
            self.assertIsNone(discovery.photo("https://example.org/other.jpg"))
            with self.assertLogs(level="WARNING"):
                self.nasa.refresh()
            self.assertEqual(discovery.edition()["items"], cards)
            self.assertEqual(read.call_count, 3)
            self.assertLessEqual(discovery.edition()["retryAfter"], 300)

    def test_ukrainian_news_headlines_only(self):
        url = "https://mezha.ua/news/"
        rss = feed(item(url+"story/", "Технології", photo="https://www.nasa.gov/wp-content/uploads/photo.jpg"),
                   item(url+"old/", age=24*12), item(url+"future/", age=-12),
                   item(url+"ad/", category="Реклама"), item("https://mezha.ua.attacker/news/story"),
                   item("https://mezha.ua@attacker/news/story"), item(url+"../../about"),
                   item(url+"?redirect=other"), item("javascript:alert(1)"))
        with patch.object(discovery, "_read", return_value=rss) as read:
            self.tech.refresh()
            read.assert_called_once_with("mezha.ua", "/feed/", 2_000_000)
        story, = discovery.edition()["items"]
        self.assertEqual((story["source"], story["lang"], story["title"], story["link"]),
                         ("Межа", "uk", "Технології", url+"story/"))
        self.assertNotIn("image", story)
        with self.assertRaises(ValueError):
            list(self.tech.parse(b'<!DOCTYPE rss><rss/>'))

    def test_nasa_images_take_priority_and_are_reused(self):
        rss = feed(item("https://www.nasa.gov/news-release/page/", age=0,
                        photo="https://www.nasa.gov/wp-content/uploads/logo.jpg"),
                   *(item(f"https://www.nasa.gov/image-article/photo-{n}/", age=n+1,
                          photo=f"https://www.nasa.gov/wp-content/uploads/photo-{n}.jpg")
                     for n in range(5)))
        image = b"\xff\xd8\xffjpeg"
        with patch.object(discovery, "_read", side_effect=[rss, image, image, image, image, rss]) as read:
            self.nasa.refresh()
            self.nasa.refresh()
            self.assertEqual(read.call_count, 6)
        images = [c["image"] for c in discovery.edition()["items"] if c.get("image")]
        self.assertEqual(images, [f"/api/discovery?image=photo-{n}.jpg" for n in range(4)])

    def test_video_links_are_recent_and_only_nasa(self):
        videos = discovery._NasaVideos()

        def entry(key, hours=1, channel=videos.channel):
            published = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
            return f"""<entry><yt:channelId>{channel}</yt:channelId><yt:videoId>{key}</yt:videoId>
                <title>Space &amp; Earth</title><published>{published}</published>
                <link href="https://other.test/"/><thumbnail url="https://other.test/picture"/>
                </entry>"""

        atom = ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">'
                + entry("first-video", 6) + entry("other-video", 0, "other")
                + entry("stale-video", 241) + entry("next--video", -48)
                + entry("bad/?", 0) + entry("VsuJ_HCfFUQ", 3)
                + entry("qwL3u2PcwuA") * 2 + '</feed>').encode()
        with patch.object(discovery, "_read", side_effect=[atom, TimeoutError()]) as read:
            videos.refresh()
            read.assert_called_once_with("www.youtube.com", videos.path, videos.limit)
            self.assertEqual([c["link"] for c in videos.cards], [
                "https://www.youtube.com/watch?v=qwL3u2PcwuA",
                "https://www.youtube.com/watch?v=VsuJ_HCfFUQ"])
            self.assertTrue(all(c["source"] == "NASA · YouTube" and c["video"] and "image" not in c
                                for c in videos.cards))
            with self.assertLogs(level="WARNING"):
                videos.refresh()
            self.assertEqual(len(videos.cards), 2)

    def test_independent_retries_and_no_duplicate_threads(self):
        self.tech.due = self.nasa.due = 0
        with patch.object(discovery.threading, "Thread") as thread:
            self.assertTrue(discovery.edition()["pending"])
            self.assertEqual(discovery.edition()["retryAfter"], 5)
            self.assertEqual(thread.call_count, 2)
            with patch.object(discovery, "_read", side_effect=TimeoutError()), self.assertLogs(level="WARNING"):
                self.tech.refresh()
            with patch.object(discovery, "_read", return_value=feed(item("https://www.nasa.gov/test/"))):
                self.nasa.refresh()
            result = discovery.edition()
            self.assertFalse(result["pending"])
            self.assertEqual(result["items"][0]["source"], "NASA")
            self.assertLessEqual(result["retryAfter"], 60)
            self.assertEqual(thread.call_count, 2)
            self.tech.due = 0
            self.assertTrue(discovery.edition()["pending"])
            self.assertEqual(thread.call_count, 3)
            with patch.object(discovery, "_read", return_value=feed(item("https://mezha.ua/news/test/"))):
                self.tech.refresh()
            self.assertEqual({c["source"] for c in discovery.edition()["items"]}, {"NASA", "Межа"})
