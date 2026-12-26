"""Authenticated metadata routes and the narrow audio allowlist."""
import json
import unittest
from unittest.mock import patch

import test_chat_archive as archive
from test_app import Client
from radio_stations import STATIONS


class RadioPageTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    stream = "https://radio.midnightradio.cloud/listen/midnight-radio/radio.mp3"

    def test_restricted_access_and_no_automatic_fetches(self):
        with patch("radio_directory._get", side_effect=AssertionError("network")) as fetch:
            guest = Client(self.a.port)
            for path in ("/api/radio", "/api/radio?now=midnight"):
                self.assertEqual(guest.request("GET", path, headers={"Accept":"application/json"})[0], 401)
            for query in ("region=ZZ", "region=ES&region=UA", "url=https://example.com", "now=other"):
                self.assertEqual(self.a.request("GET", "/api/radio?" + query)[0], 400)
            for url in ("/", "/search", "/profile/archive0", "/messages", "/messages/archive1"):
                status, headers, html = self.a.request("GET", url)
                self.assertEqual(status, 200, url)
                self.assertEqual(html.count("/static/radio.js?"), 1)
                version = headers["x-orysa-view"][0]
                self.assertLess(html.index("/static/radio-navigation.js?v=" + version),
                                html.index('<script src="/static/app.js?v=' + version))
                self.assertGreater(html.index("/static/radio-room.js?v=" + version),
                                   html.index("/static/radio.js?v=" + version))
                self.assertEqual(headers["x-frame-options"], ["DENY"])
                self.assertEqual(html.count("/static/together-music.js?"), 1)
                csp = headers["content-security-policy"][0]
                allowed = csp.split("media-src 'self' blob: ")[1].split(";")[0].split()
                self.assertCountEqual(allowed, [s["stream"] for s in STATIONS.values()])
                self.assertNotIn("radio-browser", csp)
                self.assertEqual(html.count('name="orysa-stations"'), 1)
                self.assertLess(html.index("/static/radio-player.js?"), html.index("/static/radio.js?"))
                for station in STATIONS.values():
                    self.assertIn(station["stream"], html)
                    self.assertNotIn('src="' + station["stream"], html)
                    self.assertNotIn('href="' + station["stream"], html)
                self.assertEqual(csp.count("midnightradio.cloud"), 1)
            for client,path in ((guest,"/?feed=all"),(self.a,"/watch"),(self.a,"/calls")):
                _,headers,html = client.request("GET",path)
                self.assertNotIn("/static/radio.js", html)
                self.assertNotIn("x-orysa-view", headers)
                self.assertNotIn("/static/radio-navigation.js", html)
                self.assertNotIn(self.stream, headers["content-security-policy"][0])
            fetch.assert_not_called()

    def test_profile_alias_only_resolves_the_signed_in_viewer(self):
        request = {"X-Orysa-Resolve": "profile", "Accept": "application/json"}
        path = "/me?tab=wardrobe&piece=sweater"
        status, headers, raw = self.a.request("GET", path, headers=request)
        self.assertEqual(status, 200)
        self.assertIn("no-store", headers["cache-control"][0])
        target = "/profile/archive0#piece=sweater"
        self.assertEqual(json.loads(raw), {"profile": target})
        status, headers, _ = self.a.request("GET", path)
        self.assertEqual((status, headers["location"]), (303, [target]))
        status, headers, _ = Client(self.a.port).request("GET", path, headers=request)
        self.assertEqual((status, headers["location"]), (303, ["/login#piece=sweater"]))
        self.assertNotIn("x-orysa-view", headers)

    def test_region_or_now_playing_only(self):
        result = {"stations": [], "stale": True}
        with patch("radio_directory.directory", return_value=result) as search, \
             patch("radio_directory.now_playing", return_value={"title": "Radio"}) as now:
            for q,expected in (("?region=PL", result), ("?now=midnight", {"title": "Radio"}),
                               ("?now=ltbr", {"title": "Radio"})):
                status, headers, body = self.a.request("GET", "/api/radio"+q)
                self.assertEqual(status, 200)
                self.assertIn("no-store", headers["cache-control"][0])
                self.assertEqual(json.loads(body), expected)
            search.assert_called_once_with("PL")
            self.assertEqual([c.args for c in now.call_args_list], [("midnight",), ("ltbr",)])
