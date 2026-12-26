"""People, connections, follow methods."""

class PeopleMixin:
    """People directory, connections, follow/block."""

    def page_people(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        query_text = query_text.removeprefix("@")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            viewer_id = viewer["id"] if viewer else 0
            like = like_pattern(query_text)
            vis_sql, vis_params = self._people_visibility(viewer)
            people = conn.execute(
                f"""
                SELECT u.id, u.username, u.display_name, u.bio, u.is_ai,
                       u.avatar_config, u.created_at,
                       u.follower_count AS follower_count,
                       EXISTS(SELECT 1 FROM follows f
                              WHERE f.follower_id = ? AND f.following_id = u.id)
                           AS is_following
                FROM users u
                WHERE (? = '' OR u.username LIKE ? ESCAPE '\\'
                       OR ulower(u.display_name) LIKE ulower(?) ESCAPE '\\')
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = u.id)
                      OR (b.blocker_id = u.id AND b.blocked_id = ?))
                  AND (? <> '' OR u.id <> ?)
                  AND {vis_sql}
                ORDER BY (u.created_at >= date('now', '-7 days')) DESC,
                         follower_count DESC, u.id DESC
                LIMIT 100
                """,
                (viewer_id, query_text, like, like, viewer_id, viewer_id,
                 query_text, viewer_id, *vis_params),
            ).fetchall()
            self._picture_urls(conn, viewer_id, [p["username"] for p in people])
            portraits = self._public_portraits(conn, people)
        items = []
        lang = self._language(viewer)
        for person in people:
            followers = person["follower_count"]
            items.append(f"""
            <article class="person-card">
              <a class="person-photo hue-{sum(person["username"].encode()) % 6}" href="/profile/{quote(person["username"])}"
                 aria-label="{esc(person["display_name"])}">
                <canvas width="432" height="540" {self._picture_attrs(person["username"])}
                        data-studio-preview="{portraits.get(person["username"], 0)}"
                        data-initials="{esc(initials(person["display_name"], person["username"]))}"
                        aria-hidden="true"></canvas>
                <span class="person-overlay">
                  <span class="author-name">{esc(person["display_name"])}</span>{self._ai_badge(person)}
                  <span class="person-sub">@{esc(person["username"])} ·
                    {followers} {esc(i18n.plural_word(lang, followers, "followers"))}</span>
                  {f'<span class="person-bio">{esc(person["bio"])}</span>' if person["bio"] else ""}
                </span>
              </a>
              {self._follow_button(viewer, person, bool(person["is_following"]))}
            </article>""")
        packs = ""
        if viewer is not None and not query_text:
            pack_defs = (("creators", "Творці образів"),
                         ("video", "Відео й танці"),
                         ("communities", "Лідери спільнот"))
            packs = ('<section class="starter-packs" aria-label="Добірки">'
                     + "".join(
                         f'<form method="post" class="pack-card" '
                         f'action="/people/starter-pack/{key}">'
                         f'<input type="hidden" name="csrf_token" '
                         f'value="{esc(viewer["csrf_token"])}">'
                         f'<strong>{self._p(label)}</strong>'
                         f'<span class="muted">Підписка на добірку в один дотик</span>'
                         f'<button type="submit" class="btn btn-secondary">'
                         f'Підписатися</button></form>'
                         for key, label in pack_defs) + "</section>")
        listing = "".join(items) or (
            '<section class="card empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            '<p>Нікого не знайдено за цим запитом.</p></section>')
        content = f"""
        <div class="screen-head"><h1>{self._p('Люди')}</h1></div>
        <p class="muted screen-sub">{self._p('Люди та їхні образи — знайомтеся.')}</p>
        <form method="get" action="/people" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query_text)}" maxlength="{LIMITS["search"]}"
                 placeholder="Імʼя або @username" aria-label="Пошук людей">
          <button type="submit" class="btn btn-primary">{self._p('Знайти')}</button>
        </form>
        {packs}
        <section class="discover-grid">{listing}</section>"""
        self._send_html(self._page("Люди", content, viewer))

    def page_connections(self) -> None:
        """Signed-in viewer's own relationships and incoming requests only."""
        tab = self.query.get("tab", ["followers"])[0]
        if tab not in ("followers", "following", "mutual", "requests"):
            return self._error("Некоректний запит.", HTTPStatus.BAD_REQUEST)
        query = self.query.get("q", [""])[0].strip()[:LIMITS["search"]]
        term = query.removeprefix("@").strip()
        page, limit = self._page_number(), 30
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            uid = viewer["id"]
            visibility = self._incoming_params(viewer)
            pending = conn.execute("SELECT count(*) " + self._incoming_from, visibility).fetchone()[0]
            if tab == "requests":
                source = "SELECT f.id, u.username, u.display_name, u.is_ai, 0 AS mutual " + self._incoming_from
                args = visibility
            else:
                mine, peer = (("following_id", "follower_id") if tab == "followers"
                              else ("follower_id", "following_id"))
                mutual = "JOIN" if tab == "mutual" else "LEFT JOIN"
                source = f"""
                    SELECT u.username, u.display_name, u.is_ai, r.follower_id IS NOT NULL AS mutual
                    FROM follows f JOIN users u ON u.id = f.{peer}
                    {mutual} follows r ON r.follower_id = f.following_id AND r.following_id = f.follower_id
                    WHERE f.{mine} = ? AND (u.age_band = '18+') = ?
                      AND (u.banned_until IS NULL OR u.banned_until <= ?)
                      AND NOT EXISTS (SELECT 1 FROM blocks b WHERE
                          (b.blocker_id = ? AND b.blocked_id = u.id)
                          OR (b.blocker_id = u.id AND b.blocked_id = ?))
                    """
                args = (*visibility, uid, uid)
            pattern = like_pattern(term)
            people = conn.execute(source + """
                  AND (? = '' OR u.username LIKE ? ESCAPE '\\'
                       OR ulower(u.display_name) LIKE ulower(?) ESCAPE '\\')
                ORDER BY f.created_at DESC, u.id DESC LIMIT ? OFFSET ?
                """, (*args, term, pattern, pattern, limit + 1, (page - 1) * limit)).fetchall()
            more = len(people) > limit and page < 1000
            people = people[:limit]
            self._picture_urls(conn, uid, [p["username"] for p in people])
            portraits = self._public_portraits(conn, people)

        uk = self._language(viewer) == "uk"

        def t(ua, en):
            return ua if uk else en

        def link(which, number=1, search=query):
            params = {"tab": which}
            if search:
                params["q"] = search
            if number > 1:
                params["page"] = number
            return "/connections?" + urlencode(params)

        if tab == "requests" and not people and page > 1:
            # A plain form submission may have cleared the last page.
            return self._redirect(link(tab))

        labels = {"followers": t("Підписники", "Followers"), "following": t("Підписки", "Following"),
                  "mutual": t("Взаємні", "Mutuals"), "requests": t("Запити", "Requests")}
        if pending:
            labels["requests"] += f' <span class="cx-count">{pending if pending < 100 else "99+"}</span>'
        tabs = "".join(
            f'<a href="{esc(link(key))}"{" aria-current=\"page\"" if key == tab else ""}>{value}</a>'
            for key, value in labels.items())

        def decisions(request_id, username):
            buttons = []
            for decision, label in (("approve", t("Прийняти", "Accept")), ("reject", t("Відхилити", "Decline"))):
                buttons.append(f"""
                    <form method="post" action="/follow-requests/{request_id}/{decision}">
                      <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                      <input type="hidden" name="source" value="connections">
                      <input type="hidden" name="q" value="{esc(query)}">
                      <input type="hidden" name="page" value="{page}">
                      <button type="submit" class="cx-{decision}" aria-label="{label} @{esc(username)}">{label}</button>
                    </form>""")
            return '<div class="cx-decisions">' + "".join(buttons) + '</div>'

        rows = []
        for person in people:
            name = person["display_name"]
            handle = person["username"]
            photo = (f'<canvas width="112" height="112" aria-hidden="true" '
                     f'{self._picture_attrs(handle)}'
                     f'data-studio-preview="{portraits.get(handle, 0)}" '
                     f'data-initials="{esc(initials(name, handle))}"></canvas>')
            badge = (f'<small>{t("Взаємна підписка", "Mutual")}</small>'
                     if person["mutual"] and tab != "mutual" else "")
            controls = ""
            if tab == "requests":
                controls = decisions(person["id"], handle)
            elif not person["is_ai"]:
                controls = (f'<a class="cx-chat" href="/messages/{quote(handle)}" '
                            f'aria-label="{t("Написати", "Message")} @{esc(handle)}">{icon("comment")}</a>')
            rows.append(f"""<li><a class="cx-person" href="/profile/{quote(handle)}">{photo}
                <span><strong dir="auto">{esc(name)}{self._ai_badge(person)}</strong>
                <bdi dir="ltr">@{esc(handle)}</bdi>{badge}</span></a>{controls}</li>""")
        if rows:
            listing = '<ul class="cx-list">' + "".join(rows) + '</ul>'
        else:
            empty = {"followers": t("Підписників ще немає", "No followers yet"),
                     "following": t("Ви ще ні на кого не підписані", "You’re not following anyone yet"),
                     "mutual": t("Взаємних підписок ще немає", "No mutual follows yet"),
                     "requests": t("Нових запитів немає", "No pending requests")}
            if query or page > 1:
                message = t("Нікого не знайдено", "No results")
                action, url = t("Показати всіх", "Show all"), link(tab, search="")
            else:
                message = empty[tab]
                if tab == "requests":
                    action, url = t("Налаштування приватності", "Privacy settings"), "/settings#privacy"
                else:
                    action, url = t("Знайти людей", "Find people"), "/people"
            listing = (f'<div class="cx-empty">{icon("users")}<p>{message}</p>'
                       f'<a href="{url}">{action}</a></div>')
        pager = ""
        if page > 1 or more:
            prev = f'<a href="{esc(link(tab, page-1))}">{t("Назад", "Previous")}</a>' if page > 1 else ""
            nxt = f'<a href="{esc(link(tab, page+1))}">{t("Далі", "Next")}</a>' if more else ""
            pager = f'<nav class="cx-pages" aria-label="{t("Сторінки", "Pages")}">{prev}<span>{page}</span>{nxt}</nav>'
        title = t("Мої зв’язки", "My connections")
        search = t("Ім’я або @нік", "Name or @username")
        content = f"""
        <section class="cx-directory">
          <h1>{title}</h1>
          <form role="search" method="get" action="/connections">
            <input type="hidden" name="tab" value="{tab}">
            <input type="search" name="q" aria-label="{search}" placeholder="{search}" autocomplete="off"
                   maxlength="{LIMITS["search"]}" enterkeyhint="search" value="{esc(query)}">
            <button type="submit" aria-label="{t("Знайти", "Search")}">{icon("search")}</button>
          </form>
          <div class="cx-status" role="status"></div>
          <div class="cx-results">
            <nav class="cx-tabs" aria-label="{title}">{tabs}</nav>
            {listing}{pager}
          </div>
        </section>"""
        self._send_html(self._page(title, content, viewer, body_class="connections-page"))


    def action_toggle_follow(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        intent = data.get("intent", "toggle")
        if intent not in ("toggle", "follow", "unfollow", "cancel"):
            conn.close()
            return self._error("Некоректний запит.", HTTPStatus.BAD_REQUEST)
        # A retry or another tab must not flip an already completed action.
        conn.execute("BEGIN IMMEDIATE")
        target = conn.execute("SELECT * FROM users WHERE username = ?",
                              (username,)).fetchone()
        if target is None:
            conn.close()
            return self._error("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
        if target["id"] == user["id"]:
            conn.close()
            return self._error("Не можна підписатися на себе.", HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], target["id"]):
            conn.close()
            return self._error("Підписка на цього користувача недоступна.",
                               HTTPStatus.FORBIDDEN)
        pair = (user["id"], target["id"])
        following = bool(conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?",
            pair).fetchone())
        requested = bool(conn.execute(
            "SELECT 1 FROM follow_requests WHERE requester_id = ? AND target_id = ?",
            pair).fetchone())
        if intent == "toggle":  # Older clients send an empty body.
            intent = "unfollow" if following else "cancel" if requested and target["is_private"] else "follow"
        if intent == "follow" and not following and (
                (user["age_band"] == "18+") != (target["age_band"] == "18+")):
            conn.close()
            return self._error("Підписка недоступна за віком.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            if requested and (intent == "cancel" or following or not target["is_private"]):
                conn.execute("DELETE FROM follow_requests WHERE requester_id = ? AND target_id = ?", pair)
                requested = False
            if intent == "unfollow" and following:
                conn.execute("DELETE FROM follows WHERE follower_id = ? AND following_id = ?", pair)
                chat_spaces.cancel_pending(conn, *pair, online_only=True)
                following = False
            elif intent == "follow" and not following and not requested:
                if target["is_private"]:
                    conn.execute(
                        "INSERT INTO follow_requests (requester_id, target_id, created_at) VALUES (?, ?, ?)",
                        (*pair, now_iso()))
                    requested = True
                else:
                    conn.execute(
                        "INSERT INTO follows (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                        (*pair, now_iso()))
                    following = True
                self._notify(conn, target["id"], user["id"], "follow")
            result = {"ok": True, "following": following, "requested": requested}
            if not target["is_private"] or following:
                result["follower_count"] = conn.execute(
                    "SELECT follower_count FROM users WHERE id = ?", (target["id"],)).fetchone()[0]
            else:
                result["private"] = True
        conn.close()
        if self._wants_json():
            self._send_json(result)
        else:
            self._back("/people")

    def action_toggle_block(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        target = conn.execute("SELECT * FROM users WHERE username = ?",
                              (username,)).fetchone()
        if target is None:
            conn.close()
            return self._error("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
        if target["id"] == user["id"]:
            conn.close()
            return self._error("Не можна заблокувати себе.", HTTPStatus.BAD_REQUEST)
        existing = conn.execute(
            "SELECT 1 FROM blocks WHERE blocker_id = ? AND blocked_id = ?",
            (user["id"], target["id"])).fetchone()
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM blocks WHERE blocker_id = ? AND blocked_id = ?",
                    (user["id"], target["id"]))
                blocked = False
            else:
                conn.execute(
                    "INSERT INTO blocks (blocker_id, blocked_id, created_at)"
                    " VALUES (?, ?, ?)", (user["id"], target["id"], now_iso()))
                chat_spaces.cancel_pending(conn, user["id"], target["id"])
                pearl_duels.close_pair(conn, user["id"], target["id"])
                chat_four.close_pair(conn, user["id"], target["id"])
                chat_boards.close_pair(conn, user["id"], target["id"])
                watch_together.close_pair(conn, user["id"], target["id"])
                # Блокування також прибирає взаємні підписки.
                conn.execute(
                    "DELETE FROM follows WHERE (follower_id = ? AND following_id = ?)"
                    " OR (follower_id = ? AND following_id = ?)",
                    (user["id"], target["id"], target["id"], user["id"]))
                # sec-fresh4 P0-3: блок розриває й близьких друзів та
                # очікуючі запити — розблокування не повертає close-доступ
                # без нової явної згоди.
                conn.execute(
                    "DELETE FROM close_friends WHERE (owner_id = ? AND"
                    " friend_id = ?) OR (owner_id = ? AND friend_id = ?)",
                    (user["id"], target["id"], target["id"], user["id"]))
                conn.execute(
                    "DELETE FROM follow_requests WHERE (requester_id = ?"
                    " AND target_id = ?) OR (requester_id = ? AND"
                    " target_id = ?)",
                    (user["id"], target["id"], target["id"], user["id"]))
                blocked = True
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "blocked": blocked})
        else:
            self._back(f"/profile/{quote(username)}")

    @staticmethod
    def action_toggle_close_friend(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        target = conn.execute(
            "SELECT id, username, age_band, is_ai FROM users"
            " WHERE username = ? COLLATE NOCASE",
            (username,)).fetchone()
        if target is None or target["id"] == user["id"]:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        existing = conn.execute(
            "SELECT 1 FROM close_friends WHERE owner_id = ? AND friend_id = ?",
            (user["id"], target["id"])).fetchone()
        if not existing and (
                (user["age_band"] == "18+") != (target["age_band"] == "18+")
                or target["is_ai"]
                or self._block_between(conn, user["id"], target["id"])):
            conn.close()
            return self._error("Близькі друзі недоступні.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM close_friends"
                    " WHERE owner_id = ? AND friend_id = ?",
                    (user["id"], target["id"]))
                added = False
            else:
                conn.execute(
                    "INSERT INTO close_friends (owner_id, friend_id,"
                    " created_at) VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                added = True
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "close_friend": added})
        else:
            self._back("/settings")


    def action_follow_request(self, request_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        inbox = data.get("source") == "connections"
        params = {"tab": "requests"}
        if inbox:
            term = str(data.get("q") or "").strip()[:LIMITS["search"]]
            if term:
                params["q"] = term
            page = str(data.get("page") or "")
            if re.fullmatch(r"[0-9]{1,4}", page) and 1 < int(page) <= 1000:
                params["page"] = int(page)
        try:
            with immediate(conn):
                row = conn.execute(
                    "SELECT f.requester_id " + self._incoming_from + " AND f.id = ?",
                    (*self._incoming_params(user), request_id)).fetchone()
                if row:
                    conn.execute("DELETE FROM follow_requests WHERE id = ? AND target_id = ?",
                                 (request_id, user["id"]))
                    if action == "approve":
                        conn.execute(
                            "INSERT INTO follows (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                            (row["requester_id"], user["id"], now_iso()))
                        self._notify(conn, row["requester_id"], user["id"], "follow")
        finally:
            conn.close()
        if not self._wants_json() and inbox:
            return self._redirect("/connections?" + urlencode(params))
        if row is None:
            return self._error("Запит не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "approved": action == "approve"})
        else:
            self._back("/settings")


