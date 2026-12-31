"""Private inbox and gallery choices. All mutations are scoped to the signed-in user."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS dm_inbox (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    peer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hidden INTEGER NOT NULL DEFAULT 0 CHECK(hidden IN (0,1)),
    cleared_through INTEGER NOT NULL DEFAULT 0 CHECK(cleared_through>=0),
    CHECK(user_id<>peer_id),
    PRIMARY KEY(user_id, peer_id)
);
CREATE TABLE IF NOT EXISTS dm_preferences (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    peer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    choice TEXT NOT NULL CHECK(choice IN ('pin','mute')),
    CHECK(user_id<>peer_id),
    PRIMARY KEY(user_id, peer_id, choice)
);
CREATE TABLE IF NOT EXISTS hidden_groups (
    user_id INTEGER NOT NULL,
    chat_id INTEGER NOT NULL,
    PRIMARY KEY(user_id, chat_id),
    FOREIGN KEY(chat_id,user_id) REFERENCES chat_group_members(chat_id,user_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS hidden_media (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_id INTEGER NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    PRIMARY KEY(user_id, message_id)
);
CREATE INDEX IF NOT EXISTS idx_hidden_media_message ON hidden_media(message_id);
"""

# For the selected pair. These expressions never contain request strings.
MEDIA_KIND = """CASE
    WHEN attach_name IS NOT NULL AND attach_kind='image' THEN 'photos'
    WHEN attach_name IS NOT NULL AND attach_kind='circle' THEN 'video'
    WHEN attach_name IS NOT NULL AND attach_kind='file' THEN 'files'
    WHEN voice_name IS NOT NULL AND COALESCE(attach_kind,'')!='music' THEN 'voice'
    END"""
PAIR = "((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))"
VISIBLE = "NOT EXISTS (SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=messages.id)"
# Game cards stay in the conversation with real read receipts. Exclude only
# their indexed message IDs from badges and alerts, including older invites.
NOT_GAME = """NOT EXISTS (SELECT 1 FROM pearl_duels WHERE message_id={mid})
          AND NOT EXISTS (SELECT 1 FROM chat_four WHERE message_id={mid})
          AND NOT EXISTS (SELECT 1 FROM chat_boards WHERE message_id={mid})"""
VISIBLE_ALERT = f"""(n.kind!='message' OR ({NOT_GAME.format(mid='n.message_id')} AND NOT EXISTS (
    SELECT 1 FROM dm_inbox d WHERE d.user_id=n.user_id AND d.peer_id=n.actor_id
      AND (d.hidden=1 OR n.message_id<=d.cleared_through))))"""


def state(conn, uid, pid):
    row = conn.execute("SELECT hidden,cleared_through FROM dm_inbox WHERE user_id=? AND peer_id=?",
                       (uid, pid)).fetchone()
    return (bool(row[0]), row[1]) if row else (False, 0)


def removed(conn, uid, mid):
    return conn.execute("SELECT 1 FROM dm_hides WHERE user_id=? AND message_id=?",
                        (uid, mid)).fetchone() is not None


def remove_for_me(conn, uid, pid, mid):
    """Called in the mutation transaction after checking pair and current access.

    Keep the other person's text, saved copy, unread state and media intact.
    Local receipt keys still prevent retries from recreating a sent message.
    """
    conn.execute("INSERT INTO dm_hides(user_id,message_id) VALUES (?,?)", (uid, mid))
    for table in ("message_saves", "hidden_media", "dm_live_listeners"):
        conn.execute(f"DELETE FROM {table} WHERE user_id=? AND message_id=?", (uid, mid))
    conn.execute("DELETE FROM notifications WHERE user_id=? AND kind='message' AND message_id=?",
                 (uid, mid))
    scopes = [f"{key}:{pid}" for key in ("dm", "voice", "attach", "circle", "duel", "music", "four", "board", "together")]
    conn.execute("""UPDATE message_requests SET fingerprint=NULL
        WHERE sender_id=? AND scheduled=0 AND message_id=? AND scope IN (?,?,?,?,?,?,?,?,?)""",
        (uid, mid, *scopes))


def media(conn, uid, pid, kind, before):
    floor = state(conn, uid, pid)[1]
    rows = conn.execute(f"""
        SELECT m.id, m.sender_id, m.created_at, m.attach_label, m.attach_size, m.voice_seconds,
               {MEDIA_KIND} AS category
        FROM messages m LEFT JOIN hidden_media h ON h.message_id=m.id AND h.user_id=?
        WHERE m.id>? AND m.id<? AND {PAIR}
          AND NOT EXISTS (SELECT 1 FROM dm_hides d WHERE d.user_id=? AND d.message_id=m.id)
          AND (m.attach_name IS NOT NULL OR m.voice_name IS NOT NULL)
          AND (CASE WHEN ?='hidden' THEN h.message_id IS NOT NULL AND ({MEDIA_KIND}) IS NOT NULL
                    ELSE h.message_id IS NULL AND ({MEDIA_KIND})=? END)
        ORDER BY m.id DESC LIMIT 25""",
        (uid, floor, before, uid, pid, pid, uid, uid, kind, kind)).fetchall()
    items = [{"id": r["id"], "kind": r["category"], "mine": r["sender_id"] == uid,
              "created_at": r["created_at"], "name": r["attach_label"] or "",
              "bytes": r["attach_size"] or 0, "seconds": r["voice_seconds"] or 0} for r in rows[:24]]
    return {"items": items, "next": items[-1]["id"] if len(rows) > 24 else None}


def set_media(conn, uid, pid, mid, hidden):
    floor = state(conn, uid, pid)[1]
    if mid <= floor or not conn.execute(
            f"SELECT 1 FROM messages WHERE id=? AND {PAIR} AND {VISIBLE} AND ({MEDIA_KIND}) IS NOT NULL",
            (mid, uid, pid, pid, uid, uid)).fetchone():
        return False
    conn.execute("INSERT OR IGNORE INTO hidden_media(user_id,message_id) VALUES (?,?)" if hidden
                 else "DELETE FROM hidden_media WHERE user_id=? AND message_id=?", (uid, mid))
    return True


def latest(conn, uid, pid):
    return conn.execute(f"SELECT max(id) FROM messages WHERE {PAIR} AND {VISIBLE}",
                        (uid, pid, pid, uid, uid)).fetchone()[0] or 0


def organize(conn, uid, target, kind, action, through):
    """Called with BEGIN IMMEDIATE. A newer message invalidates deletion consent."""
    if kind == "group":
        if not conn.execute("SELECT 1 FROM chat_group_members WHERE user_id=? AND chat_id=?",
                            (uid, target)).fetchone():
            return 404
        conn.execute("INSERT OR IGNORE INTO hidden_groups(user_id,chat_id) VALUES (?,?)" if action == "hide"
                     else "DELETE FROM hidden_groups WHERE user_id=? AND chat_id=?", (uid, target))
        return 200
    floor = state(conn, uid, target)[1]
    last = latest(conn, uid, target)
    if action == "delete" and through == floor:
        return 200  # A lost acknowledgement must not delete a new message.
    if last <= floor:
        return 404
    if action in ("pin", "unpin", "mute", "unmute"):
        choice = action.removeprefix("un")
        sql = ("INSERT OR IGNORE INTO dm_preferences(user_id,peer_id,choice) VALUES (?,?,?)"
               if action == choice else
               "DELETE FROM dm_preferences WHERE user_id=? AND peer_id=? AND choice=?")
        conn.execute(sql, (uid, target, choice))
        return 200
    if action != "delete":
        conn.execute("""INSERT INTO dm_inbox(user_id,peer_id,hidden) VALUES (?,?,?)
            ON CONFLICT(user_id,peer_id) DO UPDATE SET hidden=excluded.hidden""",
            (uid, target, int(action == "hide")))
        return 200
    if through != last:
        return 409
    conn.execute("""INSERT INTO dm_inbox(user_id,peer_id,hidden,cleared_through) VALUES (?,?,0,?)
        ON CONFLICT(user_id,peer_id) DO UPDATE SET hidden=0,cleared_through=excluded.cleared_through""",
        (uid, target, last))
    for table in ("message_saves", "hidden_media"):
        conn.execute(f"DELETE FROM {table} WHERE user_id=? AND message_id IN ("
                     f"SELECT id FROM messages WHERE id<=? AND {PAIR})",
                     (uid, last, uid, target, target, uid))
    conn.execute("DELETE FROM dm_preferences WHERE user_id=? AND peer_id=?", (uid, target))
    conn.execute("DELETE FROM inbox_favorites WHERE user_id=? AND peer_id=?", (uid, target))
    conn.execute("DELETE FROM notifications WHERE user_id=? AND actor_id=? AND kind='message' AND message_id<=?",
                 (uid, target, last))
    # Keep the idempotency keys but never replay the old content or scheduled IDs.
    scopes = [f"{key}:{target}" for key in ("dm","voice","attach","circle","duel","music","four","board","together")]
    conn.execute("""UPDATE message_requests SET fingerprint=NULL
        WHERE sender_id=? AND scheduled=0 AND message_id<=? AND scope IN (?,?,?,?,?,?,?,?,?)""",
        (uid, last, *scopes))
    return 200
