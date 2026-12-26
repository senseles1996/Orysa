"""Exercise independent source caches and plain-text stories without a network."""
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

    def test_ukrainian_news_links(self):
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

    def test_publisher_provides_only_a_short_rss_teaser(self):
        entry = item("https://mezha.ua/news/story/").replace("</item>", """
            <description><![CDATA[<img src="x"><script>hidden()</script>
                <p>Анонс <b>новини</b> &amp; текст """ + "слово " * 45 + """</p>
                <p>Інший абзац</p>]]></description></item>""").replace(
                    '<img src="">', '<p>Приватний матеріал</p>')
        (story, _), = self.tech.parse(feed(entry))
        self.assertEqual(story["summary"], "Анонс новини & текст " + " ".join(["слово"] * 21) + "…")
        self.assertNotIn("body", story)
        self.assertNotIn("license", story)

    def test_government_plain_text_and_credit(self):
        kmu = discovery._Feed("www.kmu.gov.ua", "Урядовий портал", "uk", "/news/", path="/api/rss")
        entry = item("https://www.kmu.gov.ua/news/one", category="Уряд").replace("</item>", """
            <author>Міністерство економіки України</author>
            <full-text>Абзац один.Абзац два!Дія.Освіта</full-text></item>""")
        rss = feed(entry).replace(b'<rss ', b'<rss xmlns="http://backend.userland.com/rss2" ')
        (story, _), = kmu.parse(rss)
        self.assertEqual(story["author"], "Міністерство економіки України")
        self.assertEqual(story["license"], "CC BY 4.0")
        self.assertEqual(story["body"], ["Абзац один.", "Абзац два!", "Дія.Освіта"])

        culture = discovery._Feed("mincult.gov.ua", "Мінкультури України", "uk", "/news/")
        url = "https://mincult.gov.ua/news/story/"
        entry = item(url + "?utm_source=rss&amp;utm_medium=rss", category="").replace(
            '<img src="">', """<p>Музей <a href="javascript:bad()">відкрили</a>.</p>
            <figure><img src="x"><figcaption>Фото</figcaption></figure>
            <iframe src="x">Hidden</iframe><p>Друга частина.</p>
            <p>Запис Музей спершу з'явиться на сайті.</p>""")
        (story, _), = culture.parse(feed(entry, entry, item(url.replace("news", "announcements"))))
        self.assertEqual(story["link"], url)
        self.assertEqual(story["body"], ["Музей відкрили.", "Друга частина."])
        self.assertEqual(story["license"], "CC BY 4.0")
        self.assertNotIn("image", story)

    def test_nasa_only_official_text(self):
        entry = item("https://www.nasa.gov/image-article/clouds/").replace(
            '<img src="">', '<div>Credit</div><p>Blue sky.</p><section><p>Explore more</p></section>'
            ).replace("</item>", "<creator>HQ Web Team</creator></item>")
        (story, _), = self.nasa.parse(feed(entry))
        self.assertEqual(story["body"], ["Blue sky."])
        for changed in (entry.replace("HQ Web Team", "External"),
                        entry.replace("Credit", "© External"),
                        entry.replace("Credit", "Caltech")):
            (story, _), = self.nasa.parse(feed(changed))
            self.assertNotIn("body", story)
        release = entry.replace("image-article", "news-release").replace("HQ Web Team", "NASA News")
        release = release.replace("</section>", "</section><p>–end–</p><p>Contact<br>news@nasa.gov</p>")
        (story, _), = self.nasa.parse(feed(release))
        self.assertEqual(story["body"], ["Blue sky."])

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

    def test_video_links_are_recent_and_channel_scoped(self):
        videos = discovery._Videos("UCLA_DiR1FfKNvjuUpBHmylQ", "NASA", "en", 2)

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

        ua = discovery._Videos("UCPY6gj8G7dqwPxg9KwHrj5Q", "Суспільне Новини", "uk", 3)
        atom_ua = atom.replace(videos.channel.encode(), ua.channel.encode())
        atom_ua = atom_ua.replace(b"</feed>", (
            entry("other-title", 0, ua.channel).replace("Space", "НАЖИВО") +
            entry("unsafe-name", 0, ua.channel).replace("Space", "&lt;img&gt;") +
            entry("wrong-video", 0) + entry("fourth-item", 7, ua.channel) + "</feed>").encode())
        with patch.object(discovery, "_read", return_value=atom_ua):
            ua.refresh()
        self.assertEqual(len(ua.cards), 3)
        self.assertTrue(all(c["source"] == "Суспільне Новини · YouTube" and c["lang"] == "uk"
                            and c["title"] == "Space & Earth" for c in ua.cards))
        self.assertTrue(ua.cards[-1]["link"].endswith("first-video"))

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

    def test_channel_moods_only_annotate_published_copy(self):
        channel = discovery._Channel("UCLA_DiR1FfKNvjuUpBHmylQ", "NASA", "en", "science")
        channel.due = discovery.time.monotonic() + 300
        channel.cards = [{"link": "https://www.youtube.com/watch?v=Ab_00000001",
                          "date": datetime.now(timezone.utc).isoformat(),
                          "title": "Space art · Натхнення і космос"}]
        with patch.object(discovery, "_catalog", (channel,)):
            card, = discovery.video_edition()["items"]
        self.assertCountEqual(card["moods"], ["inspired", "curious"])
        self.assertNotIn("moods", channel.cards[0])
