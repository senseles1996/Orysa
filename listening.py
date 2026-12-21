"""Shared playback clock for one private conversation. Audio stays in private messages."""
import json
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit


_slots = threading.BoundedSemaphore(2)
MAX_BYTES = 10 * 1024 * 1024
MAX_SECONDS = 600
PAUSE_TTL = 15 * 60 * 1000


def prepare(payload, extension):
    """Keep MP3/AAC quality, discard artwork and tags, measure the actual output."""
    if extension not in ("mp3", "m4a", "wav"):
        raise ValueError
    if not _slots.acquire(blocking=False):
        raise TimeoutError
    try:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / ("input." + extension)
            source.write_bytes(payload)
            output = "m4a" if extension == "m4a" else "mp3"
            target = Path(tmp) / ("song." + output)
            codec = ["-c:a", "libmp3lame", "-b:a", "192k", "-ac", "2"] if extension == "wav" else ["-c:a", "copy"]
            subprocess.run([
                "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                "-f", "mov" if extension == "m4a" else extension, "-threads", "1",
                "-i", str(source), "-map", "0:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
                "-t", "602", "-fs", str(MAX_BYTES + 65536), *codec, str(target)
            ], timeout=18, check=True, stderr=subprocess.DEVNULL)
            if not 0 < target.stat().st_size <= MAX_BYTES:
                raise ValueError
            metadata = subprocess.check_output([
                "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_entries",
                "stream=codec_name:format=duration", "-of", "json", str(target)
            ], timeout=4, stderr=subprocess.DEVNULL)
            info = json.loads(metadata)
            seconds = float(info["format"]["duration"])
            if not .5 <= seconds <= MAX_SECONDS + .1 or info["streams"][0]["codec_name"] not in ("aac", "mp3"):
                raise ValueError
            return target.read_bytes(), output, round(seconds * 1000)
    except (subprocess.CalledProcessError, IndexError, KeyError) as exc:
        raise ValueError from exc
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TimeoutError from exc
    finally:
        _slots.release()


def clock():
    return time.time_ns() // 1_000_000


def snapshot(conn, pair, now):
    row = conn.execute("""SELECT l.*, m.attach_label FROM dm_listening l
        JOIN messages m ON m.id=l.message_id WHERE low_id=? AND high_id=?""", pair).fetchone()
    if not row or now >= row["expires_ms"]:
        return None
    elapsed = max(0, now - row["updated_ms"]) if row["playing"] else 0
    return {"id": row["message_id"], "title": row["attach_label"], "session": row["session"],
            "version": row["version"], "playing": bool(row["playing"]),
            "position": row["position_ms"] + elapsed, "duration": row["duration_ms"]}


def change(conn, pair, data):
    """Caller holds the write transaction. Stale controls cannot affect a new song."""
    now = clock()
    current = snapshot(conn, pair, now)
    action = data.get("action")
    if action == "start":
        mid = data.get("id")
        if type(mid) is not int or not 0 < mid < 2**63:
            raise ValueError
        track = conn.execute("""SELECT voice_seconds FROM messages
            WHERE id=? AND attach_kind='music' AND voice_name IS NOT NULL
            AND ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))""",
            (mid, *pair, *reversed(pair))).fetchone()
        if not track:
            raise ValueError
        session = secrets.token_hex(12)
        duration = track["voice_seconds"] * 1000
        playing, position = True, 0
    else:
        if not current or data.get("version") != current["version"]:
            raise LookupError
        if action == "stop":
            conn.execute("DELETE FROM dm_listening WHERE low_id=? AND high_id=?", pair)
            return None
        if action not in ("pause", "play", "seek"):
            raise ValueError
        session, duration = current["session"], current["duration"]
        playing = current["playing"] if action == "seek" else action == "play"
        position = data.get("position") if action == "seek" else current["position"]
        if type(position) is not int or not 0 <= position < duration:
            raise ValueError
        mid = current["id"]
    expires = now + (duration - position if playing else PAUSE_TTL)
    conn.execute("DELETE FROM dm_listening WHERE expires_ms<=?", (now,))
    conn.execute("""INSERT OR REPLACE INTO dm_listening
        (low_id,high_id,message_id,session,version,position_ms,duration_ms,playing,updated_ms,expires_ms)
        VALUES(?,?,?,?,?,?,?,?,?,?)""",
        (*pair, mid, session, secrets.token_hex(12), position, duration, playing, now, expires))
    return snapshot(conn, pair, now)


def read_cue(conn, pair, viewer, now):
    """A temporary, two-person visual cue. It never represents Apple playback."""
    row = conn.execute("""SELECT * FROM dm_apple_cues
        WHERE low_id=? AND high_id=? AND expires_ms>?""", (*pair, now)).fetchone()
    if not row:
        return None
    return {"id": row["message_id"], "session": row["session"], "host": row["host_id"] == viewer,
            "remaining": row["expires_ms"] - now,
            "until": None if row["starts_ms"] is None else row["starts_ms"] - now}


def change_cue(conn, pair, viewer, data):
    """A write transaction serializes joins. The same participant can't start both sides."""
    now = clock()
    current = read_cue(conn, pair, viewer, now)
    mid = data.get("id")
    if type(mid) is not int or not 0 < mid < 2**63:
        raise ValueError
    if data.get("action") == "apple-cancel":
        if not current or current["session"] != data.get("session") or current["id"] != mid:
            raise LookupError
        conn.execute("DELETE FROM dm_apple_cues WHERE low_id=? AND high_id=?", pair)
        return None
    row = conn.execute("""SELECT body FROM messages WHERE id=? AND
        ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))""",
        (mid, *pair, *reversed(pair))).fetchone()
    if not row:
        raise ValueError
    url = row["body"].strip()
    if len(url) > 1600 or not re.fullmatch(
            r"https://music\.apple\.com/[a-z]{2}/(?:(?:album|song)/(?:[^/\s?#]+/)?[0-9]{1,20}"
            r"|playlist/(?:[^/\s?#]+/)?pl\.[\w.-]{3,128})/?(?:[?#]\S*)?", url, re.I | re.ASCII):
        raise ValueError
    track = parse_qs(urlsplit(url).query, keep_blank_values=True).get("i")
    if track and not re.fullmatch("[0-9]{1,20}", track[0]):
        raise ValueError
    if url != data.get("url"):
        raise LookupError
    if data.get("session") and (not current or current["session"] != data["session"]):
        raise LookupError
    if current and current["id"] == mid and (current["until"] is None or current["until"] > 0):
        if current["until"] is None and not current["host"]:
            start = now + 5000
            conn.execute("""UPDATE dm_apple_cues SET starts_ms=?, expires_ms=?
                            WHERE low_id=? AND high_id=?""", (start, start + 15000, *pair))
    else:
        conn.execute("DELETE FROM dm_apple_cues WHERE expires_ms<=?", (now,))
        conn.execute("""INSERT OR REPLACE INTO dm_apple_cues
                     (low_id, high_id, message_id, host_id, session, starts_ms, expires_ms)
                     VALUES(?,?,?,?,?,NULL,?)""", (*pair, mid, viewer, secrets.token_hex(12), now + 90000))
    return read_cue(conn, pair, viewer, now)
