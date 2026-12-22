"""Exercise the shared feed offline, including an unavailable upstream."""
import unittest
from unittest.mock import patch

import discovery


class DiscoveryTest(unittest.TestCase):
    def test_feed(self):
        item = b"""<item><title>Earth &amp; Moon</title>
        <pubDate>Tue, 22 Dec 2026 12:00:00 +0000</pubDate>
        <link>https://www.nasa.gov/article/earth/</link>
        <content:encoded><![CDATA[<img src="https://www.nasa.gov/wp-content/uploads/2026/earth.jpg?w=1200">]]></content:encoded>
        </item>"""
        rss = (b'<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
               + item * 2 + item.replace(b"www.nasa.gov", b"www.nasa.gov.example")
               + b"</channel></rss>")
        with patch.object(discovery, "_cards", []), patch.object(discovery, "_images", {}), \
                patch.object(discovery, "_next", 0), patch.object(discovery, "_read") as read:
            read.side_effect = [rss, b"\xff\xd8\xffdata", TimeoutError()]
            discovery._refresh()
            cards = discovery.edition()["items"]
            self.assertEqual([c["title"] for c in cards], ["Earth & Moon"])
            self.assertEqual(read.call_args.args[0], "/wp-content/uploads/2026/earth.jpg?w=800")
            self.assertEqual(discovery.photo("earth.jpg"), b"\xff\xd8\xffdata")
            self.assertIsNone(discovery.photo("https://example.org/other.jpg"))
            with self.assertLogs(level="WARNING"):
                discovery._refresh()
            self.assertEqual(discovery.edition()["items"], cards)
            self.assertEqual(read.call_count, 3)
