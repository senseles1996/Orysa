"""Кампуси №68: тип спільноти, фільтр, бейдж студента лише за доменом."""

import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
from test_app import Client  # noqa: E402


class CampusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "test.db")
        cls.server = social_app.make_server("127.0.0.1", 0, cls.db_path)
        for bucket in cls.server.rate_limits:
            cls.server.rate_limits[bucket] = (100000, 3600)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever,
                         daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def test_campus_and_student_badge(self):
        student = Client(self.port)
        status, _, body = student.request(
            "POST", "/register",
            data={"username": "campus_student", "display_name": "Студент",
                  "password": "secret123", "date_of_birth": "2004-01-01",
                  "rules_accepted": "1"})
        self.assertEqual(status, 303, body)

        status, _, body = student.post_json(
            "/groups", {"name": "Кампус КПІ", "slug": "kpi-campus",
                        "kind": "campus", "city": "Київ"})
        self.assertEqual(status, 201, body)
        status, _, body = student.request("GET", "/groups?kind=campus")
        self.assertIn("Кампус КПІ", body)
        self.assertIn("кампус", body)
        status, _, body = student.request("GET", "/groups?kind=community")
        self.assertNotIn("Кампус КПІ", body)

        # Звичайна пошта бейдж не дає.
        status, _, _ = student.post_json(
            "/settings/student", {"student_email": "me@gmail.com"})
        self.assertEqual(status, 400)
        status, _, body = student.post_json(
            "/settings/student", {"student_email": "me@kpi.edu.ua"})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["student_domain"], "kpi.edu.ua")
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT student_domain, email FROM users"
                " WHERE username = 'campus_student'").fetchone()
        self.assertEqual(row[0], "kpi.edu.ua")
        self.assertNotIn("me@", row[0] + row[1])  # адреса не збережена
        status, _, body = student.request("GET", "/profile/campus_student")
        self.assertIn("Студент · kpi.edu.ua", body)


if __name__ == "__main__":
    unittest.main()
