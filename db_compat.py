"""Шар сумісності SQLite -> PostgreSQL (DevOps/Postgres, №25/№29).

Міграція на Postgres — лише за тригерами масштабу (DEPLOY.md), але шар
готовий заздалегідь: translate_sql() перетворює SQL застосунку в діалект
Postgres, audit_source() рахує конструкції, які ще треба переписати
вручну (lastrowid -> RETURNING id, FTS5 -> tsvector тощо).
"""

from __future__ import annotations

import re


class UntranslatableSQL(ValueError):
    """Конструкція, яку не можна безпечно перекласти автоматично."""


def _map_outside_literals(sql: str, fn) -> str:
    """Застосовує fn лише поза одинарними лапками рядкових літералів."""
    parts = re.split(r"('(?:[^']|'')*')", sql)
    return "".join(p if p.startswith("'") else fn(p) for p in parts)


def translate_sql(sql: str) -> str:
    """SQLite SQL -> PostgreSQL SQL для запитів застосунку.

    - ? -> %s (поза літералами; % екранується як %%)
    - INSERT OR IGNORE -> INSERT ... ON CONFLICT DO NOTHING
    - ulower( -> lower(
    - datetime('now') -> now()::text (час у застосунку — ISO-рядки)
    INSERT OR REPLACE і FTS5 не перекладаються: кидаємо помилку,
    щоб нічого не зламалося мовчки.
    """
    if re.search(r"\bINSERT\s+OR\s+REPLACE\b", sql, re.I):
        raise UntranslatableSQL("INSERT OR REPLACE: потрібен ON CONFLICT вручну")
    if re.search(r"\bfts5\b|\bMATCH\b", sql, re.I):
        raise UntranslatableSQL("FTS5: потрібен tsvector/GIN вручну")

    out = sql
    ignore = bool(re.search(r"\bINSERT\s+OR\s+IGNORE\b", out, re.I))
    out = re.sub(r"\bINSERT\s+OR\s+IGNORE\b", "INSERT", out, flags=re.I)
    out = re.sub(r"\bulower\s*\(", "lower(", out, flags=re.I)
    out = re.sub(r"\bdatetime\(\s*'now'\s*\)", "now()::text", out, flags=re.I)

    def placeholders(chunk: str) -> str:
        return chunk.replace("%", "%%").replace("?", "%s")

    out = _map_outside_literals(out, placeholders)
    if ignore and "ON CONFLICT" not in out.upper():
        stripped = out.rstrip().rstrip(";")
        out = stripped + " ON CONFLICT DO NOTHING"
    return out


# Конструкції, що потребують ручного переписування при міграції.
MANUAL_PATTERNS = {
    "lastrowid -> RETURNING id": r"\blastrowid\b",
    "FTS5 -> tsvector": r"\bfts5\b|posts_fts",
    "PRAGMA -> information_schema": r"\bPRAGMA\b",
    "INSERT OR REPLACE": r"\bINSERT\s+OR\s+REPLACE\b",
    "strftime -> to_char": r"\bstrftime\s*\(",
    "julianday -> extract(epoch)": r"\bjulianday\s*\(",
    "AUTOINCREMENT (схема)": r"\bAUTOINCREMENT\b",
    "COLLATE NOCASE (схема)": r"\bCOLLATE\s+NOCASE\b",
}


def audit_source(source: str) -> dict[str, int]:
    """Скільки місць у коді потребують ручної роботи для Postgres."""
    return {name: len(re.findall(pattern, source, re.I))
            for name, pattern in MANUAL_PATTERNS.items()}
