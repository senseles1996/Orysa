#!/usr/bin/env python3
"""Генератор PostgreSQL-схеми Orysa зі SQLite-схеми (підготовка до Vercel).

Використання:
  python3 scripts/pg_schema.py            # друкує DDL у stdout
  python3 scripts/pg_schema.py --check    # лише перевірка перетворення

Перетворення навмисно консервативне: ті самі таблиці, колонки й обмеження.
Різниці діалектів:
  INTEGER PRIMARY KEY AUTOINCREMENT -> BIGINT GENERATED ALWAYS AS IDENTITY
  COLLATE NOCASE                    -> (прибирається; унікальність без
                                        регістру робиться індексом lower())
  TEXT/INTEGER                      -> лишаються (сумісні)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as social_app  # noqa: E402


def to_postgres(sqlite_ddl: str) -> str:
    ddl = sqlite_ddl
    ddl = ddl.replace(
        "INTEGER PRIMARY KEY AUTOINCREMENT",
        "BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY")
    ddl = re.sub(r"\s+COLLATE NOCASE", "", ddl)
    ddl = re.sub(r"\)\s*WITHOUT ROWID", ")", ddl, flags=re.IGNORECASE)
    # SQLite дозволяє CHECK із переліком — Postgres теж; нічого не міняємо.
    header = (
        "-- Orysa PostgreSQL schema (згенеровано scripts/pg_schema.py)\n"
        "-- Джерело: SCHEMA у app.py. Не редагувати вручну.\n"
        "BEGIN;\n")
    footer = (
        "\n-- Унікальність без урахування регістру (аналог нечутливості до регістру):\n"
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower\n"
        "    ON users (lower(username));\n"
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_groups_slug_lower\n"
        "    ON groups (lower(slug));\n"
        "COMMIT;\n")
    return header + ddl.strip() + "\n" + footer


def check(ddl: str) -> list[str]:
    problems = []
    if "AUTOINCREMENT" in ddl:
        problems.append("лишився AUTOINCREMENT")
    if "COLLATE NOCASE" in ddl:
        problems.append("лишився COLLATE NOCASE")
    if "WITHOUT ROWID" in ddl.upper():
        problems.append("лишився WITHOUT ROWID")
    tables = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", ddl)
    if len(tables) < 20:
        problems.append(f"замало таблиць: {len(tables)}")
    if ddl.count("(") != ddl.count(")"):
        problems.append("незбалансовані дужки")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="лише перевірити перетворення")
    args = parser.parse_args(argv)
    ddl = to_postgres(social_app.SCHEMA)
    problems = check(ddl)
    if problems:
        for problem in problems:
            print(f"ПОМИЛКА: {problem}", file=sys.stderr)
        return 1
    if args.check:
        tables = re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", ddl)
        print(f"OK: {len(tables)} таблиць, DDL {len(ddl)} символів")
    else:
        print(ddl)
    return 0


if __name__ == "__main__":
    sys.exit(main())
