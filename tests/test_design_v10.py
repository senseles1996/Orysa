"""Дизайн v10 за референсом: My World, Live-вітрина, маркетплейс."""
import http.client, os, sys, tempfile, threading, unittest
from pathlib import Path
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app
ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")

class V10Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "t.db")
        self.server = social_app.make_server("127.0.0.1", 0, self.db)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.cookie = self._register()
    def tearDown(self):
        self.server.shutdown(); self.tmp.cleanup()
    def _req(self, method, path, body=None, cookie=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if cookie: headers["Cookie"] = cookie
        c.request(method, path, body=body, headers=headers)
        r = c.getresponse(); data = r.read().decode("utf-8", "replace")
        return r.status, {k.lower(): v for k, v in r.getheaders()}, data
    def _register(self):
        import urllib.parse, datetime
        dob = (datetime.date.today() - datetime.timedelta(days=365*25)).isoformat()
        body = urllib.parse.urlencode({"username":"andrii","display_name":"Andrii",
            "password":"password123","date_of_birth":dob,"rules_accepted":"1"})
        status, headers, _ = self._req("POST", "/register", body)
        self.assertIn(status, (200,302,303))
        return headers.get("set-cookie","").split(";")[0]
    def test_my_world_profile(self):
        status, _, html = self._req("GET", "/profile/andrii", cookie=self.cookie)
        self.assertEqual(status, 200)
        for marker in ("Мій світ", "world-tabs", 'id="world-room"',
                       'id="world-wardrobe"', "Налаштувати кімнату"):
            self.assertIn(marker, html)
        self.assertIn(".world-room", CSS)
    def test_live_showcase(self):
        import sqlite3
        conn = sqlite3.connect(self.db)
        uid = conn.execute("SELECT id FROM users WHERE username='andrii'").fetchone()[0]
        conn.execute("INSERT INTO live_sessions (host_id,title,started_at) VALUES (?,?,datetime('now'))",
                     (uid, "Показую образ"))
        conn.commit(); conn.close()
        status, _, html = self._req("GET", "/live", cookie=self.cookie)
        self.assertEqual(status, 200)
        for marker in ("live-badge", "LIVE", "live-rings", "Показую образ"):
            self.assertIn(marker, html)
    def test_marketplace_categories(self):
        import sqlite3
        conn = sqlite3.connect(self.db)
        uid = conn.execute("SELECT id FROM users WHERE username='andrii'").fetchone()[0]
        for field, value, title in (("pet","dragon","Dragon Pet"),
                                    ("car","sport_car","Sport Car"),
                                    ("scene","neon_tokyo","Neon Room")):
            conn.execute("INSERT INTO limited_editions (creator_id,field,value,title,"
                         "edition_size,price_coins,created_at) VALUES (?,?,?,?,10,500,datetime('now'))",
                         (uid, field, value, title))
        conn.commit(); conn.close()
        status, _, html = self._req("GET", "/marketplace?cat=pets", cookie=self.cookie)
        self.assertEqual(status, 200)
        self.assertIn("Dragon Pet", html); self.assertNotIn("Sport Car", html)
        self.assertIn("market-tabs", html)
        status, _, html = self._req("GET", "/marketplace?cat=cars", cookie=self.cookie)
        self.assertIn("Sport Car", html); self.assertNotIn("Dragon Pet", html)
if __name__ == "__main__":
    unittest.main()
