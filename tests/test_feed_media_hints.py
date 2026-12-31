"""Server hints for opening the timeline and swiping through Watch."""
import base64
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

import app
import studio_films
from test_app import Client


class FeedMediaHints(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.uploads = self.root / "uploads"
        db = str(self.root / "test.db")
        server = app.make_server("127.0.0.1", 0, db, str(self.uploads))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.db = app.connect(db)
        self.addCleanup(self.db.close)
        self.guest, self.me = Client(server.server_port), Client(server.server_port)
        status, _, _ = self.me.request("POST", "/register", data={
            "username": "film_author", "display_name": "Film", "password": "abcdef123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303)
        self.author = self.db.execute("SELECT id FROM users WHERE username='film_author'").fetchone()[0]

    def post(self, index, extension):
        stem = f"{index:032x}"
        name = f"{stem}.{extension}"
        (self.uploads / name).write_bytes(b"x" * 1024)
        with self.db:
            self.db.execute(
                "INSERT INTO posts(author_id,body,media_kind,image_name,created_at) VALUES(?,?,?,?,?)",
                (self.author, "Sample", "video" if extension == "mp4" else "image", name, app.now_iso()))
        return stem

    def test_only_opening_home_image_is_eager(self):
        self.post(1, "jpg")
        top = self.post(2, "jpg")
        def photos(client, path):
            status, _, page = client.request("GET", path)
            self.assertEqual(status, 200)
            return re.findall(r'<img class="post-image" [^>]+>', page)
        first, second = photos(self.me, "/")
        self.assertIn(top, first)
        self.assertIn('loading="eager" fetchpriority="high" decoding="async"', first)
        self.assertIn('loading="lazy"', second)
        for img in photos(self.guest, "/?feed=all") + photos(self.me, "/?before=3"):
            self.assertIn('loading="lazy"', img)
        self.post(3, "mp4")
        self.assertTrue(all('loading="lazy"' in img for img in photos(self.me, "/")))

    def test_only_available_smaller_renditions_and_permitted_posters(self):
        old, new = self.post(1, "mp4"), self.post(2, "mp4")
        for stem, size in ((old, 1200), (new, 300)):
            (self.uploads / f"{stem}.poster.jpg").write_bytes(b"poster")
            (self.uploads / f"{stem}-270p.mp4").write_bytes(b"x" * size)
            hls = self.uploads / (stem + "-hls")
            hls.mkdir()
            (hls / "master.m3u8").write_text("#EXTM3U")
        status, _, page = self.me.request("GET", "/watch?mode=latest", headers={"Save-Data": "on"})
        self.assertEqual(status, 200)
        first, second = re.findall(r'<video [^>]*data-autoplay-video[^>]*>', page)
        self.assertIn(f' poster="/media/{new}.poster.jpg"', first)
        self.assertIn(f' data-watch-poster="/media/{old}.poster.jpg"', second)
        self.assertIn(f' data-low-src="/media/{new}-270p.mp4"', first)
        self.assertIn(f'src="/media/{new}.mp4"', first)
        self.assertNotIn("data-low-src", second)
        home = self.me.request("GET", "/")[2]
        self.assertEqual(home.count(' poster="/media/'), 2)
        self.assertNotIn("data-low-src", home)
        with self.db:
            self.db.execute("UPDATE users SET is_private=1 WHERE id=?", (self.author,))
        self.assertNotIn(new, self.guest.request("GET", "/watch?mode=latest")[2])
        for suffix in (".poster.jpg", "-270p.mp4"):
            path = "/media/" + new + suffix
            self.assertEqual(self.guest.request("GET", path)[0], 404)
            self.assertEqual(self.me.request("GET", path)[0], 200)

    def test_trimmed_lead_in_never_becomes_a_poster(self):
        stem = self.post(1, "mp4")
        (self.uploads / f"{stem}.poster.jpg").write_bytes(b"untrimmed frame zero")
        (self.uploads / f"{stem}-270p.mp4").write_bytes(b"x" * 300)
        hls = self.uploads / (stem + "-hls")
        hls.mkdir()
        (hls / "master.m3u8").write_text("#EXTM3U")
        with self.db:
            self.db.execute("""UPDATE posts SET edit_graph='{"trim_start":1,"speed":1.5,"cover_at":2}'""")
        home = self.me.request("GET", "/")[2]
        watch = self.me.request("GET", "/watch?mode=latest")[2]
        for page in (home, watch):
            self.assertNotIn(f"{stem}.poster.jpg", page)
            self.assertIn('data-trim-start="1.0"', page)
            self.assertIn('data-speed="1.5"', page)
        self.assertIn('data-cover-at="2.0"', home)
        self.assertNotIn('data-cover-at=', watch)
        self.assertIn(f' data-low-src="/media/{stem}-270p.mp4"', watch)
        with self.db:
            self.db.execute("""UPDATE posts SET edit_graph='{"trim_start":1}'""")
        self.assertNotIn(f"{stem}.poster.jpg", self.me.request("GET", "/")[2])
        self.assertNotIn(f"{stem}.poster.jpg", self.me.request("GET", "/watch?mode=latest")[2])

    def test_studio_frames_follow_the_selected_mood(self):
        # Works in a fresh checkout before the Docker asset decoder has run.
        covers = self.root / "static"
        covers.mkdir()
        for slug in studio_films.FILMS:
            name = slug + "-cover.webp"
            encoded = studio_films.STATIC.parent / "assets-b64" / "static" / (name + ".b64")
            frame = base64.b64decode(encoded.read_bytes(), validate=True)
            self.assertEqual(app.inspect_image(frame)[:3], ("webp", "image/webp", 256))
            self.assertLess(len(frame), 20 * 1024)
            (covers / name).write_bytes(frame)
            (covers / (slug + ".mp4")).touch()
        with patch.object(app, "STATIC_DIR", covers):
            status, _, page = self.guest.request("GET", "/watch?studio=1&mood=calm")
            self.assertEqual(status, 200)
            self.assertIn(' poster="/static/northern-lights-cover.webp"', page)
            self.assertEqual(page.count(' poster="/static/'), 1)
            self.assertEqual(page.count(' data-watch-poster="/static/'), len(studio_films.FILMS) - 1)
            for slug in studio_films.FILMS:
                status, headers, _ = self.guest.request("GET", f"/static/{slug}-cover.webp")
                self.assertEqual((status, headers["content-type"][0]), (200, "image/webp"))
