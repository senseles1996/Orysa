"""Messages, conversations, chat methods."""

class MessagesMixin:
    """Direct messages, conversations, chat locks."""

    def page_messages(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            hidden = int(self.query.get("hidden") == ["1"])
            snapshot = chat_spaces.inbox_stamp(conn, viewer["id"])
            has_saved = conn.execute("""
                SELECT EXISTS(SELECT 1 FROM message_saves s JOIN messages m ON m.id=s.message_id
                     WHERE s.user_id=:uid AND NOT EXISTS(SELECT 1 FROM dm_inbox d WHERE d.user_id=:uid
                         AND d.peer_id=CASE WHEN m.sender_id=:uid THEN m.recipient_id ELSE m.sender_id END
                         AND (d.hidden=1 OR d.cleared_through>=m.id)))
                    OR EXISTS(SELECT 1 FROM group_saves s JOIN chat_group_messages m ON m.id=s.message_id
                     WHERE s.user_id=:uid AND NOT EXISTS(SELECT 1 FROM hidden_groups g
                         WHERE g.user_id=:uid AND g.chat_id=m.chat_id))
                """, {"uid":viewer["id"]}).fetchone()[0]
            dialogs = conn.execute(
                f"""
                WITH ranked AS (
                    SELECT m.*,
                           CASE WHEN m.sender_id = :uid THEN m.recipient_id
                                ELSE m.sender_id END AS partner_id,
                           ROW_NUMBER() OVER (
                               PARTITION BY CASE WHEN m.sender_id = :uid
                                                 THEN m.recipient_id
                                                 ELSE m.sender_id END
                               ORDER BY m.id DESC) AS rn
                    FROM messages m
                    WHERE (m.sender_id = :uid OR m.recipient_id = :uid)
                      AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=:uid AND h.message_id=m.id)
                )
                SELECT r.id AS last_id, r.body AS last_body, r.created_at AS last_at,
                       r.voice_name IS NOT NULL AND r.voice_name != '' AS is_voice,
                       r.attach_kind, r.sender_id AS last_sender_id, coalesce(i.cleared_through,0) AS cleared_through,
                       u.id AS peer_id, u.username, u.display_name,
                       EXISTS(SELECT 1 FROM inbox_favorites f WHERE f.user_id=:uid AND f.peer_id=u.id) AS starred,
                       (SELECT COUNT(*) FROM messages x
                        WHERE x.sender_id = u.id AND x.recipient_id = :uid
                          AND {chat_organization.NOT_GAME.format(mid='x.id')}
                          AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=:uid AND h.message_id=x.id)
                          AND x.id>coalesce(i.cleared_through,0) AND x.read_at IS NULL) AS unread
                FROM ranked r JOIN users u ON u.id = r.partner_id
                LEFT JOIN dm_inbox i ON i.user_id=:uid AND i.peer_id=u.id
                WHERE r.rn = 1 AND coalesce(i.hidden,0)=:hidden
                  AND r.id>coalesce(i.cleared_through,0) AND {chat_spaces.CONTACT}
                ORDER BY r.id DESC
                """,
                {"uid": viewer["id"], "hidden": hidden},
            ).fetchall()
            portraits = self._chat_portraits(conn, viewer, dialogs)
        media_labels = {"image": self._p("Фото"), "circle": self._p("Відеокружечок"),
                        "file": self._p("Файл")}
        def preview(row):
            if row["attach_kind"] == "music":
                return "♫ " + self._p("Музика")
            if row["is_voice"]:
                return self._p("Голосове повідомлення")
            return media_labels.get(row["attach_kind"]) or chat_preview(row["last_body"])

        dialog_q = (self.query.get("q", [""])[0] or "").strip()[:100]
        if dialog_q:
            needle = dialog_q.lower()
            dialogs = [d for d in dialogs
                       if needle in d["display_name"].lower()
                       or needle in d["username"].lower()
                       or needle in preview(d).lower()]
        def unread_badge(row):
            return f'<span class="badge">{row["unread"]}</span>' if row["unread"] else ""

        items = []
        for dialog in dialogs:
            prefix = "Ви: " if dialog["last_sender_id"] == viewer["id"] else ""
            items.append(f"""
            <a class="person dialog" href="/messages/{quote(dialog["username"])}"
               data-inbox-id="{dialog["peer_id"]}" data-starred="{dialog["starred"]}"
               data-hidden="{hidden}" data-last-id="{dialog["last_id"]}" data-sent-at="{esc(dialog["last_at"])}" data-cleared-through="{dialog["cleared_through"]}"
               data-attach-kind="{esc(dialog["attach_kind"] or ('voice' if dialog['is_voice'] else ''))}">
              {self._chat_face(dialog, portraits)}
              <span class="person-meta">
                <span class="author-name">{esc(dialog["display_name"])}</span>
                <span class="muted dialog-preview">{esc(prefix + preview(dialog))}</span>
              </span>
              <span class="dialog-side"><span class="muted">{esc(relative_time(dialog["last_at"]))}</span>{unread_badge(dialog)}</span>
            </a>""")
        listing = "".join(items) or (
            '<section class="empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            '<p>Поки що немає діалогів.</p>'
            '<p class="muted">Знайдіть своїх людей і напишіть першим.</p>'
            '<p><a class="btn btn-primary" href="/people">Знайти людей</a></p>'
            '</section>')
        with connect(self.db_path) as conn:
            # Inbox links open the general stream. Keep the topic-aware unread
            # total but never borrow another topic's text, author or timestamp.
            chats = conn.execute(f"""
                SELECT c.id, c.title, c.kind, c.owner_id,
                       EXISTS(SELECT 1 FROM inbox_favorites f WHERE f.user_id=me.user_id AND f.chat_id=c.id) AS starred,
                       (SELECT COUNT(*) FROM chat_group_members m WHERE m.chat_id=c.id) AS members,
                       ({chat_spaces.GROUP_UNREAD}) AS unread,
                       coalesce(last_msg.created_at, c.created_at) AS activity,
                       last_msg.body, last_msg.sender_id, last_msg.bot_label, author.display_name
                FROM chat_groups c JOIN chat_group_members me ON me.chat_id=c.id
                LEFT JOIN chat_group_messages last_msg ON last_msg.id=(
                    SELECT gm.id FROM chat_group_messages gm
                    WHERE gm.chat_id=c.id AND gm.topic_id=0 ORDER BY gm.id DESC LIMIT 1)
                LEFT JOIN users author ON author.id=last_msg.sender_id
                WHERE me.user_id=? AND EXISTS(SELECT 1 FROM hidden_groups h
                   WHERE h.user_id=me.user_id AND h.chat_id=me.chat_id)=?
                ORDER BY activity DESC, c.id DESC
                """, (viewer["id"], hidden)).fetchall()
            secrets_list = conn.execute(f"""
                SELECT u.username,u.display_name,r.first_key,r.second_key,
                       {chat_spaces.SECRET_UNREAD} AS unread
                {chat_spaces.SECRET_CONTACTS}
                  AND EXISTS(SELECT 1 FROM dm_inbox d WHERE d.user_id=:uid AND d.peer_id=u.id AND d.hidden=1)=:hidden
                  ORDER BY r.updated_at DESC""",
                {"uid":viewer["id"], "hidden":hidden}).fetchall() if (
                    viewer["age_band"] == "18+" and "session_last_seen" in viewer.keys()) else []
        secret_links = "".join(
            f'<a class="sealed-link" href="/messages/{quote(row["username"])}/secret">'
            f'{icon("lock")} <strong>{esc(row["display_name"])}</strong>'
            f'<small>{self._p("Секретний чат" if row["first_key"] and row["second_key"] else "Запрошення")}</small>'
            f'{unread_badge(row)}</a>'
            for row in secrets_list)
        lang = self._language(viewer)

        def group_preview(row):
            if row["body"] is None:
                label = self._p("Канал") if row["kind"] == "channel" else ("Учасників" if lang == "uk" else "Members")
                return f'{label} · {row["members"]}'
            # Mask spoilers before shortening so a cut cannot expose their contents.
            excerpt = " ".join(chat_preview(row["body"]).split())
            text = esc(excerpt[:120] + ("…" if len(excerpt) > 120 else ""))
            if row["kind"] == "channel":
                return text
            if row["bot_label"]:
                name = self._p("Бот") + " · " + esc(row["bot_label"])
            elif row["sender_id"] == viewer["id"]:
                name = "Ви" if lang == "uk" else "You"
            else:
                name = esc(row["display_name"])
            return f'{name} · {text}'

        chat_items = "".join(
            f'<a class="person dialog" href="/chats/{c["id"]}" data-kind="{c["kind"]}" '
            f'data-reader="{int(c["kind"]=="channel" and c["owner_id"]!=viewer["id"])}" '
            f'data-inbox-id="{c["id"]}" data-sent-at="{esc(c["activity"])}" data-starred="{c["starred"]}" data-hidden="{hidden}">'
            f'<span class="person-meta"><span class="author-name">{esc(c["title"])}</span>'
            f'<span class="muted dialog-preview">{group_preview(c)}</span></span>'
            f'<span class="dialog-side"><span class="muted">{esc(relative_time(c["activity"], lang))}</span>'
            f'{unread_badge(c)}</span></a>' for c in chats)
        if hidden and not items:
            listing = ""
        assistant = "" if hidden else f"""
        <section class="card people-list">
          <a class="person dialog" href="/messages/{ASSISTANT_USERNAME}">
            <span class="person-meta">
              <span class="author-name">{ASSISTANT_NAME}
                <span class="badge badge-ai" title="Штучний інтелект, не реальна людина">ШІ</span></span>
              <span class="muted dialog-preview">Офіційний помічник: питання про застосунок, образи й безпеку · відповідає одразу</span>
            </span>
          </a>
        </section>"""
        content = f"""
        <div class="screen-head">
          <h1>{self._p('Повідомлення')}</h1>
          <a class="inbox-play" href="/play" aria-label="{'Грати самому' if lang=='uk' else 'Play solo'}"><svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M8 5h8q4 0 5 6l1 6q0 4-4 1l-3-3H9l-3 3q-4 3-4-1l1-6q1-6 5-6Z"/><path d="M6 10.5h4m-2-2v4m7-1h.1m2.3-2.4h.1"/></svg></a>
          <a class="btn btn-secondary" href="/calls">{icon("phone")} {self._p('Дзвінки')}</a>
          <details class="new-chat">
            <summary class="btn btn-primary btn-icon" aria-label="{self._p('Груповий чат')}">{icon("plus")}</summary>
            <form method="post" action="/chats" class="form card new-chat-form">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer['csrf_token'])}">
              <label class="chat-kind">{self._p("Формат")}
                <select name="kind"><option value="group">{self._p("Група")}</option>
                  <option value="channel">{self._p("Канал")}</option></select></label>
              <small class="channel-note" hidden>{self._p("Публікує лише власник. Читачів можна додати пізніше.")}</small>
              <label>{self._p("Назва")} <input type="text" name="title" maxlength="60"
                     required></label>
              <label>{self._p("Учасники (імена через кому)")}
                <input type="text" name="usernames" maxlength="500"
                       placeholder="olena, petro"></label>
              <button type="submit" class="btn btn-primary">{self._p('Створити чат')}</button>
            </form>
          </details>
        </div>
        <form method="get" class="search-form chat-search" role="search" data-snapshot="{snapshot}" data-has-saved="{has_saved}">
          <input type="search" name="q" value="{esc(dialog_q)}"
                 enterkeyhint="search" maxlength="100"
                 placeholder="Пошук діалогів…"
                 aria-label="Пошук діалогів">
          <button type="submit" class="btn btn-secondary">Знайти</button>
        </form>
        {assistant}
        <section class="card people-list" data-direct-list>{listing}</section>
        {f'<section class="secret-list"><h2>{self._p("Секретні чати")}</h2>{secret_links}</section>' if secret_links else ''}
        {f'<section class="card"><h2>{self._p("Групові чати")}</h2>'
          f'<div class="people-list">{chat_items}</div></section>'
         if chat_items else ''}"""
        self._send_html(self._page("Повідомлення", content, viewer))

    def page_conversation(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            partner = conn.execute("SELECT * FROM users WHERE username = ?",
                                   (username,)).fetchone()
            if partner is None:
                self._send_html(
                    self._page("Користувача не знайдено",
                               "<h1>Користувача не знайдено</h1>", viewer),
                    HTTPStatus.NOT_FOUND)
                return
            if partner["id"] == viewer["id"]:
                return self._redirect("/messages")
            if not self._dm_partner(conn, viewer, username):
                return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
            dm_portraits = self._chat_portraits(conn, viewer, [partner, viewer])
            avatar = self._chat_face(partner, dm_portraits)
            listener_photo = dm_portraits.get(viewer["username"], ("", ""))[1]
            search_q = (self.query.get("q", [""])[0] or "").strip()[:100]
            before_raw = self.query.get("before", [""])[0]
            before_id = int(before_raw) if before_raw.isdecimal() and len(before_raw) <= 18 else None
            pair = sorted((viewer["id"], partner["id"]))
            revision = conn.execute(
                "SELECT COALESCE(MAX(revision), 0) FROM dm_changes WHERE low_id=? AND high_id=?",
                pair).fetchone()[0]
            can_wait = not partner["is_ai"] and self._mutual_follow(conn, viewer["id"], partner["id"])
            saved_only = self.query.get("saved") == ["1"]
            uid, pid = viewer["id"], partner["id"]
            hidden, floor = chat_organization.state(conn, uid, pid)
            around = earlier = later = None
            has_older = False
            # One visibility condition for ordinary pages, saved items, search
            # and the context opened from a quote or gallery thumbnail.
            scope = chat_organization.PAIR + " AND id>? AND " + chat_organization.VISIBLE
            args = (uid, pid, pid, uid, floor, uid)
            reading = "unread" in self.query
            if reading:
                # A deliberate visit to an older unread batch, in chronological
                # order. Ordinary history, gallery and search never acknowledge it.
                start = chat_spaces.number(self.query["unread"][0])
                if start < 1 or len(self.query["unread"]) != 1 or any(
                        key in self.query for key in ("around", "before", "q", "saved")):
                    return self._error("Некоректний запит.", HTTPStatus.BAD_REQUEST)
                rows = conn.execute(f"SELECT * FROM messages WHERE {scope} AND id>=?"
                                    " ORDER BY id LIMIT 100", (*args, start)).fetchall()
                if not rows or rows[0]["id"] != start or rows[0]["sender_id"] != pid:
                    return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
                around = start  # a bounded page, never a live poll cursor
            elif "around" in self.query:
                around = chat_spaces.number(self.query["around"][0])
                if around < 1 or search_q or saved_only or before_id is not None:
                    return self._error("Некоректний запит.", HTTPStatus.BAD_REQUEST)
                left = conn.execute(f"SELECT * FROM messages WHERE {scope} AND id<=?"
                                    " ORDER BY id DESC LIMIT 52", (*args, around)).fetchall()
                if not left or left[0]["id"] != around:
                    return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
                right = conn.execute(f"SELECT * FROM messages WHERE {scope} AND id>?"
                                     " ORDER BY id LIMIT 51", (*args, around)).fetchall()
                earlier = left[51]["id"] if len(left) > 51 else None
                later = right[50]["id"] if len(right) > 50 else None
                rows = list(reversed(left[:51])) + right[:50]
            else:
                if before_id is not None:
                    scope += " AND id<?"
                    args += (before_id,)
                if saved_only:
                    scope += " AND id IN (SELECT message_id FROM message_saves WHERE user_id=?)"
                    args += (uid,)
                elif search_q:
                    scope += " AND ulower(body) LIKE ulower(?) ESCAPE ?"
                    args += (like_pattern(search_q), chr(92))
                # One extra row tells us whether a real previous page exists.
                found = conn.execute(f"SELECT * FROM messages WHERE {scope} ORDER BY id DESC LIMIT 101",
                                     args).fetchall()
                has_older = len(found) > 100
                rows = list(reversed(found[:100]))
            current = not search_q and not saved_only and before_id is None and around is None
            matches = pearl_duels.cards(conn, viewer["id"], partner["id"], [r["id"] for r in rows], int(time.time()))
            card_ids = [r["id"] for r in rows]
            four_cards = chat_four.cards(conn, uid, pid, card_ids, floor)
            board_cards = chat_boards.cards(conn, uid, pid, card_ids, floor)
            room = self._watch_clip(conn, uid, pid, watch_together.snapshot(conn, uid, pid, floor)) if current else None
            batch = [m["id"] for m in rows if m["sender_id"] == pid and not m["read_at"]] if current or reading else []
            first_unread = batch[0] if batch else None
            pending, pending_count = None, 0
            # Browser Back can make a fresh GET underneath the gallery. Defer
            # the read receipt until the live conversation is visible again.
            deferred = (current or reading) and self.query.get("gallery") == ["1"]
            if rows and (current or reading):
                if batch and not deferred:
                    # Only acknowledge the window actually included in this response.
                    chat_spaces.mark_direct_read(conn, uid, pid, rows[0]["id"]-1, rows[-1]["id"], now_iso())
                if reading or has_older:
                    pending, pending_count = conn.execute(
                        f"""SELECT min(id),count(*) FROM messages WHERE sender_id=? AND recipient_id=?
                           AND read_at IS NULL AND id>? AND (id<? OR id>?) AND {chat_organization.VISIBLE}""",
                        (pid, uid, floor, rows[0]["id"], rows[-1]["id"], uid)).fetchone()
            forwards = self._forward_captions(conn, viewer, rows)
            by_id = {m["id"]: m for m in rows}
            missing = {m["reply_to_id"] for m in rows if (m["reply_to_id"] or 0) > floor} - by_id.keys()
            if missing:
                placeholders = ",".join("?" * len(missing))
                for ref in conn.execute(
                        f"SELECT id, sender_id, body, voice_name, attach_name, attach_kind, attach_label FROM messages"
                        f" WHERE id IN ({placeholders}) AND ((sender_id=? AND recipient_id=?)"
                        f" OR (sender_id=? AND recipient_id=?)) AND {chat_organization.VISIBLE}",
                        (*missing, *pair, *reversed(pair), uid)):
                    by_id[ref["id"]] = ref
            pinned_row = next((m for m in rows if m["pinned"]), None)
            external_pin = False
            if not pinned_row and current:
                pinned_row = conn.execute(
                    "SELECT id,body,attach_label FROM messages WHERE pinned=1 AND id>? AND ((sender_id=? AND recipient_id=?)"
                    f" OR (sender_id=? AND recipient_id=?)) AND {chat_organization.VISIBLE} ORDER BY id DESC LIMIT 1",
                    (floor, *pair, *reversed(pair), uid)).fetchone()
                external_pin = pinned_row is not None
            reactions = {}
            my_reactions = {}
            saved_ids = set()
            if rows:
                ph = ",".join("?" * len(rows))
                saved_ids = {r[0] for r in conn.execute(
                    f"SELECT message_id FROM message_saves WHERE user_id=? AND message_id IN ({ph})",
                    [viewer["id"], *(m["id"] for m in rows)])}
                for r in conn.execute(
                        f"SELECT message_id, emoji, COUNT(*) AS n, MAX(user_id=?) AS chosen"
                        f" FROM message_reactions WHERE message_id IN ({ph})"
                        f" GROUP BY message_id, emoji",
                        [viewer["id"], *(m["id"] for m in rows)]):
                    if r["chosen"]:
                        my_reactions[r["message_id"]] = r["emoji"]
                    reactions.setdefault(r["message_id"], []).append(
                        f'{r["emoji"]} {r["n"]}')
            typing_row = conn.execute(
                "SELECT updated_at FROM typing_state"
                " WHERE user_id = ? AND partner_id = ?",
                (partner["id"], viewer["id"])).fetchone()
            is_typing = bool(typing_row) and typing_row["updated_at"] > (
                datetime.now(timezone.utc) - timedelta(seconds=5)
            ).isoformat(timespec="seconds")
        older_prefix = "saved=1&amp;" if saved_only else ("q=" + quote(search_q, safe="") + "&amp;" if search_q else "")
        pin_prefix = f'?around={pinned_row["id"]}' if external_pin else ""
        pin_data = f' data-external-pin="{pinned_row["id"]}"' if external_pin else ""
        pinned_html = (
            f'<p class="pinned-banner" role="status"{pin_data}>📌 '
            f'<a href="{pin_prefix}#msg-{pinned_row["id"]}">'
            f'{esc(chat_preview(pinned_row["body"] or pinned_row["attach_label"] or "Вкладення")[:120])}'
            f'</a></p>' if pinned_row is not None else "")
        bubbles = []
        prev_day = None
        prev_sender = None
        for message in rows:
            day = str(message["created_at"])[:10]
            if day != prev_day:
                bubbles.append(
                    f'<p class="chat-day"><span>'
                    f'{esc(format_date(message["created_at"]))}</span></p>')
                prev_day = day
                prev_sender = None
            if message["id"] == first_unread:
                bubbles.append(
                    '<p class="chat-unread" id="unread-divider"'
                    f' data-unread-ids="{",".join(map(str, batch))}" role="separator">'
                    f'<span>{self._p("Нові повідомлення")} · {len(batch)}</span></p>')
            grouped = prev_sender == message["sender_id"]
            prev_sender = message["sender_id"]
            mine = message["sender_id"] == viewer["id"]
            read_mark = " ✓✓" if mine and message["read_at"] else (" ✓" if mine else "")
            voice_html = ""
            if message["voice_name"]:
                seconds = int(message["voice_seconds"] or 0)
                music = (f' data-music="{esc(message["attach_label"])}"'
                         if message["attach_kind"] == "music" else "")
                label = (f'aria-label="{esc(message["attach_label"])}"' if music
                         else 'aria-label="Голосове повідомлення"')
                voice_html = (
                    # preload="none": історія до 100 повідомлень не має
                    # тягнути метадані кожного голосового при відкритті
                    # чату — тривалість і так надрукована поруч сервером.
                    f'<p><audio controls preload="none" data-seconds="{seconds}"'
                    f' {label}{music}'
                    f' src="/voice/{message["id"]}"></audio>'
                    f' <span class="muted">{seconds // 60}:{seconds % 60:02d}'
                    f'</span></p>')
            attach_html = ""
            if message["attach_name"]:
                attach_label = message["attach_label"] or "Файл"
                if message["attach_kind"] == "circle":
                    attach_html = (
                        f'<p><span class="chat-circle"><video class="chat-circle-video" controls playsinline preload="none"'
                        f' aria-label="{esc(attach_label)}" src="/attach/{message["id"]}"></video></span></p>')
                elif message["attach_kind"] == "image":
                    attach_html = (
                        f'<p><a class="chat-photo-link" href="/attach/{message["id"]}">'
                        f'<img class="chat-photo" src="/attach/{message["id"]}"'
                        f' alt="{esc(attach_label)}" loading="lazy"></a></p>')
                else:
                    size_bytes = int(message["attach_size"] or 0)
                    size_label = (f"{size_bytes / 1048576:.1f} МБ"
                                  if size_bytes >= 1048576 else
                                  f"{max(1, size_bytes // 1024)} КБ")
                    attach_html = (
                        f'<p><a class="chat-file" href="/attach/{message["id"]}"'
                        f' download>📄 {esc(attach_label)}'
                        f' <span class="muted">{size_label}</span></a></p>')
            quoted = by_id.get(message["reply_to_id"])
            quote_html = ""
            if quoted is not None and quoted["id"] < message["id"]:
                excerpt = (esc(quoted["attach_label"]) if quoted["attach_kind"] == "music"
                           else self._p("Голосове повідомлення") if quoted["voice_name"]
                           else esc(quoted["attach_label"] or "Вкладення")
                           if quoted["attach_name"]
                           else esc(message["quote_text"] or chat_preview(quoted["body"])[:120]))
                author = (viewer if quoted["sender_id"] == uid else partner)["display_name"]
                quote_html = (f'<div class="quote-preview"><strong class="quote-author" dir="auto">{esc(author)}</strong>'
                              f'<blockquote class="bubble-quote" data-reply-to="{quoted["id"]}">'
                              f'{excerpt}</blockquote></div>')
            react_html = (
                f'<span class="bubble-reactions">'
                f'{" ".join(reactions.get(message["id"], []))}</span>'
                if reactions.get(message["id"]) else "")
            text_html = f'<p>{esc(message["body"])}</p>' if message["body"] else ""
            if message["world_share"]:
                sender = viewer if mine else partner
                destination = f'/profile/{quote(sender["username"])}#world-room'
                text_html = (f'<p><a href="{destination}" class="world-invite">'
                             f'{self._p("Мій світ")}</a></p>')
            bubbles.append(f"""
            <div class="bubble-row{' mine' if mine else ''}{' grouped' if grouped else ''}" id="msg-{message["id"]}" data-pinned="{message["pinned"]}" data-dm-reaction="{esc(my_reactions.get(message["id"], ''))}" data-saved="{int(message["id"] in saved_ids)}">
              <div class="bubble{' bubble-mine' if mine else ''}">
                {self._forward_html(forwards.get(message["id"]))}
                {quote_html}
                {voice_html}
                {attach_html}
                {text_html}
                {f'<span class="msg-edited">{self._p("змінено")}</span>' if message["edited_at"] else ''}
                <span class="bubble-time"><time datetime="{esc(message["created_at"])}">{esc(relative_time(message["created_at"]))}</time>{read_mark}</span>
                {react_html}
                <span class="bubble-actions">
                  <a href="?reply={message["id"]}#reply-box">Відповісти</a>
                  <form method="post" action="/messages/{quote(partner["username"])}/{message["id"]}/pin">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <button type="submit" aria-label="Закріпити повідомлення">{'Відкріпити' if message["pinned"] else 'Закріпити'}</button>
                  </form>
                  {f'<form method="post" action="/report/message/{message["id"]}"><input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}"><select name="category" aria-label="Категорія скарги">' + ''.join(f'<option value="{code}">{text}</option>' for code, (text, _pr) in REPORT_CATEGORIES.items()) + f'</select><input type="text" name="reason" maxlength="300" required aria-label="Причина скарги"><button type="submit" aria-label="Поскаржитися на повідомлення">Скарга</button></form>' if not mine else ''}
                  <form method="post" action="/messages/{quote(partner["username"])}/{message["id"]}/react">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <button type="submit" name="emoji" value="❤️" aria-label="Реакція серце">❤️</button>
                  </form>
                </span>
              </div>
            </div>""")
        history = "".join(bubbles) or (
            f'<p class="muted">{self._p("У цьому чаті ще немає збережених повідомлень.")}</p>'
            if saved_only else
            '<p class="muted">Це початок вашої розмови. Напишіть щось приємне!</p>')
        is_assistant_chat = bool(partner["is_ai"] and partner["is_assistant"])
        assistant_banner = ""
        assistant_chips = ""
        if is_assistant_chat:
            assistant_banner = (
                f'<p class="ai-label">{icon("sparkles", "icon coin-inline")} '
                f'ШІ-помічник, не реальна людина. '
                f'{esc(partner["ai_disclosure"])}</p>')
            chip_questions = ("Як змінити нік?", "Як заробити монети?",
                              "Як приміряти річ?", "Як поскаржитися?",
                              "Що таке місії?")
            assistant_chips = '<div class="assistant-chips" role="group" aria-label="Швидкі питання">' + "".join(
                f'<form method="post" action="/messages/{quote(partner["username"])}">'
                f'<input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">'
                f'<input type="hidden" name="body" value="{esc(q)}">'
                f'<button type="submit" class="chip">{esc(q)}</button></form>'
                for q in chip_questions) + "</div>"
            if not rows:
                history = ('<p class="muted">Привіт! Запитайте про дописи, '
                           'аватар, монети, магазин або безпеку — або '
                           'натисніть готове питання нижче.</p>')
        voice_form = "" if is_assistant_chat else f"""
        <form method="post" enctype="multipart/form-data"
              action="/messages/{quote(partner["username"])}/voice"
              class="comment-form voice-form">
          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
          <button type="button" class="btn btn-secondary btn-voice" id="voice-record">
            {icon("mic")} {self._p('Голосове')}</button>
          <label class="btn btn-secondary btn-voice">{icon("clip")} {self._p('Аудіофайл')}
            <input type="file" name="voice" accept="audio/*" hidden>
          </label>
          <input type="hidden" name="seconds" id="voice-seconds" value="0">
          <button type="submit" class="btn btn-secondary btn-voice">{self._p('Надіслати голосове')}</button>
        </form>"""
        # Меню «+» вкладень живе всередині композера, біля поля
        # введення: один плюс відкриває шит «Фото / Документ / Файл».
        # Рядок шита — label із файловим інпутом без власної форми
        # (форми не можна вкладати у форму повідомлення): app.js
        # надсилає вибраний файл одразу, окремих кнопок у шиті немає.
        # Без JS шит ховає <noscript>-стиль, а після композера стоїть
        # компактна форма-фолбек на той самий /attach.
        attach_url = f"/messages/{quote(partner['username'])}/attach"
        attach_icons = {
            "photo": (
                '<svg width="20" height="20" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.9" '
                'stroke-linecap="round" stroke-linejoin="round" '
                'aria-hidden="true"><rect x="3" y="3" width="18" '
                'height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.6"/>'
                '<path d="m21 15-5-5L5 21"/></svg>'),
            "doc": (
                '<svg width="20" height="20" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.9" '
                'stroke-linecap="round" stroke-linejoin="round" '
                'aria-hidden="true"><path d="M14 2.5H6a2 2 0 0 0-2 2v15'
                'a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8.5z"/>'
                '<path d="M14 2.5v6h6"/><path d="M9 13h6M9 17h6"/></svg>'),
            "file": (
                '<svg width="20" height="20" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.9" '
                'stroke-linecap="round" stroke-linejoin="round" '
                'aria-hidden="true"><path d="m21.4 11.05-9.19 9.19a6 6 '
                '0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 '
                '8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>'),
        }

        def attach_option(kind, label, accept):
            return f"""
              <label class="attach-option">
                <span class="attach-ic attach-ic-{kind}"
                      aria-hidden="true">{attach_icons[kind]}</span>
                <span class="attach-label">{label}</span>
                <input type="file" class="attach-input" hidden
                       accept="{accept}">
              </label>"""
        attach_menu = "" if is_assistant_chat else f"""
        <details class="attach-menu" data-action="{attach_url}" data-musickit="{int(bool(self._music_token()))}"
                 data-photo-bytes="{MAX_IMAGE_BYTES}" data-photo-edge="{MAX_IMAGE_DIMENSION}"
                 data-photo-pixels="{MAX_IMAGE_PIXELS}" data-file-bytes="{MAX_ATTACH_BYTES}"
                 data-csrf="{esc(viewer["csrf_token"])}">
          <summary class="attach-plus"
                   aria-label="{self._p('Додати вкладення')}"><svg
              width="22" height="22" viewBox="0 0 24 24" fill="none"
              stroke="currentColor" stroke-width="2.2"
              stroke-linecap="round" aria-hidden="true"><path
              d="M12 5v14M5 12h14"/></svg></summary>
          <div class="attach-options">
            {attach_option("photo", self._p('Фото'),
                           "image/png,image/jpeg,image/gif,image/webp,image/heic,image/heif,.heic,.heif")}
            {attach_option("doc", self._p('Документ'),
                           ".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,"
                           ".odt,.ods,.odp,.rtf")}
            {attach_option("file", self._p('Файл'),
                           ".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,"
                           ".odt,.ods,.odp,.rtf,.txt,.md,.csv,.zip,"
                           "image/png,image/jpeg,image/gif,image/webp,image/heic,image/heif,.heic,.heif")}
          </div>
        </details>
        <noscript><style>.attach-menu{{display:none}}</style></noscript>"""
        attach_fallback = "" if is_assistant_chat else f"""
        <noscript>
          <form method="post" enctype="multipart/form-data"
                action="{attach_url}" class="attach-fallback">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer["csrf_token"])}">
            <label>{self._p('Додати вкладення')}
              <input type="file" name="file" required
                     accept="image/png,image/jpeg,image/gif,image/webp,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.odt,.ods,.odp,.rtf,.txt,.md,.csv,.zip">
            </label>
            <button type="submit" class="btn btn-secondary">{self._p('Надіслати')}</button>
          </form>
        </noscript>"""
        circle_block = "" if is_assistant_chat else f"""
        <div class="circle-recorder" data-action="{attach_url}"
             data-csrf="{esc(viewer["csrf_token"])}" hidden>
          <button type="button" class="btn btn-secondary btn-circle"
                  id="circle-record">
            {icon("video")} {self._p('Кружечок')}</button>
          <video class="circle-preview-video" muted playsinline
                 aria-label="{self._p('Відеокружечок')}"></video>
        </div>"""
        content = f"""
        <p class="back-link"><a href="/messages">← {self._p('Усі повідомлення')}</a></p>
        <section class="conversation-head">
          <a class="chat-portrait" href="/profile/{quote(partner["username"])}"
             aria-label="{esc(partner["display_name"])}">{avatar}</a>
          <div>
            <a class="author-name" href="/profile/{quote(partner["username"])}">{esc(partner["display_name"])}</a>
            <span class="muted chat-presence">@{esc(partner["username"])}</span>
            {f'<span class="typing" aria-live="polite">друкує…</span>' if is_typing else ''}
            <span class="muted"><a href="/profile/{quote(partner["username"])}#block">Заблокувати</a></span>
          </div>
        </section>
        {assistant_banner}
        <template id="dm-report-options">{''.join(f'<option value="{key}">{self._p(value[0])}</option>' for key, value in REPORT_CATEGORIES.items())}</template>
        <form method="get" class="search-form chat-search" role="search">
          <input type="search" name="q" value="{esc(search_q)}"
                 enterkeyhint="search" maxlength="100"
                 placeholder="Пошук у розмові…"
                 aria-label="Пошук у розмові">
          <button type="submit" class="btn btn-secondary">Знайти</button>
          {f'<a class="btn btn-secondary" href="/messages/{quote(partner["username"])}">Скинути</a>' if search_q else ''}
        </form>
        {pinned_html}
        {f'<a class="saved-return" href="/messages/{quote(partner["username"])}">← {self._p("Усі повідомлення")} · {self._p("Збережені")} ({len(rows)})</a>' if saved_only else ''}
        {f'<p class="muted" role="status">Знайдено повідомлень: {len(rows)}</p>' if search_q else ''}
        {f'<p class="older-link"><a class="btn btn-secondary" href="?{older_prefix}before={rows[0]["id"]}">Раніші повідомлення</a></p>' if has_older else ''}
        {f'<p class="newest-link"><a class="btn btn-secondary" href="?saved=1">Найновіші повідомлення ↓</a></p>' if before_id is not None and saved_only else ''}
        {f'<p class="newest-link"><a class="btn btn-secondary" href="/messages/{quote(partner["username"])}">Найновіші повідомлення ↓</a></p>' if before_id is not None and not saved_only else ''}
        <section class="conversation" aria-live="polite"
                 data-secret="{int(can_wait and viewer["age_band"] == partner["age_band"] == "18+" and "session_last_seen" in viewer.keys())}"
                 data-around="{around or ''}" data-earlier="{earlier or ''}" data-later="{later or ''}"
                 data-deferred-read="{first_unread if deferred and first_unread else ''}"
                 data-reading="{int(reading)}" data-pending-id="{pending or ''}" data-pending-count="{pending_count}"
                 data-self-photo="{esc(listener_photo)}" data-self-name="{esc(viewer["display_name"])}" data-peer-name="{esc(partner["display_name"])}"
                 data-poll-user="{quote(partner["username"])}" data-cat-user="{int(uid)}" data-revision="{revision}" data-wait="{int(can_wait)}"
                 data-duels="{esc(json.dumps(matches, separators=(',', ':')))}"
                 data-four-cards="{esc(json.dumps(four_cards, separators=(',', ':')))}"
                 data-board-cards="{esc(json.dumps(board_cards, separators=(',', ':')))}"
                 data-together="{esc(json.dumps(room, separators=(',', ':')))}"
                 data-inbox-id="{pid}" data-hidden="{int(hidden)}" data-cleared-through="{floor}"
                 data-last-id="{rows[-1]["id"] if rows else 0}"
                 aria-label="Історія розмови">{history}</section>
        {assistant_chips}
        <form method="post" action="/messages/{quote(partner["username"])}"
              class="comment-form message-form">
          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
          <input type="hidden" name="reply_to" value="{esc(self.query.get('reply', [''])[0][:12])}">
          {attach_menu}
          <textarea name="body" id="reply-box" rows="1" maxlength="{LIMITS["message"]}" required
                    placeholder="Написати повідомлення…" aria-label="Текст повідомлення"
                    autocapitalize="sentences" autocomplete="off" enterkeyhint="enter"
                    dir="auto" spellcheck="true"></textarea>
          <button type="submit" class="btn btn-primary">{self._p('Надіслати')}</button>
        </form>{attach_fallback}{voice_form}{circle_block}"""
        self._send_html(self._page(f"Розмова з {partner['display_name']}",
                                   content, viewer))

    def action_send_message(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._is_restricted(user):
            conn.close()
            return self._error(
                "Ваш акаунт тимчасово обмежено за порушення правил.",
                HTTPStatus.FORBIDDEN)
        # A world card can only lead to the authenticated sender's room.
        # Never accept client-supplied destinations or preview URLs.
        share_world = data.get("share_world") is True
        body = "Мій світ" if share_world else str(data.get("body") or "").strip()
        if not body or len(body) > LIMITS["message"]:
            conn.close()
            return self._error(
                f"Повідомлення має містити від 1 до {LIMITS['message']} символів.",
                HTTPStatus.BAD_REQUEST)
        conn.execute("BEGIN IMMEDIATE")
        partner = conn.execute("SELECT * FROM users WHERE username = ?",
                               (username,)).fetchone()
        if partner is None:
            conn.close()
            return self._error("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
        if partner["id"] == user["id"]:
            conn.close()
            return self._error("Не можна писати самому собі.", HTTPStatus.BAD_REQUEST)
        if data.get("send_at") is not None and (share_world or partner["is_ai"]):
            conn.close()
            return self._error("Недоступно.", HTTPStatus.BAD_REQUEST)
        if share_world and partner["is_ai"]:
            conn.close()
            return self._error("Картку світу можна надіслати лише людині.", HTTPStatus.FORBIDDEN)
        if partner["is_ai"] and partner["is_assistant"] \
                and partner["ai_active"] and not user["is_ai"]:
            # Офіційний ШІ-помічник: єдиний виняток із заборони DM для ШІ.
            # Відповідь локальна й миттєва, без сповіщень і без економіки;
            # дітям — лише довідкові теми (assistant_reply).
            scope = f"dm:{partner['id']}"
            if not self._claim_message(conn, user["id"], scope, data, body):
                return
            forwarded = self._forward_author(conn, user, data, body)
            if forwarded is None:
                conn.close()
                return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
            reply = assistant_reply(body, user["age_band"])
            with conn:
                conn.execute(
                    "INSERT INTO messages (sender_id, recipient_id, body, created_at,"
                    " forwarded_author_id, forwarded_label) VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], partner["id"], body, now_iso(), *forwarded))
                cursor = conn.execute(
                    "INSERT INTO messages (sender_id, recipient_id, body,"
                    " created_at) VALUES (?, ?, ?, ?)",
                    (partner["id"], user["id"], reply, now_iso()))
                self._finish_message(conn, user["id"], scope, data, cursor.lastrowid)
            message_id = cursor.lastrowid
            conn.close()
            if self._wants_json():
                self._send_json({"ok": True, "id": message_id,
                                 "reply": reply}, HTTPStatus.CREATED)
            else:
                self._redirect(f"/messages/{quote(partner['username'])}")
            return
        if user["is_ai"] or partner["is_ai"]:
            conn.close()
            return self._error(
                "ШІ-персонажі не ведуть приватних розмов.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], partner["id"]):
            conn.close()
            return self._error("Спілкування з цим користувачем недоступне.",
                               HTTPStatus.FORBIDDEN)
        if {partner["age_band"], user["age_band"]} == {"18+", "13-15"}:
            conn.close()
            return self._error(
                "Приватне спілкування дорослого з дитиною 13–15 років"
                " недоступне.",
                HTTPStatus.FORBIDDEN)
        if (partner["age_band"] == "18+") != (user["age_band"] == "18+") \
                and not self._mutual_follow(conn, user["id"], partner["id"]):
            conn.close()
            return self._error(
                "Дорослий і неповнолітній спілкуються лише за взаємної підписки.",
                HTTPStatus.FORBIDDEN)
        scope = f"dm:{partner['id']}"
        if not self._claim_message(conn, user["id"], scope, data, body):
            return
        forwarded = self._forward_author(conn, user, data, body)
        if forwarded is None:
            conn.close()
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        reply_to = None
        original_author = None
        fragment = None
        try:
            candidate = int(data.get("reply_to") or 0)
        except (TypeError, ValueError):
            candidate = 0
        if 0 < candidate < 2**63:
            if not conn.in_transaction:
                conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT id, body, sender_id FROM messages WHERE id = ? AND"
                " ((sender_id = ? AND recipient_id = ?)"
                "  OR (sender_id = ? AND recipient_id = ?))",
                (candidate, user["id"], partner["id"],
                 partner["id"], user["id"])).fetchone()
            if (candidate <= chat_organization.state(conn, user["id"], partner["id"])[1]
                    or chat_organization.removed(conn, user["id"], candidate)):
                row = None
            reply_to = row["id"] if row else None
            if row:
                original_author = (user if row["sender_id"] == user["id"] else partner)["display_name"]
            fragment = quoted_part(data, row)
        silent = data.get("silent") is True
        on_visit = data.get("send_at") == "online"
        if on_visit and not self._mutual_follow(conn, user["id"], partner["id"]):
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        if on_visit and self.server.chat_presence(user["id"], partner["id"]):
            on_visit = False  # Already present, send immediately.
        if on_visit or data.get("send_at") not in (None, "online"):
            send_at = "online"
            if not on_visit:
                try:
                    due = datetime.fromisoformat(str(data["send_at"]))
                    if due.tzinfo is None:
                        raise ValueError
                    due = due.astimezone(timezone.utc)
                    now = datetime.now(timezone.utc)
                    if not now < due <= now + timedelta(days=365):
                        raise ValueError
                except (ValueError, OverflowError):
                    conn.close()
                    return self._error("Виберіть майбутній час у межах року.", HTTPStatus.BAD_REQUEST)
                send_at = due.isoformat(timespec="seconds")
            if not conn.in_transaction:
                conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT count(*) FROM scheduled_dms WHERE sender_id=?",
                            (user["id"],)).fetchone()[0] >= 100:
                conn.close()
                return self._error("Черга повідомлень заповнена.", HTTPStatus.CONFLICT)
            with conn:
                scheduled = conn.execute(
                    "INSERT INTO scheduled_dms(sender_id,recipient_id,body,reply_to_id,silent,send_at,quote_text)"
                    " VALUES (?,?,?,?,?,?,?)", (user["id"], partner["id"], body, reply_to, int(silent),
                                                send_at, fragment))
                self._finish_message(conn, user["id"], scope, data, scheduled.lastrowid, scheduled=True)
            conn.close()
            return self._send_json({"ok": True, "id": scheduled.lastrowid, "scheduled": True},
                                   HTTPStatus.CREATED)
        created = now_iso()
        with conn:
            cursor = conn.execute(
                "INSERT INTO messages (sender_id, recipient_id, body,"
                " reply_to_id, created_at, world_share, quote_text, forwarded_author_id, forwarded_label)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], partner["id"], body, reply_to, created, int(share_world), fragment, *forwarded))
            self._finish_message(conn, user["id"], scope, data, cursor.lastrowid)
            conn.execute("DELETE FROM typing_state WHERE user_id = ? AND partner_id = ?",
                         (user["id"], partner["id"]))
            if not silent:
                self._notify(conn, partner["id"], user["id"], "message",
                             message_id=cursor.lastrowid)
        message_id = cursor.lastrowid
        result = {"ok": True, "id": message_id}
        after = data.get("after")
        # Only advance the client cursor when this is the next row for this
        # pair. IDs from unrelated chats are interleaved and need no refresh.
        if type(after) is int and 0 <= after < message_id:
            gap = conn.execute(
                f"SELECT 1 FROM messages WHERE id > ? AND id < ? AND {chat_organization.VISIBLE}"
                " AND ((sender_id = ? AND recipient_id = ?)"
                " OR (sender_id = ? AND recipient_id = ?)) LIMIT 1",
                (after, message_id, user["id"], user["id"], partner["id"],
                 partner["id"], user["id"])).fetchone()
            if not gap:
                result["message"] = {"id": message_id, "mine": True, "body": body,
                                     "reply_to_id": reply_to, "quote_text": fragment, "world": share_world,
                                     "created_at": created}
                if original_author:
                    result["message"]["original_author"] = original_author
                if forwarded[1] is not None:
                    forward = {"id":message_id, "forwarded_author_id":forwarded[0], "forwarded_label":forwarded[1]}
                    result["message"].update(self._forward_captions(conn, user, [forward])[message_id])
        conn.close()
        self.server.wakeups.notify(partner["id"], b"m")
        if self._wants_json():
            self._send_json(result, HTTPStatus.CREATED)
        else:
            self._redirect(f"/messages/{quote(partner['username'])}")

    def action_chat_lock(self, action):
        ctx = self._authed_write()
        if not ctx:
            return
        conn, viewer, data = ctx
        try:
            uid, session = viewer["id"], self._chat_session(viewer)
            if not session or viewer["is_ai"]:
                return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
            if action == "close":
                with conn:
                    chat_lock.close(conn, session)
                return self._send_json({"ok": True})
            if action == "password":
                if not self._chat_password(viewer, data):
                    return
            elif self._rate_limited("chat_key", str(uid)):
                return
            if action == "options":
                keys = [r[0] for r in conn.execute("SELECT credential_id FROM passkeys WHERE user_id=?", (uid,))]
                if not keys:
                    return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
                nonce = chat_lock.challenge(self, conn, uid, session, "unlock")
                return self._send_json({"ok": True, "challenge": nonce, "rp_id": self._rp_id(), "allow": keys})
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                if action == "passkey" and not chat_lock.verify_key(self, conn, uid, session, data, now_iso()):
                    return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
                chat_lock.close(conn, session)
                granted = conn.execute("""INSERT INTO chat_unlocks(session_hash,user_id,expires)
                    SELECT s.token_hash,s.user_id,? FROM sessions s JOIN users u ON u.id=s.user_id
                    WHERE s.token_hash=? AND s.user_id=? AND s.expires_at>? AND u.password_hash=?""",
                    (int(time.time()) + chat_lock.LIFETIME, session, uid, now_iso(), viewer["password_hash"])).rowcount
            self._send_json({"ok": bool(granted)}, 200 if granted else HTTPStatus.FORBIDDEN)
        finally:
            conn.close()

    def action_organize_chat(self):
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, viewer, data = ctx
        uid = viewer["id"]
        target, kind = data.get("target"), data.get("kind")
        action, through = data.get("action"), data.get("through")
        try:
            if (type(target) is not int or not 0 < target < 2**63 or
                    kind not in ("direct", "group") or action not in ("show", "hide", "delete") or
                    (action == "delete" and (kind != "direct" or type(through) is not int
                                            or not 0 < through < 2**63))):
                return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                if kind == "direct" and (uid == target or not conn.execute(
                        f"SELECT 1 FROM users u WHERE u.id=:target AND {chat_spaces.CONTACT}",
                        {"target":target,"uid":uid}).fetchone()):
                    return self._send_json({"ok": False}, HTTPStatus.NOT_FOUND)
                if not self._chat_allowed(conn, viewer, kind, target):
                    return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
                previous = chat_organization.state(conn, uid, target)[1] if action == "delete" else None
                status = chat_organization.organize(conn, uid, target, kind, action, through)
                if status == 200 and action == "delete" and previous != through:
                    chat_four.close_pair(conn, uid, target)
                    chat_boards.close_pair(conn, uid, target)
                    watch_together.close_pair(conn, uid, target)
                if status == 200 and action == "hide":
                    chat_lock.close(conn, self._chat_session(viewer))
        finally:
            conn.close()
        if status == 200:
            self.server.wakeups.notify(uid, b"m")
        self._send_json({"ok": status == 200}, status)

    def action_chat_media(self, username):
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        mid, hidden = data.get("id"), data.get("hidden")
        try:
            if type(mid) is not int or not 0 < mid < 2**63 or not isinstance(hidden, bool):
                return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                peer = self._dm_partner(conn, user, username)
                if not peer:
                    return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
                if not chat_organization.set_media(conn, user["id"], peer["id"], mid, hidden):
                    return self._send_json({"ok": False}, HTTPStatus.NOT_FOUND)
        finally:
            conn.close()
        self._send_json({"ok": True, "hidden": hidden})

    def action_change_message(self, username: str, message_id: int, operation: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        partner = self._dm_partner(conn, user, username)
        if partner is None or (operation == "edit" and self._is_restricted(user)):
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        # Old clients can only remove their own messages for both people.
        # Never promote an unrecognised explicit scope to a wider deletion.
        scope = data.get("scope", "both")
        if operation == "delete" and scope not in ("me", "both"):
            conn.close()
            return self._error("Перевірте запит.", HTTPStatus.BAD_REQUEST)
        body = str(data.get("body") or "").strip()
        if operation == "edit" and not 1 <= len(body) <= LIMITS["message"]:
            conn.close()
            return self._error("Перевірте довжину повідомлення.", HTTPStatus.BAD_REQUEST)
        uid, pid = user["id"], partner["id"]
        conn.execute("BEGIN IMMEDIATE")
        if not self._chat_allowed(conn, user, "direct", pid):
            conn.close()
            return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
        if not chat_organization.state(conn, uid, pid)[1] < message_id < 2**63:
            conn.close()
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        msg = conn.execute(
            "SELECT * FROM messages WHERE id=? AND ((sender_id=? AND recipient_id=?)"
            " OR (sender_id=? AND recipient_id=?))", (message_id, uid, pid, pid, uid)).fetchone()
        if msg is None:
            conn.close()
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        private_delete = operation == "delete" and scope == "me"
        if chat_organization.removed(conn, uid, message_id):
            conn.close()
            if private_delete:
                return self._send_json({"ok": True, "id": message_id, "scope": scope})
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        if private_delete:
            with conn:
                chat_organization.remove_for_me(conn, uid, pid, message_id)
                conn.execute("UPDATE chat_boards SET status='closed',revision=revision+1"
                             " WHERE message_id=? AND status='active'", (message_id,))
                self._note_change(conn, uid, pid, message_id)
            conn.close()
            self.server.wakeups.notify(uid, b"m")
            return self._send_json({"ok": True, "id": message_id, "scope": scope})
        if operation == "save":
            saved = data.get("saved") is True
            with conn:
                conn.execute("INSERT OR IGNORE INTO message_saves(user_id,message_id) VALUES (?,?)"
                             if saved else "DELETE FROM message_saves WHERE user_id=? AND message_id=?",
                             (uid, message_id))
            conn.close()
            return self._send_json({"ok": True, "saved": saved})
        if operation == "delete":
            # Видалення — для будь-якого власного повідомлення, включно з
            # голосовими й вкладеннями: раніше спільна з редагуванням
            # перевірка дозволяла видаляти лише власний голий текст.
            if msg["sender_id"] != uid:
                conn.close()
                return self._error("Для обох можна видалити лише своє повідомлення.", HTTPStatus.FORBIDDEN)
        elif (msg["sender_id"] != uid or msg["voice_name"] or msg["attach_name"] or msg["world_share"]
              or msg["forwarded_label"] is not None
              or conn.execute("SELECT 1 FROM pearl_duels WHERE message_id=?", (message_id,)).fetchone()
              or conn.execute("SELECT 1 FROM chat_four WHERE message_id=?", (message_id,)).fetchone()
              or conn.execute("SELECT 1 FROM chat_boards WHERE message_id=?", (message_id,)).fetchone()):
            conn.close()
            return self._error("Можна змінювати лише власний текст.", HTTPStatus.FORBIDDEN)
        with conn:
            if operation == "delete":
                self._remove_message(conn, msg)
            else:
                self._clear_quotes(conn, message_id)
                conn.execute("DELETE FROM dm_apple_cues WHERE message_id=?", (message_id,))
                conn.execute("DELETE FROM dm_together WHERE message_id=?", (message_id,))
                conn.execute("UPDATE messages SET body=?, edited_at=? WHERE id=?",
                             (body, now_iso(), message_id))
                self._note_change(conn, uid, pid, message_id)
        conn.close()
        if operation == "delete" and msg["attach_kind"] == "circle":
            self._remove_media_file(msg["attach_name"])
        if operation == "delete" and msg["attach_kind"] == "music":
            self._remove_media_file(msg["voice_name"])
        self.server.wakeups.notify(pid, b"m")
        if operation == "delete":
            self.server.wakeups.notify(uid, b"m")
            return self._send_json({"ok": True, "id": message_id, "scope": scope})
        self._send_json({"ok": True, "id": message_id})

    @staticmethod
    def action_pin_message(self, username: str, message_id: int) -> None:
        """Закріпити одне повідомлення розмови; лише учасники пари."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        partner = self._dm_partner(conn, user, username)
        if partner is None:
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        conn.execute("BEGIN IMMEDIATE")
        if (not chat_organization.state(conn, user["id"], partner["id"])[1] < message_id < 2**63
                or chat_organization.removed(conn, user["id"], message_id)):
            conn.close()
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        msg = conn.execute(
            "SELECT id, pinned FROM messages WHERE id = ? AND"
            " ((sender_id = ? AND recipient_id = ?)"
            "  OR (sender_id = ? AND recipient_id = ?))",
            (message_id, user["id"], partner["id"],
             partner["id"], user["id"])).fetchone()
        if msg is None:
            conn.close()
            return self._error("Повідомлення не знайдено.",
                               HTTPStatus.NOT_FOUND)
        with conn:
            for old in conn.execute(
                    "SELECT id FROM messages WHERE pinned=1 AND ((sender_id=? AND recipient_id=?)"
                    " OR (sender_id=? AND recipient_id=?))",
                    (user["id"], partner["id"], partner["id"], user["id"])):
                self._note_change(conn, user["id"], partner["id"], old["id"])
            self._note_change(conn, user["id"], partner["id"], message_id)
            conn.execute(
                "UPDATE messages SET pinned = 0 WHERE pinned = 1 AND ("
                " (sender_id = ? AND recipient_id = ?)"
                " OR (sender_id = ? AND recipient_id = ?))",
                (user["id"], partner["id"], partner["id"], user["id"]))
            if not msg["pinned"]:
                conn.execute(
                    "UPDATE messages SET pinned = 1 WHERE id = ?",
                    (message_id,))
        conn.close()
        self.server.wakeups.notify(partner["id"], b"m")
        if self._wants_json():
            self._send_json({"ok": True, "pinned": not msg["pinned"]})
        else:
            self._back(f"/messages/{quote(username)}#msg-{message_id}")
