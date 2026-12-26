"""Feed, posts, watch, trending methods."""

class FeedMixin:
    """Main feed, watch, posts, likes, comments."""




    def page_post_comments(self, post_id: int):
        raise NotImplementedError("moved from SocialHandler")

    def page_feed(self) -> None:
        feed_mode = self.query.get("feed", ["all"])[0]
        if feed_mode not in ("all", "following", "foryou", "news"):
            feed_mode = "all"
        page = self._page_number()
        per_page = 20
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            # No feed queries, media or navigation until a guest chooses to explore.
            if (viewer is None and self.query.get("world") != ["sofia"]
                    and not {"before", "page", "feed"} & self.query.keys()):
                return self._send_html(self._page(APP_NAME, "", body_class="arrival-page"))
            if feed_mode == "news":
                # This view has its own cache. Do not query posts, stories or recommendations.
                lang = self._language(viewer)
                title = "Новини" if lang == "uk" else "News"
                loading = "Завантажуємо новини…" if lang == "uk" else "Loading news…"
                self._news_embeds = True
                initial = json.dumps(discovery.edition(), ensure_ascii=False, separators=(",", ":"))
                content = (self._feed_tabs(feed_mode, lang, guest=viewer is None)
                           + f'<section id="news-feed" aria-labelledby="news-heading" data-edition="{esc(initial)}">'
                           + f'<h1 id="news-heading" class="visually-hidden">{title}</h1>'
                           + f'<nav class="news-modes" aria-label="{title}">'
                           + f'<button type="button" data-topic="all" aria-pressed="true">{"Усі новини" if lang == "uk" else "All news"}</button>'
                           + f'<button type="button" data-topic="full" aria-pressed="false">{"Повністю" if lang == "uk" else "Full stories"}</button>'
                           + f'<button type="button" data-topic="video" aria-pressed="false">{"Відео" if lang == "uk" else "Videos"}</button>'
                           + f'<a href="/live">{"Ефіри" if lang == "uk" else "Live"}</a></nav>'
                           + '<div class="news-notice"><button class="news-update" type="button" hidden></button></div>'
                           + '<div class="news-list"></div>'
                           + f'<p class="news-state" role="status">{loading}</p></section>')
                return self._send_html(self._page(title, content, viewer, body_class="news-page"))
            if feed_mode == "following" and viewer is None:
                return self._redirect("/login")
            mode = {"all": "latest", "following": "following",
                    "foryou": "foryou"}[feed_mode]
            before_raw = self.query.get("before", [""])[0]
            before_id = int(before_raw) if before_raw.isdigit() else None
            opened_at = now_iso()
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=per_page + 1,
                offset=0 if before_id else (page - 1) * per_page,
                mode=mode, before_id=before_id, lookahead=True)
            _vid = viewer["id"] if viewer else 0
            story_authors = conn.execute(
                """
                SELECT u.username, u.display_name, u.avatar_config,
                       COUNT(s.id) AS story_count
                FROM stories s JOIN users u ON u.id = s.user_id
                WHERE s.expires_at > ?
                  AND (s.user_id = ?
                       OR (s.audience = 'public' AND u.is_private = 0
                           AND u.age_band = '18+')
                       OR (s.audience = 'public' AND ? != 0
                           AND (u.age_band = '18+') = (
                             SELECT age_band = '18+' FROM users
                             WHERE id = ?)
                           AND u.age_band != '18+')
                       OR (EXISTS(SELECT 1 FROM close_friends cf
                                 WHERE cf.owner_id = s.user_id
                                   AND cf.friend_id = ?)
                           AND ? != 0
                           AND (u.age_band = '18+') = (
                             SELECT age_band = '18+' FROM users
                             WHERE id = ?)))
                  AND NOT EXISTS(SELECT 1 FROM blocks b
                                 WHERE (b.blocker_id = ? AND b.blocked_id = u.id)
                                    OR (b.blocker_id = u.id AND b.blocked_id = ?))
                GROUP BY u.id ORDER BY MAX(s.created_at) DESC LIMIT 30
                """, (now_iso(), _vid, _vid, _vid, _vid, _vid, _vid,
                      _vid, _vid)).fetchall()
            hero_people = []
            if page == 1:
                vis_sql, vis_params = self._people_visibility(viewer)
                hero_people = conn.execute(
                    f"""
                    SELECT u.id, u.username, u.display_name, u.bio,
                           u.avatar_config, u.is_ai,
                           u.follower_count AS follower_count,
                           EXISTS(SELECT 1 FROM follows f
                                  WHERE f.follower_id = ?
                                    AND f.following_id = u.id)
                               AS is_following
                    FROM users u
                    WHERE u.id <> ?
                      AND {vis_sql}
                    ORDER BY follower_count DESC, u.id DESC
                    LIMIT 8
                    """, (_vid, _vid, *vis_params)).fetchall()
            self._picture_urls(conn, _vid, [r["username"] for r in story_authors + hero_people])
            portraits = self._public_portraits(conn, hero_people)
            rails = self._home_rails(conn, viewer) if page == 1 else ""
        has_next = len(posts) > per_page
        posts = posts[:per_page]
        lang = self._language(viewer)
        t = lambda key: self._t(key, lang)  # noqa: E731
        if viewer is not None:
            composer = self._post_composer(viewer, lang)
            heading = f'<h1 class="visually-hidden">{t("feed")}</h1>'
        else:
            composer = f'<h1 class="visually-hidden guest-feed-title">{t("feed")}</h1>'
            heading = f"<h2>{t('latest_posts')}</h2>" if posts else ""
        cards = [self._post_card(p, comments[p["id"]], viewer) for p in posts]
        if not cards:
            cards = ['<section class="card empty empty-state">'
                     f'<span class="empty-ring" aria-hidden="true">{icon("ring", "icon empty-icon")}</span>'
                     f'<p class="empty-title">{t("feed_empty")}</p>'
                     f'<p class="muted">{self._p("Ідея дня")}: '
                     f'{self._day1_hint(lang)}</p>'
                     '<p><a class="btn btn-primary" href="/people">'
                     'Знайти людей</a></p></section>']
        tabs = self._feed_tabs(feed_mode, lang) if viewer is not None else ""
        if viewer and page == 1 and not before_id and mode in ("latest", "following"):
            first = posts[0] if posts else {"created_at": opened_at, "id": 0}
            tabs += (f'<div class="feed-arrivals" data-stream="{mode}" '
                     f'data-since="{esc(first["created_at"])}" data-last="{first["id"]}"></div>')
        pager = '<nav class="pager" aria-label="Сторінки стрічки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/?feed={feed_mode}&page={page - 1}">{t("newer")}</a>'
        if has_next:
            pager += (f'<a class="btn btn-secondary" data-infinite-next '
                      f'href="/?feed={feed_mode}&page={page + 1}">{t("older")}</a>')
        pager += "</nav>"
        story_items = "".join(
            f'<a class="story-ring" href="/stories/{quote(a["username"])}">'
            f'{self._mini_avatar(a)}<span>{esc(a["display_name"])}</span></a>'
            for a in story_authors)
        stories_row = ""
        if viewer is not None:
            stories_row = f"""
        <section class="card stories-row" aria-label="{t("stories")}">
          <div class="stories-list">
            <form method="post" action="/stories" enctype="multipart/form-data"
                  class="story-add">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <label class="story-ring story-add-label">
                <span class="story-face">{self._mini_avatar(viewer)}
                  <span class="story-plus" aria-hidden="true">{icon("plus")}</span></span>
                <span>{t("your_story")}</span>
                <input type="file" name="image" required
                       accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm"
                       data-autosubmit-form>
              </label>
            </form>
            {story_items}
          </div>
        </section>"""
        elif story_items:
            stories_row = (f'<section class="card stories-row" aria-label="{t("stories")}">'
                           f'<div class="stories-list">{story_items}</div></section>')
        hero_people_html = ""
        if hero_people:
            hp_cards = ""
            for p in hero_people:
                bio_html = (f'<span class="person-bio">{esc(p["bio"])}</span>'
                            if p["bio"] else "")
                hp_cards += (
                    f'<article class="hero-person">'
                    f'<a class="hero-person-photo hue-{sum(p["username"].encode()) % 6}"'
                    f' href="/profile/{quote(p["username"])}"'
                    f' aria-label="{esc(p["display_name"])}">'
                    f'<canvas width="432" height="540" {self._picture_attrs(p["username"])}'
                    f' data-studio-preview="{portraits.get(p["username"], 0)}"'
                    f' data-initials="{esc(initials(p["display_name"], p["username"]))}"'
                    f' aria-hidden="true"></canvas>'
                    f'<span class="person-overlay">'
                    f'<span class="author-name">{esc(p["display_name"])}</span>'
                    f'{self._ai_badge(p)}'
                    f'<span class="person-sub">@{esc(p["username"])} · '
                    f'{p["follower_count"]} '
                    f'{esc(i18n.plural_word(lang, p["follower_count"], "followers"))}</span>'
                    f'{bio_html}</span></a>'
                    f'{self._follow_button(viewer, p, bool(p["is_following"]))}'
                    f'</article>')
            hero_people_html = (
                f'<section class="hero-people" aria-label="{self._p("Люди")}">'
                f'<div class="hero-people-head"><h2>{self._p("Люди")}</h2>'
                f'<a href="/people">{self._p("Усі")}</a></div>'
                f'<div class="hero-people-rail">{hp_cards}</div></section>')
        if viewer:
            body = heading + hero_people_html + tabs + stories_row + rails + composer
        else:
            # Після першого допису — люди й добірки. Без дописів починаємо з людей.
            body = composer + stories_row + heading
            cards.insert(1 if posts else 0, hero_people_html + rails)
        self._send_html(self._page(i18n.translate("feed", lang),
                                   body + "".join(cards) + pager, viewer))

    def page_watch(self) -> None:
        """Вертикальна стрічка відео з гортанням по одному ролику."""
        clip_ids = parse_qs(urlparse(self.path).query, keep_blank_values=True).get("clip")
        if clip_ids is not None and self.query.get("play") != ["1"]:
            return self.page_watch_link(clip_ids)
        mode = self.query.get("mode", ["foryou"])[0]
        if mode not in ("foryou", "following", "latest", "channels"):
            mode = "foryou"
        mood = self.query.get("mood", [""])[0]
        if mode not in ("foryou", "channels") or mood not in reco.MOODS:
            mood = ""
        suffix = f"&amp;mood={mood}" if mood else ""
        page = self._page_number()
        per_page = 10
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            posts, learn = [], False
            if clip_ids is not None:
                # Re-evaluate public visibility on playback as well as on the
                # cover. Never substitute a recommended post when access changes.
                if not conn.in_transaction:
                    conn.execute("BEGIN")
                number = clip_ids[0] if len(clip_ids) == 1 else ""
                if not self._public_clip_author(conn, "post:" + number, viewer):
                    return self._error("Відео недоступне.", HTTPStatus.NOT_FOUND)
                posts, _ = self._posts_by_ids(conn, viewer["id"] if viewer else None, [int(number)])
                mode, page, mood = "latest", 1, ""
            elif mode == "following" and viewer is None:
                return self._redirect("/login")
            elif mode != "channels":
                posts, _ = self._fetch_posts(
                    conn, viewer["id"] if viewer else None,
                    limit=per_page + 1, offset=(page - 1) * per_page, mode=mode,
                    video_only=True, lookahead=True, mood=mood)
                learn = viewer is not None and self._personalizes(conn, viewer["id"])
            # Gate the avatar and gift action separately for shared group posts.
            authors = sorted({row["author_id"] for row in posts[:per_page]})
            visible_profiles = set()
            if authors:
                marks = ",".join("?" for _ in authors)
                profiles = conn.execute(
                    f"SELECT id, is_private, age_band FROM users WHERE id IN ({marks})",
                    authors).fetchall()
                visible_profiles = {row["id"] for row in profiles
                         if self._profile_full_visible(conn, viewer, row)}
        has_next = len(posts) > per_page
        posts = posts[:per_page]
        if mood and not viewer:
            # Guests have no impression history. Keep pagination boundaries.
            posts.sort(key=lambda p: not reco.mood_match(mood, p["body"] or p["orig_body"]))

        def tab(value: str, label: str) -> str:
            cls = "chip selected" if mode == value else "chip"
            current = ' aria-current="page"' if mode == value else ""
            query = suffix if value in ("foryou", "channels") else ""
            return f'<a class="{cls}" href="/watch?mode={value}{query}"{current}>{label}</a>'

        lang = self._language(viewer)
        t = lambda key: self._t(key, lang)  # noqa: E731
        uk = lang == "uk"
        tabs = ('<nav class="feed-tabs watch-tabs" aria-label="'
                + ("Стрічка" if uk else "Feed mode") + '">'
                + f'<a class="watch-exit" href="/?feed=all" aria-label="{"Стрічка" if uk else "Feed"}">'
                + '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                  'stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="m15 5-7 7 7 7"/></svg></a>'
                + tab("foryou", t("for_you"))
                + (tab("following", "Підписки" if uk else t("following_tab")) if viewer else "")
                + tab("latest", "Нові" if uk else t("latest"))
                + tab("channels", "Канали" if uk else "Channels")
                + f'<a class="watch-live" href="/live" aria-label="{"Ефіри" if uk else "Live"}">'
                + '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" '
                  'stroke-width="1.8"><circle cx="12" cy="12" r="2" fill="currentColor"/>'
                  '<path d="M7.8 7.8a6 6 0 0 0 0 8.4m8.4 0a6 6 0 0 0 0-8.4M5 5a10 10 0 0 0 0 14m14 0a10 10 0 0 0 0-14"/></svg>'
                + f'<span>{"Ефіри" if uk else "Live"}</span></a></nav>')
        if mode == "channels":
            self._channel_thumbs = True
            title = "Відеоканали" if uk else "Video channels"
            content = tabs + f"""
              <section class="channels" data-channel-list>
                <h1 class="visually-hidden">{title}</h1>
                <div class="channel-topics" role="group" aria-label="{"Теми" if uk else "Topics"}"></div>
                <div class="channel-cards"></div>
                <div class="channel-status" role="status">{"Завантажуємо відео…" if uk else "Loading videos…"}</div>
                <button class="channel-retry" type="button" hidden>{"Спробувати ще" if uk else "Try again"}</button>
                <noscript><a href="/?feed=news">{"Новини" if uk else "News"}</a></noscript>
              </section>"""
            return self._send_html(self._page(title, content, viewer, body_class="watch-page"))
        slides = []
        for post in posts:
            hue = avatar_hue(post["username"])
            liked = bool(post["liked_by_me"])
            if viewer is not None:
                like_button = (
                    f'<button type="button" class="rail-btn{" liked" if liked else ""}" '
                    f'data-like="{post["id"]}" aria-pressed="{"true" if liked else "false"}" '
                    f'aria-label="{t("like")}"><span data-like-icon>{icon("heart")}</span>'
                    f'<span data-like-count>{post["like_count"]}</span></button>')
            else:
                like_button = (f'<a class="rail-btn" href="/login" aria-label="{t("like")}">'
                               f'<span>{icon("heart")}</span><span>{post["like_count"]}</span></a>')
            profile = "/profile/" + quote(post["username"])
            permalink = f'/posts/{post["id"]}/comments'
            share_url = f'/watch?clip={post["id"]}' if clip_ids is not None else permalink
            name = esc(post["display_name"] or post["username"])
            gift, portrait = "", ""
            media = self._group_media_login(post, viewer) or self._post_image(post, autoplay=True)
            caption = post["body"]
            source = ""
            # _fetch_posts already redacts inaccessible originals. Never look
            # up or link an original by ID unless its visible row survived.
            if post["repost_of_id"] and post["orig_username"]:
                source = (f'<a class="watch-source" href="/posts/{post["repost_of_id"]}/comments">'
                          f'{icon("repost")} @{esc(post["orig_username"])}</a>')
                if not media and post["orig_image_name"]:
                    original = {field: post["orig_" + field] for field in (
                        "username", "image_name", "image_alt", "media_kind", "edit_graph",
                        "captions", "captions_en", "media_width", "media_height")}
                    original["id"] = post["repost_of_id"]
                    media = self._post_image(original, autoplay=True)
                caption = caption or post["orig_body"]
            if "<video " not in media:
                continue
            if post["author_id"] in visible_profiles:
                gift = (f'<a class="watch-gift" href="{profile}#gifts" '
                        f'aria-label="{"Подарувати" if uk else "Send a gift"}">{icon("gift")}</a>')
                portrait = self._mini_avatar(post)
            playback = self._watch_controls(uk)
            if viewer:
                saved = bool(post["saved_by_me"])
                bookmark = (f'<button type="button" class="rail-btn watch-save" '
                            f'data-bookmark="{post["id"]}" aria-pressed="{str(saved).lower()}" '
                            f'aria-label="{t("unsave_post" if saved else "save_post")}">'
                            f'{icon("bookmark")}</button>')
            else:
                bookmark = (f'<a class="rail-btn watch-save" href="/login" '
                            f'aria-label="{t("save_post")}">{icon("bookmark")}</a>')
            signal = ' data-learn-watch' if learn and post["author_id"] != viewer["id"] else ''
            slides.append(f"""
            <section class="slide" data-hue="{hue}" id="slide-{post["id"]}"{signal}>
              {media}{playback}
              <div class="slide-info">
                <div class="watch-byline">
                  <a class="author-name" href="{profile}">{portrait}
                    <span class="watch-identity"><bdi>{name}</bdi>
                    <span class="slide-meta"><bdi>@{esc(post["username"])}</bdi> · {esc(relative_time(post["created_at"], lang))}</span></span></a>
                  {gift}
                </div>
                {source}
                <p class="slide-body">{linkify_hashtags(caption or "")}</p>
              </div>
              <div class="slide-rail">
                {like_button}
                <a class="rail-btn" href="{permalink}" aria-label="{t("comments")}">
                  <span>{icon("comment")}</span><span data-comment-count>{post["comment_count"]}</span></a>
                <a class="rail-btn watch-share" href="{share_url}" aria-label="{"Поділитися" if uk else "Share"}">{icon("send")}</a>
                {bookmark}
              </div>
            </section>""")
        # Small communities start with the studio reel. Keep subscriptions and
        # chronological results personal, never interleave a synthetic post.
        if mode == "foryou" and page == 1 and ((not has_next and len(slides) < 4) or "studio" in self.query):
            first = {"calm": "northern-lights", "energy": "solar-pulse",
                     "curious": "lunar-passage", "inspired": "sofia-feed"}.get(mood)
            for clip, film in studio_films.FILMS.items():
                if not (STATIC_DIR / (clip + ".mp4")).is_file():
                    continue
                title = esc(film.uk if uk else film.en)
                author = esc(film.author)
                credit = (f'<a class="film-credit" href="{esc(film.source)}" '
                          f'target="_blank" rel="noopener noreferrer external">{author} ↗</a>'
                          if film.source else f'<span class="film-credit">{author}</span>')
                slides.append(f"""
                <section class="slide" id="slide-orysa-{clip}" data-studio-film>
                  <video class="post-image post-video" playsinline muted loop preload="none"
                         aria-label="{title}" data-autoplay-video src="/static/{clip}.mp4"></video>
                  {self._watch_controls(uk)}
                  <div class="slide-info">
                    {credit}
                    <a class="film-more" href="/watch?mode=channels{suffix}">{"Більше відео" if uk else "More videos"} {icon("play")}</a>
                    <p class="slide-body">{title}</p>
                  </div>
                  <div class="slide-rail">
                    <a class="rail-btn watch-share" href="/watch?studio=1#slide-orysa-{clip}"
                       aria-label="{"Поділитися" if uk else "Share"}">{icon("send")}</a>
                  </div>
                </section>""")
                if first == clip and not (posts and reco.mood_match(mood, posts[0]["body"] or posts[0]["orig_body"])):
                    slides.insert(0, slides.pop())
        if not slides:
            slides.append('<section class="slide"><div class="slide-info">'
                          f'<p class="slide-body">{t("watch_empty")}</p>'
                          '</div></section>')
        pager = '<nav class="pager" aria-label="Сторінки">'
        if page > 1:
            pager += f'<a class="btn btn-secondary" href="/watch?mode={mode}&page={page - 1}{suffix}">{t("back")}</a>'
        if has_next:
            pager += f'<a class="btn btn-primary" data-infinite-next href="/watch?mode={mode}&page={page + 1}{suffix}">{t("next")}</a>'
        pager += "</nav>"
        content = (f'<h1 class="visually-hidden">{t("vertical_feed")}</h1>'
                   + tabs + '<div class="watch-feed">' + "".join(slides)
                   + "</div>" + pager)
        self._send_html(self._page(i18n.translate("watch", lang), content, viewer,
                                   body_class="watch-page"))

    _trends_cache: dict = {}

    @staticmethod
    def page_trending(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            tags = self._trending_tags(conn)
        items = "".join(
            f'<a class="chip" href="/tags/{quote(t["tag"])}">#{esc(t["tag"])}'
            f' <span class="muted">· {t["people"]} '
            f'{plural_uk(t["people"], ("людина", "люди", "людей"))}</span></a>'
            for t in tags)
        content = f"""
        <h1>{self._p('Тренди тижня')}</h1>
        <form method="get" action="/search" class="search-form" role="search">
          <input type="search" name="q" enterkeyhint="search" maxlength="{LIMITS["search"]}"
                 placeholder="Пошук дописів…" aria-label="Пошук дописів">
          <button type="submit" class="btn btn-primary">{self._p('Знайти')}</button>
        </form>
        <section class="card"><div class="wardrobe-options">
          {items or '<p class="muted">Поки що жодних хештегів. Додайте #тег до допису!</p>'}
        </div>
        <p class="muted">Як рахуються тренди: за унікальними людьми й
           осмисленими діями (коментарі, збереження) за 7 днів.
           Один автор не може накрутити тему сам.</p></section>"""
        self._send_html(self._page("Тренди", content, viewer))

    def action_restore_feed(self) -> None:
        """Undo manual exclusions separately from learned preferences."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            conn.execute("DELETE FROM feed_hidden_posts WHERE user_id=?", (user["id"],))
            conn.execute("DELETE FROM feed_less WHERE user_id=?", (user["id"],))
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True})
        self._redirect("/settings#interests")

    def action_watch_link(self):
        # The optional short-lived invitation registry is installed only by
        # the isolated loopback experiment. The deployed server has no registry.
        lab = getattr(self.server, "watch_link_lab", None)
        if lab is None:
            return self._send_json({"ok": False}, HTTPStatus.NOT_FOUND)
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            conn.execute("BEGIN IMMEDIATE")
            clip, action = data.get("clip"), data.get("action")
            author = self._public_clip_author(conn, clip, user)
            if author:
                owner, post = author["id"], int(clip[5:])
                if user["id"] == owner and action == "create":
                    return self._send_json({"ok": True, "token": lab.create(owner, post)})
                if action == "check" and lab.valid(owner, post, data.get("token")):
                    peer = self._watch_link_peer(conn, user, author)
                    return self._send_json({"ok": True, "peer": peer["username"] if peer else None})
            # Owners can still revoke after a change of audience.
            if action == "revoke" and isinstance(clip, str) and re.fullmatch(r"post:[1-9][0-9]{0,17}", clip):
                post = int(clip[5:])
                if conn.execute("SELECT 1 FROM posts WHERE id=? AND author_id=?", (post, user["id"])).fetchone():
                    lab.revoke(user["id"], post)
                    return self._send_json({"ok": True})
            return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
        finally:
            conn.close()

    def action_create_post(self) -> None:
        type(self)._trends_cache.clear()
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith("multipart/form-data"):
            try:
                data, files = self._read_multipart()
            except ValueError:
                return self._error("Запит завеликий або некоректний.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            ctx = self._authed_write_data(data)
        else:
            ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._is_restricted(user):
            conn.close()
            return self._error(
                "Ваш акаунт тимчасово обмежено за порушення правил.",
                HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()
        image_alt = str(data.get("image_alt") or "").strip()
        group_id = None
        group_slug = str(data.get("group_slug") or "").strip().lower()
        if group_slug:
            group = conn.execute(
                "SELECT g.id FROM groups g JOIN group_members gm"
                " ON gm.group_id = g.id AND gm.user_id = ?"
                " WHERE g.slug = ?", (user["id"], group_slug)).fetchone()
            if group is None:
                conn.close()
                return self._error(
                    "Публікувати у спільноті можуть лише її учасники.",
                    HTTPStatus.FORBIDDEN)
            group_id = group["id"]
        poll_question = str(data.get("poll_question") or "").strip()
        raw_options = data.get("poll_options")
        if isinstance(raw_options, list):
            poll_options = [str(o).strip() for o in raw_options if str(o).strip()]
        else:
            poll_options = [str(data.get(f"poll_option_{i}") or "").strip()
                            for i in range(1, 5)]
            poll_options = [o for o in poll_options if o]
        if poll_question or poll_options:
            if (not poll_question or len(poll_question) > 200
                    or not 2 <= len(poll_options) <= 4
                    or any(len(o) > 80 for o in poll_options)
                    or len({o.lower() for o in poll_options}) != len(poll_options)):
                conn.close()
                return self._error(
                    "Опитування: питання до 200 символів і 2–4 різні "
                    "варіанти до 80 символів.", HTTPStatus.BAD_REQUEST)
        repost_of_id = None
        repost_author_id = None
        raw_repost = data.get("repost_of")
        if raw_repost not in (None, ""):
            try:
                requested_id = int(raw_repost)
            except (TypeError, ValueError):
                conn.close()
                return self._error("Допис для репосту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            original = conn.execute(
                "SELECT id, author_id, repost_of_id FROM posts WHERE id = ?",
                (requested_id,)).fetchone()
            if original is None:
                conn.close()
                return self._error("Допис для репосту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            # Репост репосту вказує на кореневий оригінал.
            root_id = original["repost_of_id"] or original["id"]
            root = conn.execute(
                "SELECT id, author_id FROM posts WHERE id = ?",
                (root_id,)).fetchone()
            visible = self._post_visible(conn, user["id"], root_id)
            if root is None or visible is None \
                    or visible["audience"] != "public" \
                    or visible["group_id"] is not None:
                conn.close()
                return self._error("Цей допис недоступний для репосту.",
                                   HTTPStatus.FORBIDDEN)
            already = None
            if not body:  # чистий репост — один; цитати з коментарем можна
                already = conn.execute(
                    "SELECT 1 FROM posts WHERE author_id = ?"
                    " AND repost_of_id = ? AND body = ''",
                    (user["id"], root["id"])).fetchone()
            if already:
                conn.close()
                return self._error("Ви вже ділилися цим дописом.",
                                   HTTPStatus.BAD_REQUEST)
            repost_of_id = root["id"]
            repost_author_id = root["author_id"]
        duet_of_id = None
        duet_author_id = None
        raw_duet = data.get("duet_of")
        if raw_duet not in (None, ""):
            try:
                requested_duet = int(raw_duet)
            except (TypeError, ValueError):
                conn.close()
                return self._error("Відео для дуєту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            original = conn.execute(
                "SELECT id, author_id, media_kind, image_name,"
                " duet_of_id, duets_allowed FROM posts WHERE id = ?",
                (requested_duet,)).fetchone()
            if original is None:
                conn.close()
                return self._error("Відео для дуєту не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            # Дуєт дуєту вказує на кореневий оригінал.
            root_id = original["duet_of_id"] or original["id"]
            root = conn.execute(
                "SELECT id, author_id, media_kind, image_name,"
                " duets_allowed FROM posts WHERE id = ?",
                (root_id,)).fetchone()
            if (root is None or root["media_kind"] != "video"
                    or not root["image_name"]):
                conn.close()
                return self._error(
                    "Дуєт можливий лише з відеодописом.",
                    HTTPStatus.BAD_REQUEST)
            if not root["duets_allowed"] and root["author_id"] != user["id"]:
                conn.close()
                return self._error(
                    "Автор заборонив дуети з цим відео.",
                    HTTPStatus.FORBIDDEN)
            visible = self._post_visible(conn, user["id"], root_id)
            if visible is None or visible["audience"] != "public" \
                    or visible["group_id"] is not None:
                conn.close()
                return self._error("Це відео недоступне для дуєту.",
                                   HTTPStatus.FORBIDDEN)
            duet_of_id = root["id"]
            duet_author_id = root["author_id"]
        duets_allowed = 0 if str(data.get("duets_allowed") or "") in (
            "0", "false", "off") else 1
        audience = str(data.get("audience") or "public")
        status = str(data.get("status") or "published")
        publish_at = None
        if status not in ("published", "draft", "scheduled"):
            conn.close()
            return self._error("Невідомий статус допису.",
                               HTTPStatus.BAD_REQUEST)
        if status == "scheduled":
            try:
                publish_dt = datetime.fromisoformat(
                    str(data.get("publish_at") or "").strip())
            except ValueError:
                conn.close()
                return self._error("Вкажіть час запланованої публікації.",
                                   HTTPStatus.BAD_REQUEST)
            if publish_dt.tzinfo is None:
                publish_dt = publish_dt.replace(tzinfo=timezone.utc)
            now_dt = datetime.now(timezone.utc)
            if not now_dt < publish_dt <= now_dt + timedelta(days=30):
                conn.close()
                return self._error(
                    "Час публікації: у майбутньому, щонайбільше за 30 днів.",
                    HTTPStatus.BAD_REQUEST)
            publish_at = publish_dt.astimezone(timezone.utc).isoformat(
                timespec="seconds")
        # Локальний каскад модерації: високий ризик утримує допис до
        # людини; нічого не видаляється автоматично.
        risk = moderation.classify_text(body)
        held = 1 if risk["action"] == "hold" and status == "published" else 0
        held_reason = (f"score={risk['score']}; "
                       + ", ".join(risk["reasons"])) if held else ""
        if audience not in ("public", "close"):
            conn.close()
            return self._error("Невідома аудиторія допису.",
                               HTTPStatus.BAD_REQUEST)
        image_name = None
        media_kind = "image"
        media_width = media_height = 0
        upload = files.get("image")
        if upload is not None:
            _client_name, _client_type, payload = upload
            video = inspect_video(payload)
            if video is not None:
                if len(payload) > MAX_VIDEO_BYTES:
                    conn.close()
                    return self._error(
                        f"Відео завелике: щонайбільше "
                        f"{MAX_VIDEO_BYTES // (1024 * 1024)} МБ.",
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                media_kind = "video"
                extension = video[0]
            else:
                if len(payload) > MAX_IMAGE_BYTES:
                    conn.close()
                    return self._error(
                        f"Зображення завелике: щонайбільше "
                        f"{MAX_IMAGE_BYTES // (1024 * 1024)} МБ.",
                        HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                inspected = inspect_image(payload)
                if inspected is None:
                    conn.close()
                    return self._error(
                        "Підтримуються зображення PNG, JPEG, GIF, WebP "
                        "або відео MP4/WebM розумного розміру.",
                        HTTPStatus.BAD_REQUEST)
                extension = inspected[0]
                media_width, media_height = inspected[2], inspected[3]
            image_name = f"{secrets.token_hex(16)}.{extension}"
        if duet_of_id is not None and media_kind != "video":
            conn.close()
            return self._error(
                "Для дуєту додайте власне відео поруч з оригіналом.",
                HTTPStatus.BAD_REQUEST)
        if len(body) > LIMITS["post"] or (
                not body and not image_name and not repost_of_id):
            conn.close()
            return self._error(
                f"Допис має містити текст до {LIMITS['post']} символів або фото.",
                HTTPStatus.BAD_REQUEST)
        if len(image_alt) > LIMITS["image_alt"]:
            conn.close()
            return self._error(
                f"Опис фото — щонайбільше {LIMITS['image_alt']} символів.",
                HTTPStatus.BAD_REQUEST)
        if image_name is not None:
            guard = self._media_guard(conn, user, len(files["image"][2]))
            if guard:
                conn.close()
                return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        saved_path = None
        try:
            if image_name is not None:
                upload_dir = Path(self.upload_dir)
                upload_dir.mkdir(parents=True, exist_ok=True)
                saved_path = upload_dir / image_name
                saved_path.write_bytes(
                    strip_media_metadata(files["image"][2], extension))
            with conn:
                cursor = conn.execute(
                    "INSERT INTO posts (author_id, body, image_name, image_alt,"
                    " media_kind, media_width, media_height, group_id,"
                    " repost_of_id, duet_of_id,"
                    " duets_allowed, audience, held, held_reason, captions, status,"
                    " publish_at, ai_generated, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], body, image_name, image_alt, media_kind,
                     media_width, media_height, group_id, repost_of_id,
                     duet_of_id, duets_allowed,
                     audience, held, held_reason,
                     str(data.get("captions") or "").strip()[:4000],
                     status, publish_at,
                     1 if (user["is_ai"] or str(data.get("ai_label") or "") == "1") else 0,
                     now_iso()))
                if status == "published":
                    for tag in extract_hashtags(body):
                        conn.execute(
                            "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                            " VALUES (?, ?)", (cursor.lastrowid, tag))
                    self._notify_mentions(conn, user["id"], body,
                                          cursor.lastrowid)
                if media_kind == "video" and image_name:
                    conn.execute(
                        "INSERT INTO media_jobs(post_id, source_name,"
                        " kind, created_at) VALUES (?, ?, ?, ?)",
                        (cursor.lastrowid, image_name,
                         media_bucket.JOB_KIND if media_bucket.enabled_for_new() else "video",
                         now_iso()))
                if poll_question:
                    poll_cursor = conn.execute(
                        "INSERT INTO polls (post_id, question) VALUES (?, ?)",
                        (cursor.lastrowid, poll_question))
                    for position, label in enumerate(poll_options):
                        conn.execute(
                            "INSERT INTO poll_options"
                            " (poll_id, label, position) VALUES (?, ?, ?)",
                            (poll_cursor.lastrowid, label, position))
                if status == "published" and repost_author_id is not None:
                    self._notify(conn, repost_author_id, user["id"], "repost",
                                 post_id=cursor.lastrowid)
                if status == "published" and duet_author_id is not None:
                    self._notify(conn, duet_author_id, user["id"], "duet",
                                 post_id=cursor.lastrowid)
                if status == "published" and repost_author_id is None:
                    earn_coins(conn, user["id"], "post", cursor.lastrowid)
                if status == "published":
                    record_event(conn, user["id"], "post_created",
                                 {"format": media_kind,
                                  "audience": audience},
                                 f"post_created:{cursor.lastrowid}")
                    record_event(conn, user["id"], "meaningful_action",
                                 {"type": "create"},
                                 f"meaningful:create:{cursor.lastrowid}")
        except Exception:
            if saved_path is not None:
                saved_path.unlink(missing_ok=True)
            conn.close()
            raise
        post_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            payload = {"ok": True, "id": post_id, "status": status,
                       "publish_at": publish_at}
            if image_name:
                payload["image_url"] = f"/media/{image_name}"
            self._send_json(payload, HTTPStatus.CREATED)
        elif status != "published":
            self._redirect("/drafts")
        elif group_slug:
            self._redirect(f"/groups/{quote(group_slug)}")
        else:
            self._redirect("/")

    def action_publish_post(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?",
                            (post_id,)).fetchone()
        if post is None or post["author_id"] != user["id"]:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if post["status"] == "published":
            conn.close()
            return self._error("Допис уже опубліковано.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "UPDATE posts SET status = 'published', publish_at = NULL,"
                " created_at = ? WHERE id = ?", (now_iso(), post_id))
            for tag in extract_hashtags(post["body"]):
                conn.execute(
                    "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                    " VALUES (?, ?)", (post_id, tag))
            self._notify_mentions(conn, user["id"], post["body"], post_id)
            if post["repost_of_id"] is None:
                earn_coins(conn, user["id"], "post", post_id)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "status": "published"})
        else:
            self._redirect("/drafts")

    def action_pin_post(self, post_id: int) -> None:
        """Один закріплений допис у профілі; повторне натискання знімає."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?",
                            (post_id,)).fetchone()
        if post is None or post["author_id"] != user["id"]:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if post["status"] != "published":
            conn.close()
            return self._error("Закріпити можна лише опублікований допис.",
                               HTTPStatus.BAD_REQUEST)
        pinned = 0 if post["pinned"] else 1
        with conn:
            conn.execute(
                "UPDATE posts SET pinned = 0 WHERE author_id = ?",
                (user["id"],))
            conn.execute("UPDATE posts SET pinned = ? WHERE id = ?",
                         (pinned, post_id))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "pinned": bool(pinned)})
        else:
            self._back(f"/profile/{quote(user['username'])}")

    def action_delete_post(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if post["author_id"] != user["id"]:
            staff = None
            if post["group_id"]:
                staff = conn.execute(
                    "SELECT role FROM group_members WHERE group_id = ?"
                    " AND user_id = ? AND role IN ('owner', 'moderator')",
                    (post["group_id"], user["id"])).fetchone()
            if staff is None:
                conn.close()
                return self._error("Можна видаляти лише власні дописи.",
                                   HTTPStatus.FORBIDDEN)
            with conn:
                conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
            conn.close()
            self._remove_media_file(post["image_name"])
            if self._wants_json():
                self._send_json({"ok": True, "moderated": True})
            else:
                self._back("/")
            return
        with conn:
            clawback_coins(conn, user["id"], "post", post_id)
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.close()
        self._remove_media_file(post["image_name"])
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._back("/")

    def action_toggle_like(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        existing = conn.execute(
            "SELECT 1 FROM likes WHERE user_id = ? AND post_id = ?",
            (user["id"], post_id)).fetchone()
        if not existing and self._block_between(
                conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Дія недоступна.", HTTPStatus.FORBIDDEN)
        with conn:
            if existing and data.get("active") is True:
                liked = True
            elif existing:
                conn.execute("DELETE FROM likes WHERE user_id = ? AND post_id = ?",
                             (user["id"], post_id))
                liked = False
            else:
                inserted = conn.execute("INSERT OR IGNORE INTO likes (user_id, post_id, created_at) VALUES (?, ?, ?)",
                             (user["id"], post_id, now_iso()))
                liked = True
                if inserted.rowcount:
                    self._learn_interests(conn, user["id"], post_id, 0.3)
                    self._notify(conn, post["author_id"], user["id"], "like",
                                 post_id=post_id)
        count = conn.execute("SELECT COUNT(*) AS c FROM likes WHERE post_id = ?",
                             (post_id,)).fetchone()["c"]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "liked": liked, "like_count": count})
        else:
            self._back("/")

    def action_create_comment(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._is_restricted(user):
            conn.close()
            return self._error(
                "Ваш акаунт тимчасово обмежено за порушення правил.",
                HTTPStatus.FORBIDDEN)
        body = str(data.get("body") or "").strip()
        if not body or len(body) > LIMITS["comment"]:
            conn.close()
            return self._error(f"Коментар має містити від 1 до {LIMITS['comment']} символів.",
                               HTTPStatus.BAD_REQUEST)
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Коментування недоступне.",
                               HTTPStatus.FORBIDDEN)
        parent_id = None
        parent_author_id = None
        raw_parent = data.get("parent_id")
        if raw_parent not in (None, ""):
            try:
                requested_parent = int(raw_parent)
            except (TypeError, ValueError):
                conn.close()
                return self._error("Коментар для відповіді не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            parent = conn.execute(
                "SELECT id, author_id, parent_id FROM comments"
                " WHERE id = ? AND post_id = ?",
                (requested_parent, post_id)).fetchone()
            if parent is None:
                conn.close()
                return self._error("Коментар для відповіді не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if self._block_between(conn, user["id"], parent["author_id"]):
                conn.close()
                return self._error("Відповідь недоступна.",
                                   HTTPStatus.FORBIDDEN)
            # Глибина щонайбільше 2 рівні: відповідь на відповідь — у гілку.
            parent_id = parent["parent_id"] or parent["id"]
            parent_author_id = parent["author_id"]
        with conn:
            cursor = conn.execute(
                "INSERT INTO comments (post_id, author_id, parent_id, body,"
                " created_at) VALUES (?, ?, ?, ?, ?)",
                (post_id, user["id"], parent_id, body, now_iso()))
            if (parent_author_id is not None
                    and parent_author_id not in (user["id"],
                                                 post["author_id"])):
                self._notify(conn, parent_author_id, user["id"], "comment",
                             post_id=post_id)
            # Явна згадка автора — сповіщення про згадку замість коментаря,
            # щоб не було двох сповіщень про одну дію.
            author = conn.execute(
                "SELECT username FROM users WHERE id = ?",
                (post["author_id"],)).fetchone()
            if author and author["username"].lower() in extract_mentions(body):
                self._notify(conn, post["author_id"], user["id"], "mention",
                             post_id=post_id)
            else:
                self._notify(conn, post["author_id"], user["id"], "comment",
                             post_id=post_id)
            self._notify_mentions(conn, user["id"], body, post_id,
                                  exclude_ids={post["author_id"]})
            if post["author_id"] != user["id"]:
                earn_coins(conn, user["id"], "comment", cursor.lastrowid)
        comment_id = cursor.lastrowid
        count = conn.execute("SELECT comment_count FROM posts WHERE id = ?", (post_id,)).fetchone()
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": comment_id,
                             "comment_count": count[0] if count else None,
                             "parent_id": parent_id, "body": body,
                             "username": user["username"],
                             "display_name": user["display_name"]},
                            HTTPStatus.CREATED)
        else:
            self._back("/")

    def action_delete_comment(self, comment_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        comment = conn.execute("SELECT * FROM comments WHERE id = ?",
                               (comment_id,)).fetchone()
        if comment is None:
            conn.close()
            return self._error("Коментар не знайдено.", HTTPStatus.NOT_FOUND)
        if comment["author_id"] != user["id"]:
            conn.close()
            return self._error("Можна видаляти лише власні коментарі.", HTTPStatus.FORBIDDEN)
        with conn:
            clawback_coins(conn, user["id"], "comment", comment_id)
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._back("/")

    @staticmethod
    def action_stitch(self, post_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            post = conn.execute(
                "SELECT id, media_kind FROM posts WHERE id = ?", (post_id,)).fetchone()
            if not post or post["media_kind"] != "video":
                return self._redirect("/")
        self._redirect(f"/?stitch={post_id}")


    def action_watch_edition(self, edition_id: int) -> None:
        """Watchlist видання: чесний алерт про новий лот/ціну,
        максимум один на день, вимкнення в один тап (№85)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        if conn.execute(f"SELECT 1 FROM limited_editions WHERE id = ? AND {_ACTIVE_ITEM}",
                        (edition_id,)).fetchone() is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        with conn:
            cur = conn.execute(
                "DELETE FROM edition_watchlist"
                " WHERE edition_id = ? AND user_id = ?",
                (edition_id, user["id"]))
            if cur.rowcount == 0:
                conn.execute(
                    "INSERT INTO edition_watchlist"
                    " (edition_id, user_id, created_at) VALUES (?, ?, ?)",
                    (edition_id, user["id"], now_iso()))
        conn.close()
        self._back("/marketplace")
