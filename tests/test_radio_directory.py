"""The radio directory tests are offline, including mirror failover and timeouts."""
from io import BytesIO
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import radio_directory as radio


STATION = dict(stationuuid="E75C8795-D8E6-456E-A0B2-6F5992966969", name=" Хіт\nFM ",
               countrycode="UA", tags="pop, , рок,jazz,extra", lastcheckok=1, ssl_error=0,
               url_resolved="https://station.test/stream", favicon="https://station.test/image")
DISCOVERY = [{"name": "pl2.api.radio-browser.info"}]
EMPTY = {"stations": [], "stale": True}


class RadioTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(radio._cache, clear=True))
        self.http = self.enterContext(patch.object(radio._opener, "open",
                                                    side_effect=AssertionError("unexpected I/O")))

    def test_directory_maps_only_exact_catalog_streams_to_playable_ids(self):
        stream = radio.STATIONS["hitua"]["stream"]
        for field in ("url", "url_resolved"):
            with self.subTest(field=field):
                item, = radio._stations([dict(STATION, **{field: stream})], "UA")
                self.assertEqual(item["station"], "hitua")
                self.assertNotIn("https://", repr(item))
        for other in (stream + "/extra", stream + "?x=1", [], None):
            item, = radio._stations([dict(STATION, url=other)], "UA")
            self.assertNotIn("station", item)
        self.http.assert_not_called()

    def test_direct_https_audio_candidates_never_return_raw_urls(self):
        for url, eligible in (("https://station.example.org/live.mp3", True),
                              ("https://localhost/live.mp3", False),
                              ("https://127.0.0.1/live.mp3", False),
                              ("https://station.example.org/live.mp3?token=x", False),
                              ("https://orysa-production.up.railway.app/health", False)):
            with self.subTest(url=url):
                candidates = {}
                item, = radio._stations([dict(STATION,codec="MP3",url_resolved=url)], "UA", candidates)
                self.assertEqual(item.get("playable",False), eligible)
                self.assertEqual(bool(candidates),eligible)
                self.assertNotIn(url,repr(item))
        self.http.assert_not_called()

    def test_only_supported_regions_can_trigger_search(self):
        for region in (None, [], "ua", "PL&tag=music", "all", "US ", ""):
            with self.subTest(region=region), self.assertRaises(ValueError):
                radio.directory(region)
        self.http.assert_not_called()

    @patch.object(radio, "_get")
    def test_constrained_search_and_metadata_only(self, get):
        rows = [None, {}, dict(STATION, lastcheckok=0), dict(STATION, ssl_error=1),
                dict(STATION, stationuuid="invalid"), dict(STATION, countrycode="US"),
                dict(STATION, name="<img>"), dict(STATION, url_resolved="http://test"),
                STATION, dict(STATION, name="duplicate")]
        get.side_effect = [DISCOVERY, rows]
        result = radio.directory("UA")
        self.assertEqual(result, {"stations": [{"id": STATION["stationuuid"].lower(),
                                                "name": "Хіт FM", "country": "UA",
                                                "tags": "pop · рок · jazz"}], "stale": False})
        self.assertEqual(get.call_args_list[0].args[0], "https://all.api.radio-browser.info/json/servers")
        search = urlsplit(get.call_args.args[0])
        self.assertEqual(search.netloc, "pl2.api.radio-browser.info")
        self.assertEqual(parse_qs(search.query), dict(countrycode=["UA"], limit=["80"],
                         hidebroken=["true"], is_https=["true"], order=["clickcount"], reverse=["true"]))

    @patch.object(radio, "_get")
    def test_untrusted_hosts_are_ignored_and_failover_is_bounded(self, get):
        invalid = [{"name": value} for value in ([], "localhost", "de2.api.radio-browser.info.evil.test",
                   "de2.api.radio-browser.info:8080", "a@de2.api.radio-browser.info")]
        get.side_effect = [invalid, TimeoutError, [STATION]]
        self.assertFalse(radio.directory("world")["stale"])
        searches = [urlsplit(call.args[0]) for call in get.call_args_list[1:]]
        self.assertCountEqual([url.netloc for url in searches], radio._MIRRORS)
        self.assertTrue(all(url.scheme == "https" and "countrycode" not in url.query for url in searches))

    @patch.object(radio, "_get", side_effect=TimeoutError)
    def test_outage_backs_off_and_does_not_wait_for_a_busy_key(self, get):
        with radio._refresh["PL"]:
            self.assertEqual(radio.directory("PL"), EMPTY)
        get.assert_not_called()
        for _ in range(3):
            self.assertEqual(radio.directory("PL"), EMPTY)
        self.assertEqual(get.call_count, 3)  # discovery and two mirrors once

    @patch.object(radio.time, "monotonic", return_value=100)
    @patch.object(radio, "_get")
    def test_expiration_stale_fallback_and_recovery(self, get, clock):
        station = dict(STATION, countrycode="ES")
        get.side_effect = [DISCOVERY, [station], TimeoutError, [], [dict(station, name="New")]]
        result = radio.directory("ES")
        self.assertEqual(radio.directory("ES"), result)
        self.assertEqual(get.call_count, 2)
        clock.return_value += 601
        self.assertEqual(radio.directory("ES"), dict(result, stale=True))
        clock.return_value += 16
        self.assertEqual(radio.directory("ES")["stations"][0]["name"], "New")
        clock.return_value += 86401
        get.side_effect = OSError
        self.assertEqual(radio.directory("ES"), EMPTY)

    @patch.object(radio.time, "monotonic", return_value=100)
    @patch.object(radio, "_get")
    def test_now_playing_last_known_title_has_a_short_lifetime(self, get, clock):
        get.side_effect = [{"now_playing": {"song": {"text": " Artist  — Song ", "art": "private"}}},
                           {"now_playing": None}, TimeoutError]
        for _ in range(2):
            self.assertEqual(radio.now_playing(), {"title": "Artist — Song"})
        self.assertEqual(get.call_count, 1)
        clock.return_value += 31
        self.assertEqual(radio.now_playing(), {"title": "Artist — Song"})
        clock.return_value += 60
        self.assertEqual(radio.now_playing(), {"title": ""})

    @patch.object(radio, "_get")
    def test_separate_station_caches_and_provider_formats(self, get):
        get.side_effect = [
            {"icestats": {"source": [{"listenurl":"ignored/ambient","title":"skip"},
                                     {"listenurl":"stream/live","title":"Dub"}]}},
            {"now_playing":{"song":{"text":"Pop"}}},
            {"current":{"name":"Rock &#38; Roll"}},
            {"artist":"MDK","track_title":"Signal"},
        ]
        for key, title in [("ltbr","Dub"),("airfm","Pop"),("sidewinder","Rock & Roll"),
                           ("mdk","MDK — Signal"),("ltbr","Dub")]:
            self.assertEqual(radio.now_playing(key), {"title":title})
        self.assertEqual(get.call_count, 4)
        with patch.object(radio, "_read", return_value=b"Concerto|3|file"):
            self.assertEqual(radio.now_playing("sinfonia"), {"title":"Concerto"})
        with self.assertRaises(ValueError):
            radio.now_playing("http://invalid.test")

    @patch.object(radio, "_get")
    def test_ukrainian_playlists(self, get):
        get.side_effect = [[{"singer": "Тест", "song": "Весна"}], [{"singer": "<script>", "song": "Sky"}]]
        self.assertEqual(radio.now_playing("hitua"), {"title": "Тест — Весна"})
        self.assertEqual(radio.now_playing("black"), {"title": "Sky"})
        self.assertEqual([c.args[0] for c in get.call_args_list],
                         ["https://o.tavr.media/hitu", "https://o.tavr.media/radio3black"])
        with self.assertRaises(ValueError):
            radio.now_playing("custom_" + "f"*24)
        self.http.assert_not_called()

    def test_sun_reads_only_first_bounded_icy_metadata(self):
        block = "StreamTitle='Тест — Пісня';".encode().ljust(64, bytes(1))
        response = BytesIO(b"zero" + bytes([4]) + block + b"ignored")
        response.headers = {"icy-metaint": "4"}
        response.status = 200
        self.http.side_effect = None
        self.http.return_value = response
        self.assertEqual(radio.now_playing("sunplus"), {"title": "Тест — Пісня"})
        req = self.http.call_args.args[0]
        self.assertEqual(req.full_url,"https://stream.sunfmua.com/plus")
        self.assertEqual(req.get_header("Icy-metadata"),"1")
        for interval in ("999999999999", "0", "invalid", "11"):
            bad = BytesIO(b"short")
            bad.status = 200
            bad.headers = {"icy-metaint": interval}
            self.http.return_value = bad
            with self.assertRaises(ValueError):
                radio._sun_title()

    def test_bounded_reads_and_no_redirects(self):
        response = BytesIO(b"{}" + b" " * 65536)
        response.status = 200
        self.http.side_effect = [response]
        with self.assertRaises(ValueError):
            radio._get(radio._NOW_PLAYING, 65536, 3)
        self.assertEqual(self.http.call_args.kwargs["timeout"], 3)
        handler = next(h for h in radio._opener.handlers if isinstance(h, radio._NoRedirect))
        self.assertIsNone(handler.redirect_request(None, None, 302, "", {}, "https://example.test"))
