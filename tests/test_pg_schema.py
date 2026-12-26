"""Тести генератора PostgreSQL-схеми (підготовка до Vercel)."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pg_schema  # noqa: E402
import app as social_app  # noqa: E402


class PgSchemaTest(unittest.TestCase):
    def test_conversion(self):
        ddl = pg_schema.to_postgres(social_app.SCHEMA)
        self.assertEqual(pg_schema.check(ddl), [])
        self.assertIn("GENERATED ALWAYS AS IDENTITY", ddl)
        self.assertNotIn("AUTOINCREMENT", ddl)
        self.assertNotIn("COLLATE NOCASE", ddl)
        self.assertNotIn("WITHOUT ROWID", ddl.upper())
        for table in ("users", "posts", "groups", "inventory", "wallets",
                      "stories", "polls", "bookmarks"):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table}", ddl)

    def test_cli_check(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "pg_schema.py"), "--check"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("OK:", proc.stdout)


if __name__ == "__main__":
    unittest.main()
