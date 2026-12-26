"""Groups, channels, city methods."""

class GroupsMixin:
    """Groups, channels, city events."""

    def page_groups(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        lang_filter = (self.query.get("lang", [""])[0] or "").strip().lower()[:10]
        city_filter = (self.query.get("city", [""])[0] or "").strip()[:60]
        kind_filter = (self.query.get("kind", [""])[0] or "").strip().lower()
        if kind_filter not in ("community", "campus"):
            kind_filter = ""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            like = like_pattern(query_text)
            groups = conn.execute(
                """
                SELECT g.*,
                       (SELECT COUNT(*) FROM group_members gm
                        WHERE gm.group_id = g.id) AS member_count,
                       (SELECT COUNT(*) FROM posts p WHERE p.group_id = g.id)
                           AS post_count,
                       (SELECT COUNT(*) FROM posts p WHERE p.group_id = g.id
                         AND substr(p.created_at, 1, 10) >= date('now', '-30 days'))
                           AS recent_posts,
                       EXISTS(SELECT 1 FROM group_members gm
                              WHERE gm.group_id = g.id AND gm.user_id = ?)
                           AS is_member
                FROM groups g JOIN users gu ON gu.id = g.owner_id
                WHERE (g.privacy = 'public' OR EXISTS(
                        SELECT 1 FROM group_members gm2
                        WHERE gm2.group_id = g.id AND gm2.user_id = ?))
                  AND ((gu.age_band = '18+') = (? = 1)
                       OR EXISTS(SELECT 1 FROM group_members gm3
                                 WHERE gm3.group_id = g.id
                                   AND gm3.user_id = ?))
                  AND (? = '' OR g.name LIKE ? ESCAPE '\\' OR g.description LIKE ? ESCAPE '\\'
                       OR g.slug LIKE ? ESCAPE '\\')
                  AND (? = '' OR g.language = ?)
                  AND (? = '' OR ulower(g.city) = ulower(?))
                  AND (? = '' OR g.kind = ?)
                ORDER BY (recent_posts * 3 + post_count * 0.1
                          + member_count * 0.05) DESC, g.created_at ASC
                LIMIT 100
                """,
                (viewer["id"] if viewer else 0,
                 viewer["id"] if viewer else 0,
                 1 if (viewer is None or viewer["age_band"] == "18+") else 0,
                 viewer["id"] if viewer else 0,
                 query_text, like, like, like,
                 lang_filter, lang_filter, city_filter, city_filter,
                 kind_filter, kind_filter),
            ).fetchall()
        items = []
        for group in groups:
            members = group["member_count"]
            items.append(f"""
            <div class="person">
              <span class="avatar" aria-hidden="true">{icon('users')}</span>
              <div class="person-meta">
                <a class="author-name" href="/groups/{quote(group["slug"])}">{esc(group["name"])}</a>
                <span class="muted">/{esc(group["slug"])} ·
                  {members} {plural_uk(members, ("учасник", "учасники", "учасників"))} ·
                  {group["post_count"]} {plural_uk(group["post_count"], ("допис", "дописи", "дописів"))}
                  {"· ви учасник" if group["is_member"] else ""}
                  {f' · {icon("globe")} {esc(group["language"])}' if group["language"] else ""}
                  {f' · {icon("pin")} {esc(group["city"])}' if group["city"] else ""}
                  {f' · {esc(group["category"])}' if group["category"] else ""}
                  {f' · {icon("cap")} кампус' if group["kind"] == 'campus' else ''}</span>
                {f'<p class="person-bio">{esc(group["description"])}</p>' if group["description"] else ""}
              </div>
            </div>""")
        listing = "".join(items) or (
            '<p class="muted">Спільнот ще немає. Створіть першу!</p>'
            if not query_text else
            '<p class="muted">Нічого не знайдено за цим запитом.</p>')
        create_form = ""
        if viewer is not None:
            create_form = f"""
        <details class="create-community" id="new-community">
          <summary>{icon('plus')} {self._p('Створити спільноту')}</summary>
          <form method="post" action="/groups" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Назва
              <input type="text" name="name" maxlength="{LIMITS["group_name"]}" required
                     placeholder="Наприклад: Український стріт-стайл">
            </label>
            <label>Адреса <span class="muted">(необов'язково, латиниця й дефіси)</span>
              <input type="text" name="slug" maxlength="40"
                     pattern="[a-z0-9][a-z0-9-]{{2,39}}"
                     placeholder="street-style-ua">
            </label>
            <label>Опис
              <textarea name="description" rows="2"
                        maxlength="{LIMITS["group_description"]}"></textarea>
            </label>
            <label>Мова <span class="muted">(код, наприклад uk)</span>
              <input type="text" name="language" maxlength="10"></label>
            <label>Місто <input type="text" name="city" maxlength="60"></label>
            <label>Категорія <input type="text" name="category" maxlength="40"
              placeholder="стиль, танці, місто…"></label>
            <label>Приватність <select name="privacy">
              <option value="public">Публічна</option>
              <option value="private">Приватна</option>
            </select></label>
            <label>Тип <select name="kind">
              <option value="community">Спільнота</option>
              <option value="campus">Кампус університету</option>
            </select></label>
            <p class="muted">Кампус — сцена всередині відкритої мережі.
            Не публікуйте адреси гуртожитків і розклади.</p>
            <button type="submit" class="btn btn-primary">{self._p('Створити')}</button>
          </form>
        </details>"""
        content = f"""
        <h1>{self._p('Спільноти')}</h1>
        <form method="get" action="/groups" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query_text)}"
                 maxlength="{LIMITS["search"]}" placeholder="Пошук спільнот"
                 aria-label="Пошук спільнот">
          <button type="submit" class="btn btn-primary" aria-label="{self._p('Знайти')}">{icon('search')}</button>
          <details class="group-filters"{" open" if lang_filter or city_filter else ""}>
            <summary>{self._p('Мова')} · {self._p('Місто')}</summary>
            <div>
              <label>{self._p('Мова')}<input type="text" name="lang" value="{esc(lang_filter)}" maxlength="10"
                     placeholder="uk" aria-label="Мова спільноти"></label>
              <label>{self._p('Місто')}<input type="text" name="city" value="{esc(city_filter)}" maxlength="60"
                     placeholder="{self._p('Місто')}" aria-label="Місто спільноти"></label>
              <button type="submit" class="btn btn-secondary">{self._p('Знайти')}</button>
              <a class="btn" href="/groups">{self._p('Скинути')}</a>
            </div>
          </details>
        </form>
        <section class="card people-list">{listing}</section>
        {create_form}"""
        self._send_html(self._page("Спільноти", content, viewer))

    def page_group(self, slug: str) -> None:
        page = self._page_number()
        per_page = 20
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            group = self._group_row(conn, slug, viewer["id"] if viewer else None)
            if group is None:
                return self._error("Спільноту не знайдено.", HTTPStatus.NOT_FOUND)
            owner_adult = group["owner_age_band"] == "18+"
            viewer_adult = viewer is not None and viewer["age_band"] == "18+"
            viewer_minor = viewer is not None and not viewer_adult
            if (not owner_adult and not viewer_minor) or \
                    (owner_adult and viewer_minor):
                return self._error("Спільноту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if group["privacy"] == "private" and not group["my_role"]:
                requested = False
                if viewer is not None:
                    requested = conn.execute(
                        "SELECT 1 FROM group_join_requests"
                        " WHERE group_id = ? AND user_id = ?",
                        (group["id"], viewer["id"])).fetchone() is not None
                join_block = ""
                if viewer is not None:
                    join_block = (
                        '<p class="muted">Запит на вступ надіслано.</p>'
                        if requested else f"""
                        <form method="post" action="/groups/{quote(slug)}/join">
                          <input type="hidden" name="csrf_token"
                                 value="{esc(viewer['csrf_token'])}">
                          <button type="submit" class="btn btn-primary">
                            Запросити вступ</button>
                        </form>""")
                content = f"""
                <section class="card profile-card">
                  <span class="avatar avatar-lg" aria-hidden="true">{icon('lock')}</span>
                  <h1>{esc(group['name'])}</h1>
                  <p class="muted">Приватна спільнота ·
                    {group['member_count']} учасників</p>
                  {f"<p>{esc(group['description'])}</p>" if group['description'] else ''}
                  {f"<h2>{self._p('Правила')}</h2><p>{esc(group['rules'])}</p>" if group['rules'] else ''}
                  {join_block}
                </section>"""
                return self._send_html(
                    self._page(group["name"], content, viewer))
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=per_page + 1, offset=(page - 1) * per_page,
                group_id=group["id"])
            vis_sql, vis_params = self._people_visibility(viewer)
            members = conn.execute(
                f"""
                SELECT u.username, u.display_name, u.avatar_config, gm.role
                FROM group_members gm JOIN users u ON u.id = gm.user_id
                WHERE gm.group_id = ? AND {vis_sql}
                ORDER BY gm.role = 'owner' DESC, gm.joined_at ASC
                LIMIT 50
                """, (group["id"],) + vis_params).fetchall()
            channels = conn.execute(
                "SELECT c.*, (SELECT COUNT(*) FROM channel_messages cm"
                " WHERE cm.channel_id = c.id) AS message_count"
                " FROM group_channels c WHERE c.group_id = ?"
                " ORDER BY c.id ASC LIMIT 100", (group["id"],)).fetchall()
            viewer_id = viewer["id"] if viewer else 0
            self._picture_urls(conn, viewer_id, [p["username"] for p in members])
            self._finalize_due_contests(conn)
            events = [] if not group["my_role"] else conn.execute(
                """
                SELECT e.*,
                       (SELECT COUNT(*) FROM event_rsvps r
                        WHERE r.event_id = e.id) AS rsvp_count,
                       EXISTS(SELECT 1 FROM event_rsvps r
                              WHERE r.event_id = e.id AND r.user_id = ?)
                           AS i_rsvp
                FROM group_events e WHERE e.group_id = ?
                ORDER BY e.starts_at ASC LIMIT 20
                """, (viewer_id, group["id"])).fetchall()
            entries_by_event: dict[int, list] = {}
            if events:
                event_ids = [e["id"] for e in events]
                ph = ",".join("?" for _ in event_ids)
                for row in conn.execute(
                        f"""
                        SELECT ce.*, u.username, u.display_name,
                               (SELECT COUNT(*) FROM contest_votes v
                                WHERE v.entry_id = ce.id) AS vote_count,
                               EXISTS(SELECT 1 FROM contest_votes v
                                      WHERE v.entry_id = ce.id AND v.user_id = ?)
                                   AS i_voted
                        FROM contest_entries ce
                        JOIN users u ON u.id = ce.user_id
                        WHERE ce.event_id IN ({ph})
                        ORDER BY vote_count DESC, ce.id ASC
                        """, [viewer_id] + event_ids).fetchall():
                    # Стеля 50 на подію, як у «Битви образів»: запит
                    # іде за голосами, тож лишаються найсильніші роботи,
                    # а сторінка спільноти не росте безмежно.
                    bucket = entries_by_event.setdefault(row["event_id"], [])
                    if len(bucket) < 50:
                        bucket.append(row)
        has_next = len(posts) > per_page
        posts = posts[:per_page]
        my_role = group["my_role"]
        if viewer is None:
            membership = '<a class="btn btn-primary" href="/login">Увійти, щоб долучитися</a>'
        elif my_role == "owner":
            membership = f"""
            <span class="chip selected">Ви власник спільноти</span>
            <form method="post" action="/groups/{quote(slug)}/delete"
                  class="inline-form"
                  data-confirm="Видалити спільноту? Дописи учасників лишаться у стрічці.">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">{self._p('Видалити спільноту')}</button>
            </form>"""
        elif my_role == "member":
            membership = f"""
            <form method="post" action="/groups/{quote(slug)}/leave" class="inline-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">{self._p('Покинути спільноту')}</button>
            </form>"""
        else:
            membership = f"""
            <form method="post" action="/groups/{quote(slug)}/join" class="inline-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-primary">{self._p('Долучитися')}</button>
            </form>"""
        composer = ""
        if viewer is not None and my_role:
            composer = f"""
            <section class="card composer">
              <form method="post" action="/posts" class="composer-form"
                    enctype="multipart/form-data">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <input type="hidden" name="group_slug" value="{esc(slug)}">
                <textarea name="body" rows="3" maxlength="{LIMITS["post"]}"
                          placeholder="Допис у спільноті «{esc(group["name"])}»…"
                          aria-label="Текст допису"></textarea>
                <div class="composer-actions">
                  <label class="btn btn-secondary file-btn">Фото/відео
                    <input type="file" name="image"
                           accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm">
                  </label>
                  <button type="submit" class="btn btn-primary">{self._p('Опублікувати')}</button>
                </div>
              </form>
            </section>"""
        report_group = ""
        if viewer is not None and group["owner_id"] != viewer["id"]:
            report_group = self._report_form(
                viewer, "group", group["id"], "Поскаржитися на спільноту")
        member_items = "".join(
            f'<div class="person">{self._mini_avatar(m, "avatar-mini-sm")}'
            f'<div class="person-meta"><a class="author-name" '
            f'href="/profile/{quote(m["username"])}">{esc(m["display_name"])}</a> '
            f'<span class="muted">@{esc(m["username"])}'
            f'{" · власник" if m["role"] == "owner" else ""}</span></div></div>'
            for m in members)
        cards = "".join(self._post_card(p, comments[p["id"]], viewer)
                        for p in posts)
        if not cards:
            cards = ('<section class="card empty"><p>У спільноті ще немає '
                     'дописів.</p></section>')
        pager = '<nav class="pager" aria-label="Сторінки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/groups/{quote(slug)}?page={page - 1}">← Новіші</a>'
        if has_next:
            pager += f'<a class="btn btn-secondary" data-infinite-next href="/groups/{quote(slug)}?page={page + 1}">Старіші →</a>'
        pager += "</nav>"
        event_items = []
        for event in events:
            kind_label = ("Турнір образів" if event["kind"] == "contest"
                          else "Подія")
            actions = ""
            if viewer is not None and my_role:
                actions += f"""
                <form method="post" action="/events/{event["id"]}/rsvp" class="inline-form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">
                    {"✓ Ви йдете" if event["i_rsvp"] else "Я йду"}</button>
                </form>"""
                if event["kind"] == "contest":
                    actions += f"""
                <form method="post" action="/events/{event["id"]}/enter" class="inline-form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-primary">{self._p('Подати свій образ')}</button>
                </form>"""
            entries_html = ""
            for entry in entries_by_event.get(event["id"], []):
                entry_config = avatar_config_of(entry)
                vote_form = ""
                if viewer is not None and viewer["id"] != entry["user_id"]:
                    vote_form = f"""
                    <form method="post" action="/contest-entries/{entry["id"]}/vote" class="inline-form">
                      <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                      <button type="submit" class="btn btn-secondary"
                        aria-pressed="{"true" if entry["i_voted"] else "false"}"
                        aria-label="{self._p('Голос за образ')} @{esc(entry["username"])}">
                        {icon("heart", "icon liked" if entry["i_voted"] else "icon")} {entry["vote_count"]}</button>
                    </form>"""
                else:
                    vote_form = f'<span class="muted">{icon("heart")} {entry["vote_count"]}</span>'
                entries_html += f"""
                <div class="contest-entry">
                  <canvas class="avatar-mini" width="96" height="96"
                          data-avatar-mini="{esc(json.dumps(entry_config))}"
                          aria-hidden="true"></canvas>
                  <a class="author-name" href="/profile/{quote(entry["username"])}">{esc(entry["display_name"])}</a>
                  {vote_form}
                </div>"""
            winner_html = ""
            if event["status"] == "finished":
                winner_entry = next(
                    (e for e in entries_by_event.get(event["id"], [])
                     if e["id"] == event["winner_entry_id"]), None)
                winner_html = (
                    f'<p>{icon("trophy")} Переможець: <strong>'
                    f'{esc(winner_entry["display_name"])}</strong> '
                    f'(@{esc(winner_entry["username"])}) — '
                    f'{winner_entry["vote_count"]} голосів. '
                    f'Нагорода: нагородний ящик.</p>'
                    if winner_entry else
                    '<p class="muted">Турнір завершено без учасників.</p>')
            event_items.append(f"""
            <article class="event-card">
              <h3>{kind_label}: {esc(event["title"])}</h3>
              {winner_html}
              <p class="muted">{esc(format_datetime(event["starts_at"]))} ·
                {event["rsvp_count"]} {plural_uk(event["rsvp_count"], ("учасник", "учасники", "учасників"))}</p>
              {f'<p>{esc(event["description"])}</p>' if event["description"] else ""}
              <div class="profile-actions">{actions}</div>
              {f'<div class="contest-entries">{entries_html}</div>' if entries_html else ""}
            </article>""")
        create_event = ""
        if viewer is not None and my_role:
            create_event = f"""
          <details>
            <summary>{self._p('Створити подію або турнір образів')}</summary>
            <form method="post" action="/groups/{quote(slug)}/events" class="form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label>Тип
                <select name="kind">
                  <option value="meetup">Подія / зустріч</option>
                  <option value="contest">Турнір образів</option>
                </select>
              </label>
              <label>Назва
                <input type="text" name="title" maxlength="80" required>
              </label>
              <label>Опис
                <textarea name="description" rows="2" maxlength="300"></textarea>
              </label>
              <label>Дата й час
                <input type="datetime-local" name="starts_at" required>
              </label>
              <button type="submit" class="btn btn-primary">{self._p('Створити')}</button>
            </form>
          </details>"""
        events_section = f"""
        <section class="card">
          <h2>{self._p('Події та турніри')}</h2>
          {''.join(event_items) or '<p class="muted">Подій ще немає.</p>'}
          {create_event}
        </section>"""
        members_count = group["member_count"]
        staff_section = ""
        if viewer is not None and my_role in ("owner", "moderator"):
            with connect(self.db_path) as conn:
                requests = conn.execute(
                    "SELECT u.id, u.username, u.display_name"
                    " FROM group_join_requests r"
                    " JOIN users u ON u.id = r.user_id"
                    " WHERE r.group_id = ? ORDER BY r.created_at LIMIT 100",
                    (group["id"],)).fetchall()
            request_items = "".join(f"""
              <p>{esc(r['display_name'])} (@{esc(r['username'])})
                <form method="post" class="inline-form"
                      action="/groups/{quote(slug)}/requests/{r['id']}/approve">
                  <input type="hidden" name="csrf_token"
                         value="{esc(viewer['csrf_token'])}">
                  <button type="submit" class="btn btn-primary">{self._p('Схвалити')}</button>
                </form>
                <form method="post" class="inline-form"
                      action="/groups/{quote(slug)}/requests/{r['id']}/reject">
                  <input type="hidden" name="csrf_token"
                         value="{esc(viewer['csrf_token'])}">
                  <button type="submit" class="btn btn-secondary">{self._p('Відхилити')}</button>
                </form></p>""" for r in requests)
            settings_form = ""
            if my_role == "owner":
                settings_form = f"""
              <form method="post" action="/groups/{quote(slug)}/settings"
                    class="form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <label>Приватність
                  <select name="privacy">
                    <option value="public"
                      {'selected' if group['privacy'] == 'public' else ''}>
                      Публічна</option>
                    <option value="private"
                      {'selected' if group['privacy'] == 'private' else ''}>
                      Приватна (вступ за схваленням)</option>
                  </select></label>
                <label>Опис
                  <textarea name="description" rows="2" maxlength="300">
{esc(group['description'])}</textarea></label>
                <label>Правила спільноти
                  <textarea name="rules" rows="3" maxlength="1000"
                    placeholder="Що тут прийнято, а що ні">
{esc(group['rules'])}</textarea></label>
                <button type="submit" class="btn btn-primary">
                  Зберегти налаштування</button>
              </form>"""
            staff_section = f"""
            <section class="card">
              <h2>{self._p('Керування спільнотою')}</h2>
              {request_items or '<p class="muted">Запитів на вступ немає.</p>'}
              {settings_form}
            </section>"""
        scene = "".join(
            f'<a class="scene-person" href="/profile/{quote(m["username"])}">'
            f'{self._mini_avatar(m)}<span>{esc(m["display_name"])}</span></a>'
            for m in members[:12])
        channel_items = "".join(
            f'<li><a href="/groups/{quote(slug)}/channels/{c["id"]}">'
            f'# {esc(c["name"])}</a> <span class="muted">'
            f'{esc(c["kind"])} · {c["message_count"]}</span></li>'
            for c in channels)
        channel_form = ""
        if viewer is not None and my_role in ("owner", "moderator"):
            channel_form = f"""
            <form method="post" action="/groups/{quote(slug)}/channels" class="form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label>Новий канал <input name="name" maxlength="60" required></label>
              <label>Тип <select name="kind">
                <option value="chat">Розмова</option>
                <option value="announce">Оголошення</option>
                <option value="looks">Образи</option></select></label>
              <label>Ціна доступу, монет (0 — безкоштовно; власник отримає
                90%, платформа 10%) <input type="number" name="price_coins"
                min="0" max="100000" value="0"></label>
              <button type="submit" class="btn btn-secondary" data-testid="channel-create">{self._p('Створити канал')}</button>
            </form>"""
        channels_section = f"""
        <section class="card"><h2>{self._p('Сцена спільноти')}</h2>
          <div class="community-scene">{scene}</div>
          <h2>{self._p('Канали')}</h2><ul class="channel-list">{channel_items or '<li class="muted">Каналів ще немає.</li>'}</ul>
          {channel_form}</section>"""
        with connect(self.db_path) as conn:
            drops = conn.execute(
                f"SELECT * FROM limited_editions WHERE group_id = ? AND {_ACTIVE_ITEM}"
                " ORDER BY id DESC LIMIT 20", (group["id"],)).fetchall()
        drop_items = "".join(
            f'<div class="person"><div class="person-meta">'
            f'<strong>{esc(d["title"])}</strong> '
            f'<span class="muted">тираж {d["minted"]}/{d["edition_size"]} · '
            f'{icon("coin", "icon coin-inline")} {d["price_coins"]} · спільноті '
            f'{d["community_share_percent"]}%</span></div>'
            + (f'<form method="post" action="/marketplace/editions/{d["id"]}/buy">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<input type="hidden" name="idem" '
               f'value="{secrets.token_urlsafe(12)}">'
               f'<button class="btn btn-primary" type="submit">{self._p('Купити')}</button></form>'
               if viewer is not None and group["my_role"] else "")
            + "</div>" for d in drops)
        drops_section = (f'<section class="card"><h2>{self._p('Дропи спільноти')}</h2>'
                         f'{drop_items}</section>') if drops else ""
        rules_section = ""
        if group["rules"]:
            rules_section = f"""
            <section class="card"><h2>{self._p('Правила спільноти')}</h2>
              <p>{esc(group['rules'])}</p></section>"""
        content = f"""
        <section class="card profile-card">
          <span class="avatar avatar-lg" aria-hidden="true">{icon('users')}</span>
          <h1>{esc(group["name"])}</h1>
          <p class="muted">/{esc(group["slug"])} ·
            {members_count} {plural_uk(members_count, ("учасник", "учасники", "учасників"))} ·
            власник: <a href="/profile/{quote(group["owner_username"])}">{esc(group["owner_name"])}</a></p>
          {f'<p>{esc(group["description"])}</p>' if group["description"] else ""}
          <div class="profile-actions">{membership}</div>
        </section>
        {channels_section}
        {drops_section}
        {rules_section}
        {staff_section}
        {composer}
        {events_section}
        {cards}
        {pager}
        <section class="card">
          <h2>{self._p('Учасники')}</h2>
          <div class="people-list">{member_items}</div>
          {report_group}
        </section>"""
        self._send_html(self._page(group["name"], content, viewer))

    def page_city(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            city = (self.query.get("city", [""])[0] or "").strip()[:60] \
                or (viewer["city"] or "")
            posts, comments = [], {}
            groups, events, people = [], [], []
            if city:
                ids = [row["id"] for row in conn.execute(
                    "SELECT p.id FROM posts p JOIN users u"
                    " ON u.id = p.author_id"
                    " WHERE ulower(u.city) = ulower(?)"
                    " AND p.status = 'published' AND p.audience = 'public'"
                    " AND u.is_private = 0 AND u.age_band = '18+'"
                    " ORDER BY p.id DESC LIMIT 30", (city,)).fetchall()]
                posts, comments = self._posts_by_ids(
                    conn, viewer["id"], ids)
                groups = conn.execute(
                    "SELECT g.slug, g.name, g.city FROM groups g"
                    " JOIN users o ON o.id = g.owner_id"
                    " WHERE ulower(g.city) = ulower(?)"
                    " AND g.privacy = 'public'"
                    " AND (o.age_band = '18+') = (? = 1)"
                    " ORDER BY g.id DESC LIMIT 20",
                    (city, 1 if viewer["age_band"] == "18+" else 0)
                ).fetchall()
                events = conn.execute(
                    "SELECT e.*, u.username AS organizer_username,"
                    " (SELECT COUNT(*) FROM city_event_rsvps r"
                    "  WHERE r.event_id = e.id) AS rsvp_count,"
                    " EXISTS(SELECT 1 FROM city_event_rsvps r"
                    "  WHERE r.event_id = e.id AND r.user_id = ?)"
                    "  AS rsvped"
                    " FROM city_events e JOIN users u"
                    " ON u.id = e.organizer_id"
                    " WHERE ulower(e.city) = ulower(?)"
                    " AND ? = 1 AND u.age_band = '18+'"
                    " AND e.starts_at > ? AND e.status = 'open'"
                    " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                    "  (b.blocker_id = ? AND b.blocked_id = e.organizer_id)"
                    "  OR (b.blocker_id = e.organizer_id"
                    "      AND b.blocked_id = ?))"
                    " ORDER BY e.starts_at LIMIT 20",
                    (viewer["id"], city,
                     1 if viewer["age_band"] == "18+" else 0, now_iso(),
                     viewer["id"], viewer["id"])).fetchall()
                if viewer["age_band"] == "18+":
                    people = conn.execute(
                        "SELECT username, display_name FROM users"
                        " WHERE ulower(city) = ulower(?)"
                        " AND age_band = '18+' AND is_private = 0"
                        " AND is_ai = 0 AND id <> ?"
                        " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                        "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                        "  OR (b.blocker_id = users.id"
                        "      AND b.blocked_id = ?))"
                        " ORDER BY follower_count DESC LIMIT 20",
                        (city, viewer["id"], viewer["id"],
                         viewer["id"])).fetchall()
        adult = viewer["age_band"] == "18+"
        city_form = f"""
        <section class="card">
          <h2>{self._p('Моє місто')}</h2>
          <p class="muted">Місто обираєте ви самі — точну геолокацію ми
             не збираємо. {'Місто видно іншим дорослим у вашому місті.'
             if adult else 'Для неповнолітніх місто нікому не показується.'}</p>
          <form method="post" action="/settings/city" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Місто <input type="text" name="city" maxlength="60"
                   value="{esc(viewer['city'] or '')}"
                   placeholder="Наприклад: Київ"></label>
            <button type="submit" class="btn btn-primary">{self._p('Зберегти')}</button>
          </form>
          <form method="get" action="/city" class="form">
            <label>Переглянути інше місто
              <input type="text" name="city" maxlength="60"
                     value="{esc(city)}"></label>
            <button type="submit" class="btn btn-secondary">{self._p('Показати')}</button>
          </form>
        </section>"""
        if not city:
            content = f"<h1>{self._p('Моє місто')}</h1>{city_form}"
            return self._send_html(self._page("Моє місто", content, viewer))
        event_items = "".join(
            f'<li><strong>{esc(e["title"])}</strong> · '
            f'{esc(format_datetime(e["starts_at"]))} · '
            f'{icon("pin")} {esc(e["place"])} · організатор '
            f'<a href="/u/{esc(e["organizer_username"])}">'
            f'@{esc(e["organizer_username"])}</a> · '
            f'йдуть: {e["rsvp_count"]}'
            + (f'<form method="post" class="inline-form" '
               f'action="/city/events/{e["id"]}/rsvp">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary">'
               f'{"Не йду" if e["rsvped"] else "Йду"}</button></form>'
               if adult else "")
            + (f' · квиток {icon("coin", "icon coin-inline")} {e["price_coins"]} '
               f'(організатор отримає '
               f'{recipient_split(e["price_coins"], 10)[0]})'
               + (f'<form method="post" class="inline-form" '
                  f'action="/city/events/{e["id"]}/ticket">'
                  f'<input type="hidden" name="csrf_token" '
                  f'value="{esc(viewer["csrf_token"])}">'
                  f'<button type="submit" class="btn btn-primary">'
                  f'Купити квиток</button></form>' if adult else "")
               if e["price_coins"] else "")
            + (f'<p class="muted">{esc(e["description"])}</p>'
               if e["description"] else "")
            + "</li>"
            for e in events) or '<li class="muted">Подій поки немає.</li>'
        create_event = f"""
          <form method="post" action="/city/events" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <input type="hidden" name="city" value="{esc(city)}">
            <label>Назва <input type="text" name="title" maxlength="120"
                   required></label>
            <label>Публічне місце (кавʼярня, парк, площа)
              <input type="text" name="place" maxlength="120" required></label>
            <label>Коли <input type="datetime-local" name="starts_at"
                   required></label>
            <label>Опис <textarea name="description" maxlength="500"
                   rows="2"></textarea></label>
            <label>Квиток, монет (0 — безкоштовно; організатор отримає
              90%, платформа 10%) <input type="number" name="price_coins"
              min="0" max="100000" value="0"></label>
            <button type="submit" class="btn btn-primary">
              Створити подію</button>
          </form>""" if adult else (
            '<p class="muted">Офлайн-події доступні лише дорослим.</p>')
        content = f"""
        <h1>{icon("pin")} {esc(city)}</h1>
        {city_form}
        <section class="card">
          <h2>{self._p('Події міста')}</h2>
          <p class="muted">Зустрічайтеся лише в публічних місцях, розкажіть
             близьким про план і ніколи не надсилайте гроші незнайомцям.
             Список учасників бачить тільки організатор.</p>
          <ul>{event_items}</ul>
          {create_event}
        </section>
        <section class="card">
          <h2>{self._p('Спільноти міста')}</h2>
          <ul>{''.join(
              f'<li><a href="/groups/{esc(g["slug"])}">{esc(g["name"])}</a></li>'
              for g in groups) or '<li class="muted">Поки немає.</li>'}</ul>
        </section>
        {f'''<section class="card"><h2>{self._p('Люди міста')}</h2><ul>{''.join(
            f'<li><a href="/u/{esc(p["username"])}">'
            f'{esc(p["display_name"])}</a> @{esc(p["username"])}</li>'
            for p in people) or '<li class="muted">Поки нікого.</li>'}</ul>
        </section>''' if adult else ""}
        <h2>{self._p('Стрічка міста')}</h2>
        {''.join(self._post_card(p, comments.get(p["id"], []), viewer)
                 for p in posts)
         or '<p class="muted">Дописів із цього міста поки немає.</p>'}"""
        self._send_html(self._page(f"Місто {city}", content, viewer))

    def action_set_city(self) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            city = str(data.get("city") or "").strip()[:60]
            if city and moderation.classify_text(city)["action"] == "hold":
                return self._error("Назва міста неприйнятна.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute("UPDATE users SET city = ? WHERE id = ?",
                             (city, viewer["id"]))
        self._redirect("/city")

    def action_create_city_event(self) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            if viewer["age_band"] != "18+" or viewer["is_ai"]:
                return self._error(
                    "Офлайн-події створюють лише дорослі.",
                    HTTPStatus.FORBIDDEN)
            city = str(data.get("city") or "").strip()[:60]
            title = str(data.get("title") or "").strip()[:120]
            place = str(data.get("place") or "").strip()[:120]
            description = str(data.get("description") or "").strip()[:500]
            starts_raw = str(data.get("starts_at") or "").strip()
            try:
                starts = datetime.fromisoformat(starts_raw)
                if starts.tzinfo is None:
                    starts = starts.replace(tzinfo=timezone.utc)
            except ValueError:
                return self._error("Вкажіть дату й час події.",
                                   HTTPStatus.BAD_REQUEST)
            if not city or not title or not place:
                return self._error("Заповніть місто, назву й місце.",
                                   HTTPStatus.BAD_REQUEST)
            if starts <= datetime.now(timezone.utc):
                return self._error("Подія має бути в майбутньому.",
                                   HTTPStatus.BAD_REQUEST)
            if moderation.classify_text(title + " " + description)["action"] == "hold":
                return self._error("Опис події неприйнятний.",
                                   HTTPStatus.BAD_REQUEST)
            try:
                price = min(100000, max(0, int(data.get("price_coins") or 0)))
            except (TypeError, ValueError):
                price = 0
            with conn:
                cur = conn.execute(
                    "INSERT INTO city_events (organizer_id, city, title,"
                    " place, description, starts_at, price_coins, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (viewer["id"], city, title, place, description,
                     starts.astimezone(timezone.utc).isoformat(
                         timespec="seconds"), price, now_iso()))
                event_id = cur.lastrowid
        if self._wants_json():
            return self._send_json({"ok": True, "id": event_id,
                                    "price_coins": price},
                                   HTTPStatus.CREATED)
        self._redirect(f"/city?city={quote(city)}")

    def action_city_event_rsvp(self, event_id: int) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            if viewer["age_band"] != "18+":
                return self._error("Офлайн-події лише для дорослих.",
                                   HTTPStatus.FORBIDDEN)
            event = conn.execute(
                "SELECT * FROM city_events WHERE id = ? AND status = 'open'"
                " AND starts_at > ?", (event_id, now_iso())).fetchone()
            if event is None:
                return self._error("Подію не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            blocked = conn.execute(
                "SELECT 1 FROM blocks WHERE"
                " (blocker_id = ? AND blocked_id = ?)"
                " OR (blocker_id = ? AND blocked_id = ?)",
                (viewer["id"], event["organizer_id"],
                 event["organizer_id"], viewer["id"])).fetchone()
            if blocked:
                return self._error("Подія недоступна.", HTTPStatus.FORBIDDEN)
            existing = conn.execute(
                "SELECT 1 FROM city_event_rsvps WHERE event_id = ?"
                " AND user_id = ?", (event_id, viewer["id"])).fetchone()
            if (not existing and event["price_coins"]
                    and event["organizer_id"] != viewer["id"]
                    and conn.execute(
                        "SELECT 1 FROM event_tickets WHERE event_id = ?"
                        " AND user_id = ?",
                        (event_id, viewer["id"])).fetchone() is None):
                return self._error(
                    "Подія платна: спочатку купіть квиток.",
                    HTTPStatus.FORBIDDEN)
            with conn:
                if existing:
                    conn.execute(
                        "DELETE FROM city_event_rsvps WHERE event_id = ?"
                        " AND user_id = ?", (event_id, viewer["id"]))
                else:
                    conn.execute(
                        "INSERT INTO city_event_rsvps (event_id, user_id,"
                        " created_at) VALUES (?, ?, ?)",
                        (event_id, viewer["id"], now_iso()))
        self._redirect(f"/city?city={quote(event['city'])}")



    def action_create_channel(self, slug: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = self._group_row(conn, slug, user["id"])
        if group is None or group["my_role"] not in ("owner", "moderator"):
            conn.close()
            return self._error("Канали створюють власник і модератори.",
                               HTTPStatus.FORBIDDEN)
        name = str(data.get("name") or "").strip()[:60]
        kind = str(data.get("kind") or "chat")
        if not name or kind not in ("chat", "announce", "looks"):
            conn.close()
            return self._error("Вкажіть назву й тип каналу.", HTTPStatus.BAD_REQUEST)
        try:
            price = min(100000, max(0, int(data.get("price_coins") or 0)))
        except (TypeError, ValueError):
            price = 0
        if price and user["age_band"] != "18+":
            conn.close()
            return self._error("Платні канали створюють лише дорослі.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            cur = conn.execute(
                "INSERT INTO group_channels (group_id, name, kind, created_by,"
                " price_coins, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (group["id"], name, kind, user["id"], price, now_iso()))
            channel_id = cur.lastrowid
        if self._wants_json():
            conn.close()
            return self._send_json({"ok": True, "id": channel_id,
                                    "price_coins": price},
                                   HTTPStatus.CREATED)
        conn.close()
        self._back(f"/groups/{quote(slug)}")

    def action_buy_channel(self, slug: str, channel_id: int) -> None:
        """Платний канал спільноти (№69): 90% власнику, 10% платформі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = self._group_row(conn, slug, user["id"])
        channel = None
        if group is not None:
            channel = conn.execute(
                "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
                (channel_id, group["id"])).fetchone()
        if group is None or channel is None or not channel["price_coins"] \
                or not group["my_role"]:
            conn.close()
            return self._error("Платний канал не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if group["owner_id"] == user["id"]:
            conn.close()
            return self._error("Власник уже має доступ до свого каналу.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], group["owner_id"]):
            conn.close()
            return self._error("Канал недоступний.", HTTPStatus.FORBIDDEN)
        price = channel["price_coins"]
        try:
            with immediate(conn):
                conn.execute(
                    "INSERT INTO channel_access (channel_id, user_id,"
                    " price_coins, created_at) VALUES (?, ?, ?, ?)",
                    (channel_id, user["id"], price, now_iso()))
                owner_share, platform_share = pay_split(
                    conn, user["id"], group["owner_id"], price,
                    "community_channel", channel_id,
                    pricing.COMMISSIONS["community_channel_percent"])
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Не вистачає монет або доступ уже куплено.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "price": price,
                             "owner_share": owner_share,
                             "platform_share": platform_share})
        else:
            self._redirect(f"/groups/{quote(slug)}/channels/{channel_id}")

    def action_channel_message(self, slug: str, channel_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = self._group_row(conn, slug, user["id"])
        channel = None
        if group is not None:
            channel = conn.execute(
                "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
                (channel_id, group["id"])).fetchone()
        if group is None or channel is None or not group["my_role"]:
            conn.close()
            return self._error("Канал недоступний.", HTTPStatus.FORBIDDEN)
        owner_age = conn.execute(
            "SELECT age_band FROM users WHERE id = ?",
            (group["owner_id"],)).fetchone()
        if owner_age is not None and (owner_age["age_band"] == "18+") != \
                (user["age_band"] == "18+"):
            conn.close()
            return self._error(
                "Спільноти дорослих і неповнолітніх розділені.",
                HTTPStatus.FORBIDDEN)
        if channel["price_coins"] and group["my_role"] not in (
                "owner", "moderator") and conn.execute(
                "SELECT 1 FROM channel_access WHERE channel_id = ?"
                " AND user_id = ?", (channel_id, user["id"])).fetchone() is None:
            conn.close()
            return self._error("Спочатку купіть доступ до каналу.",
                               HTTPStatus.FORBIDDEN)
        if channel["kind"] == "announce" and group["my_role"] not in (
                "owner", "moderator"):
            conn.close()
            return self._error("Оголошення пишуть власник і модератори.",
                               HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()[:1000]
        if not body:
            conn.close()
            return self._error("Повідомлення порожнє.", HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO channel_messages (channel_id, author_id, body,"
                " created_at) VALUES (?, ?, ?, ?)",
                (channel_id, user["id"], body, now_iso()))
        conn.close()
        self._back(f"/groups/{quote(slug)}/channels/{channel_id}")

    def action_create_group_chat(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        title = str(data.get("title") or "").strip()[:60]
        kind = data.get("kind", "group")
        if kind not in ("group", "channel") or self._is_restricted(user):
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        raw = data.get("usernames")
        if isinstance(raw, list):
            names = [str(n).strip().lstrip("@") for n in raw if str(n).strip()]
        else:
            names = [n.strip().lstrip("@")
                     for n in str(raw or "").split(",") if n.strip()]
        if not title or (not names and kind != "channel") or len(names) > 49:
            conn.close()
            return self._error(
                "Назва й 1–49 учасників групового чату.",
                HTTPStatus.BAD_REQUEST)
        conn.execute("BEGIN IMMEDIATE")
        member_ids = []
        for name in names:
            row = conn.execute(
                "SELECT id FROM users WHERE username = ? COLLATE NOCASE",
                (name,)).fetchone()
            if row is None:
                conn.close()
                return self._error(f"Користувача @{name} не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            problem = self._chat_member_check(conn, user, row["id"])
            if problem == "minor":
                conn.close()
                return self._error(
                    "Неповнолітніх у чат додають лише взаємні підписники.",
                    HTTPStatus.FORBIDDEN)
            if problem:
                conn.close()
                return self._error("Додати цього учасника недоступно.",
                                   HTTPStatus.FORBIDDEN)
            if row["id"] != user["id"] and row["id"] not in member_ids:
                member_ids.append(row["id"])
        if not member_ids and kind == "group":
            conn.close()
            return self._error("Назва й 1–49 учасників групового чату.", HTTPStatus.BAD_REQUEST)
        for i, a_id in enumerate(member_ids):
            a_row = conn.execute(
                "SELECT id, age_band FROM users WHERE id = ?",
                (a_id,)).fetchone()
            for b_id in member_ids[i + 1:]:
                # sec-fresh4 P0-3: попарно — не лише вік, а й блоки між
                # будь-якими двома учасниками, не тільки зі створювачем.
                if self._chat_member_check(
                        conn, {"id": a_id, "age_band": a_row["age_band"]},
                        b_id) is not None:
                    conn.close()
                    return self._error(
                        "Цих учасників не можна зібрати в один чат.",
                        HTTPStatus.FORBIDDEN)
        with conn:
            cursor = conn.execute(
                "INSERT INTO chat_groups (title, owner_id, created_at, kind)"
                " VALUES (?, ?, ?, ?)", (title, user["id"], now_iso(), kind))
            chat_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO chat_group_members"
                " (chat_id, user_id, role, joined_at)"
                " VALUES (?, ?, 'owner', ?)",
                (chat_id, user["id"], now_iso()))
            conn.executemany(
                "INSERT INTO chat_group_members"
                " (chat_id, user_id, role, joined_at)"
                " VALUES (?, ?, 'member', ?)",
                [(chat_id, mid, now_iso()) for mid in member_ids])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": chat_id,
                             "members": len(member_ids) + 1},
                            HTTPStatus.CREATED)
        else:
            self._redirect(f"/chats/{chat_id}")

    def action_send_group_message(self, chat_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._is_restricted(user):
            conn.close()
            return self._error("Акаунт тимчасово обмежено.",
                               HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()
        if not body or len(body) > LIMITS["message"]:
            conn.close()
            return self._error("Повідомлення порожнє або завелике.",
                               HTTPStatus.BAD_REQUEST)
        conn.execute("BEGIN IMMEDIATE")
        member = conn.execute(
            "SELECT c.* FROM chat_group_members m JOIN chat_groups c ON c.id=m.chat_id"
            " WHERE m.chat_id=? AND m.user_id=?", (chat_id, user["id"])).fetchone()
        if member is None:
            conn.close()
            return self._error("Чат не знайдено.", HTTPStatus.NOT_FOUND)
        topic = chat_spaces.number(data.get("topic", 0))
        if (member["kind"] == "channel" and member["owner_id"] != user["id"]) or (topic and not conn.execute(
                "SELECT 1 FROM chat_topics WHERE id=? AND chat_id=? AND closed=0", (topic, chat_id)).fetchone()):
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        scope = chat_spaces.group_scope(chat_id,topic)
        if not self._claim_message(conn, user["id"], scope, data, body):
            return
        forwarded = self._forward_author(conn, user, data, body)
        if forwarded is None:
            conn.close()
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        with conn:
            target = str(data.get("reply_to") or "")
            original = None
            if target.isdecimal() and len(target) <= 18:
                original = conn.execute("SELECT id, body FROM chat_group_messages WHERE chat_id=? AND id=? AND topic_id=?",
                                        (chat_id, int(target), topic)).fetchone()
            cursor = conn.execute(
                "INSERT INTO chat_group_messages (chat_id, sender_id, body,"
                " created_at, reply_to_id, quote_text,topic_id, forwarded_author_id, forwarded_label)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (chat_id, user["id"], body, now_iso(), original["id"] if original else None,
                 quoted_part(data, original), topic, *forwarded))
            if member["kind"] == "group":
                chat_spaces.bot_reply(conn, chat_id, topic, member["owner_id"], body, cursor.lastrowid, now_iso())
            conn.execute("UPDATE chat_groups SET revision=revision+1 WHERE id=?", (chat_id,))
            self._finish_message(conn, user["id"], scope, data, cursor.lastrowid)
            chat_spaces.mark_read(conn, chat_id, topic, user["id"], cursor.lastrowid)
        message_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": message_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect(f"/chats/{chat_id}" + (f"?topic={topic}" if topic else ""))

    def action_leave_group_chat(self, chat_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with immediate(conn):
            left = chat_spaces.leave(conn, chat_id, user["id"])
        conn.close()
        if not left:
            return self._error("Чат не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "left": True})
        else:
            self._redirect("/messages")


    def action_create_group(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        name = str(data.get("name") or "").strip()
        description = str(data.get("description") or "").strip()
        slug = str(data.get("slug") or "").strip().lower() or slugify(name)
        language = str(data.get("language") or "").strip().lower()[:10]
        city = str(data.get("city") or "").strip()[:60]
        category = str(data.get("category") or "").strip()[:40]
        privacy = str(data.get("privacy") or "public")
        if privacy not in ("public", "private"):
            privacy = "public"
        if user["age_band"] != "18+":
            privacy = "private"
        kind = str(data.get("kind") or "community")
        if kind not in ("community", "campus"):
            kind = "community"
        if language and not i18n.is_supported(language):
            conn.close()
            return self._error("Невідомий код мови спільноти.",
                               HTTPStatus.BAD_REQUEST)
        if not name or len(name) > LIMITS["group_name"]:
            conn.close()
            return self._error(
                f"Назва спільноти — від 1 до {LIMITS['group_name']} символів.",
                HTTPStatus.BAD_REQUEST)
        if len(description) > LIMITS["group_description"]:
            conn.close()
            return self._error(
                f"Опис — щонайбільше {LIMITS['group_description']} символів.",
                HTTPStatus.BAD_REQUEST)
        if not GROUP_SLUG_RE.fullmatch(slug):
            conn.close()
            return self._error(
                "Адреса спільноти: 3–40 символів, латиниця, цифри й дефіси.",
                HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO groups (slug, name, description, owner_id,"
                    " language, city, category, kind, privacy, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (slug, name, description, user["id"], language, city,
                     category, kind, privacy, now_iso()))
                conn.execute(
                    "INSERT INTO group_members (group_id, user_id, role, joined_at)"
                    " VALUES (?, ?, 'owner', ?)",
                    (cursor.lastrowid, user["id"], now_iso()))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Спільнота з такою адресою вже існує.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "slug": slug}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_membership(self, slug: str, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = conn.execute("SELECT * FROM groups WHERE slug = ?",
                             (slug,)).fetchone()
        if group is None:
            conn.close()
            return self._error("Спільноту не знайдено.", HTTPStatus.NOT_FOUND)
        member = conn.execute(
            "SELECT role FROM group_members WHERE group_id = ? AND user_id = ?",
            (group["id"], user["id"])).fetchone()
        if action == "join":
            owner = conn.execute(
                "SELECT age_band FROM users WHERE id = ?",
                (group["owner_id"],)).fetchone()
            if owner is not None and (
                    (owner["age_band"] == "18+") !=
                    (user["age_band"] == "18+")
                    or ("13-15" in {owner["age_band"], user["age_band"]}
                        and owner["age_band"] != user["age_band"])):
                conn.close()
                return self._error(
                    "Спільноти дорослих і неповнолітніх розділені.",
                    HTTPStatus.FORBIDDEN)
            if self._block_between(conn, user["id"], group["owner_id"]):
                conn.close()
                return self._error("Долучитися до цієї спільноти недоступно.",
                                   HTTPStatus.FORBIDDEN)
            if member is not None:
                result = {"ok": True, "member": True}
            elif group["privacy"] == "private":
                with conn:
                    conn.execute(
                        "INSERT OR IGNORE INTO group_join_requests"
                        " (group_id, user_id, created_at) VALUES (?, ?, ?)",
                        (group["id"], user["id"], now_iso()))
                result = {"ok": True, "member": False, "requested": True}
            else:
                with conn:
                    conn.execute(
                        "INSERT OR IGNORE INTO group_members"
                        " (group_id, user_id, role, joined_at)"
                        " VALUES (?, ?, 'member', ?)",
                        (group["id"], user["id"], now_iso()))
                result = {"ok": True, "member": True}
        elif action == "leave":
            if member is not None and member["role"] == "owner":
                conn.close()
                return self._error(
                    "Власник не може покинути власну спільноту; "
                    "її можна видалити.", HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute(
                    "DELETE FROM group_members WHERE group_id = ? AND user_id = ?",
                    (group["id"], user["id"]))
            result = {"ok": True, "member": False}
        else:  # delete
            if group["owner_id"] != user["id"]:
                conn.close()
                return self._error("Видалити спільноту може лише власник.",
                                   HTTPStatus.FORBIDDEN)
            with conn:
                conn.execute("DELETE FROM groups WHERE id = ?", (group["id"],))
            result = {"ok": True, "deleted": True}
        conn.close()
        if self._wants_json():
            self._send_json(result)
        elif action == "delete":
            self._redirect("/groups")
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_request(self, slug: str, requester_id: int,
                             action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = self._group_staff(conn, slug, user["id"])
        if group is None or group["my_role"] not in ("owner", "moderator"):
            conn.close()
            return self._error("Запити розглядають власник і модератори.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            cursor = conn.execute(
                "DELETE FROM group_join_requests"
                " WHERE group_id = ? AND user_id = ?",
                (group["id"], requester_id))
            if cursor.rowcount == 1 and action == "approve":
                ages = conn.execute(
                    "SELECT (SELECT age_band FROM users WHERE id = ?)"
                    " AS owner_age, (SELECT age_band FROM users"
                    " WHERE id = ?) AS requester_age",
                    (group["owner_id"], requester_id)).fetchone()
                if (ages["owner_age"] == "18+") != \
                        (ages["requester_age"] == "18+") or (
                        "13-15" in {ages["owner_age"], ages["requester_age"]}
                        and ages["owner_age"] != ages["requester_age"]):
                    conn.close()
                    return self._error(
                        "Спільноти дорослих і неповнолітніх розділені.",
                        HTTPStatus.FORBIDDEN)
                conn.execute(
                    "INSERT OR IGNORE INTO group_members"
                    " (group_id, user_id, role, joined_at)"
                    " VALUES (?, ?, 'member', ?)",
                    (group["id"], requester_id, now_iso()))
        conn.close()
        if cursor.rowcount != 1:
            return self._error("Запит не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "approved": action == "approve"})
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_member_role(self, slug: str, username: str,
                                 action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        group = self._group_staff(conn, slug, user["id"])
        if group is None:
            conn.close()
            return self._error("Спільноту не знайдено.",
                               HTTPStatus.NOT_FOUND)
        target = conn.execute(
            "SELECT u.id, gm.role FROM users u"
            " JOIN group_members gm ON gm.user_id = u.id"
            " AND gm.group_id = ? WHERE u.username = ? COLLATE NOCASE",
            (group["id"], username)).fetchone()
        if target is None or target["role"] == "owner":
            conn.close()
            return self._error("Учасника не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if action in ("promote", "demote"):
            if group["owner_id"] != user["id"]:
                conn.close()
                return self._error("Ролі призначає власник.",
                                   HTTPStatus.FORBIDDEN)
            new_role = "moderator" if action == "promote" else "member"
            with conn:
                conn.execute(
                    "UPDATE group_members SET role = ?"
                    " WHERE group_id = ? AND user_id = ?",
                    (new_role, group["id"], target["id"]))
            result = {"ok": True, "role": new_role}
        else:  # remove: owner or moderator (not moderators by moderators)
            if group["my_role"] not in ("owner", "moderator") or (
                    group["my_role"] == "moderator"
                    and target["role"] == "moderator"):
                conn.close()
                return self._error("Видаляти учасників можуть власник"
                                   " і модератори.", HTTPStatus.FORBIDDEN)
            with conn:
                conn.execute(
                    "DELETE FROM group_members"
                    " WHERE group_id = ? AND user_id = ?",
                    (group["id"], target["id"]))
            result = {"ok": True, "removed": True}
        conn.close()
        if self._wants_json():
            self._send_json(result)
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_group_call_start(self, slug: str, channel_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        mode = str(data.get("mode") or "audio")
        if mode not in ("audio", "video", "avatar"):
            mode = "audio"
        group, channel, problem = self._group_call_channel(
            conn, slug, channel_id, user)
        if problem:
            conn.close()
            return self._error(problem[0], problem[1])
        if user["is_ai"]:
            conn.close()
            return self._error("ШІ-персонажі не беруть участі у дзвінках.",
                               HTTPStatus.FORBIDDEN)
        created = False
        outcome_error = None
        state = sfu = None
        with immediate(conn):
            room = conn.execute(
                "SELECT * FROM group_call_rooms WHERE channel_id = ?"
                " AND status = 'active'", (channel_id,)).fetchone()
            if room is not None:
                active = conn.execute(
                    "SELECT COUNT(*) FROM group_call_participants"
                    " WHERE room_id = ? AND left_at IS NULL"
                    " AND kicked_at IS NULL", (room["id"],)).fetchone()[0]
                stale = room["created_at"] < (
                    datetime.now(timezone.utc)
                    - timedelta(minutes=2)).isoformat(timespec="seconds")
                if active == 0 and stale:
                    conn.execute(
                        "UPDATE group_call_rooms SET status = 'ended',"
                        " ended_at = ? WHERE id = ?",
                        (now_iso(), room["id"]))
                    room = None
            if room is None:
                recent = (datetime.now(timezone.utc)
                          - timedelta(minutes=10)).isoformat(
                              timespec="seconds")
                attempts = conn.execute(
                    "SELECT COUNT(*) FROM group_call_rooms"
                    " WHERE host_id = ? AND created_at >= ?",
                    (user["id"], recent)).fetchone()[0]
                if attempts >= 5:
                    outcome_error = (
                        "Забагато групових дзвінків. Зачекайте трохи.",
                        HTTPStatus.TOO_MANY_REQUESTS,
                        [("Retry-After", "600")])
                    room_id = None
                else:
                    cur = conn.execute(
                        "INSERT INTO group_call_rooms"
                        " (group_id, channel_id, host_id, mode, created_at)"
                        " VALUES (?, ?, ?, ?, ?)",
                        (group["id"], channel_id, user["id"], mode,
                         now_iso()))
                    room_id = cur.lastrowid
                    created = True
            else:
                room_id = room["id"]
            if outcome_error is None:
                room = self._group_call_room(conn, room_id)
                problem_text = self._join_group_call(conn, room, user, mode)
                if problem_text:
                    if created:
                        conn.execute(
                            "UPDATE group_call_rooms SET status = 'ended',"
                            " ended_at = ? WHERE id = ?",
                            (now_iso(), room_id))
                    outcome_error = (problem_text, HTTPStatus.FORBIDDEN, None)
                else:
                    state = self._group_call_state(conn, room, user)
                    sfu = self._livekit_token(room, user, True)
        conn.close()
        if outcome_error:
            return self._error(outcome_error[0], outcome_error[1],
                               outcome_error[2])
        self._send_json({"ok": True, "created": created, "room": state,
                         "sfu": sfu},
                        HTTPStatus.CREATED if created else HTTPStatus.OK)


    def action_group_call(self, room_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        room = self._group_call_room(conn, room_id)
        if room is None:
            conn.close()
            return self._error("Дзвінок не знайдено.", HTTPStatus.NOT_FOUND)
        group, _, problem = self._group_call_channel(
            conn, room["group_slug"], room["channel_id"], user)
        if problem:
            conn.close()
            return self._error(problem[0], problem[1])
        if action == "join":
            mode = str(data.get("mode") or room["mode"])
            if mode not in ("audio", "video", "avatar"):
                mode = "audio"
            outcome_error = None
            state = sfu = None
            with immediate(conn):
                room = self._group_call_room(conn, room_id)
                if room["status"] != "active":
                    outcome_error = ("Дзвінок уже завершено.",
                                     HTTPStatus.CONFLICT)
                else:
                    problem_text = self._join_group_call(
                        conn, room, user, mode)
                    if problem_text:
                        outcome_error = (problem_text, HTTPStatus.FORBIDDEN)
                    else:
                        state = self._group_call_state(conn, room, user)
                        sfu = self._livekit_token(room, user, True)
            conn.close()
            if outcome_error:
                return self._error(outcome_error[0], outcome_error[1])
            return self._send_json({"ok": True, "room": state, "sfu": sfu})

        participant = conn.execute(
            "SELECT * FROM group_call_participants WHERE room_id = ?"
            " AND user_id = ? AND left_at IS NULL AND kicked_at IS NULL",
            (room_id, user["id"])).fetchone()
        staff = (room["host_id"] == user["id"]
                 or group["my_role"] in ("owner", "moderator"))
        if action == "signal":
            if participant is None or room["status"] != "active":
                conn.close()
                return self._error("Ви не у цьому дзвінку.",
                                   HTTPStatus.FORBIDDEN)
            kind = str(data.get("kind") or "")
            payload = data.get("payload")
            recipient = None
            if data.get("to_id") is not None:
                try:
                    recipient_id = int(data["to_id"])
                except (TypeError, ValueError):
                    recipient_id = 0
                recipient = conn.execute(
                    "SELECT u.* FROM users u"
                    " JOIN group_call_participants p"
                    "  ON p.user_id = u.id AND p.room_id = ?"
                    "  AND p.left_at IS NULL AND p.kicked_at IS NULL"
                    " WHERE u.id = ?", (room_id, recipient_id)).fetchone()
            else:
                name = str(data.get("to") or "").strip().lstrip("@")
                recipient = conn.execute(
                    "SELECT u.* FROM users u"
                    " JOIN group_call_participants p"
                    "  ON p.user_id = u.id AND p.room_id = ?"
                    "  AND p.left_at IS NULL AND p.kicked_at IS NULL"
                    " WHERE u.username = ? COLLATE NOCASE",
                    (room_id, name)).fetchone()
            if kind not in ("offer", "answer", "ice") or payload is None \
                    or recipient is None or recipient["id"] == user["id"]:
                conn.close()
                return self._error("Некоректний сигнал дзвінка.",
                                   HTTPStatus.BAD_REQUEST)
            if self._block_between(conn, user["id"], recipient["id"]) or (
                    (user["age_band"] != "18+"
                     or recipient["age_band"] != "18+")
                    and not self._mutual_followers(
                        conn, user["id"], recipient["id"])):
                conn.close()
                return self._error("Сигнал недоступний.",
                                   HTTPStatus.FORBIDDEN)
            payload_text = json.dumps(payload)
            if len(payload_text) > 20000:
                conn.close()
                return self._error("Сигнал завеликий.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            with conn:
                cur = conn.execute(
                    "INSERT INTO webrtc_signals"
                    " (sender_id, recipient_id, kind, payload,"
                    " group_call_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], recipient["id"], kind, payload_text,
                     room_id, now_iso()))
                signal_id = cur.lastrowid
            conn.close()
            return self._send_json({"ok": True, "id": signal_id},
                                   HTTPStatus.CREATED)

        if action == "mute":
            if participant is None:
                conn.close()
                return self._error("Ви не у цьому дзвінку.",
                                   HTTPStatus.FORBIDDEN)
            muted = 0 if participant["muted"] else 1
            with conn:
                conn.execute(
                    "UPDATE group_call_participants SET muted = ?"
                    " WHERE room_id = ? AND user_id = ?",
                    (muted, room_id, user["id"]))
            conn.close()
            return self._send_json({
                "ok": True,
                "muted": bool(muted or participant["moderator_muted"])})

        if action == "moderate":
            if not staff:
                conn.close()
                return self._error("Модерація дзвінка недоступна.",
                                   HTTPStatus.FORBIDDEN)
            moderation = str(data.get("moderation") or "")
            name = str(data.get("user") or "").strip().lstrip("@")
            target = conn.execute(
                "SELECT u.id FROM users u"
                " JOIN group_call_participants p ON p.user_id = u.id"
                "  AND p.room_id = ? AND p.left_at IS NULL"
                "  AND p.kicked_at IS NULL"
                " WHERE u.username = ? COLLATE NOCASE",
                (room_id, name)).fetchone()
            if moderation not in ("mute", "unmute", "kick") \
                    or target is None or target["id"] == user["id"] \
                    or (target["id"] == room["host_id"]
                        and group["my_role"] != "owner"):
                conn.close()
                return self._error("Дія модерації недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                if moderation == "kick":
                    conn.execute(
                        "UPDATE group_call_participants"
                        " SET kicked_at = ?, left_at = ?"
                        " WHERE room_id = ? AND user_id = ?",
                        (now_iso(), now_iso(), room_id, target["id"]))
                else:
                    conn.execute(
                        "UPDATE group_call_participants"
                        " SET moderator_muted = ?"
                        " WHERE room_id = ? AND user_id = ?",
                        (1 if moderation == "mute" else 0,
                         room_id, target["id"]))
            conn.close()
            return self._send_json({"ok": True, "moderation": moderation,
                                    "user": name})

        if action == "end":
            if not staff:
                conn.close()
                return self._error("Завершити дзвінок може ведучий"
                                   " або модератор.",
                                   HTTPStatus.FORBIDDEN)
            with immediate(conn):
                conn.execute(
                    "UPDATE group_call_rooms SET status = 'ended',"
                    " ended_at = ? WHERE id = ? AND status = 'active'",
                    (now_iso(), room_id))
                conn.execute(
                    "UPDATE group_call_participants SET left_at = ?"
                    " WHERE room_id = ? AND left_at IS NULL",
                    (now_iso(), room_id))
            conn.close()
            return self._send_json({"ok": True, "status": "ended"})

        # leave
        if participant is None:
            conn.close()
            return self._send_json({"ok": True, "status": room["status"]})
        with immediate(conn):
            conn.execute(
                "UPDATE group_call_participants SET left_at = ?"
                " WHERE room_id = ? AND user_id = ?",
                (now_iso(), room_id, user["id"]))
            remaining = self._group_call_participants(conn, room_id)
            if not remaining:
                conn.execute(
                    "UPDATE group_call_rooms SET status = 'ended',"
                    " ended_at = ? WHERE id = ?", (now_iso(), room_id))
            elif room["host_id"] == user["id"]:
                conn.execute(
                    "UPDATE group_call_rooms SET host_id = ? WHERE id = ?",
                    (remaining[0]["user_id"], room_id))
        conn.close()
        self._send_json({"ok": True, "status": "left"})


