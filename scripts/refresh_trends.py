#!/usr/bin/env python3
"""Офлайн-перерахунок агрегатів трендів (№19).

Завдання cron може заздалегідь оновити зріз. Без нього перший
запит після зміни видимості чи тегів або через хвилину оновить
зріз. Решта запитів читають готові рядки.

  ORYSA_DB  шлях до БД (типово social.db поруч із app.py)
"""
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app  # noqa: E402


def main() -> int:
    db_path = os.environ.get(
        "ORYSA_DB",
        str(Path(__file__).resolve().parent.parent / "social.db"))
    social_app.init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        count = social_app.SocialHandler.refresh_trend_aggregates(conn)
    finally:
        conn.close()
    print(f"trend aggregates refreshed: {count} topics")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
