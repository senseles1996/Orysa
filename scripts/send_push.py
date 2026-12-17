#!/usr/bin/env python3
"""Відправлення Web Push (tickle) з черги push_outbox.

Потрібні змінні середовища:
  VAPID_PRIVATE_KEY  base64url сирого приватного ключа P-256 (32 байти)
  VAPID_PUBLIC_KEY   base64url некомпресованої точки (65 байт)
  VAPID_SUBJECT      mailto: або https: контакт оператора
  ORYSA_DB           шлях до БД (типово social.db поруч із app.py)

Запускайте періодично (cron/systemd timer). Повідомлення без payload:
браузер показує загальне сповіщення, деталі — у застосунку.
"""
import base64
import time
from datetime import datetime, timezone
import os
import sqlite3
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app  # noqa: E402


CALL_TTL_SECONDS = 30  # дзвінок ringing ~60 с; старий push марний


def push_headers(kind: str, token: str, public_b64: str) -> dict:
    """Дзвінок — високий пріоритет і короткий TTL; решта — як було."""
    headers = {
        "TTL": str(CALL_TTL_SECONDS) if kind == "call" else "86400",
        "Authorization": f"vapid t={token}, k={public_b64}",
        "Content-Length": "0",
    }
    if kind == "call":
        headers["Urgency"] = "high"
    return headers


def main() -> int:
    private_b64 = os.environ.get("VAPID_PRIVATE_KEY", "")
    public_b64 = os.environ.get("VAPID_PUBLIC_KEY", "")
    subject = os.environ.get("VAPID_SUBJECT", "mailto:admin@example.com")
    if not private_b64 or not public_b64:
        print("VAPID keys are not configured", file=sys.stderr)
        return 2
    private_key = base64.urlsafe_b64decode(
        private_b64 + "=" * (-len(private_b64) % 4))
    db_path = os.environ.get(
        "ORYSA_DB",
        str(Path(__file__).resolve().parent.parent / "social.db"))
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT o.id, o.user_id, o.kind, o.created_at, s.endpoint FROM push_outbox o"
        " JOIN push_subscriptions s ON s.user_id = o.user_id"
        " WHERE o.status = 'queued' ORDER BY o.id LIMIT 200").fetchall()
    done: dict[int, bool] = {}
    now = datetime.now(timezone.utc)
    for row in rows:
        if row["kind"] == "call":
            try:
                age = (now - datetime.fromisoformat(row["created_at"])).total_seconds()
            except ValueError:
                age = 0
            if age > 60:  # дзвінок уже пропущено: не будимо запізно
                done.setdefault(row["id"], False)
                continue
        endpoint = row["endpoint"]
        audience = f"{urlparse(endpoint).scheme}://{urlparse(endpoint).netloc}"
        token = social_app.vapid_jwt(audience, subject, private_key)
        request = urllib.request.Request(
            endpoint, data=b"", method="POST",
            headers=push_headers(row["kind"], token, public_b64))
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                ok = response.status in (200, 201, 202)
        except urllib.error.HTTPError as exc:
            ok = False
            if exc.code in (404, 410):  # підписка мертва
                conn.execute(
                    "DELETE FROM push_subscriptions WHERE endpoint = ?",
                    (endpoint,))
        except OSError:
            ok = False
        done[row["id"]] = done.get(row["id"], False) or ok
    for outbox_id, ok in done.items():
        conn.execute(
            "UPDATE push_outbox SET status = ?, sent_at = ? WHERE id = ?",
            ("sent" if ok else "failed", social_app.now_iso(), outbox_id))
    conn.commit()
    conn.close()
    print(f"push processed: {len(done)}")
    return 0


def loop(seconds: float) -> int:
    """Режим демона: дзвінки мають доходити за секунди, а не за хвилину cron."""
    while True:
        code = main()
        if code == 2:  # ключів немає: не крутимось даремно
            return code
        time.sleep(seconds)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--loop":
        raise SystemExit(loop(max(1.0, float(sys.argv[2]))))
    raise SystemExit(main())
