#!/usr/bin/env python3
"""EXPLAIN-аудит гарячих запитів Orysa.

Сіє тимчасову базу реалістичним обсягом, проганяє EXPLAIN QUERY PLAN
для запитів стрічки/профілю/сповіщень/повідомлень/маркетплейсу й
повертає ненульовий код, якщо велика таблиця сканується цілком
(SCAN без індексу). Запуск: python3 scripts/explain_audit.py
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("PBKDF2_ITERATIONS", "1000")

import app as social_app  # noqa: E402

NOW = "2026-12-14T00:00:00+00:00"
BIG_TABLES = ("posts", "likes", "comments", "follows", "messages",
              "notifications", "users", "marketplace_listings",
              "coin_transactions", "stories", "post_tags", "bookmarks",
              "live_sessions", "inventory", "animated_gifts",
              "edition_items", "group_members", "post_reactions",
              "meet_swipes", "meet_pairs", "meet_opt_in")

QUERIES = {
    "feed_latest": (
        "SELECT p.id FROM posts p JOIN users u ON u.id = p.author_id"
        " WHERE p.status = 'published' AND p.held = 0"
        " ORDER BY p.created_at DESC, p.id DESC LIMIT 20", ()),
    "feed_following": (
        "SELECT p.id FROM posts p WHERE p.status = 'published'"
        " AND EXISTS(SELECT 1 FROM follows f WHERE f.follower_id = ?"
        " AND f.following_id = p.author_id)"
        " ORDER BY p.id DESC LIMIT 20", (1,)),
    "profile_posts": (
        "SELECT id FROM posts WHERE author_id = ? AND status = 'published'"
        " ORDER BY id DESC LIMIT 20", (1,)),
    "post_liked_by_me": (
        "SELECT 1 FROM likes WHERE post_id = ? AND user_id = ?", (1, 1)),
    "post_comments": (
        "SELECT c.id FROM comments c JOIN users u ON u.id = c.author_id"
        " WHERE c.post_id = ? ORDER BY c.id DESC LIMIT 50", (1,)),
    "notifications": (
        "SELECT id FROM notifications WHERE user_id = ?"
        " ORDER BY id DESC LIMIT 50", (1,)),
    "notifications_unread": (
        "SELECT COUNT(*) FROM notifications"
        " WHERE user_id = ? AND read_at IS NULL", (1,)),
    "messages_pair": (
        "SELECT id FROM messages WHERE (sender_id = ? AND recipient_id = ?)"
        " OR (sender_id = ? AND recipient_id = ?)"
        " ORDER BY id DESC LIMIT 50", (1, 2, 2, 1)),
    "messages_unread": (
        "SELECT COUNT(*) FROM messages"
        " WHERE recipient_id = ? AND read_at IS NULL", (1,)),
    "followers_count": (
        "SELECT COUNT(*) FROM follows WHERE following_id = ?", (1,)),
    "following_list": (
        "SELECT following_id FROM follows WHERE follower_id = ?", (1,)),
    "user_by_username": (
        "SELECT id FROM users WHERE username = ?", ("user1",)),
    "tag_posts": (
        "SELECT post_id FROM post_tags WHERE tag = ?"
        " ORDER BY post_id DESC LIMIT 20", ("orysa",)),
    "stories_active": (
        "SELECT id FROM stories WHERE user_id = ? AND expires_at > ?", (1, NOW)),
    "marketplace_active": (
        "SELECT id FROM marketplace_listings WHERE status = 'active'"
        " ORDER BY id DESC LIMIT 50", ()),
    "wallet_history": (
        "SELECT id FROM coin_transactions WHERE user_id = ?"
        " ORDER BY id DESC LIMIT 50", (1,)),
    "bookmarks": (
        "SELECT post_id FROM bookmarks WHERE user_id = ?"
        " ORDER BY created_at DESC LIMIT 50", (1,)),
    "reports_queue": (
        "SELECT id FROM reports WHERE status = 'open'"
        " ORDER BY id DESC LIMIT 50", ()),
    "live_active": (
        "SELECT id FROM live_sessions WHERE ended_at IS NULL"
        " ORDER BY id DESC LIMIT 50", ()),
    "inventory_user": (
        "SELECT field FROM inventory WHERE user_id = ?", (1,)),
    "gifts_recipient": (
        "SELECT id FROM animated_gifts WHERE recipient_id = ?"
        " ORDER BY id DESC LIMIT 50", (1,)),
    "edition_items_owner": (
        "SELECT id FROM edition_items WHERE owner_id = ?", (1,)),
    "group_members": (
        "SELECT user_id FROM group_members WHERE group_id = ?", (1,)),
    "post_reactions": (
        "SELECT emoji, COUNT(*) FROM post_reactions WHERE post_id = ?"
        " GROUP BY emoji", (1,)),
    "sessions_user": (
        "SELECT token_hash FROM sessions WHERE user_id = ?", (1,)),
    # Ті самі форми, що колода, список пар, жест і скасування жесту.
    # SEARCH — точковий пошук. SCAN ... USING INDEX — прохід по вже
    # відфільтрованому індексу. SCAN без USING — повна таблиця, це помилка.
    # TEMP B-TREE після пошуку однієї людини лишається: сортувати десятки
    # її рядків дешевше, ніж писати ще один індекс на кожен жест.
    "meet_deck": (
        "SELECT u.id FROM meet_opt_in m JOIN users u ON u.id = m.user_id"
        " WHERE m.open = 1 AND u.age_band = '18+' AND u.is_ai = 0"
        " AND u.is_private = 0 AND u.id <> ?"
        " AND NOT EXISTS(SELECT 1 FROM blocks b"
        " WHERE b.blocker_id = ? AND b.blocked_id = u.id)"
        " AND NOT EXISTS(SELECT 1 FROM meet_swipes s"
        " WHERE s.viewer_id = ? AND s.target_id = u.id)"
        " ORDER BY m.user_id DESC LIMIT 40", (1, 1, 1)),
    "meet_pairs": (
        "SELECT user_high AS other_id, created_at FROM meet_pairs"
        " WHERE user_low = ? AND ended_at IS NULL"
        " UNION ALL"
        " SELECT user_low, created_at FROM meet_pairs"
        " WHERE user_high = ? AND ended_at IS NULL", (1, 1)),
    "meet_swipe": (
        "SELECT 1 FROM meet_swipes WHERE viewer_id = ? AND target_id = ?"
        " AND liked = 1", (1, 2)),
    "meet_undo": (
        "SELECT target_id FROM meet_swipes WHERE viewer_id = ?"
        " ORDER BY created_at DESC, target_id DESC LIMIT 1", (1,)),
}


def seed(conn, users=500, posts=5000):
    conn.executemany(
        "INSERT INTO users (username, display_name, password_hash,"
        " created_at) VALUES (?, ?, 'x', ?)",
        [(f"user{i}", f"User {i}", NOW) for i in range(1, users + 1)])
    conn.executemany(
        "INSERT INTO posts (author_id, body, status, created_at)"
        " VALUES (?, 'post', 'published', ?)",
        [((i % users) + 1, NOW) for i in range(posts)])
    conn.executemany(
        "INSERT OR IGNORE INTO likes (user_id, post_id, created_at)"
        " VALUES (?, ?, ?)",
        [((i % users) + 1, (i % posts) + 1, NOW) for i in range(20000)])
    conn.executemany(
        "INSERT INTO comments (post_id, author_id, body, created_at)"
        " VALUES (?, ?, 'c', ?)",
        [((i % posts) + 1, (i % users) + 1, NOW) for i in range(10000)])
    conn.executemany(
        "INSERT OR IGNORE INTO follows (follower_id, following_id, created_at)"
        " VALUES (?, ?, ?)",
        [((i % users) + 1, ((i * 7) % users) + 1, NOW)
         for i in range(10000) if (i % users) != ((i * 7) % users)])
    conn.executemany(
        "INSERT INTO messages (sender_id, recipient_id, body, created_at)"
        " VALUES (?, ?, 'm', ?)",
        [((i % users) + 1, ((i + 1) % users) + 1, NOW)
         for i in range(10000)])
    conn.executemany(
        "INSERT INTO notifications (user_id, actor_id, kind, created_at)"
        " VALUES (?, ?, 'like', ?)",
        [((i % users) + 1, ((i + 1) % users) + 1, NOW)
         for i in range(10000)])
    conn.executemany(
        "INSERT OR IGNORE INTO post_tags (post_id, tag) VALUES (?, 'orysa')",
        [(i + 1,) for i in range(0, posts, 2)])
    ids = [row[0] for row in conn.execute(
        "SELECT id FROM users ORDER BY id LIMIT ?", (users,))]
    if len(ids) >= 2:
        conn.executemany(
            "INSERT OR IGNORE INTO meet_opt_in (user_id, open, created_at)"
            " VALUES (?, ?, ?)",
            [(uid, 0 if n % 5 == 0 else 1, NOW) for n, uid in enumerate(ids)])
        conn.executemany(
            "INSERT OR IGNORE INTO meet_swipes"
            " (viewer_id, target_id, liked, created_at) VALUES (?, ?, ?, ?)",
            [(uid, ids[(n + step) % len(ids)], 0 if step % 3 == 0 else 1, NOW)
             for n, uid in enumerate(ids) for step in range(1, 21)])
        conn.executemany(
            "INSERT OR IGNORE INTO meet_pairs"
            " (user_low, user_high, created_at, ended_at, ended_by)"
            " VALUES (?, ?, ?, ?, ?)",
            [(*sorted((ids[n], ids[n + 1])), NOW,
              NOW if n % 4 == 0 else None, ids[n] if n % 4 == 0 else None)
             for n in range(0, len(ids) - 1, 2)])
    conn.commit()
    conn.execute("ANALYZE")


def audit(conn) -> list[str]:
    """Повертає список проблем: SCAN великої таблиці без індексу."""
    problems = []
    for name, (sql, params) in QUERIES.items():
        plan = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
        for row in plan:
            detail = row[-1]
            if detail.startswith("SCAN"):
                table = detail.split()[1]
                if table in BIG_TABLES and "USING" not in detail:
                    problems.append(f"{name}: {detail}")
    return problems


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "audit.db")
        social_app.init_db(db)
        with social_app.connect(db) as conn:
            seed(conn)
            problems = audit(conn)
    if problems:
        print("EXPLAIN-аудит: повні скани великих таблиць:")
        for problem in problems:
            print(" -", problem)
        return 1
    print(f"EXPLAIN-аудит чистий: {len(QUERIES)} гарячих запитів, "
          "повних сканів великих таблиць немає.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
