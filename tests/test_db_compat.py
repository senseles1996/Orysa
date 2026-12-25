"""DevOps/Postgres: транслятор SQL, аудит, версійні міграції."""

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402
import db_compat  # noqa: E402
import migrations  # noqa: E402


class TranslateTest(unittest.TestCase):
    def test_placeholders_outside_literals(self):
        self.assertEqual(
            db_compat.translate_sql(
                "SELECT * FROM users WHERE id = ? AND bio LIKE '%?%'"),
            "SELECT * FROM users WHERE id = %s AND bio LIKE '%?%'")
        self.assertEqual(
            db_compat.translate_sql("SELECT * FROM t WHERE x LIKE ? || '%'"),
            "SELECT * FROM t WHERE x LIKE %s || '%'")

    def test_insert_or_ignore(self):
        self.assertEqual(
            db_compat.translate_sql(
                "INSERT OR IGNORE INTO likes (user_id, post_id) VALUES (?, ?)"),
            "INSERT INTO likes (user_id, post_id) VALUES (%s, %s)"
            " ON CONFLICT DO NOTHING")

    def test_ulower_and_now(self):
        self.assertEqual(
            db_compat.translate_sql(
                "SELECT * FROM users WHERE ulower(username) = ulower(?)"
                " AND created_at < datetime('now')"),
            "SELECT * FROM users WHERE lower(username) = lower(%s)"
            " AND created_at < now()::text")

    def test_untranslatable_raises(self):
        with self.assertRaises(db_compat.UntranslatableSQL):
            db_compat.translate_sql("INSERT OR REPLACE INTO t VALUES (?)")
        with self.assertRaises(db_compat.UntranslatableSQL):
            db_compat.translate_sql(
                "SELECT * FROM posts_fts WHERE posts_fts MATCH ?")

    def test_audit_counts_manual_work(self):
        audit = db_compat.audit_source(
            (ROOT / "app.py").read_text(encoding="utf-8"))
        self.assertGreater(audit["lastrowid -> RETURNING id"], 0)
        self.assertIn("FTS5 -> tsvector", audit)


class MigrationsTest(unittest.TestCase):
    def test_apply_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "m.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                versions = [r[0] for r in conn.execute(
                    "SELECT version FROM schema_migrations ORDER BY version")]
                self.assertEqual(versions,
                                 [v for v, _, _ in migrations.MIGRATIONS])
                self.assertEqual(migrations.apply_migrations(conn), [])
                indexes = {r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'")}
                self.assertIn("idx_posts_author_created", indexes)
                self.assertIn("idx_messages_pair_created", indexes)
                self.assertIn("idx_meet_pairs_open_low", indexes)
                self.assertIn("idx_meet_pairs_open_high", indexes)
                self.assertIn("idx_meet_opt_in_open", indexes)
                self.assertNotIn("idx_meet_swipes_target", indexes)
                self.assertNotIn("idx_meet_pairs_high", indexes)
                tables = {r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                self.assertIn("meet_pairs", tables)
                low_plan = " ".join(row[3] for row in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT created_at FROM meet_pairs "
                    "WHERE user_low = 1 AND ended_at IS NULL"))
                high_plan = " ".join(row[3] for row in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT created_at FROM meet_pairs "
                    "WHERE user_high = 1 AND ended_at IS NULL"))
                self.assertIn("idx_meet_pairs_open_low", low_plan)
                self.assertIn("idx_meet_pairs_open_high", high_plan)
                open_plan = " ".join(row[3] for row in conn.execute(
                    "EXPLAIN QUERY PLAN SELECT user_id FROM meet_opt_in "
                    "WHERE open = 1 ORDER BY user_id DESC LIMIT 40"))
                self.assertIn("idx_meet_opt_in_open", open_plan)

    def test_existing_mutual_swipes_become_a_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "pairs.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                conn.execute("DELETE FROM schema_migrations WHERE version = 5")
                ids = []
                for name in ("pair_a", "pair_b"):
                    conn.execute(
                        "INSERT INTO users (username, display_name, password_hash,"
                        " age_band, created_at) VALUES (?, ?, 'x', '18+', ?)",
                        (name, name, "2026-01-01T00:00:00+00:00"))
                    ids.append(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
                low, high = sorted(ids)
                conn.execute("DELETE FROM meet_pairs")
                for viewer, target in ((low, high), (high, low)):
                    conn.execute(
                        "INSERT INTO meet_swipes (viewer_id, target_id, liked, created_at)"
                        " VALUES (?, ?, 1, ?)",
                        (viewer, target, "2026-02-02T00:00:00+00:00"))
                conn.commit()
                applied = migrations.apply_migrations(conn)
                self.assertEqual(applied, [5])
                row = conn.execute(
                    "SELECT user_low, user_high, ended_at FROM meet_pairs").fetchone()
                self.assertEqual((row[0], row[1], row[2]), (low, high, None))
                self.assertEqual(migrations.apply_migrations(conn), [])

    def test_legacy_rowid_tables_collapse_to_one_btree(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "legacy.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                ids = []
                for name in ("btree_a", "btree_b"):
                    conn.execute(
                        "INSERT INTO users (username, display_name, password_hash,"
                        " created_at) VALUES (?, ?, 'x', '2026-01-01T00:00:00+00:00')",
                        (name, name))
                    ids.append(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
                left, right = ids
                conn.executescript(f"""
                    DROP TABLE meet_swipes;
                    CREATE TABLE meet_swipes (
                        viewer_id INTEGER NOT NULL,
                        target_id INTEGER NOT NULL,
                        liked INTEGER NOT NULL,
                        created_at TEXT NOT NULL,
                        PRIMARY KEY (viewer_id, target_id)
                    );
                    INSERT INTO meet_swipes VALUES ({left}, {right}, 1, '2026-01-01T00:00:00+00:00');
                """)
                social_app._cluster_meet_tables(conn)
                sql = conn.execute(
                    "SELECT sql FROM sqlite_master WHERE name = 'meet_swipes'").fetchone()[0]
                self.assertIn("WITHOUT ROWID", sql.upper())
                kept = conn.execute(
                    "SELECT liked FROM meet_swipes WHERE viewer_id = ? AND target_id = ?",
                    (left, right)).fetchone()[0]
                self.assertEqual(kept, 1)
                plan = conn.execute(
                    "EXPLAIN QUERY PLAN SELECT liked FROM meet_swipes "
                    "WHERE viewer_id = ? AND target_id = ?",
                    (left, right)).fetchone()[-1]
                self.assertIn("PRIMARY KEY", plan)


if __name__ == "__main__":
    unittest.main()
