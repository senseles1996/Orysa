"""Shared private helpers used across handlers."""

class HelpersMixin:
    """Common private methods (rendering, auth checks, etc.)."""

    def _send_html(self, body: str, status: int = 200,
                   extra_headers: list[tuple[str, str]] | None = None) -> None:
        self._send_bytes(body.encode("utf-8"), "text/html; charset=utf-8", status, extra_headers)

    def _send_json(self, payload: dict, status: int = 200,
                   extra_headers: list[tuple[str, str]] | None = None) -> None:
        self._send_bytes(json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                         "application/json; charset=utf-8", status, extra_headers)

    def _error(self, message: str, status: int,
               extra_headers: list[tuple[str, str]] | None = None) -> None:
        lang = self._language()
        message = i18n.phrase(message, lang)
        if self._wants_json():
            self._send_json({"ok": False, "error": message}, status, extra_headers)
        else:
            title = i18n.phrase("Помилка", lang)
            back = i18n.phrase("До стрічки", lang)
            self._send_html(self._page(title, f"<h1>{esc(title)}</h1><p>{esc(message)}</p>"
                                                  f"<p><a href=\"/\">{esc(back)}</a></p>"),
                            status, extra_headers)

    def _page(self, title: str, content: str, user: sqlite3.Row | None = None,
              body_class: str = "") -> str:
        lang = self._language(user)
        title = self._t("welcome_to", lang) if body_class == "arrival-page" else i18n.phrase(title, lang)
        t = lambda key: self._t(key, lang)  # noqa: E731
        if user is not None:
            unread, unread_notif, reminder, community_radio = self._header_state(user)
            badge = (f' <span class="badge" aria-hidden="true">{unread}</span>'
                     if unread else "")
            notif_badge = (f' <span class="badge" aria-hidden="true">'
                           f'{unread_notif}</span>' if unread_notif else "")
            notif_label = t("notifications") + (
                f" ({unread_notif})" if unread_notif else "")
            chats_label = t("chats") + (f" ({unread})" if unread else "")
            nav = (f'<a href="/notifications" aria-label="{notif_label}">'
                   f'{icon("bell")}{notif_badge}</a>')
            csrf_meta = f'<meta name="csrf-token" content="{esc(user["csrf_token"])}">'
            if self.server.wakeups.enabled:
                csrf_meta += '<meta name="orysa-events" content="/api/events">'
            if reminder:
                csrf_meta += (f'<meta name="time-reminder" '
                              f'content="{reminder}">')
        else:
            nav = (f'<a href="/login">{t("login")}</a>'
                   f'<a href="/register" class="nav-cta">{t("register")}</a>')
            csrf_meta = ""

        current_path = urlparse(getattr(self, "path", "/")).path
        section = current_path.strip("/").split("/", 1)[0]
        profile_url = f'/profile/{quote(user["username"])}' if user is not None else "/login"
        search_title = "Пошук" if lang == "uk" else t("search")
        # Make the same four destinations available on first paint and without JS.
        # Do not mark a parent tab as the exact page while visiting a child.
        if section in {"people", "profile", "trending", "groups", "shop", "marketplace",
                       "city", "games", "designer", "registry", "ai"}:
            parent = "/search"
        elif section in {"messages", "chats", "calls"}:
            parent = "/messages"
        elif section in {"model", "avatar", "photo3d", "tryon", "looks", "settings", "wallet", "saved", "connections",
                         "collections", "missions", "referrals", "analytics", "season", "brand"}:
            parent = profile_url if user is not None else ""
        elif section in {"watch", "posts", "tags", "live", "studio", "drafts", "notifications"}:
            parent = "/"
        else:
            parent = ""
        if section == "profile" and current_path.lower() == profile_url.lower():
            current_path = parent = profile_url

        def tab(href: str, symbol: str, label: str, aria: str = "", count: str = "") -> str:
            active = (' aria-current="page"' if current_path == href else
                      ' aria-current="location"' if parent == href else "")
            spoken = f' aria-label="{aria}"' if aria else ""
            if user is None and href == "/":
                href = "/?feed=all"
            return (f'<a href="{href}"{active}{spoken}><span class="bn-icon" aria-hidden="true">'
                    f'{icon(symbol)}{count}</span><span>{label}</span></a>')

        tabs = tab("/", "home", t("feed")) + tab("/search", "search", search_title)
        if user is not None:
            tabs += tab("/messages", "comment", t("chats"), chats_label, badge)
            tabs += tab(profile_url, "person", t("profile"))
        else:
            tabs += tab("/register", "plus", "Реєстрація" if lang == "uk" else t("register"), t("register"))
            tabs += tab("/login", "person", t("login"))
        guest_attr = ' data-guest="true"' if user is None else ""
        bottom_nav = (f'<nav class="bottom-nav" aria-label="{t("bottom_nav")}"{guest_attr}'
                      f' data-people-label="{t("people")}">{tabs}</nav>')
        # Always give a useful way out of secondary views, even on a direct link.
        parent_link = ""
        if current_path in {"/settings", "/groups", "/notifications", "/saved", "/wallet", "/connections",
                            "/live", "/trending", "/collections", "/missions", "/referrals",
                            "/drafts", "/studio", "/looks", "/shop", "/marketplace"}:
            destination = {"/drafts": "/studio", "/looks": "/me?tab=wardrobe"}.get(current_path, parent)
            if destination:
                parent_link = (f'<a class="section-back" href="{destination}" aria-label="{t("back")}">'
                               '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14 5-7 7 7 7"/></svg></a>')
        if current_path == "/notifications" and user is not None:
            nav = (f'<a href="/settings#notifications" aria-label="{t("settings")}">'
                   f'{icon("gear")}</a>')
        def mark_current(markup: str, count: int = 0) -> str:
            pattern = re.compile(
                r'<a href="' + re.escape(current_path) + r'"(?![^>]*aria-current)')
            return pattern.sub(
                lambda m: f'<a href="{esc(current_path)}" aria-current="page"',
                markup, count=count)
        content = i18n.localize_text_nodes(
            i18n.localize_attrs(content, lang), lang)
        nav = i18n.localize_text_nodes(
            i18n.localize_attrs(mark_current(nav), lang), lang)
        if 'aria-current="page"' not in nav + bottom_nav:
            content = mark_current(content, count=1)
        # theme-color поважає явний вибір теми: світла тема на темній
        # ОС не повинна мати сливовий хром браузера навколо паперу.
        theme = self._theme()
        if theme == "light":
            theme_color_meta = '<meta name="theme-color" content="#FAF6F0">'
        elif theme == "dark":
            theme_color_meta = '<meta name="theme-color" content="#12101A">'
        else:
            theme_color_meta = (
                '<meta name="theme-color" media="(prefers-color-scheme: dark)"'
                ' content="#12101A">\n'
                '<meta name="theme-color" media="(prefers-color-scheme: light)"'
                ' content="#FAF6F0">')
        if body_class in ("entry-page", "welcome-page"):
            theme_color_meta = '<meta name="theme-color" content="#10152f">'
        assets = {"world-profile": ("world-profile", "world-closet", "model-studio"),
                  "watch-page": ("world-feed",),
                  "call-page": ("call-fullscreen",)}.get(body_class, ())
        module = ("clear-feed" if current_path == "/" and (user is not None or body_class == "news-page")
                  else _TAB_MODULES.get(section))
        assets = ("clear-nav", *assets) + ((module,) if module else ())
        if re.fullmatch(r"/live/[A-Za-z0-9_]{3,30}", current_path):
            assets += ("live-guests", "live-gifts")
        if current_path == "/watch" or body_class == "news-page" or (current_path == "/" and user is not None):
            assets += ("watch-friends",)
        if current_path == "/" and user is not None and body_class != "news-page" and self.query.get("world") != ["sofia"]:
            assets += ("feed-video", "feed-feedback")
        if current_path == "/live" or getattr(self, "_channel_thumbs", False):
            assets += ("channel-player",)
            self._news_embeds = True
        query = getattr(self, "query", {})

        if current_path == "/" and query.get("world") == ["sofia"]:
            assets += ("orysa-world",)
            choices = {}
            if user:
                with connect(self.db_path) as conn:
                    choices = dict(conn.execute("SELECT item,value FROM world_choices WHERE user_id=?",
                                                (user["id"],)))
            # Only locally reviewed campaign renders are served. Client sessions
            # never start paid jobs or reach the media providers directly.
            clips = ""
            for scene, file in (("feed", "sofia-feed.mp4"), ("show", "ss27-motion.mp4")):
                clip = STATIC_DIR / file
                if clip.is_file():
                    clips += f' data-{scene}="/static/{file}?rev={clip.stat().st_mtime_ns}"'
            csrf_meta += (f'<meta name="orysa-world" content="{esc(json.dumps(choices))}"{clips}>'
                          '<link rel="preload" as="image" href="/static/sofia-feed.webp">')
        if current_path == "/play" and user is not None:
            assets += ("chat-together", *(module for module in _CHAT_EXTRAS if module != "chat-moments"))
        if section == "messages" and re.fullmatch(r"/messages/[A-Za-z0-9_]+", current_path):
            assets += ("video-notes", "duel-chat", "chat-gallery", "chat-four", "chat-together", *_CHAT_EXTRAS)
        if section == "messages" and re.fullmatch(r"/messages(?:/[A-Za-z0-9_]+)?", current_path):
            assets += ("chat-portraits",)
        if body_class == "call-page":
            assets += ("chat-portraits",)
        assets += ("orysa-ui",)
        self._radio_page = (user is not None and section not in {"calls", "live", "watch", "studio", "tryon", "photo3d"}
                            and body_class not in {"arrival-page", "entry-page", "welcome-page", "chat-lock-page", "call-page"}
                            and query.get("world") != ["sofia"] and current_path != "/shop/runway")
        # Only these read-only GET views share a player. The router also
        # checks the session, catalog and build on every fresh response.
        self._radio_view = bool(self._radio_page and not getattr(self, "_chat_until", 0)
            and not getattr(self, "_chat_closed", False) and not query.get("hidden")
            and re.fullmatch(r"/(?:messages(?:/[a-zA-Z0-9_]{3,30})?|profile/[a-zA-Z0-9_]{3,30}|"
                             r"me|people|search|notifications|shop|marketplace|saved|connections|trending|"
                             r"groups(?:/[0-9]+)?|posts/[0-9]+|settings)?", current_path))
        if self._radio_page:
            assets += ("radio",)
            catalog = radio_stations.CATALOG
            if community_radio:
                # The same reviewed snapshot drives both the page and this response's CSP.
                self._community_audio = "".join(" " + s["stream"] for s in community_radio.values())
                catalog = json.dumps({**radio_stations.STATIONS, **community_radio},
                                     ensure_ascii=False, separators=(",", ":"))
            csrf_meta += f'<meta name="orysa-stations" content="{esc(catalog)}">'
        if getattr(self, "_chat_closed", False):
            csrf_meta += '<meta name="orysa-chat-closed" content="1">'
        if body_class == "chat-lock-page" or getattr(self, "_chat_until", 0):
            assets += ("chat-lock",)
            if self._chat_until:
                csrf_meta += f'<meta name="orysa-chat-until" content="{self._chat_until}">'
        css = "".join(f'<link rel="stylesheet" href="/static/{name}.css?v={static_version()}">' for name in assets)
        if section == "messages":
            css += f'<link rel="stylesheet" href="/static/chat-inbox.css?v={static_version()}">'
        if body_class == "call-page":
            css += f'<link rel="stylesheet" href="/static/call-controls.css?v={static_version()}">'
        scripts = (("together-music", "together-video", "chat-table") if "chat-together" in assets else
                   ("together-music",) if self._radio_page else ()) + assets
        if self._radio_page:
            scripts = ("radio-player", "radio-library") + scripts
        if current_path == "/live":
            scripts += ("live-directory",)
        before_app = ""
        if self._radio_view:
            before_app = f'<script src="/static/radio-navigation.js?v={static_version()}" defer></script>'
            scripts += ("radio-room",)
        js = "".join(f'<script src="/static/{name}.js?v={static_version()}" defer></script>' for name in scripts)
        head = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{i18n.direction(lang)}" data-theme="{self._theme()}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
{theme_color_meta}
<meta name="description" content="{esc(t("tagline"))}">
<meta property="og:site_name" content="{esc(APP_NAME)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)} · {esc(APP_NAME)}">
<meta property="og:description" content="{esc(t("tagline"))}">
<meta name="twitter:card" content="summary">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="{esc(APP_NAME)}">
<title>{esc(title)} · {esc(APP_NAME)}</title>
{csrf_meta}
<meta name="orysa-version" content="{APP_VERSION}">
<link rel="manifest" href="/static/manifest.json">
<link rel="icon" type="image/png" href="/static/icon-192.png">
<link rel="apple-touch-icon" href="/static/icon-192.png">
"""
        if body_class == "install-page":
            version = static_version()
            return f"""{head}<link rel="stylesheet" href="/static/install.css?v={version}">
<script src="/static/install.js?v={version}" defer></script>
</head>
<body><main id="main">{content}</main></body>
</html>"""
        if body_class == "arrival-page":
            version = static_version()
            return f"""{head}<link rel="stylesheet" href="/static/arrival.css?v={version}">
<script defer src="/static/arrival.js?v={version}"></script>
</head>
<body class="arrival-page"><main id="main">{self._arrival(lang)}</main></body>
</html>"""
        if body_class == "welcome-page":
            version = static_version()
            return f"""{head}<link rel="stylesheet" href="/static/styles.css?v={version}">
<link rel="stylesheet" href="/static/clear-nav.css?v={version}">
<link rel="stylesheet" href="/static/welcome.css?v={version}">
<script src="/static/app.js?v={version}" defer></script>
<script src="/static/welcome.js?v={version}" defer></script>
</head>
<body class="welcome-page">
<div id="live-region" class="visually-hidden" aria-live="polite"></div>
<main id="main" data-tour-owner="{esc(user["username"])}" tabindex="-1">{content}</main>
</body>
</html>"""
        if body_class == "entry-page":
            version = static_version()
            back = "/login" if current_path in ("/forgot-password", "/reset-password") else "/"
            return f"""{head}<link rel="stylesheet" href="/static/styles.css?v={version}">
<link rel="stylesheet" href="/static/entry.css?v={version}">
<script src="/static/arrival.js?v={version}" defer></script>
<script src="/static/app.js?v={version}" defer></script>
</head>
<body class="entry-page">
<a class="skip-link" href="#main">{t("skip_to_content")}</a>
<header class="entry-head">
  <div class="entry-scene" aria-hidden="true">
    <picture>
      <source media="(min-width: 900px)" srcset="/static/arrival.webp?v={version}">
      <img src="/static/arrival-wide.webp?v={version}" alt="" fetchpriority="high">
    </picture>
    <canvas aria-hidden="true"></canvas>
  </div>
  <a href="{back}" aria-label="{t("back")}">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 5-7 7 7 7"/></svg>
    <span dir="ltr"><img src="/static/orbit.svg" width="52" height="27" alt="">{esc(APP_NAME)}</span>
  </a>
</header>
<div id="live-region" class="visually-hidden" aria-live="polite"></div>
<main id="main" tabindex="-1">{content}</main>
</body>
</html>"""
        return f"""{head}<style>{_NAV_CSS}</style>
<script type="speculationrules">{{"prefetch":[{{"where":{{"and":[{{"href_matches":["/profile/*","/groups/*","/tags/*","/people","/marketplace","/shop","/live","/trending"]}},{{"not":{{"selector_matches":".pager a"}}}}]}},"eagerness":"moderate"}}]}}</script>
<link rel="stylesheet" href="/static/styles.css?v={static_version()}">{css}
<link rel="preload" as="script" href="/static/app.js?v={static_version()}">
</head>
        body_attr = (" class=\"" + body_class + "\"") if body_class else ""

<body{body_attr}>
<a class="skip-link" href="#main">{t("skip_to_content")}</a>
<header class="topbar">
  {parent_link}<a class="logo" href="/" aria-label="{esc(APP_NAME)}"><svg viewBox="0 0 32 32" aria-hidden="true"><defs><linearGradient id="dawn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8B6FF0"/><stop offset=".55" stop-color="#E86AA8"/><stop offset="1" stop-color="#FF9E7A"/></linearGradient></defs><circle cx="16" cy="16" r="12.5" fill="none" stroke="url(#dawn)" stroke-width="3.4"/><circle cx="25.5" cy="7.5" r="3.2" fill="#FF9E7A"/></svg>orysa</a>
  <nav class="nav" aria-label="{t("main_nav")}">{nav}</nav>
</header>
<div id="live-region" class="visually-hidden" aria-live="polite"></div>
<main class="container" id="main" tabindex="-1">
{content}
</main>
<footer class="footer">{esc(APP_NAME)} · {t("tagline")} ·
<a href="/trust">{self._p('Довіра')}</a> · <a href="/rules">{self._p('Правила')}</a> ·
<a href="/pricing">{self._p('Ціни')}</a> · <a href="/beta">{self._p('Бета')}</a> · <a href="/referrals">{self._p('Запрошення')}</a></footer>
{bottom_nav}
{before_app}<script src="/static/filters.js?v={static_version()}" defer></script>
<script src="/static/app.js?v={static_version()}" defer></script>
<script src="/static/phone-video.js?v={static_version()}" defer></script>{js}
</body>
</html>"""

    def _p(self, text: str) -> str:
        """Підпис екрана мовою глядача."""
        return esc(i18n.phrase(text, self._language()))

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def __enter__(self) -> sqlite3.Connection:
        self.conn.execute("BEGIN IMMEDIATE")
        return self.conn

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self.conn.commit()
        else:
            self.conn.rollback()
        return False


ASSISTANT_TOPICS = (
    (("привіт", "вітаю", "hello", "hi", "добрий"),
     "Привіт! Я офіційний ШІ-помічник Orysa. Можу підказати про дописи, "
     "аватар і гардероб, місії й монети, магазин і маркетплейс, безпеку "
     "та налаштування. Просто напишіть, що шукаєте."),
    (("нік", "username", "ім'я користувача", "змінити ім"),
     "Нік змінюється в «Налаштування» → «Нік (username)»: новий нік "
     "3–30 символів (латиниця, цифри, _), зміна — раз на 30 днів. "
     "Старий нік одразу звільняється."),
    (("парол", "password", "забув", "віднов"),
     "Пароль змінюється в «Налаштування» → «Email і пароль». Якщо ви "
     "втратили доступ і email не підтверджено, напишіть у підтримку "
     "через сторінку /help — оператор допоможе вручну."),
    (("безпек", "скарж", "скарг", "report", "блок", "шахрай", "правил"),
     "Безпека: кнопка «Скарга» є на дописах, профілях і повідомленнях. "
     "Заблокувати людину можна в її профілі — блок одразу припиняє "
     "спілкування. Правила спільноти — на сторінці /rules."),
    (("допис", "пост", "опублікув", "створити", "post"),
     "Допис створюється кнопкою «+» внизу або у стрічці: текст, фото "
     "чи відео. Чернетки й заплановані дописи — на сторінці /drafts."),
    (("аватар", "образ", "3d", "3д", "вигляд", "look"),
     "У профілі відкрийте «3D-студія» для обкладинки й рухів моделі. "
     "У «Примірці» можна змінити одяг, зачіску та кімнату аватара. "
     "Образ із фото (18+) доступний на /photo3d. Фото "
     "обробляється лише на вашому пристрої й нікуди не надсилається."),
    (("гардероб", "одяг", "речі", "скін", "wardrobe"),
     "У профілі відкрийте «Гардероб». Виберіть річ, "
     "приміряйте її та збережіть образ. Нові речі шукайте у магазині."),
    (("монет", "coins", "зароб", "баланс", "гаманець"),
     "Монети заробляються активністю: місії, дописи, турніри образів. "
     "Баланс і історія — у «Гаманці» (/wallet). Монети не купуються "
     "за випадковість: жодного платного гемблінгу в Orysa немає."),
    (("місі", "ящик", "скринь", "crate", "завданн"),
     "Місії дня й тижня — на сторінці /missions. За виконані місії "
     "даються ящики з косметикою; вміст і шанси (60/30/10) відкриті "
     "заздалегідь, ящики лише за активність, не за гроші."),
    (("магазин", "купити", "shop", "цін", "price"),
     "Магазин і маркетплейс — одна вітрина: кнопка «Приміряти» показує "
     "річ на вашому аватарі до покупки. Ціни прозорі, тиражі видань "
     "відкриті, таймерів тиску немає."),
    (("подарун", "gift", "подарувати"),
     "Подарунок надсилається зі сторінки автора або з його профілю "
     "за два дотики. Автори отримують 70% вартості подарунків — "
     "це відкрито на сторінці /pricing."),
    (("підписк", "orysa+", "плюс", "premium"),
     "Orysa+ — підписка з додатковою косметикою й бейджем; скасування "
     "в один дотик у налаштуваннях, без прихованих умов. Ціни за "
     "країнами — на /pricing."),
    (("спільнот", "груп", "community", "group"),
     "Спільноти — у розділі «Люди» та на головній рейці. У спільнотах "
     "є сцени аватарів, канали й турніри образів. Приватні спільноти "
     "видимі лише учасникам."),
    (("ефір", "стрім", "live", "трансляц"),
     "Ефіри — вкладка Live. Ведучий показує свій аватар, глядачі "
     "пишуть у чат і дарують подарунки. ШІ-ефіри завжди позначені "
     "міткою ШІ."),
    (("дзвін", "дзвон", "call", "відеодзвін"),
     "Дзвінки доступні взаємним підписникам: голос, відео або режим "
     "аватара. Історія дзвінків — на сторінці /calls."),
    (("налаштуван", "settings", "тема", "мов", "language"),
     "Налаштування — у профілі: мова (40 мов), тема, сповіщення, "
     "тихі години, приватність, сесії пристроїв і двофакторний захист."),
    (("допомог", "help", "підтримк", "питання", "що ти вмієш"),
     "Я відповідаю на питання про Orysa: дописи, аватар, гардероб, "
     "місії й монети, магазин, спільноти, ефіри, дзвінки, безпеку й "
     "налаштування. Повна довідка — на сторінці /help."),
)


def assistant_reply(body: str, age_band: str) -> str:
    """Локальна відповідь ШІ-помічника: лише білий список тем Orysa.

    Жодних зовнішніх API, жодних приватних стосунків чи порад фахівця.
    Неповнолітнім — лише довідковий режим за тими самими темами довідки.
    """
    text = (body or "").lower()
    for keywords, answer in ASSISTANT_TOPICS:
        if any(word in text for word in keywords):
            return answer
    if age_band != "18+":
        return ("Я — офіційний ШІ-помічник Orysa і відповідаю лише на "
                "питання про застосунок. Оберіть тему: дописи, аватар, "
                "гардероб, місії, магазин, безпека або налаштування. "
                "Повна довідка — /help.")
    return ("Можу допомогти лише з питаннями про Orysa. Спробуйте: "
            "«як змінити нік», «як заробити монети», «як приміряти річ», "
            "«як поскаржитися». Повна довідка — на сторінці /help.")


def ensure_ai_assistant(db_path: str) -> None:
    """Створює офіційний акаунт ШІ-помічника, якщо його ще немає.

    Акаунт системний: пароль — випадковий хеш (вхід неможливий),
    власника-людини немає, в економіці й підписках не бере участі.
    """
    try:
        with connect(db_path) as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE username = ?",
                (ASSISTANT_USERNAME,)).fetchone()
            if row is not None:
                conn.execute(
                    "UPDATE users SET is_ai = 1, is_assistant = 1,"
                    " ai_active = 1 WHERE id = ?", (row["id"],))
                conn.commit()
                return
            conn.execute(
                "INSERT INTO users (username, display_name, bio,"
                " password_hash, age_band, is_private, rules_accepted_at,"
                " is_ai, is_assistant, ai_disclosure, created_at)"
                " VALUES (?, ?, ?, ?, '18+', 0, ?, 1, 1, ?, ?)",
                (ASSISTANT_USERNAME, ASSISTANT_NAME,
                 "Офіційний ШІ-помічник Orysa. Не людина.",
                 hash_password(secrets.token_urlsafe(48)),
                 now_iso(), ASSISTANT_DISCLOSURE, now_iso()))
            conn.commit()
    except sqlite3.Error:
        pass


def _upgrade_pet_catalog(conn):
    # SQLite cannot widen a CHECK in place. These three leaf tables have
    # no external references. Copy by column name in one atomic operation.
    conn.execute("SAVEPOINT pet_catalog")
    try:
        for table in ("world_companion_selection", "world_companion_pets", "world_companion_care"):
            ddl = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()[0]
            if "'dachshund'" in ddl:
                continue
            start = SCHEMA.index("CREATE TABLE IF NOT EXISTS " + table + " (")
            create = SCHEMA[start:SCHEMA.index(";", start)]
            conn.execute(f"ALTER TABLE {table} RENAME TO {table}_previous")
            conn.execute(create)
            cols = ",".join(r[1] for r in conn.execute(f"PRAGMA table_info({table})"))
            conn.execute(f"INSERT INTO {table} ({cols}) SELECT {cols} FROM {table}_previous")
            conn.execute(f"DROP TABLE {table}_previous")
    except Exception:
        conn.execute("ROLLBACK TO pet_catalog")
        raise
    finally:
        conn.execute("RELEASE pet_catalog")


def init_db(db_path: str) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA + pearl_duels.SCHEMA + chat_organization.SCHEMA + chat_lock.SCHEMA
                           + chat_four.SCHEMA + chat_boards.SCHEMA + watch_together.SCHEMA + radio_library.SCHEMA
                           + live_guests.SCHEMA + live_gifts.SCHEMA)
        _upgrade_pet_catalog(conn)
        # Міграція для баз, створених до серверної чистоти Місо: наявні
        # улюбленці стартують із нейтрального значення 80, як нові.
        miso_columns = {row["name"] for row in conn.execute("PRAGMA table_info(world_miso)")}
        if "clean" not in miso_columns:
            conn.execute(
                "ALTER TABLE world_miso ADD COLUMN clean INTEGER NOT NULL DEFAULT 80")
            conn.commit()
        # Міграція для баз до Етапу 3: здоров'я й любов/довіра стартують
        # із нейтральних значень (90 / 70), як у нових улюбленців.
        if "health" not in miso_columns:
            conn.execute(
                "ALTER TABLE world_miso ADD COLUMN health INTEGER NOT NULL DEFAULT 90")
            conn.commit()
        if "love" not in miso_columns:
            conn.execute(
                "ALTER TABLE world_miso ADD COLUMN love INTEGER NOT NULL DEFAULT 70")
            conn.commit()
        # Міграція для баз до Етапу 4: осі характеру стартують нейтрально
        # (50/50/50), а базова стадія життя ще не зафіксована ('') — перший
        # daily_state мовчки запише поточну стадію без свята заднім числом.
        for column, ddl in (
                ("char_play", "ALTER TABLE world_miso ADD COLUMN char_play INTEGER NOT NULL DEFAULT 50"),
                ("char_calm", "ALTER TABLE world_miso ADD COLUMN char_calm INTEGER NOT NULL DEFAULT 50"),
                ("char_bond", "ALTER TABLE world_miso ADD COLUMN char_bond INTEGER NOT NULL DEFAULT 50"),
                ("stage_seen", "ALTER TABLE world_miso ADD COLUMN stage_seen TEXT NOT NULL DEFAULT ''")):
            if column not in miso_columns:
                conn.execute(ddl)
                conn.commit()
        # Earlier journal rows all belong to Miso. The constant default
        # preserves their IDs, timestamps and ordering without copying them.
        with immediate(conn):
            if not any(row["name"] == "companion" for row in
                       conn.execute("PRAGMA table_info(world_miso_journal)")):
                conn.execute("ALTER TABLE world_miso_journal ADD COLUMN companion"
                             " TEXT NOT NULL DEFAULT 'miso'")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_miso_journal_companion"
                         " ON world_miso_journal(user_id, companion, at DESC, id DESC)")
        # Міграція для баз, створених до появи 3D-аватара.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "avatar_config" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN avatar_config TEXT NOT NULL DEFAULT '{}'")
            conn.commit()
        if "is_admin" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if "email" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "email_verified_at" not in columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN email_verified_at TEXT")
            conn.commit()
        beta_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(beta_applications)")}
        if "contact" not in beta_columns:
            conn.execute(
                "ALTER TABLE beta_applications ADD COLUMN contact"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        coin_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(coin_transactions)")}
        if "ref_id" not in coin_columns:
            conn.execute(
                "ALTER TABLE coin_transactions ADD COLUMN ref_id INTEGER")
            conn.commit()
        session_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(sessions)")}
        if "last_seen_at" not in session_columns:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN last_seen_at"
                " TEXT NOT NULL DEFAULT ''")
            conn.execute(
                "UPDATE sessions SET last_seen_at = created_at"
                " WHERE last_seen_at = ''")
            conn.commit()
        if "user_agent" not in session_columns:
            conn.execute(
                "ALTER TABLE sessions ADD COLUMN user_agent"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        post_columns = {row["name"]
                        for row in conn.execute("PRAGMA table_info(posts)")}
        if "image_name" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN image_name TEXT")
            conn.commit()
        pref_columns = {row[1] for row in conn.execute(
            "PRAGMA table_info(user_prefs)")}
        if "language" not in pref_columns:
            conn.execute("ALTER TABLE user_prefs ADD COLUMN language"
                         " TEXT NOT NULL DEFAULT 'uk'")
            conn.commit()
        if "notify_mentions" not in pref_columns:
            conn.execute("ALTER TABLE user_prefs ADD COLUMN notify_mentions"
                         " INTEGER NOT NULL DEFAULT 1")
            conn.commit()
        notif_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table'"
            " AND name = 'notifications'").fetchone()
        if notif_sql and "'referral'" not in notif_sql[0]:
            conn.executescript("""
                ALTER TABLE notifications RENAME TO notifications_old;
                CREATE TABLE notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    actor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL CHECK (kind IN
                        ('like', 'comment', 'follow', 'message', 'mention', 'repost', 'gift', 'duet', 'collab', 'watch', 'offer', 'referral')),
                    post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
                    message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    read_at TEXT
                );
                INSERT INTO notifications SELECT * FROM notifications_old;
                DROP TABLE notifications_old;
                CREATE INDEX IF NOT EXISTS idx_notifications_user
                    ON notifications(user_id, id DESC);
            """)
            conn.commit()
        if "onboarded" not in pref_columns:
            conn.execute("ALTER TABLE user_prefs ADD COLUMN onboarded"
                         " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if "media_kind" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN media_kind"
                         " TEXT NOT NULL DEFAULT 'image'")
            conn.commit()
        for column in ("media_width", "media_height"):
            if column not in post_columns:
                conn.execute(f"ALTER TABLE posts ADD COLUMN {column}"
                             " INTEGER NOT NULL DEFAULT 0")
                conn.commit()
        story_columns = {row["name"] for row in
                         conn.execute("PRAGMA table_info(stories)")}
        for column in ("media_width", "media_height"):
            if story_columns and column not in story_columns:
                conn.execute(f"ALTER TABLE stories ADD COLUMN {column}"
                             " INTEGER NOT NULL DEFAULT 0")
                conn.commit()
        if "repost_of_id" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN repost_of_id INTEGER")
            conn.commit()
        if "group_id" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN group_id INTEGER"
                " REFERENCES groups(id) ON DELETE SET NULL")
            conn.commit()
        if "duet_of_id" not in post_columns:
            conn.execute("ALTER TABLE posts ADD COLUMN duet_of_id INTEGER")
            conn.commit()
        if "duets_allowed" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN duets_allowed"
                " INTEGER NOT NULL DEFAULT 1")
            conn.commit()
        if "captions" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN captions"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "held" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN held"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if "held_reason" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN held_reason"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "edit_graph" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN edit_graph"
                " TEXT NOT NULL DEFAULT '{}'")
            conn.commit()
        if "captions_en" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN captions_en"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS edit_templates ("
            " id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,"
            " name TEXT NOT NULL, graph TEXT NOT NULL DEFAULT '{}',"
            " created_at TEXT NOT NULL)")
        template_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(edit_templates)")}
        for column, ddl in (("is_public", "INTEGER NOT NULL DEFAULT 0"),
                            ("uses", "INTEGER NOT NULL DEFAULT 0")):
            if template_columns and column not in template_columns:
                conn.execute(
                    f"ALTER TABLE edit_templates ADD COLUMN {column} {ddl}")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS trend_aggregates ("
            " tag TEXT PRIMARY KEY, uses INTEGER NOT NULL DEFAULT 0,"
            " people INTEGER NOT NULL DEFAULT 0,"
            " commenters INTEGER NOT NULL DEFAULT 0,"
            " savers INTEGER NOT NULL DEFAULT 0,"
            " score INTEGER NOT NULL DEFAULT 0,"
            " computed_at TEXT NOT NULL)")
        conn.commit()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS saved_looks ("
            " id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,"
            " name TEXT NOT NULL, config TEXT NOT NULL DEFAULT '{}',"
            " is_public INTEGER NOT NULL DEFAULT 0,"
            " uses INTEGER NOT NULL DEFAULT 0,"
            " created_at TEXT NOT NULL)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_saved_looks_user"
            " ON saved_looks(user_id)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_saved_looks_public"
            " ON saved_looks(is_public, uses)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS post_collaborators ("
            " post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,"
            " user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,"
            " invited_by INTEGER NOT NULL,"
            " status TEXT NOT NULL DEFAULT 'invited'"
            " CHECK (status IN ('invited', 'accepted')),"
            " created_at TEXT NOT NULL, responded_at TEXT,"
            " PRIMARY KEY (post_id, user_id))")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_post_collaborators_user"
            " ON post_collaborators(user_id, status)")
        conn.commit()
        edition_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(limited_editions)")}
        for column, ddl in (
                ("creator_type", "TEXT NOT NULL DEFAULT 'brand'"),
                ("limit_per_user", "INTEGER NOT NULL DEFAULT 1"),
                ("resale_cooldown_hours",
                 "INTEGER NOT NULL DEFAULT 24"),
                ("group_id", "INTEGER"),
                ("community_share_percent",
                 "INTEGER NOT NULL DEFAULT 0"),
                ("release_at", "TEXT")):
            if edition_columns and column not in edition_columns:
                conn.execute(
                    f"ALTER TABLE limited_editions ADD COLUMN {column}"
                    f" {ddl}")
        conn.commit()
        item_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(edition_items)")}
        if item_columns and "authenticity_hash" not in item_columns:
            conn.execute(
                "ALTER TABLE edition_items ADD COLUMN authenticity_hash"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        pref_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(user_prefs)")}
        for column, ddl in (
                ("quiet_start", "INTEGER NOT NULL DEFAULT 22"),
                ("quiet_end", "INTEGER NOT NULL DEFAULT 8"),
                ("tz_offset_minutes", "INTEGER NOT NULL DEFAULT 0"),
                ("push_social", "INTEGER NOT NULL DEFAULT 0"),
                ("push_daily_cap", "INTEGER NOT NULL DEFAULT 20")):
            if column not in pref_columns:
                conn.execute(
                    f"ALTER TABLE user_prefs ADD COLUMN {column} {ddl}")
        conn.commit()
        if "personalization" not in pref_columns:
            conn.execute(
                "ALTER TABLE user_prefs ADD COLUMN personalization"
                " INTEGER NOT NULL DEFAULT 1")
            conn.commit()
        report_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(reports)")}
        if "snapshot" not in report_columns:
            conn.execute(
                "ALTER TABLE reports ADD COLUMN snapshot"
                " TEXT NOT NULL DEFAULT ''")
            conn.commit()
        if "category" not in report_columns:
            conn.execute(
                "ALTER TABLE reports ADD COLUMN category"
                " TEXT NOT NULL DEFAULT 'other'")
            conn.execute(
                "ALTER TABLE reports ADD COLUMN priority"
                " INTEGER NOT NULL DEFAULT 10")
            conn.commit()
        for column, ddl in (
                ("status", "TEXT NOT NULL DEFAULT 'published'"),
                ("publish_at", "TEXT"),
                ("pinned", "INTEGER NOT NULL DEFAULT 0")):
            if column not in post_columns:
                conn.execute(
                    f"ALTER TABLE posts ADD COLUMN {column} {ddl}")
        conn.commit()
        if "audience" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN audience"
                " TEXT NOT NULL DEFAULT 'public'")
            conn.commit()
        if "ai_generated" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN ai_generated"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        token_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(api_tokens)")}
        for column, ddl in (
                ("family_id", "TEXT NOT NULL DEFAULT ''"),
                ("kind", "TEXT NOT NULL DEFAULT 'access'")):
            if token_columns and column not in token_columns:
                conn.execute(
                    f"ALTER TABLE api_tokens ADD COLUMN {column} {ddl}")
        conn.commit()
        live_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(live_sessions)")}
        if live_columns and "is_ai" not in live_columns:
            conn.execute(
                "ALTER TABLE live_sessions ADD COLUMN is_ai"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        user_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(users)")}
        for column, ddl in (
                ("age_band", "TEXT NOT NULL DEFAULT '13-15'"),
                ("is_private", "INTEGER NOT NULL DEFAULT 0"),
                ("rules_accepted_at", "TEXT"),
                ("banned_until", "TEXT"),
                ("restricted_until", "TEXT"),
                ("is_business", "INTEGER NOT NULL DEFAULT 0"),
                ("business_verified", "INTEGER NOT NULL DEFAULT 0"),
                ("business_name", "TEXT NOT NULL DEFAULT ''"),
                ("business_category", "TEXT NOT NULL DEFAULT ''"),
                ("totp_secret", "TEXT NOT NULL DEFAULT ''"),
                ("totp_enabled_at", "TEXT"),
                ("totp_last_counter", "INTEGER NOT NULL DEFAULT -1"),
                ("is_ai", "INTEGER NOT NULL DEFAULT 0"),
                ("ai_owner_id", "INTEGER"),
                ("ai_disclosure", "TEXT NOT NULL DEFAULT ''"),
                ("ai_active", "INTEGER NOT NULL DEFAULT 1"),
                ("city", "TEXT NOT NULL DEFAULT ''"),
                ("beta_tester", "INTEGER NOT NULL DEFAULT 0"),
                ("beta_wave", "INTEGER"),
                ("student_domain", "TEXT NOT NULL DEFAULT ''"),
                ("acquisition_source",
                 "TEXT NOT NULL DEFAULT 'unknown'"),
                ("is_assistant", "INTEGER NOT NULL DEFAULT 0"),
                ("username_changed_at", "TEXT")):
            if column not in user_columns:
                conn.execute(
                    f"ALTER TABLE users ADD COLUMN {column} {ddl}")
        conn.commit()
        message_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(messages)")}
        for table, additions in {
            "messages": {"quote_text": "TEXT", "forwarded_label": "TEXT",
                         "forwarded_author_id": "INTEGER REFERENCES users(id) ON DELETE SET NULL"},
            "scheduled_dms": {"quote_text": "TEXT"},
            "chat_groups": {"revision": "INTEGER NOT NULL DEFAULT 0", "kind": "TEXT NOT NULL DEFAULT 'group'"},
            "chat_group_messages": {
                "forwarded_label": "TEXT", "forwarded_author_id": "INTEGER REFERENCES users(id) ON DELETE SET NULL",
                "topic_id": "INTEGER NOT NULL DEFAULT 0", "bot_label": "TEXT",
                "reply_to_id": "INTEGER REFERENCES chat_group_messages(id) ON DELETE SET NULL",
                "quote_text": "TEXT", "edited_at": "TEXT", "pinned": "INTEGER NOT NULL DEFAULT 0"},
        }.items():
            existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
            for name, kind in additions.items():
                if name not in existing:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_topic_messages ON chat_group_messages(chat_id,topic_id,id)")
        conn.commit()
        if message_columns and "edited_at" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN edited_at TEXT")
            conn.commit()
        if message_columns and "reply_to_id" not in message_columns:
            conn.execute(
                "ALTER TABLE messages ADD COLUMN reply_to_id INTEGER")
            conn.commit()
        for table in ("messages", "scheduled_dms", "chat_group_messages"):
            conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_quote ON {table}(reply_to_id)"
                         " WHERE reply_to_id IS NOT NULL")
        if message_columns and "world_share" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN world_share INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if message_columns and "pinned" not in message_columns:
            conn.execute(
                "ALTER TABLE messages ADD COLUMN pinned"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_pinned"
            " ON messages(sender_id, recipient_id) WHERE pinned = 1")
        conn.commit()
        if "voice_name" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN voice_name TEXT")
            conn.execute(
                "ALTER TABLE messages ADD COLUMN voice_seconds"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        if message_columns and "attach_name" not in message_columns:
            conn.execute("ALTER TABLE messages ADD COLUMN attach_name TEXT")
            conn.execute("ALTER TABLE messages ADD COLUMN attach_kind TEXT")
            conn.execute("ALTER TABLE messages ADD COLUMN attach_label TEXT")
            conn.execute(
                "ALTER TABLE messages ADD COLUMN attach_size"
                " INTEGER NOT NULL DEFAULT 0")
            conn.commit()
        event_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(group_events)")}
        for column, ddl in (
                ("ends_at", "TEXT"),
                ("status", "TEXT NOT NULL DEFAULT 'open'"),
                ("winner_entry_id", "INTEGER"),
                ("finalized_at", "TEXT")):
            if event_columns and column not in event_columns:
                conn.execute(
                    f"ALTER TABLE group_events ADD COLUMN {column} {ddl}")
        conn.commit()
        counter_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(posts)")}
        if "like_count" not in counter_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN like_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "ALTER TABLE posts ADD COLUMN comment_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "UPDATE posts SET like_count = (SELECT COUNT(*) FROM likes"
                " WHERE likes.post_id = posts.id), comment_count ="
                " (SELECT COUNT(*) FROM comments"
                " WHERE comments.post_id = posts.id)")
            conn.commit()
        user_counter_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(users)")}
        if "follower_count" not in user_counter_columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN follower_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "ALTER TABLE users ADD COLUMN following_count"
                " INTEGER NOT NULL DEFAULT 0")
            conn.execute(
                "UPDATE users SET follower_count = (SELECT COUNT(*)"
                " FROM follows WHERE follows.following_id = users.id),"
                " following_count = (SELECT COUNT(*) FROM follows"
                " WHERE follows.follower_id = users.id)")
            conn.commit()
        conn.executescript("""
            CREATE TRIGGER IF NOT EXISTS trg_likes_insert
            AFTER INSERT ON likes BEGIN
                UPDATE posts SET like_count = like_count + 1
                WHERE id = NEW.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_likes_delete
            AFTER DELETE ON likes BEGIN
                UPDATE posts SET like_count = MAX(like_count - 1, 0)
                WHERE id = OLD.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_comments_insert
            AFTER INSERT ON comments BEGIN
                UPDATE posts SET comment_count = comment_count + 1
                WHERE id = NEW.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_comments_delete
            AFTER DELETE ON comments BEGIN
                UPDATE posts SET comment_count = MAX(comment_count - 1, 0)
                WHERE id = OLD.post_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_follows_insert
            AFTER INSERT ON follows BEGIN
                UPDATE users SET follower_count = follower_count + 1
                WHERE id = NEW.following_id;
                UPDATE users SET following_count = following_count + 1
                WHERE id = NEW.follower_id;
            END;
            CREATE TRIGGER IF NOT EXISTS trg_follows_delete
            AFTER DELETE ON follows BEGIN
                UPDATE users SET follower_count = MAX(follower_count - 1, 0)
                WHERE id = OLD.following_id;
                UPDATE users SET following_count = MAX(following_count - 1, 0)
                WHERE id = OLD.follower_id;
            END;
        """)
        conn.commit()
        group_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(groups)")}
        for column, ddl in (
                ("privacy", "TEXT NOT NULL DEFAULT 'public'"),
                ("rules", "TEXT NOT NULL DEFAULT ''"),
                ("language", "TEXT NOT NULL DEFAULT ''"),
                ("city", "TEXT NOT NULL DEFAULT ''"),
                ("category", "TEXT NOT NULL DEFAULT ''"),
                ("kind", "TEXT NOT NULL DEFAULT 'community'")):
            if group_columns and column not in group_columns:
                conn.execute(
                    f"ALTER TABLE groups ADD COLUMN {column} {ddl}")
        conn.commit()
        signal_cols = {row["name"] for row in conn.execute(
            "PRAGMA table_info(webrtc_signals)")}
        if signal_cols and "call_id" not in signal_cols:
            conn.execute(
                "ALTER TABLE webrtc_signals ADD COLUMN call_id INTEGER")
            conn.commit()
        signal_cols = {row["name"] for row in conn.execute(
            "PRAGMA table_info(webrtc_signals)")}
        if signal_cols and "group_call_id" not in signal_cols:
            conn.execute(
                "ALTER TABLE webrtc_signals"
                " ADD COLUMN group_call_id INTEGER")
            conn.commit()
        for table in ("group_channels", "city_events"):
            cols = {row["name"] for row in conn.execute(
                f"PRAGMA table_info({table})")}
            if cols and "price_coins" not in cols:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN price_coins"
                    " INTEGER NOT NULL DEFAULT 0")
        conn.commit()
        member_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table'"
            " AND name = 'group_members'").fetchone()
        if member_sql and "'moderator'" not in member_sql[0]:
            conn.executescript("""
                ALTER TABLE group_members RENAME TO group_members_old;
                CREATE TABLE group_members (
                    group_id INTEGER NOT NULL REFERENCES groups(id)
                        ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id)
                        ON DELETE CASCADE,
                    role TEXT NOT NULL DEFAULT 'member'
                        CHECK (role IN ('owner', 'moderator', 'member')),
                    joined_at TEXT NOT NULL,
                    PRIMARY KEY (group_id, user_id)
                );
                INSERT INTO group_members SELECT * FROM group_members_old;
                DROP TABLE group_members_old;
                CREATE INDEX IF NOT EXISTS idx_group_members_user
                    ON group_members(user_id);
            """)
            conn.commit()
        comment_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(comments)")}
        if comment_columns and "parent_id" not in comment_columns:
            conn.execute(
                "ALTER TABLE comments ADD COLUMN parent_id INTEGER"
                " REFERENCES comments(id) ON DELETE CASCADE")
            conn.commit()
        story_columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(stories)")}
        if "audience" not in story_columns:
            conn.execute(
                "ALTER TABLE stories ADD COLUMN audience"
                " TEXT NOT NULL DEFAULT 'public'")
            conn.commit()
        if "image_alt" not in post_columns:
            conn.execute(
                "ALTER TABLE posts ADD COLUMN image_alt TEXT NOT NULL DEFAULT ''")
            conn.commit()
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email"
            " ON users(email COLLATE NOCASE) WHERE email <> ''")
        conn.commit()
        # S2: ADMIN_USERNAMES більше НЕ видає права автоматично (гонка:
        # хто першим займе ім'я власника, отримав би модерацію). Імена зі
        # змінної лише резервуються від реєстрації; права видає й
        # відкликає оператор сервера: scripts/admin.py grant|revoke.
        # Бутстрап власника: акаунт, зареєстрований до ввімкнення
        # invite-режиму, не пройшов bootstrap-шлях реєстрації й лишився
        # без is_admin — у базі тоді немає жодного оператора, тож нікому
        # створити перший інвайт і бета фактично замкнена. Вихід — лише
        # за явним рішенням оператора сервера (як ALLOW_OPEN_BOOTSTRAP
        # у реєстрації): ORYSA_BOOTSTRAP_OWNER=1 в середовищі + старт.
        # Тоді, якщо адміна немає взагалі, права дістає найперший
        # реальний акаунт (власник інсталяції, найменший id). Без змінної
        # або за наявного адміна тут нічого не відбувається; подальші
        # grant/revoke — лише scripts/admin.py.
        if os.environ.get("ORYSA_BOOTSTRAP_OWNER") == "1" and not (
                conn.execute(
                    "SELECT 1 FROM users WHERE is_admin = 1").fetchone()):
            owner_row = conn.execute(
                "SELECT id FROM users WHERE is_assistant = 0"
                " ORDER BY id LIMIT 1").fetchone()
            if owner_row is not None:
                conn.execute(
                    "UPDATE users SET is_admin = 1, beta_tester = 1"
                    " WHERE id = ?", (owner_row["id"],))
                try:
                    conn.execute(
                        "INSERT INTO audit_log (user_id, action, detail,"
                        " created_at) VALUES (?, 'admin_grant', ?, ?)",
                        (owner_row["id"], "operator:bootstrap-no-admin",
                         now_iso()))
                except sqlite3.Error:
                    pass
        conn.commit()
        for post in conn.execute(
                "SELECT id, body FROM posts WHERE id NOT IN"
                " (SELECT post_id FROM post_tags)").fetchall():
            for tag in extract_hashtags(post["body"]):
                conn.execute(
                    "INSERT OR IGNORE INTO post_tags (post_id, tag) VALUES (?, ?)",
                    (post["id"], tag))
        conn.commit()
        # Бекфіл інвентаря: стартовий набір усім + поточний образ кожного,
        # щоб ніхто не втратив уже вдягнені речі.
        users = conn.execute("SELECT id, avatar_config FROM users").fetchall()
        for user in users:
            grant_items(conn, user["id"], STARTER_ITEMS, "starter")
            config = avatar_config_of(user)
            grant_items(conn, user["id"],
                        [(f, config[f]) for f in ITEM_FIELDS], "starter")
        conn.commit()
    try:
        with connect(db_path) as conn:
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_notifications_unread"
                " ON notifications(user_id) WHERE read_at IS NULL")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_comments_post_created"
                " ON comments(post_id, created_at, id)")
            for ddl in (
                "CREATE INDEX IF NOT EXISTS idx_channel_messages"
                " ON channel_messages(channel_id, id)",
                "CREATE INDEX IF NOT EXISTS idx_live_chat"
                " ON live_chat(live_id, id)",
                "CREATE INDEX IF NOT EXISTS idx_group_channels_group"
                " ON group_channels(group_id)",
                "CREATE INDEX IF NOT EXISTS idx_group_events_group"
                " ON group_events(group_id)",
                "CREATE INDEX IF NOT EXISTS idx_offers_sweep"
                " ON marketplace_offers(status, expires_at)",
                "CREATE INDEX IF NOT EXISTS idx_editions_creator"
                " ON limited_editions(creator_id)",
            ):
                conn.execute(ddl)
            conn.commit()
    except sqlite3.Error:
        pass
    # FTS5 для пошуку дописів (замість повного скану LIKE).
    try:
        with connect(db_path) as conn:
            conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS posts_fts"
                " USING fts5(body, content='posts', content_rowid='id',"
                " tokenize='unicode61')")
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS posts_fts_insert"
                " AFTER INSERT ON posts BEGIN"
                " INSERT INTO posts_fts(rowid, body)"
                " VALUES (new.id, new.body); END")
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS posts_fts_delete"
                " AFTER DELETE ON posts BEGIN"
                " INSERT INTO posts_fts(posts_fts, rowid, body)"
                " VALUES ('delete', old.id, old.body); END")
            conn.execute(
                "CREATE TRIGGER IF NOT EXISTS posts_fts_update"
                " AFTER UPDATE OF body ON posts BEGIN"
                " INSERT INTO posts_fts(posts_fts, rowid, body)"
                " VALUES ('delete', old.id, old.body);"
                " INSERT INTO posts_fts(rowid, body)"
                " VALUES (new.id, new.body); END")
            conn.execute(
                "INSERT INTO posts_fts(posts_fts) VALUES ('rebuild')")
            conn.commit()
    except sqlite3.Error:
        pass
    ensure_ai_assistant(db_path)
    # Версійні міграції (migrations.py): ідемпотентно при кожному старті.
    try:
        with connect(db_path) as conn:
            migrations.apply_migrations(conn)
    except sqlite3.Error:
        pass
    # Статистика планувальника: без ANALYZE стрічка сортує всі дописи
    # (beta-perf P0-1: 68-86 мс -> 0,11 мс на 50k дописів).
    try:
        with connect(db_path) as conn:
            conn.execute("ANALYZE")
            conn.commit()
    except sqlite3.Error:
        pass
    # Прибирання простроченого при старті (історії, сесії, токени, листи).
    try:
        upload_dir = os.environ.get(
            "UPLOAD_DIR",
            str(Path(db_path).expanduser().parent / "uploads"))
        cleanup_expired(db_path, upload_dir)
    except Exception:
        pass


def scrub_mail_tokens(conn: sqlite3.Connection,
                      token: str | None = None) -> int:
    """Прибирає живі токени з тіл листів mail_outbox (QA P1.7).

    Без token — усі листи, старші за добу або вже надіслані; з token —
    саме цей токен одразу після використання."""
    if token:
        rows = conn.execute(
            "SELECT id, body FROM mail_outbox WHERE body LIKE ?",
            (f"%{token}%",)).fetchall()
    else:
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(days=1)).isoformat(timespec="seconds")
        rows = conn.execute(
            "SELECT id, body FROM mail_outbox"
            " WHERE created_at < ? OR status = 'sent'", (cutoff,)).fetchall()
    scrubbed = 0
    for row in rows:
        body = re.sub(r"token=[A-Za-z0-9_\-]+", "token=[видалено]",
                      row["body"])
        if body != row["body"]:
            conn.execute("UPDATE mail_outbox SET body = ? WHERE id = ?",
                         (body, row["id"]))
            scrubbed += 1
    return scrubbed


BIDI_CONTROLS = dict.fromkeys(
    list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A)))


def strip_bidi(text: str) -> str:
    """Bidi-override в іменах — візуальний спуфінг; зрізаємо контролі."""
    return text.translate(BIDI_CONTROLS)


QUARANTINE_TTL_DAYS = 90


def erase_media_family(upload_dir: str, image_name: str | None) -> None:
    """Стирає все сімейство медіа: оригінал + похідні + HLS-каталог."""
    if not image_name or not MEDIA_NAME_RE.fullmatch(image_name):
        return
    upload = Path(upload_dir)
    stem = image_name[:32]
    (upload / image_name).unlink(missing_ok=True)
    for suffix in ("-270p.mp4", "-480p.mp4", "-720p.mp4",
                   "-av1.webm", ".poster.jpg"):
        (upload / f"{stem}{suffix}").unlink(missing_ok=True)
    hls_dir = upload / f"{stem}-hls"
    if hls_dir.is_dir():
        shutil.rmtree(hls_dir, ignore_errors=True)


def cleanup_expired(db_path: str, upload_dir: str) -> dict:
    """Прибирає прострочене: історії (+файли), сесії, токени, сигнали."""
    counts = {"stories": 0, "sessions": 0, "auth_tokens": 0,
              "signals": 0, "impressions": 0, "quarantine": 0}
    now = now_iso()
    with connect(db_path) as conn:
        expired = conn.execute(
            "SELECT id, image_name FROM stories WHERE expires_at <= ?",
            (now,)).fetchall()
        with conn:
            for story in expired:
                conn.execute("DELETE FROM stories WHERE id = ?",
                             (story["id"],))
                # Те саме сімейне стирання, що й ручне видалення:
                # похідні відео-історій не лишаються сиротами.
                erase_media_family(upload_dir, story["image_name"])
            counts["stories"] = len(expired)
            counts["sessions"] = conn.execute(
                "DELETE FROM sessions WHERE expires_at <= ?",
                (now,)).rowcount
            counts["auth_tokens"] = conn.execute(
                "DELETE FROM auth_tokens"
                " WHERE used_at IS NOT NULL OR expires_at <= ?",
                (now,)).rowcount
            signal_cutoff = (datetime.now(timezone.utc)
                             - timedelta(days=1)).isoformat(
                                 timespec="seconds")
            counts["signals"] = conn.execute(
                "DELETE FROM webrtc_signals WHERE delivered_at IS NOT NULL"
                " AND delivered_at < ?", (signal_cutoff,)).rowcount
            # Ретеншн показів: reco дивиться 7 днів, 30 — із запасом.
            impression_cutoff = (datetime.now(timezone.utc)
                                 - timedelta(days=30)).isoformat(
                                     timespec="seconds")
            counts["impressions"] = conn.execute(
                "DELETE FROM post_impressions WHERE created_at < ?",
                (impression_cutoff,)).rowcount
            scrub_mail_tokens(conn)
    # TTL карантину доказів: старіші за 90 днів файли стираються
    # (обидві історичні локації), щоб докази не жили вічно.
    cutoff = time.time() - QUARANTINE_TTL_DAYS * 86400
    for qdir in (Path(upload_dir) / "quarantine",
                 Path(upload_dir).parent / "quarantine-evidence"):
        if qdir.is_dir():
            for f in qdir.iterdir():
                try:
                    if f.is_file() and f.stat().st_mtime < cutoff:
                        f.unlink()
                        counts["quarantine"] += 1
                except OSError:
                    pass
    return counts


def grant_items(conn: sqlite3.Connection, user_id: int,
                items: list[tuple[str, str]], source: str) -> list[tuple[str, str]]:
    """Видає речі; повертає лише щойно отримані (не дублі)."""
    granted = []
    for field, value in items:
        if field not in ITEM_RARITY or value not in ITEM_RARITY[field]:
            continue
        cursor = conn.execute(
            "INSERT OR IGNORE INTO inventory"
            " (user_id, field, value, source, acquired_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, field, value, source, now_iso()))
        if cursor.rowcount:
            granted.append((field, value))
    return granted


SHOP_PRICES = {"rare": 100, "epic": 300, "legendary": 800}
# Каталог анімованих подарунків (60, помічник №48): ціна лише в
# зароблених монетах, автор отримує 70% — видно до надсилання.
GIFT_CATALOG = catalogs.GIFT_CATALOG
COIN_REWARDS = {"post": 5, "comment": 2, "mission": 50, "season": 100,
                "game": 5}
# Монетизаційна готовність (тестовий режим, лише зароблені монети):
# реальні платежі підключаються лише після юридичної особи/податків.
PLUS_PRICE_COINS = 500          # Orysa+ на 30 днів (тест)
COINS_PER_USD = 100            # прозорий орієнтир: 500 монет ≈ $4.99


def coins_usd(coins: int) -> str:
    """Ціна поруч із монетами: ніколи лише монети (чесність №85)."""
    return f"≈ ${coins / COINS_PER_USD:.2f}"
SEASON_PASS_PRICE_COINS = 300   # чесний сезонний пропуск (тест)
CREATOR_SHARE_PERCENT = 70      # автор отримує 70%, платформа 30%
PRICE_REFERENCE_USD = {"orysa_plus_month": 4.99, "season_pass": 7.99}


def experiment_variant(experiment: str, user_id: int,
                       variants: tuple = ("a", "b")) -> str:
    """Стабільне A/B-призначення за хешем (без трекінгу третіх сторін)."""
    digest = hashlib.sha256(f"{experiment}:{user_id}".encode()).digest()
    return variants[digest[0] % len(variants)]


def experiment_assign(conn: sqlite3.Connection, user, key: str) -> str | None:
    """Стабільне призначення з реєстру №66; None = поза експериментом.

    Неповнолітні й ШІ-персонажі ніколи не потрапляють в економічні
    експерименти; призначення фіксується один раз.
    """
    entry = experiments.REGISTRY.get(key)
    if entry is None or user is None or user["is_ai"]:
        return None
    if entry[4] and user["age_band"] != "18+":
        return None
    variant = experiment_variant(key, user["id"])
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO experiment_assignments"
            " (experiment, user_id, variant, assigned_at) VALUES (?, ?, ?, ?)",
            (key, user["id"], variant, now_iso()))
    row = conn.execute(
        "SELECT variant FROM experiment_assignments"
        " WHERE experiment = ? AND user_id = ?",
        (key, user["id"])).fetchone()
    return row[0] if row else variant
COIN_DAILY_CAPS = {"post": 25, "comment": 20, "game": 10}


def coin_balance(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute("SELECT balance FROM wallets WHERE user_id = ?",
                       (user_id,)).fetchone()
    return row[0] if row else 0


def fee_share(price: int, percent: int) -> int:
    """Комісія/роялті у відсотках від ціни: округлення ВНИЗ.

    Єдине правило округлення грошей (dir-money P0-2): відсоткові
    відрахування платформі й третім особам округлюються вниз, а весь
    залишок дістається отримувачу (автору/продавцю/власнику), тож
    сума часток завжди дорівнює ціні — жодна монета не губиться
    й не створюється округленням.
    """
    return price * percent // 100


def recipient_split(price: int, commission_percent: int) -> tuple[int, int]:
    """(частка отримувача, комісія) — отримувач тримає залишок."""
    platform_share = fee_share(price, commission_percent)
    return price - platform_share, platform_share


def creator_share(price: int, percent: int = CREATOR_SHARE_PERCENT) -> int:
    """Частка автора у відсотках, округлена ВГОРУ на його користь
    (тотожно recipient_split(price, 100 - percent)[0])."""
    return -(-price * percent // 100)


def pay_split(conn: sqlite3.Connection, buyer_id: int, recipient_id: int,
              price: int, stream: str, ref_id: int,
              commission_percent: int = 10) -> tuple[int, int]:
    """Атомарна оплата з комісією платформи (№69): 90% отримувачу.

    Викликати всередині immediate(conn). Повертає
    (частка отримувача, комісія платформи); комісія пишеться в
    platform_ledger, рух монет — у coin_transactions обох сторін.
    Округлення на користь отримувача.
    """
    recipient = conn.execute(
        "SELECT age_band, is_ai FROM users WHERE id = ?",
        (recipient_id,)).fetchone()
    if recipient is None or recipient["age_band"] != "18+" \
            or recipient["is_ai"]:
        raise _RaceLost
    recipient_share, platform_share = recipient_split(
        price, commission_percent)
    cursor = conn.execute(
        "UPDATE wallets SET balance = balance - ?"
        " WHERE user_id = ? AND balance >= ?",
        (price, buyer_id, price))
    if cursor.rowcount != 1:
        raise _RaceLost
    conn.execute(
        "INSERT INTO coin_transactions (user_id, amount, reason, ref_id,"
        " created_at) VALUES (?, ?, ?, ?, ?)",
        (buyer_id, -price, stream, ref_id, now_iso()))
    if recipient_share:
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET"
            " balance = balance + excluded.balance",
            (recipient_id, recipient_share))
        conn.execute(
            "INSERT INTO coin_transactions (user_id, amount, reason,"
            " ref_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (recipient_id, recipient_share, f"{stream}_income",
             ref_id, now_iso()))
    conn.execute(
        "INSERT INTO platform_ledger (stream, amount_coins, payer_id,"
        " recipient_id, ref_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (f"{stream}_platform", platform_share, buyer_id, recipient_id,
         ref_id, now_iso()))
    return recipient_share, platform_share


def earn_coins(conn: sqlite3.Connection, user_id: int, reason: str,
               ref_id: int | None = None) -> int:
    """Нараховує монети за активність із денним лімітом проти фарму.

    Економіка лише 18+ і не ШІ (max2-sec P1): діти монет не заробляють.
    """
    row = conn.execute(
        "SELECT age_band, is_ai FROM users WHERE id = ?",
        (user_id,)).fetchone()
    if row is None or row["age_band"] != "18+" or row["is_ai"]:
        return 0
    amount = COIN_REWARDS[reason]
    cap = COIN_DAILY_CAPS.get(reason)
    if cap is not None:
        today = now_iso()[:10]
        earned_today = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
            " WHERE user_id = ? AND reason = ? AND amount > 0"
            " AND substr(created_at, 1, 10) = ?",
            (user_id, reason, today)).fetchone()[0]
        amount = min(amount, max(0, cap - earned_today))
        if amount <= 0:
            return 0
    conn.execute(
        "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET balance = balance + excluded.balance",
        (user_id, amount))
    conn.execute(
        "INSERT INTO coin_transactions"
        " (user_id, amount, reason, ref_id, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, reason, ref_id, now_iso()))
    return amount


ANALYTICS_EVENTS = {
    "account_created", "age_gate_passed", "avatar_created",
    "look_changed", "onboarding_step", "post_created",
    "post_impression", "video_completion", "meaningful_action",
    "feed_less", "feed_more", "item_tried", "item_acquired",
    "item_equipped", "marketplace_listing", "marketplace_sale",
    "gift_sent", "subscription_started", "subscription_cancelled",
    "report_filed", "moderation_action", "session_start",
    "session_end", "satisfaction_prompt",
}


def record_event(conn: sqlite3.Connection, user_id: int | None,
                 event: str, props: dict | None = None,
                 dedupe_key: str | None = None) -> None:
    """Подія аналітики першої сторони (помічник №17).

    Лише категорії/бакети, жодного вмісту. Неповнолітніх не профілюємо:
    для них події не пишуться взагалі. Дедуплікація — за dedupe_key.
    """
    if event not in ANALYTICS_EVENTS:
        return
    if user_id is not None:
        row = conn.execute(
            "SELECT age_band, is_admin FROM users WHERE id = ?",
            (user_id,)).fetchone()
        if row is None or row["age_band"] != "18+" or row["is_admin"]:
            return
    safe_props = {
        str(k)[:40]: (v if isinstance(v, (int, float, bool))
                      else str(v)[:60])
        for k, v in (props or {}).items()}
    conn.execute(
        "INSERT OR IGNORE INTO analytics_events"
        " (user_id, event, props_json, dedupe_key, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, event, json.dumps(safe_props), dedupe_key, now_iso()))


def clawback_coins(conn: sqlite3.Connection, user_id: int, reason: str,
                   ref_id: int) -> int:
    """Відкочує монети за видалений допис/коментар (анти-фарм QA P1.5).

    Повертає суму відкату; баланс не йде нижче нуля, повторний відкат
    того самого об'єкта неможливий (маркер reason+'_delete')."""
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
        " WHERE user_id = ? AND reason = ? AND ref_id = ? AND amount > 0",
        (user_id, reason, ref_id)).fetchone()
    earned = row[0] if row else 0
    if not earned:
        return 0
    already = conn.execute(
        "SELECT 1 FROM coin_transactions WHERE user_id = ?"
        " AND reason = ? AND ref_id = ?",
        (user_id, f"{reason}_delete", ref_id)).fetchone()
    if already:
        return 0
    balance = coin_balance(conn, user_id)
    amount = min(earned, balance)
    if amount > 0:
        conn.execute(
            "UPDATE wallets SET balance = balance - ? WHERE user_id = ?",
            (amount, user_id))
    conn.execute(
        "INSERT INTO coin_transactions"
        " (user_id, amount, reason, ref_id, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, -amount, f"{reason}_delete", ref_id, now_iso()))
    return amount


def reconcile_resale(conn: sqlite3.Connection, sale) -> None:
    """Reconcile the seller's wearable rights inside the ownership transfer."""
    uid, field, value = sale["seller_id"], sale["field"], sale["value"]
    if conn.execute(
            "SELECT 1 FROM edition_items i JOIN limited_editions e ON e.id = i.edition_id"
            " WHERE i.owner_id = ? AND e.field = ? AND e.value = ? LIMIT 1",
            (uid, field, value)).fetchone():
        return
    # grant_items uses INSERT OR IGNORE. An older shop, gift or starter
    # entitlement for this design survives the sale of its numbered copy.
    removed = conn.execute(
        "DELETE FROM inventory WHERE user_id = ? AND field = ? AND value = ?"
        " AND source IN ('limited_edition', 'marketplace', 'phygital')",
        (uid, field, value))
    if not removed.rowcount or field not in ITEM_FIELDS:
        return
    reset_equipped_item(conn, uid, field, value)


def reset_equipped_item(conn: sqlite3.Connection, uid: int, field: str, value: str) -> None:
    """Use the latest outfit, not the snapshot from before the write lock."""
    row = conn.execute("SELECT avatar_config FROM users WHERE id = ?", (uid,)).fetchone()
    config = avatar_config_of(row)
    if config.get(field) == value:
        config[field] = DEFAULT_AVATAR[field]
        conn.execute("UPDATE users SET avatar_config = ? WHERE id = ?",
                     (json.dumps(config), uid))


# Independent of wearable slots. These objects do not enter outfit saves,
# mission crates, resale, or transfers. They share the account inventory.
WORLD_DECOR = {
    "alba": ("Альба", "Alba", 60),
    "siena": ("Сієна", "Siena", 80),
    "jade": ("Нефрит", "Jade", 100),
}
WORLD_SPIN = (5, 10, 15, 20)
WORLD_CARE = 5


# Pet equipment never enters the avatar, gift or resale pools. Only the
# starting look is free. Routes grant permission to buy, never ownership.
PET_WARDROBES = {
    "miso": [
        dict(id="natural", ua="Рідна масть", en="Natural", tier="common"),
        dict(id="moon", ua="Срібний місяць", en="Silver Moon", tier="rare", price=300),
        dict(id="lantern", ua="Світлячок", en="Firefly", tier="epic", price=800),
        dict(id="aurora", ua="Аврора", en="Aurora", tier="legendary", price=1800),
        dict(id="amber", ua="Бурштин", en="Amber", tier="rare", kind="coat", price=150),
        dict(id="chestnut", ua="Каштан", en="Chestnut", tier="rare", kind="coat", price=200),
        dict(id="silver", ua="Срібло", en="Silver", tier="rare", kind="coat", price=250),
        dict(id="opal", ua="Опал", en="Opal", tier="epic", kind="coat", price=400),
        dict(id="lagoon", ua="Лагуна", en="Lagoon", tier="epic", kind="coat", price=500, routes=5),
        dict(id="ember", ua="Жар-птиця", en="Firebird", tier="epic", kind="coat", price=850, routes=12),
        dict(id="nebula", ua="Туманність", en="Nebula", tier="legendary", kind="coat", price=1200, routes=30),
    ],
}
PET_PRODUCTS = {pet + ":" + item["id"]: item for pet, items in PET_WARDROBES.items()
                for item in items if item.get("price")}
PET_SHOP = {sku: (item["ua"], item["en"], item["price"]) for sku, item in PET_PRODUCTS.items()}


def pet_wardrobes(conn, uid):
    purchased = {r[0] for r in conn.execute(
        "SELECT value FROM inventory WHERE user_id=? AND field='pet_outfit' AND source='shop'", (uid,))}
    worn = {r["pet"]: r for r in conn.execute(
        "SELECT * FROM world_pet_wear WHERE user_id=?", (uid,))}
    goals = dict(conn.execute("SELECT pet,outfit FROM world_pet_goals WHERE user_id=?", (uid,)))
    result = {}
    for pet, catalog in PET_WARDROBES.items():
        saved = worn.get(pet)
        items = []
        active = catalog[0]["id"]
        for look in catalog:
            owned = look is catalog[0] or pet + ":" + look["id"] in purchased
            items.append(dict(look, owned=owned))
            if owned and saved and saved["outfit"] == look["id"]:
                active = look["id"]
        goal = next((i["id"] for i in items if not i["owned"] and i["id"] == goals.get(pet)), "")
        result[pet] = dict(items=items, equipped=active, goal=goal, revision=saved["revision"] if saved else 0)
    return result


def wear_pet_outfit(conn, uid, state, data):
    pet = data.get("pet")
    wardrobe = state["wardrobes"].get(pet) if isinstance(pet, str) else None
    key = data.get("value")
    if not wardrobe or not any(i["id"] == key and i["owned"] for i in wardrobe["items"]):
        return None
    if type(data.get("revision")) is not int or data["revision"] != wardrobe["revision"]:
        return dict(state, ok=True, stale=True)
    if key != wardrobe["equipped"]:
        wardrobe["equipped"] = key
        wardrobe["revision"] += 1
        conn.execute(
            "INSERT INTO world_pet_wear(user_id,pet,outfit,revision) VALUES(?,?,?,?)"
            " ON CONFLICT(user_id,pet) DO UPDATE SET outfit=excluded.outfit,revision=excluded.revision",
            (uid, pet, key, wardrobe["revision"]))
    return dict(state, ok=True)


# Non-transferable character experience. Rounds run on the device, just
# like ball play. The server owns the order, UTC reset and fixed daily cap.
JOURNEY_GOALS = {"express": (8, 15), "meadow": (5, 10), "bay": (5, 9)}
JOURNEY_XP = (20, 30, 50, 10, 15, 25)


# These account-bound items are unlocked by cumulative XP, including XP
# earned before the collection launched. No purchase, resale, or case pool.
JOURNEY_AWARDS = (
    ("tide", "decor", 20, "Сфера припливу", "Tide sphere"),
    ("surf", "wear", 100, "Світшот «Прибій»", "Surf sweatshirt"),
    ("solar", "decor", 150, "Сонячний лотос", "Solar lotus"),
    ("racer", "wear", 300, "Куртка «Апекс»", "Apex jacket"),
    ("moon", "decor", 500, "Місячна орбіта", "Moon orbit"),
    ("dusk", "wear", 1000, "Куртка «Затемнення»", "Eclipse jacket"),
)


def journey_state(conn, uid, day):
    row = conn.execute("SELECT * FROM world_journey WHERE user_id=?", (uid,)).fetchone()
    step = row["step"] if row and row["day"] == day else 0
    xp = row["xp"] if row else 0
    elapsed = (datetime.fromisoformat(day) - datetime.fromisoformat(row["first_day"])).days if row else 0
    order = list(JOURNEY_GOALS)
    offset = elapsed % len(order)
    order = order[offset:] + order[:offset]
    lap = int(step >= 3)
    if lap:
        order = order[::-1]
        order = order[1:] + order[:1]  # switch games across the lap boundary
    # Seven target patterns combined with three orders give 21 daily routes.
    # Anchor both to the first successful stage, not the date of registration.
    extra = ((0, 0, 0), (1, 0, 2), (0, 2, 1), (2, 1, 0),
             (0, 1, 1), (2, 0, 1), (1, 2, 0))[elapsed % 7]
    stages = [dict(game=game, goal=JOURNEY_GOALS[game][lap]+extra[i], xp=JOURNEY_XP[3*lap+i])
              for i, game in enumerate(order)]
    equipped = conn.execute("SELECT wear,'' AS fur,revision FROM world_awards WHERE user_id=?", (uid,)).fetchone()
    items = [dict(key=k, slot=slot, need=target, ua=ua, en=en, owned=xp >= target)
             for k, slot, target, ua, en in JOURNEY_AWARDS]
    return dict(step=step, xp=xp, level=1+xp//100, routes=row["routes"] if row else 0,
                awards=items, equipped=dict(equipped) if equipped else dict(wear="", fur="", revision=0),
                stages=stages)


def advance_journey(conn, uid, day, journey, data):
    step = journey["step"]
    if (step >= 6 or type(data.get("step")) is not int or data["step"] != step):
        return 0
    stage = journey["stages"][step % 3]
    if (data.get("game") != stage["game"] or type(data.get("goal")) is not int
            or data["goal"] != stage["goal"]):
        return 0
    conn.execute(
        "INSERT INTO world_journey(user_id,first_day,day,step,xp,routes) VALUES(?,?,?,?,?,?)"
        " ON CONFLICT(user_id) DO UPDATE SET day=excluded.day,step=excluded.step,"
        " xp=excluded.xp,routes=excluded.routes",
        (uid, day, day, step+1, journey["xp"]+stage["xp"], journey["routes"]+int(step in (2, 5))))
    return stage["xp"]


# Server-owned companions. UI labels and traits cannot be supplied by clients.
COMPANIONS = {
    "miso": ("Місо", "Miso", (50, 50, 50)),
    "luna": ("Луна", "Luna", (42, 78, 59)),
    "leo": ("Лео", "Leo", (80, 39, 55)),
    "dachshund": ("Бруно", "Bruno", (85, 45, 70)),
}
COMPANION_ACTIONS = ("switch_companion", "journey", "feed", "play", "sleep",
                     "wake", "snack", "fetch", "bath", "heal")
COMPANION_CARE = {"care_feed": "fed", "care_snack": "fed", "care_play": "played",
                  "care_fetch": "played", "care_bath": "washed"}


def _companion_row(conn, uid, companion):
    if companion == "miso":
        return conn.execute("SELECT * FROM world_miso WHERE user_id=?", (uid,)).fetchone()
    return conn.execute("SELECT * FROM world_companion_pets WHERE user_id=? AND companion=?",
                        (uid, companion)).fetchone()


def _journal_cursor(conn, uid, companion):
    if companion == "miso":
        row = conn.execute("SELECT generated_until FROM world_miso_journal_meta WHERE user_id=?",
                           (uid,)).fetchone()
    else:
        row = conn.execute("SELECT generated_until FROM world_companion_pets"
                           " WHERE user_id=? AND companion=?", (uid, companion)).fetchone()
    return row["generated_until"] if row is not None else None


def _companion_progress(conn, uid, companion, day):
    """The first switch freezes Miso's previous account progress as his own."""
    row = conn.execute("SELECT * FROM world_companion_care WHERE user_id=? AND companion=?",
                       (uid, companion)).fetchone()
    care = dict(fed=False, played=False, washed=False)
    if row:
        if row["day"] == day:
            care = {k: bool(row[k]) for k in care}
        return care, row["days"], row["xp"]
    if companion != "miso":
        return care, 0, 0
    # Pre-companion accounts may have accrued years of progress. Never infer
    # their completed days or XP from the limited journal history.
    daily = conn.execute("SELECT * FROM world_daily WHERE user_id=?", (uid,)).fetchone()
    journey = conn.execute("SELECT xp FROM world_journey WHERE user_id=?", (uid,)).fetchone()
    if day:
        if daily and daily["day"] == day:
            care.update(fed=bool(daily["fed"]), played=bool(daily["played"]))
        start = int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
        for event in conn.execute(
                "SELECT kind FROM world_miso_journal WHERE user_id=? AND companion='miso'"
                " AND source='care' AND at>=? AND at<?", (uid, start, start + 86400)):
            key = COMPANION_CARE.get(event["kind"])
            if key:
                care[key] = True
    return care, daily["care_days"] if daily else 0, journey["xp"] if journey else 0


def _companion_list(conn, uid, day, current, stamp):
    # Reading the picker must not adopt a cat, advance its journal or consume
    # a welcome/celebration. A single indexed lookup per table is enough
    # to avoid suggesting activities for a sleeping companion.
    asleep = {row[0] for row in conn.execute(
        "SELECT 'miso' FROM world_miso WHERE user_id=? AND sleep_until>?"
        " UNION ALL SELECT companion FROM world_companion_pets WHERE user_id=? AND sleep_until>?",
        (uid, stamp, uid, stamp))}
    results = []
    for key, (ua, en, _) in COMPANIONS.items():
        if key == current["id"]:
            care, days = current["care"], current["friendship"]["days"]
        else:
            care, days, _ = _companion_progress(conn, uid, key, day)
        results.append(dict(id=key, ua=ua, en=en, care=care, days=days, done=sum(care.values()),
                            sleeping=key in asleep))
    return results


def _save_companion_progress(conn, uid, pet, day, event=None, gained=0):
    care = pet["care"].copy()
    days = pet["friendship"]["days"]
    xp = pet["friendship"]["score"] - days * MISO_CARE_DAY_SCORE
    key = COMPANION_CARE.get(event)
    if key and not care[key]:
        care[key] = True
        if key in ("fed", "played") and care["fed"] and care["played"]:
            days += 1
    # The retired loved column is NOT NULL in existing databases. Give
    # new rows a neutral value without overwriting previous entries.
    conn.execute(
        "INSERT INTO world_companion_care(user_id,companion,day,fed,played,washed,loved,days,xp)"
        " VALUES(?,?,?,?,?,?,0,?,?) ON CONFLICT(user_id,companion) DO UPDATE SET"
        " day=excluded.day,fed=excluded.fed,played=excluded.played,washed=excluded.washed,"
        " days=excluded.days,xp=excluded.xp",
        (uid, pet["id"], day, care["fed"], care["played"], care["washed"],
         days, xp + gained))


def _switch_companion(conn, uid, state, target, stamp):
    if not isinstance(target, str) or target not in COMPANIONS:
        return None
    if target == state["companion"]:
        return dict(state, ok=True, earned=0, gained=0, replay=True)
    if not state["companionRevision"]:
        # Snapshot Miso before any other pet can earn account rewards.
        _save_companion_progress(conn, uid, state["pet"], state["day"])
    if target != "miso":
        conn.execute(
            "INSERT INTO world_companion_pets(user_id,companion,char_play,char_calm,char_bond,"
            " updated_at,generated_until) VALUES(?,?,?,?,?,?,?)"
            " ON CONFLICT(user_id,companion) DO NOTHING",
            (uid, target, *COMPANIONS[target][2], stamp, stamp))
    conn.execute(
        "INSERT INTO world_companion_selection(user_id,companion,revision) VALUES(?,?,1)"
        " ON CONFLICT(user_id) DO UPDATE SET companion=excluded.companion,revision=revision+1",
        (uid, target))
    return dict(daily_state(conn, uid, state["day"], stamp), ok=True, earned=0, gained=0)


def _companion_seed(uid, companion):
    # Retain Miso's deterministic timeline across upgrades.
    return uid if companion == "miso" else f"{uid}:{companion}"


def miso_wish(food, energy, mood, clean, rest, health=100):
    # One active wish, derived only from the server-side needs in miso_state.
    # Every surface (room, journal, notifications, guests) reads the wish from
    # here, so the pet never asks for two things at once or contradicts itself.
    # Trust is earned through ordinary daily care. A content pet has
    # no urgent action, so the UI can offer the next daily activity.
    if rest:
        return dict(kind="sleeping", action=None,
                    ua="Місо спить", en="Miso is sleeping")
    if health < 60:
        return dict(kind="heal", action="heal",
                    ua="Місо прихворів — треба теплий чай і ковдру",
                    en="Miso feels unwell — time for warm tea and a blanket")
    if food < 45:
        return dict(kind="eat", action="feed",
                    ua="Місо хоче їсти", en="Miso wants a snack")
    if energy < 30:
        return dict(kind="sleep", action="sleep",
                    ua="Місо хоче подрімати", en="Miso wants a nap")
    if clean < 45:
        return dict(kind="bath", action="bath",
                    ua="Місо хоче купатись", en="Miso wants a bath")
    if mood < 55:
        return dict(kind="play", action="play",
                    ua="Місо хоче гратися", en="Miso wants to play")
    return dict(kind="content", action=None,
                ua="Місо муркоче", en="Miso is purring")


# ---------------------------------------------------------------------------
# Ріст і характер Місо (Етап 4, дії 8-9).
#
# Стадії життя за брифом прив'язані до рівнів: малюк 1-4, юніор 5-9,
# дорослий 10-19, мудрий 20+ (далі не старіє й не слабшає). Рівень тут —
# не лише XP подорожі: score = xp + 25 * дні догляду, тож щоденна турбота
# теж рухає ріст, а рівень стадії = 1 + score // 100 (як рівень подорожі
# від XP). Наявні акаунти нічого не втрачають і нікуди не «стрибають»
# заднім числом: стадія чесно виводиться з їхнього фактичного прогресу,
# а перший daily_state мовчки фіксує її в stage_seen як базову — свято
# й запис у журналі бувають лише за переходи ПІСЛЯ цього моменту.
#
# Характер — три осі (грайливість, спокій, прив'язаність), 5..95,
# нейтраль 50. Кожна дія догляду зсуває свою вісь угору, а дві інші —
# на крок униз, тож характер — це саме СТИЛЬ догляду, а не сума балів:
# усі три осі одночасно максимальними не бувають. Без догляду осі дуже
# повільно (1/добу) повертаються до нейтралі. Вплив на життя — легкий і
# лише всередині спільного детермінованого ядра: грайливий (play >= 65)
# частіше обирає гру м'ячиком замість вікна/мрій, спокійний (calm >= 65)
# іноді міняє гру на дрімоту; той самий генератор годує і журнал, і
# pet.activity, тож екран і журнал не розходяться.
# ---------------------------------------------------------------------------
MISO_STAGES = (
    ("baby", "Малюк", "Baby", 1),
    ("junior", "Юніор", "Junior", 5),
    ("adult", "Дорослий", "Adult", 10),
    ("wise", "Мудрий", "Wise", 20),
)
MISO_STAGE_INDEX = {kind: i for i, (kind, *_rest) in enumerate(MISO_STAGES)}
MISO_CARE_DAY_SCORE = 25


def miso_stage(conn, uid, companion="miso"):
    _, days, xp = _companion_progress(conn, uid, companion, None)
    return _growth_stage(days, xp)


def _growth_stage(days, xp):
    score = xp + MISO_CARE_DAY_SCORE * days
    level = 1 + score // 100
    idx = 0
    for i, (_kind, _ua, _en, min_level) in enumerate(MISO_STAGES):
        if level >= min_level:
            idx = i
    kind, ua, en, _min_level = MISO_STAGES[idx]
    if idx + 1 < len(MISO_STAGES):
        next_kind, next_ua, next_en, next_level = MISO_STAGES[idx + 1]
        floor_score = (MISO_STAGES[idx][3] - 1) * 100
        next_score = (next_level - 1) * 100
        progress = round((score - floor_score) / (next_score - floor_score), 3)
        nxt = dict(kind=next_kind, ua=next_ua, en=next_en)
    else:
        progress, nxt = 1.0, None  # Мудрий далі не старіє.
    return dict(kind=kind, ua=ua, en=en, level=level, score=score,
                progress=progress, next=nxt, celebration=False)


def _miso_character_axes(row, stamp):
    """Осі характеру на момент stamp: збережені значення, повільно
    (1 за добу) підтягнуті до нейтралі 50 від останньої дії догляду."""
    if not row:
        return 50, 50, 50
    days = max(0, (stamp - row["updated_at"]) // 86400)

    def __init__(self) -> None:
        self._events: dict[str, deque] = {}
        self._lock = threading.Lock()

    def _show_experimental(self) -> bool:
        """Return False when experimental features should be hidden (beta mode)."""
        return not HIDE_EXPERIMENTAL

    def _method_not_allowed(self) -> None:
        self._send_html(
            "<!DOCTYPE html><html lang=\"uk\"><meta charset=\"utf-8\">"
            "<title>405</title><h1>Метод не підтримується</h1>",
            HTTPStatus.METHOD_NOT_ALLOWED,
            [("Allow", "GET, HEAD, POST, PUT, DELETE")])

    do_PATCH = do_OPTIONS = do_TRACE = _method_not_allowed

    def _dispatch(self, method: str) -> None:
        self._req_start = time.perf_counter()
        # HTTP/1.1 may carry a different session, cookie or language next time.
        self._viewer_id = None
        self._lang_memo = None
        self._news_embeds = self._channel_thumbs = False
        self._radio_view = self._radio_page = False
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        self.query = parse_qs(parsed.query)
        try:
            self._route(method, path)
            if os.environ.get("ORYSA_JSON_LOG"):
                print(json.dumps({"method": method, "path": path}),
                      flush=True)
        except _BadRequest:
            try:
                self._error("Некоректний запит.", HTTPStatus.BAD_REQUEST)
            except Exception:
                pass
        except _TooLarge:
            try:
                self._error("Запит завеликий.",
                            HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            except Exception:
                pass
        except (BrokenPipeError, TimeoutError, ConnectionResetError):
            pass
        except Exception:  # не показуємо користувачу внутрішні деталі
            import traceback
            duration = int((time.perf_counter() - getattr(self, "_req_start", time.perf_counter())) * 1000)
            print(f"[ERROR] {method} {path} crashed after {duration}ms", flush=True)
            traceback.print_exc()
            try:
                self._send_html(self._page("Помилка", "<h1>Щось пішло не так</h1>"
                                               "<p>Спробуйте ще раз трохи пізніше.</p>"
                                               '<p><a class="btn btn-primary" href="">'
                                               "Спробувати ще раз</a> "
                                               '<a class="btn" href="/">На головну</a></p>'),
                                HTTPStatus.INTERNAL_SERVER_ERROR)
            except Exception:
                try:  # рендер впав — чесна мінімальна 500, не обрив
                    self._send_html(
                        "<!DOCTYPE html><html lang=\"uk\"><meta charset=\"utf-8\">"
                        "<title>Помилка</title><h1>Щось пішло не так</h1>"
                        "<p>Спробуйте ще раз трохи пізніше.</p>",
                        HTTPStatus.INTERNAL_SERVER_ERROR)
                except Exception:
                    pass

    def _route(self, method: str, path: str) -> None:
        # Try the cleaner router first
        if router.match(method, path, self):
            return
        self._profile_pictures = {}
        self._radio_page = False
        self._radio_view = False
        self._community_audio = ""
        self._chat_until = 0
        self._chat_closed = False
        if method == "POST" and (lock := re.fullmatch(r"/messages/lock/(password|options|passkey|close)", path)):
            return self.action_chat_lock(lock[1])
        if self._chat_guard(method, path):
            return
        if method in ("GET", "POST") and (m := re.fullmatch(r"/live/([0-9]{1,18})/guests", path)):
            return live_guests.handle(self, int(m[1]), method, connect, immediate)
        if method in ("GET", "POST") and (m := re.fullmatch(r"/live/([0-9]{1,18})/gifts", path)):
            if method == "GET":
                return live_gifts.read(self, int(m[1]), connect)
            return live_gifts.send(self, int(m[1]), immediate)
        if method == "POST" and path in ("/settings/profile-photo", "/settings/profile-photo/remove"):
            return self.action_profile_photo(path.endswith("/remove"))
        if method == "GET" and (photo := re.fullmatch(r"/profile-photo/([a-f0-9]{32})[.]jpg", path)):
            return self.serve_profile_photo(photo[1])
        portrait = {
            ("GET", "/api/personal-avatar"): "info",
            ("GET", "/api/personal-avatar/file"): "file",
            ("POST", "/api/personal-avatar"): "save",
            ("POST", "/api/personal-avatar/view"): "view",
            ("POST", "/api/personal-avatar/clear"): "clear",
        }.get((method, path))
        if portrait:
            return self.api_personal_avatar(portrait)
        routes_get = {
            "/api/watch/friends": self.api_watch_friends,
            "/": self.page_feed,
            "/login": self.page_login,
            "/register": self.page_register,
            "/people": self.page_people,
            "/connections": self.page_connections,
            "/groups": self.page_groups,
            "/city": self.page_city,
            "/messages": self.page_messages,
            "/play": (self.page_practice if self._show_experimental() else self.page_feed),
            "/notifications": self.page_notifications,
            "/watch": self.page_watch,
            "/collections": self.page_collections,
            "/missions": self.page_missions,
            "/moderation": self.page_moderation,
            "/search": self.page_search,
            "/trending": self.page_trending,
            "/settings": self.page_settings,
            "/welcome": self.page_welcome,
            "/install": self.page_install,
            "/saved": self.page_saved,
            "/drafts": self.page_drafts,
            "/analytics": self.page_analytics,
            "/owner/metrics": self.page_owner_metrics,
            "/owner/finance": self.page_owner_finance,
            "/owner/experiments": self.page_owner_experiments,
            "/wallet": self.page_wallet,
            "/rules": self.page_rules,
            "/beta": self.page_beta,
            "/referrals": self.page_referrals,
            "/trust": self.page_trust,
            "/help": self.page_help,
            "/pricing": self.page_pricing,
            "/marketplace": self.page_marketplace,
            "/designer": self.page_designer,
            "/brand/products": self.page_brand_products,
            "/brand": self.page_brand_cabinet,
            "/brand/report.json": self.api_brand_report,
            "/registry": self.page_registry,
            "/push/vapid-public-key": self.api_vapid_public_key,
            "/shop": self.page_shop,
            "/shop/runway": self.page_runway,
            "/live": self.page_live_list,
            "/live/signal": self.api_live_signal_poll,
            "/calls/incoming": self.api_calls_incoming,
            "/api/poll": self.api_poll,
            "/api/discovery": self.api_discovery,
            "/api/radio": self.api_radio,
            "/api/radio/library": self.api_radio_library,
            "/api/events": self.api_events,
            "/api/arena": self.api_arena,
            "/calls/signal": self.api_call_signal_poll,
            "/offline": self.page_offline,
            "/forgot-password": self.page_forgot_password,
            "/reset-password": self.page_reset_password,
            "/verify-email": self.page_verify_email,
            "/season": self.page_season,
            "/me": self.page_my_profile,
            "/model": self.page_model,
            "/avatar": self.page_avatar,
            "/tryon": self.page_tryon,
            "/photo3d": self.page_photo3d,
            "/games": self.page_games,
            "/studio": self.page_studio,
            "/looks": self.page_looks,
            "/ai": self.page_ai_characters,
            "/migrate": self.page_migrate,
            "/health": self.health,
            "/version": self.version,
            "/ready": self.ready,
            "/oembed": self.api_oembed,
            "/api/feed": self.api_feed,
            "/api/feed/updates": self.api_feed_updates,
            "/api/v1/feed": self.api_v1_feed,
            "/api/v1/me": self.api_v1_me,
            "/api/v1/notifications": self.api_v1_notifications,
            "/api/v1/search": self.api_v1_search,
            "/api/v1/trends": self.api_v1_trends,
            "/api/v1/communities": self.api_v1_communities,
            "/api/v1/config": self.api_v1_config,
            "/api/v1/catalog/avatar": self.api_v1_catalog_avatar,
            "/api/v1/catalog/gifts": self.api_v1_catalog_gifts,
            "/api/v1/me/wallet": self.api_v1_wallet,
            "/api/v1/me/bookmarks": self.api_v1_bookmarks,
            "/api/v1/brands/me/analytics": self.api_v1_brand_analytics,
            "/api/v1/brands/me/products": self.api_v1_brand_products,
            "/api/search/suggest": self.api_search_suggest,
            "/api/username-available": self.api_username_available,
            "/feed.xml": self.page_rss,
            "/api/users": self.api_users,
        }
        if method == "GET" and path in routes_get:
            routes_get[path]()
            return
        if (method, path) in (("GET", "/api/v1/bot/updates"), ("POST", "/api/v1/bot/reply")):
            return self.group_bot_api(method == "POST")
        if method == "GET" and path == "/sw.js":
            self.serve_static("sw.js")
            return
        if method == "GET" and path.startswith("/static/"):
            self.serve_static(path[len("/static/"):])
            return
        if method == "GET" and path.startswith("/media/"):
            self.serve_media(path[len("/media/"):])
            return
        m = re.fullmatch(r"/help/([a-z0-9-]+)", path)
        if method == "GET" and m:
            self.page_help_article(m.group(1))
            return
        if method == "POST" and path == "/help/contact":
            self.action_help_contact()
            return
        if method == "POST" and path == "/owner/marketing-spend":
            self.action_marketing_spend()
            return
        if method == "POST" and path == "/beta/apply":
            self.action_beta_apply()
            return
        if method == "POST" and path in (
                "/beta/invites", "/beta/redeem", "/beta/feedback",
                "/beta/invites/revoke", "/beta/applications/status"):
            {"invites": self.action_beta_create_invite,
             "redeem": self.action_beta_redeem,
             "revoke": self.action_beta_revoke_invite,
             "status": self.action_beta_application_status,
             "feedback": self.action_beta_feedback}[path.rsplit("/", 1)[1]]()
            return
        m = re.fullmatch(r"/gift/([A-Za-z0-9_-]{20,80})", path)
        if method == "GET" and m:
            self.page_gift_ticket(m.group(1))
            return
        m = re.fullmatch(r"/looks/(\d+)", path)
        if method == "GET" and m:
            self.page_look(int(m.group(1)))
            return
        if method == "GET" and path == "/calls":
            self.page_calls_history()
            return
        m = re.fullmatch(r"/calls/(\d+)", path)
        if method == "GET" and m:
            self.api_call_status(int(m.group(1)))
            return
        m = re.fullmatch(r"/calls/([^/]+)", path)
        if method == "GET" and m:
            self.page_call(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/live/([^/]+)", path)
        if method == "GET" and m:
            self.page_live_room(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/stories/([^/]+)", path)
        if method == "GET" and m:
            self.page_stories(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/theme/(dark|light|system|[a-z]+)", path)
        if method == "GET" and m:
            self.action_theme(m.group(1))
            return
        m = re.fullmatch(r"/language/([A-Za-z-]{2,10})", path)
        if method == "GET" and m:
            self.action_language_cookie(m.group(1))
            return
        m = re.fullmatch(r"/api/v1/users/([^/]+)/posts", path)
        if method == "GET" and m:
            self.api_v1_user_posts(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/api/v1/users/([^/]+)", path)
        if method == "GET" and m:
            self.api_v1_user(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)", path)
        if method == "GET" and m:
            self.api_v1_post(parse_public_id("post", m.group(1)) or 0)
            return
        m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/comments", path)
        if method == "GET" and m:
            self.api_v1_comments(parse_public_id("post", m.group(1)) or 0)
            return
        m = re.fullmatch(r"/api/v1/communities/([^/]+)", path)
        if method == "GET" and m:
            self.api_v1_community(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/api/v1/media/uploads/([a-f0-9]{32})", path)
        if method == "GET" and m:
            self.api_v1_media_status(m.group(1))
            return
        m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)/call", path)
        if method == "GET" and m:
            self.page_group_call(
                unquote(m.group(1)).lower(), int(m.group(2)))
            return
        m = re.fullmatch(r"/group-calls/(\d+)", path)
        if method == "GET" and m:
            self.api_group_call_state(int(m.group(1)))
            return
        m = re.fullmatch(r"/group-calls/(\d+)/signal", path)
        if method == "GET" and m:
            self.api_group_call_signal_poll(int(m.group(1)))
            return
        m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)", path)
        if method == "GET" and m:
            self.page_group_channel(unquote(m.group(1)).lower(), int(m.group(2)))
            return
        m = re.fullmatch(r"/groups/([^/]+)", path)
        if method == "GET" and m:
            self.page_group(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/u/([^/]+)", path)
        if method == "GET" and m:
            self._redirect(f"/profile/{quote(unquote(m.group(1)).lower())}")
            return
        m = re.fullmatch(r"/card/([^/]+)\.svg", path)
        if method == "GET" and m:
            return self.outfit_card_svg(unquote(m.group(1)))
        m = re.fullmatch(r"/card/([^/]+)", path)
        if method == "GET" and m:
            return self.page_outfit_card(unquote(m.group(1)))
        m = re.fullmatch(r"/profile/([^/]+)", path)
        if method == "GET" and m:
            self.page_profile(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/tags/([^/]+)", path)
        if method == "GET" and m:
            self.page_tag(unquote(m.group(1)).lower())
            return
        m = re.fullmatch(r"/posts/(\d+)/comments", path)
        if method == "GET" and m:
            self.page_post_comments(int(m.group(1)))
            return
        m = re.fullmatch(r"/posts/(\d+)/captions\.vtt", path)
        if method == "GET" and m:
            self.serve_captions(int(m.group(1)))
            return
        m = re.fullmatch(r"/voice/(\d+)", path)
        if method == "GET" and m:
            self.serve_voice(int(m.group(1)))
            return
        m = re.fullmatch(r"/attach/(\d+)", path)
        if method == "GET" and m:
            self.serve_attach(int(m.group(1)))
            return
        m = re.fullmatch(r"/chats/(\d+)", path)
        if method == "GET" and m:
            self.page_group_chat(int(m.group(1)))
            return
        m = re.fullmatch(r"/messages/([a-zA-Z0-9_]{3,30})/secret(/state)?", path)
        if method == "GET" and m:
            return self.secret_conversation(m[1].lower(), "state" if m[2] else "page")
        if method == "GET" and path == "/music/apple":
            return self.apple_picker()
        if method == "GET" and path == "/messages/saved/all":
            return self.page_saved_messages()
        m = re.fullmatch(r"/messages/([^/]+)/scheduled", path)
        if method == "GET" and m:
            return self.scheduled_messages(unquote(m.group(1)).lower())
        m = re.fullmatch(r"/messages/([^/]+)/media", path)
        if method == "GET" and m:
            return self.api_chat_media(unquote(m.group(1)).lower())
        m = re.fullmatch(r"/messages/([A-Za-z0-9_]{3,30})/together", path)
        if method == "GET" and m:
            return self.api_together(m[1].lower())
        m = re.fullmatch(r"/messages/([^/]+)/poll", path)
        if method == "GET" and m:
            self.api_message_poll(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/messages/([^/]+)", path)
        if method == "GET" and m:
            self.page_conversation(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/api/avatar/([^/]+)", path)
        if method == "GET" and m:
            self.api_avatar(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/brand/products/(\d+)/preview", path)
        if method == "GET" and m:
            self.api_product_preview(int(m.group(1)))
            return
        m = re.fullmatch(r"/verify/item/(\d+)", path)
        if method == "GET" and m:
            self.page_verify_item(int(m.group(1)))
            return
        m = re.fullmatch(r"/profile/([^/]+)/feed\.xml", path)
        if method == "GET" and m:
            self.page_rss(unquote(m.group(1)))
            return
        m = re.fullmatch(r"/tags/([^/]+)/feed\.xml", path)
        if method == "GET" and m:
            self.page_rss(tag=unquote(m.group(1)).lower())
            return

        if method == "POST":
            if path == "/api/watch/link":
                return self.action_watch_link()
            if path == "/api/radio/library":
                return self.action_radio_library()
            if path in {"/moderation/radio/dismiss", "/moderation/radio/approve", "/moderation/radio/remove"}:
                return self.action_radio_library(moderate=path.rsplit("/", 1)[1])
            m = re.fullmatch(r"/tags/([^/]+)/follow", path)
            if m:
                return self.action_follow_tag(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/people/starter-pack/(creators|video|communities)", path)
            if m:
                return self.action_starter_pack(m.group(1))
            if path == "/register":
                return self.action_register()
            if path == "/login":
                return self.action_login()
            if path == "/login/passkey/options":
                return self.action_passkey_login_options()
            if path == "/login/passkey":
                return self.action_passkey_login()
            if path == "/settings/passkeys/options":
                return self.action_passkey_register_options()
            if path == "/settings/passkeys/register":
                return self.action_passkey_register()
            m = re.fullmatch(r"/settings/passkeys/(\d+)/delete", path)
            if m:
                return self.action_passkey_delete(int(m.group(1)))
            if path == "/forgot-password":
                return self.action_forgot_password()
            if path == "/reset-password":
                return self.action_reset_password()
            if path == "/settings/username":
                return self.action_change_username()
            if path == "/settings/email":
                return self.action_change_email()
            if path == "/settings/email/resend":
                return self.action_resend_verification()
            if path == "/settings/password":
                return self.action_change_password()
            if path == "/settings/2fa/setup":
                return self.action_2fa_setup()
            if path == "/settings/2fa/confirm":
                return self.action_2fa_confirm()
            if path == "/settings/2fa/disable":
                return self.action_2fa_disable()
            if path == "/settings/api-tokens":
                return self.action_create_api_token()
            m = re.fullmatch(r"/settings/api-tokens/(\d+)/revoke", path)
            if m:
                return self.action_revoke_api_token(int(m.group(1)))
            if path == "/stories":
                return self.action_create_story()
            m = re.fullmatch(r"/stories/(\d+)/delete", path)
            if m:
                return self.action_delete_story(int(m.group(1)))
            m = re.fullmatch(r"/users/([^/]+)/gift", path)
            if m:
                return self.action_send_animated_gift(unquote(m.group(1)))
            if path == "/api/v1/auth/token":
                return self.api_auth_token()
            if path == "/api/v1/auth/refresh":
                return self.api_auth_refresh()
            if path == "/api/v1/auth/revoke":
                return self.api_auth_revoke()
            if path == "/settings/webhooks":
                return self.action_create_webhook()
            m = re.fullmatch(r"/settings/webhooks/(\d+)/delete", path)
            if m:
                return self.action_delete_webhook(int(m.group(1)))
            if path == "/migrate/preview":
                return self.action_migrate_preview()
            if path == "/migrate/import":
                return self.action_migrate_import()
            if path == "/ai/create":
                return self.action_create_ai_character()
            m = re.fullmatch(r"/ai/(\d+)/(post|live|toggle)", path)
            if m:
                return self.action_ai_character(int(m.group(1)), m.group(2))
            if path == "/calls":
                return self.action_start_call()
            m = re.fullmatch(r"/calls/(\d+)/(accept|decline|end|signal)", path)
            if m:
                return self.action_call(int(m.group(1)), m.group(2))
            m = re.fullmatch(
                r"/groups/([^/]+)/channels/(\d+)/call/start", path)
            if m:
                return self.action_group_call_start(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(
                r"/group-calls/(\d+)/(join|leave|end|signal|mute|moderate)",
                path)
            if m:
                return self.action_group_call(
                    int(m.group(1)), m.group(2))
            if path == "/live/start":
                return self.action_live_start()
            if path == "/live/stop":
                return self.action_live_stop()
            m = re.fullmatch(r"/live/(\d+)/chat", path)
            if m:
                return self.action_live_chat(int(m.group(1)))
            m = re.fullmatch(r"/live/(\d+)/token", path)
            if m:
                return self.action_live_token(int(m.group(1)))
            if path == "/live/signal":
                return self.action_live_signal_send()
            if path == "/model/save":
                return self.action_model_save()
            if path == "/world/daily":
                return self.action_world_daily()
            if path == "/world/choice":
                return self.action_world_choice()
            if path == "/shop/checkout":
                return self.action_runway_checkout()
            if path == "/shop/buy":
                return self.action_buy_item()
            if path == "/gifts":
                return self.action_send_gift()
            if path == "/gift-link":
                return self.action_create_gift_link()
            m = re.fullmatch(r"/gift/([A-Za-z0-9_-]{20,80})/(claim|cancel)",
                             path)
            if m:
                return self.action_gift_ticket(m.group(1), m.group(2))
            if path == "/designer/submit":
                return self.action_designer_submit()
            m = re.fullmatch(r"/designer/review/(\d+)/(approve|reject)", path)
            if m:
                return self.action_designer_review(int(m.group(1)), m.group(2))
            if path == "/settings/city":
                return self.action_set_city()
            if path == "/settings/age":
                return self.action_confirm_age()
            if path == "/settings/student":
                return self.action_student_badge()
            if path == "/city/events":
                return self.action_create_city_event()
            m = re.fullmatch(r"/city/events/(\d+)/rsvp", path)
            if m:
                return self.action_city_event_rsvp(int(m.group(1)))
            m = re.fullmatch(r"/city/events/(\d+)/ticket", path)
            if m:
                return self.action_buy_event_ticket(int(m.group(1)))
            m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)/buy", path)
            if m:
                return self.action_buy_channel(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            if path == "/settings/language":
                return self.action_set_language()
            if path == "/welcome/finish":
                return self.action_finish_welcome()
            if path == "/marketplace/editions":
                return self.action_create_edition()
            m = re.fullmatch(r"/marketplace/editions/(\d+)/buy", path)
            if m:
                return self.action_buy_edition(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/editions/(\d+)/waitlist", path)
            if m:
                return self.action_drop_waitlist(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/editions/(\d+)/watch", path)
            if m:
                return self.action_watch_edition(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/items/(\d+)/list", path)
            if m:
                return self.action_list_item(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/listings/(\d+)/buy", path)
            if m:
                return self.action_buy_listing(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/listings/(\d+)/cancel", path)
            if m:
                return self.action_cancel_listing(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/listings/(\d+)/offer", path)
            if m:
                return self.action_make_offer(int(m.group(1)))
            m = re.fullmatch(r"/marketplace/offers/(\d+)/(accept|decline|withdraw|counter)", path)
            if m:
                return self.action_offer_decide(int(m.group(1)), m.group(2))
            if path == "/plus/subscribe":
                return self.action_plus_subscribe()
            if path == "/plus/cancel":
                return self.action_plus_cancel()
            if path == "/season/pass":
                return self.action_season_pass()
            if path == "/settings/business":
                return self.action_business_settings()
            if path == "/brand/products":
                return self.action_submit_product()
            if path == "/brand/partner-keys":
                return self.action_create_partner_key()
            m = re.fullmatch(r"/brand/partner-keys/(\d+)/revoke", path)
            if m:
                return self.action_revoke_partner_key(int(m.group(1)))
            m = re.fullmatch(r"/brand/editions/(\d+)/codes", path)
            if m:
                return self.action_generate_codes(int(m.group(1)))
            if path == "/phygital/redeem":
                return self.action_redeem_phygital()
            m = re.fullmatch(r"/brand/products/(\d+)/review", path)
            if m:
                return self.action_review_product(int(m.group(1)))
            m = re.fullmatch(
                r"/marketplace/items/(\d+)/authenticity/rotate", path)
            if m:
                return self.action_rotate_authenticity(int(m.group(1)))
            m = re.fullmatch(r"/verify/item/(\d+)", path)
            if m:
                return self.action_verify_item(int(m.group(1)))
            if path == "/settings/privacy":
                return self.action_privacy_settings()
            if path == "/push/subscribe":
                return self.action_push_subscribe()
            if path == "/push/unsubscribe":
                return self.action_push_unsubscribe()
            if path == "/settings/sessions/revoke-others":
                return self.action_revoke_other_sessions()
            if path == "/settings/export":
                return self.action_export_data()
            if path == "/settings/delete-account":
                return self.action_delete_account()
            if path == "/logout":
                return self.action_logout()
            if path == "/posts":
                return self.action_create_post()
            if path == "/groups":
                return self.action_create_group()
            m = re.fullmatch(r"/groups/([^/]+)/channels", path)
            if m:
                return self.action_create_channel(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/groups/([^/]+)/channels/(\d+)/messages", path)
            if m:
                return self.action_channel_message(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/groups/([^/]+)/events", path)
            if m:
                return self.action_create_event(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/events/(\d+)/(rsvp|enter)", path)
            if m:
                return self.action_event_participate(
                    int(m.group(1)), m.group(2))
            m = re.fullmatch(r"/contest-entries/(\d+)/vote", path)
            if m:
                return self.action_contest_vote(int(m.group(1)))
            m = re.fullmatch(r"/groups/([^/]+)/settings", path)
            if m:
                return self.action_group_settings(
                    unquote(m.group(1)).lower())
            m = re.fullmatch(
                r"/groups/([^/]+)/requests/(\d+)/(approve|reject)", path)
            if m:
                return self.action_group_request(
                    unquote(m.group(1)).lower(), int(m.group(2)),
                    m.group(3))
            m = re.fullmatch(
                r"/groups/([^/]+)/members/([^/]+)/(promote|demote|remove)",
                path)
            if m:
                return self.action_group_member_role(
                    unquote(m.group(1)).lower(), unquote(m.group(2)),
                    m.group(3))
            m = re.fullmatch(r"/groups/([^/]+)/(join|leave|delete)", path)
            if m:
                return self.action_group_membership(
                    unquote(m.group(1)).lower(), m.group(2))
            if path == "/profile/edit":
                return self.action_edit_profile()
            if path == "/photo3d":
                return self.action_photo3d()
            if path in ("/avatar/save", "/api/avatar"):
                return self.action_save_avatar()
            m = re.fullmatch(r"/posts/(\d+)/delete", path)
            if m:
                return self.action_delete_post(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/publish", path)
            if m:
                return self.action_publish_post(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/pin", path)
            if m:
                return self.action_pin_post(int(m.group(1)))
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/like", path)
            if m:
                return self.api_v1_like(parse_public_id("post", m.group(1)) or 0)
            if path == "/api/v1/posts":
                return self.api_v1_create_post()
            if path == "/api/v1/media/uploads":
                return self.api_v1_media_init()
            if path == "/api/v1/brands/me/products":
                return self.api_v1_brand_create_product()
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/comments", path)
            if m:
                return self.api_v1_create_comment(
                    parse_public_id("post", m.group(1)) or 0)
            m = re.fullmatch(r"/api/v1/users/([^/]+)/follow", path)
            if m:
                return self.api_v1_follow(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/posts/(\d+)/like", path)
            if m:
                return self.action_toggle_like(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/reactions", path)
            if m:
                return self.action_toggle_reaction(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/poll/vote", path)
            if m:
                return self.action_poll_vote(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/bookmark", path)
            if m:
                return self.action_toggle_bookmark(int(m.group(1)))
            m = re.fullmatch(r"/posts/(\d+)/comments", path)
            if m:
                return self.action_create_comment(int(m.group(1)))
            m = re.fullmatch(r"/comments/(\d+)/delete", path)
            if m:
                return self.action_delete_comment(int(m.group(1)))
            m = re.fullmatch(r"/messages/([a-zA-Z0-9_]{3,30})/secret", path)
            if m:
                return self.secret_conversation(m[1].lower(), "write")
            m = re.fullmatch(r"/messages/([A-Za-z0-9_]{3,30})/duel", path)
            if m:
                return self.action_duel(m[1].lower())
            m = re.fullmatch(r"/messages/([A-Za-z0-9_]{3,30})/(four|board|together)", path)
            if m:
                return self.action_together(m[1].lower(), m[2])
            if path == "/play":
                return self.action_practice()
            if path == "/messages/inbox/organize":
                return self.action_organize_chat()
            m = re.fullmatch(r"/messages/([A-Za-z0-9_]{3,30})/media", path)
            if m:
                return self.action_chat_media(m[1].lower())
            if path == "/messages/favorites/set":
                return self.action_inbox_favorite()
            if path == "/chats":
                return self.action_create_group_chat()
            m = re.fullmatch(r"/chats/(\d{1,18})/(topics|status|commands|connect|disconnect)", path)
            if m:
                return self.configure_group(int(m[1]), m[2])
            m = re.fullmatch(r"/chats/(\d+)/messages", path)
            if m:
                return self.action_send_group_message(int(m.group(1)))
            m = re.fullmatch(r"/chats/(\d+)/members", path)
            if m:
                return self.action_add_chat_member(int(m.group(1)))
            m = re.fullmatch(r"/chats/(\d+)/leave", path)
            if m:
                return self.action_leave_group_chat(int(m.group(1)))
            m = re.fullmatch(r"/chats/(\d+)/messages/(\d+)/(edit|delete|save|pin|react)", path)
            if m:
                return self.change_group_message(int(m.group(1)), int(m.group(2)), m.group(3))
            m = re.fullmatch(r"/messages/([^/]+)/scheduled/(\d+)/cancel", path)
            if m:
                return self.scheduled_messages(unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/messages/([^/]+)/listen", path)
            if m:
                return self.action_listen(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/messages/([^/]+)/typing", path)
            if m:
                return self.action_typing(unquote(m.group(1)).lower())
            m = re.fullmatch(r"/messages/([^/]+)/(\d+)/(edit|delete|save)", path)
            if m:
                return self.action_change_message(
                    unquote(m.group(1)).lower(), int(m.group(2)), m.group(3))
            m = re.fullmatch(r"/messages/([^/]+)/(\d+)/pin", path)
            if m:
                return self.action_pin_message(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/messages/([^/]+)/(\d+)/react", path)
            if m:
                return self.action_react_message(
                    unquote(m.group(1)).lower(), int(m.group(2)))
            m = re.fullmatch(r"/messages/([a-zA-Z0-9_]{3,30})/receipt", path)
            if m:
                return self.action_message_receipt(m[1].lower())
            m = re.fullmatch(r"/messages/([^/]+)/voice", path)
            if m:
                return self.action_send_voice(unquote(m.group(1)))
            m = re.fullmatch(r"/messages/([^/]+)/attach", path)
            if m:
                return self.action_send_attach(unquote(m.group(1)))
            m = re.fullmatch(r"/messages/([^/]+)", path)
            if m:
                return self.action_send_message(unquote(m.group(1)))
            m = re.fullmatch(r"/missions/([a-z_]+)/claim", path)
            if m:
                return self.action_claim_mission(m.group(1))
            if path == "/season/claim":
                return self.action_claim_season()
            if path == "/settings":
                return self.action_save_settings()
            m = re.fullmatch(r"/posts/(\d+)/show-less", path)
            if m:
                return self.action_show_less(int(m.group(1)))
            if path == "/crates/open":
                return self.action_open_crate()
            m = re.fullmatch(r"/follow-requests/(\d+)/(approve|reject)", path)
            if m:
                return self.action_follow_request(
                    int(m.group(1)), m.group(2))
            m = re.fullmatch(r"/close-friends/([^/]+)/toggle", path)
            if m:
                return self.action_toggle_close_friend(unquote(m.group(1)))
            m = re.fullmatch(r"/users/([^/]+)/block", path)
            if m:
                return self.action_toggle_block(unquote(m.group(1)))
            m = re.fullmatch(r"/studio/edit/(\d+)", path)
            if m:
                return self.action_studio_edit(int(m.group(1)))
            m = re.fullmatch(r"/studio/template/apply/(\d+)", path)
            if m:
                return self.action_studio_template_apply(int(m.group(1)))
            m = re.fullmatch(r"/studio/template/(\d+)/publish", path)
            if m:
                return self.action_studio_template_publish(int(m.group(1)))
            if path == "/looks/save":
                return self.action_look_save()
            m = re.fullmatch(r"/looks/(\d+)/(apply|publish|delete|buy)", path)
            if m:
                return self.action_look(int(m.group(1)), m.group(2))
            m = re.fullmatch(
                r"/posts/(\d+)/collab/(invite|accept|decline|leave|remove)",
                path)
            if m:
                return self.action_collab(int(m.group(1)), m.group(2))
            if path == "/games/quiz":
                return self.action_game_quiz()
            if path == "/games/dance":
                return self.action_game_dance()
            if path == "/games/enter":
                return self.action_game_enter()
            m = re.fullmatch(r"/games/vote/(\d+)", path)
            if m:
                return self.action_game_vote(int(m.group(1)))
            m = re.fullmatch(
                r"/report/(post|user|comment|message|story|group|live)/(\d+)",
                path)
            if m:
                return self.action_report(m.group(1), int(m.group(2)))
            m = re.fullmatch(r"/posts/(\d+)/completion", path)
            if m:
                return self.action_completion(int(m.group(1)))
            if path == "/settings/interests":
                return self.action_personalization()
            if path == "/settings/interests/reset":
                return self.action_reset_interests()
            if path == "/settings/interests/restore":
                return self.action_restore_feed()
            if path == "/appeals":
                return self.action_create_appeal()
            m = re.fullmatch(r"/moderation/appeals/(\d+)/(uphold|overturn)", path)
            if m:
                return self.action_moderate_appeal(int(m.group(1)), m.group(2))
            m = re.fullmatch(
                r"/moderation/reports/(\d+)/(resolve|delete-post|warn|"
                r"restrict|ban7|ban30|ban-permanent)", path)
            if m:
                return self.action_moderate(int(m.group(1)), m.group(2))
            m = re.fullmatch(r"/users/([^/]+)/follow", path)
            if m:
                return self.action_toggle_follow(unquote(m.group(1)))

        if method in ("PUT", "DELETE"):
            if method == "PUT":
                m = re.fullmatch(
                    r"/api/v1/media/uploads/([a-f0-9]{32})/content", path)
                if m:
                    return self.api_v1_media_content(m.group(1))
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/like", path)
            if m:
                return self.api_v1_set_like(
                    parse_public_id("post", m.group(1)) or 0,
                    method == "PUT")
            m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)/bookmark", path)
            if m:
                return self.api_v1_set_bookmark(
                    parse_public_id("post", m.group(1)) or 0,
                    method == "PUT")
            m = re.fullmatch(r"/api/v1/users/([^/]+)/follow", path)
            if m:
                return self.api_v1_set_follow(
                    unquote(m.group(1)).lower(), method == "PUT")
            if method == "DELETE":
                m = re.fullmatch(r"/api/v1/posts/([A-Za-z0-9_]+)", path)
                if m:
                    return self.api_v1_delete_post(
                        parse_public_id("post", m.group(1)) or 0)
                m = re.fullmatch(r"/api/v1/comments/([A-Za-z0-9_]+)", path)
                if m:
                    return self.api_v1_delete_comment(
                        parse_public_id("comment", m.group(1)) or 0)
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Маршрут не знайдено")

        self._send_html(
            self._page("Сторінку не знайдено",
                       "<h1>Сторінку не знайдено</h1><p><a href=\"/\">Повернутися до стрічки</a></p>"),
            HTTPStatus.NOT_FOUND,
        )

    # -- запит/відповідь ----------------------------------------------------

    def _content_length(self, maximum: int) -> int:
        raw = self.headers.get("Content-Length")
        if raw is None:
            if (self.headers.get("Transfer-Encoding") or "").lower() not in (
                    "", "identity"):
                raise _BadRequest("chunked_not_supported")
            return 0
        try:
            length = int(raw.strip())
        except (ValueError, AttributeError):
            raise _BadRequest("bad_content_length")
        if length < 0:
            raise _BadRequest("negative_content_length")
        if length > maximum:
            raise _TooLarge("too_large")
        return length

    def _read_exactly(self, length: int) -> bytes:
        chunks = []
        remaining = length
        while remaining > 0:
            chunk = self.rfile.read(min(remaining, 65536))
            if not chunk:
                raise _BadRequest("truncated_body")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def _read_body(self) -> dict:
        length = self._content_length(MAX_BODY_BYTES)
        raw = self._read_exactly(length) if length else b""
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if content_type == "application/json" and raw:
            try:
                data = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return {}
            return data if isinstance(data, dict) else {}
        parsed = parse_qs(raw.decode("utf-8", errors="replace"))
        return {key: values[0] for key, values in parsed.items()}

    def _wants_json(self) -> bool:
        accept = self.headers.get("Accept") or ""
        return "application/json" in accept or self.headers.get("X-Requested-With") == "fetch"

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Permissions-Policy",
            "camera=(self), microphone=(self), geolocation=()")
        page = urlparse(self.path).path.rstrip("/")
        picker = page == "/music/apple" and bool(self._music_token())
        direct = re.fullmatch(r"/messages/[a-zA-Z0-9_]{3,30}", page)
        self.send_header("Cross-Origin-Opener-Policy", "same-origin-allow-popups" if picker else "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if os.environ.get("COOKIE_SECURE") == "1":
            self.send_header(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains")
        if picker:
            # The optional SDK runs only on the dedicated catalog page, never in a conversation.
            self.send_header("Content-Security-Policy",
                "default-src 'none'; script-src 'self' https://js-cdn.music.apple.com; "
                "style-src 'self'; img-src 'self' data: https://*.mzstatic.com; "
                "connect-src https://api.music.apple.com https://*.music.apple.com https://js-cdn.music.apple.com; "
                "frame-src https://authorize.music.apple.com; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'self'; object-src 'none'")
            return
        # A signed-in radio view can later mount a direct conversation in
        # this same document. Only the two opt-in chat embeds are permitted.
        view = getattr(self, "_radio_view", False)
        frames = "https://embed.music.apple.com https://www.youtube-nocookie.com" if direct or view else "'none'"
        if (not view and getattr(self, "_news_embeds", False)) or page == "/play":
            frames = "https://www.youtube-nocookie.com"
        thumbs = " https://i.ytimg.com" if getattr(self, "_channel_thumbs", False) else ""
        if view:
            self.send_header("X-Orysa-View", static_version())
        # Only reviewed streams can play. The crowdsourced directory cannot
        # add media, script or connect origins to an Orysa page.
        radio = (radio_stations.MEDIA_SOURCES + self._community_audio
                 if getattr(self, "_radio_page", False) else "")
        self.send_header(
            "Content-Security-Policy",
            # blob: потрібен GLTFLoader для вбудованих текстур власних
            # glTF-моделей; зовнішні джерела й далі заборонені.
            f"default-src 'self'; img-src 'self' data: blob:{thumbs}; "
            f"media-src 'self' blob:{radio}; style-src 'self' 'sha256-{_NAV_HASH}'; "
            "script-src 'self' 'wasm-unsafe-eval' 'inline-speculation-rules'; "
            f"connect-src 'self' blob:{self._livekit_csp()}; "
            "worker-src 'self'; manifest-src 'self'; base-uri 'self'; "
            f"object-src 'none'; frame-src {frames}; "
            "frame-ancestors 'none'; form-action 'self'",
        )

    @staticmethod
    def _accepts_gzip(self) -> bool:
        # Чесні переговори кодування: "gzip;q=0" — відмова, а не згода;
        # "*" дозволяє, явний gzip має пріоритет над зірочкою.
        header = self.headers.get("Accept-Encoding") or ""
        quality: dict[str, float] = {}
        for part in header.split(","):
            bits = [b.strip() for b in part.split(";")]
            if not bits or not bits[0]:
                continue
            q = 1.0
            for param in bits[1:]:
                if param.startswith("q="):
                    try:
                        q = float(param[2:])
                    except ValueError:
                        q = 0.0
            quality[bits[0].lower()] = q
        if "gzip" in quality:
            return quality["gzip"] > 0
        return quality.get("*", 0) > 0

    @staticmethod
    def _gzip_eligible(content_type: str, size: int) -> bool:
        return size > 512 and content_type.split(";")[0] in (
            "text/html", "text/css", "application/json", "application/wasm",
            "application/javascript", "text/javascript",
            "model/gltf-binary", "image/svg+xml")

    def _send_bytes(self, body: bytes, content_type: str, status: int = 200,
                    extra_headers: list[tuple[str, str]] | None = None,
                    gzip_key: str | None = None) -> None:
        headers = list(extra_headers or [])
        # HTML/JSON майже завжди персональні (сесія, приватність,
        # неповнолітні): без явного Cache-Control браузер і спільні
        # проксі могли б кешувати їх евристично. Статика й медіа
        # передають власний заголовок і сюди не потрапляють.
        if (content_type.split(";")[0] in ("text/html", "application/json")
                and not any(k.lower() == "cache-control"
                            for k, _ in headers)):
            headers.append(("Cache-Control", "private, no-store"))
        negotiate = (self._gzip_eligible(content_type, len(body))
                     and not any(k.lower() == "content-encoding" for k, _ in headers))
        if negotiate:
            headers.append(("Vary", "Accept-Encoding"))
        if negotiate and self._accepts_gzip():
            # Великі тіла (бандл аватара, CSS) стискаємо один раз:
            # gzip на кожен запит — чистий CPU без користі.
            if len(body) > 10240:
                # Статика передає ETag: не хешуємо сотні КБ на кожен запит.
                key = gzip_key or hashlib.blake2b(
                    body, digest_size=16).hexdigest()
                with self._static_lock:
                    packed = self._gzip_cache.get(key)
                if packed is None:
                    # Use the build artifact for large camera modules, keyed
                    # by the source ETag so a changed module cannot reuse it.
                    wasm = content_type == "application/wasm"
                    if wasm and gzip_key and len(body) > 1024 * 1024:
                        path = BASE_DIR / ".asset-gzip" / (gzip_key.strip('"') + ".gz")
                        try:
                            packed = path.read_bytes()
                        except FileNotFoundError:
                            pass  # Development checkout without build artifacts.
                    if packed is None:
                        packed = gzip.compress(body, compresslevel=4 if wasm else 6,
                                               mtime=0)
                    with self._static_lock:
                        # Витісняємо лише найстаріший запис (порядок
                        # вставлення dict), а не весь кеш: clear() на
                        # кожному 33-му ключі давав сплески повторного
                        # gzip великих бандлів на слабкому CPU Railway.
                        while len(self._gzip_cache) >= 32:
                            self._gzip_cache.pop(next(iter(self._gzip_cache)))
                        self._gzip_cache[key] = packed
                body = packed
            else:
                body = gzip.compress(body, compresslevel=6, mtime=0)
            headers.append(("Content-Encoding", "gzip"))
            # ETag стисненого варіанта відрізняється від identity.
            headers = [(k, v[:-1] + '-gz"' if k == "ETag"
                        and v.startswith('"') and v.endswith('"') else v)
                       for k, v in headers]
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self._security_headers()
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)



    def _redirect(self, location: str,
                  extra_headers: list[tuple[str, str]] | None = None) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self._security_headers()
        for key, value in extra_headers or []:
            self.send_header(key, value)
        self.end_headers()

    def _back(self, fallback: str = "/") -> None:
        referer = self.headers.get("Referer") or ""
        parsed = urlparse(referer)
        # Повертаємось лише на локальний шлях, ніколи на зовнішній URL:
        # /\evil.com і //evil.com браузер може трактувати як чужий хост.
        candidate = parsed.path
        if parsed.query:
            candidate = f"{candidate}?{parsed.query}"
        location = safe_local_url(candidate, fallback) \
            if not parsed.netloc else fallback
        self._redirect(location or fallback)


    def _client_ip(self) -> str:
        # X-Forwarded-For довіряємо лише за явним прапорцем: інакше клієнт
        # міг би підробити IP й обійти ліміти.
        if os.environ.get("TRUST_PROXY") == "1":
            forwarded = self.headers.get("X-Forwarded-For") or ""
            if forwarded:
                return forwarded.split(",")[-1].strip()  # проксі дописує реальний IP у кінець
        return self.client_address[0] if self.client_address else "unknown"

    def _rate_limited(self, bucket: str, key: str) -> bool:
        """True, якщо запит треба відхилити (відповідь 429 уже надіслано)."""
        limit, window = self.rate_limits[bucket]
        allowed, retry_after = self.rate_limiter.allow(f"{bucket}:{key}", limit, window)
        if allowed:
            return False
        self._error("Забагато спроб. Зачекайте трохи й спробуйте ще раз.",
                    HTTPStatus.TOO_MANY_REQUESTS,
                    [("Retry-After", str(retry_after))])
        return True

    # -- сесія / користувач --------------------------------------------------

    def _session_cookie_value(self) -> str | None:
        raw = self.headers.get("Cookie") or ""
        cookie = SimpleCookie()
        try:
            cookie.load(raw)
        except Exception:
            return None
        morsel = cookie.get(SESSION_COOKIE)
        return morsel.value if morsel else None

    def _api_token_user(self, conn: sqlite3.Connection):
        """Bearer API-токен: лише хеш у базі, відкликання й термін дії."""
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return None
        token = header[len("Bearer "):].strip()
        if not token.startswith("orysa_"):
            return None
        row = conn.execute(
            "SELECT u.*, '' AS csrf_token, '' AS session_last_seen,"
            " t.scope AS api_scope, t.id AS api_token_id, t.kind AS api_kind"
            " FROM api_tokens t JOIN users u ON u.id = t.user_id"
            " WHERE t.token_hash = ? AND t.revoked_at IS NULL"
            " AND (t.expires_at IS NULL OR t.expires_at > ?)",
            (_token_hash(token), now_iso())).fetchone()
        if row is None or row["api_kind"] != "access":
            return None
        if row["banned_until"] and row["banned_until"] > now_iso():
            return None  # бан діє і на API-токени
        # Write-ендпоінти з read-токеном заборонені; CSRF для Bearer не
        # потрібен (немає cookie), але scope перевіряємо тут.
        if self.command == "POST" and row["api_scope"] != "write":
            return None
        # Bearer allowlist (audit-sec5 P1): токен не читає веб-акаунт і
        # не керує passkey/містом/економікою; лише API та публікації.
        path = urlparse(self.path).path
        if self.command in ("GET", "HEAD"):
            if not path.startswith("/api/"):
                return None
        elif not (path.startswith("/api/")
                  or re.fullmatch(r"/posts(/\d+/(like|comments))?", path)):
            return None
        try:
            with conn:
                conn.execute(
                    "UPDATE api_tokens SET last_used_at = ? WHERE id = ?"
                    " AND (last_used_at IS NULL OR last_used_at < ?)",
                    (now_iso(), row["api_token_id"],
                     (datetime.now(timezone.utc)
                      - timedelta(hours=1)).isoformat(timespec="seconds")))
        except sqlite3.Error:
            pass
        return row

    def _partner_key_user(self, conn: sqlite3.Connection):
        """Партнерський ключ бренду (фаза 3): хеш у базі, скоупи на ключі.

        Ключ діє лише на /api/v1/brands/me/*, лише для дорослого
        бізнес-акаунта; ротація — відкликанням старого й створенням
        нового (кілька активних дозволено), секрети повторно не
        показуються."""
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return None
        token = header[len("Bearer "):].strip()
        if not token.startswith("ory_pk_live_"):
            return None
        path = urlparse(self.path).path
        if not path.startswith("/api/v1/brands/me"):
            return None
        row = conn.execute(
            "SELECT u.*, '' AS csrf_token, '' AS session_last_seen,"
            " k.id AS api_token_id, k.id AS partner_key_id,"
            " k.scopes AS partner_scopes"
            " FROM partner_keys k JOIN users u ON u.id = k.user_id"
            " WHERE k.key_hash = ? AND k.revoked_at IS NULL"
            " AND (k.expires_at IS NULL OR k.expires_at > ?)"
            " AND u.is_business = 1 AND u.age_band = '18+'",
            (_token_hash(token), now_iso())).fetchone()
        if row is None:
            return None
        if row["banned_until"] and row["banned_until"] > now_iso():
            return None
        try:
            with conn:
                conn.execute(
                    "UPDATE partner_keys SET last_used_at = ? WHERE id = ?"
                    " AND (last_used_at IS NULL OR last_used_at < ?)",
                    (now_iso(), row["partner_key_id"],
                     (datetime.now(timezone.utc)
                      - timedelta(hours=1)).isoformat(timespec="seconds")))
        except sqlite3.Error:
            pass
        return row

    def _partner_scope_ok(self, user, needed: str) -> bool:
        """Сесійний власник бренду має всі скоупи свого кабінету;
        партнерський ключ — лише перелічені в ньому."""
        if "partner_key_id" not in user.keys() or not user["partner_key_id"]:
            return bool(user["is_business"])
        return needed in (user["partner_scopes"] or "").split(",")

    def _cookie_header(self, token: str, max_age: int) -> tuple[str, str]:
        parts = [f"{SESSION_COOKIE}={token}", "Path=/", f"Max-Age={max_age}",
                 "HttpOnly", "SameSite=Lax"]
        if os.environ.get("COOKIE_SECURE") == "1":
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))

    def _require_user(self, conn: sqlite3.Connection) -> sqlite3.Row | None:
        user = self.current_user(conn)
        if user is None:
            if self._wants_json():
                self._send_json({"ok": False, "error": "Потрібно увійти до акаунта."},
                                HTTPStatus.UNAUTHORIZED)
            else:
                self._redirect("/login")
            return None
        return user

    def _check_csrf(self, user: sqlite3.Row, data: dict) -> bool:
        # Обхід лише коли автентифікація справді за API-токеном (рядок
        # із _api_token_user), а не коли клієнт просто додав заголовок
        # Authorization поверх cookie-сесії.
        if "partner_key_id" in user.keys() and user["partner_key_id"]:
            return True  # партнерський ключ — не ambient-авторитет
        if "api_token_id" in user.keys() and user["api_token_id"]:
            return True  # токен не є ambient-авторитетом, як cookie
        supplied = str(data.get("csrf_token") or self.headers.get("X-CSRF-Token") or "")
        if supplied and hmac.compare_digest(supplied, user["csrf_token"]):
            return True
        self._error("Сесія застаріла. Оновіть сторінку й спробуйте ще раз.", HTTPStatus.FORBIDDEN)
        return False

    # -- спільна розмітка ----------------------------------------------------

    def _language(self, user: sqlite3.Row | None = None) -> str:
        """Мова інтерфейсу: налаштування користувача > cookie > браузер."""
        viewer_id = user["id"] if user is not None else getattr(self, "_viewer_id", None)
        cached = getattr(self, "_lang_memo", None)
        if cached is not None and cached[0] == viewer_id:
            return cached[1]
        if viewer_id is not None:
            try:
                with connect(self.db_path) as conn:
                    row = conn.execute(
                        "SELECT language FROM user_prefs WHERE user_id = ?",
                        (viewer_id,)).fetchone()
                if row is not None and i18n.is_supported(row["language"]):
                    lang = i18n.normalize(row["language"])
                    self._lang_memo = (viewer_id, lang)
                    return lang
            except sqlite3.Error:
                pass
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie") or "")
        except Exception:
            cookie = SimpleCookie()
        morsel = cookie.get("lang")
        lang = (i18n.normalize(morsel.value) if morsel is not None and i18n.is_supported(morsel.value)
                else i18n.negotiate(self.headers.get("Accept-Language")))
        self._lang_memo = (viewer_id, lang)
        return lang

    def _t(self, key: str, lang: str) -> str:
        return esc(i18n.translate(key, lang))


    def _day1_hint(self, lang: str) -> str:
        """Ідея дня з контенту першого дня (№63), ротація за датою."""
        ideas = catalogs.DAY1_IDEAS
        uk, en = ideas[datetime.now(timezone.utc).toordinal() % len(ideas)]
        return esc(uk if lang == "uk" else en)

    def _tr(self, key: str, viewer: sqlite3.Row | None = None) -> str:
        """Переклад мовою глядача (з кешем на запит)."""
        return self._t(key, self._language(viewer))


    def _avatar(self, display_name: str, username: str, size: str = "") -> str:
        hue = avatar_hue(username)
        cls = f"avatar {size}".strip()
        return (f'<span class="{cls}" data-hue="{hue}" aria-hidden="true">'
                f"{esc(initials(display_name, username))}</span>")

    @staticmethod
    def _picture_urls(self, conn, viewer_id, names):
        """Resolve the same full-profile audience as _profile_full_visible.
        The thumbnail request also checks access, even for a previously shared URL.
        """
        if not viewer_id:
            return {}
        users = tuple(set(names))
        result = {}
        for start in range(0, max(1, len(users)), 400):
            batch = users[start:start + 400]
            marks = ",".join("?" for _ in batch) or "NULL"
            rows = conn.execute(f"""
                SELECT u.username, pic.revision FROM users u
                JOIN profile_photos pic ON pic.user_id=u.id
                JOIN users v ON v.id=?
                WHERE u.is_ai=0 AND (u.id=v.id OR (u.username IN ({marks})
                    AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                        (b.blocker_id=u.id AND b.blocked_id=v.id)
                        OR (b.blocker_id=v.id AND b.blocked_id=u.id))
                    AND ((u.is_private=0 AND (u.age_band='18+' OR v.age_band!='18+')) OR
                         (u.age_band='18+' AND EXISTS(SELECT 1 FROM follows f
                             WHERE f.follower_id=v.id AND f.following_id=u.id)))))
            """, (viewer_id, *batch))
            for row in rows:
                result[row["username"]] = "/profile-photo/" + row["revision"] + ".jpg"
        self._profile_pictures.update(result)
        return result

    def _post_pictures(self, conn, viewer_id, posts, comments):
        authors = {post["username"] for post in posts}
        authors.update(row["username"] for group in comments.values() for row in group)
        self._picture_urls(conn, viewer_id, authors)

    def _picture_attrs(self, username):
        url = self._profile_pictures.get(username)
        return f'data-picture="{esc(url)}" data-person="{esc(username)}" ' if url else ""

    def _mini_avatar(self, row: object, size: str = "") -> str:
        """Use an authorized photo with initials as the offline fallback."""
        config = avatar_config_of(row)
        cls = f"avatar-mini {size}".strip()
        try:
            name = row["display_name"] or row["username"]
        except (KeyError, IndexError, TypeError):
            name = ""
        ini = initials(name, "") if name else ""
        username = row["username"] if row is not None and "username" in row.keys() else ""
        return (f'<canvas class="{cls}" width="96" height="96" {self._picture_attrs(username)}'
                f'data-avatar-mini="{esc(json.dumps(config))}" '
                f'data-initials="{esc(ini)}" aria-hidden="true"></canvas>')

    def _follow_button(self, viewer: sqlite3.Row | None, target: sqlite3.Row,
                       is_following: bool, requested: bool = False) -> str:
        if viewer is None:
            return (f'<a class="btn btn-secondary" href="/login">'
                    f'{self._tr("follow")}</a>')
        if viewer["id"] == target["id"]:
            return ""
        requested = requested and not is_following
        if requested:
            label = "Скасувати запит" if self._language(viewer) == "uk" else "Cancel request"
        else:
            label = self._tr("following_btn" if is_following else "follow", viewer)
        cls = "btn btn-secondary" if is_following or requested else "btn btn-primary"
        return (f'<button type="button" class="{cls}" data-follow="{esc(target["username"])}" '
                f'data-requested="{int(requested)}" '
                f'data-following="{"1" if is_following else "0"}">{label}</button>')

    @staticmethod
    def _transcript_block(self, post: sqlite3.Row) -> str:
        try:
            captions = post["captions"]
        except (KeyError, IndexError):
            captions = ""
        if not captions:
            return ""
        return (f'<details class="transcript"><summary>{self._p("Транскрипт")}</summary>'
                f'<p dir="auto">{esc(captions)}</p></details>')

    def _why_block(self, post: sqlite3.Row) -> str:
        reasons = getattr(self, "_why", {}).get(post["id"]) or []
        if not reasons:
            return ""
        items = "".join(f"<li>{esc(reason)}</li>" for reason in reasons)
        return (f'<details class="why"><summary>{self._p('Чому я це бачу?')}</summary>'
                f'<ul>{items}</ul></details>')

    def _ai_badge(self, row) -> str:
        try:
            is_ai = row["author_is_ai"]
        except (KeyError, IndexError):
            try:
                is_ai = row["is_ai"]
            except (KeyError, IndexError):
                is_ai = 0
        if not is_ai:
            return ""
        label = "ШІ" if self._language() == "uk" else "AI"
        return (f' <span class="badge badge-ai" title="{self._p("Штучний інтелект, не реальна людина")}">'
                f'{label}</span>')

    def _post_card(self, post: sqlite3.Row, comments: list[sqlite3.Row],
                   viewer: sqlite3.Row | None) -> str:
        lang = self._language(viewer)
        liked = bool(post["liked_by_me"])
        try:
            saved = bool(post["saved_by_me"])
        except (KeyError, IndexError):
            saved = False
        bookmark_button = ""
        if viewer is not None:
            bookmark_button = (
                f'<button type="button" class="like-btn bookmark-btn" '
                f'data-bookmark="{post["id"]}" '
                f'aria-pressed="{"true" if saved else "false"}" '
                f'aria-label="{self._tr("unsave_post", viewer) if saved else self._tr("save_post", viewer)}">'
                f'<span data-bookmark-icon>{icon("bookmark")}</span></button>')
        if viewer is not None:
            like_button = (
                f'<button type="button" class="like-btn{" liked" if liked else ""}" '
                f'data-like="{post["id"]}" aria-pressed="{"true" if liked else "false"}" '
                f'aria-label="{self._tr("like", viewer)}">'
                f'<span data-like-icon>{icon("heart")}</span>'
                f'<span data-like-count>{post["like_count"]}</span></button>'
            )
            comment_form = f"""
            <form method="post" action="/posts/{post["id"]}/comments" class="comment-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              {self._mini_avatar(viewer, "avatar-mini-sm")}
              <input type="text" name="body" maxlength="{LIMITS["comment"]}" required
                     placeholder="{self._tr("write_comment", viewer)}" aria-label="{self._tr("comment_text", viewer)}">
              <button type="submit" class="btn btn-secondary btn-send"
                      aria-label="{self._tr("send", viewer)}">{icon("send")}</button>
            </form>"""
        else:
            like_button = (f'<a class="like-btn" href="/login" '
                           f'aria-label="{self._tr("like")}"><span>{icon("heart")}</span>'
                           f'<span>{post["like_count"]}</span></a>')
            comment_form = (f'<p class="muted"><a href="/login">'
                            f'{self._tr("login")}</a> — {self._tr("login_to_comment")}</p>')

        delete_post = ""
        if viewer is not None and viewer["id"] == post["author_id"]:
            delete_post = f"""
            <form method="post" action="/posts/{post["id"]}/delete" class="inline-form"
                  data-confirm="{self._tr("confirm_delete_post", viewer)}">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="icon-btn" title="{self._tr("delete_post", viewer)}"
                      aria-label="{self._tr("delete_post", viewer)}">{icon("trash")}</button>
            </form>"""

        comment_items = []
        for comment in comments:
            delete_comment = ""
            if viewer is not None and viewer["id"] == comment["author_id"]:
                delete_comment = f"""
                <form method="post" action="/comments/{comment["id"]}/delete" class="inline-form"
                      data-confirm="{self._tr("confirm_delete_comment", viewer)}">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="icon-btn" title="{self._tr("delete_comment", viewer)}"
                          aria-label="{self._tr("delete_comment", viewer)}">{icon("trash")}</button>
                </form>"""
            comment_items.append(f"""
            <div class="comment">
              {self._mini_avatar(comment, "avatar-mini-sm")}
              <div class="comment-body">
                <a class="author-name" href="/profile/{quote(comment["username"])}">{esc(comment["display_name"])}</a>{self._ai_badge(comment)}
                <span class="muted">@{esc(comment["username"])} · {esc(relative_time(comment["created_at"], lang))}</span>
                <p>{linkify_hashtags(comment["body"])}</p>
                {f'<a class="muted" href="/posts/{post["id"]}/comments">{self._p("↩ Відповісти")}</a>' if viewer is not None else ""}
                {f'<a class="muted" href="/?reply_video={comment["id"]}">🎬 Відео-відповідь</a>' if viewer is not None else ""}
              </div>{delete_comment}
            </div>""")

        return f"""
        <article class="card post" id="post-{post["id"]}">
          <div class="post-head">
            {self._mini_avatar(post)}
            <div class="post-meta">
              <a class="author-name" href="/profile/{quote(post["username"])}">{esc(post["display_name"])}</a>{self._ai_badge(post)}
              <span class="muted">@{esc(post["username"])} · {esc(relative_time(post["created_at"], lang))}</span>
              <span class="muted"> · {self._view_count(post)} переглядів</span>
              {self._group_chip(post)}
              {self._collab_block(viewer, post)}
            </div>
            {delete_post}
          </div>
          {self._why_block(post)}
          {'<p class="ai-label">Створено за допомогою ШІ</p>' if post["ai_generated"] else ""}
          {f'<p class="post-body" dir="auto">{linkify_hashtags(post["body"])}</p>' if post["body"] else ""}
          {self._transcript_block(post)}
          {self._repost_embed(post)}
          {self._group_media_login(post, viewer) or self._duet_pair(post)}
          {self._poll_block(viewer, post)}
          <div class="post-actions">{like_button}
            <a class="like-btn" href="/posts/{post["id"]}/comments"
               aria-label="{self._tr("comments", viewer)}"><span>{icon("comment")}</span><span data-comment-count>{post["comment_count"]}</span></a>
            <a class="like-btn" href="/profile/{quote(post["username"])}#gifts"
               aria-label="{self._p('Подарувати')}"><span>{icon("gift")}</span></a>
            {self._reaction_bar(viewer, post)}
            <details class="share-menu"><summary aria-label="{self._p('Поділитися')}">{icon("share")}</summary>
              <div class="share-menu-body">
              {bookmark_button}
              {self._repost_form(viewer, post)}
              {self._duet_form(viewer, post)}
              <button type="button" class="like-btn" data-copy-link="/posts/{post["id"]}">Копіювати посилання</button>
              <a href="https://t.me/share/url?url={quote('/profile/' + post["username"], safe='')}&text={quote(post["body"][:200], safe='')}" target="_blank" rel="noopener">Telegram</a>
              <a href="https://twitter.com/intent/tweet?text={quote(post["body"][:200], safe='')}" target="_blank" rel="noopener">X</a>
              <a href="https://wa.me/?text={quote(post["body"][:200], safe='')}" target="_blank" rel="noopener">WhatsApp</a>
              <a href="/post/{post["id"]}/stitch">Stitch</a>
              <a href="/card/{quote(post["username"])}">Картка образу</a>
              {self._report_controls(viewer, post)}
              </div>
            </details>
          </div>
          <div class="comments">{''.join(comment_items)}
            {f'<p><a href="/posts/{post["id"]}/comments">Показати всі коментарі ({post["comment_count"]})</a></p>' if post["comment_count"] > len(comments) else ""}
          </div>
          {comment_form}
        </article>"""

    def _poll_block(self, viewer: sqlite3.Row | None,
                    post: sqlite3.Row) -> str:
        poll = getattr(self, "_polls", {}).get(post["id"])
        if not poll:
            return ""
        total = poll["total"]
        options = []
        for option in poll["options"]:
            percent = round(option["votes"] * 100 / total) if total else 0
            mine = poll["my_vote"] == option["id"]
            if viewer is not None:
                control = f"""
                <form method="post" action="/posts/{post["id"]}/poll/vote"
                      class="poll-option-form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <input type="hidden" name="option_id" value="{option["id"]}">
                  <button type="submit" class="poll-option{" mine" if mine else ""}"
                          aria-pressed="{"true" if mine else "false"}">
                    <span class="poll-bar" aria-hidden="true" data-pct="{percent}"></span>
                    <span class="poll-label">{esc(option["label"])}{" ✓" if mine else ""}</span>
                    <span class="poll-percent">{percent}%</span>
                  </button>
                </form>"""
            else:
                control = f"""
                <div class="poll-option">
                  <span class="poll-bar" aria-hidden="true" data-pct="{percent}"></span>
                  <span class="poll-label">{esc(option["label"])}</span>
                  <span class="poll-percent">{percent}%</span>
                </div>"""
            options.append(control)
        votes_word = plural_uk(total, ("голос", "голоси", "голосів"))
        return f"""
          <div class="poll" role="group" aria-label="{self._tr("poll", viewer)}">
            <p class="poll-question">{icon("chart")} {esc(poll["question"])}</p>
            {''.join(options)}
            <p class="muted">{total} {votes_word}</p>
          </div>"""

    def _repost_embed(self, post: sqlite3.Row) -> str:
        try:
            repost_of = post["repost_of_id"]
        except (KeyError, IndexError):
            return ""
        if not repost_of:
            return ""
        if not post["orig_username"]:
            return (f'<div class="repost-embed muted">'
                    f'{self._tr("original_deleted")}</div>')
        image = ""
        if post["orig_image_name"] and post["orig_media_kind"] == "video":
            image = self._post_image({
                "id": repost_of, "username": post["orig_username"],
                "image_name": post["orig_image_name"], "image_alt": post["orig_image_alt"],
                "media_kind": "video", "edit_graph": post["orig_edit_graph"],
                "captions": post["orig_captions"], "captions_en": post["orig_captions_en"],
            })
        elif post["orig_image_name"]:
            image = (f'<img class="post-image" src="/media/'
                     f'{esc(post["orig_image_name"])}" '
                     f'alt="{esc(post["orig_image_alt"] or "Фото з оригінального допису")}"'
                     f'{self._dims_attr(post, "orig_")} '
                     f'loading="lazy" decoding="async">')
        return f"""
          <div class="repost-embed">
            <p class="muted">{icon("repost")} {self._tr("original")}:
              <a class="author-name" href="/profile/{quote(post["orig_username"])}">{esc(post["orig_display_name"])}</a>
              <span>@{esc(post["orig_username"])}</span></p>
            {f'<p class="post-body">{linkify_hashtags(post["orig_body"])}</p>' if post["orig_body"] else ""}
            {image}
          </div>"""

    def _repost_form(self, viewer: sqlite3.Row | None,
                     post: sqlite3.Row) -> str:
        if viewer is None:
            return ""
        return f"""
            <details class="post-menu">
              <summary>{icon("repost")} {self._tr("share_post", viewer)}</summary>
              <div class="post-menu-body">
                <form method="post" action="/posts" class="form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <input type="hidden" name="repost_of" value="{post["id"]}">
                  <label>{self._tr("your_comment", viewer)} <span class="muted">({self._tr("optional", viewer)})</span>
                    <textarea name="body" rows="2" maxlength="{LIMITS["post"]}"
                              placeholder="{self._tr("what_think", viewer)}"></textarea>
                  </label>
                  <button type="submit" class="btn btn-primary">{self._tr("share", viewer)}</button>
                </form>
              </div>
            </details>"""

    def _group_media_login(self, post: sqlite3.Row, viewer: sqlite3.Row | None) -> str:
        # Public group text is visible to guests. serve_media requires a session
        # for group uploads, so don't emit thumbnails or broken media URLs.
        if viewer is not None or not post["image_name"] or not post["group_id"]:
            return ""
        return (f'<a class="post-unavailable group-media-login" href="/login">'
                f'{icon("camera")}{self._p("Увійдіть, щоб переглянути медіа спільноти")}</a>')

    def _duet_pair(self, post: sqlite3.Row) -> str:
        """Відео дуєту поруч з оригіналом; звичайний допис — просто медіа."""
        try:
            duet_of = post["duet_of_id"]
        except (KeyError, IndexError):
            duet_of = None
        if not duet_of:
            return self._post_image(post)
        own = self._post_image(post)
        if post["duet_image_name"] and MEDIA_NAME_RE.fullmatch(
                post["duet_image_name"]):
            original = (
                f'<figure class="duet-side">'
                f'<video class="post-image post-video" controls '
                f'preload="none" src="/media/{post["duet_image_name"]}" '
                f'aria-label="{esc(post["duet_image_alt"] or "Оригінальне відео")}"></video>'
                f'<figcaption class="muted">{icon("video")} '
                f'<a href="/profile/{quote(post["duet_username"] or "")}">'
                f'@{esc(post["duet_username"] or "")}</a></figcaption></figure>')
        else:
            original = ('<figure class="duet-side"><p class="muted">'
                        'Оригінальне відео видалено.</p></figure>')
        return (f'<div class="duet-pair"><figure class="duet-side">{own}'
                f'<figcaption class="muted">@{esc(post["username"])}'
                f'</figcaption></figure>{original}</div>')

    def _duet_form(self, viewer: sqlite3.Row | None,
                   post: sqlite3.Row) -> str:
        if viewer is None:
            return ""
        try:
            if post["media_kind"] != "video" or not post["duets_allowed"]:
                return ""
        except (KeyError, IndexError):
            return ""
        return f"""
            <details class="post-menu">
              <summary>{icon("play")} {self._p('Дуєт')}</summary>
              <div class="post-menu-body">
                <form method="post" action="/posts" class="form"
                      enctype="multipart/form-data">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <input type="hidden" name="duet_of" value="{post["id"]}">
                  <label>Ваше відео поруч з оригіналом
                    <input type="file" name="image" required
                           accept="video/mp4,video/webm">
                  </label>
                  <label>Підпис <span class="muted">(необов'язково)</span>
                    <textarea name="body" rows="2" maxlength="{LIMITS["post"]}"
                              placeholder="Ваш дуєт…"></textarea>
                  </label>
                  <button type="submit" class="btn btn-primary">{self._p('Опублікувати дуєт')}</button>
                </form>
              </div>
            </details>"""

    def _group_chip(self, post: sqlite3.Row) -> str:
        try:
            slug, name = post["group_slug"], post["group_name"]
        except (KeyError, IndexError):
            return ""
        if not slug:
            return ""
        return (f'<a class="chip group-chip" href="/groups/{quote(slug)}">'
                f'{icon("users")} {esc(name)}</a>')

    EDIT_FILTERS = {"none", "dawn", "plum", "warm", "mono"}
    EDIT_SPEEDS = {0.5, 0.75, 1.0, 1.25, 1.5, 2.0}

    @classmethod
    def _photo_available(self, name: str) -> bool:
        """A missing upload cannot serve as a feed image or profile cover."""
        return bool(name and MEDIA_NAME_RE.fullmatch(name)
                    and _media_derived_exists(Path(self.upload_dir) / name))

    def _post_image(self, post: sqlite3.Row, autoplay: bool = False) -> str:
        try:
            image_name = post["image_name"]
            image_alt = post["image_alt"]
        except (KeyError, IndexError):
            return ""
        if not image_name or not MEDIA_NAME_RE.fullmatch(image_name):
            return ""
        try:
            media_kind = post["media_kind"]
        except (KeyError, IndexError):
            media_kind = "image"
        if media_kind == "video":
            # preload="none" і поза Watch: стрічка/профіль/пошук із
            # багатьма відеодописами не мають тягнути метадані кожного
            # відео до взаємодії — як дует-оригінал, історії й голосові.
            attrs = ('controls muted loop playsinline preload="none"'
                     ' data-autoplay-video'
                     if autoplay else 'controls preload="none"')
            try:
                captions = post["captions"]
            except (KeyError, IndexError):
                captions = ""
            track = (f'<track kind="captions" src="/posts/{post["id"]}'
                     f'/captions.vtt" label="Субтитри" default>'
                     if captions else "")
            try:
                captions_en = post["captions_en"]
            except (KeyError, IndexError):
                captions_en = ""
            if captions_en:
                track += (f'<track kind="captions" srclang="en" '
                          f'src="/posts/{post["id"]}/captions.vtt?lang=en" '
                          f'label="English">')
            stem = image_name.rsplit(".", 1)[0]
            upload = Path(self.upload_dir)
            poster = (f' poster="/media/{stem}.poster.jpg"'
                      if _media_derived_exists(
                          upload / f"{stem}.poster.jpg") else "")
            hls_name = ("master.m3u8"
                        if _media_derived_exists(
                            upload / f"{stem}-hls" / "master.m3u8")
                        else "index.m3u8")
            hls = (f' data-hls="/media/{stem}-hls/{hls_name}"'
                   if _media_derived_exists(
                       upload / f"{stem}-hls" / hls_name)
                   else "")
            graph = self._edit_graph(post)
            edit_attrs = ""
            if graph["cover_at"] and not autoplay:
                edit_attrs += f' data-cover-at="{graph["cover_at"]}"'
            if graph["trim_start"]:
                edit_attrs += f' data-trim-start="{graph["trim_start"]}"'
            if graph["trim_end"]:
                edit_attrs += f' data-trim-end="{graph["trim_end"]}"'
            if graph["speed"] != 1.0:
                edit_attrs += f' data-speed="{graph["speed"]}"'
            filter_cls = (f' filter-{graph["filter"]}'
                          if graph["filter"] != "none" else "")
            video = (f'<video class="post-image post-video{filter_cls}" '
                    f'src="/media/{image_name}" {attrs}{poster}{hls}{edit_attrs} '
                    f'aria-label="{esc(image_alt or "Відео у дописі")}">'
                    f'{track}</video>')
            overlays = ""
            if graph["avatar_overlay"]:
                try:
                    author = esc(post["username"])
                except (KeyError, IndexError):
                    author = ""
                overlays += (f'<span class="video-avatar-overlay pos-{graph["overlay_pos"]}" '
                             f'aria-hidden="true">@{author}</span>')
            if graph["text_overlay"]:
                overlays += (f'<span class="video-text-overlay">'
                             f'{esc(graph["text_overlay"])}</span>')
            if overlays:
                return f'<span class="video-wrap">{video}{overlays}</span>'
            return video
        if not self._photo_available(image_name):
            return (f'<span class="post-unavailable">{icon("camera")}'
                    f'{self._p("Зображення недоступне")}</span>')
        return (f'<img class="post-image" src="/media/{image_name}" '
                f'alt="{esc(image_alt)}"{self._dims_attr(post)} '
                'loading="lazy" decoding="async">')

    def _profile_safety_controls(self, viewer: sqlite3.Row | None,
                                 profile: sqlite3.Row, is_own: bool) -> str:
        if viewer is None or is_own:
            return ""
        blocked = bool(profile["i_blocked"])
        label = self._tr("unblock", viewer) if blocked else self._tr("block", viewer)
        return f"""
            <form method="post" action="/users/{quote(profile["username"])}/block"
                  class="inline-form"
                  data-confirm="{label} @{esc(profile["username"])}?">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">{label}</button>
            </form>
            <details class="post-menu">
              <summary>{self._tr("report", viewer)}</summary>
              <div class="post-menu-body">
                <form method="post" action="/report/user/{profile["id"]}" class="form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  {'<select name="category" aria-label="Категорія скарги">' + ''.join(f'<option value="{code}">{label}</option>' for code, (label, _p) in REPORT_CATEGORIES.items()) + '</select>'}<input type="text" name="reason" maxlength="300" required
                         placeholder="{self._tr("report_reason", viewer)}" aria-label="{self._tr("report_reason", viewer)}">
                  <button type="submit" class="btn btn-secondary">{self._tr("send_report", viewer)}</button>
                </form>
              </div>
            </details>"""

    def _report_form(self, viewer, target_type: str, target_id: int,
                     label: str = "Поскаржитися") -> str:
        """Форма скарги з категорією для будь-якого типу контенту."""
        if viewer is None:
            return ""
        options = "".join(
            f'<option value="{code}">{text}</option>'
            for code, (text, _pr) in REPORT_CATEGORIES.items())
        return f"""
            <details class="post-menu"><summary>{icon("shield")} {esc(label)}</summary>
              <form method="post" action="/report/{target_type}/{target_id}" class="form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <select name="category" aria-label="Категорія скарги">{options}</select>
                <input type="text" name="reason" maxlength="300" required
                       placeholder="{self._tr("report_reason", viewer)}"
                       aria-label="{self._tr("report_reason", viewer)}">
                <button type="submit" class="btn btn-secondary">{self._tr("send_report", viewer)}</button>
              </form>
            </details>"""

    def _report_controls(self, viewer: sqlite3.Row | None,
                         post: sqlite3.Row) -> str:
        if viewer is None or viewer["id"] == post["author_id"]:
            return ""
        return f"""
            <details class="post-menu">
              <summary>{icon("dots")} {self._tr("post_actions", viewer)}</summary>
              <div class="post-menu-body">
                <form method="post" action="/report/post/{post["id"]}" class="form">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  {'<select name="category" aria-label="Категорія скарги">' + ''.join(f'<option value="{code}">{label}</option>' for code, (label, _p) in REPORT_CATEGORIES.items()) + '</select>'}<input type="text" name="reason" maxlength="300" required
                         placeholder="{self._tr("report_reason", viewer)}" aria-label="{self._tr("report_reason", viewer)}">
                  <button type="submit" class="btn btn-secondary">{self._tr("report", viewer)}</button>
                </form>
                <form method="post" action="/posts/{post["id"]}/show-less">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">
                    {self._tr("show_less", viewer)}</button>
                </form>
                <form method="post" action="/users/{quote(post["username"])}/block"
                      data-confirm="Заблокувати @{esc(post["username"])}?">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">{self._tr("block_author", viewer)}</button>
                </form>
              </div>
            </details>"""

    def _watch_window(self, conn, viewer_id, sql, params, limit, offset):
        """Count only playable clips towards Watch's offset and page size."""
        upload = Path(self.upload_dir)
        clips = []
        # Most pages need a single bounded query. Refill in batches when an
        # original was hidden or its file is missing, using the same ordering.
        size = min(200, max(16, limit + offset))
        batch = conn.execute(sql, params + [size, 0]).fetchall()
        cursor = None
        while batch:
            for row in self._hide_blocked_embeds(conn, batch, viewer_id):
                name = row["image_name"] or row["orig_image_name"]
                if (not name or not name.endswith((".mp4", ".webm"))
                        or not MEDIA_NAME_RE.fullmatch(name)
                        or not _media_derived_exists(upload / name)):
                    continue
                if offset:
                    offset -= 1
                    continue
                clips.append(row)
                if len(clips) >= limit:
                    return clips
            if len(batch) < size:
                break
            if cursor is None:
                # Continue the ordered scan once, without restarting it for
                # every block of unavailable items.
                cursor = conn.execute(sql, params + [-1, size])
            batch = cursor.fetchmany(size)
        return clips

    def _fetch_posts(self, conn: sqlite3.Connection, viewer_id: int | None,
                     author_id: int | None = None, limit: int = 50,
                     offset: int = 0, mode: str = "latest",
                     group_id: int | None = None,
                     before_id: int | None = None, *,
                     video_only: bool = False, lookahead: bool = False,
                     mood: str = "", newer_than: tuple[str, int] | None = None) -> tuple[list, dict]:
        """Дописи стрічки. mode: latest | following | foryou (ранжування).

        Ранжування «Для вас» прозоре: лайки й коментарі, бонус за підписку
        та свіжість. Користувач завжди може перемкнутися на хронологію
        або лише підписки — контроль лишається за ним.
        """
        self._publish_due(conn)
        conditions: list[str] = [
            "(p.status = 'published' OR p.author_id = ?)",
            "(p.audience = 'public' OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM close_friends cf"
            " WHERE cf.owner_id = p.author_id AND cf.friend_id = ?))",
            "(p.held = 0 OR p.author_id = ?)",
            "(u.is_private = 0 OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM follows pf"
            " WHERE pf.follower_id = ? AND pf.following_id = p.author_id))",
            # Приватна група: допис бачать лише учасники (audit-sec7 P0).
            "(p.group_id IS NULL OR p.author_id = ? OR EXISTS("
            "SELECT 1 FROM groups gg WHERE gg.id = p.group_id AND"
            " (gg.privacy = 'public' OR EXISTS(SELECT 1 FROM group_members gm"
            "  WHERE gm.group_id = gg.id AND gm.user_id = ?))))",
            "(p.author_id = ? OR u.age_band = '18+'"
            " OR EXISTS(SELECT 1 FROM users v WHERE v.id = ?"
            "  AND v.age_band != '18+'))"]
        params: list = [viewer_id or 0] * sum(c.count("?") for c in conditions)
        if video_only:
            # Keep the ordinary visibility policy and further restrict Watch.
            # An attached photo takes precedence over any video being quoted.
            conditions.extend([
                "p.status = 'published' AND p.held = 0",
                "((p.media_kind = 'video' AND p.image_name IS NOT NULL)"
                " OR (p.image_name IS NULL AND p.repost_of_id IS NOT NULL"
                " AND op.media_kind = 'video' AND op.image_name IS NOT NULL"
                " AND op.status = 'published' AND op.held = 0"
                " AND op.audience = 'public' AND op.group_id IS NULL"
                " AND (ou.age_band = '18+' OR EXISTS(SELECT 1 FROM users v"
                " WHERE v.id = ? AND v.age_band != '18+'))))",
            ])
            params.append(viewer_id or 0)
            if not viewer_id:
                # Even public group uploads require a session in serve_media.
                conditions.append("p.group_id IS NULL")
        if viewer_id:
            conditions.append(
                "NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                " (b.blocker_id = ? AND b.blocked_id = p.author_id)"
                " OR (b.blocker_id = p.author_id AND b.blocked_id = ?))")
            params.extend([viewer_id, viewer_id])
        if before_id is not None:
            conditions.append("p.id < ?")
            params.append(before_id)
        if author_id is not None:
            conditions.append(
                "(p.author_id = ? OR p.id IN"
                " (SELECT pc.post_id FROM post_collaborators pc"
                "  WHERE pc.user_id = ? AND pc.status = 'accepted'))")
            params.extend([author_id, author_id])
        if group_id is not None:
            conditions.append("p.group_id = ?")
            params.append(group_id)
        if mode == "foryou" and viewer_id:
            conditions.append(
                "NOT EXISTS(SELECT 1 FROM feed_less fl"
                " WHERE fl.user_id = ? AND fl.author_id = p.author_id)")
            conditions.append(
                "NOT EXISTS(SELECT 1 FROM feed_hidden_posts hp"
                " WHERE hp.user_id = ? AND hp.post_id = p.id)")
            params.extend([viewer_id, viewer_id])
        if mode == "following" and viewer_id:
            conditions.append(
                "(p.author_id = ? OR EXISTS(SELECT 1 FROM follows f"
                " WHERE f.follower_id = ? AND f.following_id = p.author_id)"
                " OR EXISTS(SELECT 1 FROM post_collaborators pc"
                " JOIN follows cf ON cf.follower_id = ?"
                " AND cf.following_id = pc.user_id"
                " WHERE pc.post_id = p.id AND pc.status = 'accepted'))")
            params.extend([viewer_id, viewer_id, viewer_id])
        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        if newer_than is not None:
            # Use exactly the timeline's audience filters. Do not fetch bodies,
            # comments, or create impressions while a reader is away from the top.
            return conn.execute(f"""
                SELECT 1 FROM posts p JOIN users u ON u.id=p.author_id {where}
                AND p.status='published' AND p.held=0 AND p.author_id<>?
                AND (p.created_at,p.id) > (?,?) LIMIT 1
            """, (*params, viewer_id, *newer_than)).fetchall(), {}
        # «Для вас»: вікно свіжих кандидатів за індексом, скоринг — у
        # Python (reco.py), а не score по всій таблиці на кожен запит.
        order = ("ORDER BY p.pinned DESC, p.created_at DESC, p.id DESC"
                 if author_id is not None else
                 "ORDER BY p.created_at DESC, p.id DESC")
        fetch_limit = limit
        if mode == "foryou" and viewer_id and author_id is None \
                and group_id is None:
            fetch_limit = min(200, (limit + offset) * 4)
        # Count the same visible posts as the profile gallery, before LIMIT.
        # Avoid both a separate, less restrictive query and a count on feed requests.
        count_sql = "COUNT(*) OVER () AS profile_total," if author_id is not None else ""
        select_sql = f"""
            SELECT {count_sql} p.*, u.username, u.display_name, u.avatar_config, u.is_ai AS author_is_ai,
                   g.slug AS group_slug, g.name AS group_name,
                   EXISTS(SELECT 1 FROM likes l WHERE l.post_id = p.id AND l.user_id = ?)
                       AS liked_by_me,
                   EXISTS(SELECT 1 FROM follows f
                          WHERE f.follower_id = ? AND f.following_id = p.author_id)
                       AS author_followed,
                   EXISTS(SELECT 1 FROM bookmarks bm
                          WHERE bm.post_id = p.id AND bm.user_id = ?)
                       AS saved_by_me,
                   op.body AS orig_body, op.image_name AS orig_image_name,
                   op.image_alt AS orig_image_alt,
                   op.media_kind AS orig_media_kind, op.edit_graph AS orig_edit_graph,
                   (op.captions != '') AS orig_captions, (op.captions_en != '') AS orig_captions_en,
                   op.media_width AS orig_media_width,
                   op.media_height AS orig_media_height,
                   ou.username AS orig_username,
                   ou.display_name AS orig_display_name,
                   dp.image_name AS duet_image_name,
                   dp.image_alt AS duet_image_alt,
                   du.username AS duet_username,
                   du.display_name AS duet_display_name
            FROM posts p JOIN users u ON u.id = p.author_id
            LEFT JOIN groups g ON g.id = p.group_id
            LEFT JOIN posts op ON op.id = p.repost_of_id
            LEFT JOIN users ou ON ou.id = op.author_id
            LEFT JOIN posts dp ON dp.id = p.duet_of_id
            LEFT JOIN users du ON du.id = dp.author_id
            {where}
            {{order}}
            LIMIT ? OFFSET ?
            """
        # SELECT adds liked_by_me, author_followed and saved_by_me before WHERE.
        params = [viewer_id or 0] * 3 + params

        def window(sort, count, skip):
            sql = select_sql.format(order=sort)
            if video_only:
                return self._watch_window(conn, viewer_id, sql, params, count, skip)
            return conn.execute(sql, params + [count, skip]).fetchall()

        posts = window(order, fetch_limit, 0 if fetch_limit != limit else offset)
        if mode == "foryou" and viewer_id and author_id is None \
                and group_id is None:
            # Квоти кандидатів (№83): свіжі + якісні за 7 днів, щоб
            # добрий учорашній допис не губився поза вікном свіжих.
            quality = window("ORDER BY (p.like_count + p.comment_count * 2)"
                             " DESC, p.id DESC", 50, 0)
            seen_ids = {p["id"] for p in posts}
            posts = list(posts) + [p for p in quality
                                   if p["id"] not in seen_ids]
        self._why = {}
        if mode == "foryou" and viewer_id and author_id is None \
                and group_id is None:
            posts = self._rank_foryou(conn, posts, viewer_id, limit, offset,
                                       lookahead=lookahead, video_only=video_only,
                                       mood=mood if video_only else "")
        comments_by_post: dict[int, list] = {p["id"]: [] for p in posts}
        if video_only:
            # Watch renders comment counts and authors only. Embedded posts
            # have already passed the visibility check in _watch_window.
            self._record_views(conn, posts[:limit - int(lookahead)], viewer_id)
            self._post_pictures(conn, viewer_id, posts, comments_by_post)
            return posts, comments_by_post
        if posts:
            placeholders = ",".join("?" for _ in posts)
            rows = conn.execute(
                f"""
                SELECT * FROM (
                    SELECT c.*, u.username, u.display_name, u.avatar_config, u.is_ai,
                           ROW_NUMBER() OVER (
                               PARTITION BY c.post_id ORDER BY c.id DESC
                           ) AS rn
                    FROM comments c JOIN users u ON u.id = c.author_id
                    WHERE c.post_id IN ({placeholders})
                      AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                          (b.blocker_id = ? AND b.blocked_id = c.author_id)
                          OR (b.blocker_id = c.author_id AND b.blocked_id = ?))
                ) WHERE rn <= 3 ORDER BY post_id, id ASC
                """,
                [p["id"] for p in posts] + [viewer_id or 0, viewer_id or 0],
            ).fetchall()
            for row in rows:
                comments_by_post[row["post_id"]].append(row)
        posts = self._hide_blocked_embeds(conn, posts, viewer_id)
        self._record_views(conn, posts[:limit - int(lookahead)], viewer_id)
        self._polls = self._attach_polls(conn, posts, viewer_id)
        self._reactions = self._attach_reactions(conn, posts, viewer_id)
        self._collaborators = self._attach_collaborators(
            conn, posts, viewer_id)
        self._post_pictures(conn, viewer_id, posts, comments_by_post)
        return posts, comments_by_post

    def _attach_collaborators(self, conn, posts, viewer_id):
        result = {p["id"]: [] for p in posts}
        if not posts:
            return result
        placeholders = ",".join("?" for _ in posts)
        rows = conn.execute(
            "SELECT pc.post_id, pc.user_id, pc.status, u.username,"
            " u.display_name FROM post_collaborators pc"
            " JOIN users u ON u.id = pc.user_id"
            f" WHERE pc.post_id IN ({placeholders})"
            " AND (pc.status = 'accepted' OR pc.user_id = ?"
            " OR EXISTS(SELECT 1 FROM posts pp WHERE pp.id = pc.post_id"
            " AND pp.author_id = ?))"
            " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
            " (b.blocker_id = ? AND b.blocked_id = pc.user_id)"
            " OR (b.blocker_id = pc.user_id AND b.blocked_id = ?))"
            " ORDER BY pc.created_at, pc.user_id",
            [p["id"] for p in posts] + [viewer_id or 0] * 4).fetchall()
        for row in rows:
            result[row["post_id"]].append(row)
        return result

    @staticmethod
    def _rank_foryou(self, conn: sqlite3.Connection, posts: list,
                     viewer_id: int, limit: int, offset: int, *,
                     lookahead=False, video_only=False, mood="") -> list:
        """Етап 1 рекомендацій: прозорий скоринг + MMR (reco.py).

        Оптимізуємо задоволеність (збереження/додивлення/підписки),
        не час у застосунку. Неповнолітнім — без поведінкового профілю.
        """
        if not posts:
            return posts
        now = datetime.now(timezone.utc)
        # Keep the mood queue separate without recording the chosen mood.
        mode = "watch_mix" if mood else ("watch" if video_only else "foryou")
        personalize = self._personalizes(conn, viewer_id)
        # Reuse recent page positions to continue a ranked stream. Applying
        # the offset again after demoting page one used to skip a whole page.
        history = conn.execute(
            "SELECT post_id, mode, position FROM post_impressions"
            " WHERE user_id = ? AND created_at >= ?"
            " ORDER BY created_at DESC, id DESC LIMIT 1000",
            (viewer_id, (now - timedelta(days=7)).isoformat())).fetchall() if personalize else []
        seen_ids: dict[int, int] = {}
        stream = []
        for row in history:
            pid = row["post_id"]
            seen_ids[pid] = seen_ids.get(pid, 0) + 1
            if row["mode"] == mode and len(stream) < offset:
                stream.append(row)
        skip = offset
        if (offset and len(stream) == offset and all(
                row["position"] == offset - i - 1 for i, row in enumerate(stream))):
            previous = {row["post_id"] for row in stream}
            posts = [post for post in posts if post["id"] not in previous]
            skip = 0
        if not posts:
            return []

        profile = reco.UserProfile()
        if personalize:
            for row in conn.execute(
                    "SELECT kind, key, weight, updated_at FROM user_interests"
                    " WHERE user_id = ? AND updated_at >= ?"
                    " ORDER BY updated_at DESC LIMIT 512",
                    (viewer_id, (now - timedelta(days=180)).isoformat())):
                try:
                    updated = datetime.fromisoformat(row["updated_at"])
                    days = max(0.0, (now - updated).total_seconds() / 86400)
                except (TypeError, ValueError):
                    continue
                weight = reco.decay(row["weight"], days)
                if row["kind"] == "tag":
                    profile.tag_weights[row["key"]] = weight
                elif row["kind"] == "style":
                    profile.style_weights[row["key"]] = weight
                elif row["kind"] == "author" and row["key"].isdecimal():
                    profile.author_weights[int(row["key"])] = weight
        profile.followed_authors = {post["author_id"] for post in posts if post["author_followed"]}
        author_ids = list({post["author_id"] for post in posts})
        profile.close_friends = {row[0] for row in conn.execute(
            "SELECT friend_id FROM close_friends WHERE owner_id = ?"
            f" AND friend_id IN ({','.join('?' for _ in author_ids)})", [viewer_id, *author_ids])}
        ids = [post["id"] for post in posts]
        placeholders = ",".join("?" for _ in ids)
        tags_by_post: dict[int, set] = {pid: set() for pid in ids}
        for row in conn.execute(
                f"SELECT post_id, tag FROM post_tags"
                f" WHERE post_id IN ({placeholders})", ids):
            tags_by_post[row["post_id"]].add(row["tag"])
        saves = {row["post_id"]: row["c"] for row in conn.execute(
            f"SELECT post_id, COUNT(*) AS c FROM bookmarks"
            f" WHERE post_id IN ({placeholders}) GROUP BY post_id", ids)}
        impressions = {row["post_id"]: row["c"] for row in conn.execute(
            f"SELECT i.post_id, COUNT(*) AS c FROM post_impressions i"
            f" JOIN posts p ON p.id = i.post_id WHERE i.user_id != p.author_id"
            f" AND i.post_id IN ({placeholders}) GROUP BY i.post_id", ids)}
        completions = {row["post_id"]: row["a"] for row in conn.execute(
            f"SELECT post_id, AVG(fraction) AS a FROM post_completions"
            f" WHERE post_id IN ({placeholders}) GROUP BY post_id", ids)}
        followers = {row["following_id"]: row["c"] for row in conn.execute(
            "SELECT following_id, COUNT(*) AS c FROM follows"
            f" WHERE following_id IN ({','.join('?' for _ in author_ids)})"
            " GROUP BY following_id", author_ids)}
        by_id = {}
        reco_posts = []
        for post in posts:
            by_id[post["id"]] = post
            try:
                created = datetime.fromisoformat(post["created_at"])
                age_hours = max(
                    0.0, (now - created).total_seconds() / 3600)
            except ValueError:
                age_hours = 72.0
            reco_posts.append(reco.Post(
                id=post["id"], author_id=post["author_id"],
                age_hours=age_hours, tags=tags_by_post[post["id"]],
                likes=post["like_count"], comments=post["comment_count"],
                saves=saves.get(post["id"], 0),
                impressions=impressions.get(post["id"], 0),
                completion=completions.get(post["id"], 0.0) or 0.0,
                author_followers=followers.get(post["author_id"], 0)))
        ranked = reco.rank(profile, reco_posts,
                           limit=min(len(reco_posts), skip + limit),
                           seen_ids=seen_ids,
                           preferred={p["id"] for p in posts
                                      if reco.mood_match(mood, p["body"] or p["orig_body"])}
                           if mood else ())
        page = ranked[skip:skip + limit]
        self._why = {post.id: reasons for post, _score, reasons in page}
        if not personalize:
            return [by_id[post.id] for post, _s, _r in page]
        # Покази — не критичні: GET стрічки ніколи не чекає write-lock
        # і не падає на піку. Зайнята база — показ просто пропускаємо.
        try:
            stamp = now_iso()
            conn.execute("PRAGMA busy_timeout = 50")
            try:
                with conn:
                    conn.executemany(
                    "INSERT INTO post_impressions"
                    " (user_id, post_id, mode, position, created_at)"
                    " VALUES (?, ?, ?, ?, ?)",
                    [(viewer_id, post.id, mode, offset + position, stamp)
                     for position, (post, _s, _r) in enumerate(page[:limit - int(lookahead)])])
            finally:
                conn.execute("PRAGMA busy_timeout = 5000")
        except sqlite3.Error:
            pass
        return [by_id[post.id] for post, _s, _r in page]

    def _learn_interests(self, conn: sqlite3.Connection, user_id: int,
                         post_id: int, weight: float) -> None:
        """Враховуємо й дописи без хештегів. Скидання видаляє обидва типи сигналів."""
        if not self._personalizes(conn, user_id):
            return
        rows = conn.execute(
            "SELECT p.author_id, t.tag FROM posts p LEFT JOIN post_tags t ON t.post_id = p.id"
            " WHERE p.id = ? AND p.author_id != ? AND p.status = 'published' AND p.held = 0",
            (post_id, user_id)).fetchall()
        if not rows:
            return
        stamp = now_iso()
        signals = [("author", str(rows[0]["author_id"]))]
        signals.extend(("tag", row["tag"]) for row in rows if row["tag"])
        conn.executemany(
            "INSERT INTO user_interests (user_id, kind, key, weight,"
            " updated_at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(user_id, kind, key) DO UPDATE SET"
            " weight = MIN(5.0, weight + excluded.weight),"
            " updated_at = excluded.updated_at",
            [(user_id, kind, key, weight, stamp) for kind, key in signals])

    def _record_views(self, conn: sqlite3.Connection, posts: list,
                      viewer_id: int | None) -> None:
        """Перегляд = показ у стрічці; один на глядача/допис/день,
        власні дописи не рахуються."""
        if not viewer_id or not posts:
            return
        today = now_iso()[:10]
        rows = [(post["id"], viewer_id, today) for post in posts
                if post["author_id"] != viewer_id]
        if not rows:
            return
        try:
            conn.execute("PRAGMA busy_timeout = 50")
            try:
                with conn:
                    conn.executemany(
                    "INSERT OR IGNORE INTO post_views"
                    " (post_id, viewer_id, viewed_on) VALUES (?, ?, ?)",
                    rows)
            finally:
                conn.execute("PRAGMA busy_timeout = 5000")
        except sqlite3.Error:
            pass

    def _hide_blocked_embeds(self, conn: sqlite3.Connection,
                             posts: list, viewer_id: int | None) -> list:
        """Перевірити всі оригінали ще раз перед показом, одним запитом."""
        ids = {p[field] for p in posts for field in ("repost_of_id", "duet_of_id")
               if p[field] is not None}
        if not ids:
            return posts
        if viewer_id:
            originals = self._visible_posts(conn, viewer_id, ids)
        else:
            marks = ",".join("?" for _ in ids)
            originals = conn.execute(
                f"""SELECT p.id, p.status, p.held, p.audience, p.group_id
                    FROM posts p JOIN users u ON u.id = p.author_id
                    WHERE p.id IN ({marks}) AND u.is_private = 0
                      AND u.age_band = '18+'""", tuple(ids))
        visible = {row["id"] for row in originals
                   if row["status"] == "published" and not row["held"]
                   and row["audience"] == "public" and row["group_id"] is None}
        if visible == ids:
            return posts
        result = []
        for post in posts:
            post = dict(post)
            if post["repost_of_id"] and post["repost_of_id"] not in visible:
                for key in ("orig_body", "orig_image_name", "orig_image_alt",
                            "orig_media_width", "orig_media_height", "orig_media_kind",
                            "orig_edit_graph", "orig_captions", "orig_captions_en",
                            "orig_username", "orig_display_name"):
                    post[key] = None
            if post["duet_of_id"] and post["duet_of_id"] not in visible:
                for key in ("duet_image_name", "duet_image_alt",
                            "duet_username", "duet_display_name"):
                    post[key] = None
            result.append(post)
        return result

    def _attach_reactions(self, conn: sqlite3.Connection, posts: list,
                          viewer_id: int | None) -> dict:
        if not posts:
            return {}
        ids = [p["id"] for p in posts]
        placeholders = ",".join("?" for _ in ids)
        result: dict[int, dict] = {
            pid: {"counts": {}, "mine": None} for pid in ids}
        for row in conn.execute(
                f"SELECT post_id, emoji, COUNT(*) AS c FROM post_reactions"
                f" WHERE post_id IN ({placeholders})"
                f" GROUP BY post_id, emoji", ids):
            result[row["post_id"]]["counts"][row["emoji"]] = row["c"]
        if viewer_id:
            for row in conn.execute(
                    f"SELECT post_id, emoji FROM post_reactions"
                    f" WHERE post_id IN ({placeholders}) AND user_id = ?",
                    ids + [viewer_id]):
                result[row["post_id"]]["mine"] = row["emoji"]
        return result


    def _view_count(self, post) -> int:
        views = getattr(self, "_post_views", {})
        return views.get(post["id"], 0)

    def _reaction_bar(self, viewer: sqlite3.Row | None,
                      post: sqlite3.Row) -> str:
        data = getattr(self, "_reactions", {}).get(post["id"])
        if data is None:
            return ""
        buttons = []
        for emoji, label in REACTION_EMOJIS.items():
            count = data["counts"].get(emoji, 0)
            mine = data["mine"] == emoji
            if viewer is not None:
                buttons.append(
                    f'<button type="button" class="reaction-btn'
                    f'{" mine" if mine else ""}" '
                    f'data-reaction="{post["id"]}" data-emoji="{emoji}" '
                    f'aria-pressed="{"true" if mine else "false"}" '
                    f'aria-label="{esc(label)}">'
                    f'{emoji}<span data-reaction-count>'
                    f'{count if count else ""}</span></button>')
            elif count:
                buttons.append(
                    f'<span class="reaction-btn">{emoji} {count}</span>')
        total = sum(data["counts"].values())
        summary = icon("smile") + (f'<span>{total}</span>' if total else "")
        return (f'<details class="reaction-menu"><summary '
                f'aria-label="{self._p("Реакції")}">{summary}</summary>'
                f'<div class="reaction-bar" role="group" '
                f'aria-label="{self._p("Реакції")}">{"".join(buttons)}</div></details>')

    def _attach_polls(self, conn: sqlite3.Connection, posts: list,
                      viewer_id: int | None) -> dict:
        """Опитування для набору дописів: {post_id: {...}} одним запитом."""
        if not posts:
            return {}
        ids = [p["id"] for p in posts]
        placeholders = ",".join("?" for _ in ids)
        polls: dict[int, dict] = {}
        for row in conn.execute(
                f"SELECT * FROM polls WHERE post_id IN ({placeholders})",
                ids).fetchall():
            polls[row["post_id"]] = {"id": row["id"],
                                     "question": row["question"],
                                     "options": [], "total": 0, "my_vote": None}
        if not polls:
            return polls
        poll_ids = [p["id"] for p in polls.values()]
        ph = ",".join("?" for _ in poll_ids)
        by_poll = {p["id"]: p for p in polls.values()}
        for row in conn.execute(
                f"""
                SELECT o.*, (SELECT COUNT(*) FROM poll_votes v
                             WHERE v.option_id = o.id) AS votes
                FROM poll_options o WHERE o.poll_id IN ({ph})
                ORDER BY o.position
                """, poll_ids).fetchall():
            poll = by_poll[row["poll_id"]]
            poll["options"].append({"id": row["id"], "label": row["label"],
                                    "votes": row["votes"]})
            poll["total"] += row["votes"]
        if viewer_id:
            for row in conn.execute(
                    f"SELECT poll_id, option_id FROM poll_votes"
                    f" WHERE poll_id IN ({ph}) AND user_id = ?",
                    poll_ids + [viewer_id]).fetchall():
                by_poll[row["poll_id"]]["my_vote"] = row["option_id"]
        return polls

    def _page_number(self) -> int:
        try:
            return max(1, min(1000, int(self.query.get("page", ["1"])[0])))
        except (ValueError, TypeError):
            return 1

    # -- сторінки ------------------------------------------------------------

    def _disk_free_mb(self) -> int | None:
        try:
            return shutil.disk_usage(self.upload_dir).free // (1024 * 1024)
        except OSError:
            return None

    def _media_guard(self, conn, user, incoming_bytes: int, *, replacing_photo=False) -> str | None:
        """Захист тому бети: вільний диск і квота медіа користувача.

        DISK_MIN_FREE_MB (типово 256): нижче — нові завантаження
        відхиляються, щоб SQLite не впала від повного диска.
        USER_MEDIA_QUOTA_MB (типово 0 = без ліміту): сума файлів
        дописів/історій/голосових, вкладень і фото профілю."""
        free_mb = self._disk_free_mb()
        min_free = _env_int("DISK_MIN_FREE_MB", 256)
        if free_mb is not None and (free_mb - min_free) * 1024 * 1024 < incoming_bytes:
            return ("На сервері закінчується місце. Завантаження "
                    "тимчасово недоступні, команда вже знає.")
        try:
            quota_mb = max(0, int(os.environ.get("USER_MEDIA_QUOTA_MB", "0")))
        except ValueError:
            quota_mb = 0
        if quota_mb > 0:
            names = [r[0] for r in conn.execute(
                "SELECT image_name FROM posts WHERE author_id = ?"
                " AND image_name IS NOT NULL"
                " UNION ALL SELECT image_name FROM stories"
                " WHERE user_id = ? AND image_name IS NOT NULL"
                " UNION ALL SELECT voice_name FROM messages"
                " WHERE sender_id = ? AND voice_name IS NOT NULL"
                " UNION ALL SELECT attach_name FROM messages"
                " WHERE sender_id = ? AND attach_name IS NOT NULL",
                (user["id"], user["id"], user["id"],
                 user["id"])).fetchall()]
            used = 0
            if not replacing_photo:
                photo = conn.execute("SELECT length(photo) FROM profile_photos WHERE user_id=?",
                                     (user["id"],)).fetchone()
                if photo:
                    used += photo[0]
            upload_dir = Path(self.upload_dir)
            for name in names:
                if name and (MEDIA_NAME_RE.fullmatch(name)
                             or ATTACH_NAME_RE.fullmatch(name)):
                    try:
                        used += (upload_dir / name).stat().st_size
                    except OSError:
                        stored = media_bucket.lookup(upload_dir / name)
                        if stored is not None:
                            used += stored.size
            if used + incoming_bytes > quota_mb * 1024 * 1024:
                return (f"Досягнуто ліміту медіа ({quota_mb} МБ). "
                        "Видаліть старі дописи або зверніться в підтримку.")
        return None

    def _serve_range(self, target: Path | media_bucket.StoredVideo, content_type: str,
                     media_cache: str) -> None:
        if isinstance(target, media_bucket.StoredVideo):
            size = target.size
        else:
            try:
                size = target.stat().st_size
            except FileNotFoundError:
                # A verified upload can switch to private storage between is_file and stat.
                stored = media_bucket.lookup(target)
                if stored is None:
                    return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
                target, size, media_cache = stored, stored.size, "private, no-store"
        headers = [("Cache-Control", media_cache),
                   ("Content-Disposition", "inline"),
                   ("Accept-Ranges", "bytes")]
        range_header = self.headers.get("Range") or ""
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
        if match and (match.group(1) or match.group(2)):
            start = int(match.group(1)) if match.group(1) else 0
            end = int(match.group(2)) if match.group(2) else size - 1
            if not match.group(1) and match.group(2):
                start = max(0, size - int(match.group(2)))
                end = size - 1
            if start > end or start >= size:
                return self._send_bytes(
                    b"", content_type, HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE,
                    headers + [("Content-Range", f"bytes */{size}")])
            end = min(end, size - 1)
            headers.append(("Content-Range",
                            f"bytes {start}-{end}/{size}"))
            return self._send_file_slice(
                target, start, end - start + 1, content_type,
                HTTPStatus.PARTIAL_CONTENT, headers)
        # Великі файли (відео) віддаємо потоком шматками, а не цілком
        # у пам'ять: клієнт міг попросити Range на весь файл.
        self._send_file_slice(target, 0, size, content_type,
                              HTTPStatus.OK, headers)

    def _send_file_slice(self, target: Path | media_bucket.StoredVideo, start: int,
                         length: int, content_type: str, status: int,
                         headers: list[tuple[str, str]]) -> None:
        remote = isinstance(target, media_bucket.StoredVideo)
        stream = None
        if self.command != "HEAD":
            try:
                stream = target.open_slice(start, length) if remote else target.open("rb")
            except Exception:
                if remote:
                    return self._error("Відео тимчасово недоступне.", HTTPStatus.SERVICE_UNAVAILABLE)
                stored = media_bucket.lookup(target)
                if stored is not None:
                    return self._serve_range(stored, content_type, "private, no-store")
                return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self._security_headers()
            for key, value in headers:
                self.send_header(key, value)
            self.end_headers()
            if stream is None:
                return
            if not remote:
                stream.seek(start)
            remaining = length
            while remaining > 0:
                chunk = stream.read(min(65536, remaining))
                if not chunk:
                    self.close_connection = True
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except Exception:
            # Headers have already been sent. Never append an error page to video.
            self.close_connection = True
            if not remote:
                raise
        finally:
            if stream is not None:
                stream.close()


    def _home_rails(self, conn, viewer) -> str:
        """Горизонтальні рейки головної: багато речей скролити вбік.

        Безпека: live і маркетплейс — лише дорослому глядачеві;
        спільноти — лише публічні; тренди — агрегат без людей.
        """
        adult = viewer is not None and viewer["age_band"] == "18+"
        rails = []
        lang = self._language(viewer)
        tags = self._trending_tags(conn, limit=12)
        if tags:
            chips = "".join(
                f'<a class="rail-chip" href="/tags/{quote(t["tag"])}">'
                f'<strong>#{esc(t["tag"])}</strong>'
                f'<span>{t["people"]} '
                f'{esc(i18n.plural_word(lang, t["people"], "people"))}'
                f'</span></a>' for t in tags)
            rails.append(
                f'<section class="h-rail-wrap" aria-label="Тренди">'
                f'<div class="h-rail-head"><h2>{self._p("Тренди тижня")}</h2>'
                f'<a href="/trending">{self._p("Усі")}</a></div>'
                f'<div class="h-rail">{chips}</div></section>')
        groups = self._suggested_groups(conn, viewer, 12)
        if groups:
            cards = "".join(
                f'<a class="rail-card" href="/groups/{quote(g["slug"])}">'
                f'<span class="rail-card-icon">{icon("users")}</span>'
                f'<strong>{esc(g["name"])}</strong>'
                f'<span>{g["member_count"]} '
                f'{esc(i18n.plural_word(lang, g["member_count"], "members"))}'
                f'</span></a>' for g in groups)
            rails.append(
                f'<section class="h-rail-wrap" aria-label="Спільноти">'
                f'<div class="h-rail-head"><h2>{self._p("Спільноти")}</h2>'
                f'<a href="/groups">{self._p("Усі")}</a></div>'
                f'<div class="h-rail">{cards}</div></section>')
        if adult:
            live = conn.execute(
                "SELECT ls.id, ls.title, u.username, u.display_name,"
                " u.avatar_config, u.is_ai FROM live_sessions ls"
                " JOIN users u ON u.id = ls.host_id"
                " WHERE ls.ended_at IS NULL AND u.age_band = '18+'"
                " AND u.is_private = 0"
                " AND NOT EXISTS(SELECT 1 FROM blocks b"
                "  WHERE (b.blocker_id = ? AND b.blocked_id = u.id)"
                "     OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                " ORDER BY ls.id DESC LIMIT 12",
                (viewer["id"], viewer["id"])).fetchall()
            if live:
                self._picture_urls(conn, viewer["id"], [r["username"] for r in live])
                cards = "".join(
                    f'<a class="rail-card rail-live" href="/live/{quote(r["username"])}">'
                    f'{self._mini_avatar(r)}'
                    f'<span class="live-badge">LIVE</span>'
                    f'<strong>{esc(r["title"] or r["display_name"])}</strong>'
                    f'<span>@{esc(r["username"])}'
                    f'{" · ШІ" if r["is_ai"] else ""}</span></a>'
                    for r in live)
                rails.append(
                    f'<section class="h-rail-wrap" aria-label="Live">'
                    f'<div class="h-rail-head"><h2>Live</h2>'
                    f'<a href="/live">{self._p("Усі")}</a></div>'
                    f'<div class="h-rail">{cards}</div></section>')
            items = conn.execute(
                "SELECT e.id, e.title, e.field, e.value, e.price_coins"
                " FROM limited_editions e"
                f" WHERE e.minted < e.edition_size AND {_ACTIVE_EDITION}"
                " ORDER BY e.id DESC LIMIT 12").fetchall()
            if items:
                cards = "".join(
                    f'<a class="rail-card rail-item" href="/marketplace">'
                    f'<span class="rail-card-icon">{icon("sparkles")}</span>'
                    f'<strong>{esc(r["title"])}</strong>'
                    f'<span>{icon("coin", "icon")} {r["price_coins"]}</span></a>'
                    for r in items)
                rails.append(
                    f'<section class="h-rail-wrap" aria-label="Маркетплейс">'
                    f'<div class="h-rail-head">'
                    f'<h2>{self._p("Нові речі")}</h2>'
                    f'<a href="/marketplace">{self._p("Усі")}</a></div>'
                    f'<div class="h-rail">{cards}</div></section>')
        return "".join(rails)


    def _arrival(self, lang: str) -> str:
        first, second, browse, sound, automatic = i18n.ARRIVAL.get(lang, i18n.ARRIVAL["en"])
        device = i18n.negotiate(self.headers.get("Accept-Language"))
        options = []
        for code in dict.fromkeys((lang, device, "uk", "en", *i18n.LOCALES)):
            marker = ' aria-current="true"' if code == lang else ""
            options.append(f'<a href="/language/{code}"{marker} lang="{code}">'
                           f'<bdi>{esc(i18n.native_name(code))}</bdi>'
                           f'{icon("check") if code == lang else ""}</a>')
        short = "УКР" if lang == "uk" else lang.upper()
        version = static_version()
        return f"""
<section id="arrival" aria-labelledby="arrival-title">
  <div class="arrival-sky" aria-hidden="true">
    <picture>
      <source media="(min-aspect-ratio: 5/6)" srcset="/static/arrival-wide.webp?v={version}">
      <img src="/static/arrival.webp?v={version}" fetchpriority="high" alt="">
    </picture>
    <canvas aria-hidden="true"></canvas>
  </div>
  <div class="arrival-top">
    <span dir="ltr"><img src="/static/orbit.svg" width="52" height="27" alt="">{esc(APP_NAME)}</span>
    <div class="arrival-tools">
      <button type="button" class="sound" aria-label="{esc(sound)}" title="{esc(sound)}"
              data-src="/static/arrival.mp3?v={version}" aria-pressed="false" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9h4l5-4v14l-5-4H3z"/>
          <path class="silent" d="m16 10 5 5m0-5-5 5"/>
          <path class="audible" d="M16 9q3 3 0 6m3-9q6 6 0 12"/></svg>
      </button>
      <details class="languages">
        <summary aria-label="{self._t('language', lang)} · {esc(i18n.native_name(lang))}">
          {icon("globe")}<bdi>{short}</bdi>
        </summary>
        <div class="language-list">
          <strong>{self._t("language", lang)}</strong>
          <a href="/language/auto">{esc(automatic)} <bdi>{esc(i18n.native_name(device))}</bdi></a>
          {"".join(options)}
        </div>
      </details>
      <a class="arrival-login" href="/login">{self._t("login", lang)}</a>
    </div>
  </div>
  <div class="arrival-content">
    <h1 id="arrival-title">{esc(first)} <span>{esc(second)}</span></h1>
    <a class="arrival-create" href="/register">{self._t("create_account", lang)}
      <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M3 12h17m-7-7 7 7-7 7"/></svg></a>
    <div class="arrival-links">
      <a class="arrival-browse" href="/?feed=all">{esc(browse)}</a>
      <a class="arrival-install" href="/install">{icon('install')}{"Встановити" if lang == "uk" else "Install"}</a>
    </div>
  </div>
</section>
"""

    def _starter_looks(self, lang: str, selected: str) -> str:
        """Вибір аватара під час реєстрації без WebGL і JS."""
        options = []
        chosen, outfit = starter_selection(selected)
        # Two invitation outfits share Denys. Keep the alternative through
        # the form round trip without offering the retired model as a choice.
        if outfit and outfit not in STARTER_MODELS:
            options.append(f'<input type="hidden" name="starter_outfit" value="{outfit}">')
        for number, name in STARTER_MODELS.values():
            name = _STARTER_UK[name] if lang == "uk" else name
            key = f"model-{number}"
            src = f"/static/portrait-{number}.webp?v={static_version()}"
            checked = " checked" if chosen == number else ""
            options.append(
                f'<label title="{name}"><input type="radio" name="starter_look" '
                f'value="{key}" aria-label="{name}"{checked}>'
                f'<img class="starter-thumb" src="{src}" alt="" width="44" height="44"></label>')
        return (f'<fieldset class="starter-looks"><legend>{esc(i18n.phrase("Обери 3D-аватар", lang))}</legend>'
                f'{"".join(options)}</fieldset>')

    def _post_composer(self, viewer, lang):
        t = lambda key: self._t(key, lang)
        return f"""
            <details class="card composer composer-collapsed">
              <summary class="composer-open">{self._mini_avatar(viewer, "avatar-mini-sm")}
                <span class="composer-prompt">{t("whats_new")}?</span>
                {icon("camera", "icon composer-cam")}</summary>
              <p class="muted composer-hint">{self._p('Ідея дня')}:
                {self._day1_hint(lang)}</p>
              <div class="composer-row">
                {self._mini_avatar(viewer)}
                <form method="post" action="/posts" class="composer-form"
                      enctype="multipart/form-data">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <textarea name="body" rows="3" maxlength="{LIMITS["post"]}"
                            placeholder="{t("whats_new")}, {esc(viewer["display_name"])}?"
                            aria-label="{t("post_text")}" data-counter="post-counter"></textarea>
                  <div class="composer-media">
                    <label class="btn btn-secondary file-btn">{t("photo_video")}
                      <input type="file" name="image" accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm"
                             data-image-preview="composer-preview">
                    </label>
                    <a class="btn btn-secondary" href="/video-editor">{self._p('Відеостудія')}</a>
                    <button type="button" class="btn btn-secondary" data-record-video>Записати відео</button>
                    <input type="text" name="image_alt" maxlength="{LIMITS["image_alt"]}"
                           placeholder="{t("image_alt_placeholder")}"
                           aria-label="{t("image_alt_label")}">
                  </div>
                  <img id="composer-preview" class="composer-preview" alt="" hidden>
                  <details class="poll-composer">
                    <summary>{t("add_poll")}</summary>
                    <input type="text" name="poll_question" maxlength="200"
                           placeholder="{t("poll_question")}" aria-label="{t("poll_question")}">
                    <input type="text" name="poll_option_1" maxlength="80"
                           placeholder="{t("poll_option")} 1" aria-label="{t("poll_option")} 1">
                    <input type="text" name="poll_option_2" maxlength="80"
                           placeholder="{t("poll_option")} 2" aria-label="{t("poll_option")} 2">
                    <input type="text" name="poll_option_3" maxlength="80"
                           placeholder="{t("poll_option")} 3 ({t("optional")})" aria-label="{t("poll_option")} 3">
                    <input type="text" name="poll_option_4" maxlength="80"
                           placeholder="{t("poll_option")} 4 ({t("optional")})" aria-label="{t("poll_option")} 4">
                  </details>
                  <details class="composer-more">
                    <summary>{self._p('Ще можливості')}</summary>
                  <label class="checkbox-row">
                    <input type="checkbox" name="duets_allowed" value="1" checked>
                    Дозволити дуети з моїм відео
                  </label>
                  <label>Субтитри (авто або вручну)
                    <textarea name="captions" rows="2" maxlength="4000"
                              placeholder="Вставте текст або залиште порожнім — додамо базові субтитри"></textarea>
                  </label>
                  <p class="muted" style="font-size:.8rem">Субтитри показуються під відео. Для авто — вставте розшифровку або використайте студію.</p>
                  <label>Коли публікувати
                    <select name="status">
                      <option value="published">Зараз</option>
                      <option value="draft">Чернетка</option>
                      <option value="scheduled">За розкладом</option>
                    </select>
                  </label>
                  <label>Час публікації (для розкладу)
                    <input type="datetime-local" name="publish_at">
                  </label>
                  <label>Аудиторія
                    <select name="audience">
                      <option value="public">Для всіх</option>
                      <option value="close">Лише близькі друзі</option>
                    </select>
                  </label>
                  </details>
                  <div class="composer-actions">
                    <span class="muted" id="post-counter">0 / {LIMITS["post"]}</span>
                    <button type="submit" class="btn btn-primary">{t("publish")}</button>
                  </div>
                </form>
              </div>
            </details>"""

    def _feed_tabs(self, feed_mode: str, lang: str, *, guest: bool = False) -> str:
        uk = lang == "uk"
        def tab(value: str, label: str) -> str:
            cls = "chip selected" if feed_mode == value else "chip"
            current = ' aria-current="page"' if feed_mode == value else ""
            return f'<a class="{cls}" href="/?feed={value}"{current}>{label}</a>'
        latest = tab("all", "Усі" if uk else "All")
        links = latest if guest else (
            tab("foryou", self._t("for_you", lang)) + latest
            + tab("following", "Підписки" if uk else self._t("following_tab", lang)))
        links += tab("news", "Новини" if uk else "News")
        watch = "Відео" if uk else "Watch"
        return (f'<nav class="feed-tabs" aria-label="{"Режим стрічки" if uk else "Feed mode"}">'
                + links + f'<a class="chip chip-watch" href="/watch" aria-label="{watch}">'
                + f'{icon("play")}<span>{watch}</span></a></nav>')


    def _auth_page(self, mode: str, error: str = "", values: dict | None = None) -> str:
        values = values or {}
        lang = self._language()
        t = lambda key: self._t(key, lang)  # noqa: E731
        error_html = f'<p class="alert" role="alert" id="form-error" tabindex="-1">{self._p(error)}</p>' if error else ""
        starter = ""
        if mode == "register":
            title = i18n.translate("sign_up_title", lang)
            heading, action, submit = t("create_account"), "/register", t("register")
            acquisition_source = pricing.normalize_acquisition_source(
                values.get("acquisition_source")
                or self.query.get("source", [""])[0]
                or self.query.get("utm_source", [""])[0])
            ref_code = (values.get("ref")
                        or self.query.get("ref", [""])[0]).strip()[:32]
            selected = values.get("starter_look", self.query.get("starter_look", [""])[0])
            starter = self._starter_looks(lang, selected)
            extra_fields = f"""
              <input type="hidden" name="acquisition_source"
                     value="{esc(acquisition_source)}">
              <input type="hidden" name="ref" value="{esc(ref_code)}">
              <label>{t("display_name_label")}
                <input type="text" name="display_name" maxlength="{LIMITS["display_name"]}" required
                       value="{esc(values.get("display_name", ""))}" autocomplete="name">
              </label>
              <label>Email <span class="muted">({t("email_optional")})</span>
                <input type="email" name="email" maxlength="{EMAIL_MAX}"
                       value="{esc(values.get("email", ""))}" autocomplete="email" autocapitalize="none" spellcheck="false">
              </label>
              <label>Дата народження
                <input type="date" name="date_of_birth" required
                       autocomplete="bday">
                <span class="field-hint">Лише щоб визначити вікову групу й захистити дітей. Сама дата не зберігається.</span>
              </label>
              {"""<label>Код запрошення закритої бети
                <input type="password" name="invite_code" maxlength="256"
                       autocomplete="off" autocapitalize="none"
                       spellcheck="false" placeholder="ORYSA-…">
                <span class="muted">Перший акаунт власника: сюди код bootstrap із сервера.
                Немає коду? <a href="/beta">Заявка на участь</a></span>
              </label>""" if os.environ.get("REGISTRATION_MODE", "").strip().lower() == "invite" else ""}
              <label class="checkbox-row">
                <input type="checkbox" name="rules_accepted" value="1" required>
                Я приймаю <a href="/rules" target="_blank" rel="noopener">{self._p('правила спільноти')}</a>
              </label>"""
            switch = (f'<p class="muted">{t("have_account")} '
                      f'<a href="/login">{t("login")}</a></p>')
        else:
            title = i18n.translate("sign_in_title", lang)
            heading, action, submit = t("login"), "/login", t("login")
            extra_fields = ""
            switch = (f'<p class="muted">{t("no_account")} '
                      f'<a href="/register">{t("register")}</a></p>')
        content = f"""
        <section class="card auth-card">
          <h1>{heading}</h1>
          {error_html}
          <form method="post" action="{action}" class="form">
            {starter}
            <label>{t("username") if mode == "register" else t("username_or_email")}
              <input type="text" name="username" required
                     maxlength="{30 if mode == "register" else EMAIL_MAX}"
                     {('pattern="[A-Za-z0-9_]{3,30}" title="3–30 символів: латинські літери, цифри або _"' if mode == "register" else "")}
                     value="{esc(values.get("username", ""))}" autocomplete="username" autocapitalize="none" spellcheck="false">
              {"""<span class="field-hint">3–30 символів: латинські літери, цифри або _</span>""" if mode == "register" else ""}
            </label>
            <label>{t("password")}
              <input type="password" name="password" required
                     minlength="{LIMITS["password_min"]}" maxlength="{LIMITS["password_max"]}"
                     autocomplete="{"new-password" if mode == "register" else "current-password"}">
              {f'<span class="field-hint">Щонайменше {LIMITS["password_min"]} символів</span>' if mode == "register" else ""}
            </label>
            {extra_fields}
            {f"""<div class="entry-help">
              <details{" open" if values.get("requires_2fa") else ""}>
                <summary>2FA</summary>
                <label>Код 2FA <span class="muted">(якщо увімкнено)</span>
                  <input type="text" name="totp_code" maxlength="20"
                         inputmode="numeric" autocomplete="one-time-code">
                </label>
              </details>
              <a href="/forgot-password">{t("forgot_password")}</a>
            </div>""" if mode == "login" else ""}
            <button type="submit" class="btn btn-primary btn-block" data-testid="auth-submit">{submit}</button>
          </form>
          {f"""<button type="button" id="passkey-login" data-testid="passkey-login" hidden
              class="btn btn-secondary btn-block">Увійти з ключем доступу</button>
          <p id="passkey-status" class="muted" role="status"></p>
          <script src="/static/passkeys.js?v={static_version()}" defer></script>""" if mode == "login" else ""}
          {switch}
        </section>"""
        return self._page(title, content, body_class="entry-page")


    def _trending_tags(self, conn: sqlite3.Connection, limit: int = 20) -> list:
        # Ключ із db_path: кеш класовий, а баз у процесі може бути
        # кілька (тести, воркери) — чужі тренди не мають протікати.
        cache_key = (self.db_path, limit)
        cached = self._trends_cache.get(cache_key)
        if cached and time.time() - cached[0] < 60:
            return cached[1]
        # Свіжі агрегати читаємо як є; якщо їх ще немає або вони
        # старші за годину — перераховуємо один раз (далі це робить
        # офлайн-скрипт за розкладом, а не кожен запит).
        fresh = conn.execute(
            "SELECT COUNT(*) FROM trend_aggregates"
            " WHERE computed_at >= datetime('now', '-1 hour')"
            " AND computed_at > COALESCE((SELECT MAX(created_at)"
            "  FROM posts WHERE status = 'published' AND held = 0),"
            "  computed_at)").fetchone()[0]
        if not fresh:
            self.refresh_trend_aggregates(conn)
        rows = [dict(row) for row in conn.execute(
            "SELECT tag, uses, people, commenters, savers, score"
            " FROM trend_aggregates ORDER BY score DESC, tag ASC"
            " LIMIT ?", (limit,)).fetchall()]
        self._trends_cache[cache_key] = (time.time(), rows)
        return rows





    def _posts_by_ids(self, conn: sqlite3.Connection, viewer_id: int | None,
                      post_ids: list[int]) -> tuple[list, dict]:
        if not post_ids:
            return [], {}
        placeholders = ",".join("?" for _ in post_ids)
        block_filter = (
            " AND (p.status = 'published' OR p.author_id = ?)"
            " AND (p.held = 0 OR p.author_id = ?)"
            " AND (p.audience = 'public' OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM close_friends cf"
            " WHERE cf.owner_id = p.author_id AND cf.friend_id = ?))"
            " AND (u.is_private = 0 OR p.author_id = ?"
            " OR EXISTS(SELECT 1 FROM follows pf"
            "  WHERE pf.follower_id = ? AND pf.following_id = p.author_id))"
            " AND (p.author_id = ? OR u.age_band = '18+'"
            " OR EXISTS(SELECT 1 FROM users v WHERE v.id = ?"
            "  AND v.age_band != '18+'))"
            " AND (p.group_id IS NULL OR p.author_id = ? OR EXISTS("
            "SELECT 1 FROM groups gg WHERE gg.id = p.group_id AND"
            " (gg.privacy = 'public' OR EXISTS(SELECT 1 FROM group_members gm"
            "  WHERE gm.group_id = gg.id AND gm.user_id = ?))))")
        # Порядок ? у SQL: SELECT (лайк/підписка/закладка), IN (...), фільтри.
        params: list = [viewer_id or 0, viewer_id or 0, viewer_id or 0]
        params.extend(post_ids)
        params.extend([viewer_id or 0] * 10)
        if viewer_id:
            block_filter += (
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                " (b.blocker_id = ? AND b.blocked_id = p.author_id)"
                " OR (b.blocker_id = p.author_id AND b.blocked_id = ?))")
            params.extend([viewer_id, viewer_id])
        rows = conn.execute(
            f"""
            SELECT p.*, u.username, u.display_name, u.avatar_config, u.is_ai AS author_is_ai,
                   g.slug AS group_slug, g.name AS group_name,
                   EXISTS(SELECT 1 FROM likes l WHERE l.post_id = p.id AND l.user_id = ?)
                       AS liked_by_me,
                   EXISTS(SELECT 1 FROM follows f
                          WHERE f.follower_id = ? AND f.following_id = p.author_id)
                       AS author_followed,
                   EXISTS(SELECT 1 FROM bookmarks bm
                          WHERE bm.post_id = p.id AND bm.user_id = ?)
                       AS saved_by_me,
                   op.body AS orig_body, op.image_name AS orig_image_name,
                   op.image_alt AS orig_image_alt,
                   op.media_kind AS orig_media_kind, op.edit_graph AS orig_edit_graph,
                   (op.captions != '') AS orig_captions, (op.captions_en != '') AS orig_captions_en,
                   op.media_width AS orig_media_width,
                   op.media_height AS orig_media_height,
                   ou.username AS orig_username,
                   ou.display_name AS orig_display_name,
                   dp.image_name AS duet_image_name,
                   dp.image_alt AS duet_image_alt,
                   du.username AS duet_username,
                   du.display_name AS duet_display_name
            FROM posts p JOIN users u ON u.id = p.author_id
            LEFT JOIN groups g ON g.id = p.group_id
            LEFT JOIN posts op ON op.id = p.repost_of_id
            LEFT JOIN users ou ON ou.id = op.author_id
            LEFT JOIN posts dp ON dp.id = p.duet_of_id
            LEFT JOIN users du ON du.id = dp.author_id
            WHERE p.id IN ({placeholders}){block_filter}
            """, params).fetchall()
        by_id = {row["id"]: row for row in rows}
        posts = [by_id[i] for i in post_ids if i in by_id]
        comments_by_post: dict[int, list] = {p["id"]: [] for p in posts}
        if posts:
            ph = ",".join("?" for _ in posts)
            for row in conn.execute(
                    f"""
                    SELECT * FROM (
                        SELECT c.*, u.username, u.display_name,
                               u.avatar_config,
                               ROW_NUMBER() OVER (
                                   PARTITION BY c.post_id ORDER BY c.id DESC
                               ) AS rn
                        FROM comments c JOIN users u ON u.id = c.author_id
                        WHERE c.post_id IN ({ph})
                          AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                              (b.blocker_id = ? AND b.blocked_id = c.author_id)
                              OR (b.blocker_id = c.author_id
                                  AND b.blocked_id = ?))
                    ) WHERE rn <= 3 ORDER BY post_id, id ASC
                    """, [p["id"] for p in posts]
                    + [viewer_id or 0, viewer_id or 0]).fetchall():
                comments_by_post[row["post_id"]].append(row)
        posts = self._hide_blocked_embeds(conn, posts, viewer_id)
        self._polls = self._attach_polls(conn, posts, viewer_id)
        self._post_pictures(conn, viewer_id, posts, comments_by_post)
        return posts, comments_by_post

    # The inbox, badge, settings and decision endpoint use the same visibility
    # rules. Recheck them inside the write transaction before adding a follower.
    _incoming_from = """
        FROM follow_requests f JOIN users u ON u.id = f.requester_id
        WHERE f.target_id = ? AND (u.age_band = '18+') = ?
          AND (u.banned_until IS NULL OR u.banned_until <= ?)
          AND NOT EXISTS (SELECT 1 FROM blocks b WHERE
              (b.blocker_id = f.target_id AND b.blocked_id = u.id)
              OR (b.blocker_id = u.id AND b.blocked_id = f.target_id))
          AND NOT EXISTS (SELECT 1 FROM follows a
              WHERE a.follower_id = u.id AND a.following_id = f.target_id)
        """

    @staticmethod
    def _group_row(self, conn: sqlite3.Connection, slug: str,
                   viewer_id: int | None) -> sqlite3.Row | None:
        return conn.execute(
            """
            SELECT g.*, u.username AS owner_username,
                   u.display_name AS owner_name,
                   u.age_band AS owner_age_band,
                   (SELECT COUNT(*) FROM group_members gm
                    WHERE gm.group_id = g.id) AS member_count,
                   (SELECT COUNT(*) FROM posts p WHERE p.group_id = g.id)
                       AS post_count,
                   (SELECT role FROM group_members gm
                    WHERE gm.group_id = g.id AND gm.user_id = ?) AS my_role
            FROM groups g JOIN users u ON u.id = g.owner_id
            WHERE g.slug = ?
            """, (viewer_id or 0, slug)).fetchone()

    # -- міста й локальні події (№57) ---------------------------------------
    # Місто обирає сама людина (без геолокації). Офлайн-події лише 18+,
    # лише публічні місця, список учасників бачить тільки організатор.




    def _profile_full_visible(self, conn, viewer, profile) -> bool:
        """Повний профіль: свій, публічний 18+, публічний одноліток
        або підписник приватного дорослого. Решті — мінімальна картка
        без bio/гардероба/подарунків (аудит audit-sec2 P0)."""
        if viewer is not None and viewer["id"] == profile["id"]:
            return True
        if self._block_between(conn, viewer["id"] if viewer else 0,
                               profile["id"]):
            return False
        if not profile["is_private"] and profile["age_band"] == "18+":
            return True
        if viewer is None:
            return False
        if (not profile["is_private"] and viewer["age_band"] != "18+"
                and profile["age_band"] != "18+"):
            return True
        if profile["age_band"] == "18+" and conn.execute(
                "SELECT 1 FROM follows WHERE follower_id = ?"
                " AND following_id = ?",
                (viewer["id"], profile["id"])).fetchone():
            return True
        return False

    def _profile_ratings(self, profile: sqlite3.Row) -> str:
        uid = profile["id"]
        with connect(self.db_path) as conn:
            likes = conn.execute(
                "SELECT COUNT(*) FROM likes l JOIN posts p"
                " ON p.id = l.post_id WHERE p.author_id = ?",
                (uid,)).fetchone()[0]
            saves = conn.execute(
                "SELECT COUNT(*) FROM bookmarks b JOIN posts p"
                " ON p.id = b.post_id WHERE p.author_id = ?",
                (uid,)).fetchone()[0]
            items = conn.execute(
                "SELECT field, value, source FROM inventory"
                f" WHERE user_id = ? AND field != 'pet_outfit' AND {_ACTIVE_ITEM}"
                " ORDER BY acquired_at DESC LIMIT 60",
                (uid,)).fetchall()
            # Та сама стеля 60, що й у гардероба вище: колекціонер може
            # мати сотні екземплярів, а вітрина профілю — одна сітка.
            limited = conn.execute(
                "SELECT i.serial, e.title, e.edition_size"
                " FROM edition_items i"
                " JOIN limited_editions e ON e.id = i.edition_id"
                f" WHERE i.owner_id = ? AND {_ACTIVE_EDITION} ORDER BY i.acquired_at DESC"
                " LIMIT 60",
                (uid,)).fetchall()
            contest_votes = conn.execute(
                "SELECT COUNT(*) FROM contest_votes v"
                " JOIN contest_entries ce ON ce.id = v.entry_id"
                " WHERE ce.user_id = ?", (uid,)).fetchone()[0]
        style_rating = likes + saves * 3 + contest_votes * 2
        wardrobe = "".join(
            f'<div class="item-card"><strong>'
            f'{esc(dict(AVATAR_OPTIONS.get(row["field"], [])).get(row["value"], row["value"]))}</strong>'
            f'<span class="muted">{esc(AVATAR_LABELS.get(row["field"], row["field"]))}'
            f' · {esc(row["source"])}</span></div>' for row in items)
        limited_html = "".join(
            f'<div class="item-card"><strong>{esc(row["title"])}</strong>'
            f'<span class="muted">лімітований екземпляр'
            f' #{row["serial"]}/{row["edition_size"]}</span></div>'
            for row in limited)
        return f"""
        <section class="card" id="world-wardrobe">
          <h2>Рейтинг стилю: {style_rating}</h2>
          <p class="muted">{icon("heart")} {likes} · {icon("bookmark")} {saves} збережень ·
             {icon("trophy")} {contest_votes} голосів у турнірах образів ·
             {icon("hanger")} {len(items)} речей у колекції</p>
          <h3 id="world-items">Гардероб</h3>
          <div class="item-grid">{limited_html}{wardrobe or '<p class="muted">Поки порожньо.</p>'}</div>
        </section>"""

    def _badges(self, conn: sqlite3.Connection, user_id: int) -> list[dict]:
        def count(sql: str, params: tuple = (user_id,)) -> int:
            return conn.execute(sql, params).fetchone()[0]

        stats = {
            "posts": count("SELECT COUNT(*) FROM posts WHERE author_id = ?"),
            "likes_received": count(
                "SELECT COUNT(*) FROM likes l JOIN posts p ON p.id = l.post_id"
                " WHERE p.author_id = ?"),
            "items": count("SELECT COUNT(*) FROM inventory WHERE user_id = ?"),
            "missions": count(
                "SELECT COUNT(*) FROM mission_claims WHERE user_id = ?"),
            "crates_opened": count(
                "SELECT COUNT(*) FROM crates WHERE user_id = ?"
                " AND opened_at IS NOT NULL"),
            "followers": count(
                "SELECT COUNT(*) FROM follows WHERE following_id = ?"),
            "following": count(
                "SELECT COUNT(*) FROM follows WHERE follower_id = ?"),
            "groups_owned": count(
                "SELECT COUNT(*) FROM groups WHERE owner_id = ?"),
            "season": count(
                "SELECT COUNT(*) FROM mission_claims WHERE user_id = ?"
                " AND mission_key LIKE 'season-%'"),
            "legendary": count(
                "SELECT COUNT(*) FROM inventory i WHERE i.user_id = ?"
                " AND (i.field, i.value) IN ("
                + ",".join("(?, ?)" for _ in range(2)) + ")",
                (user_id, "accessory", "headphones",
                 "shoes", "platform")),
        }
        definitions = [
            ("first_post", "pen", "Перший допис", stats["posts"] >= 1,
             f'Дописів: {stats["posts"]} / 1'),
            ("author", "doc", "Автор", stats["posts"] >= 10,
             f'Дописів: {stats["posts"]} / 10'),
            ("beloved", "heart", "Улюбленець публіки",
             stats["likes_received"] >= 25,
             f'Лайків отримано: {stats["likes_received"]} / 25'),
            ("collector", "hanger", "Колекціонер", stats["items"] >= 25,
             f'Речей у колекції: {stats["items"]} / 25'),
            ("legend", "star", "Легенда гардероба", stats["legendary"] >= 1,
             "Мати легендарну річ"),
            ("mission_master", "target", "Майстер місій", stats["missions"] >= 5,
             f'Місій виконано: {stats["missions"]} / 5'),
            ("season_star", "trophy", "Зірка сезону", stats["season"] >= 1,
             "Виконати сезонний челендж"),
            ("crate_hunter", "gift", "Мисливець за ящиками",
             stats["crates_opened"] >= 5,
             f'Ящиків відкрито: {stats["crates_opened"]} / 5'),
            ("founder", "users", "Засновник спільноти",
             stats["groups_owned"] >= 1, "Створити власну спільноту"),
            ("social", "sparkles", "Душа компанії", stats["following"] >= 10,
             f'Підписок: {stats["following"]} / 10'),
            ("popular", "flame", "Популярний", stats["followers"] >= 10,
             f'Підписників: {stats["followers"]} / 10'),
            ("beta_tester", "flask", "Бета-тестер",
             bool(count("SELECT beta_tester FROM users WHERE id = ?")),
             "Активувати код закритої бети"),
        ]
        return [{"key": key, "icon": emoji, "label": label,
                 "earned": earned, "detail": detail}
                for key, emoji, label, earned, detail in definitions]

    @staticmethod
    def _report_target(self, conn, reporter, target_type: str,
                       target_id: int):
        """Ціль скарги, видима саме скаржнику, або None.

        Однаковий None для неіснуючих і невидимих цілей прибирає
        оракул існування (чужий DM, приватна історія, закрита група);
        автор і знімок вмісту потрібні черзі модерації для санкцій."""
        rid = reporter["id"]
        blocked = lambda other: self._block_between(conn, rid, other)
        if target_type == "user":
            row = conn.execute(
                "SELECT id AS author_id, username AS author_name,"
                " bio AS snippet, NULL AS media_name FROM users"
                " WHERE id = ?", (target_id,)).fetchone()
            return dict(row) if row else None
        if target_type == "post":
            if self._post_visible(conn, rid, target_id) is None:
                return None
            row = conn.execute(
                "SELECT p.author_id, u.username AS author_name,"
                " p.body AS snippet, p.image_name AS media_name"
                " FROM posts p JOIN users u ON u.id = p.author_id"
                " WHERE p.id = ?", (target_id,)).fetchone()
            return dict(row) if row else None
        if target_type == "comment":
            row = conn.execute(
                "SELECT c.author_id, c.post_id, u.username AS author_name,"
                " c.body AS snippet, NULL AS media_name FROM comments c"
                " JOIN users u ON u.id = c.author_id WHERE c.id = ?",
                (target_id,)).fetchone()
            if row is None or blocked(row["author_id"]):
                return None
            if self._post_visible(conn, rid, row["post_id"]) is None:
                return None
            return dict(row)
        if target_type == "message":
            row = conn.execute(
                "SELECT m.sender_id AS author_id,"
                " u.username AS author_name, m.body AS snippet,"
                " m.voice_name AS media_name FROM messages m"
                " JOIN users u ON u.id = m.sender_id"
                " WHERE m.id = ? AND m.recipient_id = ?",
                (target_id, rid)).fetchone()
            if row and (target_id <= chat_organization.state(conn, rid, row["author_id"])[1] or
                        chat_organization.removed(conn, rid, target_id) or
                        not self._chat_allowed(conn, reporter, "direct", row["author_id"])):
                return None
            return dict(row) if row else None
        if target_type == "story":
            row = conn.execute(
                "SELECT s.user_id AS author_id,"
                " u.username AS author_name, s.body AS snippet,"
                " s.image_name AS media_name, s.audience,"
                " s.expires_at, u.is_private, u.age_band"
                " FROM stories s JOIN users u ON u.id = s.user_id"
                " WHERE s.id = ?", (target_id,)).fetchone()
            if row is None or row["expires_at"] <= now_iso():
                return None
            if blocked(row["author_id"]):
                return None
            if row["is_private"] and not conn.execute(
                    "SELECT 1 FROM follows WHERE follower_id = ?"
                    " AND following_id = ?",
                    (rid, row["author_id"])).fetchone():
                return None
            if (row["age_band"] == "18+") != (reporter["age_band"] == "18+") \
                    and not self._mutual_follow(conn, rid, row["author_id"]):
                return None
            if row["audience"] == "close" and not conn.execute(
                    "SELECT 1 FROM close_friends WHERE owner_id = ?"
                    " AND friend_id = ?",
                    (row["author_id"], rid)).fetchone():
                return None
            return dict(row)
        if target_type == "group":
            row = conn.execute(
                "SELECT g.owner_id AS author_id,"
                " u.username AS author_name,"
                " (g.name || ': ' || g.description) AS snippet,"
                " NULL AS media_name, g.privacy FROM groups g"
                " JOIN users u ON u.id = g.owner_id WHERE g.id = ?",
                (target_id,)).fetchone()
            if row is None or blocked(row["author_id"]):
                return None
            if row["privacy"] == "private" and not conn.execute(
                    "SELECT 1 FROM group_members WHERE group_id = ?"
                    " AND user_id = ?", (target_id, rid)).fetchone():
                return None
            return dict(row)
        if target_type == "live":
            row = conn.execute(
                "SELECT l.host_id AS author_id,"
                " u.username AS author_name, l.title AS snippet,"
                " NULL AS media_name, u.is_private, u.age_band"
                " FROM live_sessions l JOIN users u ON u.id = l.host_id"
                " WHERE l.id = ?", (target_id,)).fetchone()
            if row is None or blocked(row["author_id"]):
                return None
            if row["age_band"] != "18+" or reporter["age_band"] != "18+":
                return None
            if row["is_private"] and not conn.execute(
                    "SELECT 1 FROM follows WHERE follower_id = ?"
                    " AND following_id = ?",
                    (rid, row["author_id"])).fetchone():
                return None
            return dict(row)
        return None


    def _prefs(self, conn: sqlite3.Connection, user_id: int) -> dict:
        row = conn.execute("SELECT * FROM user_prefs WHERE user_id = ?",
                           (user_id,)).fetchone()
        if row is None:
            return {"notify_likes": 1, "notify_comments": 1,
                    "notify_follows": 1, "notify_messages": 1, "notify_mentions": 1,
                    "time_reminder_minutes": 0, "onboarded": 0, "language": "uk",
                    "quiet_start": 22, "quiet_end": 8,
                    "tz_offset_minutes": 0, "push_social": 0,
                    "push_daily_cap": 20, "personalization": 1}
        return {key: row[key] for key in row.keys() if key != "user_id"}

    def _interest_controls(self, viewer, prefs, less_count, hidden_count):
        uk = self._language(viewer) == "uk"
        label = lambda ua, en: ua if uk else en
        adult = viewer["age_band"] == "18+"
        enabled = adult and prefs["personalization"]
        state = label("Увімкнено", "On") if enabled else label("Вимкнено", "Off")
        title = label("Рекомендації у стрічці", "Feed recommendations")
        caption = label("Для добірки «Для вас» враховуємо вподобання, збереження й перегляд щонайменше 80% ролика.",
                        "For You uses likes, saves and videos you watched at least 80% of.") if enabled else label(
            "Стрічка враховує підписки, популярність і свіжість дописів.",
            "The feed uses follows, popularity and recency.")
        controls = ""
        if adult:
            csrf = f'<input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">'
            toggle = label("Вимкнути персоналізацію", "Turn off personalization") if enabled else label(
                "Увімкнути персоналізацію", "Turn on personalization")
            reset = label("Скинути рекомендації", "Reset recommendations")
            note = label("Скидання очистить вивчені інтереси та історію показів для рекомендацій. Лайки, закладки й підписки залишаться.",
                         "Reset clears learned interests and recommendation history. Likes, bookmarks and follows stay.")
            controls = f"""
              <form method="post" action="/settings/interests" class="form">{csrf}
                <input type="hidden" name="enabled" value="{0 if enabled else 1}">
                <button type="submit" class="btn btn-secondary">{toggle}</button>
              </form>
              <form method="post" action="/settings/interests/reset" class="form" data-confirm="{reset}?">{csrf}
                <p class="muted" id="reset-info">{note}</p>
                <button type="submit" class="btn btn-secondary" aria-describedby="reset-info">{reset}</button>
              </form>"""
        hidden = ""
        if less_count or hidden_count:
            hidden = label(f"У «Для вас» приховано дописів — {hidden_count}, авторів — {less_count}.",
                           f"Hidden in For You · {hidden_count} posts, {less_count} authors.")
            restore = label("Повернути приховані дописи й авторів", "Restore hidden posts and authors")
            controls += f"""
              <form method="post" action="/settings/interests/restore" class="form" data-confirm="{restore}?">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <button type="submit" class="btn btn-secondary">{restore}</button>
              </form>"""
        return f"""<section class="card" id="interests" data-setting-note="{state}">
          <h2>{icon("home")} {title}</h2>
          <p class="muted">{caption} {hidden}</p>{controls}
        </section>"""


    def _theme(self) -> str:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie") or "")
        except Exception:  # noqa: BLE001
            return "dark"
        morsel = cookie.get("orysa_theme")
        if morsel is not None and morsel.value in (
                "dark", "light", "system"):
            return morsel.value
        # Фірмова тема Orysa — темна: перше враження завжди темне,
        # світлу/системну користувач обирає сам у налаштуваннях.
        return "dark"


    def _language_cookie(self, lang: str) -> tuple[str, str]:
        ttl = 365 * 24 * 3600 if lang else 0
        parts = [f"lang={lang}", "Path=/", f"Max-Age={ttl}",
                 "SameSite=Lax"]
        if os.environ.get("COOKIE_SECURE") == "1":
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))




    def _render_wardrobe(self, viewer, owned, config, notice=""):
        groups = []
        for field, options in AVATAR_OPTIONS.items():
            buttons = []
            for value, label in options:
                selected = " selected" if config[field] == value else ""
                if value.startswith("#"):
                    buttons.append(
                        f'<button type="button" class="swatch{selected}" '
                        f'data-avatar-field="{field}" data-avatar-value="{esc(value)}" '
                        f'aria-pressed="{"true" if selected else "false"}" '
                        f'data-swatch="{esc(value)}" title="{esc(label)}" '
                        f'aria-label="{esc(AVATAR_LABELS[field])}: {esc(label)}"></button>')
                else:
                    rarity = ITEM_RARITY.get(field, {}).get(value, "common")
                    locked = (field in ITEM_FIELDS
                              and (field, value) not in owned)
                    lock = " (замкнено)" if locked else ""
                    buttons.append(
                        f'<button type="button" '
                        f'class="chip rarity-{rarity}{" locked" if locked else ""}{selected}" '
                        f'data-avatar-field="{field}" data-avatar-value="{esc(value)}" '
                        f'aria-pressed="{"true" if selected else "false"}" '
                        f'data-locked="{"1" if locked else "0"}" '
                        f'title="{esc(RARITY_LABELS[rarity])} річ'
                        f'{" — ще не у вашій колекції" if locked else ""}">'
                        f'{esc(label)}{lock}</button>')
            groups.append(
                f'<fieldset class="wardrobe-group"><legend>{self._p(AVATAR_LABELS[field])}</legend>'
                f'<div class="wardrobe-options">{"".join(buttons)}</div></fieldset>')
        content = f"""
        <h1 class="visually-hidden">{'Примірка' if self._language(viewer) == 'uk' else 'Fitting'}</h1>
        {notice}
        <div class="wardrobe">
          <section class="card wardrobe-stage">
            <canvas class="avatar-3d avatar-3d-large" width="420" height="500"
                    data-avatar-3d="{esc(json.dumps(config))}" data-avatar-editor="1" data-avatar-hero="1"
                    data-avatar-previous="{esc(json.dumps(avatar_config_of(viewer)))}"
                    tabindex="0" role="img"
                    aria-label="{esc(self._avatar_description(config))}"></canvas>
            <p class="visually-hidden">{esc(self._avatar_description(config))}</p>
            <p class="muted avatar-hint">{self._p('Перетягніть, щоб обернути')}</p>
            <button type="button" class="btn btn-primary btn-block" id="avatar-save" data-testid="avatar-save">
              {self._p('Зберегти аватар')}</button>
            <div class="wardrobe-tools">
            <a class="tool-btn" href="/looks" data-testid="looks-link">
              {icon("sparkles")}<span>{self._p('Мої образи')}</span></a>
            <a class="tool-btn" href="/tryon" data-testid="tryon-link">
              {icon("camera")}<span>{self._p('AR-примірка')}</span></a>
            <a class="tool-btn" href="/photo3d" data-testid="photo3d-link">
              {icon("person")}<span>{self._p('Образ із фото')}</span></a>
            <button type="button" class="tool-btn" id="avatar-poster"
                    data-testid="avatar-poster">
              {icon("camera")}<span>{self._p('Постер')}</span></button>
            <button type="button" class="tool-btn" id="look-video"
                    data-testid="look-video">
              {icon("play")}<span>{self._p('Відео образу')}</span></button>
            </div>
            <div id="look-video-box" hidden>
              <video id="look-video-preview" class="look-video-preview"
                     controls playsinline
                     aria-label="{self._p('Відео образу')}"></video>
              <button type="button" class="btn btn-primary btn-block"
                      id="look-video-publish" data-testid="look-video-publish">
                {self._p('Опублікувати відео образу')}</button>
              <a class="btn btn-secondary btn-block" id="look-video-download"
                 download="orysa-look.webm">{self._p('Завантажити відео')}</a>
            </div>
            <button type="button" class="btn btn-secondary btn-block" id="avatar-gltf">
              {self._p('Завантажити 3D-модель (glTF)')}</button>
            <p class="muted" id="avatar-status" role="status"></p>
          </section>
          <section class="card wardrobe-controls">{''.join(groups)}
            <fieldset class="wardrobe-group"><legend>{self._p('Статура')}</legend>
              <input type="range" id="avatar-build" data-testid="avatar-build"
                     min="0.9" max="1.1" step="0.01" value="{config["build"]}"
                     aria-label="{self._p('Статура')}">
            </fieldset>
          </section>
        </div>"""
        self._send_html(self._page("Примірка" if self._language(viewer) == "uk" else "Fitting", content, viewer))


    def _look_card(self, viewer, look, own: bool, inventory) -> str:
        config = avatar_config_of({"avatar_config": look["config"]})
        items = []
        for field in ITEM_FIELDS:
            value = config[field]
            label = dict(AVATAR_OPTIONS[field]).get(value, value)
            rarity = ITEM_RARITY.get(field, {}).get(value, "common")
            items.append(
                f'<span class="chip rarity-{rarity}">'
                f'{esc(AVATAR_LABELS[field])}: {esc(label)}</span>')
        csrf = esc(viewer["csrf_token"])
        publish = ""
        delete = ""
        if own:
            publish = f"""
              <form method="post" class="inline-form"
                    action="/looks/{look["id"]}/publish">
                <input type="hidden" name="csrf_token" value="{csrf}">
                <button type="submit" class="btn btn-secondary" data-testid="look-publish">
                  {"Зробити приватним" if look["is_public"] else "Опублікувати для всіх"}</button>
              </form>"""
            delete = f"""
              <form method="post" class="inline-form"
                    action="/looks/{look["id"]}/delete">
                <input type="hidden" name="csrf_token" value="{csrf}">
                <button type="submit" class="btn btn-secondary" data-testid="look-delete">
                  {self._p('Видалити')}</button>
              </form>"""
        buy = ""
        missing, _, total, quote = self._look_quote(config, inventory)
        if missing and viewer["age_band"] == "18+" and not viewer["is_ai"]:
            labels = ", ".join(self._p(dict(AVATAR_OPTIONS[f])[v]) for f, v, _ in missing)
            button = "Купити" if self._language(viewer) == "uk" else "Buy"
            buy = f"""
              <form method="post" class="inline-form"
                    action="/looks/{look["id"]}/buy">
                <input type="hidden" name="csrf_token" value="{csrf}">
                <input type="hidden" name="look_quote" value="{secrets.token_hex(16)}.{quote}">
                <button type="submit" class="btn btn-secondary" data-testid="look-buy">
                  {button} · {labels} · {total} OC</button>
              </form>"""
        author = ("" if own else
                  f' · <a href="/profile/{esc(look["username"])}">'
                  f'@{esc(look["username"])}</a>')
        return f"""
        <section class="card look-card">
          <canvas class="avatar-mini avatar-mini-large" width="96" height="96"
                  data-avatar-mini="{esc(json.dumps(config))}"
                  role="img" aria-label="{esc(self._avatar_description(config))}"></canvas>
          <h3 dir="auto">{esc(look["name"])}</h3>
          <p class="muted">{self._p('Примірянь')}: {look["uses"]}{author}</p>
          <div class="wardrobe-options">{''.join(items)}</div>
          <form method="post" class="inline-form"
                action="/looks/{look["id"]}/apply">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <button type="submit" class="btn btn-primary" data-testid="look-apply">
              {self._p('Приміряти образ')}</button>
          </form>{buy}{publish}{delete}
        </section>"""

    def _collab_block(self, viewer, post) -> str:
        rows = getattr(self, "_collaborators", {}).get(post["id"], [])
        accepted = [r for r in rows if r["status"] == "accepted"]
        parts = []
        if accepted:
            links = ", ".join(
                f'<a href="/profile/{quote(r["username"])}">'
                f'@{esc(r["username"])}</a>' for r in accepted)
            parts.append(
                f'<span class="muted" data-testid="collab-authors">'
                f'{self._p("Співавтори")}: {links}</span>')
        if viewer is None:
            return "".join(parts)
        mine = next((r for r in rows if r["user_id"] == viewer["id"]), None)
        csrf = esc(viewer["csrf_token"])
        if mine is not None and mine["status"] == "invited":
            parts.append(f"""
            <span data-testid="collab-invite">
              {self._p('Вас запрошено співавтором цього допису.')}
              <form method="post" class="inline-form"
                    action="/posts/{post["id"]}/collab/accept">
                <input type="hidden" name="csrf_token" value="{csrf}">
                <button type="submit" class="btn btn-primary" data-testid="collab-accept">
                  {self._p('Прийняти')}</button></form>
              <form method="post" class="inline-form"
                    action="/posts/{post["id"]}/collab/decline">
                <input type="hidden" name="csrf_token" value="{csrf}">
                <button type="submit" class="btn btn-secondary">
                  {self._p('Відхилити')}</button></form>
            </span>""")
        elif mine is not None and mine["status"] == "accepted":
            parts.append(f"""
            <form method="post" class="inline-form"
                  action="/posts/{post["id"]}/collab/leave">
              <input type="hidden" name="csrf_token" value="{csrf}">
              <button type="submit" class="btn btn-secondary" data-testid="collab-leave">
                {self._p('Вийти зі співавторства')}</button></form>""")
        if viewer["id"] == post["author_id"]:
            invited = [r for r in rows if r["status"] == "invited"]
            for r in invited:
                parts.append(
                    f'<span class="muted">⏳ @{esc(r["username"])}</span>')
            if len(rows) < 3:
                parts.append(f"""
            <details class="post-menu"><summary>
              {icon("users")} {self._p('Запросити співавтора')}</summary>
              <form method="post" class="form"
                    action="/posts/{post["id"]}/collab/invite">
                <input type="hidden" name="csrf_token" value="{csrf}">
                <label>{self._p('Імʼя користувача взаємного підписника')}
                  <input name="username" maxlength="40" required
                         placeholder="username"></label>
                <p class="muted">{self._p('Допис зʼявиться у профілі співавтора лише після його згоди.')}</p>
                <button type="submit" class="btn btn-primary" data-testid="collab-invite-btn">
                  {self._p('Запросити')}</button>
              </form></details>""")
            for r in rows:
                parts.append(f"""
            <form method="post" class="inline-form"
                  action="/posts/{post["id"]}/collab/remove">
              <input type="hidden" name="csrf_token" value="{csrf}">
              <input type="hidden" name="username"
                     value="{esc(r["username"])}">
              <button type="submit" class="btn btn-secondary">
                {self._p('Прибрати')} @{esc(r["username"])}</button></form>""")
        return "".join(parts)


    def _buy_look(self, conn, user, look, config, data) -> None:
        """Charge only for the confirmed selection. Wearing is a separate action."""
        uid = user["id"]
        try:
            with immediate(conn):
                author = look["user_id"]
                available = conn.execute(
                    "SELECT 1 FROM saved_looks l JOIN users u ON u.id=l.user_id"
                    " WHERE l.id=? AND l.user_id=? AND l.config=? AND"
                    " (l.user_id=? OR (l.is_public=1 AND u.is_private=0 AND u.age_band='18+'))",
                    (look["id"], author, look["config"], uid)).fetchone()
                if not available or self._block_between(conn, uid, author):
                    raise _RaceLost
                missing, subtotal, total, quote = self._look_quote(config, owned_items(conn, uid))
                key, _, expected = str(data.get("look_quote", "")).partition(".")
                if not missing or not re.fullmatch("[0-9a-f]{32}", key) or expected != quote:
                    raise _RaceLost
                self._idem_claim(conn, uid, {"idem": key}, receipt=quote)
                debit = conn.execute(
                    "UPDATE wallets SET balance=balance-? WHERE user_id=? AND balance>=?",
                    (total, uid, total))
                if not debit.rowcount:
                    raise _InsufficientLookBalance
                stamp = now_iso()
                for field, value, _ in missing:
                    conn.execute(
                        "INSERT INTO inventory (user_id,field,value,source,acquired_at)"
                        " VALUES (?,?,?,'shop',?)", (uid, field, value, stamp))
                conn.execute(
                    "INSERT INTO coin_transactions (user_id,amount,reason,created_at)"
                    " VALUES (?,?,'shop',?)", (uid, -total, stamp))
                new_balance = coin_balance(conn, uid)
        except (_RaceLost, _IdemReplay, _IdemConflict, sqlite3.IntegrityError):
            return self._error("Оновіть сторінку й перевірте склад та ціну образу.", HTTPStatus.CONFLICT)
        except _InsufficientLookBalance:
            return self._error(f"Не вистачає монет. Вартість образу — {total} OC.", HTTPStatus.BAD_REQUEST)
        finally:
            conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "items": len(missing), "subtotal": subtotal,
                                    "total": total, "balance": new_balance})
        return self._redirect(f"/looks/{look['id']}")

    GAME_THEMES = ["Світанок", "Неонове місто", "Лісова прогулянка",
                   "Космос", "Вуличний стиль", "Вечірній образ",
                   "Спорт і рух"]

    def _game_day_theme(self):
        day = datetime.now(timezone.utc).date()
        return day.isoformat(), self.GAME_THEMES[day.toordinal() % len(self.GAME_THEMES)]

    def _quiz_of_day(self):
        day, _theme = self._game_day_theme()
        index = datetime.fromisoformat(day).toordinal() % len(self.QUIZ_BANK)
        return day, self.QUIZ_BANK[index]

    def _dance_sequence(self, day: str) -> list[int]:
        seed = int(hashlib.sha256(f"dance:{day}".encode()).hexdigest(), 16)
        return [(seed >> (i * 2)) % 4 for i in range(8)]





    def _header_state(self, user: sqlite3.Row) -> tuple[int, int, int, dict]:
        """Бейджі, нагадування й перевірені станції в одному підключенні."""
        try:
            with connect(self.db_path) as conn:
                row = chat_counts(conn, user)
                community_radio = radio_library.approved(conn)
            return row["m"], row["n"], row["reminder"], community_radio
        except sqlite3.Error:
            return 0, 0, 0, {}

    @staticmethod
    def _notify_mentions(self, conn: sqlite3.Connection, actor_id: int,
                         body: str, post_id: int,
                         exclude_ids: set[int] | None = None) -> None:
        exclude = exclude_ids or set()
        for username in extract_mentions(body):
            target = conn.execute(
                "SELECT id, age_band FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if target is None or target["id"] in exclude:
                continue
            actor = conn.execute(
                "SELECT age_band FROM users WHERE id = ?",
                (actor_id,)).fetchone()
            if actor is not None and (actor["age_band"] == "18+") != \
                    (target["age_band"] == "18+"):
                continue  # mention не обходить вікову межу (audit-sec7)
            if self._block_between(conn, actor_id, target["id"]):
                continue
            self._notify(conn, target["id"], actor_id, "mention",
                         post_id=post_id)


    def _together_partner(self, conn, user, username, kind):
        peer = self._dm_partner(conn, user, username)
        if (not peer or user["is_ai"] or peer["is_ai"] or
                (kind == "together" and "13-15" in (user["age_band"], peer["age_band"]) and
                 user["age_band"] != peer["age_band"])):
            return None
        return peer

    def _public_clip_author(self, conn, clip, viewer):
        """Only an original, public video. Private access and owner privileges don't qualify."""
        if not isinstance(clip, str) or not re.fullmatch(r"post:[1-9][0-9]{0,17}", clip):
            return None
        post_id = int(clip[5:])
        row = conn.execute("""SELECT u.id, u.username, p.image_name
            FROM posts p JOIN users u ON u.id=p.author_id
            WHERE p.id=? AND p.status='published' AND p.held=0 AND p.audience='public'
              AND p.group_id IS NULL AND p.duet_of_id IS NULL AND p.repost_of_id IS NULL
              AND p.media_kind='video' AND u.age_band='18+' AND u.is_private=0 AND u.is_ai=0
              AND (u.banned_until IS NULL OR u.banned_until<=?)
              AND (u.restricted_until IS NULL OR u.restricted_until<=?)
              AND NOT EXISTS (SELECT 1 FROM post_collaborators pc
                              WHERE pc.post_id=p.id AND pc.status='accepted')
        """, (post_id, now_iso(), now_iso())).fetchone()
        if (not row or not (row["image_name"] or "").endswith((".mp4", ".webm"))
                or not self._photo_available(row["image_name"])
                or (viewer and not self._post_visible(conn, viewer["id"], post_id))):
            return None
        return row

    def _watch_link_peer(self, conn, user, author):
        if (user["id"] == author["id"] or user["age_band"] != "18+" or
                self._is_restricted(user) or not self._mutual_follow(conn, user["id"], author["id"])
                or chat_organization.state(conn, user["id"], author["id"])[0]
                or not self._chat_allowed(conn, user, "direct", author["id"])):
            return None
        return self._together_partner(conn, user, author["username"], "together")



    def _watch_clip(self, conn, uid, pid, state):
        """Resolve on every read. An invitation cannot grant access to a post."""
        if not state or state["kind"] != "clip":
            return state
        clip = state["clip"]
        if clip in watch_together.STUDIO_FILMS:
            if (STATIC_DIR / (clip + ".mp4")).is_file():
                return dict(state, src=f"/static/{clip}.mp4")
            return None
        post_id = int(clip[5:])
        for depth in range(2):
            if not all(self._post_visible(conn, viewer, post_id) for viewer in (uid, pid)):
                return None
            post = conn.execute("""SELECT p.image_name,p.media_kind,p.edit_graph,p.repost_of_id
                FROM posts p JOIN users u ON p.author_id=u.id
                WHERE p.id=? AND p.held=0 AND p.status='published'
                AND (u.banned_until IS NULL OR u.banned_until<=?)""", (post_id, now_iso())).fetchone()
            if not post:
                return None
            name = post["image_name"]
            if not name and not depth and post["repost_of_id"]:
                post_id = post["repost_of_id"]
                continue
            if (post["media_kind"] != "video" or not self._photo_available(name)
                    or not name.endswith((".mp4", ".webm"))):
                return None
            edit = self._edit_graph(post)
            return dict(state, src="/media/" + name, trimStart=edit["trim_start"],
                        trimEnd=edit["trim_end"], speed=edit["speed"])


    def _chat_session(self, viewer):
        cookie = self._session_cookie_value()
        if not cookie or not viewer or not viewer["csrf_token"] or "api_token_id" in viewer.keys():
            return None
        return _token_hash(cookie)

    def _chat_allowed(self, conn, viewer, kind, target):
        return (not chat_lock.hidden(conn, viewer["id"], kind, target)
                or bool(chat_lock.remaining(conn, viewer["id"], self._chat_session(viewer))))

    def _chat_guard(self, method, path):
        # Check before rendering, acknowledging reads, polling, or accepting
        # uploads. Scheduled delivery outside a browser has its own permissions.
        if not path.startswith(("/messages", "/chats/")):
            return False
        if path in ("/messages/inbox/organize", "/messages/favorites/set", "/messages/saved/all"):
            return False  # checked inside the action or already filtered by owner
        folder = path == "/messages"
        direct = re.fullmatch(r"/messages/([^/]+)(/.*)?", path)
        group = re.fullmatch(r"/chats/(\d+)(/.*)?", path)
        if not folder and not direct and not group:
            return False
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if not viewer:
                return False
            uid, session = viewer["id"], self._chat_session(viewer)
            # A page forwarded through our service worker can have an "empty"
            # destination even on a real navigation. Only explicit fetches and
            # API routes need the 423 JSON response. Neither format grants access.
            mode = self.headers.get("Sec-Fetch-Mode")
            navigation = mode == "navigate" or self.headers.get("Sec-Fetch-Dest") == "document"
            page_request = method == "GET" and (navigation or not self._wants_json())
            if folder and self.query.get("hidden") != ["1"]:
                if (session and page_request
                        and (navigation or not mode or "text/html" in self.headers.get("Accept", ""))
                        and chat_lock.remaining(conn, uid, session)):
                    chat_lock.close(conn, session)
                    self._chat_closed = True
                return False
            if direct:
                peer = unquote(direct[1]).lower()
                if not conn.execute("""SELECT 1 FROM dm_inbox d JOIN users u ON u.id=d.peer_id
                                       WHERE d.user_id=? AND d.hidden=1 AND u.username=? COLLATE NOCASE""",
                                    (uid, peer)).fetchone():
                    return False
            if group:
                num = group[1].lstrip("0") or "0"
                if len(num) > 19 or int(num) >= 2**63 or not chat_lock.hidden(conn, uid, "group", int(num)):
                    return False
            remaining = chat_lock.remaining(conn, uid, session)
            if remaining:
                self._chat_until = remaining
                return False
            if (not page_request or (direct and direct[2] not in (None, "/secret"))
                    or (group and group[2])):
                if method != "GET":
                    self.close_connection = True  # body hasn't been consumed
                self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
                return True
            keys = int(bool(conn.execute("SELECT 1 FROM passkeys WHERE user_id=? LIMIT 1", (uid,)).fetchone()))
        content = (f'<section id="hidden-gate" data-passkeys="{keys}">'
                   '<noscript>Увімкни JavaScript, щоб підтвердити доступ.</noscript></section>')
        self._send_html(self._page("Приховані чати", content, viewer, body_class="chat-lock-page"))
        return True

    def _chat_password(self, viewer, data):
        uid = str(viewer["id"])
        if self._rate_limited("chat_password", uid):
            return False
        password = data.get("password")
        if not isinstance(password, str) or not password or len(password) > 1024 or not verify_password(
                password, viewer["password_hash"]):
            self._send_json({"ok": False, "error": "Перевір пароль акаунта Orysa."}, HTTPStatus.FORBIDDEN)
            return False
        self.rate_limiter.reset("chat_password:" + uid)
        return True





    def _chat_portraits(self, conn, viewer, people):
        """Map already authorized DM contacts to their public chat portraits in batches."""
        pictures = self._picture_urls(conn, viewer["id"], [p["username"] for p in people])
        portraits = {name: ("photo", url) for name, url in pictures.items()}
        for start in range(0, len(people), 300):
            batch = people[start:start + 300]
            # Match _profile_full_visible after the conversation and block checks.
            # Only the author's own published, pinned, public photo is eligible.
            covers = conn.execute(f"""
                SELECT u.username, (SELECT p.image_name FROM posts p WHERE p.author_id=u.id
                    AND p.pinned=1 AND p.held=0 AND p.status='published' AND p.audience='public'
                    AND p.group_id IS NULL AND p.repost_of_id IS NULL AND p.media_kind='image'
                    AND p.image_name IS NOT NULL ORDER BY p.id DESC LIMIT 1) AS photo
                FROM users u WHERE u.username IN ({','.join('?' for _ in batch)})
                  AND ((u.is_private=0 AND (u.age_band='18+' OR ?!='18+')) OR
                       (u.age_band='18+' AND EXISTS(SELECT 1 FROM follows f
                            WHERE f.follower_id=? AND f.following_id=u.id)))""",
                (*(p["username"] for p in batch), viewer["age_band"], viewer["id"]))
            for row in covers:
                if row["username"] not in portraits and row["photo"] and self._photo_available(row["photo"]):
                    portraits[row["username"]] = ("photo", "/media/" + row["photo"])
            # Use the same public catalogue allowlist as discovery. No custom face data.
            rest = [p for p in batch if p["username"] not in portraits]
            for name, model in self._public_portraits(conn, rest).items():
                portraits[name] = ("model", f"/static/portrait-{model}.webp")
        return portraits

    @staticmethod
    def _private_message_media(self, conn, viewer, message_id):
        """A known file URL is subject to current chat access, even for range requests."""
        uid = viewer["id"]
        row = conn.execute(
            """SELECT m.voice_name, m.attach_kind, m.attach_label, m.attach_name, u.username, u.id AS peer_id
                 FROM messages m JOIN users u
                   ON u.id = CASE WHEN m.sender_id=? THEN m.recipient_id ELSE m.sender_id END
                WHERE m.id=? AND (m.sender_id=? OR m.recipient_id=?)
                  AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=m.id)
                  AND NOT EXISTS(SELECT 1 FROM dm_inbox d WHERE d.user_id=?
                      AND d.peer_id=u.id AND m.id<=d.cleared_through)""",
            (uid, message_id, uid, uid, uid, uid)).fetchone()
        if row and self._chat_allowed(conn, viewer, "direct", row["peer_id"]) and self._dm_partner(conn, viewer, row["username"]):
            return row
        return None

    def _claim_message(self, conn, sender, scope, data, body, *, lookup_only=False) -> bool:
        """Replay an existing receipt or reserve in the message transaction unless just checking."""
        if "client_message_id" not in data:  # HTML forms and older clients
            return True
        key = data["client_message_id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", key):
            conn.close()
            self._error("Некоректний ідентифікатор повідомлення.", HTTPStatus.BAD_REQUEST)
            return False
        payload = [body, str(data.get("reply_to") or ""), data.get("share_world") is True,
                   data.get("silent") is True, data.get("send_at")]
        # Keep prior receipts valid when retrying a send after an upgrade.
        if data.get("quote_text"):
            payload.append(data["quote_text"])
        if "forward_from" in data:
            payload.append(["forward", data["forward_from"]])
        digest = hashlib.sha256(json.dumps(payload).encode()).hexdigest()
        if not lookup_only:
            inserted = conn.execute(
                "INSERT OR IGNORE INTO message_requests (sender_id, scope, client_id, fingerprint)"
                " VALUES (?, ?, ?, ?)", (sender, scope, key, digest))
            if inserted.rowcount:
                return True
        previous = conn.execute(
            "SELECT message_id, fingerprint, scheduled FROM message_requests"
            " WHERE sender_id = ? AND scope = ? AND client_id = ?",
            (sender, scope, key)).fetchone()
        if lookup_only and previous is None:
            return True
        conn.rollback()
        conn.close()
        if previous["fingerprint"] != digest:
            self._error("Цей ідентифікатор уже використано.", HTTPStatus.CONFLICT)
        else:
            self._send_json({"ok": True, "id": previous["message_id"], "replayed": True,
                             "scheduled": bool(previous["scheduled"])})
        return False

    @staticmethod
    def _forward_author(self, conn, user, data, body):
        """Validate an exact text copy here, inside the normal send transaction.

        No source conversation, message ID or user-supplied name is sent to
        the destination. NULL means a normal message, an empty forwarded_label
        marks a personal forward even if the original account is later deleted.
        """
        if "forward_from" not in data:
            return None, None
        ref = data["forward_from"]
        if (not isinstance(ref, dict) or type(ref.get("id")) is not int
                or not 0 < ref["id"] < 2**63 or data.get("send_at") is not None
                or data.get("share_world") or data.get("reply_to") or data.get("quote_text")):
            return None
        uid, mid = user["id"], ref["id"]
        if ref.get("kind") == "direct":
            row = conn.execute("""SELECT m.*, u.username AS peer
                FROM messages m JOIN users u ON u.id=CASE WHEN m.sender_id=? THEN m.recipient_id ELSE m.sender_id END
                WHERE m.id=? AND (m.sender_id=? OR m.recipient_id=?)""", (uid, mid, uid, uid)).fetchone()
            if not row or row["voice_name"] or row["attach_name"] or row["world_share"]:
                return None
            peer = self._dm_partner(conn, user, row["peer"])
            if (not peer or not self._chat_allowed(conn, user, "direct", peer["id"])
                    or mid <= chat_organization.state(conn, uid, peer["id"])[1]
                    or chat_organization.removed(conn, uid, mid)):
                return None
        elif ref.get("kind") == "group":
            row = conn.execute("""SELECT m.*, c.kind, c.title FROM chat_group_messages m
                JOIN chat_groups c ON c.id=m.chat_id
                JOIN chat_group_members me ON me.chat_id=c.id AND me.user_id=?
                WHERE m.id=?""", (uid, mid)).fetchone()
            if not row or not self._chat_allowed(conn, user, "group", row["chat_id"]):
                return None
        else:
            return None
        if body != row["body"]:
            return None
        if row["forwarded_label"] is not None:
            return row["forwarded_author_id"], row["forwarded_label"]
        if ref["kind"] == "group":
            if row["bot_label"]:
                return None, row["bot_label"]
            if row["kind"] == "channel":
                return None, row["title"]
        return row["sender_id"], ""

    def _forward_captions(self, conn, viewer, rows):
        # Resolve the original author for this viewer, never the last sender.
        # Do not expose a handle, account id or source conversation.
        forwarded = [row for row in rows if row["forwarded_label"] is not None]
        if not forwarded:
            return {}
        ids = {r["forwarded_author_id"] for r in forwarded if r["forwarded_author_id"]}
        authors = {}
        portraits = {}
        if ids:
            uid = viewer["id"]
            visible = conn.execute(f"""SELECT u.id, u.display_name, u.username FROM users u
                WHERE u.id IN ({','.join('?' * len(ids))})
                  AND (u.id=? OR (u.age_band='18+' AND (u.is_private=0
                       OR EXISTS (SELECT 1 FROM follows f WHERE f.follower_id=? AND f.following_id=u.id))))
                  AND NOT EXISTS (SELECT 1 FROM blocks b WHERE
                      (b.blocker_id=u.id AND b.blocked_id=?) OR (b.blocker_id=? AND b.blocked_id=u.id))""",
                (*ids, uid, uid, uid, uid))
            authors = {r["id"]: r for r in visible}
            if authors:
                # Resolve for the recipient every time, just like their inbox.
                # A forward never stores another person's picture or private model.
                portraits = self._chat_portraits(conn, viewer, list(authors.values()))
        uk = self._language(viewer) == "uk"
        result = {}
        for row in forwarded:
            author = authors.get(row["forwarded_author_id"])
            name = author["display_name"] if author else row["forwarded_label"]
            fields = {"forwarded": "Переслане повідомлення" if uk else "Forwarded message"}
            if name:
                fields["forwarded"] = ("Переслано · " if uk else "Forwarded · ") + name
                fields["forwarded_initial"] = initials(name, "")[0]
                if author and author["username"] in portraits:
                    fields["forwarded_picture"] = portraits[author["username"]][1]
            result[row["id"]] = fields
        return result

    @staticmethod
    def _chat_member_check(self, conn, user, target_id: int) -> str | None:
        """Чи можна додати людину в груповий чат (блоки, неповнолітні)."""
        if target_id == user["id"]:
            return None
        if self._block_between(conn, user["id"], target_id):
            return "blocked"
        target = conn.execute(
            "SELECT age_band FROM users WHERE id = ?",
            (target_id,)).fetchone()
        if target is None:
            return "not_found"
        if "13-15" in {target["age_band"], user["age_band"]} \
                and target["age_band"] != user["age_band"]:
            return "minor"
        if (target["age_band"] == "18+") != (user["age_band"] == "18+") \
                and not self._mutual_follow(conn, user["id"], target_id):
            return "minor"
        return None


    def _issue_token_pair(self, conn, user_id: int, family_id: str,
                          scope: str) -> dict:
        access = "orysa_" + secrets.token_urlsafe(32)
        refresh = "orysa_r_" + secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        access_exp = (now + timedelta(hours=1)).isoformat(timespec="seconds")
        refresh_exp = (now + timedelta(days=30)).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO api_tokens (user_id, name, token_hash, scope,"
            " expires_at, family_id, kind, created_at)"
            " VALUES (?, 'api-access', ?, ?, ?, ?, 'access', ?)",
            (user_id, _token_hash(access), scope, access_exp, family_id,
             now_iso()))
        conn.execute(
            "INSERT INTO api_tokens (user_id, name, token_hash, scope,"
            " expires_at, family_id, kind, created_at)"
            " VALUES (?, 'api-refresh', ?, ?, ?, ?, 'refresh', ?)",
            (user_id, _token_hash(refresh), scope, refresh_exp, family_id,
             now_iso()))
        return {"ok": True, "access_token": access, "refresh_token": refresh,
                "token_type": "Bearer", "scope": scope,
                "expires_at": access_exp, "refresh_expires_at": refresh_exp}

    # -- passkeys (WebAuthn, №56) -------------------------------------------
    # Атестація none, ES256; challenge одноразовий (хеш у базі, 5 хв);
    # перевіряємо origin, RP ID hash, UP/UV, підпис і sign_count.
    # Пароль + TOTP лишаються запасним шляхом.

    @staticmethod
    def _rp_id(self) -> str:
        host = (self.headers.get("Host") or "localhost").strip().lower()
        return host.split(":")[0] or "localhost"

    def _allowed_origins(self) -> set[str]:
        host = (self.headers.get("Host") or "localhost").strip().lower()
        return {f"https://{host}", f"http://{host}"}

    def _issue_challenge(self, conn, purpose: str,
                         user_id: int | None) -> str:
        challenge = secrets.token_bytes(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(minutes=5)).isoformat(timespec="seconds")
        with conn:
            conn.execute(
                "DELETE FROM passkey_challenges WHERE expires_at <= ?",
                (now_iso(),))
            conn.execute(
                "INSERT INTO passkey_challenges (challenge_hash, purpose,"
                " user_id, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
                (hashlib.sha256(challenge).hexdigest(), purpose, user_id,
                 expires, now_iso()))
        return self._b64url(challenge)

    def _consume_challenge(self, conn, purpose: str,
                           challenge_b64url: str,
                           user_id: int | None = None) -> bool:
        """Одноразово гасить challenge; True лише за точного збігу."""
        try:
            raw = self._b64url_decode(challenge_b64url)
        except (ValueError, TypeError):
            return False
        digest = hashlib.sha256(raw).hexdigest()
        with conn:
            row = conn.execute(
                "SELECT user_id FROM passkey_challenges"
                " WHERE challenge_hash = ? AND purpose = ?"
                " AND expires_at > ?",
                (digest, purpose, now_iso())).fetchone()
            if row is None:
                return False
            conn.execute(
                "DELETE FROM passkey_challenges WHERE challenge_hash = ?",
                (digest,))
        return user_id is None or row["user_id"] == user_id

    @staticmethod
    def _problem(self, status, code, title):
        body = json.dumps({"type": f"https://orysa.app/problems/{code}",
                           "title": title, "status": int(status),
                           "code": code}).encode()
        self._send_bytes(body, "application/problem+json; charset=utf-8",
                         status=status)






    def _idem_claim(self, conn, user_id: int, data, *, receipt: str = "{}") -> None:
        """Claim ключа форми/заголовка у тій самій транзакції, що й гроші.

        Повтор того самого POST (даблклік, втрачена відповідь) піднімає
        _IdemReplay до будь-якого списання. Без ключа — стара поведінка
        для API-клієнтів, які ключ не надіслали."""
        raw = str((data or {}).get("idem") or
                  self.headers.get("Idempotency-Key") or "").strip()[:128]
        if not raw:
            return
        key = urlparse(self.path).path + "\n" + raw
        cursor = conn.execute(
            "INSERT OR IGNORE INTO idempotency_keys"
            " (user_id, key, response, created_at) VALUES (?, ?, ?, ?)",
            (user_id, key, receipt, now_iso()))
        if cursor.rowcount != 1:
            if receipt != "{}":
                prior = conn.execute(
                    "SELECT response FROM idempotency_keys WHERE user_id = ? AND key = ?",
                    (user_id, key)).fetchone()
                if not prior or prior[0] != receipt:
                    raise _IdemConflict
            raise _IdemReplay

    def _idem_seen(self, conn, user_id: int, data) -> bool:
        raw = str((data or {}).get("idem") or
                  self.headers.get("Idempotency-Key") or "").strip()[:128]
        if not raw:
            return False
        key = urlparse(self.path).path + "\n" + raw
        return conn.execute(
            "SELECT 1 FROM idempotency_keys WHERE user_id = ? AND key = ?",
            (user_id, key)).fetchone() is not None

    def _api_idempotent(self, conn, user_id: int):
        """(key, збережена відповідь|None) за Idempotency-Key."""
        key = ((urlparse(self.path).path + "\n") +
               (self.headers.get("Idempotency-Key") or "").strip())[:256]
        if key.endswith("\n"):
            key = ""
        if not key:
            return "", None
        saved = conn.execute(
            "SELECT response FROM idempotency_keys"
            " WHERE user_id = ? AND key = ?", (user_id, key)).fetchone()
        return key, (json.loads(saved["response"]) if saved else None)

    @staticmethod
    def _brand_api_user(self, conn, needed: str):
        """Власник бренду (сесія) або партнерський ключ зі скоупом."""
        viewer = self.current_user(conn)
        if viewer is None:
            self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                          "Потрібна авторизація")
            return None
        if not viewer["is_business"] or viewer["age_band"] != "18+":
            self._problem(HTTPStatus.NOT_FOUND, "not-found",
                          "Кабінет бренду не знайдено")
            return None
        if not self._partner_scope_ok(viewer, needed):
            self._problem(HTTPStatus.FORBIDDEN, "insufficient-scope",
                          f"Ключу бракує скоупу {needed}")
            return None
        return viewer








    def _api_visible_post(self, conn, user, post_id: int):
        post = self._post_visible(conn, user["id"], post_id)
        if post is None or post["status"] != "published" or post["held"]:
            return None
        if self._block_between(conn, user["id"], post["author_id"]):
            return None
        return post







    def _read_multipart(self) -> tuple[dict, dict]:
        content_type = self.headers.get("Content-Type") or ""
        match = re.search(r"boundary=([^;]+)", content_type)
        if not match:
            raise ValueError("no_boundary")
        length = self._content_length(MAX_VIDEO_BYTES + MAX_BODY_BYTES)
        raw = self._read_exactly(length) if length else b""
        return parse_multipart(raw, match.group(1).strip().strip('"'))



    def _authed_write(self) -> tuple[sqlite3.Connection, sqlite3.Row, dict] | None:
        """Спільний початок захищених дій: тіло запиту + вхід + CSRF."""
        try:
            data = self._read_body()
        except ValueError:
            self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return None
        return self._authed_write_data(data)

    def _authed_write_data(self, data: dict) -> tuple[sqlite3.Connection, sqlite3.Row, dict] | None:
        conn = connect(self.db_path)
        user = self._require_user(conn)
        if user is None:
            conn.close()
            return None
        path = urlparse(self.path).path
        economy = (
            path.rstrip("/") in ("/world/daily", "/shop/buy", "/shop/checkout", "/gifts", "/gift-link", "/season/pass",
                     "/phygital/redeem", "/settings/business",
                     "/crates/open", "/season/claim")
            or re.fullmatch(r"/missions/[^/]+/claim", path)
            or re.fullmatch(r"/gift/[A-Za-z0-9_-]{20,80}/(claim|cancel)",
                            path)
            or path.startswith(("/marketplace/", "/plus/", "/brand/",
                               "/designer/"))
            or re.fullmatch(r"/users/[^/]+/gift", path)
            or re.fullmatch(r"/looks/\d+/buy", path)
            or re.fullmatch(r"/groups/[^/]+/channels/\d+/buy", path)
            or re.fullmatch(r"/city/events/\d+/ticket", path))
        if economy and user["is_ai"]:
            conn.close()
            self._error("ШІ-персонажі не беруть участі в економіці.",
                        HTTPStatus.FORBIDDEN)
            return None
        if economy and user["age_band"] != "18+":
            conn.close()
            self._error("Фінансові механіки доступні з 18 років.",
                        HTTPStatus.FORBIDDEN)
            return None
        if (self.headers.get("Authorization") or "").startswith("Bearer ") \
                and (economy or path.startswith("/settings/")
                     or path.startswith("/api-tokens")):
            conn.close()
            self._error("API-токену недоступні економіка й налаштування"
                        " акаунта.", HTTPStatus.FORBIDDEN)
            return None
        if self._is_restricted(user) and not (
                path.startswith(("/settings", "/appeals", "/logout",
                                 "/moderation/appeal"))
                or path in ("/logout",)):
            conn.close()
            self._error("Акаунт тимчасово обмежено модерацією.",
                        HTTPStatus.FORBIDDEN)
            return None
        if not self._check_csrf(user, data):
            conn.close()
            return None
        if self._rate_limited("write", str(user["id"])):
            conn.close()
            return None
        return conn, user, data



    def _group_staff(self, conn, slug: str, user_id: int):
        return conn.execute(
            "SELECT g.*, gm.role AS my_role FROM groups g"
            " LEFT JOIN group_members gm ON gm.group_id = g.id"
            " AND gm.user_id = ? WHERE g.slug = ?",
            (user_id, slug)).fetchone()





    def _finalize_due_contests(self, conn: sqlite3.Connection) -> None:
        """Турніри з дедлайном, що минув, завершуються самі: переможець,
        нагородний ящик, архів результату. Раніше турнір не завершувався
        ніколи (помічник №21)."""
        due = conn.execute(
            "SELECT id, created_by FROM group_events"
            " WHERE kind = 'contest' AND status = 'open'"
            " AND ends_at IS NOT NULL AND ends_at <= ?",
            (now_iso(),)).fetchall()
        for event in due:
            winner = conn.execute(
                "SELECT ce.id, ce.user_id,"
                " (SELECT COUNT(*) FROM contest_votes v"
                "  WHERE v.entry_id = ce.id) AS votes"
                " FROM contest_entries ce WHERE ce.event_id = ?"
                " ORDER BY votes DESC, ce.id ASC LIMIT 1",
                (event["id"],)).fetchone()
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE group_events SET status = 'finished',"
                    " winner_entry_id = ?, finalized_at = ?"
                    " WHERE id = ? AND status = 'open'",
                    (winner["id"] if winner else None, now_iso(),
                     event["id"]))
                if cursor.rowcount != 1 or winner is None:
                    continue
                conn.execute(
                    "INSERT INTO crates (user_id, source, created_at)"
                    " VALUES (?, 'contest_win', ?)",
                    (winner["user_id"], now_iso()))
                if winner["user_id"] != event["created_by"]:
                    self._notify(conn, winner["user_id"],
                                 event["created_by"], "gift")



    def _gift_ticket(self, conn, token: str):
        """Квиток подарунка за хешем; прострочений повертає річ власнику."""
        row = conn.execute(
            "SELECT t.*, u.username AS sender_name, u.display_name"
            " AS sender_display FROM gift_tickets t"
            " JOIN users u ON u.id = t.sender_id WHERE t.token_hash = ?",
            (_token_hash(token),)).fetchone()
        if (row is not None and row["claimed_at"] is None
                and row["returned_at"] is None
                and row["expires_at"] <= now_iso()):
            try:
                with immediate(conn):
                    cur = conn.execute(
                        "UPDATE gift_tickets SET returned_at = ?"
                        " WHERE id = ? AND claimed_at IS NULL"
                        " AND returned_at IS NULL",
                        (now_iso(), row["id"]))
                    if cur.rowcount == 1:
                        conn.execute(
                            "INSERT OR IGNORE INTO inventory"
                            " (user_id, field, value, source, acquired_at)"
                            " VALUES (?, ?, ?, 'gift-return', ?)",
                            (row["sender_id"], row["field"], row["value"],
                             now_iso()))
            except sqlite3.Error:
                pass
            row = conn.execute(
                "SELECT t.*, u.username AS sender_name, u.display_name"
                " AS sender_display FROM gift_tickets t"
                " JOIN users u ON u.id = t.sender_id WHERE t.id = ?",
                (row["id"],)).fetchone()
        return row

    def _sweep_gift_tickets(self, conn, user_id: int) -> None:
        """Прострочені подарунки повертаються самі, без відкриття посилання."""
        rows = conn.execute(
            "SELECT id, field, value FROM gift_tickets"
            " WHERE sender_id = ? AND claimed_at IS NULL"
            " AND returned_at IS NULL AND expires_at <= ?",
            (user_id, now_iso())).fetchall()
        for row in rows:
            try:
                with immediate(conn):
                    cur = conn.execute(
                        "UPDATE gift_tickets SET returned_at = ?"
                        " WHERE id = ? AND claimed_at IS NULL"
                        " AND returned_at IS NULL",
                        (now_iso(), row["id"]))
                    if cur.rowcount == 1:
                        conn.execute(
                            "INSERT OR IGNORE INTO inventory"
                            " (user_id, field, value, source, acquired_at)"
                            " VALUES (?, ?, ?, 'gift-return', ?)",
                            (user_id, row["field"], row["value"],
                             now_iso()))
            except sqlite3.Error:
                pass


    def _mutual_followers(self, conn, a: int, b: int) -> bool:
        return conn.execute(
            "SELECT COUNT(*) FROM follows WHERE"
            " (follower_id = ? AND following_id = ?)"
            " OR (follower_id = ? AND following_id = ?)",
            (a, b, b, a)).fetchone()[0] == 2


    def _call_row(self, conn, call_id: int, user_id: int):
        return conn.execute(
            "SELECT c.*, cu.username AS caller_username,"
            " cu.display_name AS caller_name,"
            " tu.username AS callee_username,"
            " tu.display_name AS callee_name"
            " FROM calls c JOIN users cu ON cu.id = c.caller_id"
            " JOIN users tu ON tu.id = c.callee_id"
            " WHERE c.id = ? AND (c.caller_id = ? OR c.callee_id = ?)",
            (call_id, user_id, user_id)).fetchone()


    def _group_call_channel(self, conn, slug: str, channel_id: int,
                            user):
        group = self._group_row(conn, slug, user["id"])
        if group is None or not group["my_role"]:
            return None, None, ("Дзвінки каналу доступні учасникам спільноти.",
                                HTTPStatus.FORBIDDEN)
        channel = conn.execute(
            "SELECT * FROM group_channels WHERE id = ? AND group_id = ?",
            (channel_id, group["id"])).fetchone()
        if channel is None:
            return group, None, ("Канал не знайдено.", HTTPStatus.NOT_FOUND)
        has_access = (
            not channel["price_coins"]
            or group["my_role"] in ("owner", "moderator")
            or conn.execute(
                "SELECT 1 FROM channel_access WHERE channel_id = ?"
                " AND user_id = ?", (channel_id, user["id"])).fetchone())
        if not has_access:
            return group, channel, (
                "Спочатку відкрийте доступ до платного каналу.",
                HTTPStatus.FORBIDDEN)
        return group, channel, None

    def _group_call_room(self, conn, room_id: int):
        return conn.execute(
            "SELECT r.*, g.slug AS group_slug, g.name AS group_name,"
            " c.name AS channel_name, hu.username AS host_username"
            " FROM group_call_rooms r"
            " JOIN groups g ON g.id = r.group_id"
            " JOIN group_channels c ON c.id = r.channel_id"
            " JOIN users hu ON hu.id = r.host_id WHERE r.id = ?",
            (room_id,)).fetchone()

    def _group_call_participants(self, conn, room_id: int):
        return conn.execute(
            "SELECT p.*, u.username, u.display_name, u.avatar_config,"
            " u.age_band, gm.role AS group_role"
            " FROM group_call_participants p"
            " JOIN users u ON u.id = p.user_id"
            " JOIN group_call_rooms r ON r.id = p.room_id"
            " LEFT JOIN group_members gm"
            "  ON gm.group_id = r.group_id AND gm.user_id = p.user_id"
            " WHERE p.room_id = ? AND p.left_at IS NULL"
            " AND p.kicked_at IS NULL ORDER BY p.joined_at, p.user_id",
            (room_id,)).fetchall()

    def _group_call_join_problem(self, conn, room, user) -> str | None:
        if user["is_ai"]:
            return "ШІ-персонажі не беруть участі у дзвінках."
        group = self._group_row(conn, room["group_slug"], user["id"])
        if group is None or not group["my_role"]:
            return "Дзвінки каналу доступні учасникам спільноти."
        _, _, problem = self._group_call_channel(
            conn, room["group_slug"], room["channel_id"], user)
        if problem:
            return problem[0]
        previous = conn.execute(
            "SELECT kicked_at FROM group_call_participants"
            " WHERE room_id = ? AND user_id = ?",
            (room["id"], user["id"])).fetchone()
        if previous and previous["kicked_at"]:
            return "Модератор видалив вас із цього дзвінка."
        participants = self._group_call_participants(conn, room["id"])
        if user["id"] not in {p["user_id"] for p in participants} \
                and len(participants) >= room["max_participants"]:
            return "Кімната заповнена (максимум 8 учасників)."
        for participant in participants:
            if participant["user_id"] == user["id"]:
                continue
            if self._block_between(conn, user["id"],
                                   participant["user_id"]):
                return "Дзвінок недоступний через блокування."
            # Дитина ніколи не опиняється у голосі/відео з незнайомцем:
            # якщо хоч один із пари неповнолітній, потрібні взаємні
            # підписки, як у дзвінках 1-на-1.
            if (user["age_band"] != "18+"
                    or participant["age_band"] != "18+") \
                    and not self._mutual_followers(
                        conn, user["id"], participant["user_id"]):
                return ("Неповнолітні можуть бути у дзвінку лише з "
                        "взаємними підписниками.")
        return None

    @staticmethod
    def _livekit_token(self, room, user, can_publish: bool,
                       room_name: str | None = None,
                       publish_data: bool = True) -> dict | None:
        config = self._livekit_config()
        if not config:
            return None
        url, api_key, api_secret = config
        now = int(time.time())

        def encoded(value: dict) -> str:
            raw = json.dumps(value, separators=(",", ":")).encode()
            return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

        header = encoded({"alg": "HS256", "typ": "JWT"})
        payload = encoded({
            "iss": api_key, "sub": user["username"],
            "name": user["display_name"], "nbf": now, "exp": now + 3600,
            "video": {
                "roomJoin": True,
                "room": room_name or f"orysa-group-{room['id']}",
                "canPublish": can_publish,
                "canSubscribe": True,
                "canPublishData": publish_data,
            },
        })
        signature = hmac.new(
            api_secret.encode(), f"{header}.{payload}".encode(),
            hashlib.sha256).digest()
        token = (f"{header}.{payload}."
                 + base64.urlsafe_b64encode(signature).rstrip(b"=").decode())
        return {"provider": "livekit", "url": url, "token": token,
                "room": room_name or f"orysa-group-{room['id']}"}

    def _group_call_state(self, conn, room, user) -> dict:
        participants = self._group_call_participants(conn, room["id"])
        mine = next((p for p in participants
                     if p["user_id"] == user["id"]), None)
        return {
            "id": room["id"], "status": room["status"],
            "mode": room["mode"], "group": room["group_slug"],
            "group_name": room["group_name"],
            "channel_id": room["channel_id"],
            "channel": room["channel_name"],
            "host": room["host_username"],
            "max_participants": room["max_participants"],
            "transport": ("livekit" if os.environ.get("LIVEKIT_URL")
                          else "mesh"),
            "me": user["username"],
            "joined": mine is not None,
            "participants": [{
                "id": p["user_id"], "username": p["username"],
                "name": p["display_name"], "mode": p["mode"],
                "muted": bool(p["muted"] or p["moderator_muted"]),
                "moderator_muted": bool(p["moderator_muted"]),
                "host": p["user_id"] == room["host_id"],
                "group_role": p["group_role"],
                "avatar": avatar_config_of(p),
            } for p in participants],
        }

    def _join_group_call(self, conn, room, user, mode: str) -> str | None:
        problem = self._group_call_join_problem(conn, room, user)
        if problem:
            return problem
        conn.execute(
            "INSERT INTO group_call_participants"
            " (room_id, user_id, mode, muted, moderator_muted, joined_at)"
            " VALUES (?, ?, ?, 0, 0, ?)"
            " ON CONFLICT(room_id, user_id) DO UPDATE SET"
            " mode = excluded.mode, left_at = NULL,"
            " joined_at = excluded.joined_at",
            (room["id"], user["id"], mode, now_iso()))
        return None

    def _publish_due(self, conn: sqlite3.Connection) -> None:
        """Заплановані дописи, чий час настав, публікуються самі.
        Спочатку дешевий EXISTS за індексом (status, publish_at):
        звичайний перегляд стрічки не тягне рядки й не пише."""
        now = now_iso()
        if not conn.execute(
                "SELECT 1 FROM posts WHERE status = 'scheduled'"
                " AND publish_at <= ? LIMIT 1", (now,)).fetchone():
            return
        due = conn.execute(
            "SELECT id, author_id, body, publish_at FROM posts"
            " WHERE status = 'scheduled' AND publish_at <= ?",
            (now,)).fetchall()
        if not due:
            return
        with conn:
            for post in due:
                cursor = conn.execute(
                    "UPDATE posts SET status = 'published',"
                    " created_at = publish_at WHERE id = ?"
                    " AND status = 'scheduled'", (post["id"],))
                if cursor.rowcount != 1:
                    continue
                for tag in extract_hashtags(post["body"]):
                    conn.execute(
                        "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                        " VALUES (?, ?)", (post["id"], tag))
                self._notify_mentions(conn, post["author_id"],
                                      post["body"], post["id"])
                earn_coins(conn, post["author_id"], "post", post["id"])



    def _remove_media_file(self, image_name: str | None) -> None:
        """Стирає все сімейство медіа: оригінал + похідні + HLS.

        Веб-доступ до orphan закритий, але це не стирання: похідні
        (270/480/720p, AV1, постер, сегменти) не мають лишатися на
        диску й у бекапах після видалення контенту."""
        erase_media_family(self.upload_dir, image_name)

    def _post_visible(self, conn, viewer_id: int, post_id: int):
        """Допис, видимий глядачу, або None (QA P0: дії за id не
        розкривають чернетки/close-friends/приватних/неповнолітніх)."""
        rows = self._visible_posts(conn, viewer_id, (post_id,))
        return rows[0] if rows else None

    @staticmethod
    def _profile_badges(self, profile: sqlite3.Row) -> str:
        badges = []
        try:
            if profile["is_business"]:
                verified = (" ✓" if profile["business_verified"] else "")
                badges.append(
                    f'<span class="badge">{icon("building")} Бізнес{verified}</span>')
        except (KeyError, IndexError):
            pass
        with connect(self.db_path) as conn:
            plus = conn.execute(
                "SELECT 1 FROM subscriptions WHERE user_id = ?"
                " AND status = 'active' AND renews_at > ?",
                (profile["id"], now_iso())).fetchone()
        if plus:
            badges.append(f'<span class="badge">{icon("sparkles")} Orysa+</span>')
        return " ".join(badges)

    def _spend_coins(self, conn: sqlite3.Connection, user_id: int,
                     price: int, reason: str,
                     ref_id: int | None = None) -> bool:
        cursor = conn.execute(
            "UPDATE wallets SET balance = balance - ?"
            " WHERE user_id = ? AND balance >= ?", (price, user_id, price))
        if cursor.rowcount != 1:
            return False
        conn.execute(
            "INSERT INTO coin_transactions (user_id, amount, reason,"
            " ref_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, -price, reason, ref_id, now_iso()))
        return True








    def _credit_coins(self, conn: sqlite3.Connection, user_id: int,
                      amount: int, reason: str,
                      ref_id: int | None = None) -> None:
        if amount <= 0:
            return
        conn.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET"
            " balance = balance + excluded.balance", (user_id, amount))
        conn.execute(
            "INSERT INTO coin_transactions (user_id, amount, reason,"
            " ref_id, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, reason, ref_id, now_iso()))








    def _expire_offers(self, conn) -> None:
        """Прострочені пропозиції: ескроу повертається покупцеві."""
        rows = conn.execute(
            "SELECT id, buyer_id, price_coins FROM marketplace_offers"
            " WHERE status IN ('pending', 'countered')"
            " AND expires_at <= ?", (now_iso(),)).fetchall()
        for row in rows:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'expired',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), row["id"]))
                if cursor.rowcount == 1:
                    self._credit_coins(conn, row["buyer_id"],
                                       row["price_coins"], "offer_refund", row["id"])



    def _offer_reply(self, payload: dict) -> None:
        if self._wants_json():
            self._send_json(payload)
        else:
            self._redirect("/marketplace")

    # -- 3D-пайплайн продуктів брендів --------------------------------------



    def _authenticity_code(self) -> str:
        return secrets.token_hex(8).upper()


    def _brand_stats(self, conn, brand_id: int) -> dict:
        editions = conn.execute(
            "SELECT e.*, (SELECT COUNT(*) FROM edition_items i"
            " WHERE i.edition_id = e.id) AS owners,"
            " (SELECT COUNT(*) FROM ownership_history h"
            "  JOIN edition_items i ON i.id = h.item_id"
            "  WHERE i.edition_id = e.id AND h.kind = 'resale')"
            "  AS resales"
            " FROM limited_editions e WHERE e.creator_id = ?"
            " ORDER BY e.id DESC", (brand_id,)).fetchall()
        revenue = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM coin_transactions"
            " WHERE user_id = ? AND reason IN"
            " ('edition_sale', 'edition_royalty')",
            (brand_id,)).fetchone()[0]
        wearing = 0
        for edition in editions:
            for row in conn.execute(
                    "SELECT u.avatar_config FROM edition_items i"
                    " JOIN users u ON u.id = i.owner_id"
                    " WHERE i.edition_id = ?", (edition["id"],)):
                config = avatar_config_of(row)
                if config.get(edition["field"]) == edition["value"]:
                    wearing += 1
        return {"editions": editions, "revenue_coins": revenue,
                "wearing_now": wearing}

    def _help_contact_form(self, viewer) -> str:
        if viewer is None:
            return '<p><a class="btn btn-primary" href="/login">Увійти й написати підтримці</a></p>'
        return f"""
        <section class="card">
          <h2>{self._p('Написати підтримці')}</h2>
          <form method="post" action="/help/contact" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <label>Пріоритет
              <select name="priority">
                <option value="P0">P0 — терміново, безпека</option>
                <option value="P1">P1 — не працює важливе</option>
                <option value="P2" selected>P2 — звичайне питання</option>
                <option value="P3">P3 — пропозиція</option>
              </select></label>
            <label>Тема <input type="text" name="subject" maxlength="120" required></label>
            <label>Повідомлення
              <textarea name="body" rows="4" maxlength="2000" required></textarea></label>
            <button type="submit" class="btn btn-primary" data-testid="help-send">{self._p('Надіслати')}</button>
          </form>
        </section>"""


    def __init__(self, *args, max_connections: int = 64, **kwargs):
        self.request_slots = threading.BoundedSemaphore(max_connections)
        self.wakeups = realtime.Wakeups()
        self.practice = chat_solo.Practice()
        self.tables = chat_sockets.Tables()
        self._worker = threading.local()
        self._chat_visits = {}
        self._chat_lock = threading.Lock()
        super().__init__(*args, **kwargs)

    _next_delivery = 0.0

    def serve_static(self, name: str) -> None:
        if ((name.endswith(".mp4") and name[:-4] in studio_films.FILMS)
                or name in ("ss27-motion.mp4", "arrival.mp3", "miso-lantern.mp4", "miso-aurora.mp4")):
            clip = STATIC_DIR / name
            if not clip.is_file():
                return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
            media_type = "audio/mpeg" if name == "arrival.mp3" else "video/mp4"
            return self._serve_range(clip, media_type, "public, max-age=3600")
        # лише ім'я файлу або models/<ім'я>.glb, без переходів каталогами
        if name.startswith("models/") and name.endswith(".glb"):
            target = STATIC_DIR / "models" / Path(name).name
        elif name.startswith("fonts/") and name.endswith(".woff2"):
            target = STATIC_DIR / "fonts" / Path(name).name
        else:
            target = STATIC_DIR / Path(name).name
        if not target.is_file():
            self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
            return
        content_type = {
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".json": "application/manifest+json; charset=utf-8",
            ".jpg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
            ".svg": "image/svg+xml",
            ".glb": "model/gltf-binary",
            ".usdz": "model/vnd.usdz+zip",
            ".txt": "text/plain; charset=utf-8",
            ".wasm": "application/wasm",
            ".woff2": "font/woff2",
        }.get(target.suffix, "application/octet-stream")
        stat = target.stat()
        cache_key = str(target)
        with self._static_lock:
            cached = self._static_cache.get(cache_key)
            if cached and cached[0] == stat.st_mtime_ns \
                    and cached[1] == stat.st_size:
                _, _, etag, data = cached
            else:
                data = target.read_bytes()
                etag = '"' + hashlib.sha256(data).hexdigest()[:32] + '"'
                # Обмеження кешу: статика невелика, але моделі .glb
                # не тримаємо всі в пам'яті процесу.
                if len(data) <= 2 * 1024 * 1024:
                    # Як у gzip-кеші: витіснення найстарішого замість
                    # повного clear(), щоб не перечитувати й не
                    # перехешовувати всю статику одним запитом.
                    while len(self._static_cache) >= 64:
                        self._static_cache.pop(
                            next(iter(self._static_cache)))
                    self._static_cache[cache_key] = (
                        stat.st_mtime_ns, stat.st_size, etag, data)
        # Версіонований URL (?v=mtime+розмір) ніколи не змінює вміст:
        # immutable на рік. Моделі .glb без версії — доба + SWR, щоб
        # повторні візити не качали мегабайти, а оновлення підхоплювалось.
        if self.query.get("v", [""])[0] == static_version():
            cache_control = "public, max-age=31536000, immutable"
        elif target.suffix == ".glb":
            cache_control = ("public, max-age=86400, "
                             "stale-while-revalidate=604800")
        else:
            cache_control = ("public, max-age=3600, "
                             "stale-while-revalidate=86400")
        varies = self._gzip_eligible(content_type, len(data))
        zipped_tag = etag[:-1] + '-gz"'
        selected = zipped_tag if varies and self._accepts_gzip() else etag
        validator = self.headers.get("If-None-Match")
        # Older static clients revalidate either encoding interchangeably.
        # WASM has separate representations from the first compressed release.
        if validator == selected or (varies and target.suffix != ".wasm"
                                     and validator in (etag, zipped_tag)):
            self.send_response(HTTPStatus.NOT_MODIFIED)
            self.send_header("ETag", selected)
            if varies:
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Cache-Control", cache_control)
            self._security_headers()
            self.end_headers()
            return
        self._send_bytes(data, content_type,
                         extra_headers=[("Cache-Control", cache_control),
                                        ("ETag", etag)],
                         gzip_key=etag)

    def serve_media(self, name: str) -> None:
        # Лише наші згенеровані імена: жодних шляхів від клієнта.
        hls = re.fullmatch(
            r"([a-f0-9]{32})-hls/(index\.m3u8|master\.m3u8|"
            r"\d{2,4}p\.m3u8|seg\d{3}\.ts|"
            r"seg\d{2,4}-\d{3}\.ts)", name)
        derived = re.fullmatch(
            r"[a-f0-9]{32}(-(270|480|720)p\.mp4|-av1\.webm|"
            r"\.poster\.jpg)", name)
        if not (MEDIA_NAME_RE.fullmatch(name) or hls or derived):
            return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        # Голосові DM ніколи не віддаються через /media: лише авторизований
        # serve_voice учасникам розмови (beta-sec P1-1).
        if Path(name).suffix in (".ogg", ".wav", ".m4a", ".mp3"):
            return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        # Видимість батьківського об'єкта: held/close/приватний автор/
        # прострочена історія не віддаються чужим за прямим посиланням.
        stem = name[:32]
        with connect(self.db_path) as conn:
            # Голосове DM (включно webm/m4a) — лише через serve_voice.
            if conn.execute(
                    "SELECT 1 FROM messages WHERE voice_name = ? LIMIT 1",
                    (name,)).fetchone() is not None:
                return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
            viewer = self.current_user(conn)
            post = conn.execute(
                "SELECT p.author_id, p.audience, p.held, p.status,"
                " p.group_id, u.is_private, u.age_band FROM posts p"
                " JOIN users u ON u.id = p.author_id"
                " WHERE substr(p.image_name, 1, 32) = ? LIMIT 1",
                (stem,)).fetchone()
            story = None
            if post is None:
                story = conn.execute(
                    "SELECT s.user_id AS author_id, s.audience,"
                    " s.expires_at, u.is_private, u.age_band"
                    " FROM stories s JOIN users u ON u.id = s.user_id"
                    " WHERE substr(s.image_name, 1, 32) = ? LIMIT 1",
                    (stem,)).fetchone()
            owner = post or story
            media_sensitive = bool(owner is not None and (
                owner["age_band"] != "18+" or owner["is_private"]
                or owner["audience"] == "close"))
            if owner is None:
                # Orphan-файл без батьківського допису/історії
                # (видалений контент, голосове, фото продукту):
                # fail-closed, пряме посилання нічого не віддає.
                return self._error("Файл не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if owner is not None:
                vid = viewer["id"] if viewer is not None else None
                is_owner = vid == owner["author_id"]
                is_admin = bool(viewer is not None and viewer["is_admin"])
                if not (is_owner or is_admin):
                    denied = False
                    if post is not None and (post["held"]
                                             or post["status"] != "published"):
                        denied = True
                    if story is not None and story["expires_at"] <= now_iso():
                        denied = True
                    if owner["audience"] == "close":
                        denied = denied or vid is None or conn.execute(
                            "SELECT 1 FROM close_friends"
                            " WHERE owner_id = ? AND friend_id = ?",
                            (owner["author_id"], vid)).fetchone() is None
                    if owner["is_private"]:
                        denied = denied or vid is None or conn.execute(
                            "SELECT 1 FROM follows WHERE follower_id = ?"
                            " AND following_id = ?",
                            (vid, owner["author_id"])).fetchone() is None
                    # Медіа приватної/платної групи — лише учасникам.
                    if post is not None and post["group_id"] is not None:
                        denied = denied or vid is None or conn.execute(
                            "SELECT 1 FROM groups g WHERE g.id = ?"
                            " AND (g.privacy = 'public' OR EXISTS("
                            " SELECT 1 FROM group_members gm"
                            " WHERE gm.group_id = g.id"
                            " AND gm.user_id = ?))",
                            (post["group_id"], vid)).fetchone() is None
                    # Блок — межа доступу і для медіа.
                    if vid is not None and conn.execute(
                            "SELECT 1 FROM blocks WHERE"
                            " (blocker_id = ? AND blocked_id = ?)"
                            " OR (blocker_id = ? AND blocked_id = ?)",
                            (vid, owner["author_id"],
                             owner["author_id"], vid)).fetchone():
                        denied = True
                    # Медіа неповнолітніх — не гостям і не дорослим чужим.
                    if owner["age_band"] != "18+" and (
                            viewer is None or viewer["age_band"] == "18+"):
                        denied = True
                    if denied:
                        return self._error("Файл не знайдено.",
                                           HTTPStatus.NOT_FOUND)
        target = Path(self.upload_dir) / name
        stored = None
        if not target.is_file():
            if post is not None:
                stored = media_bucket.lookup(target)
            if stored is None:
                return self._error("Файл не знайдено.", HTTPStatus.NOT_FOUND)
        content_type = {".png": "image/png", ".jpg": "image/jpeg",
                        ".gif": "image/gif", ".webp": "image/webp",
                        ".mp4": "video/mp4", ".webm": "video/webm",
                        ".ogg": "audio/ogg", ".wav": "audio/wav",
                        ".m4a": "audio/mp4",
                        ".mp3": "audio/mpeg", ".m3u8": "application/vnd.apple.mpegurl",
                        ".ts": "video/mp2t"}.get(
                            target.suffix, "application/octet-stream")
        # Не читаємо весь файл у пам'ять заради Range: велике відео
        # віддаємо лише потрібним зрізом через seek.
        # private, не public: серед медіа є голосові DM, історії й
        # дописи близьких друзів — спільні проксі не мають їх зберігати.
        # Браузер власника кешує так само довго (immutable).
        media_cache = ("private, no-store" if media_sensitive else
                       "private, max-age=31536000, immutable")
        if stored is not None:
            return self._serve_range(stored, content_type, "private, no-store")
        return self._serve_range(target, content_type, media_cache)



    def serve_captions(self, post_id: int) -> None:
        lang = (self.query.get("lang") or [""])[0]
        column = "captions_en" if lang == "en" else "captions"
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is not None:
                if self._post_visible(conn, viewer["id"], post_id) is None:
                    return self._error("Субтитри не знайдено.",
                                       HTTPStatus.NOT_FOUND)
            row = conn.execute(
                f"SELECT p.{column} AS text FROM posts p"
                " JOIN users u ON u.id = p.author_id WHERE p.id = ?"
                + ("" if viewer is not None else
                   " AND p.status = 'published' AND p.held = 0"
                   " AND p.audience = 'public' AND u.is_private = 0"
                   " AND u.age_band = '18+' AND p.group_id IS NULL"),
                (post_id,)).fetchone()
        if row is None or not row["text"]:
            return self._error("Субтитри не знайдено.", HTTPStatus.NOT_FOUND)
        vtt = captions_to_vtt(row["text"])
        self._send_bytes(vtt.encode(), "text/vtt; charset=utf-8")











    def health(self) -> None:
        """Healthcheck для оркестратора: процес живий і база відповідає."""
        try:
            with connect(self.db_path) as conn:
                conn.execute("SELECT 1").fetchone()
            db_ok = True
        except sqlite3.Error:
            db_ok = False
        self._send_json(
            {"ok": db_ok, "app": APP_NAME, "db": "ok" if db_ok else "error",
             "commit": BUILD_INFO["commit_short"]},
            HTTPStatus.OK if db_ok else HTTPStatus.SERVICE_UNAVAILABLE)

    def version(self) -> None:
        """Яка збірка зараз працює: SHA коміту, гілка, деплой."""
        self._send_json({"app": APP_NAME, **BUILD_INFO})



    def ready(self) -> None:
        """Readiness для балансувальника: БД читається й пишеться,
        каталог медіа доступний. На відміну від /health (liveness),
        невдача тут знімає вузол із ротації, а не перезапускає його."""
        checks = {}
        try:
            with connect(self.db_path) as conn:
                conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("ROLLBACK")
            checks["db"] = "ok"
        except sqlite3.Error:
            checks["db"] = "error"
        checks["uploads"] = ("ok" if Path(self.upload_dir).is_dir()
                             and os.access(self.upload_dir, os.W_OK)
                             else "error")
        free_mb = self._disk_free_mb()
        min_free = _env_int("DISK_MIN_FREE_MB", 256)
        checks["disk"] = ("ok" if free_mb is not None
                          and free_mb >= min_free else "low")
        ok = checks["db"] == "ok" and checks["uploads"] == "ok"
        self._send_json({"ok": ok, "app": APP_NAME, "checks": checks,
                         "disk_free_mb": free_mb,
                         "providers": providers.provider_status(self.upload_dir)},
                        HTTPStatus.OK if ok
                        else HTTPStatus.SERVICE_UNAVAILABLE)



