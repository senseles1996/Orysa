"""One invited adult guest per public Orysa live room.

Guest media uses its own receive-only peer links. No signal is shared with
the broad host queue. A lease covers only the current request and publisher
tab; rejoining requires fresh consent. The host has a reserved listening slot.
"""
from contextlib import nullcontext
import re
import secrets
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS live_guest_seats (
    ticket TEXT PRIMARY KEY,
    live_id INTEGER NOT NULL REFERENCES live_sessions(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    state TEXT NOT NULL CHECK(state IN ('requested','invited','audio','video')),
    publisher TEXT,
    expires INTEGER NOT NULL,
    UNIQUE(live_id, user_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_live_guest_on_stage ON live_guest_seats(live_id)
    WHERE state <> 'requested';
CREATE INDEX IF NOT EXISTS idx_live_guest_expiry ON live_guest_seats(expires);
CREATE TABLE IF NOT EXISTS live_guest_links (
    ticket TEXT NOT NULL REFERENCES live_guest_seats(ticket) ON DELETE CASCADE,
    audience INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    peer TEXT NOT NULL,
    offer TEXT NOT NULL,
    answer TEXT NOT NULL DEFAULT '',
    expires INTEGER NOT NULL,
    PRIMARY KEY(ticket, audience),
    UNIQUE(ticket, peer)
);
CREATE INDEX IF NOT EXISTS idx_live_guest_link_expiry ON live_guest_links(expires);
CREATE TRIGGER IF NOT EXISTS live_guest_end AFTER UPDATE OF ended_at ON live_sessions
    WHEN NEW.ended_at IS NOT NULL
BEGIN
    DELETE FROM live_guest_seats WHERE live_id=NEW.id;
END;
-- Revoke only this host's outstanding invitations, stage lease and listener links.
-- Unbanning must not reactivate a previously consented camera or peer connection.
CREATE TRIGGER IF NOT EXISTS live_guest_ban AFTER INSERT ON live_bans
BEGIN
    DELETE FROM live_guest_links WHERE audience=NEW.user_id AND ticket IN (
        SELECT s.ticket FROM live_guest_seats s JOIN live_sessions l ON l.id=s.live_id
        WHERE l.host_id=NEW.host_id AND l.ended_at IS NULL);
    DELETE FROM live_guest_seats WHERE user_id=NEW.user_id AND live_id IN (
        SELECT id FROM live_sessions WHERE host_id=NEW.host_id AND ended_at IS NULL);
END;
"""


class Unavailable(Exception):
    def __init__(self, status=409):
        self.status = status


def _eligible(h, user):
    return user is not None and user["age_band"] == "18+" and not user["is_ai"] and not h._is_restricted(user)


def _token(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{16,48}", value):
        raise Unavailable(400)
    return value


def _sdp(data):
    value = data.get("sdp")
    if not isinstance(value, str) or len(value) > 20_000 or not value.startswith("v=0"):
        raise Unavailable(400)
    return value


def _exchange(h, conn, live, user, data):
    uid, now = user["id"], int(time.time())
    action = data.get("action")
    host = conn.execute(
        "SELECT u.* FROM live_sessions l JOIN users u ON l.host_id=u.id "
        "WHERE l.id=? AND l.ended_at IS NULL AND l.is_ai=0", (live,)).fetchone()
    if not _eligible(h, host) or host["is_private"] or not _eligible(h, user):
        raise Unavailable(403)
    owner = host["id"] == uid
    if not owner and (h._block_between(conn, host["id"], uid) or h._live_banned(conn, host["id"], uid)):
        raise Unavailable(403)
    if action:
        conn.execute("DELETE FROM live_guest_seats WHERE expires<=?", (now,))
        conn.execute("DELETE FROM live_guest_links WHERE expires<=?", (now,))
    rows = conn.execute(
        "SELECT u.*,s.ticket,s.state,s.publisher FROM live_guest_seats s "
        "JOIN users u ON s.user_id=u.id WHERE live_id=? AND expires>? ORDER BY s.rowid",
        (live, now)).fetchall()
    requests, me, seat = [], None, None
    for row in rows:
        if (not _eligible(h, row) or row["is_private"]
                or h._block_between(conn, host["id"], row["id"])
                or h._live_banned(conn, host["id"], row["id"])):
            if action:
                conn.execute("DELETE FROM live_guest_seats WHERE ticket=?", (row["ticket"],))
            continue
        if row["id"] == uid:
            me = row
        if row["state"] == "requested":
            requests.append(row)
        else:
            seat = row

    def present(row):
        return {"ticket": row["ticket"], "username": row["username"], "state": row["state"]}

    if not action:
        result = {"ok": True, "viewer": user["username"], "host": owner,
                  "canRequest": not owner and not user["is_private"],
                  "mine": present(me) if me else None}
        if owner:
            result["requests"] = [present(row) for row in requests]
        if seat and (owner or seat["id"] == uid or
                     (seat["state"] != "invited" and not h._block_between(conn, uid, seat["id"]))):
            result["seat"] = present(seat)
        return result
    if action == "request":
        if owner or user["is_private"]:
            raise Unavailable(403)
        if me:
            return {"ok": True}
        if seat or len(requests) >= 8:
            raise Unavailable()
        conn.execute("INSERT INTO live_guest_seats(ticket,live_id,user_id,state,expires) "
                     "VALUES(?,?,?,'requested',?)", (secrets.token_urlsafe(18), live, uid, now+90))
        return {"ok": True}

    ticket = _token(data.get("ticket"))
    if action in ("invite", "remove"):
        if not owner:
            raise Unavailable(403)
        if action == "invite":
            if seat or not any(r["ticket"] == ticket for r in requests):
                raise Unavailable()
            conn.execute("UPDATE live_guest_seats SET state='invited',expires=? WHERE ticket=?",
                         (now+60, ticket))
        else:
            conn.execute("DELETE FROM live_guest_seats WHERE ticket=? AND live_id=?", (ticket, live))
        return {"ok": True}
    if action == "leave":
        conn.execute("DELETE FROM live_guest_seats WHERE ticket=? AND live_id=? AND user_id=?",
                     (ticket, live, uid))
        return {"ok": True}
    if not seat or seat["ticket"] != ticket:
        raise Unavailable()
    if action == "join":
        mode = data.get("mode")
        if not me or me["ticket"] != ticket or seat["state"] != "invited" or mode not in ("audio", "video"):
            raise Unavailable()
        publisher = secrets.token_urlsafe(24)
        conn.execute("UPDATE live_guest_seats SET state=?,publisher=?,expires=? WHERE ticket=?",
                     (mode, publisher, now+18, ticket))
        return {"ok": True, "publisher": publisher}

    if seat["state"] == "invited":
        raise Unavailable()
    if seat["id"] == uid:
        if data.get("publisher") != seat["publisher"]:
            raise Unavailable(403)
        # Recheck both relationships on every sync, including the host
        # ↔ audience edge. A new block means the producer must drop that link.
        links = conn.execute(
            "SELECT u.*,l.peer,l.offer FROM live_guest_links l JOIN users u "
            "ON u.id=l.audience WHERE l.ticket=? AND l.expires>?", (ticket, now)).fetchall()
        valid = []
        for link in links:
            if (not _eligible(h, link) or h._block_between(conn, uid, link["id"])
                    or h._block_between(conn, host["id"], link["id"])
                    or h._live_banned(conn, host["id"], link["id"])):
                conn.execute("DELETE FROM live_guest_links WHERE ticket=? AND peer=?", (ticket, link["peer"]))
            else:
                valid.append(link)
        if action == "publish":
            conn.execute("UPDATE live_guest_seats SET expires=? WHERE ticket=? AND expires<?",
                         (now+18, ticket, now+12))
            return {"ok": True, "links": [{"peer": row["peer"], "offer": row["offer"]} for row in valid]}
        if action == "answer":
            peer = _token(data.get("peer"))
            if not any(link["peer"] == peer for link in valid):
                raise Unavailable()
            conn.execute("UPDATE live_guest_links SET answer=?,offer='' WHERE ticket=? AND peer=?",
                         (_sdp(data), ticket, peer))
            return {"ok": True}
        raise Unavailable(400)

    if h._block_between(conn, uid, seat["id"]):
        raise Unavailable(403)
    peer = _token(data.get("peer"))
    if action == "watch":
        if not owner:
            count = conn.execute(
                "SELECT COUNT(*) FROM live_guest_links WHERE ticket=? AND audience NOT IN (?,?)",
                (ticket, host["id"], uid)).fetchone()[0]
            if count >= 4:
                raise Unavailable(429)
        if conn.execute("SELECT 1 FROM live_guest_links WHERE ticket=? AND peer=? AND audience<>?",
                        (ticket, peer, uid)).fetchone():
            raise Unavailable()
        conn.execute(
            "INSERT INTO live_guest_links(ticket,audience,peer,offer,expires) VALUES(?,?,?,?,?) "
            "ON CONFLICT(ticket,audience) DO UPDATE SET peer=excluded.peer,offer=excluded.offer,"
            "answer='',expires=excluded.expires", (ticket, uid, peer, _sdp(data), now+18))
        return {"ok": True}
    if action == "disconnect":
        conn.execute("DELETE FROM live_guest_links WHERE ticket=? AND peer=? AND audience=?", (ticket, peer, uid))
        return {"ok": True}
    if action != "listen":
        raise Unavailable(400)
    row = conn.execute("SELECT answer FROM live_guest_links WHERE ticket=? AND peer=? AND audience=?",
                       (ticket, peer, uid)).fetchone()
    if not row:
        raise Unavailable()
    conn.execute("UPDATE live_guest_links SET expires=? WHERE ticket=? AND audience=? AND expires<?",
                 (now+18, ticket, uid, now+12))
    if data.get("connected") is True and row["answer"]:
        conn.execute("UPDATE live_guest_links SET answer='' WHERE ticket=? AND audience=?", (ticket, uid))
    return {"ok": True, "answer": row["answer"]}


def handle(handler, live, method, connect, immediate):
    if not 0 < live < 2**63:
        return handler._error("Ефір недоступний.", 404)
    if method == "POST":
        ctx = handler._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not data.get("action"):
            conn.close()
            return handler._error("Виберіть дію.", 400)
    else:
        conn, data = connect(handler.db_path), {}
        user = handler._require_user(conn)
        if user is None:
            conn.close()
            return
    try:
        with immediate(conn) if method == "POST" else nullcontext():
            result = _exchange(handler, conn, live, user, data)
    except Unavailable as error:
        return handler._error("Гостьове місце недоступне.", error.status)
    finally:
        conn.close()
    return handler._send_json(result)
