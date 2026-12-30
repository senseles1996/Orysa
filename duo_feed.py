"""Shared Watch for an existing, mutually joined direct-message clip."""
import re
import threading
import time

import watch_together as rooms


def playlist(handler, conn, viewer, peer, state):
    # Deterministic order for both sides. Ordinary recommendations stay private.
    ids = []
    if state["clip"].startswith("post:"):
        ids.append(int(state["clip"][5:]))
    rows = conn.execute("""SELECT id FROM posts WHERE media_kind='video'
        AND status='published' AND held=0 AND audience='public' AND group_id IS NULL
        AND repost_of_id IS NULL ORDER BY id DESC LIMIT 32""")
    for row in rows.fetchall():
        clip = "post:" + str(row["id"])
        if (row["id"] not in ids and handler._public_clip_author(conn, clip, viewer)
                and handler._watch_clip(conn, viewer["id"], peer["id"], {"kind":"clip","clip":clip})):
            ids.append(row["id"])
        if len(ids) >= 12:
            break
    return sorted(ids, reverse=True)


def swipe(handler, conn, user, peer, state, floor, data):
    clip = data.get("clip")
    if type(data.get("version")) is not int or data["version"] != state["version"]:
        raise LookupError
    if not isinstance(clip, str) or clip == state["clip"]:
        raise ValueError
    if clip not in rooms.STUDIO_FILMS and not handler._public_clip_author(conn, clip, user):
        raise LookupError
    uid, pid = user["id"], peer["id"]
    if not handler._watch_clip(conn, uid, pid, {"kind":"clip","clip":clip}):
        raise LookupError
    conn.execute("""INSERT INTO dm_clip_cursor(message_id,clip) VALUES(?,?)
        ON CONFLICT(message_id) DO UPDATE SET clip=excluded.clip""",(state["id"],clip))
    return rooms.change(conn,uid,pid,floor,dict(data,action="play",position=0,countdown=False))


# SDP only. Never store audio, video or network descriptions in messages.
# The initial release uses one app process, like the existing realtime wakeups.
_lock = threading.Lock()


def signal(server, state, uid, pid, data=None):
    now = time.monotonic()
    key = state["session"]
    with _lock:
        if not hasattr(server, "duo_signals"):
            server.duo_signals = {}
        sessions = server.duo_signals
        for name in list(sessions):
            if sessions[name]["until"] <= now:
                del sessions[name]
        call = sessions.get(key)
        if data is not None:
            op, token = data.get("op"), data.get("token")
            if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{24}", token):
                raise ValueError
            if op == "offer":
                if call and call["token"] != token:
                    raise LookupError
                if not call and len(sessions) >= 256:
                    raise LookupError
                call = {"token":token,"owner":uid,"until":now+35}
            elif not call or call["token"] != token:
                raise LookupError
            if op == "stop":
                sessions.pop(key, None)
                return None
            if op == "ping":
                if uid not in call:
                    raise LookupError
                call[uid]["at"] = now
            else:
                if op not in ("offer","answer") or (op=="answer" and call["owner"]!=pid):
                    raise ValueError
                sdp = data.get("sdp")
                if not isinstance(sdp,str) or not sdp.startswith("v=0") or len(sdp)>32000:
                    raise ValueError
                if uid in call:
                    raise LookupError
                call[uid] = {"sdp":sdp,"at":now}
                sessions[key] = call
            if uid in call and pid in call:
                call["until"] = min(call[uid]["at"],call[pid]["at"])+35
        if not call:
            return None
        return {"token":call["token"],"type":"offer" if call["owner"]==pid else "answer",
                "sdp":call[pid]["sdp"] if pid in call else None}
