#!/usr/bin/env python3
"""Операторські дії Orysa — лише той, хто має доступ до бази сервера.

Права модерації НЕ видаються автоматично за ADMIN_USERNAMES: хто першим
зайняв би ім'я власника до його реєстрації, отримав би модерацію
(аудит безпеки S2). Натомість власник реєструється звичайним акаунтом,
а оператор сервера видає права цією командою:

    python3 scripts/admin.py --db social.db grant <username>
    python3 scripts/admin.py --db social.db revoke <username>
    python3 scripts/admin.py --db social.db list
    python3 scripts/admin.py --db social.db reset-password <username>
    python3 scripts/admin.py --db social.db rename <old> <new>

reset-password потрібен закритій беті, доки пошта не підключена:
генерує тимчасовий пароль, друкує його ОДИН раз оператору (передати
користувачу особисто), відкликає всі сесії й токени скидання,
пише audit_log. Пароль ніде не зберігається відкритим.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


def _hash_password(password: str) -> str:
    """Той самий формат, що app.hash_password: pbkdf2_sha256$iter$salt$hash."""
    try:
        iterations = max(1000, int(os.environ.get("PBKDF2_ITERATIONS",
                                                  "310000")))
    except ValueError:
        iterations = 310000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=os.environ.get(
        "DATABASE_PATH", "social.db"), help="шлях до SQLite-бази")
    parser.add_argument("action",
                        choices=("grant", "revoke", "list", "reset-password",
                                 "rename"))
    parser.add_argument("username", nargs="?", help="ім'я користувача")
    parser.add_argument("new_username", nargs="?",
                        help="новий нік (лише для rename)")
    parser.add_argument("--operator", default="operator",
                        help="хто виконує дію (для audit_log)")
    args = parser.parse_args()

    db_path = Path(args.db).expanduser()
    if not db_path.exists():
        print(f"Бази не знайдено: {db_path}", file=sys.stderr)
        return 1
    with sqlite3.connect(db_path) as conn:
        if args.action == "list":
            rows = conn.execute(
                "SELECT username FROM users WHERE is_admin = 1"
                " ORDER BY username").fetchall()
            for (username,) in rows:
                print(username)
            if not rows:
                print("(адмінів немає)")
            return 0
        if not args.username:
            print("Вкажіть ім'я користувача.", file=sys.stderr)
            return 2
        if args.action == "rename":
            import re as _re
            new_name = (args.new_username or "").strip()
            if not _re.fullmatch(r"[A-Za-z0-9_]{3,30}", new_name):
                print("Новий нік: 3–30 символів, латиниця, цифри або _.",
                      file=sys.stderr)
                return 2
            row = conn.execute(
                "SELECT id, username FROM users"
                " WHERE username = ? COLLATE NOCASE",
                (args.username,)).fetchone()
            if row is None:
                print(f"Користувача {args.username} не знайдено.",
                      file=sys.stderr)
                return 1
            taken = conn.execute(
                "SELECT id FROM users WHERE username = ? COLLATE NOCASE"
                " AND id <> ?", (new_name, row[0])).fetchone()
            if taken is not None:
                print(f"Нік {new_name} уже зайнятий.", file=sys.stderr)
                return 1
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            with conn:
                conn.execute(
                    "UPDATE users SET username = ? WHERE id = ?",
                    (new_name, row[0]))
                try:
                    conn.execute(
                        "INSERT INTO audit_log (user_id, action, detail,"
                        " created_at) VALUES (?, 'admin_rename', ?, ?)",
                        (row[0], f"{row[1]} -> {new_name};"
                         f" operator:{args.operator}", now))
                except sqlite3.Error:
                    pass
            print(f"{row[1]} -> {new_name}")
            return 0
        if args.action == "reset-password":
            row = conn.execute(
                "SELECT id, username FROM users"
                " WHERE username = ? COLLATE NOCASE",
                (args.username,)).fetchone()
            if row is None:
                print(f"Користувача {args.username} не знайдено.",
                      file=sys.stderr)
                return 1
            user_id, username = row
            # Читабельний тимчасовий пароль: 4 групи по 4 символи.
            alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
            temp = "-".join(
                "".join(secrets.choice(alphabet) for _ in range(4))
                for _ in range(4))
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            with conn:
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (_hash_password(temp), user_id))
                conn.execute("DELETE FROM sessions WHERE user_id = ?",
                             (user_id,))
                for table_sql in (
                        "DELETE FROM auth_tokens WHERE user_id = ?",
                        "UPDATE api_tokens SET revoked_at = ?"
                        " WHERE user_id = ? AND revoked_at IS NULL"):
                    try:
                        if table_sql.startswith("UPDATE"):
                            conn.execute(table_sql, (now, user_id))
                        else:
                            conn.execute(table_sql, (user_id,))
                    except sqlite3.Error:
                        pass
                try:
                    conn.execute(
                        "INSERT INTO audit_log (user_id, action, detail,"
                        " created_at) VALUES (?, 'admin_password_reset',"
                        " ?, ?)", (user_id, f"operator:{args.operator}", now))
                except sqlite3.Error:
                    pass
            print(f"Тимчасовий пароль для {username}: {temp}")
            print("Передайте особисто й попросіть змінити в налаштуваннях."
                  " Усі сесії відкликано.")
            return 0
        value = 1 if args.action == "grant" else 0
        cursor = conn.execute(
            "UPDATE users SET is_admin = ? WHERE username = ? COLLATE NOCASE",
            (value, args.username))
        if cursor.rowcount == 1:
            try:
                row = conn.execute(
                    "SELECT id FROM users WHERE username = ? COLLATE NOCASE",
                    (args.username,)).fetchone()
                conn.execute(
                    "INSERT INTO audit_log (user_id, action, detail,"
                    " created_at) VALUES (?, ?, ?, ?)",
                    (row[0], f"admin_{args.action}",
                     f"operator:{args.operator}",
                     datetime.now(timezone.utc).isoformat(
                         timespec="seconds")))
            except sqlite3.Error:
                pass
        conn.commit()
        if cursor.rowcount != 1:
            print(f"Користувача {args.username} не знайдено.",
                  file=sys.stderr)
            return 1
        print(f"{args.username}: is_admin = {value}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
