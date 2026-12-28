"""Route contracts for the dock and portable community radio views."""
from pathlib import Path
import re
import tempfile
import threading
import unittest

from test_app import Client, social_app


class NavigationRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.server = social_app.make_server("127.0.0.1", 0, str(root / "db.sqlite"), str(root / "media"))
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.client = Client(self.server.server_port)
        status, _, html = self.client.request("POST", "/register", data={
            "username": "route_audit", "display_name": "Route audit", "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303, html)

    def test_meet_keeps_search_as_its_parent_not_its_exact_page(self):
        for path in ("/people", "/meet"):
            code, _, html = self.client.request("GET", path)
            self.assertEqual(code, 200)
            nav = re.search(r'<nav class="bottom-nav"[^>]*>.*?</nav>', html, re.S)[0]
            self.assertEqual(nav.count('aria-current='), 1, path)
            self.assertIn('href="/search" aria-current="location"', nav)
        self.assertIn('class="section-back" href="/people"', html)

    def test_radio_uses_valid_community_slugs_only_on_authenticated_visible_pages(self):
        for slug in ("street-style-ua", "123", "a" + "b" * 39):
            code, _, body = self.client.post_json("/groups", {
                "name": slug, "slug": slug, "privacy": "public"})
            self.assertEqual(code, 201, body)
            path = "/groups/" + slug
            code, headers, html = self.client.request("GET", path)
            self.assertEqual(code, 200)
            self.assertTrue('src="/static/radio-navigation.js?' in html, path)
            self.assertIn("x-orysa-view", headers)
            for client, target in ((self.client, path + "?hidden=1"), (Client(self.server.server_port), path)):
                code, headers, html = client.request("GET", target)
                self.assertEqual(code, 200)
                self.assertFalse('src="/static/radio-navigation.js?' in html, target)
                self.assertNotIn("x-orysa-view", headers)
        for slug in ("ab", "UPPERCASE", "a" * 41, "bad_slug", "not/one/slug"):
            code, headers, html = self.client.request("GET", "/groups/" + slug)
            self.assertEqual(code, 404)
            self.assertFalse('src="/static/radio-navigation.js?' in html, slug)
            self.assertNotIn("x-orysa-view", headers)
