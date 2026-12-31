"""Private radio choices and a separate, explicitly approved station catalog.

The caller authenticates the owner, checks CSRF and serializes mutations. Only
the moderation route may review or publish stations. No URL is fetched here.
"""
import json
import os
import re
import secrets
import time
import unicodedata
from urllib.parse import urlsplit

import radio_stations


MAX_MIXES = 12
MAX_SUGGESTIONS = 8
MAX_APPROVED = 16
MAX_PRIVATE = 24
MAX_URL = 192  # Each approved source adds one path to the media-src header.
_THEMES = (
    ("#b492ff", "#58dbc9"), ("#ff89ae", "#ffcf74"),
    ("#679cff", "#79e8f0"), ("#58cfab", "#eeec80"),
)

# Unique slots enforce the per-account limits even for concurrent inserts.
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS radio_private (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    id TEXT NOT NULL,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND {MAX_PRIVATE}),
    PRIMARY KEY(user_id, id),
    UNIQUE(user_id, slot),
    UNIQUE(user_id, url)
);
CREATE TABLE IF NOT EXISTS radio_bookmarks (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    station_uuid TEXT NOT NULL,
    name TEXT NOT NULL,
    added_ns BIGINT NOT NULL,
    PRIMARY KEY(user_id, station_uuid)
);
CREATE TABLE IF NOT EXISTS radio_favorites (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    station TEXT NOT NULL,
    added_ns BIGINT NOT NULL,
    PRIMARY KEY(user_id, station)
);
CREATE TABLE IF NOT EXISTS radio_mixes (
    id TEXT NOT NULL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND {MAX_MIXES}),
    name TEXT NOT NULL,
    stations TEXT NOT NULL,
    updated_ns BIGINT NOT NULL,
    UNIQUE(user_id, slot)
);
CREATE TABLE IF NOT EXISTS radio_suggestions (
    id TEXT NOT NULL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slot INTEGER NOT NULL CHECK(slot BETWEEN 1 AND {MAX_SUGGESTIONS}),
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    submitted_ns BIGINT NOT NULL,
    UNIQUE(user_id, slot),
    UNIQUE(user_id, url)
);
CREATE INDEX IF NOT EXISTS idx_radio_review ON radio_suggestions(submitted_ns, id);
CREATE TABLE IF NOT EXISTS radio_approved (
    id TEXT NOT NULL PRIMARY KEY,
    slot INTEGER NOT NULL UNIQUE CHECK(slot BETWEEN 1 AND {MAX_APPROVED}),
    name TEXT NOT NULL,
    name_key TEXT NOT NULL UNIQUE,
    url TEXT NOT NULL UNIQUE CHECK(length(url) BETWEEN 1 AND {MAX_URL}),
    moderator_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    approved_ns BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_radio_favorites_station ON radio_favorites(station);
"""


def _suggestions(rows):
    return [dict(id=row[0], name=row[1], url=row[2]) for row in rows]


def pending(conn):
    return _suggestions(conn.execute(
        "SELECT id,name,url FROM radio_suggestions ORDER BY submitted_ns,id LIMIT 100"))


def dismiss(conn, suggestion_id):
    """Close a reviewed submission. Publishing a stream is a separate decision."""
    if not conn.execute("DELETE FROM radio_suggestions WHERE id=? RETURNING id",
                        (_id(suggestion_id),)).fetchone():
        raise LookupError


def _name_key(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def _check_publication(name, url, catalog):
    """Only canonical, reviewed text can enter the player and the CSP header."""
    if _name(name) != name or _url(url) != url or "<" in name or ">" in name:
        raise ValueError
    host = urlsplit(url).hostname
    own_domains = {"orysa.app", "orysa-production.up.railway.app",
                   os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip().lower().rstrip("."),
                   urlsplit(os.getenv("ORYSA_BASE_URL", "")).hostname}
    if any(domain and (host == domain or host.endswith("." + domain)) for domain in own_domains):
        raise ValueError
    key = _name_key(name)
    for station in catalog.values():
        if (key == _name_key(station["name"])
                or url.rstrip("/") == station["stream"].rstrip("/")
                or url.rstrip("/") == station.get("site", "").rstrip("/")):
            raise ValueError
    return key


def approved(conn):
    """Revalidate the bounded catalog, including collisions with new built-ins."""
    result = {}
    rows = conn.execute("""SELECT id,slot,name,name_key,url FROM radio_approved
                           ORDER BY approved_ns,id LIMIT ?""", (MAX_APPROVED,))
    for station_id, slot, name, key, url in rows:
        if (not isinstance(station_id, str) or not re.fullmatch("custom_[0-9a-f]{24}", station_id)
                or station_id in radio_stations.STATIONS or type(slot) is not int or not 1 <= slot <= MAX_APPROVED):
            continue
        try:
            if _check_publication(name, url, radio_stations.STATIONS | result) != key:
                continue
        except ValueError:
            continue
        color, accent = _THEMES[(slot - 1) % len(_THEMES)]
        result[station_id] = dict(name=name, stream=url, color=color, accent=accent,
                                  genre="Від спільноти", community=True)
    return result


def private_catalog(conn, uid):
    result = {}
    for station_id, name, url, slot in conn.execute(
            "SELECT id,name,url,slot FROM radio_private WHERE user_id=? ORDER BY slot", (uid,)):
        try:
            if (not re.fullmatch(r"personal_[a-f0-9]{32}", station_id)
                    or _url(url) != url or not 1 <= slot <= MAX_PRIVATE):
                continue
            _check_publication(name, url, {})
        except (ValueError, TypeError):
            continue
        color, accent = _THEMES[(slot - 1) % len(_THEMES)]
        result[station_id] = dict(name=name, stream=url, color=color, accent=accent,
                                  genre="Особисте радіо", community=True, personal=True)
    return result


def catalog_for(conn, uid):
    return radio_stations.STATIONS | approved(conn) | private_catalog(conn, uid)


def add_directory(conn, uid, uuid, candidate):
    """Persist only an eligible directory result held in the server's metadata cache."""
    if not isinstance(uuid, str) or not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", uuid):
        raise ValueError
    if not candidate:
        raise ValueError
    station_id = "personal_" + uuid.replace("-", "")
    current = private_catalog(conn, uid)
    if station_id in current:
        change(conn, uid, {"action":"favorite", "station":station_id, "value":True})
        return station_id
    name, url = _name(candidate["name"][:36]), _url(candidate["url"])
    for key, station in catalog_for(conn, uid).items():
        if station["stream"].rstrip("/") == url.rstrip("/"):
            change(conn, uid, {"action":"favorite", "station":key, "value":True})
            return key
    _check_publication(name, url, {})
    slot = _slot(conn.execute("SELECT slot FROM radio_private WHERE user_id=?", (uid,)), MAX_PRIVATE)
    conn.execute("INSERT INTO radio_private(user_id,id,name,url,slot) VALUES(?,?,?,?,?)",
                 (uid, station_id, name, url, slot))
    conn.execute("INSERT INTO radio_favorites(user_id,station,added_ns) VALUES(?,?,?)",
                 (uid, station_id, time.time_ns()))
    conn.execute("DELETE FROM radio_bookmarks WHERE user_id=? AND station_uuid=?", (uid, uuid))
    return station_id


def lookup(conn, station_id):
    if not isinstance(station_id, str):
        return None
    if station_id in radio_stations.STATIONS:
        return dict(radio_stations.STATIONS[station_id])
    if re.fullmatch("custom_[0-9a-f]{24}", station_id):
        return approved(conn).get(station_id)
    return None


def approve(conn, suggestion_id, moderator_id):
    """Publish under a new random ID. The submitted URL is never client-overridable."""
    if type(moderator_id) is not int or not 0 < moderator_id < 2**63:
        raise ValueError
    row = conn.execute("SELECT name,url FROM radio_suggestions WHERE id=?", (_id(suggestion_id),)).fetchone()
    if not row:
        raise LookupError
    name, url = row
    key = _check_publication(name, url, radio_stations.STATIONS | approved(conn))
    slot = _slot(conn.execute("SELECT slot FROM radio_approved"), MAX_APPROVED)
    station_id = "custom_" + secrets.token_hex(12)
    if not conn.execute("""INSERT INTO radio_approved(id,slot,name,name_key,url,moderator_id,approved_ns)
        VALUES(?,?,?,?,?,?,?) ON CONFLICT DO NOTHING RETURNING id""",
        (station_id, slot, name, key, url, moderator_id, time.time_ns())).fetchone():
        raise ValueError
    dismiss(conn, suggestion_id)
    return station_id


def withdraw_approved(conn, station_id):
    if not conn.execute("DELETE FROM radio_approved WHERE id=? RETURNING id",
                        (_id(station_id),)).fetchone():
        raise LookupError
    conn.execute("DELETE FROM radio_favorites WHERE station=?", (station_id,))


def read(conn, uid):
    # Retiring a station must immediately remove it from all playable lists.
    catalog = catalog_for(conn, uid)
    favorites = [row[0] for row in conn.execute(
        "SELECT station FROM radio_favorites WHERE user_id=? ORDER BY added_ns DESC,station",
        (uid,)) if row[0] in catalog]
    mixes = [{"id": row[0], "name": row[1],
              "stations": [s for s in json.loads(row[2]) if s in catalog]}
             for row in conn.execute(
                 "SELECT id,name,stations FROM radio_mixes WHERE user_id=? ORDER BY updated_ns DESC,id",
                 (uid,))]
    suggestions = _suggestions(conn.execute(
        "SELECT id,name,url FROM radio_suggestions WHERE user_id=? ORDER BY submitted_ns DESC,id",
        (uid,)))
    bookmarks = [{"id": row[0], "name": row[1]} for row in conn.execute(
        "SELECT station_uuid,name FROM radio_bookmarks WHERE user_id=? ORDER BY added_ns DESC,station_uuid",
        (uid,))]
    result = {"favorites": favorites, "mixes": mixes, "suggestions": suggestions}
    if bookmarks:
        result["bookmarks"] = bookmarks
    return result


def _name(value):
    if not isinstance(value, str):
        raise ValueError
    value = unicodedata.normalize("NFC", value.strip())
    if not 1 <= len(value) <= 36 or not value.isprintable():
        raise ValueError
    return value


def _id(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 64 or not value.isprintable():
        raise ValueError
    return value


def _slot(rows, limit):
    used = {row[0] for row in rows}
    for slot in range(1, limit + 1):
        if slot not in used:
            return slot
    raise ValueError


def _url(value):
    """Offline syntax check only. Public DNS, content and rights require review."""
    if (not isinstance(value, str) or len(value) > MAX_URL or not value.isascii()
            or re.search(r"[\x00-\x20\x7f?#@\\]", value)):
        raise ValueError
    parts = urlsplit(value)
    host = parts.hostname
    if (parts.scheme != "https" or not host or len(host) > 253
            or parts.netloc.lower() not in (host, host + ":443")):
        raise ValueError
    labels = host.split(".")
    # A DNS suffix also excludes integer, dotted and hexadecimal IP forms.
    if (len(labels) < 2 or not re.fullmatch(r"[a-z]{2,63}", labels[-1])
            or labels[-1] in {"localhost", "local", "localdomain", "lan", "intranet", "private",
                              "home", "internal", "corp", "test", "example", "invalid", "onion", "arpa", "alt"}
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s) for s in labels)):
        raise ValueError
    path = parts.path
    if (not re.fullmatch(r"(?:/[a-zA-Z0-9._~-]+)+/?", path)
            or any(s in {".", ".."} for s in path.split("/"))
            or path.lower().endswith((".html", ".htm", ".json", ".xml", ".pls", ".m3u"))):
        raise ValueError
    return "https://" + host + path


def _save(conn, uid, data):
    name = _name(data.get("name"))
    items = data.get("stations")
    catalog = catalog_for(conn, uid)
    if (not isinstance(items, list) or not 1 <= len(items) <= len(catalog)
            or any(not isinstance(s, str) or s not in catalog for s in items)
            or len(set(items)) != len(items)):
        raise ValueError
    values = (name, json.dumps(items, separators=(",", ":")), time.time_ns())
    if "id" in data:
        if not conn.execute("""UPDATE radio_mixes SET name=?,stations=?,updated_ns=?
            WHERE user_id=? AND id=? RETURNING id""", (*values, uid, _id(data["id"]))).fetchone():
            raise LookupError
        return
    slot = _slot(conn.execute("SELECT slot FROM radio_mixes WHERE user_id=?", (uid,)), MAX_MIXES)
    if not conn.execute("""INSERT INTO radio_mixes(id,user_id,slot,name,stations,updated_ns)
        VALUES(?,?,?,?,?,?) ON CONFLICT DO NOTHING RETURNING id""",
        (secrets.token_hex(12), uid, slot, *values)).fetchone():
        raise ValueError


def change(conn, uid, data):
    if not isinstance(data, dict):
        raise ValueError
    action = data.get("action")
    if action == "bookmark":
        # Directory links are private metadata. They cannot become player sources.
        station = _id(data.get("station")).lower()
        if not re.fullmatch(r"[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}", station) or type(data.get("value")) is not bool:
            raise ValueError
        if data["value"]:
            name = data.get("name")
            if not isinstance(name, str) or not name.strip() or len(name) > 80 or not name.isprintable():
                raise ValueError
            conn.execute("""INSERT INTO radio_bookmarks(user_id,station_uuid,name,added_ns)
                SELECT ?,?,?,? WHERE (SELECT COUNT(*) FROM radio_bookmarks WHERE user_id=?) < 200
                ON CONFLICT(user_id,station_uuid) DO NOTHING""", (uid, station, name.strip(), time.time_ns(), uid))
            if not conn.execute("SELECT 1 FROM radio_bookmarks WHERE user_id=? AND station_uuid=?", (uid, station)).fetchone():
                raise ValueError
        else:
            conn.execute("DELETE FROM radio_bookmarks WHERE user_id=? AND station_uuid=?", (uid, station))
    elif action == "favorite":
        station = data.get("station")
        if type(data.get("value")) is not bool or not isinstance(station, str) or station not in catalog_for(conn, uid):
            raise ValueError
        if data["value"]:
            conn.execute("""INSERT INTO radio_favorites(user_id,station,added_ns)
                VALUES(?,?,?) ON CONFLICT(user_id,station) DO NOTHING""", (uid, station, time.time_ns()))
        else:
            conn.execute("DELETE FROM radio_favorites WHERE user_id=? AND station=?", (uid, station))
            if station.startswith("personal_"):
                conn.execute("DELETE FROM radio_private WHERE user_id=? AND id=?", (uid, station))
    elif action == "save":
        _save(conn, uid, data)
    elif action in ("delete", "withdraw"):
        table = "radio_mixes" if action == "delete" else "radio_suggestions"
        if not conn.execute(f"DELETE FROM {table} WHERE user_id=? AND id=? RETURNING id",
                            (uid, _id(data.get("id")))).fetchone():
            raise LookupError
    elif action == "suggest":
        name, url = _name(data.get("name")), _url(data.get("url"))
        slot = _slot(conn.execute("SELECT slot FROM radio_suggestions WHERE user_id=?", (uid,)), MAX_SUGGESTIONS)
        if not conn.execute("""INSERT INTO radio_suggestions(id,user_id,slot,name,url,submitted_ns)
            VALUES(?,?,?,?,?,?) ON CONFLICT DO NOTHING RETURNING id""",
            (secrets.token_hex(12), uid, slot, name, url, time.time_ns())).fetchone():
            raise ValueError
    else:
        raise ValueError
    return read(conn, uid)
