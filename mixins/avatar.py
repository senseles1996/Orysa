"""Avatar, wardrobe, model studio methods."""

class AvatarMixin:
    """3D avatar, wardrobe, personal avatar, model studio."""





    def page_avatar(self) -> None:
        # The public models share the studio route. Personal editing still requires login.
        if self.query.get("studio", [""])[0] == "1":
            return self.page_runway()
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            owned = owned_items(conn, viewer["id"])
        config = avatar_config_of(viewer)
        # Preview a purchased look without modifying the saved avatar.
        selection = self.query.get("runway", [""])[0]
        if selection in {str(i+1) for i in range(len(runway.SETS))}:
            index = int(selection)-1
            if owned.issuperset(runway.SETS[index]):
                config.update(runway.outfit(index))
        self._render_wardrobe(viewer, owned, config)

    def page_model(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            settings, revision = (model_studio.load(conn, viewer["id"]) if viewer
                                  else (model_studio.DEFAULT.copy(), 0))
            wardrobe = []
            if viewer and viewer["age_band"] == "18+" and not viewer["is_ai"]:
                wardrobe = [[field, value, "", True] for field, value in sorted(owned_items(conn, viewer["id"]))
                            if field in runway.SLOTS]
            if viewer and not revision:
                current_avatar = avatar_config_of(viewer)
                if current_avatar != DEFAULT_AVATAR:
                    settings = model_studio.initial(current_avatar)
        uk = self._language(viewer) == "uk"
        title = "3D-студія" if uk else "3D Studio"
        back = "/profile/" + quote(viewer["username"]) if viewer else "/"
        scan = viewer["id"] if viewer and viewer["age_band"]=="18+" and not viewer["is_ai"] else ""
        content = f"""
        <section id="portrait-editor" data-scan="{scan}" data-settings="{esc(json.dumps(settings))}"
                 data-wardrobe="{esc(json.dumps(wardrobe))}" data-revision="{revision}" data-back="{esc(back)}">
          <h1>{title}</h1>
          <noscript>Для перегляду 3D увімкніть JavaScript. <a href="/me?tab=wardrobe">{"Гардероб" if uk else "Wardrobe"}</a></noscript>
        </section>"""
        self._send_html(self._page(title, content, viewer, "portrait-page"),
                        extra_headers=[("Cache-Control", "private, no-store")])

    def api_avatar(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)).fetchone()
            if row is not None and not self._profile_full_visible(
                    conn, viewer, row):
                row = None
        if row is None:
            return self._error("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
        self._send_json({"ok": True, "username": row["username"],
                         "avatar": avatar_config_of(row)})

    def api_personal_avatar(self, action: str) -> None:
        """Owner-only 3D sync. A bearer token or partner key cannot read these files."""
        write = action in ("save", "view", "clear")

        def reject(status, reason):
            # Never interpret an unread upload as another request on this socket.
            self.close_connection = True
            self._send_json({"error": reason}, status, [("Connection", "close")])

        if self.headers.get("Authorization") or not self._session_cookie_value():
            return reject(401, "session")
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if not user or not user["csrf_token"]:
                return reject(401, "session")
            uid = user["id"]
            if (user["age_band"] != "18+" or user["is_ai"] or self._is_restricted(user)
                    or self.headers.get("X-Avatar-Owner") != str(uid)
                    or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"):
                return reject(403, "owner")
            if write:
                supplied = self.headers.get("X-CSRF-Token", "")
                if not supplied.isascii() or not hmac.compare_digest(supplied, user["csrf_token"]):
                    return reject(403, "csrf")
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) > 1:
                return reject(400, "length")
            try:
                length = self._content_length(personal_avatar.MAX_BYTES)
            except _BadRequest:
                return reject(400, "length")
            except _TooLarge:
                return reject(413, "size")
            if (action == "save") != bool(length):
                return reject(400, "length")
            bucket = "portrait_" + action
            if not self.rate_limiter.allow(f"{bucket}:{uid}", *self.rate_limits[bucket])[0]:
                return reject(429, "rate")
            expected = self.headers.get("X-Avatar-Revision", "")
            if action == "info":
                return self._send_json(personal_avatar.metadata(conn, uid))
            if action == "file":
                row = conn.execute(
                    "SELECT model FROM personal_avatar_files JOIN personal_avatars USING(user_id)"
                    " WHERE user_id = ? AND revision = ?", (uid, expected)).fetchone()
                if not row:
                    return reject(409, "stale")
                # Bypass the static GLB gzip cache, even on a shared worker.
                return self._send_bytes(row[0], "model/gltf-binary", extra_headers=[
                    ("Cache-Control", "private, no-store"), ("Content-Encoding", "identity"),
                    ("Content-Disposition", 'attachment; filename="avatar.glb"')])
            if not expected:
                return reject(409, "stale")
            raw = config = None
            try:
                if action != "clear":
                    config = personal_avatar.settings(
                        self.headers.get("X-Avatar-Config", ""), owned_items(conn, uid))
                if action == "save":
                    if self.headers.get_content_type() != "model/gltf-binary":
                        return reject(415, "type")
                    if self._media_guard(conn, user, length):
                        return reject(507, "quota")
                    raw = self._read_exactly(length)
                    personal_avatar.validate_file(raw, config["active"]["id"])
            except (_BadRequest, ValueError, TypeError, KeyError, AttributeError, RecursionError):
                return reject(400, "invalid")

            # Do not take the writer lock while a phone is uploading. Re-check
            # session revocation and revision under the lock before committing.
            with immediate(conn):
                valid = conn.execute(
                    "SELECT 1 FROM sessions WHERE token_hash=? AND user_id=? AND expires_at>?",
                    (_token_hash(self._session_cookie_value()), uid, now_iso())).fetchone()
                result = personal_avatar.save(conn, uid, expected, config, raw) if valid else None
            if not valid:
                return reject(401, "session")
            if result is None:
                return reject(409, "stale")
            self._send_json(result)

    def action_model_save(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            revision, settings = data.get("revision"), data.get("settings")
            if (type(revision) is not int or revision < 0 or not model_studio.is_model(settings)):
                return self._error("Перевірте параметри моделі.", HTTPStatus.BAD_REQUEST)
            if ("features" in settings or "emotes" in settings) and (user["age_band"]!="18+" or user["is_ai"]):
                return self._error("Створення образу зі сканування доступне з 18 років.", HTTPStatus.FORBIDDEN)
            with immediate(conn):
                saved = model_studio.save(conn, user["id"], revision, settings)
            if not saved:
                return self._error("Модель змінилася в іншій вкладці. Оновіть сторінку.",
                                   HTTPStatus.CONFLICT)
            self._send_json({"ok": True, "revision": revision + 1})
        finally:
            conn.close()

    def action_save_avatar(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        raw_config = data.get("avatar", data)
        if isinstance(raw_config, str):
            try:
                raw_config = json.loads(raw_config)
            except ValueError:
                raw_config = None
        config = validate_avatar_config(raw_config)
        if config is not None and isinstance(raw_config, dict):
            # Гардероб не чіпає форму обличчя/статуру з фото, якщо їх
            # не надіслали.
            current = avatar_config_of(user)
            for field in SHAPE_PARAMS:
                if field not in raw_config:
                    config[field] = current[field]
        if config is None:
            conn.close()
            return self._error("Недозволені значення аватара.", HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                owned = owned_items(conn, user["id"])
                locked = [(f, config[f]) for f in ITEM_FIELDS
                          if (f, config[f]) not in owned]
                if locked:
                    names = ", ".join(
                        dict(AVATAR_OPTIONS[f])[v] for f, v in locked)
                    return self._error(
                        f"Цих речей ще немає у вашій колекції: {names}. "
                        "Знайдіть їх у магазині або отримайте за активність.",
                        HTTPStatus.FORBIDDEN)
                if "previous" in data:
                    fresh = conn.execute("SELECT avatar_config FROM users WHERE id = ?", (user["id"],)).fetchone()
                    if data["previous"] != avatar_config_of(fresh):
                        return self._error("Оновіть сторінку.", HTTPStatus.CONFLICT)
                conn.execute("UPDATE users SET avatar_config = ? WHERE id = ?",
                             (json.dumps(config), user["id"]))
                if "previous" in data:
                    for number, (key, *_) in enumerate(model_studio.COATS):
                        if config["top"] == key:
                            conn.execute("INSERT INTO world_choices(user_id,item,value) VALUES (?,'coat',?) "
                                         "ON CONFLICT(user_id,item) DO UPDATE SET value=excluded.value",
                                         (user["id"], number))
                            break
        finally:
            conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "avatar": config})
        else:
            self._redirect("/me?tab=wardrobe")

    # -- JSON API (читання) ---------------------------------------------------
