"""Рейки головної + нескінченний скрол стрічки."""
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402
ROOT = Path(__file__).resolve().parent.parent


class ScrollRailsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def register(self, username, dob="1990-01-01"):
        client = Client(self.port)
        status, _, body = client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "password123", "date_of_birth": dob,
            "rules_accepted": "1"})
        self.assertEqual(status, 303, body)
        return client

    def test_rails_and_infinite_pager(self):
        adult = self.register("railadult")
        minor = self.register("railminor", dob="2012-01-01")
        conn = sqlite3.connect(self.db_path)
        adult_id = conn.execute(
            "SELECT id FROM users WHERE username='railadult'").fetchone()[0]
        conn.execute(
            "INSERT INTO groups (slug, name, owner_id, privacy, created_at)"
            " VALUES ('railclub', 'Клуб рейок', ?, 'public',"
            " '2026-12-14T00:00:00+00:00')", (adult_id,))
        conn.execute(
            "INSERT INTO groups (slug, name, owner_id, privacy, created_at)"
            " VALUES ('railsecret', 'Таємний клуб', ?, 'private',"
            " '2026-12-14T00:00:00+00:00')", (adult_id,))
        conn.execute(
            "INSERT INTO limited_editions (creator_id, field, value, title,"
            " edition_size, price_coins, created_at)"
            " VALUES (?, 'top', 'hoodie', 'Худі рейки', 10, 900,"
            " '2026-12-14T00:00:00+00:00')", (adult_id,))
        conn.execute(
            "INSERT INTO live_sessions (host_id, title, started_at)"
            " VALUES (?, 'Ефір рейки', '2026-12-14T00:00:00+00:00')",
            (adult_id,))
        for i in range(25):
            conn.execute(
                "INSERT INTO posts (author_id, body, created_at)"
                " VALUES (?, ?, '2026-12-14T00:00:00+00:00')",
                (adult_id, f"Допис рейки {i}"))
        conn.commit()
        conn.close()

        status, _, body = adult.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("h-rail", body)
        self.assertNotIn("Клуб рейок", body)
        self.assertNotIn("hero-people", body)
        self.assertNotIn("feed-start", body)
        self.assertLess(body.index("data-infinite-next"), body.index('class="h-rail-wrap"'))
        self.assertIn("Худі рейки", body)       # маркетплейс дорослому
        self.assertIn("Ефір рейки", body)       # live дорослому
        self.assertIn("data-infinite-next", body)

        status, _, search = adult.request("GET", "/search")
        self.assertEqual(status, 200)
        self.assertIn("Клуб рейок", search)
        self.assertNotIn("Таємний клуб", search)
        self.assertNotIn("Худі рейки", search)
        self.assertNotIn("Ефір рейки", search)
        self.assertNotIn("Клуб рейок", minor.request("GET", "/search")[2])
        self.assertNotIn("Клуб рейок", adult.request("GET", "/search?q=unrelated")[2])

        status, _, body = minor.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertNotIn("Клуб рейок", body)    # доросла група не дітям
        self.assertNotIn("Худі рейки", body)    # економіка не дітям
        self.assertNotIn("Ефір рейки", body)    # live не дітям

        guest = Client(self.port)
        status, _, body = guest.request("GET", "/?feed=all")
        self.assertEqual(status, 200)
        self.assertNotIn("Худі рейки", body)
        self.assertNotIn("Ефір рейки", body)

    def test_scroll_assets(self):
        root = Path(__file__).resolve().parent.parent
        css = (root / "static" / "styles.css").read_text()
        js = (root / "static" / "app.js").read_text()
        self.assertIn(".h-rail", css)
        self.assertIn("overscroll-behavior-x: contain", css)
        self.assertIn("data-infinite-next", js)
        self.assertIn("rootMargin: \"900px\"", js)
        self.assertNotIn(".story-row", css)  # мертвий селектор №101


if __name__ == "__main__":
    unittest.main()

class RailDragTest(unittest.TestCase):
    def test_drag_wheel_masks_progress(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn('rail.addEventListener("wheel"', js)
        self.assertIn("requestAnimationFrame(glide)", js)
        self.assertIn("animation-timeline: scroll(root block)", css)
        self.assertIn("mask-image: linear-gradient(90deg", css)

class TransitionsGesturesTest(unittest.TestCase):
    def test_vt_swipe_rails_unified(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("pagereveal", js); self.assertIn("pageswap", js)
        self.assertIn("setPointerCapture", js)
        self.assertIn("Math.abs(vel) > 0.55", js)
        self.assertIn(".feed-tabs, .world-tabs, .live-rings", js)
        self.assertIn("view-transition-name: chrome-top", css)
        self.assertIn("touch-action: pan-y", css)


class ScrollV3Test(unittest.TestCase):
    def test_infinite_everywhere_and_speculation(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertGreaterEqual(app.count("data-infinite-next"), 4)
        self.assertIn("section.slide[id]", js)
        self.assertIn("watchFeed.appendChild", js)
        self.assertIn('if (!pager.querySelector("a"))', js)
        self.assertIn("speculationrules", app)
        self.assertIn("inline-speculation-rules", app)
        self.assertIn('"eagerness":"moderate"', app)
        self.assertIn("orysa-rail:", js)
        self.assertIn("to-top", js); self.assertIn(".to-top", css)
        self.assertIn("topbar-shrink", css)
        self.assertIn("skeleton-sweep", css)

class RailsEverywhereTest(unittest.TestCase):
    def test_wardrobe_collections_toc(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("item-rail", app)
        self.assertIn(".wardrobe-options, .item-rail", js)
        self.assertIn(".wardrobe-options { flex-wrap: nowrap", css)
        self.assertIn("toc-rail", js); self.assertIn(".toc-rail", css)
        # Anchor jumps can skip the old IntersectionObserver band. The rail
        # tracks the heading at its lower edge even after a large scroll.
        toc = js.split('nav.className = "toc-rail"', 1)[1].split("})();", 1)[0]
        self.assertIn("nav.getBoundingClientRect().bottom", toc)
        self.assertIn("heads[n].getBoundingClientRect().top", toc)
        self.assertIn('window.addEventListener("scroll", scheduleSync', toc)
        self.assertIn('a.setAttribute("aria-current", "true")', toc)
        self.assertIn('a.removeAttribute("aria-current")', toc)

class TransitionsV3Test(unittest.TestCase):
    def test_back_direction_and_item_morph(self):
        js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        self.assertIn('navigationType === "traverse"', js)
        self.assertIn('return "back"', js)
        self.assertIn(".item-stage", js)
        self.assertNotIn(".person-card:first-child .person-photo", css)
        self.assertIn("active-view-transition-type(forward)", css)
