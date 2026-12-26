"""Remaining page methods."""

class PagesMixin:
    """Pages not yet categorized."""


    def page_verify_email(self) -> None:
        token = self.query.get("token", [""])[0]
        with connect(self.db_path) as conn:
            row = find_auth_token(conn, token, "verify_email")
            if row is not None:
                try:
                    with immediate(conn):
                        cursor = conn.execute(
                            "UPDATE auth_tokens SET used_at = ?"
                            " WHERE token_hash = ? AND used_at IS NULL"
                            " AND expires_at > ?",
                            (now_iso(), row["token_hash"], now_iso()))
                        if cursor.rowcount != 1:
                            raise _RaceLost
                        conn.execute(
                            "UPDATE users SET email_verified_at = ?"
                            " WHERE id = ? AND email = ?",
                            (now_iso(), row["user_id"], row["email"]))
                        scrub_mail_tokens(conn, token)
                except _RaceLost:
                    row = None
        if row is None:
            content = ('<section class="card auth-card"><h1>Посилання недійсне</h1>'
                       '<p>Воно могло застаріти або вже було використане. '
                       'Новий лист можна запросити в налаштуваннях.</p>'
                       '<p><a class="btn btn-primary" href="/settings">'
                       'До налаштувань</a></p></section>')
            return self._send_html(self._page("Підтвердження email", content),
                                   HTTPStatus.BAD_REQUEST)
        content = ('<section class="card auth-card"><h1>Email підтверджено ✓</h1>'
                   '<p>Тепер цю адресу можна використовувати для входу '
                   'та відновлення пароля.</p>'
                   '<p><a class="btn btn-primary" href="/">До стрічки</a></p></section>')
        self._send_html(self._page("Підтвердження email", content))

    @staticmethod
    def page_group_channel(self, slug: str, channel_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            group = self._group_row(conn, slug, viewer["id"])
            if group is None or (group["privacy"] == "private"
                                 and not group["my_role"]):
                return self._error("Спільноту не знайдено.", HTTPStatus.NOT_FOUND)
            channel = conn.execute(
                "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
                (channel_id, group["id"])).fetchone()
            if channel is None:
                return self._error("Канал не знайдено.", HTTPStatus.NOT_FOUND)
            if not group["my_role"]:
                return self._error("Канал доступний лише учасникам спільноти.",
                                   HTTPStatus.FORBIDDEN)
            has_access = (
                not channel["price_coins"]
                or group["my_role"] in ("owner", "moderator")
                or conn.execute(
                    "SELECT 1 FROM channel_access WHERE channel_id = ?"
                    " AND user_id = ?",
                    (channel_id, viewer["id"])).fetchone() is not None)
            if not has_access:
                price = channel["price_coins"]
                owner_share = recipient_split(price, 10)[0]
                content = f"""
                <p><a href="/groups/{quote(slug)}">← {esc(group["name"])}</a></p>
                <h1># {esc(channel["name"])}</h1>
                <section class="card">
                  <p>Платний канал спільноти: <strong>{icon("coin", "icon coin-inline")} {price}</strong>.
                  Власник спільноти отримає {owner_share} монет (90%),
                  платформа — {price - owner_share} (10%). Доступ
                  постійний, без підписки й автопродовження.</p>
                  <form method="post"
                    action="/groups/{quote(slug)}/channels/{channel_id}/buy">
                    <input type="hidden" name="csrf_token"
                      value="{esc(viewer["csrf_token"])}">
                    <button class="btn btn-primary" type="submit">
                      Купити доступ за {price} монет</button>
                  </form>
                </section>"""
                return self._send_html(
                    self._page(channel["name"], content, viewer))
            # Найновіші 100 у хронологічному порядку — той самий
            # підзапит, що й у DM: прямий ASC LIMIT 100 назавжди
            # заморожував канал на першій сотні повідомлень.
            messages = conn.execute(
                "SELECT cm.*, u.username, u.display_name, u.avatar_config"
                " FROM (SELECT * FROM channel_messages"
                "       WHERE channel_id = ?"
                "       ORDER BY id DESC LIMIT 100) cm"
                " JOIN users u ON u.id = cm.author_id"
                " ORDER BY cm.id ASC",
                (channel_id,)).fetchall()
            active_call = conn.execute(
                "SELECT r.id, COUNT(p.user_id) AS participants"
                " FROM group_call_rooms r"
                " LEFT JOIN group_call_participants p"
                "  ON p.room_id = r.id AND p.left_at IS NULL"
                "  AND p.kicked_at IS NULL"
                " WHERE r.channel_id = ? AND r.status = 'active'"
                " GROUP BY r.id", (channel_id,)).fetchone()
            self._picture_urls(conn, viewer["id"], [m["username"] for m in messages])
        items = "".join(
            f'<div class="person">{self._mini_avatar(m, "avatar-mini-sm")}'
            f'<div><strong>{esc(m["display_name"])}</strong> '
            f'<span class="muted">@{esc(m["username"])}</span>'
            f'<p>{esc(m["body"])}</p></div></div>' for m in messages)
        form = ""
        if group["my_role"] and (channel["kind"] != "announce"
                                 or group["my_role"] in ("owner", "moderator")):
            form = f"""
            <form method="post" action="/groups/{quote(slug)}/channels/{channel_id}/messages" class="form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label>Повідомлення <textarea name="body" maxlength="1000" required></textarea></label>
              <button type="submit" class="btn btn-primary" data-testid="channel-send">{self._p('Надіслати')}</button>
            </form>"""
        call_section = ""
        if group["my_role"]:
            call_label = (
                f"{icon('phone')} {self._p('Долучитися до дзвінка · ')}"
                f'{active_call["participants"]}/8'
                if active_call else self._p("Груповий дзвінок каналу"))
            call_section = f"""
            <section class="card">
              <h2>{self._p('Груповий дзвінок')}</h2>
              <p class="muted">{self._p('Голос, відео або аватар-режим для всіх учасників. Камера й мікрофон — лише після вашого дотику.')}</p>
              <a class="btn btn-primary" data-testid="group-call-open"
                 href="/groups/{quote(slug)}/channels/{channel_id}/call">
                 {call_label}</a>
            </section>"""
        content = (f'<p><a href="/groups/{quote(slug)}">← {esc(group["name"])}</a></p>'
                   f'<h1># {esc(channel["name"])}</h1>{call_section}'
                   f'<section class="card" aria-live="polite">{items or "<p class=muted>Тихо поки.</p>"}</section>{form}')
        self._send_html(self._page(channel["name"], content, viewer))





    def page_my_profile(self) -> None:
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
        tab = self.query.get("tab", [""])[0]
        fragment = {"studio": "#studio", "world": "#world-room", "wardrobe": "#wardrobe"}.get(tab, "")
        if tab == "wardrobe":
            piece = self.query.get("piece", [""])[0]
            outfit = self.query.get("runway", [""])[0]
            if re.fullmatch(r"[a-z0-9_]{1,48}", piece):
                fragment = "#piece=" + piece
                if runway.look_for(piece, outfit):
                    fragment += "&runway=" + outfit
            elif outfit in {str(n+1) for n in range(len(runway.LOOKS))}:
                fragment = "#outfit=" + outfit
        if not user:
            return self._redirect("/login" + (fragment if tab == "wardrobe" else ""))
        look = self.query.get("look", [""])[0]
        room = self.query.get("room", [""])[0]
        if tab == "world" and room in ("aura", "riviera", "penthouse"):
            fragment = "?room=" + room + fragment
        if tab == "world" and self.query.get("pet", [""])[0] == "miso":
            fragment = "?pet=miso#world-room"
        if tab == "studio":
            options = {}
            if re.fullmatch(r"[1-9][0-9]?", look):
                number = model_studio.RETIRED_MODELS.get(int(look), int(look))
                if number in model_studio.ACTIVE_MODELS:
                    options["look"] = number
                    style = self.query.get("hairStyle", [""])[0]
                    if number in (model_studio.MARTA, model_studio.DENYS, model_studio.SOLOMIIA,
                                  model_studio.MAKSYM) and re.fullmatch("[0-3]", style):
                        options["hairStyle"] = style
            move = self.query.get("move", [""])[0]
            if move in ("Living", "Step", "Still", "Nod", "Glance", "Smile", "HipHop", "Salsa",
                        "Waving", "Waving-Gesture", "Idle", "Walking-InPlace", "Peace", "ThumbsUp", "Salute", "Clapping", "Talking", "Samba", "ArmWave", "RunningMan", "Charleston", "Bboy"):
                options["move"] = move
            if options:
                fragment = "?" + urlencode(options) + fragment
        destination = "/profile/" + quote(user["username"]) + fragment
        if self.headers.get("X-Orysa-Resolve") == "profile":
            # A fetch following a redirect cannot recover a #wardrobe fragment.
            return self._send_json({"profile": destination})
        self._redirect(destination)


    def page_profile(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            profile = conn.execute(
                """
                SELECT u.*,
                       u.follower_count AS follower_count,
                       (SELECT COUNT(*) FROM follows f WHERE f.follower_id = u.id)
                           AS following_count,
                       EXISTS(SELECT 1 FROM follows f
                              WHERE f.follower_id = ? AND f.following_id = u.id) AS is_following,
                       EXISTS(SELECT 1 FROM blocks b
                              WHERE b.blocker_id = ? AND b.blocked_id = u.id) AS i_blocked
                FROM users u WHERE u.username = ?
                """,
                (viewer["id"] if viewer else 0, viewer["id"] if viewer else 0,
                 username),
            ).fetchone()
            if profile is None:
                self._send_html(
                    self._page("Користувача не знайдено",
                               "<h1>Користувача не знайдено</h1>"
                               "<p><a href=\"/people\">Переглянути всіх людей</a></p>", viewer),
                    HTTPStatus.NOT_FOUND)
                return
            if not self._profile_full_visible(conn, viewer, profile):
                is_own_min = False
                requested = bool(viewer and profile["is_private"] and conn.execute(
                    "SELECT 1 FROM follow_requests WHERE requester_id = ? AND target_id = ?",
                    (viewer["id"], profile["id"])).fetchone())
                content = f"""
        <section class="card profile-head">
          <div class="profile-meta">
            <h1>{esc(profile["display_name"])}{self._ai_badge(profile)}</h1>
            <p class="muted">@{esc(profile["username"])}</p>
            <p class="muted">{self._p('Приватний профіль')}</p>
          </div>
          <div class="profile-actions">
            {self._follow_button(viewer, profile, bool(profile["is_following"]), requested)}
            {self._profile_safety_controls(viewer, profile, is_own_min)}
          </div>
        </section>"""
                self._send_html(self._page(
                    profile["display_name"], content, viewer))
                return
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None, author_id=profile["id"])
            badges = self._badges(conn, profile["id"])
            self._picture_urls(conn, viewer["id"] if viewer else None, [profile["username"]])
            portrait, portrait_revision = model_studio.load(conn, profile["id"])
            # Only the public garment goes to visitors, never private progress.
            award = conn.execute("SELECT wear FROM world_awards WHERE user_id=?", (profile["id"],)).fetchone()
            public_wear = award["wear"] if award else ""
            is_own = viewer is not None and viewer["id"] == profile["id"]
            if is_own:
                # This payload is only present on the owner's own profile.
                inventory = owned_items(conn, viewer["id"])
                closet = {
                    "daily": (daily_state(conn, viewer["id"], now_iso()[:10])
                              if viewer["age_band"] == "18+" and not viewer["is_ai"] else None),
                    "handle": profile["username"],
                    "outfit": avatar_config_of(profile),
                    "colors": GARMENT_COLORS,
                    "balance": coin_balance(conn, viewer["id"]),
                    "canPurchase": viewer["age_band"] == "18+" and not viewer["is_ai"],
                    "prices": {value: SHOP_PRICES.get(tier, 0) for key in ITEM_FIELDS
                               for value, tier in ITEM_RARITY[key].items()},
                    "lookNames": [look[0] for look in runway.LOOKS],
                    "items": [[key, value, label, (key, value) in inventory]
                              for key in ITEM_FIELDS for value, label in AVATAR_OPTIONS[key]],
                    "looks": [runway.outfit(i) for i in range(len(runway.LOOKS))],
                    "models": {**{k: {"src": "/static/models/" + filename, "color": color,
                                   "rim": rim, "accent": BASIC_3D_FINISH[k][0], "finish": BASIC_3D_FINISH[k][1]}
                               for k, _, category, filename, color, rim in BASIC_3D_ITEMS if category == "items"},
                               **brand_3d_payload()},
                    "favorite": dict(conn.execute("SELECT item,value FROM world_choices WHERE user_id=?",
                                                  (viewer["id"],))).get("coat"),
                }
            received_gifts = conn.execute(
                """
                SELECT ag.*, u.username AS sender_username,
                       u.display_name AS sender_name
                FROM animated_gifts ag JOIN users u ON u.id = ag.sender_id
                WHERE ag.recipient_id = ? ORDER BY ag.id DESC LIMIT 24
                """, (profile["id"],)).fetchall()
            gift_balance = (coin_balance(conn, viewer["id"])
                            if viewer is not None else 0)

        uk = self._language(viewer) == "uk"
        edit_form = ""
        if is_own:
            edit_form = f"""
            <details class="card more-details">
              <summary>{self._p('Редагувати профіль')}</summary>
              <form method="post" action="/profile/edit" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <label>{"Ім’я" if uk else "Display name"}
                  <input type="text" name="display_name" maxlength="{LIMITS["display_name"]}"
                         required value="{esc(profile["display_name"])}">
                </label>
                <label>{"Про себе" if uk else "Bio"}
                  <textarea name="bio" rows="3" maxlength="{LIMITS["bio"]}"
                            placeholder="{"Кілька слів про себе…" if uk else "A few words about you…"}">{esc(profile["bio"])}</textarea>
                </label>
                <button type="submit" class="btn btn-primary">{self._p('Зберегти')}</button>
              </form>
            </details>"""

        photo_url = self._profile_pictures.get(profile["username"], "")
        photo_button = ""
        if (is_own and not profile["is_ai"]) or photo_url:
            letters = initials(profile["display_name"], profile["username"])
            description = (("Змінити фото профілю" if photo_url else "Додати фото профілю") if uk
                           else ("Change profile photo" if photo_url else "Add profile photo")) if is_own else (
                           "Переглянути фото профілю" if uk else "View profile photo")
            camera = icon("camera") if is_own else ""
            img = f'<img src="{esc(photo_url)}" alt="">' if photo_url else ""
            photo_button = (f'<button type="button" class="profile-picture" aria-haspopup="dialog" '
                            f'data-initials="{esc(letters)}" aria-label="{esc(description)}" '
                            f'data-person="{esc(profile["username"])}">{img}{camera}</button>')
        followers, following = profile["follower_count"], profile["following_count"]
        post_count = posts[0]["profile_total"] if posts else 0
        avatar_cfg = avatar_config_of(profile)
        studio_data = ""
        if is_own:
            draft = owner_portrait(portrait, portrait_revision, avatar_cfg)
            scan = viewer["id"] if viewer["age_band"]=="18+" and not viewer["is_ai"] else ""
            studio_data = (f'data-collection="{esc(json.dumps(closet))}" data-scan="{scan}" data-studio="{esc(json.dumps(draft))}" '
                           f'data-revision="{portrait_revision}"')
        # The public room never falls back to the outfit editor's mannequin.
        # Pinned media or the chosen portrait can cover this initial state.
        choose_model = ('<a class="loft-choose" href="#wardrobe">'
                        + ("Обрати 3D-модель" if uk else "Choose a 3D model")
                        + '</a>') if is_own and not portrait["active"] else ""
        scene_label = dict(AVATAR_OPTIONS["scene"]).get(
            avatar_cfg.get("scene", "studio"), "Студія")
        customize_link = ('<p><a class="btn btn-primary world-customize" href="#wardrobe">'
                          + self._p('Налаштувати кімнату') + '</a></p>') if is_own else ""
        world_title = self._p('Мій світ') if is_own else self._p('Світ людини')
        # Only choose from the same filtered result set as the visitor's feed.
        # Never promote a collaborator's photo, held media or a scheduled post.
        available = [post for post in posts if post["status"] == "published" and not post["held"]]
        cover_ids = [str(post["id"]) for post in available
                     if post["author_id"] == profile["id"] and not post["repost_of_id"]
                     and (viewer is not None or not post["group_id"])
                     and post["media_kind"] != "video"
                     and self._photo_available(post["image_name"])]
        cover = next((post for post in available
                      if post["pinned"] and str(post["id"]) in cover_ids), None)
        cover_html = (f'<img class="loft-cover" src="/media/{esc(cover["image_name"])}" '
                      f'alt="{esc(cover["image_alt"] or "")}" fetchpriority="high">') if cover else ""
        follower_tag = 'a href="/connections?tab=followers"' if is_own else 'span'
        following_tag = 'a href="/connections?tab=following"' if is_own else 'span'
        end_tag = 'a' if is_own else 'span'
        following_label = ({"one": "підписка", "few": "підписки"}.get(
            i18n.plural_category("uk", following), "підписок")
            if uk else self._tr("following_tab", viewer))
        header = f"""
        <div class="screen-head world-head"><p class="world-title">{world_title}</p>
          <span class="balance-pill">{icon("sparkles", "icon")}{esc(scene_label)}</span></div>
        <nav class="world-tabs" aria-label="{world_title}">
          <a class="chip chip-active" aria-current="true" href="#world-room">{self._p('Кімната')}</a>
          <a class="chip" href="#world-wardrobe">{self._p('Гардероб')}</a>
          <a class="chip" href="#world-posts">{self._p('Дописи')}</a>
        </nav>
        <section class="card profile-head" id="world-room" {studio_data} data-journey-wear="{esc(public_wear)}"
                 data-portrait="{esc(json.dumps(portrait)) if portrait["active"] else ''}"
                 data-cover-options="{' '.join(cover_ids) if is_own else ''}"
                 data-cover-id="{cover['id'] if cover else ''}" data-world-title="{world_title}">
          {cover_html}
          <div class="profile-avatar world-room" data-scene="{esc(avatar_cfg["scene"])}">
            <img class="world-skyline" src="/static/world-loft.webp" alt="" draggable="false">
            <div class="loft-identity">
              <span aria-hidden="true">{esc(initials(profile["display_name"], profile["username"]))}</span>
              {choose_model}
            </div>
            {customize_link}
          </div>
          {'<section class="loft-closet" hidden></section>' if is_own else ''}
          <template id="loft-tools">
            <div class="loft-actions">
              <a href="#world-room">{icon("globe")}{world_title}</a>
            </div>
            <div class="loft-top">
              <button type="button" data-share-profile aria-label="{"Поділитися" if uk else "Share"}">{icon("share")}</button>
              <span data-menu-icon>{icon("dots")}</span>
            </div>
            <div class="loft-filters">
              <button type="button" data-kind="all" aria-pressed="true" aria-label="{self._p('Дописи')}">{icon("doc")}</button>
              <button type="button" data-kind="video" aria-pressed="false" aria-label="{"Відео" if uk else "Videos"}">{icon("video")}</button>
              {f'<a href="/saved" aria-label="{self._p("Збережене")}">{icon("bookmark")}</a>' if is_own else ''}
            </div>
            <button type="button" data-edit-profile aria-label="{self._p("Редагувати профіль")}">{icon("pen")}</button>
            <button type="button" data-loft-back>{self._p("Профіль")}</button>
            <button type="button" data-cover-select>{icon("camera")}{"Обкладинка" if uk else "Cover"}</button>
          </template>
          <div class="profile-meta">
            {photo_button}
            <h1>{esc(profile["display_name"])}{self._ai_badge(profile)}
              {self._profile_badges(profile)}</h1>
            {f'<p class="ai-label">{icon("sparkles", "icon coin-inline")} ШІ-персонаж, не реальна людина. {esc(profile["ai_disclosure"])}</p>' if profile["is_ai"] else ""}
            {f'<p class="muted">{icon("building", "icon coin-inline")} {esc(profile["business_name"])}'
             f' · {esc(profile["business_category"])}</p>'
             if profile["is_business"] and profile["business_name"] else ""}
            {f'<p class="muted">{icon("cap", "icon coin-inline")} Студент · {esc(profile["student_domain"])}</p>'
             if profile["student_domain"] else ""}
            <p class="muted">@{esc(profile["username"])} · з нами з {esc(format_date(profile["created_at"]))}</p>
            {f'<p class="profile-bio">{esc(profile["bio"])}</p>' if profile["bio"] else ""}
            <p class="profile-stats">
              <span><strong data-countup>{post_count}</strong>
                {esc(i18n.plural_word(self._language(), post_count, "posts"))}</span>
              <{follower_tag}><strong data-follower-count>{followers}</strong>
                {esc(i18n.plural_word(self._language(), followers, "followers"))}</{end_tag}>
              <{following_tag}><strong data-countup>{following}</strong> {following_label}</{end_tag}>
            </p>
          </div>
          <div class="profile-actions">
            {self._follow_button(viewer, profile, bool(profile["is_following"]))}
            {f'<a class="btn btn-secondary" href="/messages/{quote(profile["username"])}">{"Написати" if uk else "Message"}</a>'
             if viewer is not None and not is_own and not profile["is_ai"] else ""}
            {f'<a class="btn btn-secondary" href="/calls/{quote(profile["username"])}">Дзвінок</a>'
             if viewer is not None and not is_own and not profile["is_ai"] else ""}
            {self._profile_safety_controls(viewer, profile, is_own)}
          </div>
        </section>"""
        cards = "".join(self._post_card(p, comments[p["id"]], viewer) for p in posts)
        if not cards:
            cards = '<section class="card empty"><p>Цей користувач ще нічого не публікував.</p></section>'
        def _badge_html(b):
            return (
                f'<span class="badge{" earned" if b["earned"] else " locked"}" '
                f'title="{esc(b["detail"])}">{icon(b["icon"], "icon badge-icon")} {esc(b["label"])}'
                f'{" " + icon("check", "icon badge-check") if b["earned"] else ""}</span>')
        earned_items = "".join(_badge_html(b) for b in badges if b["earned"])
        locked_items = "".join(
            _badge_html(b) for b in badges if not b["earned"])
        earned_count = sum(1 for b in badges if b["earned"])
        badges_section = f"""
        <section class="card">
          <h2>Бейджі <span class="muted">({earned_count} з {len(badges)})</span></h2>
          <div class="badges">{earned_items or '<span class="muted">Перший бейдж — за перший допис.</span>'}</div>
          {f'<details class="more-details"><summary>Ще {len(badges) - earned_count} попереду</summary><div class="badges">{locked_items}</div></details>' if locked_items else ''}
        </section>"""
        gift_items = []
        for gift in received_gifts:
            catalog = GIFT_CATALOG.get(gift["gift_key"], {})
            rarity = catalog.get("rarity", "common")
            gift_items.append(f"""
            <div class="gift-card gift-{rarity}" title="{esc(catalog.get("label", ""))} від {esc(gift["sender_name"])}">
              {icon("gift", "icon gift-icon")}
              <span class="gift-sender">@{esc(gift["sender_username"])}</span>
              {f'<span class="gift-message">{esc(gift["message"])}</span>' if gift["message"] else ""}
            </div>""")
        send_gift = ""
        if viewer is not None and not is_own and not profile["is_ai"]:
            options = "".join(
                f'<optgroup label="{esc(RARITY_LABELS[rarity])}">'
                + "".join(
                    f'<option value="{key}">{item["emoji"]} {esc(item["label"])}'
                    f' — {item["price"]} (автору '
                    f'{creator_share(item["price"])})</option>'
                    for key, item in GIFT_CATALOG.items()
                    if item["rarity"] == rarity)
                + "</optgroup>"
                for rarity in ("common", "rare", "epic", "legendary", "mythic"))
            send_gift = f"""
          <form method="post" action="/users/{quote(profile["username"])}/gift" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <input type="hidden" name="idem" value="{secrets.token_urlsafe(12)}">
            <label>Подарунок <span class="muted">(ваш баланс: {icon("coin", "icon coin-inline")} {gift_balance})</span>
              <select name="gift_key">{options}</select>
            </label>
            <input type="text" name="message" maxlength="200"
                   placeholder="Повідомлення (необов'язково)"
                   aria-label="Повідомлення до подарунка">
            <button type="submit" class="btn btn-primary">{icon('gift')} {self._p('Надіслати подарунок')}</button>
          </form>"""
        gifts_section = f"""
        <section class="card">
          <h2>{self._p('Подарунки')} {icon('gift')}</h2>
          {f'<div class="gift-wall">{"".join(gift_items)}</div>' if gift_items else '<p class="muted">Подарунків ще немає.</p>'}
          {send_gift}
        </section>"""
        looks_section = ""
        if viewer is not None and not profile["is_ai"]:
            with connect(self.db_path) as conn:
                look_inventory = owned_items(conn, viewer["id"])
                if is_own:
                    profile_looks = conn.execute(
                        "SELECT l.*, u.username FROM saved_looks l"
                        " JOIN users u ON u.id = l.user_id"
                        " WHERE l.user_id = ? ORDER BY l.id DESC LIMIT 12",
                        (profile["id"],)).fetchall()
                elif not profile["is_private"] \
                        and profile["age_band"] == "18+":
                    profile_looks = conn.execute(
                        "SELECT l.*, u.username FROM saved_looks l"
                        " JOIN users u ON u.id = l.user_id"
                        " WHERE l.user_id = ? AND l.is_public = 1"
                        " ORDER BY l.uses DESC, l.id DESC LIMIT 12",
                        (profile["id"],)).fetchall()
                else:
                    profile_looks = []
            if profile_looks:
                looks_section = (
                    f"<h2 id=\"world-looks\">{self._p('Образи автора')}</h2>"
                    + "".join(self._look_card(viewer, look, is_own, look_inventory)
                              for look in profile_looks))
        ratings_section = self._profile_ratings(profile)
        more_section = ""
        if viewer is not None and is_own:
            more_section = f"""
            <section class="card">
              <h2>{self._p('Ще')}</h2>
              <nav class="more-grid" aria-label="{"Обліковий запис" if uk else "Account"}">
                <a href="#wardrobe" data-profile-closet>{icon('person')} {self._p('Гардероб')}</a>
                <a href="/settings">{icon('gear')} {self._p('Налаштування')}</a>
                <a href="/settings#privacy">{icon('lock')} {"Приватність" if uk else "Privacy"}</a>
                <a href="/saved">{icon('bookmark')} {self._p('Збережене')}</a>
                <a href="/missions">{icon('target')} {self._p('Місії')}</a>
                <a href="/wallet">{icon('wallet')} {self._p('Гаманець')}</a>
              </nav>
              <form method="post" action="/logout">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-secondary">
                  {self._tr("logout", viewer)}</button>
              </form>
            </section>"""
        publish_panel = ""
        if is_own and not profile["is_ai"]:
            publish_panel = f"""
            <dialog id="profile-publish" aria-labelledby="publish-title">
              <header><strong id="publish-title">{self._p('Новий допис')}</strong>
              <button type="button" aria-label="{self._p('Закрити')}" autofocus>×</button></header>
              {self._post_composer(viewer, self._language(viewer))}
              <a class="btn btn-secondary" href="/drafts">{self._p('Чернетки')}</a>
              <a class="btn btn-secondary" href="/studio">{self._p('Відеостудія')}</a>
            </dialog>
            <form id="profile-story" method="post" action="/stories" enctype="multipart/form-data">
              <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
              <input hidden type="file" name="image" required data-autosubmit-form
                     accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm">
            </form>"""
        self._send_html(self._page(
            profile["display_name"],
            header + more_section + looks_section + ratings_section
            + badges_section
            + gifts_section + edit_form + '<h2 id="world-posts">Дописи</h2>' + cards + publish_panel,
            viewer, body_class="world-profile"))



    def page_welcome(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if (self._prefs(conn, viewer["id"]).get("onboarded")
                    and self.query.get("preview") != ["1"]):
                return self._redirect("/")
            avatar = avatar_config_of(viewer)
            draft = owner_portrait(*model_studio.load(conn, viewer["id"]), avatar)
            vis_sql, vis_params = self._people_visibility(viewer)
            suggestions = conn.execute(
                f"""
                SELECT u.username, u.display_name, u.bio, u.avatar_config, u.is_ai,
                       (SELECT COUNT(*) FROM follows f
                        WHERE f.following_id = u.id) AS follower_count,
                       EXISTS(SELECT 1 FROM follows f
                              WHERE f.follower_id = ? AND f.following_id = u.id)
                           AS is_following
                FROM users u
                WHERE u.id != ?
                  AND NOT EXISTS(SELECT 1 FROM blocks b
                                 WHERE (b.blocker_id = ? AND b.blocked_id = u.id)
                                    OR (b.blocker_id = u.id AND b.blocked_id = ?))
                  AND {vis_sql}
                ORDER BY follower_count DESC, u.id DESC
                LIMIT 6
                """,
                (viewer["id"], viewer["id"], viewer["id"], viewer["id"],
                 *vis_params),
            ).fetchall()
            groups = self._suggested_groups(conn, viewer, 8)
            self._picture_urls(conn, viewer["id"], [p["username"] for p in suggestions])
        lang = self._language(viewer)
        people = "".join(
            f'<div class="person">{self._mini_avatar(person)}'
            f'<div class="person-meta"><a class="author-name" '
            f'href="/profile/{quote(person["username"])}">'
            f'{esc(person["display_name"])}</a>{self._ai_badge(person)} '
            f'<span class="muted">@{esc(person["username"])}</span></div>'
            f'<button type="button" class="btn '
            f'{"btn-secondary" if person["is_following"] else "btn-primary"}" '
            f'data-follow="{esc(person["username"])}" data-following="{int(person["is_following"])}">'
            f'{"Ви підписані" if person["is_following"] else "Підписатися"}'
            f'</button></div>'
            for person in suggestions) or (
            '<p class="muted">Ви перші в Orysa — запрошуйте друзів!</p>')
        group_items = "".join(
            f'<div class="person"><span class="avatar" aria-hidden="true">{icon('users')}</span>'
            f'<div class="person-meta"><a class="author-name" '
            f'href="/groups/{quote(g["slug"])}">{esc(g["name"])}</a> '
            f'<span class="muted">{g["member_count"]} '
            f'{esc(i18n.plural_word(lang, g["member_count"], "members"))}'
            f'</span></div></div>'
            for g in groups) or (
            '<p class="muted">Перегляньте розділ '
            '<a href="/groups">Спільноти</a>.</p>')
        uk = lang == "uk"
        t = lambda ua, en: ua if uk else en  # noqa: E731
        display = esc(viewer["display_name"])
        token = f'<input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">'
        content = f"""
        <header class="tour-head">
          <span dir="ltr"><img src="/static/orbit.svg" width="43" height="24" alt="">Orysa</span>
          <div class="welcome-progress" aria-hidden="true"><i></i><i></i><i></i></div>
        </header>
        <h1 class="visually-hidden">{self._t("welcome_to", lang)} Orysa, {display}!</h1>
        <section class="welcome-step first-look">
          <div class="tour-stage" data-draft="{esc(json.dumps(draft))}">
            <div class="room-art" data-scene="{esc(avatar["scene"])}" aria-hidden="true"></div>
            <h2 dir="auto">{t("Привіт", "Hi")}, <bdi>{display}</bdi>!</h2>
            <div class="tour-plane">
              <div class="tour-actor">
                <img src="/static/portrait-{draft["model"]}.webp?v={static_version()}" alt="{t("Твій аватар", "Your avatar")}" draggable="false">
              </div>
            </div>
            <div class="tour-rotate" role="slider" aria-label="{t("Обертання аватара", "Rotate avatar")}"
                 aria-valuemin="-180" aria-valuemax="180" aria-valuenow="0" tabindex="0" hidden></div>
            {f'<a class="tour-face" href="/model#scan"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8V5q0-2 2-2h3m8 0h3q2 0 2 2v3m0 8v3q0 2-2 2h-3M8 21H5q-2 0-2-2v-3M7.5 8v2m9-2v2M12 8v4l-1 .5M8 15a6 6 0 0 0 8 0"/></svg>{t("Моє обличчя", "My face")}</a>' if viewer["age_band"] == "18+" and not viewer["is_ai"] else ""}
            <div class="tour-tools">
              <a href="/me?tab=wardrobe" aria-label="{t("Гардероб", "Wardrobe")}">{icon("hanger")}</a>
              <button type="button" class="tour-play" hidden></button>
            </div>
            <button type="button" class="tour-load" hidden>{t("Увімкнути 3D", "Enable 3D")}</button>
          </div>
          <form method="post" action="/welcome/finish" class="tour-enter">
            {token}
            <button class="btn btn-primary" type="submit" name="destination" value="world">
              {t("Відкрити мій світ", "Enter my world")} <span aria-hidden="true">→</span>
            </button>
          </form>
        </section>
        <section class="welcome-step tour-people">
          <h2>{t("Знайди своїх людей", "Find your people")}</h2>
          <div class="people-list">{people}</div>
          <h3>Спільноти за інтересами</h3>
          <div class="people-list">{group_items}</div>
        </section>
        <section class="welcome-step tour-post">
          <div class="tour-horizon" aria-hidden="true"></div>
          <h2>{t("Твій перший допис", "Your first post")}</h2>
          <p>{t("Поділися фото або напиши кілька слів про себе.", "Share a photo or write a few words about yourself.")}</p>
          <a class="btn btn-primary" href="/#compose">{icon("pen")}{t("Написати допис", "Write a post")}</a>
          <a class="btn btn-secondary" href="/watch">{icon("play")}{t("Дивитися відео", "Watch videos")}</a>
        </section>
        <form method="post" action="/welcome/finish" class="welcome-finish">
          {token}
          <button type="submit" class="btn btn-secondary">{t("До стрічки", "Go to feed")}</button>
        </form>"""
        self._send_html(self._page("Ласкаво просимо", content, viewer, body_class="welcome-page"))





    def page_season(self) -> None:
        season = self._season_info()
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            posts_count = conn.execute(
                "SELECT COUNT(*) AS c FROM posts"
                " WHERE author_id = ? AND created_at >= ? AND created_at < ?",
                (viewer["id"], season["start"].isoformat(timespec="seconds"),
                 season["end"].isoformat(timespec="seconds"))).fetchone()["c"]
            claimed = conn.execute(
                "SELECT 1 FROM mission_claims WHERE user_id = ? AND mission_key = ?",
                (viewer["id"], season["key"])).fetchone() is not None
        target = season["challenge_target"]
        percent = min(100, round(posts_count / target * 100))
        if claimed:
            action = '<p class="muted">Сезонну нагороду вже отримано ✓</p>'
        elif posts_count >= target:
            action = f"""
            <form method="post" action="/season/claim">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-primary">
                Забрати сезонний ящик</button>
            </form>"""
        else:
            action = (f'<p class="muted">Ще {target - posts_count} '
                      f'{plural_uk(target - posts_count, ("допис", "дописи", "дописів"))} '
                      f'— і сезонний ящик ваш.</p>')
        content = f"""
        <h1>{esc(season["name"])} {season["year"]}</h1>
        <section class="card hero">
          <p class="tagline">Сезонний челендж</p>
          <p>Опублікуйте {target} дописи цього сезону й отримайте нагородний
             ящик із косметичною річчю.</p>
          <p class="muted">Сезон: {esc(format_date(season["start"].isoformat()))} —
             {esc(format_date(season["end"].isoformat()))}. Без поспіху:
             нагорода нікуди не зникне до кінця сезону.</p>
          <p><strong>{min(posts_count, target)} / {target}</strong> дописів</p>
          <div class="progress" role="progressbar" aria-valuenow="{percent}"
               aria-valuemin="0" aria-valuemax="100">
            <div class="progress-fill" data-pct="{percent}"></div>
          </div>
          {action}
        </section>"""
        self._send_html(self._page("Сезон", content, viewer))


    def page_routes_debug(self) -> None:
        """List registered routes (development aid)."""
        if not os.environ.get("DEBUG"):
            self._send_html("<h1>Not available</h1>", HTTPStatus.NOT_FOUND)
            return
        exact, patterns = router.count()
        lines = [f"<h1>Routes</h1><p>Exact: {exact}, Patterns: {patterns}</p><ul>"]
        for (m, p), _ in sorted(router.exact.items()):
            lines.append(f"<li>{m} {p}</li>")
        lines.append("</ul>")
        self._send_html("".join(lines))

    def page_health(self) -> None:
        """Health endpoint with structure info."""
        data = {
            "status": "ok",
            "experimental_hidden": HIDE_EXPERIMENTAL,
            "version": "0.1",
            "mixins": len([c for c in type(self).__mro__ if "Mixin" in c.__name__]),
        }
        self._send_json(data)





    def page_photo3d(self) -> None:
        """Фото→3D: селфі обробляється лише на пристрої (№54).

        Фото й лендмарки не надсилаються на сервер і не зберігаються;
        сюди приходять тільки параметри образу після ручного
        підтвердження. Лише 18+, лише власне фото, явна згода.
        """
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
        if viewer["age_band"] != "18+" or viewer["is_ai"]:
            content = """
            <section class="card"><h1>Образ із фото</h1>
            <p>Створення образу з фото доступне лише повнолітнім.
            Свій образ можна зібрати вручну.</p>
            <p><a class="btn btn-primary" href="/me?tab=wardrobe">До гардероба</a></p>
            </section>"""
            return self._send_html(self._page("Образ із фото", content, viewer))
        config = avatar_config_of(viewer)
        palettes = {
            "skin_tone": [v for v, _ in AVATAR_OPTIONS["skin_tone"]],
            "hair_color": [v for v, _ in AVATAR_OPTIONS["hair_color"]],
        }

        def options(field: str, current: str) -> str:
            return "".join(
                f'<option value="{esc(v)}"'
                f'{" selected" if v == current else ""}>{esc(label)}</option>'
                for v, label in AVATAR_OPTIONS[field])

        sliders = "".join(
            f'<label>{label} <input type="range" id="photo3d-{field.replace("_", "-")}" '
            f'name="{field}" min="{lo}" max="{hi}" step="{step}" '
            f'value="{config[field]}"></label>'
            for field, label, lo, hi, step in (
                ("face_width", "Ширина обличчя", "0.85", "1.15", "0.005"),
                ("face_length", "Довжина обличчя", "0.85", "1.15", "0.005"),
                ("jaw_width", "Ширина щелепи", "0.85", "1.15", "0.005"),
                ("cheek_full", "Повнота щік", "0.85", "1.15", "0.005"),
                ("build", "Статура", "0.9", "1.1", "0.01")))
        content = f"""
        <section class="card" id="photo3d-root"
                 data-palettes="{esc(json.dumps(palettes))}"
                 data-config="{esc(json.dumps(config))}">
          <h1>{self._p('Образ із фото')} {icon('camera')}</h1>
          <p>Селфі обробляється <strong>тільки на вашому пристрої</strong>:
          фото не надсилається на сервер, не зберігається і стирається
          з памʼяті одразу після аналізу. Зберігаються лише параметри
          образу, які ви бачите й підтверджуєте вручну.</p>
          <ul class="muted">
            <li>Жодної біометрії: шаблон обличчя не створюється.</li>
            <li>Лише ваше власне фото. Чуже фото використовувати заборонено.</li>
            <li>Доступно лише повнолітнім.</li>
          </ul>
          <canvas id="photo3d-preview" class="avatar-3d avatar-3d-large" width="360"
                  height="420" data-testid="photo3d-preview" role="img"
                  aria-label="Попередній перегляд вашого 3D-аватара"></canvas>
          <div class="form">
            <label><input type="checkbox" id="photo3d-consent"
                   data-testid="photo3d-consent">
              Я даю явну згоду на обробку мого фото на моєму пристрої
              для створення параметрів 3D-образу.</label>
            <label><input type="checkbox" id="photo3d-own">
              Це моє власне фото, і мені виповнилося 18 років.</label>
            <label>Ваше селфі (обличчя по центру, гарне світло)
              <input type="file" id="photo3d-file" accept="image/*"
                     data-testid="photo3d-file"></label>
            <p id="photo3d-status" class="muted" role="status"></p>
          </div>
          <form method="post" action="/photo3d" class="form"
                id="photo3d-confirm" hidden>
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer["csrf_token"])}">
            <input type="hidden" name="consent" value="1">
            <input type="hidden" name="own_photo" value="1">
            <input type="hidden" name="source" id="photo3d-source"
                   value="manual">
            <div class="btn-row" role="group" aria-label="Варіант схожості">
              <button type="button" class="btn btn-secondary"
                      data-photo3d-variant="1" aria-pressed="true">{self._p('Ближче')}</button>
              <button type="button" class="btn btn-secondary"
                      data-photo3d-variant="0.5" aria-pressed="false">{self._p('Мʼякше')}</button>
              <button type="button" class="btn btn-secondary"
                      data-photo3d-variant="1.3" aria-pressed="false">{self._p('Виразніше')}</button>
            </div>
            <label>Тон шкіри
              <select id="photo3d-skin" name="skin_tone">
                {options("skin_tone", config["skin_tone"])}</select></label>
            <label>Колір волосся
              <select id="photo3d-hair-color" name="hair_color">
                {options("hair_color", config["hair_color"])}</select></label>
            <label>Зачіска
              <select id="photo3d-hair-style" name="hair_style">
                {options("hair_style", config["hair_style"])}</select></label>
            {sliders}
            <button type="submit" class="btn btn-primary btn-block"
                    data-testid="photo3d-submit">{self._p('Підтвердити образ')}</button>
          </form>
          <form method="post" action="/photo3d" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer["csrf_token"])}">
            <input type="hidden" name="reset" value="1">
            <button type="submit" class="btn btn-secondary btn-block">
              Скинути форму обличчя до звичайної</button>
          </form>
        </section>
        <script src="/static/face-morphs.js" defer></script>
        <script src="/static/photo3d.js" defer></script>"""
        self._send_html(self._page("Образ із фото", content, viewer))


    def page_studio(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            posts = conn.execute(
                "SELECT id, body, status, media_kind, image_name, edit_graph, publish_at,"
                " like_count, comment_count FROM posts WHERE author_id = ?"
                " ORDER BY id DESC LIMIT 30", (viewer["id"],)).fetchall()
            templates = conn.execute(
                "SELECT id, name, is_public, uses FROM edit_templates"
                " WHERE user_id = ? ORDER BY id DESC LIMIT 30",
                (viewer["id"],)).fetchall()
            public_templates = conn.execute(
                "SELECT t.id, t.name, t.uses, u.username"
                " FROM edit_templates t JOIN users u ON u.id = t.user_id"
                " WHERE t.is_public = 1 AND t.user_id != ?"
                " AND u.is_private = 0 AND u.age_band = '18+'"
                " ORDER BY t.uses DESC, t.id DESC LIMIT 30",
                (viewer["id"],)).fetchall()
        public_options = "".join(
            f'<option value="{t["id"]}">{esc(t["name"])} — @{esc(t["username"])}'
            f' ({t["uses"]})</option>' for t in public_templates)
        cards = []
        for post in posts:
            try:
                graph = json.loads(post["edit_graph"] or "{}")
            except ValueError:
                graph = {}
            template_options = "".join(
                f'<option value="{t["id"]}">{esc(t["name"])}</option>'
                for t in templates) + public_options
            template_form = (f"""
              <form method="post" action="/studio/template/apply/{post["id"]}"
                    class="form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer["csrf_token"])}">
                <label>Застосувати шаблон
                  <select name="template_id">{template_options}</select></label>
                <button type="submit" class="btn btn-secondary"
                        data-testid="studio-template-apply">{self._p('Застосувати')}</button>
              </form>""" if templates or public_templates else "")
            cards.append(f"""
            <section class="card">
              <p><strong>#{post["id"]}</strong> · {esc(post["status"])} ·
              {esc(post["media_kind"])} · {icon('heart')} {post["like_count"]} ·
              {icon('comment')} {post["comment_count"]}</p>
              <p>{esc((post["body"] or "")[:200])}</p>
              <form method="post" action="/studio/edit/{post["id"]}" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <label>Початок, сек <input name="trim_start" type="number" min="0" max="3600" step="0.1" value="{esc(graph.get("trim_start", 0))}"></label>
                <label>Кінець, сек <input name="trim_end" type="number" min="0" max="3600" step="0.1" value="{esc(graph.get("trim_end", 0))}"></label>
                <label>Кадр обкладинки, сек <input name="cover_at" type="number" min="0" max="3600" step="0.1" value="{esc(graph.get("cover_at", 0))}"></label>
                <label>Підписи (рядки [mm:ss] текст — субтитри з таймкодами)
                  <textarea name="captions" maxlength="4000">{esc(graph.get("captions", ""))}</textarea></label>
                <label>Підписи англійською (переклад, теж [mm:ss])
                  <textarea name="captions_en" maxlength="4000">{esc(graph.get("captions_en", ""))}</textarea></label>
                <label>Швидкість <select name="speed">
                  {"".join(f'<option value="{v}" {"selected" if float(graph.get("speed") or 1) == v else ""}>{v}×</option>' for v in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0))}
                </select></label>
                <label>Фільтр <select name="filter">
                  {"".join(f'<option value="{v}" {"selected" if graph.get("filter", "none") == v else ""}>{label}</option>' for v, label in (("none", "Без фільтра"), ("dawn", "Світанок"), ("plum", "Сливова ніч"), ("warm", "Теплий"), ("mono", "Чорно-білий")))}
                </select></label>
                <label><input type="checkbox" name="avatar_overlay" value="1" {"checked" if graph.get("avatar_overlay") else ""}> Аватар поверх відео (VTuber)</label>
                <label>Позиція аватара <select name="overlay_pos">
                  {"".join(f'<option value="{v}" {"selected" if graph.get("overlay_pos", "br") == v else ""}>{label}</option>' for v, label in (("br", "Внизу праворуч"), ("bl", "Внизу ліворуч"), ("tr", "Вгорі праворуч"), ("tl", "Вгорі ліворуч")))}
                </select></label>
                <label>Текст поверх відео
                  <input name="text_overlay" maxlength="80" value="{esc(graph.get("text_overlay", ""))}"></label>
                <label><input type="checkbox" name="ai_label" value="1" {"checked" if graph.get("ai_label") else ""}> Контент створено/змінено ШІ</label>
                <label>Зберегти як шаблон монтажу
                  <input name="template_name" maxlength="80"
                         placeholder="Назва шаблону (необовʼязково)"></label>
                <button type="submit" class="btn btn-secondary" data-testid="studio-save">{self._p('Зберегти монтаж')}</button>
              </form>
              {template_form}
              {f'''
              <div class="studio-export">
                <video class="studio-export-source" preload="metadata"
                       aria-hidden="true"
                       src="/media/{esc(post["image_name"])}"
                       data-trim-start="{esc(graph.get("trim_start", 0))}"
                       data-trim-end="{esc(graph.get("trim_end", 0))}"
                       data-speed="{esc(graph.get("speed", 1))}"
                       data-filter="{esc(graph.get("filter", "none"))}"
                       data-text="{esc(graph.get("text_overlay", ""))}"
                       playsinline></video>
                <button type="button" class="btn btn-secondary"
                        data-testid="studio-export">
                  {icon('video')} {self._p('Експортувати відео без водяного знака')}</button>
                <p class="muted" role="status" data-export-status></p>
              </div>''' if post["media_kind"] == "video" and post["image_name"] else ""}
            </section>""")
        own_templates = "".join(f"""
            <li>{esc(t["name"])} · використань: {t["uses"]}
              <form method="post" class="inline-form"
                    action="/studio/template/{t["id"]}/publish">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer["csrf_token"])}">
                <button type="submit" class="btn btn-secondary" data-testid="template-publish">
                  {"Зробити приватним" if t["is_public"] else "Опублікувати для всіх"}</button>
              </form></li>""" for t in templates)
        public_block = (f"""
            <section class="card"><h2>Шаблони спільноти</h2>
            <p class="muted">Стиль монтажу інших авторів: фільтр, швидкість,
            аватар поверх. Їхні підписи й текст не копіюються.</p>
            <ul>{own_templates}</ul>
            <p class="muted">Публічні шаблони зʼявляться у списку
            «Застосувати шаблон» біля кожного вашого допису.</p>
            </section>""" if templates or public_templates else "")
        content = ("<h1>Студія автора</h1>"
                   "<p class='muted'>Базовий монтаж, підписи й обкладинка безкоштовні назавжди. "
                   "ШІ-контент позначається чесно.</p>"
                   '<p><a class="btn btn-primary" href="/video-editor">Відеостудія</a> <a class="btn btn-secondary" href="/sounds">Звуки</a> <a class="btn btn-secondary" href="/series">Серії</a> <a class="btn btn-secondary" href="/highlights">Хайлайти</a></p>'
                   + public_block
                   + ("".join(cards) or "<p>Створіть перший допис.</p>")
                   + '<script src="/static/studio-export.js" defer></script>')
        self._send_html(self._page("Студія автора", content, viewer))




    def page_looks(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            look_inventory = owned_items(conn, viewer["id"])
            own = conn.execute(
                "SELECT * FROM saved_looks WHERE user_id = ?"
                " ORDER BY id DESC LIMIT 50", (viewer["id"],)).fetchall()
            public = conn.execute(
                "SELECT l.*, u.username FROM saved_looks l"
                " JOIN users u ON u.id = l.user_id"
                " WHERE l.is_public = 1 AND l.user_id != ?"
                " AND u.is_private = 0 AND u.age_band = '18+'"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = l.user_id)"
                "  OR (b.blocker_id = l.user_id AND b.blocked_id = ?))"
                " ORDER BY l.uses DESC, l.id DESC LIMIT 50",
                (viewer["id"],) * 3).fetchall()
        look_of_day = ""
        if public:
            day = datetime.now(timezone.utc).date()
            chosen = public[day.toordinal() % len(public)]
            look_of_day = (
                f"<h2>{icon('sunrise')} {self._p('Образ дня')}</h2>"
                + self._look_card(viewer, chosen, False, look_inventory))
        own_cards = "".join(self._look_card(viewer, look, True, look_inventory)
                            for look in own)
        public_cards = "".join(self._look_card(viewer, look, False, look_inventory)
                               for look in public)
        content = f"""
        <h1>{self._p('Студія образів')}</h1>
        <p class="muted">Зберігайте образи й діліться ними: інші приміряють
        одним дотиком. Речі, яких у людини ще немає, чесно перелічаться
        й не застосуються. Ваш образ ніколи не змінює чуже тіло, тон
        шкіри чи форму обличчя.</p>
        <section class="card">
          <h2>{self._p('Зберегти поточний образ')}</h2>
          <form method="post" action="/looks/save" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer["csrf_token"])}">
            <label>Назва образу
              <input name="name" maxlength="60" required
                     placeholder="Світанок у місті"></label>
            <button type="submit" class="btn btn-primary" data-testid="look-save">
              {self._p('Зберегти образ')}</button>
          </form>
          <p class="muted">Спочатку зберіть образ у
          <a href="/me?tab=wardrobe">гардеробі</a>, потім збережіть його тут.</p>
        </section>
        {look_of_day}
        <h2>{self._p('Мої образи')}</h2>
        {own_cards or '<p class="muted">Поки порожньо.</p>'}
        <h2>{self._p('Образи спільноти')}</h2>
        {public_cards or '<p class="muted">Публічних образів поки немає.</p>'}"""
        self._send_html(self._page("Студія образів", content, viewer))

    def page_look(self, look_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            look_inventory = owned_items(conn, viewer["id"])
            look = conn.execute(
                "SELECT l.*, u.username, u.is_private, u.age_band"
                " FROM saved_looks l JOIN users u ON u.id = l.user_id"
                " WHERE l.id = ?", (look_id,)).fetchone()
            blocked = look is not None and conn.execute(
                "SELECT 1 FROM blocks WHERE"
                " (blocker_id = ? AND blocked_id = ?)"
                " OR (blocker_id = ? AND blocked_id = ?)",
                (viewer["id"], look["user_id"],
                 look["user_id"], viewer["id"])).fetchone()
        if (look is None or blocked or (
                look["user_id"] != viewer["id"] and (
                    not look["is_public"] or look["is_private"]
                    or look["age_band"] != "18+"))):
            return self._error("Образ не знайдено.", HTTPStatus.NOT_FOUND)
        content = ("<h1>Образ</h1>"
                   + self._look_card(viewer, look,
                                     look["user_id"] == viewer["id"], look_inventory)
                   + '<p><a href="/looks">← Студія образів</a></p>')
        self._send_html(self._page("Образ", content, viewer))





    def page_games(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            day, theme = self._game_day_theme()
            vis_sql, vis_params = self._people_visibility(viewer)
            entries = conn.execute(
                "SELECT e.*, u.username, u.display_name,"
                " (SELECT COUNT(*) FROM game_votes v WHERE v.entry_id = e.id)"
                " AS votes FROM game_entries e"
                " JOIN users u ON u.id = e.user_id"
                f" WHERE e.day = ? AND {vis_sql}"
                " ORDER BY votes DESC, e.id ASC LIMIT 50",
                (day, *vis_params)).fetchall()
            my_vote = conn.execute(
                "SELECT entry_id FROM game_votes WHERE day = ? AND user_id = ?",
                (day, viewer["id"])).fetchone()
            quiz_day, (quiz_q, quiz_options, _quiz_correct) = \
                self._quiz_of_day()
            quiz_done = conn.execute(
                "SELECT correct FROM quiz_answers WHERE day = ?"
                " AND user_id = ?", (quiz_day, viewer["id"])).fetchone()
            dance_seq = self._dance_sequence(quiz_day)
            dance_best = conn.execute(
                "SELECT score FROM dance_scores WHERE day = ?"
                " AND user_id = ?", (quiz_day, viewer["id"])).fetchone()
            leaders = conn.execute(
                "SELECT u.username, COUNT(v.entry_id) AS votes"
                " FROM game_entries e JOIN users u ON u.id = e.user_id"
                " LEFT JOIN game_votes v ON v.entry_id = e.id"
                f" WHERE {vis_sql}"
                " GROUP BY u.id ORDER BY votes DESC LIMIT 10",
                vis_params).fetchall()
        cards = []
        for e in entries:
            cfg = esc(json.dumps(avatar_config_of(e)))
            vote = ""
            if e["user_id"] != viewer["id"]:
                label = "Ваш голос" if my_vote and my_vote["entry_id"] == e["id"] else "Голосувати"
                vote = (f'<form method="post" action="/games/vote/{e["id"]}">'
                        f'<input type="hidden" name="csrf_token" '
                        f'value="{esc(viewer["csrf_token"])}">'
                        f'<button type="submit" class="btn btn-secondary">{label}</button></form>')
            cards.append(
                f'<section class="card game-card">'
                f'<canvas class="avatar-3d" width="300" height="350" '
                f'data-avatar-3d="{cfg}" data-avatar-hero="1" '
                f'aria-hidden="true"></canvas>'
                f'<p><strong>{esc(e["display_name"])}</strong> '
                f'@{esc(e["username"])} · {e["votes"]} голосів</p>{vote}</section>')
        leader_html = "".join(
            f'<li>@{esc(r["username"])} — {r["votes"]}</li>' for r in leaders)
        content = f"""
        <h1>{self._p('Битва образів')}</h1>
        <section class="card"><h2>Тема дня: {esc(theme)}</h2>
        <p class="muted">Безкоштовно, без «енергій», платних спроб і
        випадкових нагород. Один голос на день, за себе голосувати не можна.</p>
        <form method="post" action="/games/enter">
          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
          <button type="submit" class="btn btn-primary" data-testid="game-enter">{self._p('Виставити мій образ')}</button>
        </form></section>
        <div class="game-grid">{''.join(cards) or '<p class="muted">Поки порожньо — будьте першими.</p>'}</div>
        <section class="card">
          <h2>{self._p('Квіз дня')}</h2>
          {f'<p>{icon("check") + " Правильно! +5 монет." if quiz_done["correct"] else "Сьогодні вже відповідали — завтра нове питання."}</p>' if quiz_done else f'''
          <p>{esc(quiz_q)}</p>
          <form method="post" action="/games/quiz" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            {''.join(f'<label class="check-row"><input type="radio" name="answer" value="{i}" required> {esc(opt)}</label>' for i, opt in enumerate(quiz_options))}
            <button type="submit" class="btn btn-primary" data-testid="quiz-submit">{self._p('Відповісти')}</button>
          </form>'''}
        </section>
        <section class="card">
          <h2>{self._p('Танець-повтор')}</h2>
          <p class="muted">Повторіть рухи дня по порядку:
             {' '.join(self.DANCE_MOVES[m] for m in dance_seq)}.
             {'Ваш найкращий результат: ' + str(dance_best["score"]) + '/' + str(len(dance_seq)) if dance_best else ''}
             Повна послідовність — +5 монет раз на день.</p>
          <form method="post" action="/games/dance" class="form" id="dance-form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <input type="hidden" name="moves" id="dance-moves" value="">
            <div class="dance-pad">
              {''.join(f'<button type="button" class="btn btn-secondary" data-dance-move="{i}" aria-label="Рух {i}">{self.DANCE_MOVES[i]}</button>' for i in range(4))}
            </div>
            <p class="muted" id="dance-progress" role="status"></p>
            <button type="submit" class="btn btn-primary" data-testid="dance-submit">{self._p('Надіслати танець')}</button>
          </form>
          <script src="/static/games.js" defer></script>
        </section>
        <section class="card"><h2>{self._p('Лідери стилю')}</h2><ol>{leader_html}</ol></section>"""
        self._send_html(self._page("Ігри", content, viewer))

    # -- міні-ігри етап 2 (№36): квіз дня і танець-повтор -------------------
    # Без «енергій», платних спроб і випадкових нагород: фіксована
    # нагорода раз на день за участь/правильну відповідь.

    QUIZ_BANK = [
        ("Який колір є фірмовим акцентом Orysa?",
         ["Ірис і світанковий персик", "Неоновий ціан", "Чистий червоний"], 0),
        ("Що означає кільце навколо аватара в Orysa?",
         ["Рівень підписки", "Кільце образу людини", "Кількість монет"], 1),
        ("Скільки отримує автор із подарунка в Orysa?",
         ["50%", "70%", "30%"], 1),
        ("Що заборонено в економіці Orysa?",
         ["Продаж випадковості й платний гемблінг",
          "Косметику напряму", "Сезонний пропуск"], 0),
        ("З якого віку доступна економіка Orysa?",
         ["13 років", "16 років", "18 років"], 2),
        ("Що таке тираж лімітованої речі?",
         ["Секретна кількість", "Прозора незмінна кількість екземплярів",
          "Таймер зворотного відліку"], 1),
        ("Як позначаються AI-персонажі в Orysa?",
         ["Ніяк", "Чесним бейджем «ШІ»", "Лише в налаштуваннях"], 1),
        ("Що робить фото→3D в Orysa?",
         ["Надсилає фото на сервер",
          "Обробляє селфі лише на пристрої",
          "Продає фото брендам"], 1),
    ]
    DANCE_MOVES = ["⬅️", "⬆️", "➡️", "⬇️"]



    def page_tryon(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
        if viewer["age_band"] != "18+":
            content = """
            <section class="card"><h1>AR-примірка</h1>
            <p>Для безпеки камера в AR доступна лише повнолітнім.
            Свій образ можна приміряти на 3D-аватарі.</p>
            <p><a class="btn btn-primary" href="/me?tab=wardrobe">До гардероба</a></p>
            </section>"""
            return self._send_html(self._page("AR-примірка", content, viewer))
        content = f"""
        <section class="card tryon-card">
          <h1>AR-примірка</h1>
          <p class="muted">Кадр ніколи не покидає ваш телефон: камера працює
          лише локально, без запису, біометрії й надсилання на сервер.</p>
          <div class="tryon-stage">
            <video id="tryon-video" playsinline muted
                   aria-label="{self._p('Відео з камери для AR-примірки')}"></video>
            <canvas id="tryon-overlay" width="720" height="960"
                    aria-hidden="true"></canvas>
          </div>
          <div class="tryon-controls">
            <label>Річ <select id="tryon-item">
              <option value="glasses">Окуляри</option>
              <option value="sunglasses">Сонцезахисні окуляри</option>
              <option value="cap">Кепка</option>
              <option value="headphones">Навушники</option>
              <option value="hoodie">Худі (верх)</option>
              <option value="jacket">Куртка (верх)</option>
              <option value="sneakers">Кросівки (взуття)</option>
              <option value="earrings">Сережки</option>
              <option value="necklace">Намисто</option>
            </select></label>
            <label>Колір <input type="color" id="tryon-color" value="#22252a"></label>
            <label>Розмір <input type="range" id="tryon-scale" min="60" max="160" value="100"></label>
            <label>Висота <input type="range" id="tryon-y" min="-120" max="120" value="0"></label>
            <label>Поворот голови <input type="range" id="tryon-yaw" min="-60" max="60" value="0"></label>
          </div>
          <button type="button" class="btn btn-primary btn-block" id="tryon-start" data-testid="tryon-start">Увімкнути камеру</button>
          <button type="button" class="btn btn-secondary btn-block" id="tryon-stop" hidden>Вимкнути камеру</button>
          <label>Або фото-примірка (фото не надсилається на сервер)
            <input type="file" id="tryon-file" accept="image/*"></label>
          <button type="button" class="btn btn-secondary btn-block" id="tryon-photo" hidden>Зберегти фото на пристрій</button>
          <p class="muted" id="tryon-status" role="status"></p>
        </section>"""
        self._send_html(self._page("AR-примірка", content, viewer))


    def page_saved_messages(self) -> None:
        """Only references, never copies. Re-check access on each archive request."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if not viewer:
                return self._redirect("/login")
            uid = viewer["id"]
            raw = self.query.get("page", ["1"])[0]
            page = max(1, int(raw)) if raw.isdecimal() and len(raw) < 7 else 1
            query = self.query.get("q", [""])[0].strip()[:120]
            voice = i18n.phrase("Голосове повідомлення", self._language(viewer))
            conn.create_function("chat_preview", 1, chat_preview, deterministic=True)
            rows = conn.execute(f"""
                SELECT * FROM (
                SELECT m.id AS id, u.display_name AS title, u.username AS target, m.body AS body, m.created_at AS created_at,
                       m.attach_label AS attachment, m.voice_name IS NOT NULL AND m.attach_label IS NULL AS voice, 0 AS grouped, 0 AS topic
                FROM message_saves s JOIN messages m ON s.message_id=m.id
                JOIN users u ON u.id=CASE WHEN m.sender_id=s.user_id THEN m.recipient_id ELSE m.sender_id END
                WHERE s.user_id=:uid AND s.user_id IN (m.sender_id,m.recipient_id)
                  AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=:uid AND h.message_id=m.id)
                  AND {chat_spaces.CONTACT}
                  AND NOT EXISTS(SELECT 1 FROM dm_inbox d WHERE d.user_id=:uid
                       AND d.peer_id=u.id AND (d.hidden=1 OR m.id<=d.cleared_through))
                UNION ALL
                SELECT m.id, c.title, c.id, m.body, m.created_at, NULL, 0, 1, m.topic_id
                FROM group_saves s JOIN chat_group_messages m ON m.id=s.message_id
                JOIN chat_groups c ON c.id=m.chat_id
                JOIN chat_group_members cm ON cm.chat_id=c.id AND cm.user_id=s.user_id
                WHERE s.user_id=:uid AND NOT EXISTS(SELECT 1 FROM hidden_groups h
                    WHERE h.user_id=:uid AND h.chat_id=c.id)
                ) WHERE :query = '' OR instr(ulower(title), :needle) OR
                    instr(ulower(CASE WHEN voice THEN :voice ELSE coalesce(attachment,chat_preview(body)) END), :needle)
                ORDER BY created_at DESC, grouped, id DESC LIMIT 51 OFFSET :skip
            """, {"uid":uid,"query":query,"needle":query.lower(),"voice":voice,"skip":(page-1)*50}).fetchall()
        items = []
        for row in rows[:50]:
            target = "/chats/" + str(row["target"]) if row["grouped"] else "/messages/" + quote(row["target"])
            suffix = f'&amp;topic={row["topic"]}' if row["topic"] else ""
            preview = voice if row["voice"] else (
                row["attachment"] or chat_preview(row["body"]))
            items.append(
                f'<a class="saved-entry" href="{target}?before={row["id"] + 1}{suffix}#msg-{row["id"]}">'
                f'<strong>{esc(row["title"])}</strong><time>{esc(format_date(row["created_at"]))}</time>'
                f'<span>{esc(preview)}</span></a>')
        content = (f'<section class="saved-index"><a href="/messages">{self._p("← Усі повідомлення")}</a>'
                   f'<h1>{self._p("Збережені")}</h1>'
                   f'<form method="get"><input type="search" name="q" maxlength="120" value="{esc(query)}"'
                   f' aria-label="{self._p("Пошук")}" placeholder="{self._p("Пошук")}">'
                   f'<button type="submit" class="btn btn-primary">{self._p("Знайти")}</button></form>'
                   '<div class="saved-results" aria-live="polite">'
                   + ("".join(items) or f'<p>{self._p("Нічого не знайдено" if query else "Немає збережених повідомлень.")}</p>'))
        suffix = "&amp;q=" + quote(query, safe="") if query else ""
        if page > 1:
            content += f'<a href="?page={page-1}{suffix}">← {page-1}</a> '
        if len(rows) > 50:
            content += f'<a href="?page={page+1}{suffix}">{page+1} →</a>'
        self._send_html(self._page("Збережені", content + "</div></section>", viewer))



    def page_watch_link(self, values):
        # Keep this page independent of room lifetime. Opening a link never sends
        # a message, joins a room, loads the video, or discloses the post caption.
        number = values[0] if len(values) == 1 else ""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            author = self._public_clip_author(conn, "post:" + number, viewer)
        uk = self._language(viewer) == "uk"
        if not author:
            return self._error("Відео недоступне." if uk else "Video unavailable.", HTTPStatus.NOT_FOUND)
        title = "Дивитися разом" if uk else "Watch together"
        label = "Відкрити відео" if uk else "Open video"
        if viewer:
            action = f'<button type="button" class="wl-start">{title}</button>'
            hint = ("Обери друга, щоб запросити його до перегляду." if uk else
                    "Choose a friend to invite to this video.")
        else:
            action = f'<a class="wl-start" href="/login#watch={number}">{title}</a>'
            hint = ("Увійди або створи акаунт, щоб подивитися відео з другом." if uk else
                    "Sign in or create an account to watch with a friend.")
        lab = " data-link-lab" if getattr(self.server, "watch_link_lab", None) else ""
        play_url = f"/watch?clip={number}&amp;play=1"
        content = f"""<section class="watch-link-card" data-clip="{number}"{lab}>
          <a class="wl-cover" href="{play_url}" aria-label="{label}"><span></span></a>
          <h1>{"Тобі надіслали відео" if uk else "Someone shared a video"}</h1>
          <p class="wl-hint" role="status">{hint}</p>
          {action}
          <a class="wl-solo" href="{play_url}">{label}</a>
        </section>"""
        return self._send_html(self._page(title, content, viewer, body_class="watch-link-page"),
                               extra_headers=[("X-Robots-Tag", "noindex, nofollow")])








    def page_practice(self):
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            title = "Грати самому" if self._language(viewer) == "uk" else "Play solo"
            content = f"""<section class="together-hub practice-hall" data-practice-hall data-cat-user="{int(viewer['id'])}">
                <div class="pair-top"><a href="/messages" aria-label="{self._p('Повідомлення')}">‹</a>
                <h1>{title}</h1></div>
                <div class="pair-warning" role="alert"></div><div class="practice-body"></div>
                </section>"""
        self._send_html(self._page(title, content, viewer, body_class="direct-chat solo-page"))


    def page_group_chat(self, chat_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            chat = conn.execute(
                "SELECT c.*, me.role AS my_role FROM chat_groups c"
                " JOIN chat_group_members me ON me.chat_id = c.id"
                " AND me.user_id = ? WHERE c.id = ?",
                (viewer["id"], chat_id)).fetchone()
            if chat is None:
                return self._error("Чат не знайдено.", HTTPStatus.NOT_FOUND)
            topic = chat_spaces.number(self.query.get("topic", ["0"])[0])
            active = conn.execute("SELECT closed FROM chat_topics WHERE chat_id=? AND id=?", (chat_id, topic)).fetchone()
            if topic and not active:
                return self._error("Чат не знайдено.", HTTPStatus.NOT_FOUND)
            channel = chat["kind"] == "channel"
            owner = chat["owner_id"] == viewer["id"]
            readonly = (channel and not owner) or bool(active and active[0])
            home = f"/chats/{chat_id}" + (f"?topic={topic}" if topic else "")
            members = conn.execute(
                "SELECT u.username, u.display_name, m.role"
                " FROM chat_group_members m JOIN users u ON u.id = m.user_id"
                " WHERE m.chat_id = ? ORDER BY m.joined_at",
                (chat_id,)).fetchall()
            if self.query.get("revision") == [str(chat["revision"])]:
                return self._send_html("", HTTPStatus.NO_CONTENT)
            before = self.query.get("before", [""])[0]
            limit_id = int(before) if before.isdecimal() and len(before) <= 18 else 2**63-1
            saved = self.query.get("saved") == ["1"]
            search = self.query.get("q", [""])[0].strip()[:100]
            rows = conn.execute(
                """SELECT gm.*, u.username, u.display_name, q.body AS parent,
                          sender.display_name AS parent_name, q.bot_label AS parent_bot,
                          s.message_id IS NOT NULL AS saved
                   FROM chat_group_messages gm JOIN users u ON u.id=gm.sender_id
                   LEFT JOIN group_saves s ON s.message_id=gm.id AND s.user_id=?
                   LEFT JOIN chat_group_messages q ON gm.reply_to_id=q.id AND gm.chat_id=q.chat_id
                   LEFT JOIN users sender ON sender.id=q.sender_id
                   WHERE gm.chat_id=? AND gm.topic_id=? AND gm.id < ? AND (?=0 OR s.message_id IS NOT NULL)
                     AND instr(ulower(gm.body),ulower(?)) > 0
                   ORDER BY gm.id DESC LIMIT 100""",
                (viewer["id"], chat_id, topic, limit_id, int(saved), search)).fetchall()[::-1]
            reactions = {}
            if rows:
                ids = [r["id"] for r in rows]
                for reaction in conn.execute(
                        "SELECT message_id, emoji, COUNT(*) FROM group_reactions"
                        f" WHERE message_id IN ({','.join('?' * len(ids))}) GROUP BY message_id, emoji", ids):
                    reactions.setdefault(reaction[0], []).append(f"{reaction[1]} {reaction[2]}")
            if rows and not (saved or search or before):
                with conn:
                    chat_spaces.mark_read(conn, chat_id, topic, viewer["id"], rows[-1]["id"])
            forwards = self._forward_captions(conn, viewer, rows)
            menu, topic_name = chat_spaces.directory(conn, chat, topic, viewer, self._language(viewer)=="uk")
        rendered = []
        for m in rows:
            mid = m["id"]
            mine = m["sender_id"] == viewer["id"] and not m["bot_label"]
            author = f'{esc(m["display_name"])} @{esc(m["username"])}'
            if channel:
                author = esc(chat["title"])
            if m["bot_label"]:
                author = f'{self._p("Бот")} · {esc(m["bot_label"])}'
            original = ""
            if m["parent"] is not None:
                name = m["parent_bot"] or (chat["title"] if channel else m["parent_name"])
                original = (f'<div class="quote-preview"><strong class="quote-author" dir="auto">{esc(name)}</strong>'
                            f'<blockquote class="bubble-quote" data-reply-to="{m["reply_to_id"]}">'
                            f'{esc(m["quote_text"] or chat_preview(m["parent"])[:120])}</blockquote></div>')
            reacts = "  ".join(reactions.get(mid, []))
            edited = self._p("змінено") if m["edited_at"] else ""
            rendered.append(f"""
            <div id="msg-{mid}" class="bubble-row{' mine' if mine else ''}" data-saved="{m['saved']}" data-pinned="{m['pinned']}">
              <div class="bubble{' bubble-mine' if mine else ''}">
                <span class="muted">{author}</span>
                {self._forward_html(forwards.get(mid))}
                {original}<p>{esc(m['body'])}</p>
                <span class="msg-edited">{edited}</span>
                <span class="bubble-time">{esc(format_datetime(m['created_at']))}</span>
                <span class="bubble-reactions">{esc(reacts)}</span>
              </div>
            </div>""")
        bubbles = "".join(rendered)
        history_nav = ""
        if saved or search or before:
            history_nav = f'<a class="saved-return" href="{home}">{self._p("← Усі повідомлення")}</a>'
        # Як і в DM: проба замість len(rows) == 100 — кнопка лише коли
        # старіші повідомлення у цьому режимі справді існують.
        has_older = bool(rows) and conn.execute(
            "SELECT 1 FROM chat_group_messages gm"
            " LEFT JOIN group_saves s ON s.message_id = gm.id AND s.user_id = ?"
            " WHERE gm.chat_id = ? AND gm.topic_id = ? AND gm.id < ?"
            " AND (? = 0 OR s.message_id IS NOT NULL)"
            " AND instr(ulower(gm.body), ulower(?)) > 0 LIMIT 1",
            (viewer["id"], chat_id, topic, rows[0]["id"],
             int(saved), search)).fetchone() is not None
        if has_older:
            params = urlencode({"before": rows[0]["id"], "saved": int(saved), "q": search, "topic": topic})
            history_nav += f'<a class="older-link" href="?{esc(params)}">{self._p("Раніші повідомлення")}</a>'
        member_list = ", ".join(
            f"{esc(m['display_name'])} (@{esc(m['username'])})"
            f"{' ' + icon('crown') if m['role'] == 'owner' else ''}" for m in members)
        add_form = ""
        if channel and not owner:
            member_list = f'{self._p("Канал")} · {len(members)}'
        if owner:
            add_form = f"""
            <form method="post" action="/chats/{chat_id}/members"
                  class="comment-form">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer['csrf_token'])}">
              <input type="text" name="username" maxlength="30" required
                     placeholder="Імʼя нового учасника"
                     aria-label="Імʼя нового учасника" autocapitalize="none" spellcheck="false">
              <button type="submit" class="btn btn-secondary">{self._p('Додати')}</button>
            </form>"""
        topic_button = (f'<button type="button" class="topic-toggle" aria-haspopup="dialog">{topic_name} ▾</button>'
                        if not channel else f'<span class="channel-label">{self._p("Канал")}</span>')
        navigation = (f'<dialog class="topic-picker" aria-label="{self._p("Теми та боти")}">'
                      f'<div><strong>{self._p("Теми та боти")}</strong>'
                      f'<button type="button" aria-label="{self._p("Закрити")}">×</button></div>{menu}</dialog>' if menu else "")
        notice = self._p("Публікує лише власник") if channel else self._p("Тему закрито")
        content = f"""
        {navigation}
        <p><a href="/messages">{self._p('← Усі повідомлення')}</a></p>
        <section class="card conversation-head">
          <div><strong>{icon("users")} {esc(chat['title'])}</strong>{topic_button}
          <span class="muted">{member_list}</span></div>
        </section>
        {history_nav}
        <section class="card conversation" aria-live="polite" data-group="{chat_id}" data-topic="{topic}" data-reader="{int(readonly)}"
                 data-owner="{int(chat['owner_id'] == viewer['id'])}" data-revision="{chat["revision"]}"
                 aria-label="Історія групового чату">
          {bubbles or f'<p class="muted">{self._p("Повідомлень ще немає")}</p>'}
        </section>
        <form method="post" action="/chats/{chat_id}/messages"
              class="comment-form message-form{' reader-mode' if readonly else ''}">
          <input type="hidden" name="topic" value="{topic}">
          {f'<span class="reader-notice">{notice}</span>' if readonly else ''}
          <input type="hidden" name="csrf_token"
                 value="{esc(viewer['csrf_token'])}">
          <input type="hidden" name="reply_to" value="">
          <textarea name="body" rows="1" maxlength="{LIMITS['message']}" required {"disabled" if readonly else ""}
                    placeholder="Написати в чат…" aria-label="Текст повідомлення"
                    autocapitalize="sentences" autocomplete="off" enterkeyhint="enter"
                    dir="auto" spellcheck="true"></textarea>
          <button type="submit" class="btn btn-primary">{self._p('Надіслати')}</button>
        </form>
        {add_form}
        <form method="post" action="/chats/{chat_id}/leave"
              data-confirm="Покинути цей чат?">
          <input type="hidden" name="csrf_token"
                 value="{esc(viewer['csrf_token'])}">
          <button type="submit" class="btn btn-secondary">{self._p('Покинути чат')}</button>
        </form>"""
        self._send_html(self._page(f"Чат {chat['title']}", content, viewer))

    def page_rss(self, username: str | None = None,
                 tag: str | None = None) -> None:
        """RSS 2.0 публічних дописів: стрічка, профіль або тег."""
        from email.utils import format_datetime as rfc822
        with connect(self.db_path) as conn:
            self._publish_due(conn)
            conditions = ["p.status = 'published'", "p.audience = 'public'",
                          "p.held = 0", "u.is_private = 0",
                          "u.age_band = '18+'",
                          "(p.group_id IS NULL OR EXISTS(SELECT 1 FROM groups gg"
                          " WHERE gg.id = p.group_id"
                          " AND gg.privacy = 'public'))"]
            params: list = []
            title = f"{APP_NAME} — стрічка"
            if username:
                conditions.append("u.username = ? COLLATE NOCASE")
                params.append(username)
                title = f"{APP_NAME} — @{username}"
            if tag:
                conditions.append(
                    "EXISTS(SELECT 1 FROM post_tags pt"
                    " WHERE pt.post_id = p.id AND pt.tag = ?)")
                params.append(tag)
                title = f"{APP_NAME} — #{tag}"
            rows = conn.execute(
                "SELECT p.id, p.body, p.created_at, u.username,"
                " u.display_name FROM posts p"
                " JOIN users u ON u.id = p.author_id WHERE "
                + " AND ".join(conditions)
                + " ORDER BY p.created_at DESC, p.id DESC LIMIT 50",
                params).fetchall()
        items = []
        for row in rows:
            try:
                pub = rfc822(datetime.fromisoformat(row["created_at"]))
            except ValueError:
                pub = ""
            items.append(
                "<item>"
                f"<title>{esc(row['display_name'])}: "
                f"{esc(row['body'][:80])}</title>"
                f"<link>/profile/{quote(row['username'])}"
                f"#post-{row['id']}</link>"
                f"<guid isPermaLink=\"false\">orysa-post-{row['id']}</guid>"
                f"<pubDate>{esc(pub)}</pubDate>"
                f"<description>{esc(row['body'])}</description>"
                "</item>")
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<rss version="2.0"><channel>'
            f"<title>{esc(title)}</title><link>/</link>"
            f"<description>{esc(APP_TAGLINE)}</description>"
            + "".join(items) + "</channel></rss>")
        self._send_bytes(xml.encode("utf-8"),
                         "application/rss+xml; charset=utf-8")


    # -- API: токен-пари з ротацією й вебхуки --------------------------------
    @staticmethod
    def page_gift_ticket(self, token: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            row = self._gift_ticket(conn, token)
        if row is None or (_retired_scene(row)
                           and (viewer is None or viewer["id"] != row["sender_id"])):
            return self._error("Подарунок не знайдено.",
                               HTTPStatus.NOT_FOUND)
        label = dict(AVATAR_OPTIONS.get(row["field"], [])).get(
            row["value"], self._p("Кімната / сцена") if _retired_scene(row) else row["value"])
        rarity = ITEM_RARITY.get(row["field"], {}).get(row["value"], "rare")
        if row["claimed_at"]:
            state = "<p>Цей подарунок уже забрали.</p>"
        elif row["returned_at"]:
            state = "<p>Термін минув, річ повернулась дарувальнику.</p>"
        elif viewer is None:
            state = f"""
          <p>Зареєструйтесь або увійдіть, щоб забрати річ.
             Подарунки доступні з 18 років.</p>
          <p><a class="btn btn-primary" href="/register">
             {self._p('Створити акаунт')}</a>
             <a class="btn" href="/login">{self._p('Увійти')}</a></p>"""
        elif viewer["id"] == row["sender_id"]:
            state = f"""
          <p>Це ваш подарунок. Надішліть посилання людині або
             скасуйте — річ повернеться одразу.</p>
          <form method="post" action="/gift/{esc(token)}/cancel">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <button type="submit" class="btn btn-secondary">
              {self._p('Скасувати подарунок')}</button>
          </form>"""
        elif viewer["age_band"] != "18+" or viewer["is_ai"]:
            state = "<p>Подарунки доступні лише дорослим людям.</p>"
        else:
            state = f"""
          <form method="post" action="/gift/{esc(token)}/claim">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <button type="submit" class="btn btn-primary">
              {icon('gift')} {self._p('Забрати подарунок')}</button>
          </form>"""
        content = f"""
        <section class="card empty">
          <div class="item-stage rarity-border-{esc(rarity)}">
            <span class="item-icon">{icon('gift')}</span>
          </div>
          <h1>{esc(label)}</h1>
          <p class="muted">від @{esc(row['sender_name'])}
             · <span class="rarity-tag rarity-{esc(rarity)}">
             {esc(RARITY_LABELS.get(rarity, rarity))}</span></p>
          {f'<p>{esc(row["message"])}</p>' if row['message'] else ''}
          {state}
        </section>"""
        self._send_html(self._page("Подарунок", content, viewer))


    def page_stories(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            author = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if author is None:
                return self._error("Користувача не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if viewer is not None and self._block_between(
                    conn, viewer["id"], author["id"]):
                return self._error("Історії недоступні.",
                                   HTTPStatus.FORBIDDEN)
            viewer_id = viewer["id"] if viewer else 0
            own_stories = viewer is not None and viewer["id"] == author["id"]
            age_ok = own_stories or (
                viewer is not None
                and ((author["age_band"] == "18+")
                     == (viewer["age_band"] == "18+")
                     or self._mutual_follow(conn, viewer["id"],
                                            author["id"])))
            public_ok = (author["age_band"] == "18+"
                         and not author["is_private"])
            if not own_stories and (not age_ok or (
                    author["age_band"] != "18+" and viewer is None)):
                return self._error("Історії недоступні.",
                                   HTTPStatus.FORBIDDEN)
            # Найновіші 50 історій у хронологічному порядку: раніше
            # запит не мав жодної стелі (кожна історія — окрема картка
            # з медіа), хоча сусідні списки обмежені всюди.
            stories = conn.execute(
                "SELECT * FROM (SELECT * FROM stories"
                " WHERE user_id = ? AND expires_at > ?"
                " AND ((audience = 'public' AND ? = 1) OR user_id = ?"
                " OR (EXISTS(SELECT 1 FROM close_friends cf"
                " WHERE cf.owner_id = stories.user_id AND cf.friend_id = ?)"
                " AND ? = 1))"
                " ORDER BY id DESC LIMIT 50)"
                " ORDER BY created_at ASC, id ASC",
                (author["id"], now_iso(), 1 if public_ok else 0,
                 viewer_id, viewer_id, 1 if age_ok else 0)).fetchall()
        items = []
        for story_index, story in enumerate(stories):
            media = ""
            if story["image_name"] and MEDIA_NAME_RE.fullmatch(story["image_name"]):
                if story["media_kind"] == "video":
                    # Лише перша історія грає сама: десять autoplay-відео
                    # на сторінці з'їдають трафік і батарею глядача.
                    play = ("controls autoplay muted loop playsinline"
                            if story_index == 0 else
                            'controls preload="none" muted loop playsinline')
                    media = (f'<video class="post-image post-video" '
                             f'src="/media/{story["image_name"]}" '
                             f'aria-label="Відеоісторія користувача '
                             f'{esc(author["display_name"])}" '
                             f'{play}></video>')
                else:
                    # Як і з відео вище: пріоритет — лише першій історії.
                    # Усі фото з fetchpriority="high" змагалися за канал
                    # і гальмували перший екран; решта — lazy/low.
                    prio = ('fetchpriority="high"' if story_index == 0
                            else 'loading="lazy" fetchpriority="low"')
                    media = (f'<img class="post-image" '
                             f'src="/media/{story["image_name"]}" '
                             f'alt="Історія користувача {esc(author["display_name"])}"'
                             f'{self._dims_attr(story)} '
                             f'decoding="async" {prio}>')
            delete = ""
            if viewer is not None and viewer["id"] == author["id"]:
                delete = f"""
                <form method="post" action="/stories/{story["id"]}/delete"
                      data-confirm="Видалити цю історію?">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">{self._p('Видалити')}</button>
                </form>"""
            items.append(f"""
            <article class="card story-card">
              {media}
              {f'<p class="post-body">{linkify_hashtags(story["body"])}</p>' if story["body"] else ""}
              <p class="muted">{esc(format_datetime(story["created_at"]))}</p>
              {delete}
              {self._report_form(viewer, "story", story["id"], "Поскаржитися на історію") if viewer is not None and viewer["id"] != author["id"] else ""}
            </article>""")
        if not items:
            items.append('<section class="card empty"><p>Активних історій '
                         'немає — вони живуть 24 години.</p></section>')
        content = (f'<h1>Історії: {esc(author["display_name"])}</h1>'
                   + "".join(items)
                   + '<p><a class="btn btn-secondary" href="/">До стрічки</a></p>')
        self._send_html(self._page(
            f'Історії {author["display_name"]}', content, viewer))



    def page_runway(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            owned = owned_items(conn, viewer["id"]) if viewer else set()
            balance = coin_balance(conn, viewer["id"]) if viewer else 0
        body = runway.page(viewer, owned, balance, self._runway_prices(),
                           self._language(viewer), static_version(), APP_NAME)
        self._send_html(body, extra_headers=[("Cache-Control", "private, no-store")])

    @staticmethod
    def page_shop(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            owned = owned_items(conn, viewer["id"]) if viewer else set()
            balance = coin_balance(conn, viewer["id"]) if viewer else None
            wearing = avatar_config_of(viewer) if viewer else {}
            can_purchase = bool(viewer and viewer["age_band"] == "18+" and not viewer["is_ai"])
            history = [] if not viewer else conn.execute(
                "SELECT amount, reason, created_at FROM coin_transactions"
                " WHERE user_id = ? ORDER BY id DESC LIMIT 10",
                (viewer["id"],)).fetchall()
        sections = []
        for rarity in ("rare", "epic", "legendary", "common"):
            price = SHOP_PRICES.get(rarity, 0)
            cards = []
            for field in ITEM_FIELDS:
                for value, item_rarity in ITEM_RARITY[field].items():
                    if item_rarity != rarity or value in ("none", "bald"):
                        continue
                    label = dict(AVATAR_OPTIONS[field])[value]
                    have = (field, value) in owned
                    if have:
                        action = (f'<span class="owned-tag">{icon("check")} '
                                  f'У колекції</span>')
                    elif not price:
                        action = f'<span class="owned-tag">{self._p("Безкоштовно")}</span>'
                    elif can_purchase and balance >= price:
                        action = f"""
                        <form method="post" action="/shop/buy"
                              data-confirm="Додати «{esc(label)}» до колекції за {price} монет? Одяг 3D-моделі не зміниться.">
                          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                          <input type="hidden" name="field" value="{esc(field)}">
                          <input type="hidden" name="value" value="{esc(value)}">
                          <input type="hidden" name="total" value="{price}">
                          <button type="submit" class="btn btn-primary btn-price">{icon("coin")} {price}</button>
                        </form>"""
                    else:
                        action = (f'<span class="muted price-tag">'
                                  f'{icon("coin")} {price}</span>')
                    field_icon = {"hair_style": "hair", "top": "shirt",
                                  "bottoms": "hanger", "shoes": "shoe",
                                  "accessory": "glasses"}.get(field, "sparkles")
                    styles = runway.styles_for(field, value)
                    look = styles[0] if styles else ""
                    dye = {"top": "top_color", "bottoms": "bottom_color", "shoes": "shoe_color"}.get(field)
                    colors = ",".join(runway.outfit(i - 1)[dye] for i in styles)
                    try_url = ("/me?tab=wardrobe&amp;piece=" if viewer else "/login#piece=") + quote(value)
                    cards.append(f"""
                    <div class="item-card rarity-border-{rarity}" data-piece="{esc(value)}" data-slot="{esc(field)}" data-look="{look}"
                         data-price="{price}" data-owned="{int(have)}" data-worn="{int(wearing.get(field) == value)}"
                         data-looks="{','.join(map(str, styles))}" data-colors="{colors}">
                      <div class="item-stage stage-v{sum((field + value).encode()) % 4}" aria-hidden="true">
                        {icon(field_icon, "icon item-icon")}
                        <span class="rarity-tag rarity-{rarity}">{esc(RARITY_LABELS[rarity])}</span>
                      </div>
                      <strong>{esc(label)}</strong>
                      <span class="muted">{esc(AVATAR_LABELS[field])}</span>
                      <div class="item-actions">
                        <a class="btn btn-secondary btn-try" href="{try_url}">{self._p('Переглянути' if viewer else 'Увійти')}</a>
                        {action}
                      </div>
                    </div>""")
            rarity_plural = {"common": "Базові", "rare": "Рідкісні", "epic": "Епічні",
                             "legendary": "Легендарні"}[rarity]
            sections.append(f'<h2>{rarity_plural} речі</h2>'
                            f'<div class="item-rail">{"".join(cards)}</div>')
        reason_labels = {"world_feed": "Годування", "world_play": "Гра з котиком",
                         "world_spin": "Щоденне колесо",
                         "post": "Допис", "comment": "Коментар",
                         "mission": "Місія", "season": "Сезон",
                         "shop": "Купівля в магазині"}
        history_items = "".join(
            f'<li>{"+" if row["amount"] > 0 else ""}{row["amount"]} монет — '
            f'{esc(reason_labels.get(row["reason"], row["reason"]))} '
            f'<span class="muted">{esc(format_datetime(row["created_at"]))}</span></li>'
            for row in history) or '<li class="muted">Поки порожньо.</li>'
        wallet = balance if viewer else ("Монети" if self._language() == "uk" else "Coins")
        history_html = (f'<h2>{self._p("Останні операції")}</h2>'
                        f'<ul class="coin-history">{history_items}</ul>') if viewer else ""
        content = f"""
        <div class="screen-head">
          <h1>{self._p('Магазин')}</h1>
          <a class="runway-link" href="/shop/runway">SS27 · 3D Runway</a>
          <span class="balance-pill" data-balance="{balance or 0}" data-purchase="{int(can_purchase)}">{icon("coin")} {wallet}</span>
        </div>
        <p class="muted screen-sub">{self._p('Речі для вашого образу. Монети — лише за активність, жодного pay-to-win.')}
          <a href="/pricing">{self._p('Як це працює')}</a></p>
        {''.join(sections)}
        <details class="card rules-card">
          <summary>{self._p('Як заробляти монети')}</summary>
          <p class="muted">Допис +5 (до 25/день), коментар +2 (до 20/день),
             місія +50, сезон +100. Монети не продаються за реальні гроші
             й не виводяться — це лише косметика.</p>
          {history_html}
        </details>"""
        self._send_html(self._page("Магазин", content, viewer))


    def page_migrate(self, preview: dict | None = None) -> None:
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
        preview_html = ""
        if preview is not None:
            people = "".join(
                f'<label class="checkbox-row"><input type="checkbox" '
                f'name="follow" value="{esc(u["username"])}" checked> '
                f'{esc(u["display_name"])} @{esc(u["username"])}{self._ai_badge(u)}'
                f'{" (приватний — запит)" if u["is_private"] else ""}</label>'
                for u in preview["people"]) or \
                '<p class="muted">Збігів серед публічних акаунтів не знайдено.</p>'
            preview_html = f"""
            <section class="card"><h2>{self._p("Прев'ю імпорту")}</h2>
              <p>Знайдено людей: {len(preview["people"])} ·
                 ваших дописів до імпорту: {len(preview["posts"])}</p>
              <form method="post" action="/migrate/import" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <input type="hidden" name="archive" value="{esc(preview["raw"])}">
                {people}
                <label class="checkbox-row"><input type="checkbox" name="import_posts"
                  value="1" checked> Імпортувати мої текстові дописи (до 50)</label>
                <button class="btn btn-primary" type="submit">{self._p('Підтвердити імпорт')}</button>
              </form></section>"""
        content = f"""
        <h1>{self._p('Переїзд в Orysa')} {icon('sun')}</h1>
        <section class="card">
          <p>Завантажте <strong>офіційний архів своїх даних</strong> у TikTok,
          Instagram або Telegram і вставте його JSON нижче. Ми ніколи не просимо
          пароль від іншої мережі й нічого не скрейпимо.</p>
          <ol><li>Експортуйте дані в налаштуваннях тієї мережі.</li>
          <li>Вставте JSON зі списком підписок і, за бажанням, ваших дописів.</li>
          <li>Перевірте прев'ю й підтвердьте. Приватні акаунти й неповнолітні
          не розкриваються; чужий контент не переноситься.</li></ol>
          <form method="post" action="/migrate/preview" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>JSON архіву
              <textarea name="archive" rows="8" maxlength="200000" required
                placeholder='{{"following": ["friend"], "posts": ["Мій допис"]}}'></textarea></label>
            <label class="checkbox-row"><input type="checkbox" name="own_archive"
              value="1" required> Це мій власний архів даних</label>
            <button class="btn btn-primary" type="submit">{self._p("Показати прев'ю")}</button>
          </form>
          <p><a href="/card/{quote(viewer["username"])}">Моя картка образу</a> —
          поділіться нею в інших мережах, щоб люди знайшли вас тут.</p>
        </section>{preview_html}"""
        self._send_html(self._page("Переїзд в Orysa", content, viewer))

    @staticmethod
    def page_outfit_card(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            profile = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                " AND is_private = 0 AND age_band = '18+'",
                (username,)).fetchone()
            if profile is not None and viewer is not None \
                    and self._block_between(conn, viewer["id"],
                                            profile["id"]):
                profile = None
            if profile is None:
                return self._error("Картку не знайдено.", HTTPStatus.NOT_FOUND)
            items = conn.execute(
                "SELECT field, value FROM inventory WHERE user_id = ?"
                f" AND field != 'pet_outfit' AND {_ACTIVE_ITEM} ORDER BY field, value LIMIT 30",
                (profile["id"],)).fetchall()
        item_html = "".join(
            f'<span class="badge">{esc(i["field"])}: {esc(i["value"])}</span>'
            for i in items) or '<span class="muted">Образ ще формується</span>'
        content = f"""
        <section class="card empty">
          <p class="muted">Orysa · картка образу</p>
          <h1>{esc(profile["display_name"])}{self._ai_badge(profile)}</h1>
          <p class="muted">@{esc(profile["username"])}{
             f' · {profile["follower_count"]} підписників'
             if profile["follower_count"] else ''}</p>
          <p>{esc(profile["bio"])}</p>
          <div class="badges">{item_html}</div>
          <p><img src="/card/{quote(profile["username"])}.svg"
               alt="Картка образу {esc(profile["display_name"])}" width="320" height="400" decoding="async"></p>
          <p><a class="btn btn-primary" href="/profile/{quote(profile["username"])}">
             Відкрити профіль в Orysa</a></p>
        </section>"""
        self._send_html(self._page(
            f"Образ {profile['display_name']} в Orysa", content, viewer))

    def page_ai_characters(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            vid = viewer["id"] if viewer is not None else 0
            chars = conn.execute(
                "SELECT u.*, o.username AS owner_username FROM users u"
                " LEFT JOIN users o ON o.id = u.ai_owner_id"
                " WHERE u.is_ai = 1 AND u.ai_active = 1"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id IN (u.id, o.id))"
                "  OR (b.blocker_id IN (u.id, o.id)"
                "   AND b.blocked_id = ?))"
                " ORDER BY u.follower_count DESC, u.id DESC LIMIT 50",
                (vid, vid)).fetchall()
            show_owner = (viewer is not None
                          and viewer["age_band"] == "18+")
            mine = []
            if viewer is not None and not viewer["is_ai"]:
                mine = conn.execute(
                    "SELECT * FROM users WHERE is_ai = 1 AND ai_owner_id = ?"
                    " ORDER BY id DESC", (viewer["id"],)).fetchall()
        items = "".join(
            f'<div class="person">{self._mini_avatar(c)}'
            f'<div class="person-meta"><a class="author-name" '
            f'href="/profile/{quote(c["username"])}">{esc(c["display_name"])}</a>'
            f'{self._ai_badge(c)} <span class="muted">@{esc(c["username"])}'
            f'{" · власник @" + esc(c["owner_username"]) if c["owner_username"] and show_owner else ""}</span>'
            f'<p>{esc(c["ai_disclosure"])}</p></div></div>' for c in chars) or \
            '<p class="muted">ШІ-персонажів поки немає.</p>'
        create = ""
        if viewer is not None and viewer["age_band"] == "18+" and not viewer["is_ai"]:
            rows = ""
            for c in mine:
                rows += f"""
                <div class="card">
                  <strong>{esc(c["display_name"])}</strong>{self._ai_badge(c)}
                  <span class="muted">@{esc(c["username"])} ·
                  {"активний" if c["ai_active"] else "вимкнений"}</span>
                  <form method="post" action="/ai/{c["id"]}/post" class="form">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <label>Допис від ШІ-персонажа
                      <textarea name="body" maxlength="{LIMITS["post"]}" required></textarea></label>
                    <button class="btn btn-primary" type="submit">{self._p('Опублікувати з позначкою ШІ')}</button>
                  </form>
                  <form method="post" action="/ai/{c["id"]}/live" class="form">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <label>Назва ШІ-ефіру <input type="text" name="title" maxlength="80"></label>
                    <button class="btn btn-secondary" type="submit">{icon('bolt')} {self._p('ШІ-ефір')}</button>
                  </form>
                  <form method="post" action="/ai/{c["id"]}/toggle">
                    <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                    <button class="btn btn-secondary" type="submit">
                      {"Вимкнути" if c["ai_active"] else "Увімкнути"} персонажа</button>
                  </form>
                </div>"""
            create = f"""
            <section class="card"><h2>{self._p('Мої ШІ-персонажі')}</h2>{rows}
              <form method="post" action="/ai/create" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <label>Ім'я персонажа <input type="text" name="display_name"
                  maxlength="{LIMITS["display_name"]}" required></label>
                <label>Username <input type="text" name="username" required
                  pattern="[A-Za-z0-9_]{{3,30}}" autocapitalize="none" spellcheck="false"></label>
                <label>Розкриття (хто це і що це ШІ)
                  <textarea name="ai_disclosure" maxlength="300" required
                    placeholder="Наприклад: віртуальна стилістка Orysa, створена ШІ"></textarea></label>
                <label class="checkbox-row"><input type="checkbox" name="no_impersonation"
                  value="1" required> Це не реальна людина і не імітація реальної особи</label>
                <button class="btn btn-primary" type="submit">{self._p('Створити ШІ-персонажа')}</button>
              </form></section>"""
        content = f"""
        <h1>{self._p('ШІ-персонажі')} {icon('sparkles')}</h1>
        <p class="muted">Це не реальні люди. Кожен персонаж має позначку ШІ,
        розкриття й відповідального власника. ШІ не веде приватних розмов
        і не бере участі в економіці.</p>
        <section class="card"><div class="people-list">{items}</div></section>
        {create}"""
        self._send_html(self._page("ШІ-персонажі", content, viewer))







    def page_calls_history(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            rows = conn.execute(
                "SELECT c.*, u.username, u.display_name FROM calls c"
                " JOIN users u ON u.id = CASE WHEN c.caller_id = ?"
                " THEN c.callee_id ELSE c.caller_id END"
                " WHERE c.caller_id = ? OR c.callee_id = ?"
                " ORDER BY c.id DESC LIMIT 50",
                (viewer["id"], viewer["id"], viewer["id"])).fetchall()
            rooms = conn.execute(
                "SELECT g.slug, g.name AS group_name, ch.id AS channel_id,"
                " ch.name AS channel_name,"
                " COUNT(p.user_id) AS participants"
                " FROM group_call_rooms r"
                " JOIN groups g ON g.id = r.group_id"
                " JOIN group_channels ch ON ch.id = r.channel_id"
                " JOIN group_members me ON me.group_id = g.id"
                "  AND me.user_id = ?"
                " LEFT JOIN group_call_participants p ON p.room_id = r.id"
                "  AND p.left_at IS NULL AND p.kicked_at IS NULL"
                " WHERE r.status = 'active'"
                "  AND (ch.price_coins = 0 OR me.role IN ('owner','moderator')"
                "   OR EXISTS (SELECT 1 FROM channel_access ca"
                "    WHERE ca.channel_id = ch.id AND ca.user_id = ?))"
                " GROUP BY r.id ORDER BY r.id DESC LIMIT 20",
                (viewer["id"], viewer["id"])).fetchall()
        labels = {"ringing": "дзвонить", "accepted": "триває",
                  "declined": "відхилено", "ended": "завершено",
                  "missed": "пропущено"}
        modes = {"audio": "Голосовий", "video": "Відео",
                 "avatar": "Аватар-режим"}
        items = "".join(
            f'<li class="call-history-row">'
            f'<span>{icon("phone")} <a href="/profile/'
            f'{quote(r["username"])}">{esc(r["display_name"])}</a>'
            f' <span class="muted">{"вихідний" if r["caller_id"] == viewer["id"] else "вхідний"}'
            f' · {modes.get(r["mode"], r["mode"])}'
            f' · {labels.get(r["status"], r["status"])}</span></span>'
            f'<a class="btn btn-secondary" href="/calls/'
            f'{quote(r["username"])}">{self._p("Зателефонувати")}</a></li>'
            for r in rows)
        room_items = "".join(
            f'<li class="call-history-row"><span>{icon("users")} '
            f'{esc(r["group_name"])} · {esc(r["channel_name"])}'
            f' <span class="muted">учасників: {r["participants"]}</span>'
            f'</span><a class="btn btn-primary" href="/groups/'
            f'{quote(r["slug"])}/channels/{r["channel_id"]}/call">'
            f'{self._p("Приєднатися")}</a></li>' for r in rooms)
        rooms_section = (
            f'<section class="card"><h2>{self._p("Групові дзвінки")}</h2>'
            f'<ul class="call-history">{room_items}</ul></section>'
            if room_items else "")
        content = f"""
        <h1>{icon('phone')} {self._p('Дзвінки')}</h1>
        {rooms_section}
        <section class="card">
        {f'<ul class="call-history">{items}</ul>' if items else
         '<p class="muted">Дзвінків ще не було. Зателефонувати можна '
         'взаємним підписникам із їхнього профілю.</p>'}
        </section>"""
        self._send_html(self._page("Дзвінки", content, viewer))

    def page_call(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            target = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if target is None or target["id"] == viewer["id"]:
                return self._error("Абонента не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            mutual = self._mutual_followers(conn, viewer["id"], target["id"])
            blocked = self._block_between(conn, viewer["id"], target["id"])
            if mutual and not blocked:
                portrait = self._chat_face(target, self._chat_portraits(conn, viewer, [target]))
        if blocked or not mutual:
            content = f"""
            <h1>{icon('phone')} Дзвінок</h1>
            <section class="card"><p>Дзвонити в Orysa можна лише взаємним
            підписникам — так жоден незнайомець не додзвониться вам чи
            дитині. Підпишіться одне на одного, щоб відкрити дзвінки.</p>
            <p><a href="/profile/{quote(target["username"])}">
            Профіль {esc(target["display_name"])}</a></p></section>"""
            return self._send_html(self._page("Дзвінок", content, viewer))
        # Проміжної сторінки вибору режиму більше немає: точка входу
        # (кнопка дзвінка в чаті, профілі чи історії) одразу визначає
        # режим через ?mode=, а calls.js автостартує виклик при
        # завантаженні — натискання в чаті і є початком дзвінка.
        query = getattr(self, "query", {})
        entry_mode = (query.get("mode") or [""])[0]
        if entry_mode not in ("audio", "video", "avatar"):
            entry_mode = "audio"
        start_icon = {"video": "video", "avatar": "person"}.get(
            entry_mode, "mic")
        start_label = {"video": "Відеодзвінок",
                       "avatar": "Аватар-дзвінок"}.get(
                           entry_mode, "Голосовий")
        content = f"""
        <section class="card call-card" data-version="{static_version()}" data-call-target="{esc(target["username"])}" data-mode="{entry_mode}">
          <h1 class="call-name">{icon('phone')} {esc(target["display_name"])}</h1>
          <div class="call-stage">
            <video id="call-remote" autoplay playsinline
                   aria-label="{self._p('Відео співрозмовника')}"></video>
            <video id="call-local" autoplay playsinline muted
                   aria-label="{self._p('Ваше відео')}"></video>
            <div class="call-portrait">{portrait}</div>
            <canvas class="avatar-3d" width="300" height="360"
              data-avatar-3d="{esc(json.dumps(avatar_config_of(target)))}" data-avatar-hero="1"
              role="img" aria-label="Аватар співрозмовника"></canvas>
          </div>
          <p id="call-status" role="status">З'єднуємо…</p>
          <div class="call-actions">
            <button class="btn btn-primary call-start" id="call-start"
              type="button" hidden>{icon(start_icon)} {self._p(start_label)}</button>
            <button class="btn btn-secondary" id="call-hangup"
              type="button" hidden>Завершити</button>
          </div>
          <span hidden data-call-icon="audio">{icon('mic')}</span>
          <span hidden data-call-icon="video">{icon('video')}</span>
        </section>
        <script src="/static/call-runway.js?v={static_version()}" defer></script>
        <script src="/static/calls.js?v={static_version()}" defer></script>"""
        self._send_html(self._page("Дзвінок", content, viewer,
                                   body_class="call-page"))

    # -- групові дзвінки спільнот ---------------------------------------
    # Кімната прив'язана до каналу. Зараз транспорт — WebRTC mesh до 8
    # учасників (без зовнішніх витрат); якщо оператор задасть
    # LIVEKIT_URL/API_KEY/API_SECRET, join додатково видає короткоживучий
    # LiveKit JWT для власного SFU. Секрет ніколи не йде клієнту.





    def page_group_call(self, slug: str, channel_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            group, channel, problem = self._group_call_channel(
                conn, slug, channel_id, viewer)
            if problem:
                return self._error(problem[0], problem[1])
            room = conn.execute(
                "SELECT id FROM group_call_rooms WHERE channel_id = ?"
                " AND status = 'active'", (channel_id,)).fetchone()
        room_id = room["id"] if room else ""
        content = f"""
        <p><a href="/groups/{quote(slug)}/channels/{channel_id}">
          ← # {esc(channel["name"])}</a></p>
        <h1>{icon("phone")} {self._p('Груповий дзвінок')}</h1>
        <section class="card group-call" data-group-call
                 data-group="{esc(slug)}" data-channel="{channel_id}"
                 data-room="{room_id}">
          <p class="muted">{esc(group["name"])} · # {esc(channel["name"])}.
          {self._p('До 8 учасників. Аватар-режим доступний кожному: голос і ваш 3D-образ замість камери. Камера й мікрофон вмикаються лише після вашого дотику, запис не ведеться.')}</p>
          <div class="group-call-grid" id="group-call-grid"
               aria-live="polite"></div>
          <p id="group-call-status" role="status">
            {self._p('Оберіть режим і долучайтеся.')}</p>
          <div class="call-actions">
            <button class="btn btn-primary" type="button"
                    data-group-call-mode="audio">{icon('mic')} {self._p('Голос')}</button>
            <button class="btn btn-primary" type="button"
                    data-group-call-mode="video">{icon('video')} {self._p('Відео')}</button>
            <button class="btn btn-secondary" type="button"
                    data-group-call-mode="avatar">{icon('person')} {self._p('Аватар')}</button>
            <button class="btn btn-secondary" type="button"
                    id="group-call-mute" hidden>{self._p('Вимкнути мікрофон')}</button>
            <button class="btn btn-secondary" type="button"
                    id="group-call-leave" hidden>{self._p('Вийти')}</button>
            <button class="btn btn-secondary" type="button"
                    id="group-call-end" hidden>{self._p('Завершити для всіх')}</button>
          </div>
          <p class="muted">{self._p('Модератори можуть вимикати мікрофони й видаляти учасників. Блокування та захист неповнолітніх діють і тут.')}</p>
        </section>
        <script src="/static/group-calls.js" defer></script>"""
        self._send_html(self._page("Груповий дзвінок", content, viewer))





    def page_drafts(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            self._publish_due(conn)
            rows = conn.execute(
                "SELECT * FROM posts WHERE author_id = ?"
                " AND status IN ('draft', 'scheduled')"
                " ORDER BY COALESCE(publish_at, created_at) DESC",
                (viewer["id"],)).fetchall()
        cards = []
        for row in rows:
            when = (f"{icon('clock')} {esc(format_datetime(row['publish_at']))}"
                    if row["status"] == "scheduled"
                    else f"{icon('pen')} {self._p('Чернетка')}")
            cards.append(f"""
            <article class="card draft-card">
              <p class="muted">{when}</p>
              <p>{esc(row['body'][:300])}</p>
              <form method="post" action="/posts/{row['id']}/publish"
                    class="inline-form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-primary">
                  Опублікувати зараз</button>
              </form>
              <form method="post" action="/posts/{row['id']}/delete"
                    class="inline-form" data-confirm="Видалити чернетку?">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-secondary">{self._p('Видалити')}</button>
              </form>
            </article>""")
        # Календар-план автора (CREATOR_TOOLS §8): заплановані дописи
        # згруповано за днем публікації — чесний план без «секретних
        # годин» і маніпулятивних підказок.
        scheduled = [r for r in rows if r["status"] == "scheduled"
                     and r["publish_at"]]
        plan = ""
        if scheduled:
            by_day: dict[str, list] = {}
            for row in sorted(scheduled, key=lambda r: r["publish_at"]):
                by_day.setdefault(row["publish_at"][:10], []).append(row)
            items = "".join(
                f'<li><strong>{esc(day)}</strong> · {len(day_rows)} — '
                + "; ".join(esc(r["body"][:60]) for r in day_rows)
                + "</li>"
                for day, day_rows in by_day.items())
            plan = (f'<section class="card" data-testid="content-plan">'
                    f'<h2>{self._p("План публікацій")}</h2>'
                    f"<ul>{items}</ul></section>")
        content = ("<h1>Чернетки й заплановані</h1>" + plan
                   + ("".join(cards) or
                      '<section class="card empty"><p>Порожньо. '
                      'Чернетки бачите лише ви.</p></section>'))
        self._send_html(self._page("Чернетки", content, viewer))




    def page_owner_metrics(self) -> None:
        """Дашборд власника: WMEU, когорти, анти-метрики (помічник №17).

        Лише адмін. Агрегати з групою < 5 не показуємо (k-поріг).
        Неповнолітні у події не потрапляють взагалі.
        """
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Дашборд власника — лише для оператора.",
                                   HTTPStatus.FORBIDDEN)
            week_ago = (datetime.now(timezone.utc)
                        - timedelta(days=7)).isoformat(timespec="seconds")
            wmeu = conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM analytics_events"
                " WHERE event = 'meaningful_action' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
            wau = conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM analytics_events"
                " WHERE created_at >= ?", (week_ago,)).fetchone()[0]
            cohorts = conn.execute(
                """
                SELECT substr(u.created_at, 1, 10) AS cohort_day,
                       COUNT(DISTINCT u.id) AS users,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                           THEN u.id END) AS mature_users,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                            AND datetime(e.created_at) >= datetime(u.created_at, '+7 days')
                            AND datetime(e.created_at) < datetime(u.created_at, '+8 days')
                           THEN u.id END) AS active_d7
                FROM users u
                LEFT JOIN analytics_events e
                  ON e.user_id = u.id AND e.event = 'meaningful_action'
                WHERE u.age_band = '18+' AND u.is_admin = 0 AND u.is_ai = 0
                GROUP BY cohort_day ORDER BY cohort_day DESC LIMIT 14
                """).fetchall()
            month_ago = (datetime.now(timezone.utc)
                         - timedelta(days=30)).isoformat(timespec="seconds")
            acquisition = conn.execute(
                """
                SELECT u.acquisition_source AS channel,
                       COUNT(DISTINCT u.id) AS registrations,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                           THEN u.id END) AS mature_users,
                       COUNT(DISTINCT CASE
                           WHEN datetime(u.created_at) <= datetime('now', '-8 days')
                            AND datetime(e.created_at) >= datetime(u.created_at, '+7 days')
                            AND datetime(e.created_at) < datetime(u.created_at, '+8 days')
                           THEN u.id END) AS active_d7
                FROM users u
                LEFT JOIN analytics_events e
                  ON e.user_id = u.id AND e.event = 'meaningful_action'
                WHERE u.age_band = '18+' AND u.is_admin = 0 AND u.is_ai = 0
                  AND u.created_at >= ?
                GROUP BY u.acquisition_source
                """, (month_ago,)).fetchall()
            spend_rows = conn.execute(
                "SELECT channel, COALESCE(SUM(amount_cents), 0) AS cents"
                " FROM marketing_spend WHERE period_end >= date('now', '-30 days')"
                " GROUP BY channel").fetchall()
            reports_7d = conn.execute(
                "SELECT COUNT(*) FROM analytics_events"
                " WHERE event = 'report_filed' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
            posts_7d = conn.execute(
                "SELECT COUNT(*) FROM analytics_events"
                " WHERE event = 'post_created' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
            feed_less_7d = conn.execute(
                """SELECT CASE WHEN COUNT(DISTINCT f.user_id) >= 5 THEN COUNT(*) END
                   FROM feed_less f JOIN users u ON u.id = f.user_id
                   WHERE f.created_at >= ? AND u.age_band = '18+'
                     AND u.is_admin = 0 AND u.is_ai = 0""",
                (week_ago,)).fetchone()[0]
            # Active public threads, independent of the historical WMEU series.
            conversations_7d = conn.execute(
                """SELECT CASE WHEN COUNT(DISTINCT c.author_id) >= 5
                               THEN COUNT(DISTINCT p.id) END
                   FROM comments c JOIN posts p ON p.id = c.post_id
                   JOIN users u ON u.id = c.author_id
                   JOIN users a ON a.id = p.author_id
                   WHERE c.created_at >= ? AND c.author_id <> p.author_id
                     AND p.status = 'published' AND p.held = 0
                     AND p.audience = 'public' AND p.group_id IS NULL
                     AND u.age_band = '18+' AND a.age_band = '18+'
                     AND u.is_admin = 0 AND u.is_ai = 0
                     AND a.is_admin = 0 AND a.is_ai = 0""",
                (week_ago,)).fetchone()[0]
            events_by_type = conn.execute(
                "SELECT event, COUNT(*) AS c FROM analytics_events"
                " WHERE created_at >= ? GROUP BY event ORDER BY c DESC",
                (week_ago,)).fetchall()
        quality = round(wmeu * 100 / wau) if wau else 0
        reports_per_1000 = (round(reports_7d * 1000 / posts_7d)
                            if posts_7d else 0)
        cohort_rows = "".join(
            f"<tr><td>{esc(c['cohort_day'])}</td><td>{c['users']}</td>"
            f"<td>{c['active_d7'] if c['mature_users'] >= 5 else '— (k<5)'}"
            f"{' / ' + format(c['active_d7'] * 100 / c['mature_users'], '.1f') + '%' if c['mature_users'] >= 5 else ''}</td></tr>"
            for c in cohorts)
        spend_by_channel = {r["channel"]: r["cents"] / 100
                            for r in spend_rows}
        acquisition_by_channel = {r["channel"]: r for r in acquisition}
        channels = sorted(set(pricing.ACQUISITION_CHANNELS)
                          | set(acquisition_by_channel)
                          | set(spend_by_channel))
        acquisition_rows = []
        total_spend = total_registrations = 0
        mature_total = active_total = 0
        paid_mature = paid_active = 0
        for channel in channels:
            row = acquisition_by_channel.get(channel)
            registrations = row["registrations"] if row else 0
            mature = row["mature_users"] if row else 0
            active = row["active_d7"] if row else 0
            spend = spend_by_channel.get(channel, 0.0)
            if channel in pricing.PAID_CHANNELS:
                total_spend += spend
                total_registrations += registrations
                paid_mature += mature
                paid_active += active
            mature_total += mature
            active_total += active
            if not registrations and not spend:
                continue
            cac = spend / registrations if registrations and spend else None
            d7 = active * 100 / mature if mature >= 5 else None
            acquisition_rows.append(
                f"<tr><td>{self._p(pricing.ACQUISITION_CHANNELS.get(channel, channel))}</td>"
                f"<td>{registrations}</td><td>${spend:.2f}</td>"
                f"<td>{('$' + format(cac, '.2f')) if cac is not None else '—'}</td>"
                f"<td>{(format(d7, '.1f') + '%') if d7 is not None else '— (k<5)'}</td></tr>")
        blended_cac = (total_spend / total_registrations
                       if total_registrations and total_spend else None)
        d7_percent = (active_total * 100 / mature_total
                      if mature_total >= 5 else None)
        paid_d7_percent = (paid_active * 100 / paid_mature
                           if paid_mature >= 5 else None)
        ltv_cac = (pricing.LTV_MODEL["contribution_usd"] / blended_cac
                   if blended_cac else None)
        acquisition_decision = pricing.acquisition_decision(
            blended_cac, d7_percent, paid_d7_percent)
        channel_options = "".join(
            f'<option value="{esc(key)}">{self._p(label)}</option>'
            for key, label in pricing.ACQUISITION_CHANNELS.items()
            if key != "unknown")
        event_rows = "".join(
            f"<li>{esc(e['event'])}: {e['c']}</li>" for e in events_by_type)
        content = f"""
        <h1>{icon('chart')} {self._p('Метрики Orysa')}</h1>
        <section class="card">
          <h2>North Star: WMEU = {wmeu}</h2>
          <p>Тижневі осмислено активні користувачі. WAU (за подіями): {wau},
             якість активності WMEU/WAU: {quality}%.
             NSM росте здорово, лише якщо частка не падає.</p>
          <p>Публічні дописи з коментарями інших людей за 7 днів —
             <strong>{conversations_7d if conversations_7d is not None else '— (k&lt;5)'}</strong>.
             Кожен допис враховано один раз, окремо від WMEU.</p>
          <p>D7 — частка людей з осмисленою дією на восьму добу після реєстрації. Враховуємо лише повні доби.</p>
        </section>
        <section class="card">
          <h2>{self._p('Анти-метрики (7 днів)')}</h2>
          <ul>
            <li>Скарг на 1000 дописів: {reports_per_1000}
                (тривога: стійкий ріст)</li>
            <li>«Показувати менше»: {feed_less_7d if feed_less_7d is not None else '— (k&lt;5)'}
                (тривога: ріст частки)</li>
            <li>Час у застосунку не оптимізуємо вгору: фіча, що піднімає
                час без осмислених дій, не викочується.</li>
          </ul>
        </section>
        <section class="card">
          <h2>{self._p('Когорти реєстрації й D7')}</h2>
          <table><thead><tr><th>{self._p('День')}</th>
          <th>{self._p('Користувачів')}</th>
          <th>{self._p('Активні на D7 (7–8 днів)')}</th></tr></thead>
          <tbody>{cohort_rows or f'<tr><td colspan="3">{self._p("Поки порожньо.")}</td></tr>'}
          </tbody></table>
          <p class="muted">{self._p('Групи менші за 5 не розкриваємо (k-поріг). Неповнолітні у поведінкові метрики не потрапляють.')}</p>
        </section>
        <section class="card">
          <h2>{self._p('CAC / D7 / LTV (№71, 30 днів)')}</h2>
          <p>{self._p('Платні витрати')}: <strong>${total_spend:.2f}</strong> ·
             {self._p('платних реєстрацій')}: <strong>{total_registrations}</strong> ·
             CAC: <strong>{('$' + format(blended_cac, '.2f')) if blended_cac is not None else '—'}</strong> ·
             D7: <strong>{(format(d7_percent, '.1f') + '%') if d7_percent is not None else '— (k<5)'}</strong> ·
             {self._p('платний D7')}: <strong>{(format(paid_d7_percent, '.1f') + '%') if paid_d7_percent is not None else '— (k<5)'}</strong></p>
          <p>{self._p('Модель LTV')}: ${pricing.LTV_MODEL['revenue_usd']:.2f} {self._p('доходу')},
             ${pricing.LTV_MODEL['contribution_usd']:.2f} {self._p('внеску')}
             (ARPU ${pricing.LTV_MODEL['arpu_month_usd']:.2f} ×
             {pricing.LTV_MODEL['lifetime_months']} {self._p('міс.')}, {self._p('сценарій 1 млн MAU')});
             {self._p('LTV-внесок/CAC')}:
             <strong>{(format(ltv_cac, '.2f') + '×') if ltv_cac is not None else '—'}</strong>.
             {self._p('Стеля CAC')} ${pricing.LTV_MODEL['cac_ceiling_usd']:.2f}.</p>
          <p><strong>{self._p('Рішення')}:</strong> {self._p(acquisition_decision)}.</p>
          <table><thead><tr><th>{self._p('Канал')}</th>
          <th>{self._p('Реєстрацій')}</th>
          <th>{self._p('Витрати')}</th><th>CAC</th><th>D7</th></tr></thead>
          <tbody>{''.join(acquisition_rows) or f'<tr><td colspan="5">{self._p("Даних ще немає.")}</td></tr>'}</tbody></table>
          <p class="muted">{self._p('Лише грубий канал першої сторони для дорослих; сирі UTM, трекери й джерела неповнолітніх не зберігаються. D7 — осмислена дія у вікні 7–8 днів після реєстрації.')}</p>
          <form method="post" action="/owner/marketing-spend" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>{self._p('Канал')} <select name="channel">{channel_options}</select></label>
            <label>{self._p('Сума, USD')} <input type="number" name="amount_usd"
              min="0" max="1000000" step="0.01" required></label>
            <label>{self._p('Початок періоду')} <input type="date"
              name="period_start" required></label>
            <label>{self._p('Кінець періоду')} <input type="date"
              name="period_end" required></label>
            <label>{self._p('Нотатка')} <input type="text" name="note" maxlength="160"></label>
            <button class="btn btn-secondary" type="submit">
              {self._p('Записати витрати')}</button>
          </form>
        </section>
        <section class="card">
          <h2>{self._p('Події за 7 днів')}</h2>
          <ul>{event_rows or '<li class="muted">Подій ще немає.</li>'}</ul>
        </section>"""
        self._send_html(self._page("Метрики Orysa", content, viewer))


    def page_owner_experiments(self) -> None:
        """Реєстр експериментів №66: гіпотези, MDE, призначення, пороги."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Експерименти — лише для оператора.",
                                   HTTPStatus.FORBIDDEN)
            counts = {(r["experiment"], r["variant"]): r["c"]
                      for r in conn.execute(
                          "SELECT experiment, variant, COUNT(*) AS c"
                          " FROM experiment_assignments"
                          " GROUP BY experiment, variant")}
        rows = "".join(
            f"<tr><td>{esc(key)}</td><td>{esc(hyp)}</td><td>{esc(metric)}</td>"
            f"<td>{mde:g} п.п.</td><td>{wave}</td>"
            f"<td>{'18+' if adult else 'усі'}</td>"
            f"<td>{counts.get((key, 'a'), 0)} / {counts.get((key, 'b'), 0)}</td></tr>"
            for key, (hyp, metric, mde, wave, adult)
            in experiments.REGISTRY.items())
        content = f"""
        <h1>{icon('flask')} Експерименти Orysa</h1>
        <section class="card">
          <p>Гіпотеза й MDE фіксуються до старту; мінімум
          {experiments.MIN_DAYS} днів; впровадження B лише за ефекту ≥ MDE
          з 95% інтервалом без нуля. Анти-метрики (скарги, блокування,
          скасування) зупиняють експеримент навіть за зростання основної:
          скарги/блокування +{experiments.STOP_REPORTS_RELATIVE:.0%} —
          негайна зупинка. North Star — WMEU, не час у застосунку.
          Неповнолітні поза економічними експериментами на рівні розподілу.</p>
          <table><thead><tr><th>Ключ</th><th>Гіпотеза</th><th>Метрика</th>
          <th>MDE</th><th>Хвиля</th><th>Хто</th><th>Призначень A/B</th>
          </tr></thead><tbody>{rows}</tbody></table>
        </section>"""
        self._send_html(self._page("Експерименти", content, viewer))

    def page_wallet(self) -> None:
        """Ledger гаманця: кожна монета має запис, баланс звіряється."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            self._expire_offers(conn)  # ескроу не заморожене безстроково
            balance = coin_balance(conn, viewer["id"])
            ledger_sum = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
                " WHERE user_id = ?", (viewer["id"],)).fetchone()[0]
            rows = conn.execute(
                "SELECT amount, reason, ref_id, created_at"
                " FROM coin_transactions WHERE user_id = ?"
                " ORDER BY id DESC LIMIT 100", (viewer["id"],)).fetchall()
        consistent = balance == ledger_sum
        uk = self._language(viewer) == "uk"
        reasons = {"post": "Допис", "comment": "Коментар", "mission": "Місія",
                   "season": "Сезон", "shop": "Покупка", "gift": "Подарунок",
                   "like": "Вподобання"} if uk else {}
        items = "".join(
            f"<tr><td>{esc(format_datetime(r['created_at']))}</td>"
            f"<td>{esc(reasons.get(r['reason'], r['reason']))}</td>"
            f"<td>{'+' if r['amount'] > 0 else ''}{r['amount']} {icon("coin", "icon coin-inline")}</td></tr>"
            for r in rows)
        content = f"""
        <h1>{self._p('Гаманець')}</h1>
        <section class="card">
          <span class="muted">{"Баланс монет" if uk else "Coin balance"}</span>
          <p class="wallet-total">{icon("coin")} {balance}</p>
          <p class="muted">{"Тестові монети нараховуються за активність. Купити їх або вивести як гроші не можна." if uk else "Earn test coins through activity. They cannot be bought or redeemed for money."}</p>
          <details class="wallet-check"{"" if consistent else " open"}>
            <summary>{"Перевірка балансу" if uk else "Balance check"}</summary>
            <p class="{"" if consistent else "wallet-warning"}">
              {"Ledger-звірка" if uk else "Ledger"} ·
              {icon("check") if consistent else icon("warn")}
              {("баланс дорівнює сумі записів" if uk else "Balance matches the ledger") if consistent else
               ("Є розбіжність. Зверніться до підтримки." if uk else "Balance mismatch. Contact support.")}
            </p>
          </details>
        </section>
        <h2>{"Історія операцій" if uk else "History"}</h2>
        <table class="wallet-history">
          <thead><tr><th>{"Дата" if uk else "Date"}</th><th>{"Подія" if uk else "Activity"}</th><th>{"Сума" if uk else "Amount"}</th></tr></thead>
          <tbody>{items or '<tr><td colspan="3">Операцій ще немає.</td></tr>'}</tbody>
        </table>"""
        self._send_html(self._page("Гаманець", content, viewer))

    def page_owner_finance(self) -> None:
        """Юніт-економіка власника (тестові монети, не реальні гроші)."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Фінанси власника — лише для оператора.",
                                   HTTPStatus.FORBIDDEN)
            by_reason = conn.execute(
                "SELECT reason, COUNT(*) AS ops,"
                " COALESCE(SUM(amount), 0) AS total"
                " FROM coin_transactions GROUP BY reason"
                " ORDER BY ABS(total) DESC").fetchall()
            minted = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
                " WHERE amount > 0").fetchone()[0]
            spent = conn.execute(
                "SELECT COALESCE(-SUM(amount), 0) FROM coin_transactions"
                " WHERE amount < 0").fetchone()[0]
            balances = conn.execute(
                "SELECT COALESCE(SUM(balance), 0) FROM wallets"
                ).fetchone()[0]
            gift_liability = conn.execute(
                "SELECT COALESCE(SUM(author_share), 0) FROM gift_ledger"
                ).fetchone()[0]
            platform_rows = conn.execute(
                "SELECT stream, COUNT(*) AS ops,"
                " COALESCE(SUM(amount_coins), 0) AS total"
                " FROM platform_ledger GROUP BY stream").fetchall()
            gift_platform = conn.execute(
                "SELECT COALESCE(SUM(platform_share), 0) FROM gift_ledger"
                ).fetchone()[0]
            week_ago = (datetime.now(timezone.utc)
                        - timedelta(days=7)).isoformat(timespec="seconds")
            wmeu = conn.execute(
                "SELECT COUNT(DISTINCT user_id) FROM analytics_events"
                " WHERE event = 'meaningful_action' AND created_at >= ?",
                (week_ago,)).fetchone()[0]
        rows = "".join(
            f"<tr><td>{esc(r['reason'])}</td><td>{r['ops']}</td>"
            f"<td>{r['total']} {icon("coin", "icon coin-inline")}</td></tr>" for r in by_reason)
        stream_totals = {r["stream"]: r["total"] for r in platform_rows}
        stream_totals["gift_platform"] = gift_platform
        stream_rows = "".join(
            f"<tr><td>{esc(label)}</td>"
            f"<td>{stream_totals.get(key, 0)} {icon("coin", "icon coin-inline")}</td></tr>"
            for key, label in pricing.REVENUE_STREAMS.items())
        ladder = "".join(
            f"<tr><td>{esc(country)}</td>"
            f"<td>${pricing.price_for('orysa_plus_month', country)}</td>"
            f"<td>${pricing.price_for('season_pass', country)}</td></tr>"
            for country in ("US", "UA", "PL", "IN", "BR"))
        content = f"""
        <h1>{icon('coin')} {self._p('Фінанси Orysa')}</h1>
        <section class="card">
          <p>Тестовий режим: реальні платежі не підключено.
             Випущено монет: <strong>{minted}</strong>, витрачено:
             <strong>{spent}</strong>, на балансах: <strong>{balances}</strong>
             (звірка: {icon("check") if minted - spent == balances else icon("warn")}).</p>
          <p>Зобовʼязання перед авторами за подарунками (70%):
             <strong>{icon("coin", "icon coin-inline")} {gift_liability}</strong> ·
             WMEU: {wmeu}</p>
          <p class="muted">Комісії: дропи брендів
             {pricing.COMMISSIONS['brand_drop_percent']}%, UGC
             {pricing.COMMISSIONS['ugc_drop_percent']}%, перепродаж
             {pricing.COMMISSIONS['resale_platform_percent']}% + роялті
             {pricing.COMMISSIONS['resale_royalty_percent']}%, подарунки
             авторам 70%.</p>
        </section>
        <section class="card">
          <h2>Дохід за потоками (комісії платформи, тестові монети)</h2>
          <table><thead><tr><th>Потік</th><th>Комісія платформи</th>
          </tr></thead><tbody>{stream_rows}</tbody></table>
          <p class="muted">Тарифи бізнесу: {', '.join(
              f"{esc(plan['name'])} ${plan['price_usd_month']}/міс"
              for plan in pricing.BUSINESS_PLANS.values())};
          API: {', '.join(
              f"{esc(plan['name'])} "
              + (f"${plan['price_usd_month']}/міс"
                 if plan['price_usd_month'] is not None else "за обсягом")
              for plan in pricing.API_PLANS.values())}.
          Реальні платежі не підключено.</p>
        </section>
        <section class="card">
          <h2>{self._p('Операції за причинами')}</h2>
          <table><thead><tr><th>Причина</th><th>Операцій</th>
          <th>Сума</th></tr></thead><tbody>{rows}</tbody></table>
        </section>
        <section class="card">
          <h2>{self._p('Регіональна драбина цін (референс USD)')}</h2>
          <table><thead><tr><th>Країна</th><th>Orysa+/міс</th>
          <th>Сезонний пропуск</th></tr></thead>
          <tbody>{ladder}</tbody></table>
          <p class="muted">Одна драбина для регіону, відкрита користувачу.
             Жодних персональних цін за поведінкою.</p>
        </section>"""
        self._send_html(self._page("Фінанси Orysa", content, viewer))

    def page_analytics(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            uid = viewer["id"]

            def scalar(sql: str, params: tuple) -> int:
                return conn.execute(sql, params).fetchone()[0]

            totals = {
                "views": scalar(
                    "SELECT COUNT(*) FROM post_views v"
                    " JOIN posts p ON p.id = v.post_id"
                    " WHERE p.author_id = ?", (uid,)),
                "likes": scalar(
                    "SELECT COUNT(*) FROM likes l"
                    " JOIN posts p ON p.id = l.post_id"
                    " WHERE p.author_id = ?", (uid,)),
                "comments": scalar(
                    "SELECT COUNT(*) FROM comments c"
                    " JOIN posts p ON p.id = c.post_id"
                    " WHERE p.author_id = ?", (uid,)),
                "followers": scalar(
                    "SELECT COUNT(*) FROM follows WHERE following_id = ?",
                    (uid,)),
                "posts": scalar(
                    "SELECT COUNT(*) FROM posts WHERE author_id = ?", (uid,)),
            }
            windows = []
            for days in (7, 30):
                since = (datetime.now(timezone.utc)
                         - timedelta(days=days)).date().isoformat()
                views = scalar(
                    "SELECT COUNT(*) FROM post_views v"
                    " JOIN posts p ON p.id = v.post_id"
                    " WHERE p.author_id = ? AND v.viewed_on >= ?",
                    (uid, since))
                new_followers = scalar(
                    "SELECT COUNT(*) FROM follows WHERE following_id = ?"
                    " AND substr(created_at, 1, 10) >= ?", (uid, since))
                windows.append((days, views, new_followers))
            gift_row = conn.execute(
                "SELECT COUNT(*) AS gifts,"
                " COALESCE(SUM(coins), 0) AS coins,"
                " COALESCE(SUM(author_share), 0) AS share"
                " FROM gift_ledger WHERE recipient_id = ?",
                (uid,)).fetchone()
            gift_income = {"gifts": gift_row["gifts"],
                           "coins": gift_row["coins"],
                           "share": gift_row["share"]}
            top = conn.execute(
                """
                SELECT p.id, p.body, p.created_at,
                       (SELECT COUNT(*) FROM post_views v
                        WHERE v.post_id = p.id) AS views,
                       (SELECT COUNT(*) FROM likes l
                        WHERE l.post_id = p.id) AS likes,
                       (SELECT COUNT(*) FROM comments c
                        WHERE c.post_id = p.id) AS comments
                FROM posts p WHERE p.author_id = ?
                ORDER BY views DESC, likes DESC, p.id DESC LIMIT 10
                """, (uid,)).fetchall()
            kind_rows = conn.execute(
                "SELECT p.media_kind, COUNT(DISTINCT p.id) AS posts,"
                " COUNT(v.post_id) AS views FROM posts p"
                " LEFT JOIN post_views v ON v.post_id = p.id"
                " WHERE p.author_id = ? GROUP BY p.media_kind"
                " ORDER BY views DESC", (uid,)).fetchall()
            template_uses = conn.execute(
                "SELECT COALESCE(SUM(uses), 0) FROM edit_templates"
                " WHERE user_id = ?", (uid,)).fetchone()[0]
            look_row = conn.execute(
                "SELECT COUNT(*) AS looks,"
                " COALESCE(SUM(uses), 0) AS tries,"
                " COALESCE(SUM(is_public), 0) AS public_looks"
                " FROM saved_looks WHERE user_id = ?", (uid,)).fetchone()
            top_look = conn.execute(
                "SELECT name, uses FROM saved_looks WHERE user_id = ?"
                " ORDER BY uses DESC, id DESC LIMIT 1", (uid,)).fetchone()
        kind_labels = {"video": icon("video") + " Відео",
                       "image": icon("camera") + " Фото",
                       "text": icon("doc") + " Текст",
                       "audio": icon("mic") + " Аудіо"}
        kind_items = "".join(
            f'<li>{kind_labels.get(r["media_kind"], esc(r["media_kind"]))}: '
            f'{r["posts"]} дописів · {icon("eye")} {r["views"]} · середнє '
            f'{round(r["views"] / r["posts"], 1) if r["posts"] else 0} '
            f'на допис</li>' for r in kind_rows)
        engagement = (round((totals["likes"] + totals["comments"]) * 100
                            / totals["views"], 1) if totals["views"] else 0)
        window_rows = "".join(
            f"<li>Останні {days} днів: {icon('eye')} {views} переглядів,"
            f" +{followers} підписників</li>"
            for days, views, followers in windows)
        top_items = "".join(
            f'<li><a href="/#post-{row["id"]}">'
            f'{esc((row["body"] or "Медіадопис")[:80])}</a>'
            f' <span class="muted">{icon("eye")} {row["views"]} · {icon("heart")} {row["likes"]}'
            f' · {icon("comment")} {row["comments"]}</span></li>' for row in top)
        content = f"""
        <h1>{icon('chart')} {self._p('Аналітика')}</h1>
        <section class="card">
          <h2>{self._p('Загалом')}</h2>
          <ul>
            <li>{icon('eye')} Перегляди: <strong>{totals["views"]}</strong></li>
            <li>{icon('heart')} Вподобання: <strong>{totals["likes"]}</strong></li>
            <li>{icon('comment')} Коментарі: <strong>{totals["comments"]}</strong></li>
            <li>{icon('users')} Підписники: <strong>{totals["followers"]}</strong></li>
            <li>{icon('doc')} Дописи: <strong>{totals["posts"]}</strong></li>
            <li>{icon('trend')} Залученість: <strong>{engagement}%</strong>
                <span class="muted">(лайки+коментарі / перегляди)</span></li>
          </ul>
        </section>
        <section class="card">
          <h2>{self._p('Зростання')}</h2>
          <ul>{window_rows}</ul>
        </section>
        <section class="card">
          <h2>{icon('gift')} {self._p('Дохід від подарунків')}</h2>
          <p>Отримано подарунків: <strong>{gift_income["gifts"]}</strong>,
             ваша частка (70%): <strong>{icon("coin", "icon coin-inline")} {gift_income["share"]}</strong>
             з {gift_income["coins"]} монет вартості.
             <span class="muted">Тестовий режим: лише внутрішні монети,
             без готівкового еквівалента.</span></p>
        </section>
        <section class="card">
          <h2>{self._p('Що працює у вас')}</h2>
          <ul>{kind_items or '<li class="muted">Поки немає даних.</li>'}</ul>
          <p>{icon("sparkles")} Ваші шаблони монтажу застосували
             <strong>{template_uses}</strong> разів.</p>
          <p>{icon("hanger")} Ваші образи приміряли
             <strong>{look_row["tries"]}</strong> разів
             ({look_row["public_looks"]} публічних з {look_row["looks"]}).</p>
          {f'<p class="muted">Найпопулярніший образ: {esc(top_look["name"])}'
           f' — {top_look["uses"]} примірянь.</p>' if top_look else ""}
          <p class="muted">Підказки лише з ваших власних даних, без
             порівняння з іншими й без тиску публікувати частіше.</p>
        </section>
        <section class="card">
          <h2>{self._p('Найкращі дописи')}</h2>
          <ol>{top_items or '<li class="muted">Поки немає дописів.</li>'}</ol>
        </section>"""
        self._send_html(self._page("Аналітика", content, viewer))

    def page_saved(self) -> None:
        page = self._page_number()
        per_page = 20
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            ids = [row[0] for row in conn.execute(
                "SELECT post_id FROM bookmarks WHERE user_id = ?"
                " ORDER BY created_at DESC, post_id DESC LIMIT ? OFFSET ?",
                (viewer["id"], per_page + 1, (page - 1) * per_page)).fetchall()]
            has_next = len(ids) > per_page
            posts, comments = self._posts_by_ids(
                conn, viewer["id"], ids[:per_page])
            campaign = page == 1 and conn.execute(
                "SELECT 1 FROM world_choices WHERE user_id=? AND item='bookmark' AND value=1",
                (viewer["id"],)).fetchone()
        cards = "".join(self._post_card(p, comments[p["id"]], viewer)
                        for p in posts)
        if campaign:
            label = "Колекція Софії" if self._language(viewer) == "uk" else "Sofia’s collection"
            cards = f'<a class="story-portal" href="/?world=sofia">{label} {icon("bookmark")}</a>' + cards
        if not cards:
            cards = ('<section class="card empty"><p>Поки нічого не збережено. '
                     'Натисніть закладку під дописом, щоб повернутися до нього пізніше.'
                     f'</p><a class="btn btn-secondary" href="/">{self._tr("feed", viewer)}</a></section>')
        pager = '<nav class="pager" aria-label="Сторінки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/saved?page={page - 1}">← Новіші</a>'
        if has_next:
            pager += f'<a class="btn btn-secondary" data-infinite-next href="/saved?page={page + 1}">Старіші →</a>'
        pager += "</nav>"
        if page <= 1 and not has_next:
            pager = ""
        content = f"<h1>{self._p('Збережене')} {icon('bookmark')}</h1>{cards}{pager}"
        self._send_html(self._page("Збережене", content, viewer))




    def page_brand_products(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if viewer["is_admin"]:
                rows = conn.execute(
                    "SELECT p.*, u.username FROM product_submissions p"
                    " JOIN users u ON u.id = p.brand_id"
                    " ORDER BY p.id DESC LIMIT 50").fetchall()
            else:
                rows = conn.execute(
                    "SELECT p.*, u.username FROM product_submissions p"
                    " JOIN users u ON u.id = p.brand_id"
                    " WHERE p.brand_id = ? ORDER BY p.id DESC LIMIT 50",
                    (viewer["id"],)).fetchall()
        slot_options = "".join(
            f'<option value="{esc(key)}">{esc(t["label"])}'
            f' (фото: {t["min_photos"]}+ — {esc(", ".join(t["angles"]))})'
            f'</option>' for key, t in SLOT_TEMPLATES.items())
        cards = []
        for row in rows:
            quality = json.loads(row["quality_json"] or "{}")
            warnings = "".join(
                f'<li>{esc(w)}</li>' for w in quality.get("warnings", []))
            review = ""
            if viewer["is_admin"] and row["status"] == "in_review":
                review = f"""
                <form method="post" action="/brand/products/{row['id']}/review">
                  <input type="hidden" name="csrf_token"
                         value="{esc(viewer['csrf_token'])}">
                  <input type="text" name="note" maxlength="300"
                         placeholder="Нотатка модерації">
                  <button type="submit" name="decision" value="approve"
                          class="btn btn-primary">{self._p('Схвалити й опублікувати дроп')}</button>
                  <button type="submit" name="decision" value="reject"
                          class="btn btn-secondary">{self._p('Відхилити')}</button>
                </form>"""
            cards.append(f"""
            <div class="item-card">
              <strong>{esc(row['title'])}</strong>
              <span class="muted">@{esc(row['username'])} ·
                {esc(SLOT_TEMPLATES[row['slot']]['label'])} ·
                стан: {esc(row['status'])}</span>
              <span>Тираж {row['edition_size']} · {icon("coin", "icon coin-inline")} {row['price_coins']}</span>
              {f'<ul>{warnings}</ul>' if warnings else ''}
              {f'<p class="muted">{esc(row["review_note"])}</p>' if row['review_note'] else ''}
              {review}
            </div>""")
        content = f"""
        <h1>{self._p('3D-продукти бренду')}</h1>
        <section class="card">
          <p>Сфотографуйте реальний продукт із кількох ракурсів — Orysa
             посадить його на шаблон слота аватара як реалістичний 3D-скін
             лімітованим тиражем. Нейтральний фон, рівне світло, продукт
             займає 70–90% кадру, окремо — логотип крупним планом.
             Після модерації прав і якості дроп зʼявиться на маркетплейсі.</p>
          <form method="post" action="/brand/products"
                enctype="multipart/form-data" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва продукту
              <input type="text" name="title" maxlength="100" required></label>
            <label>Слот посадки
              <select name="slot">{slot_options}</select></label>
            <label>Основний колір
              <input type="color" name="color" value="#22252a"></label>
            <label>Тираж (прозорий і незмінний)
              <input type="number" name="edition_size" value="100"
                     min="1" max="100000" required></label>
            <label>Ціна в монетах (тестовий режим)
              <input type="number" name="price_coins" value="100"
                     min="1" required></label>
            <label>Фото 1 <input type="file" name="photo1"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label>Фото 2 <input type="file" name="photo2"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label>Фото 3 <input type="file" name="photo3"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label>Фото 4 <input type="file" name="photo4"
                   accept="image/png,image/jpeg,image/webp"></label>
            <label><input type="checkbox" name="rights_confirmed" value="1"
                   required> Підтверджую права на дизайн і товарний знак</label>
            <button type="submit" class="btn btn-primary">
              Подати продукт на 3D-скін</button>
          </form>
        </section>
        <h2>{self._p('Ваші продукти')}</h2>
        <div class="item-grid">{''.join(cards) or '<p class="muted">Поки порожньо.</p>'}</div>"""
        self._send_html(self._page("3D-продукти бренду", content, viewer))


    def page_verify_item(self, item_id: int) -> None:
        """Публічний реєстр: серія, власник, історія — антипідробка."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            item = conn.execute(
                "SELECT i.*, e.title, e.edition_size, e.minted,"
                " u.username AS owner_name, c.username AS creator_name,"
                " c.business_verified FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " JOIN users u ON u.id = i.owner_id"
                " JOIN users c ON c.id = e.creator_id WHERE i.id = ?",
                (item_id,)).fetchone()
            if item is None:
                return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
            # Історія росте з кожним перепродажем безмежно: показуємо
            # найновіші 100 записів, порядок лишаємо хронологічним
            # (той самий прийом підзапиту, що й у DM/каналі спільноти).
            history = conn.execute(
                "SELECT * FROM (SELECT h.id, h.kind, h.price_coins,"
                " h.created_at, t.username AS to_name"
                " FROM ownership_history h"
                " JOIN users t ON t.id = h.to_user_id"
                " WHERE h.item_id = ? ORDER BY h.id DESC LIMIT 100)"
                " ORDER BY id ASC", (item_id,)).fetchall()
        rows = "".join(
            f'<li>{esc(h["kind"])} → @{esc(h["to_name"])} · '
            f'{icon("coin", "icon coin-inline")} {h["price_coins"]} · {esc(format_datetime(h["created_at"]))}</li>'
            for h in history)
        csrf = (f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">' if viewer else "")
        content = f"""
        <h1>{esc(item['title'])}</h1>
        <section class="card">
          <p>Екземпляр <strong>#{item['serial']}/{item['edition_size']}</strong>
             · випущено {item['minted']} з {item['edition_size']} ·
             творець @{esc(item['creator_name'])}
             {'✓' if item['business_verified'] else ''} ·
             власник @{esc(item['owner_name'])}</p>
          <p class="muted">Тираж публічний і незмінний: підробити серійний
             номер неможливо, реєстр показує справжнього власника.</p>
          <h2>{self._p('Історія володіння')}</h2>
          <ul>{rows or '<li class="muted">Порожньо.</li>'}</ul>
          <form method="post" action="/verify/item/{item_id}" class="form">
            {csrf}
            <label>Код автентичності власника
              <input type="text" name="code" maxlength="32"
                     autocomplete="off"></label>
            <button type="submit" class="btn btn-primary">
              Перевірити код</button>
          </form>
        </section>"""
        self._send_html(self._page("Перевірка речі", content, viewer))



    def page_brand_cabinet(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_business"]:
                return self._error(
                    "Кабінет бренду — для бізнес-сторінок.",
                    HTTPStatus.FORBIDDEN)
            stats = self._brand_stats(conn, viewer["id"])
            submissions = conn.execute(
                "SELECT status, COUNT(*) AS c FROM product_submissions"
                " WHERE brand_id = ? GROUP BY status",
                (viewer["id"],)).fetchall()
            partner_keys = conn.execute(
                "SELECT id, name, key_prefix, scopes, last_used_at,"
                " expires_at, created_at FROM partner_keys"
                " WHERE user_id = ? AND revoked_at IS NULL"
                " ORDER BY id DESC", (viewer["id"],)).fetchall()
        cards = "".join(f"""
            <div class="item-card">
              <strong>{esc(e['title'])}</strong>
              <span>Тираж {e['minted']}/{e['edition_size']} ·
                власників {e['owners']} · перепродажів {e['resales']}</span>
              <span class="muted">{'Дроп: ' + esc(format_datetime(e['release_at'])) if e['release_at'] else 'Дроп відкрито'}</span>
              <form method="post" action="/brand/editions/{e['id']}/codes"
                    class="inline-form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <input type="number" name="count" value="10" min="1"
                       max="1000" aria-label="Кількість QR-кодів">
                <button type="submit" class="btn btn-secondary">
                  QR-коди для упаковки</button>
              </form>
            </div>""" for e in stats["editions"] if not _retired_scene(e))
        scope_boxes = "".join(
            f'<label><input type="checkbox" name="scope_{sc}" value="1"'
            f'{" checked" if sc == "brand:catalog:read" else ""}> {sc}</label>'
            for sc in PARTNER_SCOPES)
        key_rows = "".join(f"""
            <li><strong>{esc(k['name'])}</strong> · <code>{esc(k['key_prefix'])}…</code>
              · {esc(k['scopes'])}
              · <span class="muted">останнє використання:
              {esc(k['last_used_at'] or 'ще не було')}</span>
              <form method="post" action="/brand/partner-keys/{k['id']}/revoke"
                    class="inline-form">
                <input type="hidden" name="csrf_token"
                       value="{esc(viewer['csrf_token'])}">
                <button type="submit" class="btn btn-secondary">Відкликати</button>
              </form></li>""" for k in partner_keys)
        keys_section = f"""
        <section class="card">
          <h2>{self._p('Партнерські ключі API (фаза 3)')}</h2>
          <p class="muted">Ключ бачить лише каталог і аналітику вашого
             бренду в межах обраних скоупів. Доступу до повідомлень,
             підписників і даних неповнолітніх ключі не дають.
             Секрет показується один раз при створенні; у базі — лише хеш.</p>
          <ul>{key_rows or '<li class="muted">Ключів ще немає.</li>'}</ul>
          <form method="post" action="/brand/partner-keys" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва ключа
              <input type="text" name="name" maxlength="60" required></label>
            <fieldset><legend>Скоупи</legend>{scope_boxes}</fieldset>
            <button type="submit" class="btn btn-primary">Створити ключ</button>
          </form>
        </section>"""
        content = f"""
        <h1>{icon('building')} {self._p('Кабінет бренду')}</h1>
        <section class="card">
          <p>Дохід із дропів і роялті (тестові монети):
             <strong>{icon("coin", "icon coin-inline")} {stats['revenue_coins']}</strong> ·
             речей зараз носять на аватарах:
             <strong>{stats['wearing_now']}</strong></p>
          <p class="muted">3D-продукти за станами:
             {esc(', '.join(f"{r['status']}: {r['c']}" for r in submissions) or 'ще немає')}</p>
          <p><a class="btn btn-primary" href="/brand/products">
               3D-продукти</a>
             <a class="btn btn-secondary" href="/brand/report.json">
               Експорт кейс-звіту (JSON)</a>
             <a class="btn btn-secondary" href="/registry">
               Публічний реєстр тиражів</a></p>
        </section>
        {keys_section}
        <h2>{self._p('Ваші дропи')}</h2>
        <div class="item-grid">{cards or '<p class="muted">Дропів ще немає.</p>'}</div>"""
        self._send_html(self._page("Кабінет бренду", content, viewer))



    def page_registry(self) -> None:
        """Публічний реєстр тиражів і власників (прозорість)."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            editions = conn.execute(
                "SELECT e.*, u.username, u.business_name,"
                " u.business_verified FROM limited_editions e"
                " JOIN users u ON u.id = e.creator_id"
                " ORDER BY e.id DESC LIMIT 100").fetchall()
        rows = "".join(
            f"<tr><td>{esc(e['title'])}</td>"
            f"<td>@{esc(e['username'])}"
            f"{' ✓' if e['business_verified'] else ''}</td>"
            f"<td>{e['minted']}/{e['edition_size']}</td>"
            f"<td>{esc(format_datetime(e['release_at'])) if e['release_at'] else 'відкрито'}</td></tr>"
            for e in editions)
        content = f"""
        <h1>{icon('doc')} {self._p('Реєстр тиражів')}</h1>
        <section class="card">
          <p>Кожен тираж публічний і незмінний. Власника й історію
             екземпляра перевіряйте за кодом автентичності на сторінці
             речі (/verify/item/&lt;id&gt;).</p>
          <table><thead><tr><th>Річ</th><th>Творець</th>
          <th>Випущено/тираж</th><th>Дроп</th></tr></thead>
          <tbody>{rows or '<tr><td colspan="4">Порожньо.</td></tr>'}</tbody>
          </table>
        </section>"""
        self._send_html(self._page("Реєстр тиражів", content, viewer))



    def page_designer(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            submissions = conn.execute(
                "SELECT * FROM ugc_submissions WHERE designer_id = ?"
                " ORDER BY id DESC LIMIT 30", (viewer["id"],)).fetchall()
            earnings = conn.execute(
                "SELECT COALESCE(SUM(amount), 0) AS total"
                " FROM coin_transactions WHERE user_id = ?"
                " AND reason IN ('edition_sale', 'resale_royalty')",
                (viewer["id"],)).fetchone()["total"]
            pending = []
            if viewer["is_admin"]:
                pending = conn.execute(
                    "SELECT s.*, u.username FROM ugc_submissions s"
                    " JOIN users u ON u.id = s.designer_id"
                    f" WHERE s.status = 'pending' AND {_ACTIVE_ITEM} ORDER BY s.id LIMIT 50"
                ).fetchall()
        adult = viewer["age_band"] == "18+" and not viewer["is_ai"]
        field_options = "".join(
            f'<option value="{esc(field)}">{esc(field)}</option>'
            for field in ITEM_RARITY)
        value_options = "".join(
            f'<option value="{esc(value)}">{esc(field)}: {esc(value)}'
            f' ({esc(rarity)})</option>'
            for field, values in ITEM_RARITY.items()
            for value, rarity in values.items())
        status_labels = {"pending": "на модерації", "approved": "опубліковано",
                         "rejected": "відхилено"}
        my_items = "".join(
            f'<li><strong>{esc(s["title"])}</strong> · '
            f'{esc(s["field"])}/{esc(s["value"])} · тираж '
            f'{s["edition_size"]} · {icon("coin", "icon coin-inline")} {s["price_coins"]} · '
            f'{status_labels.get(s["status"], s["status"])}'
            + (f' · {esc(s["review_note"])}' if s["review_note"] else "")
            + "</li>" for s in submissions) \
            or '<li class="muted">Ще немає поданих речей.</li>'
        review_html = ""
        if viewer["is_admin"]:
            review_items = "".join(
                f'<li><strong>{esc(s["title"])}</strong> від '
                f'@{esc(s["username"])} · {esc(s["field"])}/'
                f'{esc(s["value"])} · тираж {s["edition_size"]} · '
                f'{icon("coin", "icon coin-inline")} {s["price_coins"]}'
                f'<form method="post" class="inline-form" '
                f'action="/designer/review/{s["id"]}/approve">'
                f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">'
                f'<button type="submit" class="btn btn-primary">'
                f'Опублікувати</button></form>'
                f'<form method="post" class="inline-form" '
                f'action="/designer/review/{s["id"]}/reject">'
                f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">'
                f'<input type="text" name="note" maxlength="200" '
                f'placeholder="Причина">'
                f'<button type="submit" class="btn btn-secondary">'
                f'Відхилити</button></form></li>' for s in pending) \
                or '<li class="muted">Черга порожня.</li>'
            review_html = f"""
        <section class="card">
          <h2>{self._p('Модерація каталогу UGC')}</h2>
          <ul>{review_items}</ul>
        </section>"""
        form_html = f"""
          <form method="post" action="/designer/submit" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва речі <input type="text" name="title"
                   maxlength="100" required></label>
            <label>Слот <select name="field">{field_options}</select></label>
            <label>Модель <select name="value">{value_options}</select></label>
            <label>Тираж <input type="number" name="edition_size"
                   min="1" max="100000" value="100" required></label>
            <label>Ціна, монет <input type="number" name="price_coins"
                   min="1" max="10000000" value="100" required></label>
            <label>Роялті з перепродажу, %
              <input type="number" name="royalty_percent" min="0" max="30"
                     value="5"></label>
            <label class="checkbox-row">
              <input type="checkbox" name="rights_confirmed" value="1"
                     required>
              Це моя власна робота; я не копіюю чужі бренди й дизайни</label>
            <button type="submit" class="btn btn-primary">
              Подати на модерацію</button>
          </form>""" if adult else (
            '<p class="muted">Дизайнером речей можна стати з 18 років.</p>')
        content = f"""
        <h1>{self._p('Студія дизайнера')}</h1>
        <section class="card">
          <p>Ваші речі носять аватари всієї мережі. Ви отримуєте
             <strong>80% з кожного продажу</strong> і роялті з кожного
             перепродажу. Тираж прозорий і незмінний, самовикуп і платне
             просування заборонені. Публікація — після модерації каталогу:
             перевіряємо права, копії брендів і якість.</p>
          <p>Зароблено на речах: <strong>{icon("coin", "icon coin-inline")} {earnings}</strong></p>
          {form_html}
        </section>
        <section class="card">
          <h2>{self._p('Мої речі')}</h2>
          <ul>{my_items}</ul>
        </section>
        {review_html}"""
        self._send_html(self._page("Студія дизайнера", content, viewer))



    def page_marketplace(self) -> None:
        cat = (self.query.get("cat", ["all"])[0] or "all").strip().lower()
        if cat not in dict(MARKET_CATEGORIES):
            cat = "all"
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            my_offers = []
            if viewer is not None and viewer["age_band"] == "18+":
                self._expire_offers(conn)
                my_offers = conn.execute(
                    "SELECT o.*, e.title, e.field, e.value, l.seller_id,"
                    " l.price_coins AS listing_price,"
                    " bu.username AS buyer_name,"
                    " su.username AS seller_name"
                    " FROM marketplace_offers o"
                    " JOIN marketplace_listings l ON l.id = o.listing_id"
                    " JOIN edition_items i ON i.id = l.item_id"
                    " JOIN limited_editions e ON e.id = i.edition_id"
                    " JOIN users bu ON bu.id = o.buyer_id"
                    " JOIN users su ON su.id = l.seller_id"
                    " WHERE (o.buyer_id = ? OR l.seller_id = ?)"
                    " AND o.status IN ('pending', 'countered')"
                    " ORDER BY o.id DESC LIMIT 30",
                    (viewer["id"], viewer["id"])).fetchall()
            editions = conn.execute(
                "SELECT e.*, u.username, u.business_name,"
                " u.business_verified,"
                " (SELECT COUNT(*) FROM drop_waitlist w"
                "  WHERE w.edition_id = e.id) AS waitlist_count,"
                " EXISTS(SELECT 1 FROM drop_waitlist w"
                "  WHERE w.edition_id = e.id AND w.user_id = ?) AS waitlisted,"
                " EXISTS(SELECT 1 FROM edition_watchlist w"
                "  WHERE w.edition_id = e.id AND w.user_id = ?) AS watched,"
                " (SELECT COUNT(*) FROM ownership_history h"
                "  JOIN edition_items i ON i.id = h.item_id"
                "  WHERE i.edition_id = e.id AND h.price_coins > 0)"
                "  AS deals,"
                " (SELECT h.price_coins FROM ownership_history h"
                "  JOIN edition_items i ON i.id = h.item_id"
                "  WHERE i.edition_id = e.id AND h.price_coins > 0"
                "  ORDER BY h.id DESC LIMIT 1) AS last_price"
                " FROM limited_editions e"
                " JOIN users u ON u.id = e.creator_id"
                f" WHERE {_ACTIVE_EDITION} ORDER BY e.id DESC LIMIT 50",
                (viewer["id"] if viewer else 0,
                 viewer["id"] if viewer else 0)).fetchall()
            listings = conn.execute(
                "SELECT l.*, e.title, e.field, e.value, i.serial, e.edition_size,"
                " u.username AS seller_name FROM marketplace_listings l"
                " JOIN edition_items i ON i.id = l.item_id"
                " JOIN limited_editions e ON e.id = i.edition_id"
                " JOIN users u ON u.id = l.seller_id"
                f" WHERE l.status = 'active' AND {_ACTIVE_EDITION} ORDER BY l.id DESC LIMIT 50"
            ).fetchall()
        def _in_cat(field: str, value: str) -> bool:
            if cat == "all":
                return True
            if cat == "exclusive":
                return ITEM_RARITY.get(field, {}).get(value) in (
                    "legendary", "mythic")
            return market_category(field) == cat
        editions = [e for e in editions if _in_cat(e["field"], e["value"])]
        listings = [l for l in listings if _in_cat(l["field"], "")]
        cat_icons = {"items": "shirt", "rooms": "home",
                     "pets": "paw", "cars": "car"}
        edition_cards = "".join(
            f'<div class="item-card market-card" data-piece="{esc(e["value"])}"><div class="item-stage market-stage stage-v{sum(e["title"].encode()) % 4}" aria-hidden="true">'
            f'{icon(cat_icons.get(market_category(e["field"]), "sparkles"), "icon item-icon")}'
            f'<span class="rarity-tag rarity-{ITEM_RARITY.get(e["field"], {}).get(e["value"], "common")}">{esc(RARITY_LABELS.get(ITEM_RARITY.get(e["field"], {}).get(e["value"], "common"), ""))}</span></div>'
            f'<strong>{esc(e["title"])}</strong>'
            f'<span class="muted market-meta">від @{esc(e["username"])}'
            f'{" ✓" if e["business_verified"] else ""}</span>'
            f'<span class="muted market-meta">Тираж {e["minted"]}/{e["edition_size"]}'
            f' · роялті {e["royalty_percent"]}%</span>'
            f'<span class="market-price">{icon("coin", "icon")} {e["price_coins"]} <span class="muted">{coins_usd(e["price_coins"])}</span></span>'
            + (f'<span class="muted market-meta">Угод: {e["deals"]} · остання ціна {e["last_price"]}</span>'
               if e["deals"] else '')
            + (f'<form class="market-buy" method="post" action="/marketplace/editions/'
               f'{e["id"]}/buy"><input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<input type="hidden" name="idem" '
               f'value="{secrets.token_urlsafe(12)}">'
               f'<button type="submit" class="btn btn-primary">'
               f'Купити</button></form>'
               if viewer is not None and e["minted"] < e["edition_size"]
               else '<span class="muted">Тираж вичерпано</span>'
               if e["minted"] >= e["edition_size"] else "")
            + (f'<form class="market-waitlist" method="post" '
               f'action="/marketplace/editions/{e["id"]}/waitlist">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary" '
               f'aria-pressed="{"true" if e["waitlisted"] else "false"}">'
               f'{"Ви у списку" if e["waitlisted"] else "Нагадати про дроп"}'
               f' · {e["waitlist_count"]}</button></form>'
               if viewer is not None else "")
            + (f'<form class="market-waitlist" method="post" '
               f'action="/marketplace/editions/{e["id"]}/watch">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary" '
               f'aria-pressed="{"true" if e["watched"] else "false"}">'
               f'{"Стежите за річчю" if e["watched"] else "Стежити за річчю"}'
               f'</button></form>'
               if viewer is not None else "")
            + "</div>" for e in editions)
        listing_cards = "".join(
            f'<div class="item-card market-card" data-piece="{esc(l["value"])}"><div class="item-stage market-stage stage-v{sum(l["title"].encode()) % 4}" aria-hidden="true">'
            f'{icon(cat_icons.get(market_category(l["field"]), "hanger"), "icon item-icon")}'
            f'<span class="rarity-tag rarity-{ITEM_RARITY.get(l["field"], {}).get(l["value"], "common")}">{esc(RARITY_LABELS.get(ITEM_RARITY.get(l["field"], {}).get(l["value"], "common"), ""))}</span></div>'
            f'<strong>{esc(l["title"])}</strong>'
            f'<span class="muted market-meta">#{l["serial"]}/'
            f'{l["edition_size"]} · @{esc(l["seller_name"])}</span>'
            f'<span class="market-price">{icon("coin", "icon")} {l["price_coins"]} <span class="muted">{coins_usd(l["price_coins"])}</span></span>'
            + (f'<form class="market-buy" method="post" action="/marketplace/listings/'
               f'{l["id"]}/buy"><input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-primary">Купити</button></form>'
               if viewer is not None else "")
            + (f'<form class="market-offer" method="post" '
               f'action="/marketplace/listings/{l["id"]}/offer">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<label class="visually-hidden" for="offer-{l["id"]}">'
               f'Ваша ціна, монет</label>'
               f'<input id="offer-{l["id"]}" type="number" '
               f'name="price_coins" min="{(l["price_coins"] + 1) // 2}" '
               f'max="{l["price_coins"] - 1}" required '
               f'placeholder="Ваша ціна">'
               f'<button type="submit" class="btn btn-secondary">'
               f'Запропонувати</button></form>'
               if viewer is not None and viewer["age_band"] == "18+"
               and l["seller_id"] != viewer["id"] else "")
            + (f'<form class="market-buy" method="post" '
               f'action="/marketplace/listings/{l["id"]}/cancel">'
               f'<input type="hidden" name="csrf_token" '
               f'value="{esc(viewer["csrf_token"])}">'
               f'<button type="submit" class="btn btn-secondary">'
               f'Скасувати продаж</button></form>'
               if viewer is not None
               and l["seller_id"] == viewer["id"] else "")
            + "</div>"
            for l in listings)
        empty_state = (
            '<section class="card empty empty-state">'
            f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
            '<p>Перші лімітовані речі ще в дорозі.</p>'
            '<p class="muted">Загляньте до магазину — там уже є образи.</p>'
            '<p><a class="btn btn-primary" href="/shop">До магазину</a></p>'
            '</section>')
        offers_section = ""
        if my_offers:
            rows = []
            for o in my_offers:
                csrf = esc(viewer["csrf_token"])
                mine = o["buyer_id"] == viewer["id"]
                who = (f'від @{esc(o["buyer_name"])}' if not mine
                       else f'продавцеві @{esc(o["seller_name"])}')
                price_line = f'{o["price_coins"]} монет'
                if o["status"] == "countered":
                    price_line += (f' · зустрічна {o["counter_price"]} монет')
                actions = ""
                seller_turn = not mine and o["status"] == "pending"
                buyer_turn = mine and o["status"] == "countered"
                if seller_turn and not _retired_scene(o):
                    actions = (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/accept"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-primary">'
                        f'Прийняти</button></form>'
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/counter"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<input type="number" name="price_coins" '
                        f'min="{o["price_coins"] + 1}" '
                        f'max="{o["listing_price"] - 1}" required '
                        f'placeholder="Зустрічна ціна" '
                        f'aria-label="Зустрічна ціна, монет">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Зустрічна</button></form>')
                elif buyer_turn and not _retired_scene(o):
                    actions = (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/accept"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-primary">'
                        f'Прийняти зустрічну</button></form>')
                # Keep decline and withdrawal available to recover escrow,
                # including offers made before a scene was retired.
                if seller_turn or buyer_turn:
                    actions += (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/decline"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Відхилити</button></form>')
                elif mine:
                    actions = (
                        f'<form method="post" action="/marketplace/offers/'
                        f'{o["id"]}/withdraw"><input type="hidden" '
                        f'name="csrf_token" value="{csrf}">'
                        f'<button type="submit" class="btn btn-secondary">'
                        f'Скасувати пропозицію</button></form>')
                rows.append(
                    f'<li class="offer-row"><div>'
                    f'<strong>{esc(o["title"])}</strong> '
                    f'<span class="muted">{who} · {price_line} · '
                    f'ціна лістингу {o["listing_price"]}</span></div>'
                    f'<div class="offer-actions">{actions}</div></li>')
            offers_section = (
                '<section class="card"><h2>Пропозиції ціни</h2>'
                '<p class="muted">Монети пропозиції заморожені в ескроу '
                'до рішення; відхилення, скасування або 72 години без '
                'відповіді повертають їх повністю.</p>'
                f'<ul class="offer-list">{"".join(rows)}</ul></section>')
        basic_cards = "".join(
            f'<div class="item-card basic3d-card">'
            f'<div class="item-stage basic3d-stage">'
            f'<canvas class="basic3d-canvas" width="480" height="480" '
            f'data-item-3d="{esc(json.dumps({"src": "/static/models/" + fname, "color": color, "rim": rim, "accent": BASIC_3D_FINISH[_key][0], "finish": BASIC_3D_FINISH[_key][1]}))}" '
            f'role="img" aria-label="{esc(self._p(label))} — 3D"></canvas>'
            f'<span class="rarity-tag rarity-common">'
            f'{self._p("3D-форма · базова · для всіх")}</span></div>'
            f'<strong>{esc(self._p(label))}</strong>'
            f'<span class="muted market-meta">'
            f'{self._p("Покрути пальцем · рідкісні версії — за активність")}'
            f'</span></div>'
            for _key, label, item_cat, fname, color, rim in BASIC_3D_ITEMS
            if cat in ("all", item_cat))
        basic_section = (
            f'<h2>{self._p("Базові 3D-речі")}</h2>'
            f'<div class="item-grid basic3d-grid">{basic_cards}</div>'
            if basic_cards else "")
        brand_cards = "".join(
            f'<div class="item-card basic3d-card">'
            f'<div class="item-stage basic3d-stage">'
            f'<canvas class="basic3d-canvas" width="480" height="480" '
            f'data-item-3d="{esc(json.dumps({"src": "/static/models/" + fname, "textured": True}))}" '
            f'role="img" aria-label="{esc(self._p(label))} — 3D"></canvas>'
            f'<span class="rarity-tag rarity-rare">'
            f'{self._p("3D-форма · марка Orysa · справжні текстури")}</span></div>'
            f'<strong>{esc(self._p(label))}</strong>'
            f'<span class="muted market-meta">'
            f'{self._p("Покрути пальцем · у гардеробі — 3D-вітрина")}'
            f'</span></div>'
            for _key, label, fname in BRAND_3D_ITEMS
            if cat in ("all", "items"))
        brand_section = (
            f'<h2>{self._p("3D-речі марки Orysa")}</h2>'
            f'<div class="item-grid basic3d-grid">{brand_cards}</div>'
            if brand_cards else "")
        content = f"""
        <div class="screen-head"><h1>{self._p('Маркетплейс')}</h1></div>
        <p class="muted screen-sub">{self._p('Лімітовані речі брендів із номером екземпляра. Тираж і роялті прозорі.')}
          <a href="/pricing">{self._p('Як це працює')}</a></p>
        <nav class="world-tabs market-tabs" aria-label="{self._p('Маркетплейс')}">
          {''.join(f'<a class="chip{" chip-active" if key == cat else ""}"{" aria-current='page'" if key == cat else ""} href="/marketplace?cat={key}">{self._p(label)}</a>' for key, label in MARKET_CATEGORIES)}
        </nav>
        {basic_section}
        {brand_section}
        {f'<h2>{self._p("Лімітовані видання")}</h2>'
          f'<div class="item-grid">{edition_cards}</div>'
         if edition_cards else empty_state}
        {f'<h2>{self._p("Перепродаж")}</h2>'
          f'<div class="item-grid">{listing_cards}</div>'
         if listing_cards else ''}
        {offers_section}
        <details class="card rules-card">
          <summary>{self._p('Комісії та правила')}</summary>
          <p class="muted">Тестовий режим: лише зароблені монети.
             Комісії: первинні дропи брендів 15%, UGC 20%; перепродаж —
             5% Orysa + роялті творцю за умовами видання. Ліміт на руки й
             період охолодження перепродажу захищають від спекуляцій;
             аукціонів, таймерів тиску й графіків зростання ціни немає.</p>
        </details>"""
        self._send_html(self._page("Маркетплейс", content, viewer))

    def page_pricing(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            plus_active = False
            balance = 0
            if viewer is not None:
                plus_active = conn.execute(
                    "SELECT 1 FROM subscriptions WHERE user_id = ?"
                    " AND status = 'active' AND renews_at > ?",
                    (viewer["id"], now_iso())).fetchone() is not None
                balance = coin_balance(conn, viewer["id"])
            variant = experiment_assign(conn, viewer, "pricing_layout") or "a"
        ladder_rows = "".join(
            f"<tr><td>{esc(r['country'])}</td>"
            f"<td>${r['plus_month']:.2f}</td>"
            f"<td>${r['plus_year']:.2f}</td>"
            f"<td>${r['season_pass']:.2f}</td></tr>"
            for r in pricing.ladder())
        plus_action = ""
        if viewer is not None and not plus_active:
            plus_action = f"""
            <form method="post" action="/plus/subscribe">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-primary">
                Спробувати Orysa+ за {PLUS_PRICE_COINS} монет (тест)</button>
            </form>"""
        elif viewer is not None:
            plus_action = f"""
            <p>{icon('sparkles')} Orysa+ активна.</p>
            <form method="post" action="/plus/cancel">
              <input type="hidden" name="csrf_token"
                     value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">
                Скасувати в один дотик</button>
            </form>"""
        content = f"""
        <h1>{self._p('Як Orysa заробляє')}</h1>
        <section class="card">
          <p>{self._p('Чесно й прозоро: платять за красу, зручність і підтримку авторів — без платного гемблінгу, продажу випадковості та pay-to-win. Гроші не дають бусту у стрічці.')}</p>
          <p class="muted">Зараз тестовий режим: усе за зароблені монети
             (ваш баланс: {icon("coin", "icon coin-inline")} {balance}). Реальні платежі з'являться лише
             після юридичної особи, податків і окремого рішення.</p>
        </section>
        <section class="card">
          <h2>{icon('sparkles')} Orysa+ — ${PRICE_REFERENCE_USD["orysa_plus_month"]}/міс
             або ${pricing.BASE_PRICES_USD["orysa_plus_year"]}/рік</h2>
          <ul>
            <li>{self._p('Ексклюзивні сцени, пози й анімації аватара')}</li>
            <li>{self._p('Бейдж підписника, розширена аналітика автора')}</li>
            <li>{self._p('Ранній доступ до колекцій (без ексклюзиву назавжди)')}</li>
            <li>{self._p('Скасування в один дотик, нагадування перед списанням')}</li>
          </ul>
          {plus_action}
        </section>
        <section class="card">
          <h2>{icon('target')} Сезонний пропуск — ${PRICE_REFERENCE_USD["season_pass"]}</h2>
          <p>{self._p('Платна доріжка косметики за прогрес місій. Увесь вміст видно наперед, прогрес не згорає після сезону — можна доробити пізніше. Жодних випадкових нагород.')}</p>
        </section>
        <section class="card">
          <h2>{icon('gift')} {self._p('Подарунки авторам — 70% автору')}</h2>
          <p>{self._p('Автор отримує 70% вартості подарунка, платформа — 30%. Курс монет відкритий, облік — у аналітиці автора. Виведення коштів — лише після KYC і податкової інфраструктури.')}</p>
        </section>
        <section class="card">
          <h2>{icon('building')} {self._p('Бізнес-сторінки')}</h2>
          <p>Офіційні сторінки брендів і колекції образів із чесним
             маркуванням. Реклама — лише контекстна й за окремим
             публічним рішенням, без поведінкового таргетингу.</p>
          <p class="muted">Варіант сторінки: {variant}</p>
        </section>
        <section class="card">
          <h2>{icon('building')} Тарифи бізнес-сторінок</h2>
          <ul>{''.join(
              f"<li><strong>{esc(plan['name'])}</strong> — "
              f"${plan['price_usd_month']}/міс: "
              f"{esc(', '.join(plan['features']))}</li>"
              for plan in pricing.BUSINESS_PLANS.values())}</ul>
          <h2>{icon('bolt')} Тарифи API</h2>
          <ul>{''.join(
              f"<li><strong>{esc(plan['name'])}</strong> — "
              + (f"${plan['price_usd_month']}/міс" if plan['price_usd_month'] is not None else "за обсягом")
              + (f", {plan['requests_month']} запитів/міс" if plan['requests_month'] else ", без ліміту за договором")
              + f", вебхуки: {'так' if plan['webhooks'] else 'ні'}</li>"
              for plan in pricing.API_PLANS.values())}</ul>
          <p class="muted">Канали спільнот і квитки подій: власник або
          організатор отримує 90%, платформа — 10%. Сума власника видна
          до оплати.</p>
        </section>
        <section class="card">
          <h2>{self._p('Ціни за країнами')}</h2>
          <p>{self._p('Ціна залежить лише від країни, однакова для всіх у ній і вже включає податки. Жодних персональних цін за поведінкою, таймерів і фейкових знижок.')}</p>
          <table><thead><tr><th>Країна</th><th>Orysa+/міс</th>
          <th>Orysa+/рік</th><th>Сезонний пропуск</th></tr></thead>
          <tbody>{ladder_rows}</tbody></table>
          <p class="muted">Референс у USD-еквіваленті; у застосунку й на
             вебі ціна в межах країни однакова.</p>
        </section>"""
        self._send_html(self._page("Ціни й монетизація", content, viewer))

    def page_referrals(self) -> None:
        """Запрошення друзів (dir-growth P0-2): особисте посилання,
        фіксований косметичний набір обом сторонам, без випадковості,
        монет і розсилок контактам. Лише для дорослих."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if viewer["age_band"] != "18+":
                return self._send_html(self._page(
                    self._p("Запрошення"), f"""
        <section class="card">
          <h1>{self._p('Запроси друга')}</h1>
          <p>{self._p('Запрошення з подарунками доступні лише дорослим '
                      'користувачам.')}</p>
        </section>""", viewer))
            code = referral_code_for(conn, viewer["id"])
            invited, rewarded = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(rewarded), 0) FROM referrals"
                " WHERE referrer_id = ?", (viewer["id"],)).fetchone()
        link = f"/register?ref={code}"
        content = f"""
        <section class="card">
          <h1>{self._p('Запроси друга')}</h1>
          <p>{self._p('Поділися своїм посиланням. Коли друг зареєструється '
                      'за ним, ви обоє отримаєте однаковий фіксований набір: '
                      'окуляри й сцену «Захід». Без випадковості, без монет, '
                      'без таймерів.')}</p>
          <p><code>{esc(link)}</code></p>
          <p class="muted">{self._p('Запрошено друзів')}: {invited} ·
          {self._p('Наборів видано')}: {rewarded} / {REFERRAL_REWARD_CAP}</p>
        </section>"""
        self._send_html(self._page(self._p("Запрошення"), content, viewer))







    def page_trust(self) -> None:
        """Центр довіри (№67): публічні агрегати, алгоритми, ціни, діти.

        Малі числа (<10) не розкриваємо по категоріях, щоб не вказати
        на осіб; методика підрахунку — на цій самій сторінці.
        """
        since = (datetime.now(timezone.utc)
                 - timedelta(days=90)).isoformat(timespec="seconds")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            reports_total = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE created_at >= ?",
                (since,)).fetchone()[0]
            reports_resolved = conn.execute(
                "SELECT COUNT(*) FROM reports WHERE created_at >= ?"
                " AND status = 'resolved'", (since,)).fetchone()[0]
            by_category = conn.execute(
                "SELECT category, COUNT(*) AS c FROM reports"
                " WHERE created_at >= ? GROUP BY category ORDER BY c DESC",
                (since,)).fetchall()
            appeals_total = conn.execute(
                "SELECT COUNT(*) FROM appeals WHERE created_at >= ?",
                (since,)).fetchone()[0]
            appeals_overturned = conn.execute(
                "SELECT COUNT(*) FROM appeals WHERE created_at >= ?"
                " AND status = 'overturned'", (since,)).fetchone()[0]
            ai_posts = conn.execute(
                "SELECT COUNT(*) FROM posts WHERE ai_generated = 1"
                " AND created_at >= ?", (since,)).fetchone()[0]
            # Медіанний час рішення за скаргами (dir-moderation P0-2):
            # навантаження й швидкість модерації — публічний агрегат.
            decision_hours = sorted(
                r[0] for r in conn.execute(
                    "SELECT (julianday(resolved_at)"
                    " - julianday(created_at)) * 24 FROM reports"
                    " WHERE created_at >= ? AND status = 'resolved'"
                    " AND resolved_at IS NOT NULL", (since,)).fetchall()
                if r[0] is not None and r[0] >= 0)
        def shown(n: int) -> str:
            return str(n) if n >= 10 else "менше 10"
        if len(decision_hours) >= 10:
            mid = len(decision_hours) // 2
            median_h = (decision_hours[mid] if len(decision_hours) % 2
                        else (decision_hours[mid - 1]
                              + decision_hours[mid]) / 2)
            median_min = round(median_h * 60)
            if median_min < 120:
                decision_text = f"{max(1, median_min)} хв"
            elif median_h < 48:
                decision_text = f"{median_h:.1f} год"
            else:
                decision_text = f"{median_h / 24:.1f} доби"
        else:
            # Той самий поріг приватності, що й для лічильників.
            decision_text = "ще недостатньо даних"
        category_rows = "".join(
            f"<li>{esc(REPORT_CATEGORIES.get(r['category'], (r['category'], 0))[0])}: "
            f"{shown(r['c'])}</li>" for r in by_category)
        content = f"""
        <h1>{icon('shield')} Центр довіри Orysa</h1>
        <section class="card"><h2>Правила</h2>
          <p>Коротко й людською мовою: повага, безпека дітей, приватність,
          чесність, жодного платного гемблінгу. Повний текст —
          <a href="/rules">правила спільноти</a>. Рішення модерації можна
          оскаржити; апеляцію розглядає інша людина.</p></section>
        <section class="card"><h2>Модерація у цифрах (90 днів)</h2>
          <ul>
            <li>Скарг подано: {shown(reports_total)}</li>
            <li>Скарг розглянуто: {shown(reports_resolved)}</li>
            <li>Медіанний час рішення за скаргою: {decision_text}</li>
            <li>Апеляцій: {shown(appeals_total)}, з них задоволено:
                {shown(appeals_overturned)}</li>
            <li>Дописів із позначкою ШІ: {shown(ai_posts)}</li>
          </ul>
          <p>За категоріями:</p><ul>{category_rows or '<li>Скарг ще не було.</li>'}</ul>
          <p class="muted">Методика: фактичні числа з бази за 90 днів;
          значення менше 10 показуємо як «менше 10», щоб не розкрити осіб.
          Ціль для P0 (безпека дітей, загрози) — рішення ≤1 години.</p>
        </section>
        <section class="card"><h2>Як працює стрічка</h2>
          <p>На кожному дописі є «Чому я це бачу?». Враховуємо підписки,
          теми, мову, якість за діями людей і різноманітність. Ніколи не
          враховуємо приватні повідомлення, вразливості чи емоційний стан;
          неповнолітніх не профайлимо. Ціль — задоволення й осмислені дії,
          не час у застосунку. Керування: «показувати менше такого»,
          скидання інтересів і вимкнення персоналізації в налаштуваннях.</p>
          <p>Тренди рахуються за унікальними людьми й осмисленими діями.
          Ящики нагород — лише за активність, вміст і ймовірності
          60/30/10 видно до відкриття.</p></section>
        <section class="card"><h2>Ціни й комісії</h2>
          <p>Повна правда — на <a href="/pricing">сторінці цін</a>: ціни з
          податками, регіональна драбина опублікована, автор отримує 70%
          подарунка, комісії маркетплейсу 15% брендові дропи / 20% UGC /
          5% + роялті перепродаж. Жодних фейкових знижок, таймерів тиску й
          оманливого дефіциту; тираж лімітованої речі публічний і незмінний.</p>
        </section>
        <section class="card"><h2>Мої дані</h2>
          <p>Збираємо лише потрібне для роботи мережі, без трекерів третіх
          сторін. Експорт усіх своїх даних і видалення акаунта — у
          <a href="/settings">налаштуваннях</a>. Фото→3D обробляється на
          пристрої: фото й лендмарки не йдуть на сервер.</p></section>
        <section class="card"><h2>Безпека дітей</h2>
          <p>Мінімальний вік 13 років (16, де вимагає закон). Неповнолітнім:
          приватні дефолти, повідомлення лише від взаємних підписників,
          жодних фінансових механік (економіка — 18+), жодного
          профайлювання. Загрозу дитині повідомляйте скаргою категорії
          безпеки — це P0, відповідь ≤1 години.</p></section>"""
        self._send_html(self._page("Центр довіри", content, viewer))

    def page_rules(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        content = f"""
        <h1>{self._p('Правила спільноти Orysa')}</h1>
        <section class="card">
          <p>{self._p('Orysa — простір для творчості, образів і спілкування. Щоб усім було безпечно:')}</p>
          <ol>
            <li><strong>Повага.</strong> Без цькування, мови ворожнечі,
                погроз і переслідування.</li>
            <li><strong>Безпека дітей.</strong> Мінімальний вік — 13 років.
                Будь-яка сексуалізація неповнолітніх і грумінг — негайний
                остаточний бан і передача матеріалів правоохоронцям.</li>
            <li><strong>Приватність.</strong> Не публікуйте чужі адреси,
                телефони, локацію та інтимні матеріали без згоди.</li>
            <li><strong>Чесність.</strong> Без шахрайства, спаму, накрутки,
                імперсонації та чужих творів без прав.</li>
            <li><strong>Контент.</strong> Без насильницького, сексуального
                публічного та небезпечного контенту; самопошкодження не
                романтизуємо — натомість підтримуємо й даємо ресурси
                допомоги.</li>
            <li><strong>Економіка.</strong> Скіни, монети й подарунки —
                лише косметика за зароблену активність. Жодного платного
                гемблінгу й обіцянок доходу.</li>
          </ol>
          <p>{self._p('Порушення розглядаються пропорційно: попередження → обмеження → тимчасовий бан → остаточний бан. Кожне рішення можна оскаржити через апеляцію в налаштуваннях.')}</p>
        </section>"""
        self._send_html(self._page("Правила спільноти", content, viewer))


    def page_help_article(self, slug: str) -> None:
        article = help_articles.ARTICLES.get(slug)
        if article is None:
            return self._error("Статтю не знайдено.", HTTPStatus.NOT_FOUND)
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        title, text = article
        sources = (
            '<p><a href="/static/portrait-AvatarSDK-LICENSE.txt">Avatar SDK · BSD 3-Clause</a></p>'
            '<p><a href="/static/portrait-Eva-LICENSE.txt">MetaPerson Three.js · BSD 3-Clause</a></p>'
            '<p><a href="/static/portrait-Quest-LICENSE.txt">MetaPerson Quest / ARPI · BSD 3-Clause</a></p>'
            '<p><a href="/static/scans-LICENSE.txt">HSRD-100 · Digital Reality Lab · CC BY 4.0</a></p>'
            if slug == "3d-studio" else ""
        )
        content = f"""
        <p><a href="/help">{self._p('← Довідка')}</a></p>
        <h1>{esc(title)}</h1>
        <section class="card"><p>{esc(text)}</p>{sources}</section>
        {self._help_contact_form(viewer)}"""
        self._send_html(self._page(title, content, viewer))

    def page_sounds(self) -> None:
        """Simple sounds library for video posts."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            sounds = conn.execute(
                "SELECT id, name, uses FROM edit_templates WHERE is_public = 1 "
                "ORDER BY uses DESC LIMIT 20").fetchall()
        lang = self._language(viewer)
        uk = lang == "uk"
        title = "Звуки" if uk else "Sounds"
        items = "".join(
            f'<li class="card"><strong>{esc(s["name"])}</strong> · {s["uses"]} використань</li>'
            for s in sounds) or "<p>Поки що немає публічних звуків.</p>"
        content = f"""
        <h1>{title}</h1>
        <p class="muted">Бібліотека звуків і шаблонів монтажу. Виберіть звук у студії або завантажте власний.</p>
        <ul>{items}</ul>
        <p><a class="btn btn-primary" href="/video-editor">Відкрити відеостудію</a></p>
        """
        self._send_html(self._page(title, content, viewer))


    def page_series(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            rows = conn.execute(
                "SELECT id, name FROM collections WHERE user_id = ? ORDER BY id DESC LIMIT 20",
                (viewer["id"],)).fetchall()
        items = "".join(f'<li class="card">{esc(r["name"])}</li>' for r in rows) or "<p>Немає серій.</p>"
        content = f"<h1>Серії</h1><p class='muted'>Плейлисти відео.</p><ul>{items}</ul><p><a class='btn btn-primary' href='/studio'>Студія</a></p>"
        self._send_html(self._page("Серії", content, viewer))


    def page_highlights(self) -> None:
        """Story Highlights — pinned stories on profile."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            # Reuse stories table; highlights are stories with a flag or separate query
            stories = conn.execute(
                "SELECT id, body, image_name, media_kind, created_at FROM stories "
                "WHERE user_id = ? ORDER BY id DESC LIMIT 30",
                (viewer["id"],)).fetchall()
        items = "".join(
            f'<li class="card"><strong>#{s["id"]}</strong> {esc(s["body"][:60])}</li>'
            for s in stories) or "<p>Немає історій для хайлайтів.</p>"
        content = f"""
        <h1>Хайлайти</h1>
        <p class="muted">Закріпіть історії на профілі.</p>
        <ul>{items}</ul>
        <p><a class="btn btn-primary" href="/me">Профіль</a></p>
        """
        self._send_html(self._page("Хайлайти", content, viewer))


    def page_video_editor(self) -> None:
        """In-browser video editor (OpenCut) styled to Orysa."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
        lang = self._language(viewer)
        uk = lang == "uk"
        title = "Відеостудія" if uk else "Video Studio"
        back = "Стрічка" if uk else "Feed"
        note = ("Редагування повністю у вашому браузері. Відео не завантажується, поки ви самі не опублікуєте."
                if uk else "Editing happens entirely in your browser. Video is not uploaded until you publish.")
        open_btn = "Відкрити редактор" if uk else "Open editor"
        html = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Orysa</title>
<link rel="stylesheet" href="/static/styles.css">
<style>
  body {{ margin:0; background:var(--bg); color:var(--text); }}
  .ve-toolbar {{
    position:sticky; top:0; z-index:30;
    display:flex; align-items:center; gap:0.8rem;
    padding:0.7rem 1.2rem;
    background:color-mix(in srgb, var(--bg) 80%, transparent);
    backdrop-filter:blur(16px) saturate(1.4);
    border-bottom:1px solid var(--border);
  }}
  .ve-toolbar h1 {{ margin:0; font-size:1.1rem; font-weight:700; }}
  .ve-toolbar a, .ve-toolbar button {{
    background:var(--accent); color:#fff; border:none;
    padding:0.45rem 0.9rem; border-radius:var(--r-s);
    text-decoration:none; font-size:0.9rem; cursor:pointer;
  }}
  .ve-toolbar a:hover, .ve-toolbar button:hover {{ filter:brightness(1.1); }}
  .ve-note {{
    padding:0.5rem 1.2rem; font-size:0.85rem; color:var(--muted);
    background:var(--surface); border-bottom:1px solid var(--border);
  }}
  iframe {{ width:100%; height:calc(100vh - 96px); border:none; background:var(--surface); }}
</style>
</head>
<body>
<div class="ve-toolbar">
  <a href="/">← {back}</a>
  <h1>{title}</h1>
  <button type="button" onclick="document.getElementById('editor').src='https://opencut.app'">{open_btn}</button>
</div>
<div class="ve-note">{note}</div>
<iframe id="editor" src="https://opencut.app" allow="clipboard-write; camera; microphone"></iframe>
</body>
</html>"""
        self._send_html(html)

