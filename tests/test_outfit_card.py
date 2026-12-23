"""HTTP checks for public outfit cards and viewer-specific fitting links."""

import sqlite3
import tempfile
import threading
import unittest
from html.parser import HTMLParser
from pathlib import Path

from test_app import Client, social_app


class PieceLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "data-outfit-piece" in attrs:
            self.links.append((attrs["data-outfit-piece"], attrs["href"]))


class OutfitCardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = str(Path(tmp.name) / "cards.db")
        server = social_app.make_server("127.0.0.1", 0, self.db)
        self.addCleanup(server.server_close)
        self.port = server.server_address[1]
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(server.shutdown)
        self.owner = self.register("card_owner", "Леся <L> & Co")
        self.viewer = self.register("card_viewer", "Гість")

    def register(self, username, name):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": name, "password": "test-password",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_only_worn_pieces_link_to_viewers_wardrobe(self):
        with sqlite3.connect(self.db) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='card_owner'").fetchone()[0]
            social_app.grant_items(conn, uid, [("top", "blazer"), ("accessory", "cap")], "test")
        outfit = {"top": "shirt", "bottoms": "trousers", "shoes": "sandals"}
        for accessory in ("cap", "none"):
            with self.subTest(accessory=accessory):
                status, _, body = self.owner.post_json("/avatar/save", {
                    "avatar": dict(outfit, accessory=accessory)})
                self.assertEqual(status, 200, body)
                status, _, body = self.viewer.request("GET", "/card/card_owner")
                self.assertEqual(status, 200)
                self.assertIn("Леся &lt;L&gt; &amp; Co", body)
                self.assertNotIn("Леся <L>", body)
                self.assertNotIn("blazer", body)
                self.assertNotIn("data-collection=", body)
                pieces = PieceLinks()
                pieces.feed(body)
                worn = list(outfit.values()) + (["cap"] if accessory == "cap" else [])
                self.assertCountEqual(pieces.links, [
                    (key, "/me?tab=wardrobe&piece=" + key) for key in worn])
                for key, href in pieces.links:
                    status, headers, _ = self.viewer.request("GET", href)
                    self.assertEqual(status, 303)
                    self.assertEqual(headers["location"], ["/profile/card_viewer#piece=" + key])

    def test_runway_variants_and_guest_login(self):
        outfit = social_app.runway.outfit(2)
        with social_app.connect(self.db) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='card_owner'").fetchone()[0]
            social_app.grant_items(conn, uid, social_app.runway.SETS[2], "test")
            conn.commit()
        self.assertEqual(self.owner.post_json("/avatar/save", {"avatar": outfit})[0], 200)
        page = self.viewer.request("GET", "/card/card_owner")[2]
        self.assertIn('data-ss27="3"', page)
        guest = Client(self.port)
        page = guest.request("GET", "/card/card_owner", headers={"Accept-Language": "en"})[2]
        self.assertIn("Blazer", page)
        self.assertIn("Legendary", page)
        self.assertIn("Sign in to try on", page)
        links = PieceLinks()
        links.feed(page)
        self.assertEqual(len(links.links), 3)
        for key, href in links.links:
            self.assertEqual(href, f"/me?tab=wardrobe&piece={key}&runway=3")
            self.assertEqual(guest.request("GET", href)[1]["location"], [f"/login#piece={key}&runway=3"])

    def test_card_menu_only_for_eligible_owner(self):
        link = 'href="/card/card_owner"'
        self.assertIn(link, self.owner.request("GET", "/profile/card_owner")[2])
        self.assertNotIn(link, self.viewer.request("GET", "/profile/card_owner")[2])
        with sqlite3.connect(self.db) as conn:
            conn.execute("UPDATE users SET is_private=1 WHERE username='card_owner'")
        self.assertNotIn(link, self.owner.request("GET", "/profile/card_owner")[2])

    def test_both_formats_recheck_visibility(self):
        paths = ("/card/card_owner", "/card/card_owner.svg")
        guest = Client(self.port)
        for path in paths:
            status, headers, body = guest.request("GET", path)
            self.assertEqual(status, 200)
            self.assertIn("Леся &lt;L&gt; &amp; Co", body)
            self.assertEqual(headers.get("cache-control"), ["private, no-store"], path)

        status, _, _ = self.owner.request("POST", "/users/card_viewer/block",
                                          data={"csrf_token": self.owner.csrf()})
        self.assertIn(status, (200, 303))
        for path in paths:
            self.assertEqual(self.viewer.request("GET", path)[0], 404)

        for private, age in [(1, "18+"), (0, "16-17")]:
            with self.subTest(private=private, age=age):
                with sqlite3.connect(self.db) as conn:
                    conn.execute("UPDATE users SET is_private=?, age_band=? "
                                 "WHERE username='card_owner'", (private, age))
                for path in paths:
                    self.assertEqual(guest.request("GET", path)[0], 404)
