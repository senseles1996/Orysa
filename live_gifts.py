"""Short-lived, free reactions in internal Orysa live rooms.

These effects never enter a wallet, inventory, private chat or alert count.
Only a fixed symbol key is accepted. Names are resolved at read time.
"""
from datetime import datetime, timezone
from bisect import bisect_right
from pathlib import Path
import re
import os
import media_bucket
from threading import Lock
import time


# Orysa lifetime thresholds, indexed from level 1. Free reactions are separate.
LEVELS = (
    1, 5, 18, 34, 56, 100, 160, 250, 400, 650,
    1000, 1400, 2000, 2800, 3800, 5000, 6600, 8800, 11600, 15200,
    20000, 24000, 29000, 35000, 42000, 50000, 62000, 78000, 97000, 120000,
    150000, 180000, 220000, 265000, 320000, 400000, 480000, 580000, 700000, 840000,
    1000000, 1200000, 1450000, 1750000, 2100000, 2500000, 3000000, 3600000, 4250000, 5000000,
)


def gifter_level(spent):
    return bisect_right(LEVELS, spent)


SCHEMA = """
CREATE TABLE IF NOT EXISTS live_entrances(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 live_id INTEGER NOT NULL REFERENCES live_sessions(id) ON DELETE CASCADE,
 uid INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 at_ms INTEGER NOT NULL, level INTEGER NOT NULL, UNIQUE(live_id,uid));
CREATE INDEX IF NOT EXISTS live_entry_window ON live_entrances(live_id,at_ms);

CREATE INDEX IF NOT EXISTS live_paid_gifts ON coin_transactions(user_id,amount)
 WHERE reason='gift' AND amount<0;
CREATE VIEW IF NOT EXISTS live_gift_spend AS
 SELECT user_id uid, SUM(-amount) spent FROM coin_transactions
 WHERE reason='gift' AND amount<0 GROUP BY user_id;

CREATE TABLE IF NOT EXISTS live_honors(
 uid INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 gifts INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0,
 streak INTEGER NOT NULL DEFAULT 0, best INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS honors_wins ON live_honors(wins DESC,best DESC);
CREATE INDEX IF NOT EXISTS honors_gifts ON live_honors(gifts DESC);
CREATE TABLE IF NOT EXISTS live_results(
 live_id INTEGER NOT NULL REFERENCES live_sessions(id) ON DELETE CASCADE,
 started INTEGER NOT NULL, host INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 guest INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 a INTEGER NOT NULL DEFAULT 0,b INTEGER NOT NULL DEFAULT 0,
 settled INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(live_id,started));
CREATE INDEX IF NOT EXISTS pending_results ON live_results(settled,started);
CREATE TRIGGER IF NOT EXISTS honors_result AFTER UPDATE OF settled ON live_results
WHEN OLD.settled=0 AND NEW.settled=1 BEGIN
 INSERT OR IGNORE INTO live_honors(uid) VALUES (NEW.host),(NEW.guest);
 UPDATE live_honors SET wins=wins+1,streak=streak+1,best=max(best,streak+1)
 WHERE (uid=NEW.host AND NEW.a>NEW.b) OR (uid=NEW.guest AND NEW.b>NEW.a);
 UPDATE live_honors SET streak=0
 WHERE (uid=NEW.host AND NEW.a<=NEW.b) OR (uid=NEW.guest AND NEW.b<=NEW.a);
END;
CREATE TRIGGER IF NOT EXISTS honors_depart BEFORE DELETE ON live_guest_seats
WHEN OLD.state='video' BEGIN
 UPDATE live_results SET settled=CASE WHEN started+120000<=min(OLD.expires,unixepoch())*1000 THEN 1 ELSE -1 END
 WHERE live_id=OLD.live_id AND settled=0 AND guest=OLD.user_id;
END;
CREATE TABLE IF NOT EXISTS live_rubies(live_id INTEGER REFERENCES live_sessions(id) ON DELETE CASCADE,sender INTEGER REFERENCES users(id) ON DELETE CASCADE,at_ms INTEGER NOT NULL,PRIMARY KEY(live_id,sender));
CREATE TABLE IF NOT EXISTS live_rounds(
 live_id INTEGER PRIMARY KEY REFERENCES live_sessions(id) ON DELETE CASCADE,
 ticket TEXT NOT NULL REFERENCES live_guest_seats(ticket) ON DELETE CASCADE,
 started INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS live_scores(
 event INTEGER PRIMARY KEY REFERENCES live_gift_events(id) ON DELETE CASCADE,
 live_id INTEGER NOT NULL REFERENCES live_rounds(live_id) ON DELETE CASCADE, side INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS live_side ON live_scores(live_id,side);
CREATE TABLE IF NOT EXISTS live_gift_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    live_id INTEGER NOT NULL REFERENCES live_sessions(id) ON DELETE CASCADE,
    sender_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    nonce TEXT NOT NULL,
    sent_ms BIGINT NOT NULL,
    UNIQUE(live_id, sender_id, nonce)
);
CREATE INDEX IF NOT EXISTS live_chat_participant ON live_chat(live_id,user_id);
CREATE INDEX IF NOT EXISTS idx_live_gift_room ON live_gift_events(live_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_live_gift_sender ON live_gift_events(sender_id, sent_ms DESC);
CREATE INDEX IF NOT EXISTS idx_live_gift_expiry ON live_gift_events(sent_ms);
"""
FIREBIRD_KEY = "orysa-firebird-v2.mp4"
_film_lock = Lock()
_film_cache = (None, 0, {})


PRIVATE_STORIES = ("wolf", "lion", "whale", "panther", "dragon", "stag", "irbis", "orca")
FILMS = {"firebird": FIREBIRD_KEY, **{key: f"orysa-{key}.mp4" for key in PRIVATE_STORIES}}
PRIVATE_FILES = frozenset({"firebird-v2.mp4", *FILMS.values(), *(Path(f).with_suffix(".webm").name for f in FILMS.values())})
FILM_SLOTS = ",".join("?" for _ in FILMS)


def _film(kind="firebird"):
    if kind not in FILMS:
        return None
    # A test or private mounted directory takes precedence over object storage.
    directory = os.environ.get("ORYSA_PRIVATE_GIFTS")
    if directory:
        path = Path(directory).resolve() / FILMS[kind]
        if os.environ.get("ORYSA_GIFT_WEBM") == "1":
            path = path.with_suffix(".webm")
        return path if path.is_file() and not path.is_symlink() else None
    bucket = os.environ.get("ORYSA_S3_BUCKET")
    if not bucket:
        return None
    return _bucket_films(bucket).get(kind)


def _bucket_films(bucket):
    """Share one bounded, allowlisted catalog across room polls and video ranges."""
    global _film_cache
    with _film_lock:
        cached_bucket, expires, catalog = _film_cache
        if cached_bucket == bucket and time.monotonic() < expires:
            return catalog
        try:
            client = media_bucket.client()
            listing = client.list_objects_v2(Bucket=bucket, Prefix="orysa-", MaxKeys=1000)
            sizes = {entry["Key"]: entry["Size"] for entry in listing.get("Contents", [])}
            catalog = {
                kind: media_bucket.StoredVideo(bucket, key, sizes[key])
                for kind, key in FILMS.items()
                if 0 < sizes.get(key, 0) <= 25_000_000
            }
        except Exception:
            catalog = {}
        ttl = 300 if len(catalog) == len(FILMS) else 30
        _film_cache = (bucket, time.monotonic() + ttl, catalog)
        return catalog


def has_firebird():
    return _film() is not None


def stream_firebird(handler, live, connect):
    conn = connect(handler.db_path)
    try:
        user = handler.current_user(conn)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if not user or not _host(conn,live,user["id"],stamp):
            return _unavailable(handler)
    finally:
        conn.close()
    selection = handler.query.get("film", ["firebird"])
    if len(selection) != 1:
        return _unavailable(handler)
    target = _film(selection[0])
    if not target:
        return _unavailable(handler)
    mime = "video/webm" if isinstance(target,Path) and target.suffix==".webm" else "video/mp4"
    return handler._serve_range(target,mime,"private, no-store")


KINDS = ("bloom", "comet", "heart", "wave", *FILMS)
COOLDOWN = 4000
WINDOW = 15000
CINEMA_RECOVERY_WINDOW = 60000
KEEP = 3600000


def _clock():
    return time.time_ns() // 1_000_000


def _host(conn, live, uid, stamp):
    """Recheck the current audience, host and room before each delivery."""
    return conn.execute("""
        SELECT h.id FROM live_sessions l JOIN users h ON h.id = l.host_id
        JOIN users u ON u.id = ?
        WHERE l.id = ? AND l.ended_at IS NULL AND l.is_ai = 0 AND h.is_ai = 0
          AND NOT EXISTS (SELECT 1 FROM live_bans WHERE host_id=h.id AND user_id=u.id)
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


def _seat(conn, live):
    return conn.execute("""SELECT s.ticket,s.user_id,u.username,r.started FROM live_guest_seats s
        JOIN users u ON u.id=s.user_id LEFT JOIN live_rounds r ON r.ticket=s.ticket
        WHERE s.live_id=? AND s.state='video' AND s.expires>?""",(live,int(time.time()))).fetchone()


def _settle(conn):
    now=_clock()
    pending=conn.execute("SELECT live_id,started FROM live_results WHERE settled=0 AND started<=? ORDER BY started",(now-120000,)).fetchall()
    for row in pending:
        conn.execute("""UPDATE live_results SET settled=CASE WHEN EXISTS(
            SELECT 1 FROM live_guest_seats s JOIN live_rounds r ON r.ticket=s.ticket
            WHERE r.live_id=live_results.live_id AND r.started=live_results.started
            AND s.expires*1000>=r.started+120000) THEN 1 ELSE -1 END
            WHERE live_id=? AND started=? AND settled=0""",tuple(row))


def _hall(conn,uid,stamp):
    result={}
    for key,source in (("wins","live_honors"),("spent","live_gift_spend")):
        fields = "h.wins,h.best,h.streak" if key=="wins" else "h.spent"
        result[key]=[dict(r) for r in conn.execute(f"""
            SELECT u.display_name name,{fields},p.revision photo
            FROM {source} h JOIN users u ON u.id=h.uid LEFT JOIN profile_photos p ON p.user_id=u.id
            WHERE h.{key}>0 AND u.is_private=0 AND u.age_band='18+' AND u.is_ai=0
            AND (u.banned_until IS NULL OR u.banned_until<=?)
            AND NOT EXISTS (SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=u.id)
                OR (blocker_id=u.id AND blocked_id=?))
            ORDER BY h.{key} DESC,{"h.best DESC," if key=="wins" else ""}h.uid LIMIT 8""",(stamp,uid,uid))]
    for row in result["spent"]:
        # Public ranking shows only the badge, never another person's exact spend.
        row["level"] = gifter_level(row.pop("spent"))
    return result


def _board(conn,live,uid,host):
    seat = _seat(conn,live)
    if not seat:
        return None
    guest = seat["user_id"]
    if conn.execute("SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=?) OR (blocker_id=? AND blocked_id=?)",
                    (guest,uid,uid,guest)).fetchone():
        return None
    start = seat["started"]
    left = max(0,start+120000-_clock()) if start else 0
    scores, names = [0,0], [[],[]]
    if start:
        for r in conn.execute("""SELECT p.side,sum(CASE WHEN e.sent_ms>=? THEN 2 ELSE 1 END) n,
            CASE WHEN u.is_private=0 OR u.id=? THEN u.display_name ELSE '' END label,
            max(CASE WHEN u.is_private=0 AND u.is_ai=0 THEN pic.revision END) photo
            FROM live_scores p JOIN live_gift_events e ON p.event=e.id JOIN users u ON u.id=e.sender_id
            LEFT JOIN profile_photos pic ON pic.user_id=u.id
            WHERE p.live_id=? AND NOT EXISTS (SELECT 1 FROM blocks WHERE
            (blocker_id=u.id AND blocked_id=?) OR (blocker_id=? AND blocked_id=u.id))
            GROUP BY p.side,u.id ORDER BY n DESC,min(p.event)""",(start+100000,uid,live,uid,uid)):
            i=r["side"]
            if len(names[i])<3:
                names[i].append([r["label"],r["n"],r["photo"]])
        for r in conn.execute("SELECT side,count(*) n FROM live_scores WHERE live_id=? GROUP BY side",(live,)):
            scores[r["side"]]=r["n"]
        totals=conn.execute("SELECT a,b FROM live_results WHERE live_id=? AND started=?",(live,start)).fetchone()
        if totals:
            scores=list(totals)
    runs=[(conn.execute("SELECT streak FROM live_honors WHERE uid=?",(k,)).fetchone() or [0])[0] for k in (host,guest)]
    return dict(streaks=runs,host=uid==host, spectator=uid not in (host,guest), guest=seat["username"],
                round=start,left=left,scores=scores,names=names)


def read(handler, live, connect):
    cursor = handler.query.get("after", ["0"])
    since = handler.query.get("since_ms")
    if (len(cursor) != 1 or not re.fullmatch(r"[0-9]{1,18}", cursor[0])
            or (since is not None and (len(since) != 1 or not re.fullmatch(r"[1-9][0-9]{0,15}", since[0])))
            or live > 2**63 - 1):
        return _unavailable(handler)
    after = int(cursor[0])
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
        # The first successful poll supplies the room's time anchor, even if
        # there were no gifts yet. Keep that anchor while draining pages.
        # The hint can only extend the cinema window, never the access rules.
        server_ms = _clock()
        recent = server_ms - WINDOW
        earliest = recent
        if since is not None:
            earliest = min(recent, max(server_ms - CINEMA_RECOVERY_WINDOW, int(since[0])))
        joining = after == 0 and since is None
        order = "DESC" if joining else "ASC"
        # If a person has blocked either party the event vanishes. Don't
        # reveal a private sender's name to people who cannot see that profile.
        rows = conn.execute(f"""
            SELECT e.id, e.kind, e.sender_id,
                CASE WHEN u.is_private = 0 OR u.id = ? OR EXISTS (
                    SELECT 1 FROM follows WHERE follower_id = ? AND following_id = u.id)
                    THEN u.display_name ELSE '' END AS name
            FROM live_gift_events e JOIN users u ON u.id = e.sender_id
            WHERE e.live_id = ? AND e.id > ? AND e.sent_ms >= ?
              AND (e.sent_ms >= ? OR e.kind IN ({FILM_SLOTS}))
              AND u.age_band = '18+' AND u.is_ai = 0
              AND (u.banned_until IS NULL OR u.banned_until <= ?)
              AND (u.restricted_until IS NULL OR u.restricted_until <= ?)
              AND NOT EXISTS (SELECT 1 FROM blocks
                  WHERE (blocker_id IN (?, ?) AND blocked_id = u.id)
                     OR (blocker_id = u.id AND blocked_id IN (?, ?)))
            ORDER BY e.id {order} LIMIT 6""",
            (uid, uid, live, after, earliest, recent, *FILMS, stamp, stamp,
             uid, host["id"], uid, host["id"])).fetchall()
        if joining:
            rows.reverse()
        ruby = conn.execute("""SELECT max(at_ms) FROM live_rubies r WHERE live_id=? AND sender<>?
             AND at_ms>? AND NOT EXISTS (SELECT 1 FROM blocks WHERE (blocker_id=r.sender AND blocked_id=?)
             OR (blocker_id=? AND blocked_id=r.sender))""",(live,uid,_clock()-6000,uid,uid)).fetchone()[0]
        with conn:
            _settle(conn)
        hall=_hall(conn,uid,stamp) if handler.query.get("hall")==["1"] else None
        total = 0
        if hall is not None:
            total = (conn.execute("SELECT spent FROM live_gift_spend WHERE uid=?", (uid,)).fetchone() or [0])[0]
        entries = [dict(r) for r in conn.execute("""
            SELECT e.id,e.level,u.display_name name,p.revision photo
            FROM live_entrances e JOIN users u ON u.id=e.uid
            LEFT JOIN profile_photos p ON p.user_id=u.id
            WHERE e.live_id=? AND e.at_ms>? AND u.is_private=0 AND u.is_ai=0
              AND u.age_band='18+' AND (u.banned_until IS NULL OR u.banned_until<=?)
              AND NOT EXISTS (SELECT 1 FROM live_bans WHERE host_id=? AND user_id=e.uid)
              AND NOT EXISTS (SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=e.uid)
                OR (blocker_id=e.uid AND blocked_id=?))
            ORDER BY e.id DESC LIMIT 3""",(live,_clock()-8000,stamp,host["id"],uid,uid))]
        board = _board(conn,live,uid,host["id"])
        events = [{"id": row["id"], "kind": row["kind"], "name": row["name"],
                   "mine": row["sender_id"] == uid,
                   **_cinema_identity(conn, row["sender_id"], row["kind"], row["name"])} for row in rows]
    finally:
        conn.close()
    return handler._send_json({
        "viewer": user["username"], "events": events, "server_ms": server_ms,
        "firebird": has_firebird(), "films": [k for k in PRIVATE_STORIES if _film(k)],
        "entrances": entries, "battle": board, "ruby": ruby, "hall": hall,
        "total": total, "thresholds": LEVELS if hall is not None else None,
    })


def _cinema_identity(conn, uid, kind, name):
    if kind not in FILMS or not name:
        return {}
    spent = conn.execute("""SELECT COALESCE(SUM(-amount),0) FROM coin_transactions
        WHERE user_id=? AND reason='gift' AND amount<0""", (uid,)).fetchone()[0]
    return {"level": gifter_level(spent)}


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
    if kind in FILMS:
        last = conn.execute(f"SELECT max(sent_ms) FROM live_gift_events WHERE live_id=? AND kind IN ({FILM_SLOTS}) AND sent_ms>?", (live, *FILMS, now-30000)).fetchone()[0]
        if last is not None:
            wait = max(wait, last + 30000 - now)
    if wait > 0:
        return {"ok": False, "error": "Зачекай перед наступним подарунком.",
                "retryAfter": (wait + 999) // 1000}, 429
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
        if kind=="enter":
            with immediate(conn):
                stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
                host = _host(conn,live,user["id"],stamp)
                if not host:
                    return _unavailable(handler)
                if user["id"] != host["id"] and not user["is_private"]:
                    total = conn.execute("SELECT spent FROM live_gift_spend WHERE uid=?", (user["id"],)).fetchone()
                    if total:
                        now = _clock()
                        conn.execute("""INSERT INTO live_entrances(live_id,uid,at_ms,level)
                            VALUES (?,?,?,?) ON CONFLICT(live_id,uid) DO UPDATE SET
                            at_ms=excluded.at_ms,level=excluded.level,id=excluded.id
                            WHERE live_entrances.at_ms<=excluded.at_ms-60000""",
                            (live,user["id"],now,gifter_level(total[0])))
            return handler._send_json({"ok":True})
        if kind=="ruby":
            with immediate(conn):
                now=_clock()
                if not _host(conn,live,user["id"],datetime.now(timezone.utc).isoformat(timespec="seconds")):
                    return _unavailable(handler)
                conn.execute("""INSERT INTO live_rubies VALUES (?,?,?) ON CONFLICT(live_id,sender)
                    DO UPDATE SET at_ms=excluded.at_ms WHERE live_rubies.at_ms<=excluded.at_ms-1200""",(live,user["id"],now))
            return handler._send_json({"ok":True})
        if kind=="battle":
            with immediate(conn):
                seat=_seat(conn,live)
                host=_host(conn,live,user["id"],datetime.now(timezone.utc).isoformat(timespec="seconds"))
                now=_clock()
                if not host or host["id"]!=user["id"] or not seat or (seat["started"] and now<seat["started"]+120000):
                    return handler._send_json({"ok":False},409)
                _settle(conn)
                conn.execute("INSERT INTO live_results(live_id,started,host,guest) VALUES (?,?,?,?)",(live,now,user["id"],seat["user_id"]))
                conn.execute("DELETE FROM live_rounds WHERE live_id=?",(live,))
                conn.execute("INSERT INTO live_rounds VALUES (?,?,?)",(live,seat["ticket"],now))
            return handler._send_json({"ok":True})
        nonce = data.get("nonce")
        if (kind not in KINDS or (kind=="firebird" and not has_firebird()) or (kind in PRIVATE_STORIES and not _film(kind)) or not isinstance(nonce, str)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{12,60}", nonce) or live > 2**63 - 1):
            return handler._send_json({"ok": False, "error": "Невідомий подарунок."}, 400)
        with immediate(conn):
            result, status = _record(conn, live, user["id"], kind, nonce)
            if status in (200, 201) and kind in FILMS:
                result["name"] = user["display_name"]
                result.update(_cinema_identity(conn, user["id"], kind, result["name"]))
            if status==201 and type(data.get("side")) is int and data["side"] in (0,1):
                seat=_seat(conn,live)
                sent=conn.execute("SELECT sent_ms FROM live_gift_events WHERE id=?",(result["id"],)).fetchone()[0]
                if (seat and seat["started"] and seat["started"]==data.get("round")
                        and sent<seat["started"]+120000 and seat["user_id"]!=user["id"]
                        and _board(conn,live,user["id"],None)):
                    column=("a","b")[data["side"]]
                    points=2 if sent>=seat["started"]+100000 else 1
                    conn.execute(f"UPDATE live_results SET {column}={column}+? WHERE live_id=? AND started=? AND settled=0",(points,live,seat["started"]))
                    conn.execute("INSERT INTO live_scores VALUES (?,?,?)",(result["id"],live,data["side"]))
    finally:
        conn.close()
    headers = [("Retry-After", str(result["retryAfter"]))] if status == 429 else []
    return handler._send_json(result, status, headers)
