"""Page connection lifetimes and isolation, independent of production data."""
import json
import sqlite3
import threading
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from test_app import Client, social_app


class PageConnections(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        handler = type("Handler", (social_app.SocialHandler,),
                       {"db_path": str(Path(directory.name) / "local.db")})
        self.server = social_app.BoundedThreadingHTTPServer(
            ("127.0.0.1", 0), handler, max_connections=1)
        self.addCleanup(self.server.server_close)
        with self.server.page_connection() as db:
            db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY)")

    def assertClosed(self, db):
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")

    def test_rollback_and_discard(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.server.page_connection() as db:
                db.execute("INSERT INTO events VALUES (1)")
                db.execute("INSERT INTO events VALUES (1)")
        self.assertClosed(db)
        with self.server.page_connection() as fresh:
            self.assertEqual(fresh.execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)

    def test_concurrent_read_does_not_share_uncommitted_data(self):
        def read():
            with self.server.page_connection() as reader:
                return reader.execute("SELECT count(*) FROM events").fetchone()[0]

        with ThreadPoolExecutor(1) as worker:
            with self.server.page_connection() as writer:
                writer.execute("INSERT INTO events VALUES (2)")
                self.assertEqual(worker.submit(read).result(timeout=5), 0)
            self.assertEqual(worker.submit(read).result(timeout=5), 1)
        self.assertLessEqual(len(self.server._idle_db), 1)

    @unittest.skipUnless(sqlite3.threadsafety == 3, "requires serialized SQLite")
    def test_reuses_across_threads_and_closes_idle(self):
        with self.server.page_connection() as db:
            pass

        def check():
            with self.server.page_connection() as other:
                self.assertIs(other, db)
                self.assertEqual(other.execute("PRAGMA foreign_keys").fetchone()[0], 1)

        with ThreadPoolExecutor(1) as worker:
            worker.submit(check).result(timeout=5)
        self.server.server_close()
        self.assertClosed(db)

    def test_shutdown_during_lease(self):
        with self.server.page_connection() as db:
            self.server.server_close()
            db.execute("SELECT 1")
        self.assertClosed(db)

    def test_nonserialized_sqlite_uses_disposable_connections(self):
        with patch.object(sqlite3, "threadsafety", 1):
            server = social_app.BoundedThreadingHTTPServer(
                ("127.0.0.1", 0), self.server.RequestHandlerClass)
        self.addCleanup(server.server_close)
        with server.page_connection() as db:
            db.execute("SELECT 1")
        self.assertClosed(db)


class SessionIsolation(unittest.TestCase):
    def test_switch_account_and_revoke_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            with social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "accounts.db")) as server:
                thread = threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True)
                thread.start()
                try:
                    clients = [Client(server.server_port) for _ in range(2)]
                    for i, client in enumerate(clients):
                        name = f"account{i}"
                        self.assertEqual(client.request("POST", "/register", data={
                            "username": name, "display_name": name, "password": "local-test-only",
                            "rules_accepted": "1", "date_of_birth": "1990-01-01"})[0], 303)
                    for i in (0, 1, 0, 1):
                        status, _, body = clients[i].request("GET", "/api/v1/me")
                        self.assertEqual(status, 200)
                        self.assertEqual(json.loads(body)["data"]["username"], f"account{i}")
                    if sqlite3.threadsafety == 3:
                        self.assertEqual(clients[0].request("GET", "/messages")[0], 200)
                        with patch.object(social_app, "connect", wraps=social_app.connect) as opened:
                            self.assertEqual(clients[1].request("GET", "/messages")[0], 200)
                            opened.assert_not_called()
                    stale = Client(server.server_port)
                    stale.cookies = clients[0].cookies.copy()
                    self.assertEqual(clients[0].post_json("/logout")[0], 200)
                    self.assertEqual(stale.request("GET", "/api/v1/me")[0], 401)
                    self.assertEqual(clients[1].request("GET", "/api/v1/me")[0], 200)
                finally:
                    server.shutdown()
                    thread.join()
