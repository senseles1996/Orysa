"""Exercise the signed-in directory without changing the onboarding fixtures."""
import json
from pathlib import Path
import re
import tempfile
import threading
import unittest
import urllib.parse

from test_app import Client, social_app


class ConnectionsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = str(Path(tmp.name) / "connections.db")
        server = social_app.make_server("127.0.0.1", 0, self.db_path)
        self.port = server.server_port
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

    def register(self, username, display_name):
        client = Client(self.port)
        status, _, _ = client.request("POST", "/register", data={
            "username": username, "display_name": display_name, "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        self.assertEqual(status, 303)
        return client

    def test_connections_only_my_accepted_people(self):
        owner = self.register("cx_owner", "Власник")
        fan = self.register("cx_reader", "Олена")
        self.register("cx_writer", "Олег")
        mutual = self.register("cx_friend", "Анна")
        stranger = self.register("cx_other", "Гість")
        self.assertEqual(Client(self.port).request("GET", "/connections")[1]["location"], ["/login"])
        self.assertEqual(owner.request("GET", "/connections?tab=other")[0], 400)
        self.assertIn("Підписників ще немає", owner.request("GET", "/connections")[2])
        for tab in ("followers", "following"):
            url = f'href="/connections?tab={tab}"'
            self.assertIn(url, owner.request("GET", "/profile/cx_owner")[2])
            self.assertNotIn(url, stranger.request("GET", "/profile/cx_owner")[2])
        for user, name in ((fan, "cx_owner"), (owner, "cx_writer"), (owner, "cx_friend"),
                           (mutual, "cx_owner")):
            self.assertEqual(user.post_json(f"/users/{name}/follow", {"intent": "follow"})[0], 200)
        fan.post_json("/settings/privacy", {"is_private": "1"})
        owner.post_json("/settings/privacy", {"is_private": "1"})
        self.assertTrue(json.loads(stranger.post_json("/users/cx_owner/follow")[2])["requested"])
        for tab, expected in (("followers", ["cx_reader", "cx_friend"]),
                              ("following", ["cx_writer", "cx_friend"]), ("mutual", ["cx_friend"])):
            status, headers, html = owner.request("GET", "/connections?tab=" + tab)
            self.assertEqual(status, 200)
            self.assertIn("no-store", headers["cache-control"][0])
            self.assertEqual(sorted(re.findall(r'class="cx-person" href="/profile/(\w+)"', html)),
                             sorted(expected))
            self.assertIn('href="/messages/cx_friend"', html)
            self.assertIn('href="/connections?tab=requests"', html)
            self.assertIn('class="cx-count">1<', html)
            self.assertNotIn("cx_other", html)
            self.assertNotIn("data-collection=", html)
        self.assertNotIn("cx_friend", stranger.request("GET", "/connections?user=cx_owner")[2])
        owner.post_json("/settings/language", {"language": "en"})
        body = owner.request("GET", "/connections?tab=following&q=@CX_FRIEND")[2]
        self.assertIn("Mutuals", body)
        self.assertIn('href="/profile/cx_friend"', body)
        self.assertNotIn('href="/profile/cx_writer"', body)
        self.assertIn('tab=mutual&amp;q=%40CX_FRIEND', body)
        self.assertIn('No results', owner.request("GET", "/connections?q=%25")[2])

    def test_connections_paging_search_and_visibility(self):
        owner = self.register("cx_many", "Список")
        with social_app.connect(self.db_path) as conn:
            uid = conn.execute("SELECT id FROM users WHERE username='cx_many'").fetchone()[0]
            for i in range(35):
                peer = conn.execute(
                    "INSERT INTO users (username, display_name, password_hash, age_band, created_at, bio)"
                    " VALUES (?, ?, 'x', ?, ?, 'hidden biography')",
                    (f"cx_member{i}", 'Київ <&>' if i == 0 else f"Ім’я {i}",
                     "16-17" if i == 34 else "18+", social_app.now_iso())).lastrowid
                conn.execute("INSERT INTO follows VALUES (?, ?, ?)", (peer, uid, social_app.now_iso()))
                if i in (31, 32):
                    pair = (peer, uid) if i == 31 else (uid, peer)
                    conn.execute("INSERT INTO blocks VALUES (?,?,?)", (*pair, social_app.now_iso()))
                if i == 33:
                    conn.execute("UPDATE users SET banned_until='2999-01-01' WHERE id=?", (peer,))
        first = owner.request("GET", "/connections?q=cx_member")[2]
        self.assertIn('tab=followers&amp;q=cx_member&amp;page=2', first)
        second = owner.request("GET", "/connections?q=cx_member&page=2")[2]
        self.assertEqual(first.count('class="cx-person"'), 30)
        self.assertEqual(second.count('class="cx-person"'), 1)
        self.assertNotIn('hidden biography', first + second)
        self.assertNotIn('page=3', second)
        self.assertEqual(sorted(map(int, re.findall(r'href="/profile/cx_member(\d+)"', first + second))),
                         list(range(31)))
        result = owner.request("GET", "/connections?" + urllib.parse.urlencode({"q":"КИЇВ"}))[2]
        self.assertIn("Київ &lt;&amp;&gt;", result)
        self.assertEqual(result.count('class="cx-person"'), 1)

    def test_requests_search_authorization_and_decisions(self):
        owner = self.register("inbox_owner", "Власник")
        first = self.register("inbox_one", "Дарина")
        other = self.register("inbox_two", "Олег")
        owner.post_json("/settings/privacy", {"is_private": "1"})
        inbox = "/connections?tab=requests"
        path = "/users/inbox_owner/follow"
        self.assertIn("Нових запитів немає", owner.request("GET", inbox)[2])
        for user in first, other:
            self.assertTrue(json.loads(user.post_json(path, {"intent": "follow"})[2])["requested"])
        self.assertIn("хоче підписатися на вас", owner.request("GET", "/notifications")[2])
        self.assertIn("tab=requests&amp;q=inbox_one", owner.request("GET", "/notifications")[2])
        self.assertNotIn("inbox_one", owner.request("GET", "/connections")[2])
        html = owner.request("GET", inbox + "&" + urllib.parse.urlencode({"q": "ДАРИ"}))[2]
        self.assertIn('class="cx-count">2<', html)
        self.assertIn('aria-label="Прийняти @inbox_one"', html)
        self.assertNotIn("inbox_two", html)
        self.assertNotIn('class="cx-chat"', html)
        approve = re.search(r'action="(/follow-requests/\d+/approve)"', html)[1]
        self.assertEqual(other.post_json(approve)[0], 404)
        self.assertEqual(owner.post_json(approve, csrf=False)[0], 403)
        self.assertTrue(json.loads(owner.post_json(approve)[2])["approved"])
        self.assertEqual(owner.post_json(approve)[0], 404)
        self.assertIn('href="/profile/inbox_one"', owner.request("GET", "/connections")[2])
        self.assertNotIn("хоче підписатися", first.request("GET", "/notifications")[2])
        self.assertIn("ви підписані на цей профіль", first.request("GET", "/notifications")[2])
        owner.post_json("/settings/language", {"language": "en"})
        html = owner.request("GET", inbox)[2]
        self.assertIn('class="cx-count">1<', html)
        self.assertIn("Decline @inbox_two", html)
        self.assertNotIn("inbox_one", html)
        reject = re.search(r'action="(/follow-requests/\d+/reject)"', html)[1]
        status, headers, _ = owner.request("POST", reject, data={
            "csrf_token": owner.csrf(), "source": "connections", "q": "@inbox_two", "page": "1"})
        self.assertEqual(status, 303)
        self.assertEqual(headers["location"], [inbox + "&q=%40inbox_two"])
        self.assertIn("No pending requests", owner.request("GET", inbox)[2])
        self.assertNotIn("inbox_two", owner.request("GET", "/connections")[2])
        self.assertNotIn("inbox_two", owner.request("GET", "/notifications")[2])
        self.assertNotIn('data-requested="1"', other.request("GET", "/profile/inbox_owner")[2])

    def test_withdrawn_and_hidden_requests_cannot_be_approved(self):
        owner = self.register("gate_owner", "Власник")
        reader = self.register("gate_reader", "Гість")
        owner.post_json("/settings/privacy", {"is_private": "1"})
        inbox, path = "/connections?tab=requests", "/users/gate_owner/follow"
        reader.post_json(path, {"intent": "follow"})
        old = re.search(r'action="(/follow-requests/\d+/approve)"', owner.request("GET", inbox)[2])[1]
        reader.post_json(path, {"intent": "cancel"})
        reader.post_json(path, {"intent": "follow"})
        self.assertEqual(owner.post_json(old)[0], 404)
        new = re.search(r'action="(/follow-requests/\d+/approve)"', owner.request("GET", inbox)[2])[1]
        self.assertNotEqual(old, new)
        for condition in ("blocked", "minor", "banned"):
            with social_app.connect(self.db_path) as conn:
                conn.execute("DELETE FROM blocks")
                conn.execute("UPDATE users SET age_band=?, banned_until=? WHERE username='gate_reader'",
                             ("16-17" if condition == "minor" else "18+",
                              "2999-01-01" if condition == "banned" else None))
                if condition == "blocked":
                    conn.execute("INSERT INTO blocks SELECT requester_id, target_id, created_at FROM follow_requests")
            self.assertNotIn("gate_reader", owner.request("GET", inbox)[2])
            self.assertNotIn('class="cx-count"', owner.request("GET", "/connections")[2])
            self.assertNotIn(new, owner.request("GET", "/settings")[2])
            self.assertEqual(owner.post_json(new)[0], 404)
            with social_app.connect(self.db_path) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM follows").fetchone()[0], 0)

    def test_simultaneous_decisions_only_one_wins(self):
        from concurrent.futures import ThreadPoolExecutor
        owner = self.register("race_owner", "Власник")
        reader = self.register("race_reader", "Читач")
        owner.post_json("/settings/privacy", {"is_private": "1"})
        reader.post_json("/users/race_owner/follow", {"intent": "follow"})
        html = owner.request("GET", "/connections?tab=requests")[2]
        paths = re.findall(r'action="(/follow-requests/\d+/(?:approve|reject))"', html)
        self.assertEqual(len(paths), 2)
        headers = {"X-CSRF-Token": owner.csrf()}
        barrier = threading.Barrier(2)

        def post(path):
            client = Client(self.port)
            client.cookies.update(owner.cookies)
            barrier.wait(timeout=5)
            return client.request("POST", path, json_body={}, headers=headers)[0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(post, paths))
        self.assertEqual(sorted(statuses), [200, 404])
        self.assertEqual("race_reader" in owner.request("GET", "/connections")[2], statuses[0] == 200)
        self.assertIn("Нових запитів немає", owner.request("GET", "/connections?tab=requests")[2])
