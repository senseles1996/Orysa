"""Стартовий 3D-образ прив'язаний лише до нової реєстрації."""
import json
import tempfile
import threading
import unittest
from pathlib import Path

from test_app import Client, social_app as app


class StarterLookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.db_path = str(Path(folder) / "test.db")
        server = app.make_server("127.0.0.1", 0, cls.db_path)
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.server = server
        cls.port = server.server_port

    def setUp(self):
        # Independent cases use the same loopback IP and local HTTP server.
        self.server.rate_limiter.reset("register:127.0.0.1")

    def register(self, name, **fields):
        client = Client(self.port)
        status, _, _ = client.request("POST", "/register", data={
            "username": name, "display_name": name, "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1", **fields,
        })
        self.assertEqual(status, 303)
        status, _, data = client.request("GET", "/api/avatar/" + name)
        self.assertEqual(status, 200)
        return json.loads(data)["avatar"]

    def test_only_starter_inventory_and_rendered_previews(self):
        self.assertEqual([n for n, _ in app.STARTER_MODELS.values()], [15, 17, 16, 25])
        for key, (number, _) in app.STARTER_MODELS.items():
            look = app.STARTER_LOOKS[key]
            with self.subTest(key=key):
                self.assertEqual(app.validate_avatar_config(look), look)
                self.assertTrue(all((k, look[k]) in app.STARTER_ITEMS for k in app.ITEM_FIELDS))
                for prefix, choice in (("pick_", key), ("model_", f"model-{number}")):
                    username = prefix + key
                    self.assertEqual(self.register(username, starter_look=choice), look)
                    with app.connect(self.db_path) as conn:
                        uid = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()[0]
                        draft, revision = app.model_studio.load(conn, uid)
                        self.assertEqual((draft["model"], draft["active"], revision), (number, 0, 1))
                status, headers, _ = Client(self.port).request("GET", f"/static/portrait-{number}.webp")
                self.assertEqual(status, 200)
                self.assertEqual(headers["content-type"], ["image/webp"])
                if key not in ("iris", "coral", "onyx"):
                    continue  # Only legacy clients used separate starter thumbnails.
                status, headers, _ = Client(self.port).request("GET", f"/static/starter-{key}.webp")
                self.assertEqual(status, 200)
                self.assertEqual(headers["content-type"], ["image/webp"])

    def test_legacy_signup_and_unknown_keys(self):
        self.assertEqual(self.register("without_pick"), app.DEFAULT_AVATAR)
        self.assertEqual(self.register("bad_pick", starter_look='{"top":"jacket"}'),
                         app.DEFAULT_AVATAR)
        status, _, body = Client(self.port).request("GET", "/register?starter_look=untrusted")
        self.assertEqual(status, 200)
        self.assertNotIn("untrusted", body)

    def test_signup_shows_four_live_models_and_keeps_old_outfits(self):
        client = Client(self.port)
        for key, old, live in (("iris", 8, 15), ("coral", 9, 16), ("onyx", 10, 17), ("ocean", 14, 17)):
            for value in (key, f"model-{old}"):
                with self.subTest(value=value):
                    self.assertEqual(app.starter_selection(value), (live, key))
                    page = client.request("GET", "/register?starter_look=" + value,
                                          headers={"Accept-Language":"uk"})[2]
                    options = page.split('class="starter-looks"', 1)[1].split('</fieldset>', 1)[0]
                    self.assertEqual(options.count('name="starter_look"'), 4)
                    self.assertEqual(options.count(' checked'), 1)
                    self.assertRegex(options, f'value="model-{live}" [^>]* checked>')
                    self.assertEqual('name="starter_outfit" value="ocean"' in options, key == "ocean")
                    self.assertNotIn('/static/runway-', options)
                    for title in ("Марта", "Соломія", "Денис", "Максим"):
                        self.assertIn(f'aria-label="{title}"', options)
            self.assertEqual(self.register("legacy_" + key, starter_look=f"model-{old}"),
                             app.STARTER_LOOKS[key])
        self.assertEqual(self.register("legacy_form", starter_look="model-17", starter_outfit="ocean"),
                         app.STARTER_LOOKS["ocean"])
        self.assertEqual(self.register("legacy_change", starter_look="model-15", starter_outfit="ocean"),
                         app.STARTER_LOOKS["iris"])

    def test_keep_choice_after_validation_error(self):
        status, _, body = Client(self.port).request("POST", "/register", data={
            "starter_look": "coral", "username": "x", "password": "temporary123"})
        self.assertEqual(status, 400)
        self.assertRegex(body, r'value="model-16" [^>]* checked>')
        self.assertNotIn("temporary123", body)

    def test_guest_content_and_localized_counters(self):
        author = Client(self.port)
        self.assertEqual(author.request("POST", "/register", data={
            "username": "guest_post", "display_name": "Гість", "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0], 303)
        self.assertEqual(author.post_json("/posts", {"body": "Зима"})[0], 201)
        _, _, html = Client(self.port).request("GET", "/?feed=all", headers={"Accept-Language": "en"})
        self.assertIn('class="card post"', html)
        self.assertNotIn('class="hero-people"', html)
        _, _, search = Client(self.port).request("GET", "/search", headers={"Accept-Language": "en"})
        self.assertIn("0 followers", search)
        self.assertNotIn("Pick your 3D avatar", html)
        signup = Client(self.port).request("GET", "/register", headers={"Accept-Language": "en"})[2]
        self.assertIn("Pick your 3D avatar", signup)
        self.assertIn("Зима", html)
        self.assertNotIn("0 підписників", search)

    def test_welcome_and_search_only_suggest_public_visible_groups(self):
        author, viewer, teen = (Client(self.port) for _ in range(3))
        for client, name, birth in [(author, "group_maker", "1990-01-01"),
                                    (viewer, "adult_visitor", "1990-01-01"),
                                    (teen, "teen_visitor", f"{app.datetime.now().year - 15}-01-01")]:
            self.assertEqual(client.request("POST", "/register", data={
                "username": name, "display_name": name, "password": "temporary123",
                "date_of_birth": birth, "rules_accepted": "1"})[0], 303)
        for slug in ("first-open", "first-closed"):
            self.assertEqual(author.post_json("/groups", {"name": slug, "slug": slug})[0], 201)
        self.assertEqual(author.post_json("/groups/first-closed/settings", {
            "name": "first-closed", "privacy": "private", "description": "Клуб"})[0], 200)
        for path in ("/welcome", "/search"):
            body = viewer.request("GET", path)[2]
            self.assertIn("/groups/first-open", body)
            self.assertNotIn("/groups/first-closed", body)
            self.assertNotIn("/groups/first-open", teen.request("GET", path)[2])
        self.assertEqual(author.post_json("/users/adult_visitor/block")[0], 200)
        for path in ("/welcome", "/search"):
            self.assertNotIn("/groups/first-open", viewer.request("GET", path)[2])
