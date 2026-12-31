"""Radio account data, moderation and offline submission validation."""
import html
import json
import os
import re
import sqlite3
import unittest
from unittest.mock import patch

import test_chat_archive as archive
from test_app import Client
import radio_library as library
import radio_stations


EMPTY = {"favorites": [], "mixes": [], "suggestions": []}
MIX = dict(action="save", name="Мій вечір", stations=["ltbr", "midnight"])
REQUEST = dict(action="suggest", name="Наш ефір", url="https://radio.example.com/live")


class RadioLibraryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE users(id INTEGER PRIMARY KEY);
            INSERT INTO users(id) VALUES (1),(2);
        """ + library.SCHEMA)

    def change(self, data, uid=1):
        with self.db:
            return library.change(self.db, uid, data)

    def test_directory_links_are_private_and_never_playable(self):
        uid = "01234567-89ab-cdef-0123-456789abcdef"
        item = dict(action="bookmark", station=uid, name="Радіо", value=True)
        first = self.change(item)
        self.assertEqual(first["bookmarks"], [{"id": uid, "name": "Радіо"}])
        self.assertEqual(first["favorites"], [])
        self.assertEqual(self.change(dict(item, station=uid.upper())), first)
        self.assertEqual(library.read(self.db, 2), EMPTY)
        for invalid in (dict(station="https://example.org"), dict(name=""), dict(value="yes"), dict(action="favorite")):
            with self.assertRaises(ValueError):
                self.change(dict(item, **invalid))
        self.assertEqual(self.change(dict(item, value=False)), EMPTY)
        self.change(item)
        self.db.execute("DELETE FROM users WHERE id=1")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM radio_bookmarks").fetchone()[0], 0)

    def test_private_idempotent_favorites_and_catalog_removal(self):
        self.assertEqual(library.read(self.db, 1), EMPTY)
        request = dict(action="favorite", station="midnight", value=True, csrf_token="ignored")
        first = self.change(request)
        self.assertEqual(first["favorites"], ["midnight"])
        self.assertEqual(self.change(request), first)
        both = self.change(dict(request, station="ltbr"))
        self.assertEqual(both["favorites"], ["ltbr", "midnight"])
        self.assertEqual(self.change(request), both)
        self.assertEqual(self.change(dict(request, value=False))["favorites"], ["ltbr"])
        self.change(MIX)
        self.assertEqual(library.read(self.db, 2), EMPTY)
        with patch.dict(radio_stations.STATIONS):
            del radio_stations.STATIONS["ltbr"]
            state = library.read(self.db, 1)
            self.assertEqual(state["favorites"], [])
            self.assertEqual(state["mixes"][0]["stations"], ["midnight"])

    def test_mix_order_edit_limit_and_account_scope(self):
        mix = self.change(dict(MIX, name="  Мій вечір  "))["mixes"][0]
        self.assertEqual(mix["name"], MIX["name"])
        self.assertEqual(mix["stations"], MIX["stations"])
        edit = dict(MIX, id=mix["id"], name="ї" * 36, stations=list(reversed(MIX["stations"])))
        remove = dict(action="delete", id=mix["id"])
        for request in (edit, remove):
            with self.assertRaises(LookupError):
                self.change(request, 2)
        for index in range(11):
            self.change(dict(MIX, name=f"Ранок {index}"))
        with self.assertRaises(ValueError):
            self.change(MIX)
        edited = self.change(edit)["mixes"]
        self.assertEqual(len(edited), 12)
        self.assertEqual(edited[0], {k: edit[k] for k in ("id", "name", "stations")})
        self.assertEqual(len(self.change(remove)["mixes"]), 11)
        with self.assertRaises(LookupError):
            self.change(remove)
        self.assertEqual(len(self.change(MIX)["mixes"]), 12)
        self.assertEqual(len(self.change(MIX, 2)["mixes"]), 1)

    def test_rejects_invalid_inputs_without_mutation(self):
        invalid = [None, [], {}, {"action": "unknown"}, {"action": "delete"}, dict(MIX, id=False)]
        for name in (None, [], " ", "а" * 37, "A\x00B", "X\nY", "a\u202eb"):
            invalid += [dict(MIX, name=name), dict(REQUEST, name=name)]
        for stations in (None, "midnight", [], ["midnight"] * 2, [{}], ["missing"], [REQUEST["url"]]):
            invalid.append(dict(MIX, stations=stations))
        for station in (None, [], "not-listed", REQUEST["url"]):
            invalid.append(dict(action="favorite", station=station, value=True))
        for value in (None, 0, 1, "true", []):
            invalid.append(dict(action="favorite", station="midnight", value=value))
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.change(data)
        self.assertEqual(library.read(self.db, 1), EMPTY)

    def test_suggestions_private_pending_withdraw_and_dismiss(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("No DNS lookup")):
            entry = self.change(dict(REQUEST, url="https://Radio.Example.COM:443/live"))["suggestions"][0]
        self.assertEqual(entry["url"], REQUEST["url"])
        self.assertEqual(set(entry), {"id", "url", "name"})
        self.assertEqual(library.read(self.db, 2), EMPTY)
        self.assertEqual(library.pending(self.db), [entry])
        with self.assertRaises(ValueError):
            self.change(REQUEST)
        remove = dict(action="withdraw", id=entry["id"])
        with self.assertRaises(LookupError):
            self.change(remove, 2)
        other = self.change(REQUEST, 2)["suggestions"][0]
        self.assertNotEqual(other["id"], entry["id"])
        self.assertEqual(library.pending(self.db), [entry, other])
        self.assertEqual(self.change(remove), EMPTY)
        with self.assertRaises(LookupError):
            self.change(remove)
        self.assertIsNone(library.dismiss(self.db, other["id"]))
        with self.assertRaises(LookupError):
            library.dismiss(self.db, other["id"])
        self.assertEqual(library.pending(self.db), [])
        self.assertEqual(library.read(self.db, 2), EMPTY)

    def test_suggestions_accept_only_clean_public_https_paths(self):
        for host in ("localhost", "station.localhost", "nas", "server.internal", "station.local",
                     "192.168.1.4", "1.1.1.1", "2130706433", "[::1]", "0x7f000001", "127.1",
                     "owner:pass@station.fm", "@station.fm", "station.fm:8000", "station.fm:",
                     "radio..fm", "-radio.fm", "radio.fm.", "radio.fm\\evil.fm", "station.fm\t"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                self.change(dict(REQUEST, url="https://" + host + "/live"))
        for url in (None, [], "http://station.fm/live", "javascript:alert(1)", "https://station.fm",
                    REQUEST["url"] + "?utm_user=abc", REQUEST["url"] + "#test", REQUEST["url"] + "?",
                    REQUEST["url"] + "%3Ftoken", REQUEST["url"] + ".html", REQUEST["url"] + "/../x",
                    REQUEST["url"] + "\n", REQUEST["url"] + "a" * 1024):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.change(dict(REQUEST, url=url))
        self.assertEqual(library.pending(self.db), [])

    def test_limits_schema_restart_and_account_deletion(self):
        self.db.executemany("INSERT INTO users VALUES (?)", [(uid,) for uid in range(3, 14)])
        for uid in range(1, 14):
            for i in range(8):
                self.change(dict(REQUEST, url=f"https://station.fm/channel_{i}/audio.mp3"), uid)
        self.assertEqual(len(library.pending(self.db)), 100)
        with self.assertRaises(ValueError):
            self.change(REQUEST)
        self.change(dict(action="favorite", station="midnight", value=True))
        before = self.change(MIX)
        self.db.executescript(library.SCHEMA)
        self.assertEqual(library.read(self.db, 1), before)
        self.db.execute("DELETE FROM users WHERE id=1")
        self.assertEqual(library.read(self.db, 1), EMPTY)
        self.assertEqual(len(library.pending(self.db)), 96)


    def publish(self, data):
        proposal = self.change(data)["suggestions"][0]
        with self.db:
            return library.approve(self.db, proposal["id"], 2)

    def test_approved_stations_are_dynamic_and_revocation_filters_playable_data(self):
        source = dict(radio_stations.STATIONS)
        station = self.publish(REQUEST)
        self.assertRegex(station, "^custom_[0-9a-f]{24}$")
        self.assertFalse(library.pending(self.db))
        entry = library.lookup(self.db, station)
        self.assertEqual(entry, library.approved(self.db)[station])
        self.assertEqual(set(entry), {"name", "stream", "color", "accent", "genre", "community"})
        self.assertTrue(entry["community"])
        self.assertEqual(entry["genre"], "Від спільноти")
        self.assertEqual(entry["stream"], REQUEST["url"])
        self.assertEqual(library.lookup(self.db, "midnight"), source["midnight"])
        for invalid in ("unknown", "custom_" + "z" * 24, [], None):
            self.assertIsNone(library.lookup(self.db, invalid))
        self.change(dict(action="favorite", station=station, value=True))
        self.change(dict(MIX, stations=[station, "midnight"]))
        library.withdraw_approved(self.db, station)
        self.assertIsNone(library.lookup(self.db, station))
        with self.assertRaises(LookupError):
            library.withdraw_approved(self.db, station)
        self.assertNotEqual(self.publish(REQUEST), station)
        state = library.read(self.db, 1)
        self.assertEqual(state["favorites"], [])
        self.assertEqual(state["mixes"][0]["stations"], ["midnight"])
        self.assertEqual(radio_stations.STATIONS, source)

    def test_publication_checks_duplicates_markup_app_domains_and_database_rows(self):
        station = self.publish(REQUEST)
        for name, address in (("  НАШ  ефір ", "https://station.fm/live"),
                              ("Midnight Radio", "https://station.fm/live"),
                              ("Інша", radio_stations.STATIONS["midnight"]["stream"]),
                              ("Інша", REQUEST["url"] + "/"),
                              ("<b>Ефір</b>", "https://station.fm/live"),
                              ("Внутрішня", "https://sub.orysa.app/live"),
                              ("Внутрішня", "https://orysa-production.up.railway.app/live")):
            proposal = self.change(dict(REQUEST, name=name, url=address))["suggestions"][0]
            with self.subTest(name=name, address=address), self.assertRaises(ValueError):
                library.approve(self.db, proposal["id"], 2)
            library.dismiss(self.db, proposal["id"])
        with patch.dict(os.environ, {"RAILWAY_PUBLIC_DOMAIN": "radio.example.com"}):
            self.assertIsNone(library.lookup(self.db, station))
        with patch.dict(radio_stations.STATIONS, {"other": dict(name=REQUEST["name"], stream="https://station.fm/live")}):
            self.assertFalse(library.approved(self.db))
        self.db.execute("UPDATE radio_approved SET url='https://station.fm/live;script-src'")
        self.assertFalse(library.approved(self.db))
        self.assertIsNone(library.lookup(self.db, station))

    def test_publication_cap_and_header_budget(self):
        with self.assertRaises(ValueError):
            self.change(dict(REQUEST, url=REQUEST["url"].ljust(193, "a")))
        for i in range(16):
            self.publish(dict(REQUEST, name=f"Ефір {i}", url=f"https://station.fm/{i}/".ljust(192, "a")))
        self.assertEqual(len(library.approved(self.db)), 16)
        with self.assertRaises(ValueError):
            self.publish(REQUEST)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("""INSERT INTO radio_approved(id,slot,name,name_key,url,approved_ns)
                               VALUES('entry',17,'Name','name','https://station.fm/test',0)""")
        self.assertEqual(len(library.pending(self.db)), 1)


class RadioLibraryHTTPTests(unittest.TestCase):
    setUp = archive.ChatArchiveTests.setUp
    path = "/api/radio/library"
    dismiss = "/moderation/radio/dismiss"
    approve = "/moderation/radio/approve"
    remove = "/moderation/radio/remove"

    def get(self, client):
        status, headers, body = client.request("GET", self.path, headers={"Accept": "application/json"})
        self.assertEqual(status, 200)
        self.assertIn("no-store", headers["cache-control"][0])
        return json.loads(body)

    def test_directory_one_tap_private_stream_enters_exact_owner_csp(self):
        uuid = "01234567-89ab-cdef-0123-456789abcdef"
        entry = {"name":"Test station", "url":"https://station.example.org/stream.mp3"}
        payload = {"action":"directory","station":uuid,"url":"https://evil.example.org/stream.mp3"}
        with patch("radio_directory.private_candidate", return_value=entry), \
             patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("Network")):
            status, _, body = self.a.post_json(self.path, payload)
            self.assertEqual(status, 200)
            key = json.loads(body)["added"]
            self.assertEqual(self.get(self.a)["favorites"], [key])
            self.assertEqual(self.get(self.b), EMPTY)
            _, headers, page = self.a.request("GET", "/")
            self.assertIn(entry["url"], headers["content-security-policy"][0])
            self.assertIn(entry["url"], page)
            self.assertNotIn(payload["url"], page)
            self.assertNotIn(entry["url"], self.b.request("GET", "/")[1]["content-security-policy"][0])
            self.assertIsNone(library.lookup(self.db, key))
            self.assertEqual(self.a.post_json(self.path, payload)[0], 200)
            self.assertEqual(self.b.post_json(self.path, dict(action="favorite",station=key,value=True))[0], 400)
            self.assertEqual(self.a.post_json(self.path, dict(action="favorite",station=key,value=False))[0], 200)
            self.assertNotIn(entry["url"], self.a.request("GET", "/")[1]["content-security-policy"][0])
        self.assertEqual(self.a.post_json(self.path,payload)[0], 400)

    def test_auth_owner_scope_and_catalog(self):
        guest = Client(self.a.port)
        self.assertEqual(guest.request("GET", self.path, headers={"Accept": "application/json"})[0], 401)
        self.assertEqual(guest.post_json(self.path, MIX)[0], 401)
        self.assertEqual(self.a.post_json(self.path, MIX, csrf=False)[0], 403)
        self.assertEqual(self.get(self.a), EMPTY)
        self.assertEqual(self.a.post_json(self.path, dict(MIX, stations=[REQUEST["url"]]))[0], 400)
        status, headers, body = self.a.post_json(self.path, dict(MIX, stations=list(radio_stations.STATIONS)))
        self.assertEqual(status, 200)
        self.assertIn("no-store", headers["cache-control"][0])
        mix = json.loads(body)["mixes"][0]
        self.assertEqual(mix["stations"], list(radio_stations.STATIONS))
        self.assertEqual(self.b.post_json(self.path, dict(MIX, id=mix["id"]))[0], 404)
        self.assertEqual(self.b.post_json(self.path, dict(action="delete", id=mix["id"]))[0], 404)
        self.assertEqual(self.get(self.b), EMPTY)
        self.assertEqual(self.get(self.a)["mixes"], [mix])
        self.assertEqual(self.a.post_json(self.path, dict(action="delete", id=mix["id"]))[0], 200)
        self.assertEqual(self.get(self.a), EMPTY)

    def test_moderation_is_admin_only_and_submission_stays_plain_text(self):
        with self.db:
            self.db.execute("UPDATE users SET is_admin=1 WHERE id=?", (self.ids[2],))
        with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("Network access")):
            status, _, raw = self.a.post_json(self.path, dict(REQUEST, name="<b>Ранок</b>"))
            self.assertEqual(status, 200)
            entry = json.loads(raw)["suggestions"][0]
            payload = {"id": entry["id"]}
            self.assertEqual(self.get(self.b), EMPTY)
            self.assertEqual(self.get(self.c), EMPTY)
            self.assertEqual(self.b.request("GET", "/moderation")[0], 403)
            self.assertEqual(self.b.post_json(self.path, dict(payload, action="withdraw"))[0], 404)
            self.assertEqual(self.a.post_json(self.dismiss, payload)[0], 403)
            self.assertEqual(self.c.post_json(self.dismiss, payload, csrf=False)[0], 403)
            status, headers, page = self.c.request("GET", "/moderation")
            self.assertEqual(status, 200)
            self.assertNotIn(entry["url"], headers["content-security-policy"][0])
            self.assertIn("&lt;b&gt;Ранок&lt;/b&gt;", page)
            self.assertEqual(page.count(entry["url"]), 1)
            self.assertIn("<code>" + entry["url"] + "</code>", page)
            self.assertIn(f'action="{self.dismiss}"', page)
            self.assertEqual(self.c.post_json(self.approve, dict(payload, reviewed="1"))[0], 400)
            self.assertEqual(self.a.post_json(self.path, dict(action="favorite", station=entry["id"],
                                                              value=True))[0], 400)
            status, headers, _ = self.c.request("POST", self.dismiss, data=dict(payload, csrf_token=self.c.csrf()))
            self.assertEqual(status, 303)
            self.assertEqual(headers["location"], ["/moderation"])
            self.assertEqual(self.c.post_json(self.dismiss, payload)[0], 404)
            self.assertEqual(self.get(self.a), EMPTY)
            self.assertNotIn(entry["url"], self.c.request("GET", "/moderation")[2])

    def test_admin_approval_and_removal_change_the_catalog_and_csp_together(self):
        with self.db:
            self.db.execute("UPDATE users SET is_admin=1 WHERE id=?", (self.ids[2],))

        def catalog(visible):
            status, headers, page = self.b.request("GET", "/")
            self.assertEqual(status, 200)
            meta = re.search(r'<meta name="orysa-stations" content="([^"]+)"', page)
            self.assertIsNotNone(meta)
            self.assertEqual(REQUEST["url"] in headers["content-security-policy"][0], visible)
            self.assertEqual(REQUEST["url"] in page, visible)
            return json.loads(html.unescape(meta[1]))

        with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("Network access")):
            proposed = json.loads(self.a.post_json(self.path, REQUEST)[2])["suggestions"][0]
            request = dict(id=proposed["id"], reviewed="1")
            self.assertEqual(catalog(False), radio_stations.STATIONS)
            self.assertEqual(self.a.post_json(self.approve, request)[0], 403)
            self.assertEqual(self.c.post_json(self.approve, request, csrf=False)[0], 403)
            self.assertEqual(self.c.post_json(self.approve, {"id": proposed["id"]})[0], 400)
            self.assertEqual(self.c.post_json(self.approve, dict(request, reviewed=True))[0], 400)
            self.assertEqual(self.c.post_json(self.approve, request)[0], 303)
            self.assertEqual(self.c.post_json(self.approve, request)[0], 404)
            self.assertEqual(self.get(self.a)["suggestions"], [])
            entries = catalog(True)
            station, = entries.keys() - radio_stations.STATIONS.keys()
            self.assertEqual(entries[station]["stream"], proposed["url"])
            self.assertNotIn("site", entries[station])
            self.assertEqual(self.b.post_json(self.path, dict(action="favorite", value=True, station=station))[0], 200)
            remove = {"id": station}
            self.assertEqual(self.b.post_json(self.remove, remove)[0], 403)
            self.assertEqual(self.c.post_json(self.remove, remove, csrf=False)[0], 403)
            self.assertEqual(self.c.post_json(self.remove, {})[0], 400)
            self.assertEqual(self.c.post_json(self.remove, {"id": "midnight"})[0], 404)
            self.assertEqual(self.c.post_json(self.remove, remove)[0], 303)
            self.assertEqual(self.c.post_json(self.remove, remove)[0], 404)
            self.assertEqual(catalog(False), radio_stations.STATIONS)
            self.assertEqual(self.get(self.b), EMPTY)
