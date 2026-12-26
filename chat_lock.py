"""Short-lived access for a signed-in browser. No biometric data is stored here."""
import hashlib
import json
import secrets
import time

import webauthn

LIFETIME = 300
SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_unlocks (
    session_hash TEXT PRIMARY KEY REFERENCES sessions(token_hash) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_key_requests (
    session_hash TEXT NOT NULL REFERENCES sessions(token_hash) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose TEXT NOT NULL CHECK(purpose IN ('unlock','enroll')),
    challenge_hash TEXT NOT NULL,
    expires INTEGER NOT NULL,
    PRIMARY KEY(session_hash,purpose)
);
"""


def remaining(conn, uid, session):
    if not session:
        return 0
    row = conn.execute("SELECT expires FROM chat_unlocks WHERE session_hash=? AND user_id=?",
                       (session, uid)).fetchone()
    return max(0, row[0] - int(time.time())) if row else 0


def close(conn, session):
    conn.execute("DELETE FROM chat_unlocks WHERE session_hash=?", (session,))
    conn.execute("DELETE FROM chat_key_requests WHERE session_hash=? AND purpose='unlock'", (session,))


def hidden(conn, uid, kind, target):
    if kind == "group":
        return bool(conn.execute("SELECT 1 FROM hidden_groups WHERE user_id=? AND chat_id=?",
                                 (uid, target)).fetchone())
    return bool(conn.execute("SELECT 1 FROM dm_inbox WHERE user_id=? AND peer_id=? AND hidden=1",
                             (uid, target)).fetchone())


def challenge(handler, conn, uid, session, purpose):
    value = secrets.token_bytes(32)
    now = int(time.time())
    with conn:
        conn.execute("DELETE FROM chat_key_requests WHERE expires<=?", (now,))
        conn.execute("INSERT OR REPLACE INTO chat_key_requests VALUES (?,?,?,?,?)",
                     (session, uid, purpose, hashlib.sha256(value).hexdigest(), now + 120))
    return handler._b64url(value)


def consume(handler, conn, uid, session, purpose, value):
    try:
        digest = hashlib.sha256(handler._b64url_decode(value)).hexdigest()
    except (ValueError, TypeError):
        return False
    return conn.execute("""DELETE FROM chat_key_requests WHERE session_hash=? AND user_id=?
                           AND purpose=? AND challenge_hash=? AND expires>?""",
                        (session, uid, purpose, digest, int(time.time()))).rowcount == 1


def verify_key(handler, conn, uid, session, payload, now_iso):
    # Run inside a write transaction. A challenge is usable exactly once,
    # even if two tabs submit at the same time or verification fails.
    try:
        client = handler._b64url_decode(payload.get("client_data"))
        obj = json.loads(client.decode("utf8"))
        if not isinstance(obj, dict) or not isinstance(obj.get("challenge"), str):
            return False
        if not consume(handler, conn, uid, session, "unlock", obj["challenge"]):
            return False
        origins = {"https://" + handler.headers.get("Host", "").strip().lower()}
        if handler._rp_id() in ("localhost", "127.0.0.1"):
            origins = handler._allowed_origins()
        if not webauthn.check_client_data(client, "webauthn.get", obj["challenge"], origins):
            return False
        auth = handler._b64url_decode(payload.get("auth_data"))
        signature = handler._b64url_decode(payload.get("signature"))
        parsed = webauthn.parse_auth_data(auth)
        if (not parsed["user_present"] or not parsed["user_verified"] or
                parsed["rp_id_hash"] != hashlib.sha256(handler._rp_id().encode()).digest()):
            return False
        key = conn.execute("SELECT * FROM passkeys WHERE user_id=? AND credential_id=?",
                           (uid, str(payload.get("id") or ""))).fetchone()
        count = parsed["sign_count"]
        if not key or (count and count <= key["sign_count"]):
            return False
        if not webauthn.ecdsa_verify(int(key["public_key_x"], 16), int(key["public_key_y"], 16),
                                     auth + hashlib.sha256(client).digest(), signature):
            return False
        conn.execute("UPDATE passkeys SET sign_count=max(sign_count,?),last_used_at=? WHERE id=?",
                     (count, now_iso, key["id"]))
        return True
    except (KeyError, ValueError, TypeError, IndexError, OverflowError, RecursionError):
        return False
