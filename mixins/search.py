"""Search, tags, trending methods."""

class SearchMixin:
    """Search, tag pages, trending."""

    def page_search(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        tab = self.query.get("tab", ["all"])[0]
        if tab not in ("all", "people", "groups", "tags", "posts",
                       "things", "style"):
            tab = "all"
        if query_text.startswith("@") and tab == "all":
            tab = "people"
        if query_text.startswith("#") and tab == "all":
            tab = "tags"
        posts, comments = [], {}
        people, groups, tags, things, style_people = [], [], [], [], []
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            viewer_id = viewer["id"] if viewer else 0
            vis_sql, vis_params = self._people_visibility(viewer)
            # Discovery uses the same age and block boundary as People. Never
            # recommend a private profile, the viewer, or an existing follow.
            discovery = []
            if viewer and not query_text:
                discovery = conn.execute(
                    f"""SELECT u.username, u.display_name, u.avatar_config
                        FROM users u WHERE u.id <> ? AND u.is_private = 0
                          AND u.is_ai = 0 AND u.is_assistant = 0 AND {vis_sql}
                          AND (u.banned_until IS NULL OR u.banned_until <= ?)
                          AND NOT EXISTS(SELECT 1 FROM follows f
                            WHERE f.follower_id = ? AND f.following_id = u.id)
                        ORDER BY u.id DESC LIMIT 3""",
                    (viewer_id, *vis_params, now_iso(), viewer_id)).fetchall()
            if query_text:
                like = like_pattern(query_text.lstrip("@#"))
                if tab in ("all", "posts"):
                    post_ids = []
                    fts_query = " ".join(
                        '"' + token.replace('"', '""') + '"*'
                        for token in re.findall(r"[\w]+", query_text,
                                                flags=re.UNICODE))
                    if fts_query:
                        try:
                            post_ids = [row["id"] for row in conn.execute(
                                "SELECT rowid AS id FROM posts_fts"
                                " WHERE posts_fts MATCH ?"
                                " ORDER BY rowid DESC LIMIT 50",
                                (fts_query,)).fetchall()]
                        except sqlite3.Error:
                            post_ids = []
                    if not post_ids:
                        post_ids = [row["id"] for row in conn.execute(
                            "SELECT id FROM posts"
                            " WHERE ulower(body) LIKE ulower(?) ESCAPE '\\'"
                            " ORDER BY id DESC LIMIT 50", (like,)).fetchall()]
                    posts, comments = self._posts_by_ids(
                        conn, viewer_id or None, post_ids)
                if tab in ("all", "people"):
                    people = conn.execute(
                        f"""
                        SELECT u.username, u.display_name, u.bio, u.avatar_config, u.is_ai,
                               u.follower_count AS follower_count
                        FROM users u
                        WHERE (ulower(u.username) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(u.display_name) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(u.bio) LIKE ulower(?) ESCAPE '\\')
                          AND NOT EXISTS(SELECT 1 FROM blocks b
                                         WHERE (b.blocker_id = ? AND b.blocked_id = u.id)
                                            OR (b.blocker_id = u.id AND b.blocked_id = ?))
                          AND {vis_sql}
                        ORDER BY follower_count DESC, u.id DESC LIMIT 10
                        """, (like, like, like, viewer_id, viewer_id,
                              *vis_params)).fetchall()
                if tab in ("all", "groups"):
                    groups = conn.execute(
                        """
                        SELECT g.slug, g.name, g.description,
                               (SELECT COUNT(*) FROM group_members gm
                                WHERE gm.group_id = g.id) AS member_count
                        FROM groups g
                        JOIN users o ON o.id = g.owner_id
                        WHERE (ulower(g.name) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(g.description) LIKE ulower(?) ESCAPE '\\'
                               OR ulower(g.slug) LIKE ulower(?) ESCAPE '\\')
                          AND (g.privacy = 'public' OR EXISTS(
                               SELECT 1 FROM group_members gm
                               WHERE gm.group_id = g.id AND gm.user_id = ?))
                          AND ((o.age_band = '18+') = (? = '18+')
                               OR EXISTS(SELECT 1 FROM group_members gm
                                         WHERE gm.group_id = g.id
                                           AND gm.user_id = ?))
                        ORDER BY member_count DESC LIMIT 10
                        """, (like, like, like, viewer_id,
                              viewer["age_band"] if viewer else "18+",
                              viewer_id)).fetchall()
                if tab in ("all", "tags"):
                    tag_query = query_text.lstrip("#").lower()
                    tags = conn.execute(
                        "SELECT pt.tag, COUNT(*) AS uses FROM post_tags pt"
                        " JOIN posts p ON p.id = pt.post_id"
                        " JOIN users u ON u.id = p.author_id"
                        " WHERE ulower(pt.tag) LIKE ulower(?) ESCAPE '\\'"
                        " AND p.status = 'published' AND p.held = 0"
                        " AND p.audience = 'public' AND p.group_id IS NULL"
                        " AND u.age_band = '18+' AND u.is_private = 0"
                        " GROUP BY pt.tag"
                        " ORDER BY uses DESC LIMIT 10",
                        (like_pattern(tag_query),)).fetchall()
                if tab in ("all", "things"):
                    things = conn.execute(
                        "SELECT e.id, e.title, e.minted, e.edition_size,"
                        " e.price_coins, u.username, u.business_verified"
                        " FROM limited_editions e"
                        " JOIN users u ON u.id = e.creator_id"
                        f" WHERE {_ACTIVE_EDITION}"
                        " AND (ulower(e.title) LIKE ulower(?) ESCAPE '\\'"
                        " OR ulower(u.business_name) LIKE ulower(?) ESCAPE '\\')"
                        " ORDER BY e.id DESC LIMIT 10",
                        (like, like)).fetchall()
                if tab == "style":
                    style_people = conn.execute(
                        "SELECT DISTINCT u.username, u.display_name,"
                        " u.avatar_config, i.field, i.value FROM inventory i"
                        " JOIN users u ON u.id = i.user_id"
                        " WHERE u.is_private = 0 AND i.field != 'pet_outfit'"
                        f" AND {_ACTIVE_INVENTORY}"
                        f" AND {vis_sql}"
                        " AND (ulower(i.value) LIKE ulower(?) ESCAPE '\\'"
                        " OR ulower(i.field) LIKE ulower(?) ESCAPE '\\')"
                        " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                        "  (b.blocker_id = ? AND b.blocked_id = u.id)"
                        "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                        " ORDER BY u.id DESC LIMIT 20",
                        (*vis_params, like, like, viewer_id, viewer_id)).fetchall()
            self._picture_urls(conn, viewer_id, [p["username"] for p in discovery + people + style_people])
            portraits = self._public_portraits(conn, discovery)
        cards = "".join(self._post_card(p, comments[p["id"]], viewer) for p in posts)
        sections = []
        lang = self._language(viewer)
        if discovery:
            faces = "".join(
                f'<a href="/profile/{quote(person["username"])}">'
                f'<span class="hero-person-photo"><canvas width="240" height="300" '
                f'{self._picture_attrs(person["username"])}'
                f'data-studio-preview="{portraits.get(person["username"], 0)}" '
                f'data-initials="{esc(initials(person["display_name"], person["username"]))}" '
                f'aria-hidden="true"></canvas></span>'
                f'<bdi>{esc(person["display_name"])}</bdi>'
                f'<small>@{esc(person["username"])}</small></a>'
                for person in discovery)
            sections.append(
                '<section class="search-faces"><h2>'
                + ("Нові люди" if lang == "uk" else "New people")
                + '</h2><div>' + faces + '</div></section>')
        if tab in ("all", "people") and people:
            items = "".join(
                f'<div class="person">{self._mini_avatar(person)}'
                f'<div class="person-meta"><a class="author-name" '
                f'href="/profile/{quote(person["username"])}">'
                f'{esc(person["display_name"])}</a>{self._ai_badge(person)} '
                f'<span class="muted">@{esc(person["username"])} · '
                f'{person["follower_count"]} '
                f'{esc(i18n.plural_word(lang, person["follower_count"], "followers"))}'
                f'</span></div></div>'
                for person in people)
            sections.append(
                f'<section class="card"><h2>{self._p('Люди')}</h2>'
                f'<div class="people-list">{items}</div></section>')
        if tab == "style" and style_people:
            items = "".join(
                f'<div class="person">{self._mini_avatar(person)}'
                f'<div class="person-meta"><a class="author-name" '
                f'href="/profile/{quote(person["username"])}">'
                f'{esc(person["display_name"])}</a> '
                f'<span class="muted">@{esc(person["username"])} · '
                f'образ: {esc(person["field"])} / {esc(person["value"])}'
                f'</span></div></div>'
                for person in style_people)
            sections.append(
                f'<section class="card"><h2>{self._p('Образи за стилем')}</h2>'
                f'<div class="people-list">{items}</div></section>')
        if tab in ("all", "groups") and groups:
            items = "".join(
                f'<div class="person"><span class="avatar" aria-hidden="true">{icon('users')}</span>'
                f'<div class="person-meta"><a class="author-name" '
                f'href="/groups/{quote(g["slug"])}">{esc(g["name"])}</a> '
                f'<span class="muted">/{esc(g["slug"])} · {g["member_count"]} '
                f'{esc(i18n.plural_word(lang, g["member_count"], "members"))}'
                f'</span></div></div>'
                for g in groups)
            sections.append(
                f'<section class="card"><h2>{self._p('Спільноти')}</h2>'
                f'<div class="people-list">{items}</div></section>')
        if tab in ("all", "tags") and tags:
            chips = "".join(
                f'<a class="chip" href="/tags/{quote(tag["tag"])}">'
                f'#{esc(tag["tag"])} · {tag["uses"]}</a>'
                for tag in tags)
            sections.append(
                f'<section class="card"><h2>{self._p('Теги')}</h2>'
                f'<div class="wardrobe-options">{chips}</div></section>')
        if tab in ("all", "things") and things:
            items = "".join(
                f'<div class="item-card"><strong>{esc(t["title"])}</strong>'
                f'<span class="muted">@{esc(t["username"])}'
                f'{" ✓" if t["business_verified"] else ""} · '
                f'тираж {t["minted"]}/{t["edition_size"]} · '
                f'{icon("coin", "icon coin-inline")} {t["price_coins"]}</span>'
                f'<a href="/marketplace">{self._p('На маркетплейс')}</a></div>'
                for t in things)
            sections.append(
                f'<section class="card"><h2>{self._p('Речі й бренди')}</h2>'
                f'<div class="item-grid">{items}</div></section>')
        if tab in ("all", "posts") and cards:
            sections.append(f"<h2>{self._p('Дописи')}</h2>{cards}")
        if query_text and not sections:
            sections.append(
                '<section class="card empty"><p>Нічого не знайдено. '
                'Спробуйте інше слово.</p></section>')
        tabs_html = ""
        if query_text:
            def tab_link(value, label):
                cls = "chip selected" if tab == value else "chip"
                current = ' aria-current="page"' if tab == value else ""
                return (f'<a class="{cls}" href="/search?q='
                        f'{quote(query_text)}&tab={value}"{current}>{label}</a>')
            tabs_html = ('<nav class="feed-tabs" aria-label="Типи результатів">'
                         + tab_link("all", "Усе")
                         + tab_link("people", "Люди")
                         + tab_link("groups", "Спільноти")
                         + tab_link("tags", "Теги")
                         + tab_link("posts", "Дописи")
                         + tab_link("things", "Речі й бренди")
                         + tab_link("style", "Стиль") + "</nav>")
        content = f"""
        <h1>{self._p('Пошук')}</h1>
        <form method="get" action="/search" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query_text)}"
                 maxlength="{LIMITS["search"]}" list="search-suggestions"
                 data-search-suggest
                 placeholder="Люди, спільноти, дописи, теги, речі…"
                 aria-label="Пошук">
          <datalist id="search-suggestions"></datalist>
          <button type="submit" class="btn btn-primary">{self._p('Знайти')}</button>
        </form>
        <noscript><nav class="feed-tabs" aria-label="{self._p('Пошук')}">
          <a href="/people">{self._p('Люди')}</a>
          <a href="/trending">{self._p('Тренди')}</a>
          <a href="/groups">{self._p('Спільноти')}</a>
          <a href="/shop/runway">{self._p('Магазин')}</a>
        </nav></noscript>
        {tabs_html}
        {''.join(sections)}"""
        self._send_html(self._page("Пошук", content, viewer))

    def page_tag(self, tag: str) -> None:
        # Аліас мовою веде на канонічну тему з дописами всіх мов.
        aliases = topic_tags(tag)
        tag = aliases[0]
        marks = ",".join("?" * len(aliases))
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            post_ids = [row["post_id"] for row in conn.execute(
                f"SELECT DISTINCT post_id FROM post_tags"
                f" WHERE tag IN ({marks})"
                " ORDER BY post_id DESC LIMIT 50", aliases).fetchall()]
            posts, comments = self._posts_by_ids(
                conn, viewer["id"] if viewer else None, post_ids)
            # Споріднені теми: теги, що зустрічаються в тих самих
            # публічних дописах; вага — унікальні автори, аліаси
            # зливаються в канонічну тему, власна тема виключається.
            related_rows = conn.execute(
                f"SELECT pt.tag, COUNT(DISTINCT p.author_id) AS people"
                f" FROM post_tags pt"
                f" JOIN posts p ON p.id = pt.post_id"
                f" JOIN users u ON u.id = p.author_id"
                f" WHERE pt.post_id IN (SELECT post_id FROM post_tags"
                f"                       WHERE tag IN ({marks}))"
                f" AND pt.tag NOT IN ({marks})"
                " AND p.status = 'published' AND p.held = 0"
                " AND p.audience = 'public' AND p.group_id IS NULL"
                " AND u.age_band = '18+' AND u.is_private = 0"
                " GROUP BY pt.tag",
                (*aliases, *aliases)).fetchall()
        related: dict[str, int] = {}
        for row in related_rows:
            canon = canonical_tag(row["tag"])
            if canon == tag:
                continue
            related[canon] = related.get(canon, 0) + row["people"]
        related_chips = ""
        if related:
            top = sorted(related.items(),
                         key=lambda kv: (-kv[1], kv[0]))[:8]
            related_chips = (
                '<p class="muted">' + self._p("Споріднені теми:") + " "
                + " ".join(
                    f'<a class="chip" href="/tags/{quote(name)}">'
                    f"#{esc(name)}</a>" for name, _ in top) + "</p>")
        cards = "".join(self._post_card(p, comments[p["id"]], viewer) for p in posts)
        if not cards:
            cards = ('<section class="card empty"><p>Дописів із цим тегом '
                     'ще немає або вони недоступні.</p></section>')
        follow_block = ""
        if viewer is not None:
            with connect(self.db_path) as conn:
                following = conn.execute(
                    f"SELECT 1 FROM tag_follows WHERE user_id = ?"
                    f" AND tag IN ({marks})",
                    (viewer["id"], *aliases)).fetchone()
                followers = conn.execute(
                    f"SELECT COUNT(DISTINCT user_id) FROM tag_follows"
                    f" WHERE tag IN ({marks})", aliases).fetchone()[0]
            follow_block = f"""
            <form method="post" action="/tags/{quote(tag)}/follow">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer['csrf_token'])}">
              <button type="submit" class="btn btn-primary">
                {'Відписатися від теми' if following else 'Стежити за темою'}
              </button>
              <span class="muted">{followers} підписників теми</span>
            </form>"""
        alias_chips = ""
        if len(aliases) > 1:
            alias_chips = ('<p class="muted">'
                           + self._p("Тема всіма мовами:")
                           + " " + " ".join(
                               f"#{esc(a)}" for a in aliases[1:]) + "</p>")
        content = (f"<h1>#{esc(tag)}</h1>" + alias_chips + related_chips
                   + follow_block + cards)
        self._send_html(self._page(f"#{tag}", content, viewer))

    def action_follow_tag(self, tag: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        aliases = topic_tags(tag.lstrip("#")[:50])
        tag = aliases[0]
        marks = ",".join("?" * len(aliases))
        existing = conn.execute(
            f"SELECT 1 FROM tag_follows WHERE user_id = ?"
            f" AND tag IN ({marks})", (user["id"], *aliases)).fetchone()
        with conn:
            if existing:
                conn.execute(
                    f"DELETE FROM tag_follows WHERE user_id = ?"
                    f" AND tag IN ({marks})", (user["id"], *aliases))
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO tag_follows"
                    " (user_id, tag, created_at) VALUES (?, ?, ?)",
                    (user["id"], tag, now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "following": not existing})
        else:
            self._redirect(f"/tags/{quote(tag)}")

    def api_search_suggest(self) -> None:
        """Автодоповнення пошуку: люди, спільноти, теги, речі брендів."""
        query_text = (self.query.get("q", [""])[0] or "").strip()[:50]
        if len(query_text) < 2:
            return self._send_json({"ok": True, "suggestions": []})
        like = like_pattern(query_text.lstrip("@#"))
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            viewer_id = viewer["id"] if viewer else 0
            vis_sql, vis_params = self._people_visibility(viewer)
            suggestions = []
            for row in conn.execute(
                    "SELECT username, display_name FROM users u"
                    " WHERE (ulower(username) LIKE ulower(?) ESCAPE '\\'"
                    " OR ulower(display_name) LIKE ulower(?) ESCAPE '\\')"
                    " AND NOT EXISTS(SELECT 1 FROM blocks b"
                    "  WHERE (b.blocker_id = ? AND b.blocked_id = u.id)"
                    "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                    f" AND {vis_sql}"
                    " ORDER BY username = ? COLLATE NOCASE DESC, id LIMIT 5",
                    (like, like, viewer_id, viewer_id, *vis_params,
                     query_text.lstrip("@"))):
                suggestions.append({
                    "type": "user", "label": f"@{row['username']}",
                    "hint": row["display_name"],
                    "url": f"/profile/{quote(row['username'])}"})
            for row in conn.execute(
                    "SELECT g.slug, g.name FROM groups g"
                    " JOIN users gu ON gu.id = g.owner_id"
                    " WHERE g.privacy = 'public'"
                    " AND (gu.age_band = '18+') = (? = 1)"
                    " AND (ulower(g.name) LIKE ulower(?) ESCAPE '\\'"
                    " OR ulower(g.slug) LIKE ulower(?) ESCAPE '\\') LIMIT 3",
                    (1 if (viewer is None
                           or viewer["age_band"] == "18+") else 0,
                     like, like)):
                suggestions.append({
                    "type": "group", "label": row["name"],
                    "hint": f"/{row['slug']}",
                    "url": f"/groups/{quote(row['slug'])}"})
            tag_prefix = escape_like(
                query_text.lstrip("#").lower()) + "%"
            for row in conn.execute(
                    "SELECT pt.tag, COUNT(*) AS uses FROM post_tags pt"
                    " JOIN posts p ON p.id = pt.post_id"
                    " JOIN users u ON u.id = p.author_id"
                    " WHERE pt.tag LIKE ? ESCAPE '\\'"
                    " AND p.status = 'published' AND p.held = 0"
                    " AND p.audience = 'public' AND p.group_id IS NULL"
                    " AND u.age_band = '18+' AND u.is_private = 0"
                    " GROUP BY pt.tag ORDER BY uses DESC LIMIT 3",
                    (tag_prefix,)):
                suggestions.append({
                    "type": "tag", "label": f"#{row['tag']}",
                    "hint": f"{row['uses']}",
                    "url": f"/tags/{quote(row['tag'])}"})
            for row in conn.execute(
                    "SELECT e.id, e.title, u.username FROM limited_editions e"
                    " JOIN users u ON u.id = e.creator_id"
                    " WHERE ulower(e.title) LIKE ulower(?) ESCAPE '\\'"
                    f" AND {_ACTIVE_EDITION} LIMIT 3", (like,)):
                suggestions.append({
                    "type": "thing", "label": row["title"],
                    "hint": f"@{row['username']}", "url": "/marketplace"})
        self._send_json({"ok": True, "suggestions": suggestions})


    def api_username_available(self) -> None:
        """Жива перевірка імені при реєстрації: вільне/зайняте/зарезервоване
        + вільні варіанти. Точний збіг лише (як сама реєстрація), rate-limit."""
        if self._rate_limited("username_check", self._client_ip()):
            return self._send_json({"ok": False, "error": "rate"},
                                   HTTPStatus.TOO_MANY_REQUESTS)
        name = (self.query.get("u", [""])[0] or "").strip()
        if not USERNAME_RE.fullmatch(name):
            return self._send_json({"ok": True, "available": False,
                                    "reason": "format", "suggestions": []})
        reserved = {n.strip().lower() for n in
                    os.environ.get("ADMIN_USERNAMES", "").split(",") if n.strip()}
        def taken(candidate: str) -> bool:
            if candidate.lower() in RESERVED_USERNAMES | reserved:
                return True
            with connect(self.db_path) as conn:
                return conn.execute(
                    "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE",
                    (candidate,)).fetchone() is not None
        if not taken(name):
            return self._send_json({"ok": True, "available": True,
                                    "suggestions": []})
        suggestions = []
        for suffix in ("_orysa", ".look", "_world", "_live", "_style"):
            cand = (name[:30 - len(suffix)] + suffix)
            if USERNAME_RE.fullmatch(cand) and not taken(cand):
                suggestions.append(cand)
            if len(suggestions) >= 3:
                break
        return self._send_json({"ok": True, "available": False,
                                "reason": "taken",
                                "suggestions": suggestions})

