"""Short-lived, free reactions in internal Orysa live rooms.

These effects never enter a wallet, inventory, private chat or alert count.
Only a fixed symbol key is accepted. Names are resolved at read time.
"""
from datetime import datetime, timezone
import re
import time


SCHEMA = """
CREATE TABLE IF NOT EXISTS live_gift_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    live_id INTEGER NOT NULL REFERENCES live_sessions(id) ON DELETE CASCADE,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    nonce TEXT NOT NULL,
    sent_ms BIGINT NOT NULL,
    UNIQUE(live_id, sender_id, nonce)
);
CREATE INDEX IF NOT EXISTS idx_live_gift_room ON live_gift_events(live_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_live_gift_sender ON live_gift_events(sender_id, sent_ms DESC);
CREATE INDEX IF NOT EXISTS idx_live_gift_expiry ON live_gift_events(sent_ms);
"""
KINDS = ("bloom", "comet", "heart", "wave")
COOLDOWN = 4000
WINDOW = 15000
KEEP = 3600000


def _clock():
    return time.time_ns() // 1_000_000


def _host(conn, live, uid, stamp):
    """Recheck the current audience, host and room before each delivery."""
    return conn.execute("""
        SELECT h.id FROM live_sessions l JOIN users h ON h.id = l.host_id
        JOIN users u ON u.id = ?
        WHERE l.id = ? AND l.ended_at IS NULL AND l.is_ai = 0 AND h.is_ai = 0
          AND h.age_band = '18+' AND u.age_band = '18+' AND u.is_ai = 0
          AND (h.banned_until IS NULL OR h.banned_until <= ?)
          AND (u.banned_until IS NULL OR u.banned_until <= ?)
          AND (h.is_private = 0 OR h.id = u.id OR EXISTS (
              SELECT 1 FROM follows WHERE follower_id = u.id AND following_id = h.id))
          AND NOT EXISTS (SELECT 1 FROM blocks
              WHERE (blocker_id = u.id AND blocked_id = h.id)
                 OR (blocker_id = h.id AND blocked_id = u.id))
        """, (uid, live, stamp, stamp)).fetchone()


def _unavailable(handler):
    return handler._send_json({"ok": False, "error": "Ефір недоступний."}, 404)


def read(handler, live, connect):
    value = handler.query.get("after", ["0"])[0]
    if not re.fullmatch(r"[0-9]{1,18}", value) or live > 2**63 - 1:
        return _unavailable(handler)
    conn = connect(handler.db_path)
    try:
        user = handler.current_user(conn)
        if not user:
            return handler._send_json({"ok": False}, 401)
        uid = user["id"]
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        host = _host(conn, live, uid, stamp)
        if not host:
            return _unavailable(handler)
        # If a person has blocked either party the event vanishes. Don't
        # reveal a private sender's name to people who cannot see that profile.
        # Start with the latest effects. Once a cursor exists, resume from
        # the oldest unseen effect so a burst cannot jump past the cursor.
        joining = int(value) == 0
        order = "DESC" if joining else "ASC"
        rows = conn.execute(f"""
            SELECT e.id, e.kind, e.sender_id,
                CASE WHEN u.is_private = 0 OR u.id = ? OR EXISTS (
                    SELECT 1 FROM follows WHERE follower_id = ? AND following_id = u.id)
                    THEN u.display_name ELSE '' END AS name
            FROM live_gift_events e JOIN users u ON u.id = e.sender_id
            WHERE e.live_id = ? AND e.id > ? AND e.sent_ms >= ?
              AND u.age_band = '18+' AND u.is_ai = 0
              AND (u.banned_until IS NULL OR u.banned_until <= ?)
              AND (u.restricted_until IS NULL OR u.restricted_until <= ?)
              AND NOT EXISTS (SELECT 1 FROM blocks
                  WHERE (blocker_id IN (?, ?) AND blocked_id = u.id)
                     OR (blocker_id = u.id AND blocked_id IN (?, ?)))
            ORDER BY e.id {order} LIMIT 6""",
            (uid, uid, live, int(value), _clock() - WINDOW, stamp, stamp,
             uid, host["id"], uid, host["id"])).fetchall()
        if joining:
            rows.reverse()
        events = [{"id": row["id"], "kind": row["kind"], "name": row["name"],
                   "mine": row["sender_id"] == uid} for row in rows]
    finally:
        conn.close()
    return handler._send_json({"viewer": user["username"], "events": events})


def _record(conn, live, sender, kind, nonce):
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    host = _host(conn, live, sender, stamp)
    if not host or host["id"] == sender:
        return {"ok": False, "error": "Ефір недоступний."}, 404
    existing = conn.execute(
        "SELECT id, kind FROM live_gift_events WHERE live_id=? AND sender_id=? AND nonce=?",
        (live, sender, nonce)).fetchone()
    if existing:
        if existing["kind"] != kind:
            return {"ok": False, "error": "Інший подарунок уже надіслано."}, 409
        return {"ok": True, "id": existing["id"], "replay": True}, 200
    now = _clock()
    recent = conn.execute(
        "SELECT sent_ms FROM live_gift_events WHERE sender_id=? AND sent_ms>? "
        "ORDER BY sent_ms DESC LIMIT 8", (sender, now - 60000)).fetchall()
    wait = COOLDOWN + recent[0]["sent_ms"] - now if recent else 0
    if len(recent) >= 8:
        wait = max(wait, recent[-1]["sent_ms"] + 60000 - now)
    if wait > 0:
        return {"ok": False, "error": "Зачекай перед наступним подарунком.",
                "retryAfter": (wait + 999) // 1000}, 429
    # Bound cleanup inside the write transaction after a long quiet period.
    conn.execute("""DELETE FROM live_gift_events WHERE id IN (
        SELECT id FROM live_gift_events WHERE sent_ms < ? ORDER BY sent_ms LIMIT 256
    )""", (now - KEEP,))
    row = conn.execute(
        "INSERT INTO live_gift_events (live_id, sender_id, kind, nonce, sent_ms) VALUES (?,?,?,?,?)",
        (live, sender, kind, nonce, now))
    return {"ok": True, "id": row.lastrowid}, 201


def send(handler, live, immediate):
    ctx = handler._authed_write()
    if ctx is None:
        return
    conn, user, data = ctx
    try:
        kind = data.get("kind")
        nonce = data.get("nonce")
        if (kind not in KINDS or not isinstance(nonce, str)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{12,60}", nonce) or live > 2**63 - 1):
            return handler._send_json({"ok": False, "error": "Невідомий подарунок."}, 400)
        with immediate(conn):
            result, status = _record(conn, live, user["id"], kind, nonce)
    finally:
        conn.close()
    headers = [("Retry-After", str(result["retryAfter"]))] if status == 429 else []
    return handler._send_json(result, status, headers)
