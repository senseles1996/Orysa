"""Private group topics, read positions and opt-in local command bots."""
from html import escape
import re
import secrets
import hashlib


# Correlated counts use the (chat_id, topic_id, id) index. Keep the general
# stream separate so a visit to one topic cannot consume another topic's badge.
GROUP_UNREAD = """
    (SELECT count(*) FROM chat_group_messages g WHERE g.chat_id=me.chat_id
      AND g.topic_id=0 AND g.id>me.last_read_message_id
      AND (g.sender_id<>me.user_id OR g.bot_label IS NOT NULL))
    + coalesce((SELECT sum((SELECT count(*) FROM chat_group_messages g
                      WHERE g.chat_id=me.chat_id AND g.topic_id=t.id AND g.id>coalesce(r.seen,0)
                        AND (g.sender_id<>me.user_id OR g.bot_label IS NOT NULL)))
                FROM chat_topics t LEFT JOIN topic_reads r ON r.topic_id=t.id AND r.user_id=me.user_id
                WHERE t.chat_id=me.chat_id),0)
"""

# Same contact rules as SocialHandler._dm_partner. The caller supplies the
# peer alias u and the current account via :uid.
CONTACT = """
    NOT EXISTS(SELECT 1 FROM blocks b WHERE
       (b.blocker_id=:uid AND b.blocked_id=u.id) OR (b.blocker_id=u.id AND b.blocked_id=:uid))
    AND EXISTS (SELECT 1 FROM users self WHERE self.id=:uid AND (
       (u.age_band='18+')=(self.age_band='18+') OR
       ('13-15' NOT IN (u.age_band,self.age_band) AND
        EXISTS(SELECT 1 FROM follows WHERE follower_id=:uid AND following_id=u.id) AND
        EXISTS(SELECT 1 FROM follows WHERE follower_id=u.id AND following_id=:uid))))
"""

# The private read position is never returned to the other participant.
SECRET_UNREAD = """
    (SELECT count(*) FROM sealed_packets p
      WHERE p.room=r.id AND p.sender_id=u.id AND p.id>coalesce(
        (SELECT seen FROM sealed_reads WHERE room=r.id AND user_id=:uid),0))
"""
SECRET_CONTACTS = """
    FROM sealed_rooms r JOIN users u ON u.id=CASE WHEN r.first_id=:uid THEN r.second_id ELSE r.first_id END
    JOIN follows f ON f.follower_id=:uid AND f.following_id=u.id
    JOIN follows g ON g.follower_id=u.id AND g.following_id=:uid
    WHERE (r.first_id=:uid OR r.second_id=:uid) AND u.age_band='18+'
"""


def inbox_stamp(conn, uid):
    """Small, account-specific change token. No message bodies in the poll."""
    row = conn.execute("""
        SELECT (SELECT max(id) FROM messages WHERE sender_id=:uid),
               (SELECT max(id) FROM messages WHERE recipient_id=:uid),
               (SELECT count(*) FROM messages WHERE recipient_id=:uid AND read_at IS NULL),
               (SELECT max(revision) FROM dm_changes WHERE low_id=:uid OR high_id=:uid),
               (SELECT group_concat(c.id||'.'||c.revision||'.'||m.last_read_message_id)
                  FROM chat_group_members m JOIN chat_groups c ON c.id=m.chat_id WHERE m.user_id=:uid),
               (SELECT sum(seen) FROM topic_reads WHERE user_id=:uid),
               (SELECT group_concat(peer_id||'.'||hidden||'.'||cleared_through) FROM dm_inbox WHERE user_id=:uid),
               (SELECT group_concat(peer_id||'.'||choice) FROM dm_preferences WHERE user_id=:uid),
               (SELECT group_concat(chat_id) FROM hidden_groups WHERE user_id=:uid),
               (SELECT group_concat(coalesce('d'||peer_id, 'g'||chat_id)) FROM inbox_favorites WHERE user_id=:uid),
               EXISTS(SELECT 1 FROM message_saves WHERE user_id=:uid),
               EXISTS(SELECT 1 FROM group_saves WHERE user_id=:uid),
               (SELECT group_concat(r.id||coalesce(length(r.first_key),0)||coalesce(length(r.second_key),0)
                    ||'.'||coalesce((SELECT max(id) FROM sealed_packets p WHERE p.room=r.id),0))
                  FROM sealed_rooms r WHERE r.first_id=:uid OR r.second_id=:uid),
               (SELECT sum(seen) FROM sealed_reads WHERE user_id=:uid),
               (SELECT count(*) FROM blocks WHERE blocker_id=:uid OR blocked_id=:uid),
               (SELECT count(*) FROM follows WHERE follower_id=:uid OR following_id=:uid)
        """, {"uid": uid}).fetchone()
    return hashlib.blake2s(repr((uid, *row)).encode(), digest_size=12).hexdigest()


def mark_direct_read(conn, viewer, sender, after, through, timestamp):
    conn.execute("""UPDATE messages SET read_at=? WHERE sender_id=? AND recipient_id=?
                    AND id>? AND id<=? AND read_at IS NULL
                    AND NOT EXISTS (SELECT 1 FROM dm_hides h WHERE h.user_id=messages.recipient_id
                                    AND h.message_id=messages.id)""",
                 (timestamp, sender, viewer, after, through))
    conn.execute("""UPDATE notifications SET read_at=? WHERE user_id=? AND actor_id=?
                    AND kind='message' AND message_id>? AND message_id<=? AND read_at IS NULL""",
                 (timestamp, viewer, sender, after, through))


def group_scope(chat, topic):
    return f"group:{chat}" + (f":topic:{topic}" if topic else "")


def number(value):
    value = str(value)
    return int(value) if value.isdecimal() and len(value) <= 18 else -1


def mark_read(conn, chat, topic, uid, mid):
    if topic:
        conn.execute("""INSERT INTO topic_reads(topic_id,user_id,seen) VALUES(?,?,?)
                        ON CONFLICT(topic_id,user_id) DO UPDATE SET seen=max(seen,excluded.seen)""",
                     (topic, uid, mid))
    else:
        conn.execute("""UPDATE chat_group_members SET last_read_message_id=max(last_read_message_id,?)
                        WHERE chat_id=? AND user_id=?""", (mid, chat, uid))


def leave(conn, chat, uid):
    """Remove one member inside the caller's write transaction."""
    membership = conn.execute("""SELECT c.owner_id FROM chat_groups c JOIN chat_group_members m
                                 ON m.chat_id=c.id WHERE c.id=? AND m.user_id=?""", (chat, uid)).fetchone()
    if not membership:
        return False
    conn.execute("DELETE FROM chat_group_members WHERE chat_id=? AND user_id=?", (chat, uid))
    conn.execute("DELETE FROM topic_reads WHERE user_id=? AND topic_id IN"
                 " (SELECT id FROM chat_topics WHERE chat_id=?)", (uid, chat))
    conn.execute("DELETE FROM group_saves WHERE user_id=? AND message_id IN"
                 " (SELECT id FROM chat_group_messages WHERE chat_id=?)", (uid, chat))
    conn.execute("DELETE FROM chat_bot_events WHERE message_id IN"
                 " (SELECT id FROM chat_group_messages WHERE chat_id=? AND sender_id=?)", (chat, uid))
    if membership["owner_id"] == uid:
        successor = conn.execute("SELECT user_id FROM chat_group_members WHERE chat_id=?"
                                 " ORDER BY joined_at,rowid LIMIT 1", (chat,)).fetchone()
        if not successor:
            conn.execute("DELETE FROM chat_groups WHERE id=?", (chat,))
            return True
        # Revoke commands, tokens and outstanding tickets before the handover.
        conn.execute("DELETE FROM chat_commands WHERE chat_id=?", (chat,))
        conn.execute("UPDATE chat_groups SET owner_id=? WHERE id=?", (successor["user_id"], chat))
        conn.execute("UPDATE chat_group_members SET role='owner' WHERE chat_id=? AND user_id=?",
                     (chat, successor["user_id"]))
    conn.execute("UPDATE chat_groups SET revision=revision+1 WHERE id=?", (chat,))
    return True


def cancel_pending(conn, uid, peer, *, online_only=False):
    """Restoring a contact relationship must never reactivate an old send."""
    condition = " AND send_at='online'" if online_only else ""
    conn.execute("""UPDATE scheduled_dms SET failed=1 WHERE failed=0 AND
                    ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))"""
                 + condition, (uid, peer, peer, uid))
    if not online_only:
        conn.execute("DELETE FROM dm_listening WHERE low_id=? AND high_id=?", sorted((uid, peer)))
        conn.execute("DELETE FROM dm_apple_cues WHERE low_id=? AND high_id=?", sorted((uid, peer)))
        conn.execute("""DELETE FROM typing_state WHERE (user_id=? AND partner_id=?)
                        OR (user_id=? AND partner_id=?)""", (uid, peer, peer, uid))


def configure(conn, chat, data, action):
    """The caller holds a write transaction and has verified group ownership."""
    topic = number(data.get("topic", 0))
    if topic and not conn.execute("SELECT 1 FROM chat_topics WHERE chat_id=? AND id=?", (chat, topic)).fetchone():
        raise ValueError
    if action == "topics":
        title = " ".join(str(data.get("title") or "").split())
        if not 1 <= len(title) <= 48 or title.lower() in ("загальна", "general"):
            raise ValueError
        if conn.execute("SELECT COUNT(*) FROM chat_topics WHERE chat_id=?", (chat,)).fetchone()[0] >= 30:
            raise ValueError
        if conn.execute("SELECT 1 FROM chat_topics WHERE chat_id=? AND ulower(title)=?", (chat, title.lower())).fetchone():
            raise ValueError
        topic = conn.execute("INSERT INTO chat_topics(chat_id,title) VALUES(?,?)", (chat, title)).lastrowid
    elif action == "status":
        if not topic or str(data.get("closed")) not in ("0", "1"):
            raise ValueError
        conn.execute("UPDATE chat_topics SET closed=? WHERE id=? AND chat_id=?", (int(data["closed"]), topic, chat))
    elif action == "commands":
        command = str(data.get("command") or "").strip().lower().removeprefix("/")
        if not re.fullmatch("[a-z][a-z0-9_]{0,23}", command):
            raise ValueError
        if data.get("remove") == "1":
            conn.execute("DELETE FROM chat_commands WHERE chat_id=? AND command=?", (chat, command))
        else:
            label = str(data.get("label") or "").strip()
            response = str(data.get("response") or "").strip()
            if not 1 <= len(label) <= 30 or not 1 <= len(response) <= 500:
                raise ValueError
            if conn.execute("SELECT COUNT(*) FROM chat_commands WHERE chat_id=? AND command<>?",
                            (chat, command)).fetchone()[0] >= 20:
                raise ValueError
            conn.execute("""INSERT INTO chat_commands(chat_id,command,label,response) VALUES(?,?,?,?)
                            ON CONFLICT(chat_id,command) DO UPDATE SET label=excluded.label,response=excluded.response""",
                         (chat, command, label, response))
    else:
        raise ValueError
    conn.execute("UPDATE chat_groups SET revision=revision+1 WHERE id=?", (chat,))
    return topic


def bot_reply(conn, chat, topic, owner, body, mid, now):
    # Exact commands only. No network, third-party code, transcript access or recursion.
    if not body.startswith("/"):
        return
    row = conn.execute("""SELECT c.label,c.response,k.digest FROM chat_commands c
                          LEFT JOIN chat_bot_keys k ON c.chat_id=k.chat_id AND c.command=k.command
                          WHERE c.chat_id=? AND c.command=?""",
                       (chat, body[1:].lower())).fetchone()
    if row and row["digest"]:
        # Only one opaque, single-use ticket. Never forward message text or contact details.
        conn.execute("INSERT INTO chat_bot_events VALUES(?,?,?)", (secrets.token_urlsafe(18), row["digest"], mid))
    elif row:
        conn.execute("""INSERT INTO chat_group_messages(chat_id,topic_id,sender_id,body,created_at,bot_label,reply_to_id)
                        VALUES (?,?,?,?,?,?,?)""", (chat, topic, owner, row["response"], now, row["label"], mid))


def directory(conn, chat, topic, viewer, uk):
    def t(ua, en):
        return ua if uk else en

    cid, uid = chat["id"], viewer["id"]
    owner = uid == chat["owner_id"]
    if chat["kind"] == "channel":
        return "", t("Канал", "Channel")
    url = f"/chats/{cid}"
    csrf = escape(viewer["csrf_token"])
    hidden = (f'<input type="hidden" name="csrf_token" value="{csrf}">'
              f'<input type="hidden" name="topic" value="{topic}">')
    title = t("Загальна", "General")
    topics = conn.execute("""SELECT t.id,t.title,t.closed,count(g.id) AS unread
        FROM (SELECT 0 AS id, ? AS title, 0 AS closed UNION ALL
              SELECT id,title,closed FROM chat_topics WHERE chat_id=?) t
        JOIN chat_group_members me ON me.user_id=? AND me.chat_id=?
        LEFT JOIN topic_reads r ON r.topic_id=t.id AND r.user_id=me.user_id
        LEFT JOIN chat_group_messages g ON g.chat_id=me.chat_id AND g.topic_id=t.id
            AND g.id>CASE WHEN t.id=0 THEN me.last_read_message_id ELSE coalesce(r.seen,0) END
            AND (g.sender_id<>me.user_id OR g.bot_label IS NOT NULL)
        GROUP BY t.id ORDER BY t.id""", (title, cid, uid, cid)).fetchall()
    parts = ['<nav class="topic-links">']
    current = None
    for row in topics:
        active = row["id"] == topic
        if active:
            current = row
        href = url + (f'?topic={row["id"]}' if row["id"] else "")
        attr = ' aria-current="page"' if active else ""
        badge = f'<b>{row["unread"]}</b>' if row["unread"] else ""
        status = f'<small>{t("Закрито","Closed")}</small>' if row["closed"] else ""
        parts.append(f'<a href="{href}"{attr}><i>#</i><span>{escape(row["title"])}</span>{status}{badge}</a>')
    parts.append('</nav>')
    if owner:
        if topic:
            closed = current["closed"]
            action = t("Відкрити тему","Reopen topic") if closed else t("Закрити тему","Close topic")
            parts.append(f'<form method="post" action="{url}/status">{hidden}<button type="submit" class="btn btn-secondary" '
                         f'name="closed" value="{1-closed}">{action}</button></form>')
        parts.append(f"""<form method="post" class="topic-add" action="{url}/topics">{hidden}
            <input type="text" maxlength="48" name="title" required aria-label="{t('Нова тема','New topic')}"
                   placeholder="{t('Назва нової теми','New topic title')}">
            <button type="submit" class="btn btn-primary">{t('Створити','Create')}</button></form>""")
    commands = conn.execute("""SELECT c.command,c.label,k.digest IS NOT NULL AS connected FROM chat_commands c
        LEFT JOIN chat_bot_keys k ON c.chat_id=k.chat_id AND c.command=k.command
        WHERE c.chat_id=? ORDER BY c.command""", (cid,)).fetchall()
    if owner or commands:
        parts.append(f'<h3>{t("Боти групи","Group bots")}</h3>')
    for cmd in commands:
        key = escape(cmd["command"])
        api = " · API" if cmd["connected"] else ""
        parts.append(f'<div class="bot-row"><button type="button" data-command-text="/{key}">/{key}</button>'
                     f'<span>{escape(cmd["label"])}{api}</span>')
        if owner:
            parts.append(f'<form method="post" action="{url}/commands">{hidden}'
                         f'<input type="hidden" name="command" value="{key}">'
                         f'<button type="submit" class="bot-remove" name="remove" value="1" '
                         f'aria-label="{t("Видалити","Remove")} /{key}">×</button></form>')
        parts.append('</div>')
        if owner and viewer["age_band"] == "18+" and "session_last_seen" in viewer.keys():
            label = t("Від’єднати API", "Disconnect API") if api else t("Під’єднати API","Connect API")
            mode = "disconnect" if api else "connect"
            parts.append(f'<button type="button" class="bot-api" data-command="{key}" data-mode="{mode}">{label}</button>')
    if owner:
        parts.append(f"""<details class="bot-setup"><summary>{t('Налаштувати команду','Set up a command')}</summary>
          <p>{t('Бот відповідає на точну команду в цій групі. Повторний запис команди замінить відповідь.',
                'Replies to an exact command in this group. Save an existing command to replace its reply.')}</p>
          <form method="post" action="{url}/commands">{hidden}
            <label>{t("Ім’я бота","Bot name")}<input name="label" required maxlength="30"></label>
            <label>{t("Команда","Command")}<input name="command" required maxlength="25" placeholder="/info"
                  pattern="/?[a-zA-Z][a-zA-Z0-9_]{{0,23}}"></label>
            <label>{t("Відповідь","Response")}<textarea name="response" rows="3" maxlength="500" required></textarea></label>
            <button type="submit" class="btn btn-primary">{t("Зберегти","Save")}</button>
          </form></details>""")
    return "".join(parts), "# " + escape(current["title"])
