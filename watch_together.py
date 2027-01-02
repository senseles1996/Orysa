"""Two-person media sessions with a shared clock or live station presence.

The caller checks DM permissions and the chat lock, serializes writes with
BEGIN IMMEDIATE, and notifies the pair after committing. No URL is fetched.
"""
from datetime import datetime, timezone
import re
import secrets
import time
from urllib.parse import parse_qs, quote, unquote, urlsplit

import radio_library
from studio_films import FILMS


SCHEMA = """
CREATE TABLE IF NOT EXISTS dm_together (
    low_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    high_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_id INTEGER NOT NULL UNIQUE REFERENCES messages(id) ON DELETE CASCADE,
    host_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('youtube', 'radio')),
    media TEXT NOT NULL,
    start_ms INTEGER NOT NULL,
    session TEXT NOT NULL,
    version INTEGER NOT NULL,
    low_joined INTEGER NOT NULL,
    high_joined INTEGER NOT NULL,
    playing INTEGER NOT NULL,
    position_ms BIGINT NOT NULL,
    updated_ms BIGINT NOT NULL,
    expires_ms BIGINT NOT NULL,
    PRIMARY KEY(low_id, high_id),
    CHECK(low_id < high_id AND host_id IN (low_id, high_id)),
    CHECK(playing=0 OR (low_joined=1 AND high_joined=1))
);
CREATE INDEX IF NOT EXISTS idx_together_expiry ON dm_together(expires_ms);
CREATE TABLE IF NOT EXISTS dm_clip_cursor (
    message_id INTEGER NOT NULL PRIMARY KEY REFERENCES dm_together(message_id) ON DELETE CASCADE,
    clip TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dm_live_listeners (
    message_id INTEGER NOT NULL REFERENCES dm_together(message_id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    listener TEXT NOT NULL,
    expires_ms BIGINT NOT NULL,
    PRIMARY KEY(message_id, user_id, listener)
);
CREATE INDEX IF NOT EXISTS idx_live_listener_expiry ON dm_live_listeners(expires_ms);
CREATE TABLE IF NOT EXISTS dm_live_tuning (
    message_id INTEGER NOT NULL PRIMARY KEY REFERENCES dm_together(message_id) ON DELETE CASCADE,
    station TEXT NOT NULL,
    version INTEGER NOT NULL
);
"""
SCORES = ("dusk", "bloom", "tide")
LISTENING_MS = 25_000
MAX_LISTENERS_PER_USER = 4
WAIT_MS = 15 * 60_000
PLAY_MS = 4 * 3600_000
MAX_MS = 24 * 3600_000
VIDEO_COUNTDOWN_MS = 2000


def clock():
    return time.time_ns() // 1_000_000


def parse_link(url):
    """Validate a direct video URL offline. Never resolve or fetch the host here."""
    if (not isinstance(url, str) or len(url) > 2048 or not url.isascii()
            or re.search(r"[\x00-\x20\x7f?#@\\]", url)):
        raise ValueError
    parts = urlsplit(url)
    host = parts.hostname
    if (parts.scheme != "https" or not host or len(host) > 253
            or parts.netloc.lower() not in (host, host + ":443")):
        raise ValueError
    labels = host.split(".")
    # Requiring a DNS suffix also excludes decimal, octal and hex IP forms.
    if (len(labels) < 2 or not re.fullmatch(r"[a-z]{2,63}", labels[-1])
            or labels[-1] in {"localhost", "local", "localdomain", "lan", "intranet", "private",
                              "home", "internal", "corp", "test", "example", "invalid", "onion", "arpa", "alt"}
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s) for s in labels)):
        raise ValueError
    # Decode each segment separately to forbid encoded separators and traversal
    # while allowing spaces and UTF-8 letters in filenames.
    segments = [unquote(s, errors="strict") for s in parts.path.split("/")[1:]]
    if (not parts.path.lower().endswith((".mp4", ".webm", ".mov"))
            or any(s in {".", ".."} or not re.fullmatch(r"[\w.~ -]+", s) for s in segments)):
        raise ValueError
    return "https://" + host + "/" + quote("/".join(segments))


# A public link is a reference, not a server-side resolver. Never fetch these
# URLs on the server, and never accept credentials or bearer-style query keys.
_PRIVATE_LINK_KEY = re.compile(
    r"(?:token|signature|credential|password|passwd|secret|authorization|session|private|api.?key|access.?key|^sig$|^auth$|^key$|^policy$|^expires$|^x-amz-|^x-goog-)", re.I)


def parse_watch_link(url):
    """Accept public HTTPS page/media URLs; preserve public query parameters."""
    try:
        return parse_link(url)
    except ValueError:
        pass
    if (not isinstance(url, str) or len(url) > 2048 or not url.isascii()
            or re.search(r"[\x00-\x20\x7f\\]", url)
            or re.search(r"%(?![0-9a-fA-F]{2})", url)):
        raise ValueError
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise ValueError
    # Reuse the strict public DNS/port allowlist from the old direct parser.
    origin = parse_link("https://" + parts.netloc + "/video.mp4").removesuffix("/video.mp4")
    path = parts.path or "/"
    for segment in path.split("/"):
        decoded = unquote(segment, errors="strict")
        if decoded in (".", "..") or re.search(r"[\x00-\x1f\x7f/\\?#]", decoded):
            raise ValueError
    for value in (parts.query, parts.fragment):
        if re.search(r"[\x00-\x1f\x7f\\]", unquote(value, errors="strict")):
            raise ValueError
    if any(_PRIVATE_LINK_KEY.search(key) for key in
           list(parse_qs(parts.query, keep_blank_values=True, max_num_fields=80)) +
           list(parse_qs(parts.fragment, keep_blank_values=True, max_num_fields=80))):
        raise ValueError
    return origin + path + ("?" + parts.query if parts.query else "") + ("#" + parts.fragment if parts.fragment else "")


def parse_youtube(url):
    """Recognize one YouTube video, discard tracking, playlist and other options."""
    if not isinstance(url, str) or len(url) > 2048 or re.search(r"[\s\\\x00-\x1f\x7f]", url):
        raise ValueError
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if parts.scheme != "https" or not host.isascii():
        raise ValueError
    path = parts.path.removesuffix("/")
    query = parse_qs(parts.query, keep_blank_values=True, max_num_fields=80)
    if host in ("youtu.be", "www.youtu.be"):
        video = path.removeprefix("/")
    elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com",
                  "youtube-nocookie.com", "www.youtube-nocookie.com"):
        if path == "/watch":
            video, = query.pop("v", [])
        else:
            found = re.fullmatch(r"/(?:shorts|live|embed)/([A-Za-z0-9_-]{11})", path)
            if not found:
                raise ValueError
            video = found[1]
    else:
        raise ValueError
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video) or "v" in query:
        raise ValueError
    offsets = query.get("t", []) + query.get("start", [])
    if parts.fragment.startswith("t="):
        offsets.append(parts.fragment[2:])
    if not offsets:
        return video, 0
    value, = offsets
    if re.fullmatch("[0-9]{1,5}", value):
        seconds = int(value)
    else:
        match = re.fullmatch(r"(?:([0-9]{1,2})h)?(?:([0-9]{1,4})m)?(?:([0-9]{1,5})s)?", value)
        if not value or not match:
            raise ValueError
        hours, minutes, rest = map(int, match.groups("0"))
        seconds = hours * 3600 + minutes * 60 + rest
    if seconds * 1000 >= MAX_MS:
        raise ValueError
    return video, seconds * 1000


def _title(conn, station):
    if station in SCORES:
        return "Радіо Orysa · " + station.title()
    live = radio_library.lookup(conn, station)
    return live["name"] + " · Прямий ефір" if live else None


STUDIO_FILMS = frozenset(FILMS)
CLIP_INVITE = "🎬 Подивімося відео в Orysa разом"
LINK_INVITE = "🎬 Подивімося відео за посиланням разом"


def _state(conn, uid, pid, floor, now):
    row = conn.execute("""
        SELECT t.*, m.body, r.station AS tuned, r.version AS tuned_at_version,
        CASE WHEN t.kind='radio' THEN EXISTS (
            SELECT 1 FROM dm_live_listeners l WHERE l.message_id=t.message_id
            AND l.user_id=? AND l.expires_ms>?) END AS peer_listening
        FROM dm_together t JOIN messages m ON m.id=t.message_id
        LEFT JOIN dm_live_tuning r ON r.message_id=t.message_id
        WHERE t.low_id=? AND t.high_id=? AND t.message_id>? AND t.expires_ms>?
          AND NOT EXISTS (SELECT 1 FROM dm_hides h WHERE h.message_id=t.message_id AND h.user_id=?)
          AND ((m.sender_id=t.low_id AND m.recipient_id=t.high_id)
            OR (m.sender_id=t.high_id AND m.recipient_id=t.low_id))
          AND NOT EXISTS (SELECT 1 FROM dm_inbox d WHERE d.user_id=? AND d.peer_id=?
                          AND d.cleared_through>=t.message_id)
        """, (pid, now, *sorted((uid, pid)), floor, now, uid, pid, uid)).fetchone()
    if not row:
        return None
    video = row["kind"] == "youtube"
    # The existing schema has one video slot. A tagged reference cannot
    # collide with an 11-character YouTube ID. Never expose it as an embed.
    clip = video and row["media"].startswith("clip:")
    link = video and row["media"].startswith("link:")
    if link:
        if row["body"] != LINK_INVITE or row["start_ms"] != 0:
            return None
        try:
            src = parse_watch_link(row["media"][5:])
        except ValueError:
            return None
    elif clip:
        if row["body"] != CLIP_INVITE:
            return None
    elif video:
        try:
            if parse_youtube(row["body"].strip()) != (row["media"], row["start_ms"]):
                return None
        except ValueError:
            return None
    else:
        title = _title(conn, row["media"])
        if not title or row["body"] != title:
            return None
    joined, peer = row["low_joined"], row["high_joined"]
    if uid > pid:
        joined, peer = peer, joined
    elapsed = max(0, now - row["updated_ms"]) if row["playing"] else 0
    state = dict(id=row["message_id"], kind=row["kind"], video=row["media"] if video else None,
                 station=None if video else row["media"], host=row["host_id"] == uid,
                 joined=bool(joined), peerJoined=bool(peer), session=row["session"], version=row["version"],
                 playing=bool(row["playing"]), position=row["position_ms"] + elapsed,
                 startsAt=row["updated_ms"] if row["playing"] and row["updated_ms"] > now else None,
                 now=now, expires=row["expires_ms"])
    if link:
        state.update(kind="link", video=None, src=src)
    elif clip:
        cursor = conn.execute("SELECT clip FROM dm_clip_cursor WHERE message_id=?", (row["message_id"],)).fetchone()
        state.update(kind="clip", video=None, clip=cursor["clip"] if cursor else row["media"][5:])
    if not video and row["media"] not in SCORES:
        # Keep the invitation and its receipt immutable. Only the current
        # selection changes. Withdrawing either station retires the session.
        if row["tuned"] is not None:
            if row["tuned"] != row["media"] and not radio_library.lookup(conn, row["tuned"]):
                return None
            state["station"] = row["tuned"]
        state["tuneVersion"] = row["tuned_at_version"] or 1
        state["peerListening"] = bool(peer and row["peer_listening"])
    return state


def snapshot(conn, uid, pid, floor):
    return _state(conn, uid, pid, floor, clock())


def close_pair(conn, uid, pid):
    conn.execute("DELETE FROM dm_together WHERE low_id=? AND high_id=?", sorted((uid, pid)))


def _invite(conn, uid, pid, floor, data, now, current):
    key = data.get("client_id", data.get("client_message_id"))
    if not isinstance(key, str) or not re.fullmatch("[A-Za-z0-9_-]{1,96}", key):
        raise ValueError
    kind = data.get("kind")
    mid = data.get("id")
    if kind == "youtube":
        media, start = parse_youtube(data.get("url"))
        body = "https://youtu.be/" + media + (f"?t={start // 1000}" if start else "")
        if mid is not None:
            if type(mid) is not int or not 0 < mid < 2**63:
                raise ValueError
            row = conn.execute("""SELECT body FROM messages WHERE id=? AND id>?
                AND ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))
                AND voice_name IS NULL AND attach_name IS NULL AND world_share=0
                AND NOT EXISTS (SELECT 1 FROM dm_hides h WHERE h.message_id=messages.id AND h.user_id=?)
                AND NOT EXISTS (SELECT 1 FROM dm_inbox WHERE user_id=? AND peer_id=?
                                AND cleared_through>=?)""", (mid, floor, uid, pid, pid, uid, uid, pid, uid, mid)).fetchone()
            if not row or row["body"].strip() != data["url"]:
                raise LookupError
    elif kind == "link" and mid is None:
        media, start, body = "link:" + parse_watch_link(data.get("url")), 0, LINK_INVITE
    elif kind == "clip" and mid is None:
        clip = data.get("clip")
        if not isinstance(clip, str) or (clip not in STUDIO_FILMS and
                                        not re.fullmatch(r"post:[1-9][0-9]{0,17}", clip)):
            raise ValueError
        media, start, body = "clip:" + clip, 0, CLIP_INVITE
    elif kind == "radio" and mid is None:
        if data.keys() - {"action", "kind", "station", "client_id", "client_message_id", "csrf_token"}:
            raise ValueError
        media, start = data.get("station"), 0
        body = _title(conn, media)
        if not body:
            raise ValueError
    else:
        raise ValueError
    # A receipt keeps a random room identifier, never a copy of the URL.
    # Retrying after deletion, expiry or replacement must not recreate a room.
    scope = f"together:{pid}"
    receipt = conn.execute("""SELECT r.message_id, r.fingerprint, t.start_ms, t.media FROM message_requests r
        LEFT JOIN dm_together t ON t.message_id=r.message_id
        WHERE r.sender_id=? AND r.scope=? AND r.client_id=?""", (uid, scope, key)).fetchone()
    if receipt:
        if (not current or current["session"] != receipt["fingerprint"] or
                current["id"] != receipt["message_id"] or current["kind"] != kind or receipt["start_ms"] != start or
                receipt["media"] != media or mid not in (None, current["id"])):
            raise LookupError
        return current
    if current:
        raise LookupError
    created = mid is None
    if created:
        stamp = datetime.fromtimestamp(now / 1000, timezone.utc).isoformat(timespec="seconds")
        mid = conn.execute("""INSERT INTO messages(sender_id,recipient_id,body,created_at)
                             VALUES(?,?,?,?) RETURNING id""", (uid, pid, body, stamp)).fetchone()[0]
    session = secrets.token_hex(12)
    conn.execute("DELETE FROM dm_together WHERE expires_ms<=?", (now,))
    close_pair(conn, uid, pid)
    conn.execute("""INSERT INTO dm_together
        (low_id,high_id,message_id,host_id,kind,media,start_ms,session,version,low_joined,
         high_joined,playing,position_ms,updated_ms,expires_ms) VALUES(?,?,?,?,?,?,?,?,1,?,?,0,?,?,?)""",
        (*sorted((uid, pid)), mid, uid, "youtube" if kind in ("clip", "link") else kind, media, start, session,
         int(uid < pid), int(uid > pid),
         start, now, now + WAIT_MS))
    conn.execute("""INSERT INTO message_requests(sender_id,scope,client_id,message_id,fingerprint)
                    VALUES(?,?,?,?,?)""", (uid, scope, key, mid, session))
    state = _state(conn, uid, pid, floor, now)
    if not state:
        raise LookupError
    state["created"] = created
    return state


def _tune(conn, uid, pid, floor, state, data, now):
    station = data.get("station")
    if "tuneVersion" not in state or not radio_library.lookup(conn, station):
        raise ValueError
    if not state["joined"]:
        raise LookupError
    if station == state["station"]:
        return state
    conn.execute("""UPDATE dm_together SET expires_ms=?, version=version+1 WHERE message_id=?""",
                 (now + WAIT_MS, state["id"]))
    conn.execute("""INSERT INTO dm_live_tuning(message_id, station, version) VALUES(?,?,?)
        ON CONFLICT(message_id) DO UPDATE SET station=excluded.station, version=excluded.version""",
        (state["id"], station, state["version"] + 1))
    conn.execute("DELETE FROM dm_live_listeners WHERE message_id=?", (state["id"],))
    return _state(conn, uid, pid, floor, now)


def _listening(conn, uid, state, data, now):
    """Track only live tabs. A disconnect expires without a final stop request."""
    active, token = data.get("active"), data.get("listener")
    if ("tuneVersion" not in state or type(active) is not bool or
            not isinstance(data.get("station", "midnight"), str) or
            not isinstance(token, str) or not re.fullmatch("[0-9a-fA-F]{32}", token)):
        raise ValueError
    # A peer joining can race a heartbeat. Never admit one from before the
    # latest station change, even after tuning back to the original station.
    # Older clients sent no station and could only play Midnight Radio.
    if (not state["joined"] or data.get("station", "midnight") != state["station"] or
            not state["tuneVersion"] <= data["version"] <= state["version"]):
        raise LookupError
    member = (state["id"], uid)
    token = token.lower()
    conn.execute("DELETE FROM dm_live_listeners WHERE expires_ms<=?", (now,))
    if not active:
        conn.execute("DELETE FROM dm_live_listeners WHERE message_id=? AND user_id=? AND listener=?",
                     (*member, token))
        return state
    tabs = conn.execute("SELECT listener FROM dm_live_listeners WHERE message_id=? AND user_id=?", member).fetchall()
    if len(tabs) >= MAX_LISTENERS_PER_USER and all(row["listener"] != token for row in tabs):
        raise LookupError
    conn.execute("""INSERT INTO dm_live_listeners(message_id,user_id,listener,expires_ms)
        VALUES(?,?,?,?) ON CONFLICT(message_id,user_id,listener) DO UPDATE SET expires_ms=excluded.expires_ms""",
        (*member, token, now + LISTENING_MS))
    # A live stream has no shared playback clock. Renew the invitation while
    # listening, then let it expire normally after 15 minutes of inactivity.
    state["expires"] = now + WAIT_MS
    conn.execute("UPDATE dm_together SET expires_ms=? WHERE message_id=?", (state["expires"], state["id"]))
    return state


def change(conn, uid, pid, floor, data):
    """Require the latest session and version for all shared controls."""
    if uid == pid or not isinstance(data, dict):
        raise ValueError
    action = data.get("action")
    now = clock()
    state = _state(conn, uid, pid, floor, now)
    if action == "invite":
        return _invite(conn, uid, pid, floor, data, now, state)
    if (action not in ("join", "leave", "end", "play", "pause", "seek", "listening", "tune") or
            type(data.get("id")) is not int or type(data.get("version")) is not int or
            not isinstance(data.get("session"), str)):
        raise ValueError
    if not state or any(data[key] != state[key] for key in ("session", "id")):
        raise LookupError
    if "tuneVersion" in state:
        # The client sends a catalog ID only. No stream URL or metadata may
        # override the approved source, including on a presence update.
        allowed = {"action", "id", "session", "version", "csrf_token"}
        if action == "tune":
            allowed.add("station")
        elif action == "listening":
            allowed.update(("station", "listener", "active"))
        if data.keys() - allowed:
            raise ValueError
    if action == "listening":
        return _listening(conn, uid, state, data, now)
    if data["version"] != state["version"]:
        raise LookupError
    if action == "tune":
        return _tune(conn, uid, pid, floor, state, data, now)
    joined, peer, playing = state["joined"], state["peerJoined"], state["playing"]
    position = state["position"]
    if action == "end" or (action == "leave" and not peer):
        close_pair(conn, uid, pid)
        return None
    if action in ("join", "leave"):
        if joined == (action == "join"):
            return state
        joined = action == "join"
        playing = False
        if not joined and "tuneVersion" in state:
            conn.execute("DELETE FROM dm_live_listeners WHERE message_id=? AND user_id=?", (state["id"], uid))
    else:
        if "tuneVersion" in state:
            raise ValueError
        if not (joined and peer):
            raise LookupError
        if action == "seek" or "position" in data:
            position = data.get("position")
            if type(position) is not int or not 0 <= position < MAX_MS:
                raise ValueError
        if action != "seek":
            playing = action == "play"
    low, high = (joined, peer) if uid < pid else (peer, joined)
    # The shared button schedules a single server deadline. A native player
    # gesture is already playing, so it reports its position immediately.
    # While the deadline is in the future _state holds the position still.
    anchor = now
    if action == "play" and state["kind"] in ("youtube", "clip", "link") and data.get("countdown") is True:
        anchor += VIDEO_COUNTDOWN_MS
    elif action == "seek" and state["startsAt"] is not None:
        anchor = state["startsAt"]
    conn.execute("""UPDATE dm_together SET low_joined=?, high_joined=?, playing=?,
        position_ms=?, updated_ms=?, expires_ms=?, version=version+1 WHERE low_id=? AND high_id=?""",
        (int(low), int(high), int(playing), position, anchor, now + (PLAY_MS if playing else WAIT_MS),
         *sorted((uid, pid))))
    return _state(conn, uid, pid, floor, now)
