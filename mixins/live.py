"""Live rooms, guests, gifts methods."""

class LiveMixin:
    """Live streaming, guests, gifts."""

    def page_live_room(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            host = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if host is None:
                return self._error("Користувача не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if viewer is not None and self._block_between(
                    conn, viewer["id"], host["id"]):
                return self._error("Ефір недоступний.",
                                   HTTPStatus.FORBIDDEN)
            # Ефір дорослого: неповнолітній не читає кімнату й чат,
            # приватний хост — лише підписникам/власнику.
            if host["age_band"] != "18+" or (
                    viewer is not None
                    and viewer["age_band"] != "18+"
                    and viewer["id"] != host["id"]) or (
                    host["banned_until"]
                    and host["banned_until"] > now_iso()
                    and (viewer is None or viewer["id"] != host["id"])) or (
                    host["is_private"] and (viewer is None or (
                        viewer["id"] != host["id"] and not conn.execute(
                            "SELECT 1 FROM follows WHERE follower_id = ?"
                            " AND following_id = ?",
                            (viewer["id"], host["id"])).fetchone()))):
                return self._error("Ефір недоступний.",
                                   HTTPStatus.NOT_FOUND)
            live = conn.execute(
                "SELECT * FROM live_sessions WHERE host_id = ?"
                " AND ended_at IS NULL ORDER BY id DESC LIMIT 1",
                (host["id"],)).fetchone()
            chat = []
            if live is not None:
                chat = conn.execute(
                    """
                    SELECT c.*, u.username, u.display_name
                    FROM live_chat c JOIN users u ON u.id = c.user_id
                    WHERE c.live_id = ? ORDER BY c.id DESC LIMIT 50
                    """, (live["id"],)).fetchall()[::-1]
        config_json = esc(json.dumps(avatar_config_of(host)))
        if live is None:
            content = f"""
            <section class="card empty">
              <h1>{esc(host["display_name"])} зараз не в ефірі</h1>
              <p><a class="btn btn-primary" href="/live">{self._p('До списку ефірів')}</a>
                 <a class="btn btn-secondary" href="/profile/{quote(host["username"])}">Профіль</a></p>
            </section>"""
            return self._send_html(self._page("Ефір", content, viewer))
        chat_items = "".join(
            f'<div class="live-chat-item"><strong>{esc(m["display_name"])}</strong> '
            f'{linkify_hashtags(m["body"])}</div>' for m in chat) or (
            '<p class="muted">Чат поки тихий — привітайтеся!</p>')
        report_live = ""
        if viewer is not None and viewer["id"] != host["id"]:
            report_live = self._report_form(
                viewer, "live", live["id"], "Поскаржитися на ефір")
        chat_form = ""
        if viewer is not None:
            chat_form = f"""
            <form method="post" action="/live/{live["id"]}/chat" class="comment-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <input type="text" name="body" maxlength="280" required
                     placeholder="Повідомлення в чат ефіру" aria-label="Чат ефіру">
              <button type="submit" class="btn btn-primary">{self._p('Надіслати')}</button>
            </form>
            <p><a class="btn btn-secondary" href="/profile/{quote(host["username"])}">
               Подарувати подарунок ведучому</a></p>"""
        content = f"""
        <h1><span class="live-dot" aria-hidden="true"></span> {esc(live["title"] or host["display_name"])}{self._ai_badge(host)}</h1>
        {'<p class="ai-label">' + icon("sparkles") + ' Ефір ШІ-персонажа, не реальної людини. ' + esc(host["ai_disclosure"]) + '</p>' if host["is_ai"] else ""}
        <section class="card live-room" data-live-viewer="{esc(viewer['username']) if viewer else ''}" data-live-public="{int(not host['is_private'])}" data-live-session="{live['id']}"{' data-sfu="1"' if self._livekit_config() and not host["is_ai"] else ""}>
          <canvas class="avatar-3d avatar-3d-large" width="420" height="500"
                  data-avatar-3d="{config_json}" data-avatar-hero="1"
                  role="img" aria-label="3D-аватар ведучого {esc(host["display_name"])}"></canvas>
          <p class="muted">Ведучий: <a href="/profile/{quote(host["username"])}">
             {esc(host["display_name"])}</a> · з {esc(format_datetime(live["started_at"]))}</p>
        </section>
        <section class="card">
          <h2>{self._p('Чат ефіру')}</h2>
          <div class="live-chat" aria-live="polite">{chat_items}</div>
          {chat_form}
            {report_live}
        </section>"""
        self._send_html(self._page(live["title"] or "Ефір", content, viewer))

    def page_live_list(self) -> None:
        refresh = self.query.get("directory") == ["1"] and self._wants_json()
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            lives = conn.execute(
                """
                SELECT l.*, u.username, u.display_name, u.avatar_config, u.is_ai AS author_is_ai,
                       (SELECT COUNT(*) FROM live_chat c WHERE c.live_id = l.id)
                           AS chat_count
                FROM live_sessions l JOIN users u ON u.id = l.host_id
                WHERE l.ended_at IS NULL
                  AND u.age_band = '18+'
                  AND (u.banned_until IS NULL OR u.banned_until <= ?)
                  AND (? = 1)
                  AND (u.is_private = 0 OR l.host_id = ?
                       OR EXISTS(SELECT 1 FROM follows f
                                 WHERE f.follower_id = ?
                                   AND f.following_id = l.host_id))
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = l.host_id)
                      OR (b.blocker_id = l.host_id AND b.blocked_id = ?))
                ORDER BY l.id DESC LIMIT 50
                """, (now_iso(),
                      1 if viewer is None
                      or viewer["age_band"] == "18+" else 0,
                      viewer["id"] if viewer else 0,
                      viewer["id"] if viewer else 0,
                      viewer["id"] if viewer else 0,
                      viewer["id"] if viewer else 0)).fetchall()
            my_live = None
            if viewer is not None and not refresh:
                my_live = conn.execute(
                    "SELECT * FROM live_sessions WHERE host_id = ?"
                    " AND ended_at IS NULL ORDER BY id DESC LIMIT 1",
                    (viewer["id"],)).fetchone()
            self._picture_urls(conn, viewer["id"] if viewer else 0, [p["username"] for p in lives])
            portraits = self._public_portraits(conn, lives)
        uk = self._language(viewer) == "uk"
        audience = viewer["username"] if viewer else ""
        count_label = f'{len(lives)} {self._p("в ефірі")}'

        def room_label(live):
            count = live["chat_count"]
            if uk:
                unit = plural_uk(count, ("повідомлення", "повідомлення", "повідомлень")) + " у чаті"
            else:
                unit = "chat message" if count == 1 else "chat messages"
            label = [live["display_name"], f'@{live["username"]} · {count} {unit}']
            if live["title"] and live["title"] != live["display_name"]:
                label.insert(0, live["title"])
            if live["author_is_ai"]:
                label.append("ШІ" if uk else "AI")
            return esc(", ".join(label))

        ring_row = "" if refresh else "".join(
            f'<a class="live-ring" href="/live/{quote(live["username"])}">'
            f'<span class="ring ring-live">{self._mini_avatar(live)}</span>'
            f'<span>{esc(live["display_name"])}</span></a>'
            for live in lives[:12])
        items = "".join(
            f'<article class="person-card live-card" data-room="{live["id"]}">'
            f'<a class="person-photo" href="/live/{quote(live["username"])}" '
            f'aria-label="{room_label(live)}">'
            f'<canvas width="432" height="540" '
            f'{self._picture_attrs(live["username"])}'
            f'data-studio-preview="{portraits.get(live["username"], 0)}" '
            f'data-initials="{esc(initials(live["display_name"], live["username"]))}" '
            f'aria-hidden="true"></canvas>'
            f'<span class="live-badge">LIVE</span>'
            f'<span class="person-overlay">'
            f'<span class="author-name">{esc(live["title"] or live["display_name"])}</span>'
            f'{self._ai_badge(live)}'
            f'<span class="person-sub">@{esc(live["username"])}</span></span>'
            f'<span class="live-chat-count" aria-hidden="true">{live["chat_count"]}</span></a></article>'
            for live in lives) or (
            '<section class="card empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            f'<p>{"Зараз немає ефірів спільноти Orysa" if uk else "No Orysa community streams right now"}</p></section>')
        # Hash only the already filtered public-facing cards. No member controls,
        # private room details or session tokens are part of a directory refresh.
        revision = hashlib.blake2b(items.encode("utf-8"), digest_size=12).hexdigest()
        if refresh:
            if self.headers.get("X-Orysa-Live") == revision:
                return self._send_json({"revision": revision, "viewer": audience})
            return self._send_json({"revision": revision, "viewer": audience,
                                    "items": items, "label": count_label})
        # Fragment links reveal the existing POST form even before scripts load.
        # Merely opening the panel must never start a session or request media.
        launch = ""
        if viewer and (viewer["age_band"] == "18+" or my_live):
            action = (("Мій ефір" if uk else "My live") if my_live
                      else ("+ Ефір" if uk else "+ Go live"))
            launch = (f'<a class="btn btn-primary live-open" href="#new-live" '
                      f'aria-controls="new-live">{action}</a>')
            heading = action if my_live else self._p('Почати свій ефір')
            panel_header = (f'<div class="live-setup-head"><h2 id="live-setup-title">{heading}</h2>'
                            f'<a href="#live-directory" class="live-collapse" '
                            f'aria-label="{"Закрити" if uk else "Close"}">×</a></div>')
        if viewer is None:
            controls = f"""
        <section class="card" id="new-live" tabindex="-1">
          <a class="btn btn-primary" href="/login">{"Увійти, щоб почати ефір" if uk else "Sign in to go live"}</a>
        </section>"""
        elif viewer["age_band"] != "18+" and my_live is None:
            controls = f"""
        <section class="card" id="new-live" tabindex="-1">
          <p>{"Вести прямі ефіри можна з 18 років." if uk else "You must be 18 or older to go live."}</p>
        </section>"""
        elif my_live is None:
            if viewer["is_private"] and not self._livekit_config():
                hint = ("У приватному профілі доступні аватар і чат. Для відео потрібен публічний профіль."
                        if uk else "Private profiles can use an avatar and chat. Video requires a public profile.")
            else:
                hint = ("Ефір почнеться з аватаром. Камеру й мікрофон можна ввімкнути окремо в кімнаті."
                        if uk else "You’ll go live with your avatar. Turn on the camera and mic separately in the room.")
            controls = f"""
        <section class="card live-setup" id="new-live" tabindex="-1" aria-labelledby="live-setup-title">
          {panel_header}
          <form method="post" action="/live/start" class="form" aria-describedby="live-hint">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>{"Назва ефіру" if uk else "Stream title"}
              <input type="text" name="title" maxlength="80"
                     placeholder="{"Показую новий образ" if uk else "Showing my new look"}">
            </label>
            <p class="muted" id="live-hint">{hint}</p>
            <button type="submit" class="btn btn-primary">{icon('bolt')} {self._p('У ефір')}</button>
          </form>
        </section>"""
        else:
            controls = f"""
        <section class="card live-setup" id="new-live" tabindex="-1" aria-labelledby="live-setup-title">
          {panel_header}
          <p><strong>{esc(my_live["title"] or viewer["display_name"])}</strong></p>
          <p><a class="btn btn-primary" href="/live/{quote(viewer["username"])}">До моєї кімнати</a></p>
          <form method="post" action="/live/stop">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <button type="submit" class="btn btn-secondary">{self._p('Завершити ефір')}</button>
          </form>
        </section>"""
        content = f"""
        <div class="screen-head live-directory-head" id="live-directory"><h1>{"Ефіри" if uk else "Live"}</h1>
          <span class="balance-pill">{icon("sparkles", "icon")}<span data-live-total role="status">{count_label}</span></span>
          {launch}
        </div>
        <nav class="live-switch" aria-label="{"Огляд" if uk else "Explore"}">
          <a href="/?feed=news">{"Новини" if uk else "News"}</a>
          <a href="/watch">{"Відео" if uk else "Videos"}</a>
          <a href="/live" aria-current="page">{"Ефіри" if uk else "Live"}</a>
        </nav>
        {controls}
        {f'<nav class="live-rings" aria-label="Live">{ring_row}</nav>' if ring_row else ''}
        <section class="discover-grid live-grid" data-revision="{revision}" data-viewer="{esc(audience)}">{items}</section>
        <section class="channel-live" aria-labelledby="broadcasts">
          <h2 id="broadcasts">{"Трансляції" if uk else "Broadcasts"} <small>YouTube</small></h2>
          <div class="broadcast-list"></div>
          <noscript>YouTube</noscript>
        </section>
        <section class="live-public">
          <h2>{"Канали та розклад" if uk else "Channels and schedules"}</h2>
          <a href="https://www.youtube.com/@SuspilneNews/streams" target="_blank" rel="noopener noreferrer external">
            {icon('video')}<span><strong>{"Суспільне Новини" if uk else "Suspilne News"}</strong>
            <small>{"Трансляції на YouTube" if uk else "Streams on YouTube"}</small></span></a>
          <a href="https://www.nasa.gov/live/" target="_blank" rel="noopener noreferrer external">
            {icon('globe')}<span><strong>NASA Live</strong>
            <small>{"Розклад космічних подій" if uk else "Space events schedule"}</small></span></a>
        </section>"""
        self._send_html(self._page("Ефіри", content, viewer))


    def action_send_gift(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        username = str(data.get("username") or "").strip().lstrip("@")
        message = str(data.get("message") or "").strip()[:200]
        rarity = ITEM_RARITY.get(field, {}).get(value)
        if rarity is None or rarity == "common":
            conn.close()
            return self._error(
                "Дарувати можна лише рідкісні, епічні або легендарні речі.",
                HTTPStatus.BAD_REQUEST)
        if conn.execute(
                "SELECT 1 FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " WHERE i.owner_id = ? AND e.field = ? AND e.value = ?",
                (user["id"], field, value)).fetchone():
            conn.close()
            return self._error(
                "Тиражні речі передаються лише через маркетплейс,"
                " щоб серійник не дублювався.",
                HTTPStatus.BAD_REQUEST)
        recipient = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username,)).fetchone()
        if recipient is None:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if recipient["id"] == user["id"]:
            conn.close()
            return self._error("Не можна дарувати собі.",
                               HTTPStatus.BAD_REQUEST)
        if recipient["age_band"] != "18+" or recipient["is_ai"]:
            conn.close()
            return self._error(
                "Подарунки з монетами — лише дорослим людям.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], recipient["id"]):
            conn.close()
            return self._error("Подарунок цьому користувачу недоступний.",
                               HTTPStatus.FORBIDDEN)
        owned = owned_items(conn, user["id"])
        if (field, value) not in owned:
            conn.close()
            return self._error("Цієї речі немає у вашій колекції.",
                               HTTPStatus.FORBIDDEN)
        if (field, value) in owned_items(conn, recipient["id"]):
            conn.close()
            return self._error(
                "У цього користувача вже є така річ.",
                HTTPStatus.BAD_REQUEST)
        label = dict(AVATAR_OPTIONS[field])[value]
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "DELETE FROM inventory WHERE user_id = ? AND field = ?"
                    " AND value = ?", (user["id"], field, value))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO inventory (user_id, field, value, source,"
                    " acquired_at) VALUES (?, ?, ?, 'gift', ?)",
                    (recipient["id"], field, value, now_iso()))
                conn.execute(
                    "INSERT INTO gifts (sender_id, recipient_id, field, value,"
                    " message, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], field, value, message,
                     now_iso()))
                # Якщо річ була вдягнена — повертаємо базовий варіант.
                reset_equipped_item(conn, user["id"], field, value)
                self._notify(conn, recipient["id"], user["id"], "gift")
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error(
                "Річ уже передано або отримувач її має.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "gift": label,
                             "recipient": recipient["username"]})
        else:
            self._redirect("/collections")

    def action_create_gift_link(self) -> None:
        """Подарунок людині поза Orysa: річ в ескроу, посилання на 30 днів."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        message = str(data.get("message") or "").strip()[:200]
        rarity = ITEM_RARITY.get(field, {}).get(value)
        if rarity is None or rarity == "common":
            conn.close()
            return self._error(
                "Дарувати можна лише рідкісні, епічні або легендарні речі.",
                HTTPStatus.BAD_REQUEST)
        if conn.execute(
                "SELECT 1 FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " WHERE i.owner_id = ? AND e.field = ? AND e.value = ?",
                (user["id"], field, value)).fetchone():
            conn.close()
            return self._error(
                "Тиражні речі передаються лише через маркетплейс,"
                " щоб серійник не дублювався.",
                HTTPStatus.BAD_REQUEST)
        token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=30)).isoformat(timespec="seconds")
        try:
            with immediate(conn):
                cur = conn.execute(
                    "DELETE FROM inventory WHERE user_id = ? AND field = ?"
                    " AND value = ?", (user["id"], field, value))
                if cur.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO gift_tickets (sender_id, token_hash, field,"
                    " value, message, created_at, expires_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], _token_hash(token), field, value, message,
                     now_iso(), expires))
                reset_equipped_item(conn, user["id"], field, value)
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Цієї речі немає у вашій колекції.",
                               HTTPStatus.FORBIDDEN)
        conn.close()
        url = f"/gift/{token}"
        if self._wants_json():
            return self._send_json({"ok": True, "url": url,
                                    "expires_at": expires})
        label = dict(AVATAR_OPTIONS[field])[value]
        content = f"""
        <section class="card empty">
          <span class="item-icon">{icon('gift')}</span>
          <h1>{self._p('Подарунок готовий')}</h1>
          <p><strong>{esc(label)}</strong> чекає в ескроу 30 днів.
             Надішліть посилання людині — вона забере річ після
             реєстрації. Не забере — річ повернеться вам.</p>
          <input type="text" readonly value="{esc(url)}"
                 aria-label="Посилання-подарунок"
                 data-select-on-click>
          <p><a class="btn btn-primary" href="{esc(url)}">
             {self._p('Відкрити подарунок')}</a>
             <a class="btn" href="/collections">{self._p('Колекції')}</a></p>
        </section>"""
        self._send_html(self._page("Подарунок готовий", content, user))

    def action_gift_ticket(self, token: str, verb: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        row = self._gift_ticket(conn, token)
        if (row is None or row["claimed_at"] or row["returned_at"] or
                (verb != "cancel" and _retired_scene(row))):
            conn.close()
            return self._error("Подарунок уже недоступний.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                if verb == "cancel":
                    if row["sender_id"] != user["id"]:
                        raise _RaceLost
                    cur = conn.execute(
                        "UPDATE gift_tickets SET returned_at = ?"
                        " WHERE id = ? AND claimed_at IS NULL"
                        " AND returned_at IS NULL",
                        (now_iso(), row["id"]))
                    if cur.rowcount != 1:
                        raise _RaceLost
                    conn.execute(
                        "INSERT OR IGNORE INTO inventory"
                        " (user_id, field, value, source, acquired_at)"
                        " VALUES (?, ?, ?, 'gift-return', ?)",
                        (user["id"], row["field"], row["value"], now_iso()))
                else:
                    if row["sender_id"] == user["id"]:
                        raise _RaceLost
                    if self._block_between(conn, user["id"],
                                           row["sender_id"]):
                        raise _RaceLost
                    if (row["field"], row["value"]) in owned_items(
                            conn, user["id"]):
                        raise _RaceLost
                    cur = conn.execute(
                        "UPDATE gift_tickets SET claimed_by = ?,"
                        " claimed_at = ? WHERE id = ?"
                        " AND claimed_at IS NULL AND returned_at IS NULL",
                        (user["id"], now_iso(), row["id"]))
                    if cur.rowcount != 1:
                        raise _RaceLost
                    conn.execute(
                        "INSERT INTO inventory (user_id, field, value,"
                        " source, acquired_at) VALUES (?, ?, ?, 'gift', ?)",
                        (user["id"], row["field"], row["value"], now_iso()))
                    conn.execute(
                        "INSERT INTO gifts (sender_id, recipient_id, field,"
                        " value, message, created_at)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (row["sender_id"], user["id"], row["field"],
                         row["value"], row["message"], now_iso()))
                    self._notify(conn, row["sender_id"], user["id"], "gift")
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Подарунок уже недоступний.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "verb": verb})
        self._redirect("/collections")

    def action_send_animated_gift(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        gift_key = str(data.get("gift_key") or "")
        if self._idem_seen(conn, user["id"], data):
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect(f"/profile/{quote(username)}")
        gift = GIFT_CATALOG.get(gift_key)
        if gift is None:
            conn.close()
            return self._error("Подарунок не знайдено в каталозі.",
                               HTTPStatus.BAD_REQUEST)
        recipient = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username,)).fetchone()
        if recipient is None:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if recipient["id"] == user["id"]:
            conn.close()
            return self._error("Не можна дарувати собі.",
                               HTTPStatus.BAD_REQUEST)
        if recipient["age_band"] != "18+" or recipient["is_ai"]:
            conn.close()
            return self._error(
                "Подарунки з монетами — лише дорослим людям.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], recipient["id"]):
            conn.close()
            return self._error("Подарунок цьому користувачу недоступний.",
                               HTTPStatus.FORBIDDEN)
        price = gift["price"]
        balance = coin_balance(conn, user["id"])
        if balance < price:
            conn.close()
            return self._error(
                f"Не вистачає монет: треба {price}, у вас {balance}. "
                "Монети заробляються активністю та місіями.",
                HTTPStatus.BAD_REQUEST)
        message = str(data.get("message") or "").strip()[:200]
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data)
                cursor = conn.execute(
                    "UPDATE wallets SET balance = balance - ?"
                    " WHERE user_id = ? AND balance >= ?",
                    (price, user["id"], price))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO coin_transactions (user_id, amount, reason,"
                    " created_at) VALUES (?, ?, 'gift', ?)",
                    (user["id"], -price, now_iso()))
                cursor = conn.execute(
                    "INSERT INTO animated_gifts (sender_id, recipient_id,"
                    " gift_key, message, created_at) VALUES (?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], gift_key, message, now_iso()))
                author_share = creator_share(price)
                conn.execute(
                    "INSERT INTO gift_ledger (sender_id, recipient_id,"
                    " gift_key, coins, author_share, platform_share,"
                    " created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], gift_key, price,
                     author_share, price - author_share, now_iso()))
                if author_share:
                    conn.execute(
                        "INSERT INTO wallets (user_id, balance)"
                        " VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET"
                        " balance = balance + excluded.balance",
                        (recipient["id"], author_share))
                    conn.execute(
                        "INSERT INTO coin_transactions (user_id, amount,"
                        " reason, created_at) VALUES (?, ?, 'gift_income', ?)",
                        (recipient["id"], author_share, now_iso()))
                self._notify(conn, recipient["id"], user["id"], "gift")
        except _IdemReplay:
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect(f"/profile/{quote(recipient['username'])}")
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Не вистачає монет.",
                               HTTPStatus.BAD_REQUEST)
        gift_id = cursor.lastrowid
        new_balance = coin_balance(conn, user["id"])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": gift_id, "gift": gift["label"],
                             "emoji": gift["emoji"], "price": price,
                             "balance": new_balance}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/profile/{quote(recipient['username'])}")



    # -- Міграція аудиторій: чесний імпорт, картка образу, крос-постинг -----
    def action_live_start(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if user["age_band"] != "18+":
            conn.close()
            return self._error("Вести ефіри можуть лише дорослі.",
                               HTTPStatus.FORBIDDEN)
        title = str(data.get("title") or "").strip()[:80]
        with conn:
            conn.execute(
                "UPDATE live_sessions SET ended_at = ?"
                " WHERE host_id = ? AND ended_at IS NULL",
                (now_iso(), user["id"]))
            cursor = conn.execute(
                "INSERT INTO live_sessions (host_id, title, started_at)"
                " VALUES (?, ?, ?)", (user["id"], title, now_iso()))
        live_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": live_id, "live": True},
                            HTTPStatus.CREATED)
        else:
            self._redirect(f"/live/{quote(user['username'])}")

    def action_live_stop(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            conn.execute(
                "UPDATE live_sessions SET ended_at = ?"
                " WHERE host_id = ? AND ended_at IS NULL",
                (now_iso(), user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "live": False})
        else:
            self._redirect("/live")

    def action_live_chat(self, live_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        body = str(data.get("body") or "").strip()
        live = conn.execute(
            "SELECT * FROM live_sessions WHERE id = ? AND ended_at IS NULL",
            (live_id,)).fetchone()
        if live is None:
            conn.close()
            return self._error("Ефір уже завершено.", HTTPStatus.NOT_FOUND)
        if not body or len(body) > 280:
            conn.close()
            return self._error("Повідомлення — від 1 до 280 символів.",
                               HTTPStatus.BAD_REQUEST)
        host = conn.execute(
            "SELECT age_band, is_private FROM users WHERE id = ?",
            (live["host_id"],)).fetchone()
        if host is not None and host["is_private"] \
                and user["id"] != live["host_id"] and not conn.execute(
                    "SELECT 1 FROM follows WHERE follower_id = ?"
                    " AND following_id = ?",
                    (user["id"], live["host_id"])).fetchone():
            conn.close()
            return self._error("Чат недоступний.", HTTPStatus.NOT_FOUND)
        if host is not None and (host["age_band"] == "18+") != \
                (user["age_band"] == "18+"):
            conn.close()
            return self._error("Чат ефіру недоступний за віком.",
                               HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], live["host_id"]):
            conn.close()
            return self._error("Чат недоступний.", HTTPStatus.FORBIDDEN)
        with conn:
            cursor = conn.execute(
                "INSERT INTO live_chat (live_id, user_id, body, created_at)"
                " VALUES (?, ?, ?, ?)",
                (live_id, user["id"], body, now_iso()))
        message_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": message_id},
                            HTTPStatus.CREATED)
        else:
            self._back("/live")

    def action_live_token(self, live_id: int) -> None:
        """Токен LiveKit для ефіру: ведучий публікує, глядач лише дивиться.

        Доступ той самий, що й до чату: приватний ефір лише для
        підписників, розділення за віком, блокування. Без LIVEKIT_* —
        404, і клієнт лишається на прямому WebRTC."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        live = conn.execute(
            "SELECT l.*, h.age_band AS host_age, h.is_private AS host_private,"
            " h.is_ai AS host_ai FROM live_sessions l"
            " JOIN users h ON h.id = l.host_id"
            " WHERE l.id = ? AND l.ended_at IS NULL", (live_id,)).fetchone()
        is_host = live is not None and live["host_id"] == user["id"]
        denied = None
        if live is None:
            denied = ("Ефір уже завершено.", HTTPStatus.NOT_FOUND)
        elif live["host_ai"]:
            denied = ("Відео для цього ефіру недоступне.", HTTPStatus.NOT_FOUND)
        elif not is_host:
            if live["host_private"] and not conn.execute(
                    "SELECT 1 FROM follows WHERE follower_id = ?"
                    " AND following_id = ?",
                    (user["id"], live["host_id"])).fetchone():
                denied = ("Ефір недоступний.", HTTPStatus.NOT_FOUND)
            elif (live["host_age"] == "18+") != (user["age_band"] == "18+"):
                denied = ("Ефір недоступний за віком.", HTTPStatus.FORBIDDEN)
            elif self._block_between(conn, user["id"], live["host_id"]):
                denied = ("Ефір недоступний.", HTTPStatus.FORBIDDEN)
        elif user["age_band"] != "18+":
            denied = ("Вести ефіри можуть лише дорослі.", HTTPStatus.FORBIDDEN)
        conn.close()
        if denied:
            return self._error(*denied)
        sfu = self._livekit_token(
            None, user, is_host, room_name=f"orysa-live-{live_id}",
            publish_data=False)
        if sfu is None:
            return self._error("Відеосервер не налаштований.",
                               HTTPStatus.NOT_FOUND)
        sfu["publish"] = is_host
        self._send_json(sfu)

    def action_live_signal_send(self) -> None:
        """WebRTC-сигналізація: offer/answer/ice між користувачами."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        kind = str(data.get("kind") or "")
        payload = data.get("payload")
        recipient_name = str(data.get("to") or "").strip().lstrip("@")
        if kind not in ("offer", "answer", "ice") or payload is None:
            conn.close()
            return self._error("Некоректний сигнал.", HTTPStatus.BAD_REQUEST)
        payload_text = json.dumps(payload)
        if len(payload_text) > 20000:
            conn.close()
            return self._error("Сигнал завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        recipient = conn.execute(
            "SELECT id, age_band, is_private FROM users"
            " WHERE username = ? COLLATE NOCASE",
            (recipient_name,)).fetchone()
        if user["age_band"] != "18+" or (
                recipient is not None
                and recipient["age_band"] != "18+"):
            conn.close()
            return self._error("Сигнал недоступний.", HTTPStatus.FORBIDDEN)
        if recipient is None or recipient["id"] == user["id"]:
            conn.close()
            return self._error("Отримувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], recipient["id"]):
            conn.close()
            return self._error("Сигнал недоступний.", HTTPStatus.FORBIDDEN)
        if recipient["is_private"] and not conn.execute(
                "SELECT 1 FROM follows WHERE follower_id = ?"
                " AND following_id = ?",
                (user["id"], recipient["id"])).fetchone() and not conn.execute(
                "SELECT 1 FROM live_sessions WHERE ended_at IS NULL"
                " AND host_id = ?", (user["id"],)).fetchone():
            conn.close()
            return self._error("Сигнал недоступний.", HTTPStatus.NOT_FOUND)
        active = conn.execute(
            "SELECT 1 FROM live_sessions WHERE ended_at IS NULL"
            " AND host_id IN (?, ?) LIMIT 1",
            (user["id"], recipient["id"])).fetchone()
        if active is None:
            conn.close()
            return self._error("Немає активного ефіру для сигналізації.",
                               HTTPStatus.NOT_FOUND)
        with conn:
            cursor = conn.execute(
                "INSERT INTO webrtc_signals (sender_id, recipient_id, kind,"
                " payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (user["id"], recipient["id"], kind, payload_text, now_iso()))
        signal_id = cursor.lastrowid
        conn.close()
        self._send_json({"ok": True, "id": signal_id}, HTTPStatus.CREATED)

