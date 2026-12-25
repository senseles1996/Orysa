"""Експерименти №66: реєстр, пороги рішень, анти-метрики, неповнолітні."""

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as social_app  # noqa: E402
import experiments  # noqa: E402


class ExperimentsTest(unittest.TestCase):
    def test_registry_and_decisions(self):
        self.assertGreaterEqual(len(experiments.REGISTRY), 20)
        # Рано: менше 7 днів.
        self.assertEqual(experiments.decide(
            "look_cards_3", 3, 1000, 500, 1000, 700)["decision"], "wait")
        # Сильний ефект понад MDE 8 п.п. -> B.
        result = experiments.decide(
            "look_cards_3", 14, 2000, 1000, 2000, 1300)
        self.assertEqual(result["decision"], "ship_b", result)
        # Слабкий ефект -> A.
        self.assertEqual(experiments.decide(
            "look_cards_3", 14, 2000, 1000, 2000, 1020)["decision"], "keep_a")
        # Анти-метрика зупиняє навіть сильний ефект.
        self.assertEqual(experiments.decide(
            "look_cards_3", 14, 2000, 1000, 2000, 1300,
            {"reports": 0.15})["decision"], "stop")

    def test_assignment_excludes_minors_from_economy(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "t.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                for username, age in (("adult1", "18+"), ("teen1", "16-17")):
                    conn.execute(
                        "INSERT INTO users (username, display_name,"
                        " password_hash, age_band, created_at)"
                        " VALUES (?, ?, 'x', ?, ?)",
                        (username, username, age, social_app.now_iso()))
                conn.commit()
                adult = conn.execute(
                    "SELECT * FROM users WHERE username = 'adult1'").fetchone()
                teen = conn.execute(
                    "SELECT * FROM users WHERE username = 'teen1'").fetchone()
                self.assertIn(social_app.experiment_assign(
                    conn, adult, "pricing_layout"), ("a", "b"))
                # Стабільність призначення.
                self.assertEqual(
                    social_app.experiment_assign(conn, adult, "pricing_layout"),
                    social_app.experiment_assign(conn, adult, "pricing_layout"))
                self.assertIsNone(social_app.experiment_assign(
                    conn, teen, "pricing_layout"))
                self.assertIn(social_app.experiment_assign(
                    conn, teen, "why_this_post"), ("a", "b"))
                self.assertIsNone(social_app.experiment_assign(
                    conn, adult, "no_such_experiment"))

    def test_recommendation_readout_keeps_a_without_a_real_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "t.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                ids = []
                for name in ("arm_a", "arm_b"):
                    ids.append(conn.execute(
                        "INSERT INTO users(username,display_name,password_hash,"
                        "age_band,created_at) VALUES(?,?,'x','18+',?)",
                        (name, name, social_app.now_iso())).lastrowid)
                started = "2020-01-01T00:00:00+00:00"
                conn.execute(
                    "INSERT INTO experiment_assignments"
                    " (experiment,user_id,variant,assigned_at) VALUES(?,?,?,?)",
                    ("why_this_post", ids[0], "a", started))
                conn.execute(
                    "INSERT INTO experiment_assignments"
                    " (experiment,user_id,variant,assigned_at) VALUES(?,?,?,?)",
                    ("why_this_post", ids[1], "b", started))
                conn.commit()
                page = social_app.SocialHandler.__new__(
                    social_app.SocialHandler)._recommendation_readout(conn)
        self.assertIn("why_this_post", page)
        self.assertIn("лишити A", page)
        self.assertNotIn("ship_b", page)

    def test_meaningful_action_is_deduped_and_skips_minors(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "t.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                adult = conn.execute(
                    "INSERT INTO users(username,display_name,password_hash,"
                    "age_band,created_at) VALUES('grown','grown','x','18+',?)",
                    (social_app.now_iso(),)).lastrowid
                minor = conn.execute(
                    "INSERT INTO users(username,display_name,password_hash,"
                    "age_band,created_at) VALUES('young','young','x','13-15',?)",
                    (social_app.now_iso(),)).lastrowid
                social_app.note_meaningful(conn, adult, "follow", f"{adult}:9")
                social_app.note_meaningful(conn, adult, "follow", f"{adult}:9")
                social_app.note_meaningful(conn, minor, "comment", 1)
                conn.commit()
                count = conn.execute(
                    "SELECT COUNT(*) FROM analytics_events"
                    " WHERE event='meaningful_action'").fetchone()[0]
                self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
