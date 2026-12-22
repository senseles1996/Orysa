import unittest
from unittest.mock import patch
from email.utils import formatdate
import news_digest as news


class NewsTests(unittest.TestCase):
    def setUp(self):
        self.now = 1800000000

    def item(self, url="https://www.nasa.gov/about", ago=0):
        return (f"<item><title>Sky &amp; Earth</title><link>{url}</link>"
                f"<pubDate>{formatdate(self.now - ago, usegmt=True)}</pubDate></item>")

    def test_filters_and_time(self):
        body = "".join([self.item(), self.item(ago=15*86400), self.item(ago=-600),
                        self.item("https://nasa.gov.example.com"), self.item("http://nasa.gov/"),
                        self.item("javascript:alert(1)"), self.item("https://nasa.gov@evil.example/")])
        rows = news.parse(f"<rss><channel>{body}</channel></rss>".encode(), "NASA", "nasa.gov", self.now)
        self.assertEqual([r["title"] for r in rows], ["Sky & Earth"])

    def test_bounds(self):
        for body in (b"<!DOCTYPE rss><rss/>", b"x"*(news._MAX+1), b"<rss>\0</rss>"):
            with self.assertRaises(ValueError):
                news.parse(body, "NASA", "nasa.gov", self.now)

    def test_outage_keeps_recent_cache(self):
        row = dict(title="Recent", published=self.now)
        with patch.object(news, "_cache", {"NASA":[row,row]}), patch.object(news, "_next", 0), \
                patch.object(news, "_pending", True), patch.object(news.time, "time", return_value=self.now), \
                patch.object(news.urllib.request, "urlopen", side_effect=TimeoutError), self.assertLogs(level="WARNING"):
            news._refresh()
            self.assertEqual(news.snapshot(), {"items":[row], "refreshing":False})
