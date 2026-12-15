#!/usr/bin/env python3
"""Доставка вебхуків із webhook_outbox: HMAC-SHA256, ретраї, SSRF-гард.

Запускайте періодично (cron/systemd timer). ORYSA_DB — шлях до БД.
Підпис: заголовок X-Orysa-Signature: sha256=<hex hmac(secret, body)>.
"""
import hashlib
import hmac
import ipaddress
import os
import socket
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as social_app  # noqa: E402

BACKOFF_MINUTES = (1, 5, 30, 120, 720, 1440)


def _public_https(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parsed.hostname, 443)
    except OSError:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local \
                or ip.is_reserved or ip.is_multicast:
            return False
    return True


def main() -> int:
    db_path = os.environ.get(
        "ORYSA_DB",
        str(Path(__file__).resolve().parent.parent / "social.db"))
    social_app.init_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = conn.execute(
        "SELECT o.*, w.url, w.secret, w.active FROM webhook_outbox o"
        " JOIN webhooks w ON w.id = o.webhook_id"
        " WHERE o.status = 'pending' AND o.next_attempt_at <= ?"
        " ORDER BY o.id LIMIT 100", (now,)).fetchall()
    sent = failed = 0
    for row in rows:
        body = row["payload"].encode("utf-8")
        signature = hmac.new(row["secret"].encode(), body,
                             hashlib.sha256).hexdigest()
        ok = False
        if row["active"] and _public_https(row["url"]):
            request = urllib.request.Request(
                row["url"], data=body, method="POST",
                headers={"Content-Type": "application/json",
                         "X-Orysa-Event": row["event"],
                         "X-Orysa-Signature": f"sha256={signature}"})
            try:
                with urllib.request.urlopen(request, timeout=10) as resp:
                    ok = 200 <= resp.status < 300
            except (urllib.error.URLError, OSError):
                ok = False
        attempts = row["attempts"] + 1
        with conn:
            if ok:
                conn.execute(
                    "UPDATE webhook_outbox SET status='sent', attempts=?,"
                    " sent_at=? WHERE id=?", (attempts, now, row["id"]))
                sent += 1
            elif attempts > len(BACKOFF_MINUTES):
                conn.execute(
                    "UPDATE webhook_outbox SET status='dead', attempts=?"
                    " WHERE id=?", (attempts, row["id"]))
                failed += 1
            else:
                nxt = (datetime.now(timezone.utc) + timedelta(
                    minutes=BACKOFF_MINUTES[attempts - 1])).isoformat(
                        timespec="seconds")
                conn.execute(
                    "UPDATE webhook_outbox SET attempts=?,"
                    " next_attempt_at=? WHERE id=?",
                    (attempts, nxt, row["id"]))
                failed += 1
    print(f"webhooks: sent={sent} failed={failed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
