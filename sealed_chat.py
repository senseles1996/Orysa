"""Opaque transport for the device-bound private text mode. No private keys or previews."""
from base64 import b64decode, b64encode
from html import escape
import secrets


class InvalidEnvelope(ValueError):
    pass


def binary(text, smallest, largest):
    if not isinstance(text, str) or len(text) > 4 * ((largest + 2) // 3):
        raise InvalidEnvelope
    try:
        data = b64decode(text, validate=True)
    except ValueError:
        raise InvalidEnvelope from None
    if not smallest <= len(data) <= largest or b64encode(data).decode() != text:
        raise InvalidEnvelope
    return data


def room(conn, uid, peer):
    return conn.execute("SELECT * FROM sealed_rooms WHERE first_id=? AND second_id=?",
                        tuple(sorted((uid, peer)))).fetchone()


def view(conn, uid, peer, before):
    state = {"viewer": uid, "peer": peer, "room": None, "messages": []}
    pair = room(conn, uid, peer)
    if pair is None:
        return state
    state["room"] = dict(pair)
    if pair["first_key"] and pair["second_key"]:
        rows = conn.execute("""SELECT id,sender_id,nonce,packet,created_at FROM sealed_packets
                               WHERE room=? AND id<? ORDER BY id DESC LIMIT 51""",
                            (pair["id"], before)).fetchall()
        state["messages"] = [dict(row) for row in reversed(rows[:50])]
        state["more"] = len(rows) > 50
        cursor = conn.execute("SELECT seen FROM sealed_reads WHERE room=? AND user_id=?",
                              (pair["id"], uid)).fetchone()
        state["seen"] = cursor["seen"] if cursor else 0
    return state


def apply(conn, uid, peer, data, now):
    pair = room(conn, uid, peer)
    action = data.get("action")
    if (pair["id"] if pair else None) != data.get("room"):
        return None
    first, second = sorted((uid, peer))
    if action == "join":
        public = data.get("public")
        if binary(public, 65, 65)[0] != 4:
            raise InvalidEnvelope
        if pair is None:
            token = secrets.token_hex(16)
            conn.execute("""INSERT INTO sealed_rooms(id,first_id,second_id,first_key,second_key,updated_at)
                            VALUES(?,?,?,?,?,?)""",
                         (token, first, second, public if uid == first else None, public if uid == second else None, now))
        else:
            column = "first_key" if uid == first else "second_key"
            if pair[column] or public in (pair["first_key"], pair["second_key"]):
                return None
            conn.execute(f"UPDATE sealed_rooms SET {column}=?,updated_at=? WHERE id=?", (public, now, pair["id"]))
    elif pair and action == "close":
        conn.execute("DELETE FROM sealed_rooms WHERE id=?", (pair["id"],))
    elif pair and action == "read":
        # Only the device that rendered the incoming packet advances its own
        # badge. Fetching ciphertext or scrolling through history has no effect.
        through = data.get("through")
        if (type(through) is not int or not 0 < through < 2**63 or not conn.execute(
                "SELECT 1 FROM sealed_packets WHERE id=? AND room=? AND sender_id=?",
                (through, pair["id"], peer)).fetchone()):
            raise InvalidEnvelope
        conn.execute("""INSERT INTO sealed_reads(room,user_id,seen) VALUES(?,?,?)
                        ON CONFLICT(room,user_id) DO UPDATE SET seen=max(seen,excluded.seen)""",
                     (pair["id"], uid, through))
    elif pair and action == "send" and pair["first_key"] and pair["second_key"]:
        nonce, packet = data.get("nonce"), data.get("packet")
        binary(nonce, 12, 12)
        binary(packet, 17, 8016)
        old = conn.execute("SELECT packet FROM sealed_packets WHERE room=? AND sender_id=? AND nonce=?",
                           (pair["id"], uid, nonce)).fetchone()
        if old:
            return True if old["packet"] == packet else None
        conn.execute("""INSERT INTO sealed_packets(room,sender_id,nonce,packet,created_at) VALUES(?,?,?,?,?)""",
                     (pair["id"], uid, nonce, packet, now))
        conn.execute("UPDATE sealed_rooms SET updated_at=? WHERE id=?", (now, pair["id"]))
    else:
        raise InvalidEnvelope
    return True


def markup(viewer, peer, version, uk, theme, unlocked_for=0):
    """Load just the secret-chat client. Ordinary draft, translation and analytics code stays off this page."""
    title = "Секретний чат" if uk else "Secret chat"
    back = "Усі чати" if uk else "All chats"
    gate = ""
    destination = "/messages"
    if unlocked_for:
        back = "Приховані чати" if uk else "Hidden chats"
        destination = "/messages?hidden=1"
        gate = (f'<meta name="orysa-chat-until" content="{int(unlocked_for)}">'
                f'<link rel="stylesheet" href="/static/chat-lock.css?v={version}">'
                f'<script src="/static/chat-lock.js?v={version}" defer></script>')
    script = "Для чату потрібен JavaScript." if uk else "Enable JavaScript to chat."
    return f"""<!doctype html><html lang="{'uk' if uk else 'en'}" data-theme="{escape(theme)}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,interactive-widget=resizes-content">
<meta name="robots" content="noindex,nofollow"><meta name="csrf-token" content="{escape(viewer['csrf_token'])}">
<title>{title} · Orysa</title><link rel="stylesheet" href="/static/sealed.css?v={version}">
<script src="/static/sealed.js?v={version}" defer></script>{gate}</head>
<body><main data-viewer="{viewer['id']}" data-peer="{peer['id']}">
<header><a href="{destination}" aria-label="{back}">←</a><div><strong>{escape(peer['display_name'])}</strong>
<small>{title} · @{escape(peer['username'])}</small></div><button type="button" id="finish" hidden></button></header>
<section id="content" aria-live="polite"><noscript>{script}</noscript></section>
<div id="hint" role="status"></div>
<form id="send" hidden autocomplete="off"><textarea maxlength="2000" rows="1" required spellcheck="false"
  autocorrect="off" autocomplete="off" autocapitalize="off" translate="no" dir="auto"></textarea>
<button type="submit">↑</button></form>
</main></body></html>"""
