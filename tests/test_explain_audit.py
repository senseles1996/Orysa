"""EXPLAIN-аудит: гарячі запити не сканують великі таблиці цілком."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import app as social_app  # noqa: E402
import explain_audit  # noqa: E402


class ExplainAuditTest(unittest.TestCase):
    def test_hot_queries_use_indexes(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "audit.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                explain_audit.seed(conn, users=100, posts=1000)
                self.assertEqual(explain_audit.audit(conn), [])

    def test_marketplace_and_wardrobe_indexes_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "audit.db")
            social_app.init_db(db)
            with social_app.connect(db) as conn:
                names = {row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'index'")}
        for name in ("idx_listings_active_recent", "idx_edition_items_owner",
                     "idx_post_reactions_post"):
            self.assertIn(name, names)


if __name__ == "__main__":
    unittest.main()
