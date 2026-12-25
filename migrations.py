"""Версійні міграції бази Orysa (DevOps, №25).

SCHEMA в app.py створює таблиці з нуля (CREATE TABLE IF NOT EXISTS),
а зміни наявних баз ідуть сюди: кожна міграція — версія, назва й SQL.
apply_migrations() ідемпотентна: застосовані версії записуються в
schema_migrations і повторно не виконуються. SQL пишемо сумісним із
SQLite і Postgres (див. db_compat.translate_sql).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

# (версія, назва, SQL) — лише додавати в кінець, не редагувати старі.
MIGRATIONS: list[tuple[int, str, str]] = [
    (1, "індекс непрочитаних сповіщень",
     "CREATE INDEX IF NOT EXISTS idx_notifications_unread"
     " ON notifications(user_id) WHERE read_at IS NULL"),
    (2, "індекс коментарів допису",
     "CREATE INDEX IF NOT EXISTS idx_comments_post_created"
     " ON comments(post_id, created_at, id)"),
    (3, "індекс дописів автора за часом",
     "CREATE INDEX IF NOT EXISTS idx_posts_author_created"
     " ON posts(author_id, created_at DESC, id DESC)"),
    (4, "індекс повідомлень пари користувачів",
     "CREATE INDEX IF NOT EXISTS idx_messages_pair_created"
     " ON messages(sender_id, recipient_id, created_at, id)"),
    (5, "пари знайомств із взаємних жестів",
     "INSERT INTO meet_pairs (user_low, user_high, created_at) "
     "SELECT a.viewer_id, a.target_id, "
     "CASE WHEN a.created_at > b.created_at THEN a.created_at ELSE b.created_at END "
     "FROM meet_swipes a JOIN meet_swipes b "
     "ON b.viewer_id = a.target_id AND b.target_id = a.viewer_id AND b.liked = 1 "
     "WHERE a.liked = 1 AND a.viewer_id < a.target_id "
     "ON CONFLICT(user_low, user_high) DO NOTHING"),
    (6, "прибрати зайвий індекс жестів",
     "DROP INDEX IF EXISTS idx_meet_swipes_target"),
    (7, "прибрати широкий індекс пар",
     "DROP INDEX IF EXISTS idx_meet_pairs_high"),
]


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Застосовує незастосовані міграції; повертає їхні версії."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        " version INTEGER PRIMARY KEY, name TEXT NOT NULL,"
        " applied_at TEXT NOT NULL)")
    done = {row[0] for row in conn.execute(
        "SELECT version FROM schema_migrations")}
    applied: list[int] = []
    for version, name, sql in MIGRATIONS:
        if version in done:
            continue
        try:
            conn.execute(sql)
        except sqlite3.Error:
            # Таблиці ще немає (свіжа база іншого порядку) — міграцію
            # не позначаємо застосованою, спробуємо наступного старту.
            continue
        conn.execute(
            "INSERT INTO schema_migrations (version, name, applied_at)"
            " VALUES (?, ?, ?)",
            (version, name,
             datetime.now(timezone.utc).isoformat(timespec="seconds")))
        applied.append(version)
    conn.commit()
    return applied
