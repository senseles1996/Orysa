"""Miscellaneous actions not yet categorized."""

class MiscMixin:
    """Catch-all for actions being migrated."""

    def action_starter_pack(self, key: str) -> None:
        """Starter pack (ідея Bluesky MIT, власна реалізація):
        підписка на добірку людей в один тап, лише видимі глядачу,
        без блоків і неповнолітніх для дорослих."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        order = {
            "creators": "(SELECT COUNT(*) FROM posts p"
                        " WHERE p.author_id = u.id) DESC",
            "video": "(SELECT COUNT(*) FROM posts p"
                     " WHERE p.author_id = u.id AND p.media_kind = 'video')"
                     " DESC",
            "communities": "(SELECT COUNT(*) FROM groups g"
                           " WHERE g.owner_id = u.id) DESC",
        }[key]
        vis_sql, vis_params = self._people_visibility(user)
        rows = conn.execute(
            f"""SELECT u.id FROM users u
                WHERE u.id <> ? AND {vis_sql}
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = u.id)
                      OR (b.blocker_id = u.id AND b.blocked_id = ?))
                  AND NOT EXISTS(SELECT 1 FROM follows f WHERE
                      f.follower_id = ? AND f.following_id = u.id)
                ORDER BY {order}, u.id DESC LIMIT 10""",
            (user["id"], *vis_params, user["id"], user["id"],
             user["id"])).fetchall()
        with conn:
            conn.executemany(
                "INSERT OR IGNORE INTO follows"
                " (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                [(user["id"], r["id"], now_iso()) for r in rows])
            for r in rows:
                self._notify(conn, r["id"], user["id"], "follow")
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "followed": len(rows)})
        else:
            self._back("/people")

    @staticmethod
    def action_confirm_age(self) -> None:
        """Перехід 13-15→16-17→18+: смуга лише вгору, DOB не зберігається."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not verify_password(str(data.get("password") or ""),
                               user["password_hash"]):
            conn.close()
            return self._error("Невірний пароль.", HTTPStatus.FORBIDDEN)
        try:
            dob = datetime.strptime(
                str(data.get("date_of_birth") or "").strip(),
                "%Y-%m-%d").date()
        except ValueError:
            conn.close()
            return self._error("Невірна дата народження.",
                               HTTPStatus.BAD_REQUEST)
        today = datetime.now(timezone.utc).date()
        age = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day))
        band = "18+" if age >= 18 else "16-17" if age >= 16 else "13-15"
        order = {"13-15": 0, "16-17": 1, "18+": 2}
        if age < 13 or order[band] <= order[user["age_band"]]:
            conn.close()
            return self._error(
                "Вікова смуга не змінюється за цією датою.",
                HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute("UPDATE users SET age_band = ? WHERE id = ?",
                         (band, user["id"]))
            # sec-fresh4 P0-1: перехід смуги розриває звʼязки, що стали
            # несумісними (дорослий↔неповнолітній, 13-15↔16-17): підписки,
            # близькі друзі, запити, групові чати й спільноти не переживають
            # зміну смуги — інакше самодекларація «відмивала» вік.
            if band == "18+":
                other = "u.age_band != '18+'"
            else:  # 13-15 -> 16-17
                other = "u.age_band = '13-15'"
            uid = user["id"]
            conn.execute(
                "DELETE FROM follows WHERE (follower_id = ? AND following_id"
                " IN (SELECT id FROM users u WHERE " + other + ")) OR"
                " (following_id = ? AND follower_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            conn.execute(
                "DELETE FROM close_friends WHERE (owner_id = ? AND friend_id"
                " IN (SELECT id FROM users u WHERE " + other + ")) OR"
                " (friend_id = ? AND owner_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            conn.execute(
                "DELETE FROM follow_requests WHERE (requester_id = ? AND"
                " target_id IN (SELECT id FROM users u WHERE " + other + "))"
                " OR (target_id = ? AND requester_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            incompatible = conn.execute(
                "SELECT DISTINCT me.chat_id FROM chat_group_members me"
                " JOIN chat_group_members m ON m.chat_id=me.chat_id"
                " JOIN users u ON u.id=m.user_id WHERE me.user_id=? AND m.user_id!=?"
                " AND " + other, (uid, uid)).fetchall()
            for chat in incompatible:
                chat_spaces.leave(conn, chat["chat_id"], uid)
            conn.execute(
                "DELETE FROM group_members WHERE (user_id = ? AND group_id IN"
                " (SELECT g.id FROM groups g JOIN users u"
                " ON u.id = g.owner_id WHERE " + other + ")) OR (group_id IN"
                " (SELECT id FROM groups WHERE owner_id = ?) AND user_id IN"
                " (SELECT id FROM users u WHERE " + other + "))", (uid, uid))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'age_band_up', ?, ?)",
                (user["id"], f"{user['age_band']}->{band}", now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "age_band": band})
        else:
            self._redirect("/settings?age=1")

    def action_student_badge(self) -> None:
        """Бейдж студента (№68): зберігаємо лише домен пошти, не адресу."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if data.get("remove"):
            with conn:
                conn.execute(
                    "UPDATE users SET student_domain = '' WHERE id = ?",
                    (user["id"],))
            conn.close()
            return self._redirect("/settings?student=removed") \
                if not self._wants_json() else self._send_json(
                    {"ok": True, "student_domain": ""})
        email = normalize_email(data.get("student_email"))
        domain = email.rsplit("@", 1)[-1] if "@" in email else ""
        academic = (domain.endswith((".edu", ".ac.uk", ".edu.ua"))
                    or ".edu." in domain or domain.endswith(".ac"))
        if not is_valid_email(email) or not academic:
            conn.close()
            return self._error(
                "Потрібна університетська пошта (домен .edu / .ac).",
                HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "UPDATE users SET student_domain = ? WHERE id = ?",
                (domain[:80], user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "student_domain": domain})
        else:
            self._redirect("/settings?student=1")




    def action_buy_event_ticket(self, event_id: int) -> None:
        """Квиток на подію міста (№69): 90% організатору, 10% платформі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        event = conn.execute(
            "SELECT * FROM city_events WHERE id = ? AND status = 'open'"
            " AND starts_at > ?", (event_id, now_iso())).fetchone()
        if event is None or not event["price_coins"]:
            conn.close()
            return self._error("Платну подію не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if event["organizer_id"] == user["id"]:
            conn.close()
            return self._error("Організатор не купує квиток на власну подію.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], event["organizer_id"]):
            conn.close()
            return self._error("Подія недоступна.", HTTPStatus.FORBIDDEN)
        price = event["price_coins"]
        try:
            with immediate(conn):
                conn.execute(
                    "INSERT INTO event_tickets (event_id, user_id,"
                    " price_coins, created_at) VALUES (?, ?, ?, ?)",
                    (event_id, user["id"], price, now_iso()))
                organizer_share, platform_share = pay_split(
                    conn, user["id"], event["organizer_id"], price,
                    "event_ticket", event_id,
                    pricing.COMMISSIONS["event_ticket_percent"])
                conn.execute(
                    "INSERT OR IGNORE INTO city_event_rsvps"
                    " (event_id, user_id, created_at) VALUES (?, ?, ?)",
                    (event_id, user["id"], now_iso()))
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error("Не вистачає монет або квиток уже куплено.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "price": price,
                             "organizer_share": organizer_share,
                             "platform_share": platform_share})
        else:
            self._redirect(f"/city?city={quote(event['city'])}")



    def action_personalization(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        enabled = str(data.get("enabled", ""))
        if user["age_band"] != "18+" or enabled not in ("0", "1"):
            conn.close()
            return self._error("Недоступне налаштування.", HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO user_prefs (user_id, personalization) VALUES (?, ?)"
                " ON CONFLICT(user_id) DO UPDATE SET personalization = excluded.personalization",
                (user["id"], int(enabled)))
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "enabled": enabled == "1"})
        self._redirect("/settings#interests")

    def action_reset_interests(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            conn.execute("DELETE FROM user_interests WHERE user_id = ?", (user["id"],))
            conn.execute("DELETE FROM post_completions WHERE user_id = ?", (user["id"],))
            conn.execute("DELETE FROM post_impressions WHERE user_id = ?", (user["id"],))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/settings#interests")



    def action_finish_welcome(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        with conn:
            conn.execute(
                "INSERT INTO user_prefs (user_id, onboarded) VALUES (?, 1)"
                " ON CONFLICT(user_id) DO UPDATE SET onboarded = 1",
                (user["id"],))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "onboarded": True})
        else:
            self._redirect("/me?tab=world" if data.get("destination") == "world" else "/")

    def action_show_less(self, post_id: int) -> None:
        """Old forms suppress an author. The new picker can target one post."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        uid = user["id"]
        scope, hidden = data.get("scope", "author"), data.get("hidden", True)
        try:
            if scope not in ("post", "author") or type(hidden) is not bool:
                return self._error("Перевірте дію.", HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                post = self._post_visible(conn, uid, post_id) if 0 < post_id < 2**63 else None
                if not post:
                    return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
                if post["author_id"] != uid:
                    if scope == "post":
                        conn.execute("INSERT OR IGNORE INTO feed_hidden_posts (user_id,post_id) VALUES (?,?)"
                                     if hidden else "DELETE FROM feed_hidden_posts WHERE user_id=? AND post_id=?",
                                     (uid, post_id))
                    elif hidden:
                        conn.execute("INSERT OR IGNORE INTO feed_less (user_id,author_id,created_at) VALUES (?,?,?)",
                                     (uid, post["author_id"], now_iso()))
                    else:
                        conn.execute("DELETE FROM feed_less WHERE user_id=? AND author_id=?", (uid, post["author_id"]))
        finally:
            conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._back("/")

    @staticmethod


    def action_open_crate(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._idem_seen(conn, user["id"], data):
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect("/missions")
        crate = conn.execute(
            "SELECT * FROM crates WHERE user_id = ? AND opened_at IS NULL"
            " ORDER BY id ASC LIMIT 1", (user["id"],)).fetchone()
        if crate is None:
            conn.close()
            return self._error("У вас немає невідкритих ящиків.",
                               HTTPStatus.BAD_REQUEST)
        owned = owned_items(conn, user["id"])
        pool: dict[str, list[tuple[str, str]]] = {}
        for field in ITEM_FIELDS:
            for value, rarity in ITEM_RARITY[field].items():
                if (field, value) not in owned:
                    pool.setdefault(rarity, []).append((field, value))
        if not pool:
            conn.close()
            return self._error(
                "Колекцію зібрано повністю — ящик лишиться на майбутні речі.",
                HTTPStatus.BAD_REQUEST)
        # Чесний розіграш: ваги рідкості нормалізуються за наявним пулом,
        # річ усередині рідкості — рівномірно.
        rng = secrets.SystemRandom()
        rarities = [r for r in ("rare", "epic", "legendary") if pool.get(r)]
        weights = [CRATE_ODDS[r] for r in rarities]
        rarity = rng.choices(rarities, weights=weights, k=1)[0]
        field, value = rng.choice(pool[rarity])
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data)
                cursor = conn.execute(
                    "UPDATE crates SET opened_at = ?, reward_field = ?,"
                    " reward_value = ?, reward_rarity = ?"
                    " WHERE id = ? AND opened_at IS NULL",
                    (now_iso(), field, value, rarity, crate["id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                grant_items(conn, user["id"], [(field, value)], "crate")
        except _IdemReplay:
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect("/missions")
        except _RaceLost:
            conn.close()
            return self._error("Цей ящик уже відкрито.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        label = dict(AVATAR_OPTIONS[field])[value]
        if self._wants_json():
            self._send_json({"ok": True, "reward": {
                "field": field, "value": value, "label": label,
                "rarity": rarity, "rarity_label": RARITY_LABELS[rarity]}})
        else:
            self._redirect("/missions")


    def action_photo3d(self) -> None:
        """Зберігає лише підтверджені параметри образу.

        Фото сюди не приймається взагалі: аналіз — на пристрої.
        """
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith(
                "multipart/form-data"):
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
        if files:
            conn.close()
            return self._error(
                "Фото не надсилається на сервер: аналіз відбувається "
                "лише на вашому пристрої.", HTTPStatus.BAD_REQUEST)
        if user["age_band"] != "18+" or user["is_ai"]:
            conn.close()
            return self._error(
                "Створення образу з фото доступне лише повнолітнім.",
                HTTPStatus.FORBIDDEN)
        config = avatar_config_of(user)
        if str(data.get("reset") or "") == "1":
            for field in SHAPE_PARAMS:
                config[field] = 1.0
            with conn:
                conn.execute(
                    "UPDATE users SET avatar_config = ? WHERE id = ?",
                    (json.dumps(config), user["id"]))
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "avatar": config})
            return self._redirect("/photo3d")
        if str(data.get("consent") or "") != "1" or \
                str(data.get("own_photo") or "") != "1":
            conn.close()
            return self._error(
                "Потрібна явна згода й підтвердження, що фото ваше.",
                HTTPStatus.BAD_REQUEST)
        for field in ("skin_tone", "hair_color"):
            value = str(data.get(field) or "")
            if value not in {v for v, _ in AVATAR_OPTIONS[field]}:
                conn.close()
                return self._error("Недозволене значення образу.",
                                   HTTPStatus.BAD_REQUEST)
            config[field] = value
        hair_style = str(data.get("hair_style") or config["hair_style"])
        if hair_style not in {v for v, _ in AVATAR_OPTIONS["hair_style"]}:
            conn.close()
            return self._error("Недозволена зачіска.",
                               HTTPStatus.BAD_REQUEST)
        owned = owned_items(conn, user["id"])
        style_applied = ("hair_style", hair_style) in owned
        if style_applied:
            config["hair_style"] = hair_style
        for field in FACE_PARAMS:
            config[field] = clamp_face_param(data.get(field))
        for field in BODY_PARAMS:
            if field in data:
                config[field] = clamp_build_param(data.get(field))
        source = str(data.get("source") or "manual")
        if source not in ("mediapipe-on-device", "local-estimator-v2",
                          "manual"):
            source = "manual"
        with conn:
            conn.execute("UPDATE users SET avatar_config = ? WHERE id = ?",
                         (json.dumps(config), user["id"]))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'photo3d_consent', ?, ?)",
                (user["id"],
                 json.dumps({"source": source, "photo_stored": False,
                             "photo_sent_to_server": False}),
                 now_iso()))
        conn.close()
        result = {"ok": True, "avatar": config,
                  "hair_style_applied": style_applied,
                  "photo_stored": False, "photo_sent_to_server": False}
        if self._wants_json():
            return self._send_json(result)
        note = ("" if style_applied else
                "<p class='muted'>Обрана зачіска ще не відкрита у вашій "
                "колекції — решту образу застосовано.</p>")
        content = f"""
        <section class="card">
          <h1>{self._p('Образ оновлено')} {icon('sparkles')}</h1>
          <p>Форму обличчя, тон шкіри й волосся застосовано до вашого
          3D-аватара. Фото не залишало ваш пристрій.</p>
          {note}
          <p><a class="btn btn-primary" href="/me?tab=wardrobe">{self._p('Побачити аватар')}</a></p>
        </section>"""
        self._send_html(self._page("Образ із фото", content, user))

    def action_studio_edit(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        post = conn.execute(
            "SELECT id FROM posts WHERE id = ? AND author_id = ?",
            (post_id, user["id"])).fetchone()
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        def seconds(name):
            try:
                return max(0.0, min(3600.0, float(data.get(name) or 0)))
            except ValueError:
                return 0.0
        start, end = seconds("trim_start"), seconds("trim_end")
        if end and end <= start:
            conn.close()
            return self._error("Кінець має бути після початку.",
                               HTTPStatus.BAD_REQUEST)
        try:
            speed = float(data.get("speed") or 1)
        except ValueError:
            speed = 1.0
        graph = {"version": 2, "trim_start": start, "trim_end": end,
                 "cover_at": seconds("cover_at"),
                 "speed": speed if speed in self.EDIT_SPEEDS else 1.0,
                 "filter": (data.get("filter") if data.get("filter")
                            in self.EDIT_FILTERS else "none"),
                 "avatar_overlay": str(data.get("avatar_overlay") or "") == "1",
                 "overlay_pos": (data.get("overlay_pos") if data.get("overlay_pos")
                                 in {"bl", "br", "tl", "tr"} else "br"),
                 "text_overlay": str(data.get("text_overlay") or "")[:80],
                 "captions": str(data.get("captions") or "")[:4000],
                 "captions_en": str(data.get("captions_en") or "")[:4000],
                 "ai_label": str(data.get("ai_label") or "") == "1"}
        template_name = str(data.get("template_name") or "").strip()[:80]
        with conn:
            conn.execute(
                "UPDATE posts SET edit_graph = ?, captions = ?,"
                " captions_en = ? WHERE id = ?",
                (json.dumps(graph), graph["captions"],
                 graph["captions_en"], post_id))
            if template_name:
                conn.execute(
                    "INSERT INTO edit_templates"
                    " (user_id, name, graph, created_at)"
                    " VALUES (?, ?, ?, ?)",
                    (user["id"], template_name, json.dumps(graph),
                     now_iso()))
        conn.close()
        self._back("/studio")

    def action_studio_template_apply(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        post = conn.execute(
            "SELECT id FROM posts WHERE id = ? AND author_id = ?",
            (post_id, user["id"])).fetchone()
        try:
            template_id = int(data.get("template_id") or 0)
        except (TypeError, ValueError):
            template_id = 0
        template = conn.execute(
            "SELECT graph, user_id FROM edit_templates"
            " WHERE id = ? AND (user_id = ? OR is_public = 1)",
            (template_id, user["id"])).fetchone()
        if post is None or template is None:
            conn.close()
            return self._error("Шаблон або допис не знайдено.",
                               HTTPStatus.NOT_FOUND)
        try:
            graph = json.loads(template["graph"] or "{}")
        except ValueError:
            graph = {}
        if template["user_id"] != user["id"]:
            # Чужий шаблон — лише стиль: підписи й текст автора не копіюємо.
            graph = {k: v for k, v in graph.items()
                     if k not in ("captions", "captions_en", "text_overlay")}
        with conn:
            conn.execute(
                "UPDATE posts SET edit_graph = ?, captions = ?,"
                " captions_en = ? WHERE id = ?",
                (json.dumps(graph), str(graph.get("captions") or "")[:4000],
                 str(graph.get("captions_en") or "")[:4000], post_id))
            conn.execute(
                "UPDATE edit_templates SET uses = uses + 1 WHERE id = ?",
                (template_id,))
        conn.close()
        self._back("/studio")

    def action_studio_template_publish(self, template_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        with conn:
            cur = conn.execute(
                "UPDATE edit_templates SET is_public = 1 - is_public"
                " WHERE id = ? AND user_id = ?",
                (template_id, user["id"]))
        conn.close()
        if not cur.rowcount:
            return self._error("Шаблон не знайдено.", HTTPStatus.NOT_FOUND)
        self._back("/studio")


    # -- Студія образів автора (№20 розділ 6) -----------------------------
    # Збережені образи й публічні шаблони: інший може приміряти одним
    # дотиком; речі, яких у нього немає, чесно перелічуються й не
    # застосовуються. Ідентичність (тіло, тон шкіри, форма обличчя)
    # чужий образ ніколи не змінює.

    LOOK_IDENTITY_FIELDS = ("body", "skin_tone", "eye_color")

    @staticmethod
    def action_collab(self, post_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        post = conn.execute(
            "SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        def fail(message, status=HTTPStatus.BAD_REQUEST):
            conn.close()
            return self._error(message, status)
        if action == "invite":
            if post["author_id"] != user["id"] or user["is_ai"]:
                return fail("Допис не знайдено.", HTTPStatus.NOT_FOUND)
            if post["status"] != "published" or post["held"]:
                return fail("Співавтора можна запросити лише до опублікованого допису.")
            username = str(data.get("username") or "").strip().lstrip("@")
            target = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if target is None or target["id"] == user["id"] or target["is_ai"]:
                return fail("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
            if self._block_between(conn, user["id"], target["id"]):
                return fail("Користувача не знайдено.", HTTPStatus.NOT_FOUND)
            mutual = conn.execute(
                "SELECT COUNT(*) FROM follows WHERE"
                " (follower_id = ? AND following_id = ?)"
                " OR (follower_id = ? AND following_id = ?)",
                (user["id"], target["id"],
                 target["id"], user["id"])).fetchone()[0]
            if mutual != 2:
                return fail("Співавтором може бути лише взаємний підписник.")
            if (user["age_band"] == "18+") != (target["age_band"] == "18+"):
                # Дорослий і неповнолітній не стають співавторами:
                # жодних спільних публічних зв'язок через дитину.
                return fail("Співавтором може бути лише взаємний підписник.")
            count = conn.execute(
                "SELECT COUNT(*) FROM post_collaborators WHERE post_id = ?",
                (post_id,)).fetchone()[0]
            if count >= 3:
                return fail("Максимум троє співавторів одного допису.")
            existing = conn.execute(
                "SELECT 1 FROM post_collaborators"
                " WHERE post_id = ? AND user_id = ?",
                (post_id, target["id"])).fetchone()
            if existing:
                return fail("Цю людину вже запрошено або вона вже співавтор.")
            with conn:
                conn.execute(
                    "INSERT INTO post_collaborators"
                    " (post_id, user_id, invited_by, status, created_at)"
                    " VALUES (?, ?, ?, 'invited', ?)",
                    (post_id, target["id"], user["id"], now_iso()))
                self._notify(conn, target["id"], user["id"], "collab",
                             post_id=post_id)
            result = {"ok": True, "status": "invited",
                      "username": target["username"]}
        elif action in ("accept", "decline", "leave"):
            row = conn.execute(
                "SELECT * FROM post_collaborators"
                " WHERE post_id = ? AND user_id = ?",
                (post_id, user["id"])).fetchone()
            if row is None:
                return fail("Запрошення не знайдено.", HTTPStatus.NOT_FOUND)
            if action == "accept" and row["status"] != "invited":
                return fail("Запрошення вже опрацьовано.")
            if action == "leave" and row["status"] != "accepted":
                return fail("Ви не співавтор цього допису.")
            if action == "accept" and self._block_between(
                    conn, user["id"], post["author_id"]):
                return fail("Запрошення не знайдено.", HTTPStatus.NOT_FOUND)
            with conn:
                if action == "accept":
                    conn.execute(
                        "UPDATE post_collaborators SET status = 'accepted',"
                        " responded_at = ? WHERE post_id = ? AND user_id = ?",
                        (now_iso(), post_id, user["id"]))
                    self._notify(conn, post["author_id"], user["id"],
                                 "collab", post_id=post_id)
                else:
                    conn.execute(
                        "DELETE FROM post_collaborators"
                        " WHERE post_id = ? AND user_id = ?",
                        (post_id, user["id"]))
            result = {"ok": True, "status": {
                "accept": "accepted", "decline": "declined",
                "leave": "left"}[action]}
        else:  # remove, лише автор
            if post["author_id"] != user["id"]:
                return fail("Допис не знайдено.", HTTPStatus.NOT_FOUND)
            username = str(data.get("username") or "").strip().lstrip("@")
            with conn:
                cur = conn.execute(
                    "DELETE FROM post_collaborators WHERE post_id = ?"
                    " AND user_id = (SELECT id FROM users"
                    " WHERE username = ? COLLATE NOCASE)",
                    (post_id, username))
            if not cur.rowcount:
                return fail("Співавтора не знайдено.", HTTPStatus.NOT_FOUND)
            result = {"ok": True, "status": "removed"}
        conn.close()
        if self._wants_json():
            return self._send_json(result)
        return self._back(f"/#post-{post_id}")

    def action_look_save(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        name = " ".join(str(data.get("name") or "").split())[:60]
        if not name:
            conn.close()
            return self._error("Дайте образу назву.",
                               HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) FROM saved_looks WHERE user_id = ?",
            (user["id"],)).fetchone()[0]
        if count >= 50:
            conn.close()
            return self._error(
                "Максимум 50 збережених образів: видаліть старий.",
                HTTPStatus.BAD_REQUEST)
        config = avatar_config_of(user)
        with conn:
            cur = conn.execute(
                "INSERT INTO saved_looks"
                " (user_id, name, config, created_at) VALUES (?, ?, ?, ?)",
                (user["id"], name, json.dumps(config), now_iso()))
        look_id = cur.lastrowid
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "id": look_id,
                                    "name": name}, HTTPStatus.CREATED)
        self._redirect("/looks")

    def action_look(self, look_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        look = conn.execute(
            "SELECT l.*, u.is_private, u.age_band FROM saved_looks l"
            " JOIN users u ON u.id = l.user_id WHERE l.id = ?",
            (look_id,)).fetchone()
        own = look is not None and look["user_id"] == user["id"]
        if action in ("publish", "delete"):
            if not own:
                conn.close()
                return self._error("Образ не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            with conn:
                if action == "publish":
                    conn.execute(
                        "UPDATE saved_looks SET is_public = 1 - is_public"
                        " WHERE id = ?", (look_id,))
                else:
                    conn.execute("DELETE FROM saved_looks WHERE id = ?",
                                 (look_id,))
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True})
            return self._back("/looks")
        # apply: свій або публічний дорослого автора, без блокувань.
        blocked = look is not None and conn.execute(
            "SELECT 1 FROM blocks WHERE"
            " (blocker_id = ? AND blocked_id = ?)"
            " OR (blocker_id = ? AND blocked_id = ?)",
            (user["id"], look["user_id"],
             look["user_id"], user["id"])).fetchone()
        if (look is None or blocked or (not own and (
                not look["is_public"] or look["is_private"]
                or look["age_band"] != "18+"))):
            conn.close()
            return self._error("Образ не знайдено.", HTTPStatus.NOT_FOUND)
        look_config = avatar_config_of({"avatar_config": look["config"]})
        if action == "buy":
            return self._buy_look(conn, user, look, look_config, data)
        config = avatar_config_of(user)
        owned = owned_items(conn, user["id"])
        missing = []
        for field, value in look_config.items():
            if field in self.LOOK_IDENTITY_FIELDS or field in SHAPE_PARAMS:
                continue
            if field in ITEM_FIELDS and (field, value) not in owned:
                missing.append(dict(AVATAR_OPTIONS[field]).get(value, value))
                continue
            config[field] = value
        if not own:
            with conn:
                conn.execute("UPDATE saved_looks SET uses = uses + 1 WHERE id = ?", (look_id,))
        conn.close()
        if self._wants_json():
            preview = {"ok": True, "avatar": config, "preview": True,
                       "previous": avatar_config_of(user), "missing_items": missing}
            if user["age_band"] == "18+" and not user["is_ai"]:
                pieces, subtotal, total, quote = self._look_quote(look_config, owned)
                if pieces:
                    preview.update(look_quote=secrets.token_hex(16) + "." + quote,
                                   items=pieces, subtotal=subtotal, total=total)
            return self._send_json(preview)
        uk = self._language(user) == "uk"
        message = "Примірка. Зміни ще не збережено." if uk else "Preview. Changes have not been saved."
        if missing:
            message += (" Відсутні речі: " if uk else " Missing items: ") + ", ".join(i18n.phrase(x, self._language(user)) for x in missing)
        notice = (f'<p role="status">{esc(message)} '
                  f'<a href="/looks">{"Скасувати" if uk else "Cancel"}</a></p>')
        self._render_wardrobe(user, owned, config, notice)

    def action_game_quiz(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        day, (_q, options, correct) = self._quiz_of_day()
        try:
            answer = int(data.get("answer"))
        except (TypeError, ValueError):
            answer = -1
        is_correct = answer == correct
        with conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO quiz_answers"
                " (day, user_id, correct, created_at) VALUES (?, ?, ?, ?)",
                (day, user["id"], 1 if is_correct else 0, now_iso()))
            if cursor.rowcount == 1 and is_correct \
                    and user["age_band"] == "18+" and not user["is_ai"]:
                earn_coins(conn, user["id"], "game", None)
        conn.close()
        self._redirect("/games")

    def action_game_dance(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        day, _theme = self._game_day_theme()
        sequence = self._dance_sequence(day)
        raw = str(data.get("moves") or "")[:64]
        moves = [int(c) for c in raw if c in "0123"][:len(sequence)]
        score = 0
        for expected, got in zip(sequence, moves):
            if expected != got:
                break
            score += 1
        with conn:
            existing = conn.execute(
                "SELECT score FROM dance_scores WHERE day = ?"
                " AND user_id = ?", (day, user["id"])).fetchone()
            if existing is None:
                conn.execute(
                    "INSERT INTO dance_scores (day, user_id, score,"
                    " created_at) VALUES (?, ?, ?, ?)",
                    (day, user["id"], score, now_iso()))
                if score == len(sequence) and user["age_band"] == "18+" \
                        and not user["is_ai"]:
                    earn_coins(conn, user["id"], "game", None)
            elif score > existing["score"]:
                conn.execute(
                    "UPDATE dance_scores SET score = ? WHERE day = ?"
                    " AND user_id = ?", (score, day, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "score": score,
                             "max": len(sequence)})
        else:
            self._redirect("/games")

    def action_game_enter(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        day, theme = self._game_day_theme()
        with conn:
            conn.execute(
                "INSERT INTO game_entries (day, theme, user_id, avatar_config,"
                " created_at) VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(day, user_id) DO UPDATE SET"
                " avatar_config = excluded.avatar_config, theme = excluded.theme",
                (day, theme, user["id"],
                 json.dumps(avatar_config_of(user)), now_iso()))
        conn.close()
        self._back("/games")

    def action_game_vote(self, entry_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        day, _theme = self._game_day_theme()
        vis_sql, vis_params = self._people_visibility(user)
        entry = conn.execute(
            "SELECT e.user_id FROM game_entries e"
            " JOIN users u ON u.id = e.user_id"
            f" WHERE e.id = ? AND e.day = ? AND {vis_sql}"
            " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
            "  (b.blocker_id = ? AND b.blocked_id = e.user_id)"
            "  OR (b.blocker_id = e.user_id AND b.blocked_id = ?))",
            (entry_id, day, *vis_params, user["id"], user["id"])).fetchone()
        if entry is None or entry["user_id"] == user["id"]:
            conn.close()
            return self._error("Голосувати можна лише за чужий образ дня.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO game_votes (day, entry_id, user_id, created_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(day, user_id) DO UPDATE SET"
                " entry_id = excluded.entry_id",
                (day, entry_id, user["id"], now_iso()))
        conn.close()
        self._back("/games")

    def action_together(self, username, kind):
        """One invitation in the private thread, then only small state updates."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        uid, action = user["id"], data.get("action")
        try:
            solo = kind == "board" and action in ("solo", "solo-open", "solo-move", "solo-bot")
            conn.execute("BEGIN" if solo else "BEGIN IMMEDIATE")
            peer = self._together_partner(conn, user, username, kind)
            if not peer:
                return self._error("Спільна дія недоступна.", HTTPStatus.FORBIDDEN)
            pid = peer["id"]
            if not self._chat_allowed(conn, user, "direct", pid):
                return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
            floor = chat_organization.state(conn, uid, pid)[1]
            if (kind == "board" and action in ("invite", "solo")
                    and data.get("game") in chat_solo.SPORTS and not self.server.wakeups.enabled):
                return self._error("Ігри наживо тимчасово недоступні.", HTTPStatus.CONFLICT)
            if solo:
                state = self.server.practice.action(conn, uid, pid, floor, data)
                conn.commit()
                return self._send_json({"ok": True, "board": state, "id": state["id"]})
            if kind in ("four", "board"):
                games = chat_boards if kind == "board" else chat_four
                scope = f"{kind}:{pid}"
                if action == "invite":
                    if not data.get("client_message_id"):
                        raise ValueError
                    identity = (json.dumps([data.get("game"), data.get("options")], sort_keys=True)
                                if kind == "board" else f"four:{data.get('rematch')}")
                    if not self._claim_message(conn, uid, scope, data, identity):
                        return
                state = games.change(conn, uid, pid, floor, data)
                if action == "invite":
                    self._finish_message(conn, uid, scope, data, state["id"])
                if action in ("move", "close"):
                    self._note_change(conn, uid, pid, state["id"])
            else:
                if action == "invite":
                    if "watch_link" in data:
                        lab = getattr(self.server, "watch_link_lab", None)
                        clip = data.get("clip")
                        author = self._public_clip_author(conn, clip, user)
                        if (not lab or data.get("kind") != "clip" or not author or author["id"] != pid
                                or not self._watch_link_peer(conn, user, author)
                                or not lab.valid(pid, int(clip[5:]), data["watch_link"])):
                            return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
                    if data.get("kind") == "clip" or data.get("from_watch"):
                        if (self._is_restricted(user) or self._is_restricted(peer)
                                or not self._mutual_follow(conn, uid, pid)
                                or chat_organization.state(conn, uid, pid)[0]):
                            return self._error("Запрошення недоступне.", HTTPStatus.FORBIDDEN)
                    previous = watch_together.snapshot(conn, uid, pid, floor)
                    if previous and not self._watch_clip(conn, uid, pid, previous):
                        watch_together.close_pair(conn, uid, pid)
                state = watch_together.change(conn, uid, pid, floor, data)
                if state and not (state := self._watch_clip(conn, uid, pid, state)):
                    raise LookupError
            created = bool(state and state.pop("created", False))
            mid = state["id"] if state else None
            if created and kind not in ("four", "board"):
                self._notify(conn, pid, uid, "message", message_id=mid)
            conn.commit()
        except ValueError:
            conn.rollback()
            return self._error("Перевірте запрошення або дію.", HTTPStatus.BAD_REQUEST)
        except LookupError:
            conn.rollback()
            return self._error("Стан змінився. Спробуйте ще раз.", HTTPStatus.CONFLICT)
        finally:
            conn.close()
        if action != "open":
            for target in (uid, pid):
                self.server.wakeups.notify(target, b"m")
        self._send_json({"ok": True, kind: state, "created": created, "id": mid},
                        HTTPStatus.CREATED if created else HTTPStatus.OK)

    def action_duel(self, username):
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        action, uid = data.get("action"), user["id"]
        changed = created = False
        try:
            if action not in ("open", "invite", "shot", "close", "replay"):
                raise pearl_duels.Refusal("Перевірте дію.")
            conn.execute("BEGIN" if action in ("open", "replay") else "BEGIN IMMEDIATE")
            peer = self._dm_partner(conn, user, username)
            if peer is None or user["is_ai"] or peer["is_ai"]:
                raise pearl_duels.Refusal("Матч недоступний.", 403)
            pid, now = peer["id"], int(time.time())
            floor = chat_organization.state(conn, uid, pid)[1]
            if any(type(data.get(key)) is int and 0 < data[key] < 2**63 and
                   (data[key] <= floor or chat_organization.removed(conn, uid, data[key]))
                   for key in ("id", "rematch")):
                raise pearl_duels.Refusal("Матч недоступний.", 404)
            if action == "invite":
                if not data.get("client_message_id"):
                    raise pearl_duels.Refusal("Перевірте номер запрошення.")
                previous = data.get("rematch")
                if previous is not None and (type(previous) is not int or not 0 < previous < 2**63):
                    raise pearl_duels.Refusal("Перевірте номер матчу.")
                scope = f"duel:{pid}"
                if not self._claim_message(conn, uid, scope, data, f"duel:{previous}"):
                    return
                row = pearl_duels.current(conn, uid, pid, now)
                if row is not None and (row["message_id"] <= floor or chat_organization.removed(conn, uid, row["message_id"])):
                    raise pearl_duels.Refusal("Дочекайтеся завершення попередньої дуелі.", 409)
                if row is None:
                    mid = pearl_duels.invite(conn, uid, pid, now, now_iso(), previous)
                    row = pearl_duels.find(conn, uid, pid, mid)
                    created = True
                self._finish_message(conn, uid, scope, data, row["message_id"])
            elif action == "open" and "id" not in data:
                row = pearl_duels.current(conn, uid, pid, now)
                if row is not None and (row["message_id"] <= floor or chat_organization.removed(conn, uid, row["message_id"])):
                    row = None
            else:
                row = pearl_duels.find(conn, uid, pid, data.get("id"))
                if action == "replay":
                    clip = pearl_duels.highlight(row, uid, data.get("mine"))
                    clip.update(peer=(user if clip["mine"] else peer)["display_name"],
                                look=pet_wardrobes(conn, uid)["miso"]["equipped"])
                    conn.commit()
                    return self._send_json({"ok": True, "replay": clip})
                if action == "shot":
                    changed = pearl_duels.take_shot(conn, row, uid, data, now)
                elif action == "close" and pearl_duels.status(row, now) == "active":
                    pearl_duels.close_pair(conn, uid, pid)
                    changed = True
                if changed:
                    self._note_change(conn, uid, pid, row["message_id"])
                    row = pearl_duels.find(conn, uid, pid, row["message_id"])
            state = None
            if row is not None:
                state = pearl_duels.describe(row, uid, now, full=True)
                state.update(peer=peer["display_name"], look=pet_wardrobes(conn, uid)["miso"]["equipped"])
            conn.commit()
        except pearl_duels.Refusal as exc:
            conn.rollback()
            return self._error(str(exc), exc.status)
        finally:
            conn.close()
        if changed or created:
            self.server.wakeups.notify(pid, b"m")
        self._send_json({"ok": True, "state": state, "id": state["id"] if state else None,
                         "created": created}, HTTPStatus.CREATED if created else HTTPStatus.OK)




    def action_inbox_favorite(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, viewer, data = ctx
        target, kind, selected = data.get("target"), data.get("kind"), data.get("selected")
        try:
            if (type(target) is not int or not 0 < target < 2**63
                    or kind not in ("direct", "group") or not isinstance(selected, bool)):
                return self._error("Перевірте вибір чату.", HTTPStatus.BAD_REQUEST)
            params = {"uid": viewer["id"], "target": target}
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                if not self._chat_allowed(conn, viewer, kind, target):
                    return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
                if not selected:
                    column = "peer_id" if kind == "direct" else "chat_id"
                    conn.execute(f"DELETE FROM inbox_favorites WHERE user_id=:uid AND {column}=:target", params)
                else:
                    # Only a visible, existing thread can be added. A secret room
                    # alone does not grant access to a direct conversation.
                    if kind == "direct":
                        visible = conn.execute(f"""
                            SELECT 1 FROM users u WHERE u.id=:target AND {chat_spaces.CONTACT}
                              AND EXISTS (SELECT 1 FROM messages WHERE
                                NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=:uid AND h.message_id=messages.id) AND
                                ((sender_id=:uid AND recipient_id=:target) OR
                                (sender_id=:target AND recipient_id=:uid)) AND id>coalesce((
                                    SELECT cleared_through FROM dm_inbox WHERE user_id=:uid AND peer_id=:target),0))""", params).fetchone()
                    else:
                        visible = conn.execute("SELECT 1 FROM chat_group_members"
                                               " WHERE chat_id=:target AND user_id=:uid", params).fetchone()
                    if not visible:
                        return self._error("Чат недоступний.", HTTPStatus.NOT_FOUND)
                    conn.execute("INSERT OR IGNORE INTO inbox_favorites(user_id,peer_id,chat_id)"
                                 " VALUES (?,?,?)", (viewer["id"], target if kind == "direct" else None,
                                                     target if kind == "group" else None))
        finally:
            conn.close()
        self._send_json({"ok": True, "selected": selected})

    def action_practice(self):
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            if (data.get("action") not in ("solo", "solo-open", "solo-move", "solo-bot")
                    or user["is_ai"] or not isinstance(data.get("options", {}), dict)
                    or data.get("options", {}).get("image") == "photo"):
                raise ValueError
            if data.get("game") in chat_solo.SPORTS and not self.server.wakeups.enabled:
                return self._error("Ігри наживо тимчасово недоступні.", HTTPStatus.CONFLICT)
            state = self.server.practice.action(conn, user["id"], 0, 0, data)
            self._send_json({"ok": True, "board": state, "id": state["id"]})
        except ValueError:
            self._error("Перевірте хід.", HTTPStatus.BAD_REQUEST)
        except LookupError:
            self._error("Почніть нову партію.", HTTPStatus.CONFLICT)
        finally:
            conn.close()


    def action_send_voice(self, username: str) -> None:
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith(
                "multipart/form-data"):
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
        partner = conn.execute("SELECT * FROM users WHERE username = ?",
                               (username,)).fetchone()
        if partner is None or partner["id"] == user["id"]:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if partner["is_ai"] and partner["is_assistant"]:
            conn.close()
            return self._error(
                "ШІ-помічнику можна писати лише текстом.",
                HTTPStatus.FORBIDDEN)
        if user["is_ai"] or partner["is_ai"]:
            conn.close()
            return self._error(
                "ШІ-персонажі не ведуть приватних розмов.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], partner["id"]):
            conn.close()
            return self._error("Спілкування з цим користувачем недоступне.",
                               HTTPStatus.FORBIDDEN)
        if "13-15" in {partner["age_band"], user["age_band"]} \
                and partner["age_band"] != user["age_band"]:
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
        upload = files.get("voice")
        if upload is None:
            conn.close()
            return self._error("Додайте голосове повідомлення.",
                               HTTPStatus.BAD_REQUEST)
        _name, _type, payload = upload
        if len(payload) > listening.MAX_BYTES:
            conn.close()
            return self._error("Голосове завелике (максимум 10 МБ).",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        extension = inspect_audio(payload)
        if extension is None:
            conn.close()
            return self._error(
                "Підтримуються аудіо WebM/Ogg/WAV/M4A/MP3.",
                HTTPStatus.BAD_REQUEST)
        try:
            seconds = max(0, min(600, int(str(data.get("seconds") or 0))))
        except ValueError:
            seconds = 0
        title = None
        if "music_title" in data:
            title = " ".join(str(data["music_title"]).split())[:96]
            if not title:
                conn.close()
                return self._error("Додайте назву треку.", HTTPStatus.BAD_REQUEST)
            try:
                payload, extension, duration = listening.prepare(payload, extension)
            except ValueError:
                conn.close()
                return self._error("Оберіть MP3, M4A (AAC) або WAV до 10 хвилин і 10 МБ.", HTTPStatus.BAD_REQUEST)
            except TimeoutError:
                conn.close()
                return self._error("Спробуйте ще раз трохи пізніше.", HTTPStatus.SERVICE_UNAVAILABLE)
            seconds = max(1, round(duration / 1000))
        scope = f"voice:{partner['id']}"
        if "client_message_id" in data:
            fingerprint = f"{seconds}:{hashlib.sha256(upload[2]).hexdigest()}"
            if title:
                fingerprint += ":" + title
            conn.execute("BEGIN IMMEDIATE")
            if not self._claim_message(conn, user["id"], scope, data, fingerprint):
                return
        guard = self._media_guard(conn, user, len(payload))
        if guard:
            conn.close()
            return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        voice_name = f"{secrets.token_hex(16)}.{extension}"
        upload_dir = Path(self.upload_dir)
        try:
            upload_dir.mkdir(parents=True, exist_ok=True)
            (upload_dir / voice_name).write_bytes(strip_media_metadata(payload, extension))
            with conn:
                cursor = conn.execute(
                    "INSERT INTO messages (sender_id, recipient_id, body,"
                    " voice_name, voice_seconds, attach_kind, attach_label, created_at)"
                    " VALUES (?, ?, '', ?, ?, ?, ?, ?)",
                    (user["id"], partner["id"], voice_name, seconds,
                     "music" if title else None, title, now_iso()))
                self._finish_message(conn, user["id"], scope, data, cursor.lastrowid)
                conn.execute("DELETE FROM typing_state WHERE user_id = ? AND partner_id = ?",
                             (user["id"], partner["id"]))
                self._notify(conn, partner["id"], user["id"], "message",
                             message_id=cursor.lastrowid)
        except Exception:
            conn.close()
            (upload_dir / voice_name).unlink(missing_ok=True)
            raise
        message_id = cursor.lastrowid
        conn.close()
        self.server.wakeups.notify(partner["id"], b"m")
        if self._wants_json():
            self._send_json({"ok": True, "id": message_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect(f"/messages/{quote(partner['username'])}")

    def action_send_attach(self, username: str) -> None:
        """Вкладення в DM: фото, файл або документ через меню «+».
        Перевірки пари — ті самі, що й для голосових повідомлень."""
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith(
                "multipart/form-data"):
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
        partner = conn.execute("SELECT * FROM users WHERE username = ?",
                               (username,)).fetchone()
        if partner is None or partner["id"] == user["id"]:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if partner["is_ai"] and partner["is_assistant"]:
            conn.close()
            return self._error(
                "ШІ-помічнику можна писати лише текстом.",
                HTTPStatus.FORBIDDEN)
        if user["is_ai"] or partner["is_ai"]:
            conn.close()
            return self._error(
                "ШІ-персонажі не ведуть приватних розмов.",
                HTTPStatus.FORBIDDEN)
        if self._block_between(conn, user["id"], partner["id"]):
            conn.close()
            return self._error("Спілкування з цим користувачем недоступне.",
                               HTTPStatus.FORBIDDEN)
        if "13-15" in {partner["age_band"], user["age_band"]} \
                and partner["age_band"] != user["age_band"]:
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
        upload = files.get("file")
        if upload is None:
            conn.close()
            return self._error("Додайте файл вкладення.",
                               HTTPStatus.BAD_REQUEST)
        original_name, _type, payload = upload
        if len(payload) > MAX_ATTACH_BYTES:
            conn.close()
            return self._error("Файл завеликий (максимум 10 МБ).",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        ext = Path(original_name or "").suffix.lstrip(".").lower()
        circle_reply = None
        if str(data.get("circle") or "") in ("1", "true", "on"):
            # Uploads can outlive the original page or the five-minute grant.
            # Do not return a receipt to a chat that locked while reading the body.
            if not self._chat_allowed(conn, user, "direct", partner["id"]):
                conn.close()
                return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
            scope = f"circle:{partner['id']}"
            raw_reply = str(data.get("reply_to") or "")
            if raw_reply:
                if not re.fullmatch(r"[1-9][0-9]{0,18}", raw_reply) or int(raw_reply) >= 2**63:
                    conn.close()
                    return self._error("Невірна відповідь.", HTTPStatus.BAD_REQUEST)
                circle_reply = int(raw_reply)
            fingerprint = hashlib.sha256(payload).hexdigest()
            if circle_reply:
                fingerprint = hashlib.sha256(f"{fingerprint}:{circle_reply}".encode()).hexdigest()
            # A successful upload with a lost response needs no new encoder.
            # This lookup is read-only. Concurrent uploads still contend for
            # the same receipt inside the final message transaction.
            if not self._claim_message(conn, user["id"], scope, data, fingerprint, lookup_only=True):
                return
            container = round_video.container_for(payload)
            try:
                encoded = round_video.encode(payload, container, MAX_ATTACH_BYTES) if container else None
            except OSError:
                conn.close()
                return self._error("Не вдалося обробити відео. Повторіть надсилання трохи пізніше.",
                                   HTTPStatus.SERVICE_UNAVAILABLE)
            if not encoded:
                conn.close()
                return self._error("Потрібне відео зі звуком у форматі MP4 або WebM.",
                                   HTTPStatus.BAD_REQUEST)
            stored, seconds = encoded
            kind, extension = "circle", "mp4"
            # Check access again after encoding, before reserving the receipt.
            conn.execute("BEGIN IMMEDIATE")
            sender = conn.execute(
                "SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id"
                " WHERE u.id=? AND s.token_hash=? AND s.csrf_token=? AND s.expires_at>?",
                (user["id"], self._chat_session(user), user["csrf_token"], now_iso())).fetchone()
            current = self._dm_partner(conn, sender, username) if sender else None
            if (current is None or current["id"] != partner["id"] or current["is_ai"]
                    or sender["is_ai"] or self._is_restricted(sender)
                    or ("13-15" in {sender["age_band"], current["age_band"]}
                        and sender["age_band"] != current["age_band"])):
                conn.close()
                return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
            if not self._chat_allowed(conn, user, "direct", partner["id"]):
                conn.close()
                return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
            if circle_reply:
                uid, pid = user["id"], partner["id"]
                source = conn.execute(
                    "SELECT 1 FROM messages WHERE id=? AND attach_kind='circle' AND attach_name IS NOT NULL"
                    " AND ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))",
                    (circle_reply, uid, pid, pid, uid)).fetchone()
                if (not source or circle_reply <= chat_organization.state(conn, uid, pid)[1]
                        or chat_organization.removed(conn, uid, circle_reply)):
                    conn.close()
                    return self._error("Відео недоступне.", HTTPStatus.NOT_FOUND)
            if not self._claim_message(conn, user["id"], scope, data, fingerprint):
                return
        elif ext in ATTACH_IMAGE_EXTS:
            # Розширення картинки зобов'язує: вміст мусить бути фото,
            # інакше «fake.pdf» з PNG усередині став би «картинкою».
            if len(payload) > MAX_IMAGE_BYTES:
                conn.close()
                return self._error("Фото завелике (максимум 5 МБ).",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            image = inspect_image(payload)
            if image is None:
                conn.close()
                return self._error(
                    "Файл не схожий на фото PNG/JPEG/GIF/WebP.",
                    HTTPStatus.BAD_REQUEST)
            kind, extension = "image", image[0]
            stored = strip_media_metadata(payload, extension)
        else:
            extension = inspect_document(payload, ext)
            if extension is None:
                conn.close()
                return self._error(
                    "Підтримуються фото PNG/JPEG/GIF/WebP і документи: "
                    "PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, ODT/ODS/ODP, "
                    "RTF, TXT, MD, CSV, ZIP.",
                    HTTPStatus.BAD_REQUEST)
            kind, stored = "file", payload
        label = Path(original_name or "").name
        label = "".join(ch for ch in label
                        if ch.isprintable() and ch not in '"\\')[:120]
        if not label:
            label = f"file.{extension}"
        if kind == "circle":
            label = f"Відеокружечок · {seconds // 60}:{seconds % 60:02d}"
        else:
            scope = f"attach:{partner['id']}"
            if "client_message_id" in data:
                fingerprint = json.dumps([kind, label, hashlib.sha256(payload).hexdigest()])
                conn.execute("BEGIN IMMEDIATE")
                if not self._claim_message(conn, user["id"], scope, data, fingerprint):
                    return
        guard = self._media_guard(conn, user, len(stored))
        if guard:
            conn.close()
            return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        attach_name = f"{secrets.token_hex(16)}.{extension}"
        upload_dir = Path(self.upload_dir)
        try:
            upload_dir.mkdir(parents=True, exist_ok=True)
            (upload_dir / attach_name).write_bytes(stored)
            with conn:
                cursor = conn.execute(
                    "INSERT INTO messages (sender_id, recipient_id, body,"
                    " attach_name, attach_kind, attach_label, attach_size,"
                    " created_at, reply_to_id) VALUES (?, ?, '', ?, ?, ?, ?, ?, ?)",
                    (user["id"], partner["id"], attach_name, kind, label,
                     len(stored), now_iso(), circle_reply))
                self._finish_message(conn, user["id"], scope, data, cursor.lastrowid)
                conn.execute("DELETE FROM typing_state WHERE user_id = ? AND partner_id = ?",
                             (user["id"], partner["id"]))
                self._notify(conn, partner["id"], user["id"], "message",
                             message_id=cursor.lastrowid)
        except Exception:
            conn.close()
            (upload_dir / attach_name).unlink(missing_ok=True)
            raise
        message_id = cursor.lastrowid
        conn.close()
        self.server.wakeups.notify(partner["id"], b"m")
        if self._wants_json():
            self._send_json({"ok": True, "id": message_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect(f"/messages/{quote(partner['username'])}")

    @classmethod
    def action_listen(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            conn.execute("BEGIN IMMEDIATE")
            partner = self._dm_partner(conn, user, username)
            if (not partner or user["is_ai"] or partner["is_ai"] or self._is_restricted(user)
                    or ("13-15" in (user["age_band"], partner["age_band"]) and
                        user["age_band"] != partner["age_band"])):
                return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
            pair = tuple(sorted((user["id"], partner["id"])))
            floor = chat_organization.state(conn, user["id"], partner["id"])[1]
            if (type(data.get("id")) is int and 0 < data["id"] < 2**63
                    and (data["id"] <= floor or chat_organization.removed(conn, user["id"], data["id"]))):
                return self._error("Недоступно.", HTTPStatus.NOT_FOUND)
            cue = data.get("action") in ("apple-ready", "apple-cancel")
            if not cue and data.get("action") != "start":
                playing = listening.snapshot(conn, pair, listening.clock())
                if playing and (playing["id"] <= floor or chat_organization.removed(conn, user["id"], playing["id"])):
                    return self._error("Недоступно.", HTTPStatus.NOT_FOUND)
            if cue:
                state = listening.change_cue(conn, pair, user["id"], data)
            else:
                state = listening.change(conn, pair, data)
            conn.commit()
        except ValueError:
            return self._error("Перевірте трек і позицію.", HTTPStatus.BAD_REQUEST)
        except LookupError:
            return self._error("Стан програвача змінився.", HTTPStatus.CONFLICT)
        finally:
            conn.close()
        for uid in pair:
            self.server.wakeups.notify(uid, b"m")
        key = "apple_cue" if cue else "listening"
        self._send_json({"ok": True, key: state})

    def action_typing(self, username: str) -> None:
        """«Друкує…»: ефемерний стан, без історії активності."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        partner = self._dm_partner(conn, user, username)
        if partner is None:
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        with conn:
            if data.get("active") is False:
                conn.execute("DELETE FROM typing_state WHERE user_id=? AND partner_id=?",
                             (user["id"], partner["id"]))
            else:
                conn.execute(
                    "INSERT INTO typing_state (user_id, partner_id, updated_at)"
                    " VALUES (?, ?, ?) ON CONFLICT(user_id, partner_id)"
                    " DO UPDATE SET updated_at = excluded.updated_at",
                    (user["id"], partner["id"], now_iso()))
                conn.execute(
                    "DELETE FROM typing_state WHERE updated_at < ?",
                    ((datetime.now(timezone.utc)
                      - timedelta(minutes=5)).isoformat(timespec="seconds"),))
        conn.close()
        self.server.wakeups.notify(partner["id"], b"m")
        self._send_json({"ok": True})

    @staticmethod


    def action_react_message(self, username: str, message_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        partner = self._dm_partner(conn, user, username)
        emoji = str(data.get("emoji") or "❤️")
        if partner is None or emoji not in CHAT_REACTIONS:
            conn.close()
            return self._error("Недоступно.", HTTPStatus.FORBIDDEN)
        conn.execute("BEGIN IMMEDIATE")
        if (not chat_organization.state(conn, user["id"], partner["id"])[1] < message_id < 2**63
                or chat_organization.removed(conn, user["id"], message_id)):
            conn.close()
            return self._error("Повідомлення не знайдено.", HTTPStatus.NOT_FOUND)
        msg = conn.execute(
            "SELECT id FROM messages WHERE id = ? AND"
            " ((sender_id = ? AND recipient_id = ?)"
            "  OR (sender_id = ? AND recipient_id = ?))",
            (message_id, user["id"], partner["id"],
             partner["id"], user["id"])).fetchone()
        if msg is None:
            conn.close()
            return self._error("Повідомлення не знайдено.",
                               HTTPStatus.NOT_FOUND)
        with conn:
            cur = conn.execute(
                "DELETE FROM message_reactions"
                " WHERE message_id = ? AND user_id = ? AND emoji = ?",
                (message_id, user["id"], emoji))
            active = not cur.rowcount or data.get("active") is True
            if active:
                conn.execute(
                    "INSERT INTO message_reactions"
                    " (message_id, user_id, emoji, created_at)"
                    " VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(message_id, user_id)"
                    " DO UPDATE SET emoji = excluded.emoji",
                    (message_id, user["id"], emoji, now_iso()))
            self._note_change(conn, user["id"], partner["id"], message_id)
            counts = [f"{r[0]} {r[1]}" for r in conn.execute(
                "SELECT emoji, COUNT(*) FROM message_reactions WHERE message_id=? GROUP BY emoji",
                (message_id,))]
        conn.close()
        self.server.wakeups.notify(partner["id"], b"m")
        if self._wants_json():
            self._send_json({"ok": True, "reactions": counts, "my_reaction": emoji if active else ""})
        else:
            self._back(f"/messages/{quote(username)}")

    def action_message_receipt(self, username: str) -> None:
        """Check one outgoing attempt without resending or marking a conversation read."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, sender, data = ctx
        try:
            key, kind = data.get("client_message_id"), data.get("kind")
            if (kind not in ("dm", "voice", "attach", "circle") or not isinstance(key, str)
                    or not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", key)):
                return self._error("Перевірте запит.", HTTPStatus.BAD_REQUEST)
            peer = self._dm_partner(conn, sender, username)
            if peer is None:
                return self._error("Чат недоступний.", HTTPStatus.FORBIDDEN)
            # Also recognize media deleted before all upload types kept tombstones.
            row = conn.execute("""
                SELECT r.message_id, r.fingerprint IS NULL AS removed, r.scheduled,
                       m.id AS sent_id, s.id AS queued_id, s.failed
                FROM message_requests r
                LEFT JOIN messages m ON r.scheduled=0 AND m.id=r.message_id
                LEFT JOIN scheduled_dms s ON r.scheduled=1 AND s.id=r.message_id
                WHERE r.sender_id=? AND r.scope=? AND r.client_id=?
            """, (sender["id"], f"{kind}:{peer['id']}", key)).fetchone()
        finally:
            conn.close()
        if not row:
            return self._send_json({"ok": True, "state": "unknown"})
        if row["removed"] or not (row["queued_id"] or row["sent_id"]):
            return self._send_json({"ok": True, "state": "removed"})
        if row["failed"]:
            return self._send_json({"ok": True, "state": "failed"})
        self._send_json({"ok": True, "state": "scheduled" if row["scheduled"] else "sent",
                         "id": row["message_id"]})

    def action_add_chat_member(self, chat_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        conn.execute("BEGIN IMMEDIATE")
        chat = conn.execute(
            "SELECT c.owner_id FROM chat_groups c JOIN chat_group_members m ON m.chat_id=c.id"
            " WHERE c.id=? AND m.user_id=? AND c.owner_id=m.user_id",
            (chat_id, user["id"])).fetchone()
        if chat is None or self._is_restricted(user):
            conn.close()
            return self._error("Додавати учасників може власник чату.",
                               HTTPStatus.FORBIDDEN)
        name = str(data.get("username") or "").strip().lstrip("@")
        target = conn.execute(
            "SELECT id FROM users WHERE username = ? COLLATE NOCASE",
            (name,)).fetchone()
        if target is None:
            conn.close()
            return self._error("Користувача не знайдено.",
                               HTTPStatus.NOT_FOUND)
        problem = self._chat_member_check(conn, user, target["id"])
        if problem:
            conn.close()
            return self._error(
                "Неповнолітніх у чат додають лише взаємні підписники."
                if problem == "minor" else
                "Додати цього учасника недоступно.", HTTPStatus.FORBIDDEN)
        # Кожна пара дорослий↔неповнолітній у чаті — лише взаємні.
        for member in conn.execute(
                "SELECT u.id, u.age_band FROM chat_group_members m"
                " JOIN users u ON u.id = m.user_id WHERE m.chat_id = ?",
                (chat_id,)):
            member_row = {"id": member["id"],
                          "age_band": member["age_band"]}
            pair_problem = self._chat_member_check(
                conn, member_row, target["id"])
            if pair_problem is not None:
                conn.close()
                return self._error(
                    "Неповнолітніх у чат додають лише взаємні підписники."
                    if pair_problem == "minor" else
                    "Цього учасника не можна додати в цей чат.",
                    HTTPStatus.FORBIDDEN)
        count = conn.execute(
            "SELECT COUNT(*) FROM chat_group_members WHERE chat_id = ?",
            (chat_id,)).fetchone()[0]
        if count >= 50 and not conn.execute(
                "SELECT 1 FROM chat_group_members WHERE chat_id=? AND user_id=?",
                (chat_id, target["id"])).fetchone():
            conn.close()
            return self._error("У чаті максимум 50 учасників.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            inserted = conn.execute(
                "INSERT OR IGNORE INTO chat_group_members"
                " (chat_id, user_id, role, joined_at)"
                " VALUES (?, ?, 'member', ?)",
                (chat_id, target["id"], now_iso()))
            if inserted.rowcount:
                conn.execute("UPDATE chat_groups SET revision=revision+1 WHERE id=?", (chat_id,))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect(f"/chats/{chat_id}")



    def action_create_webhook(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if (self.headers.get("Authorization") or "").startswith("Bearer "):
            conn.close()
            return self._error("Вебхуки створюють лише з вебсесії.",
                               HTTPStatus.FORBIDDEN)
        url = str(data.get("url") or "").strip()
        parsed = urlparse(url)
        events = str(data.get("events") or "edition.sale").strip()
        allowed = {"edition.sale", "gift.received", "product.reviewed"}
        chosen = {e.strip() for e in events.split(",") if e.strip()}
        if parsed.scheme != "https" or not parsed.netloc \
                or parsed.hostname in ("localhost",) \
                or not chosen or not chosen <= allowed:
            conn.close()
            return self._error(
                "Вебхук: https URL і події з edition.sale, gift.received, "
                "product.reviewed.", HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) FROM webhooks WHERE user_id = ? AND active = 1",
            (user["id"],)).fetchone()[0]
        if count >= 5:
            conn.close()
            return self._error("Максимум 5 активних вебхуків.",
                               HTTPStatus.BAD_REQUEST)
        secret = "whsec_" + secrets.token_urlsafe(32)
        with conn:
            cursor = conn.execute(
                "INSERT INTO webhooks (user_id, url, secret, events, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (user["id"], url, secret, ",".join(sorted(chosen)), now_iso()))
        conn.close()
        self._send_json({"ok": True, "id": cursor.lastrowid,
                         "secret": secret, "events": sorted(chosen)},
                        HTTPStatus.CREATED)

    def action_delete_webhook(self, webhook_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            cursor = conn.execute(
                "UPDATE webhooks SET active = 0 WHERE id = ? AND user_id = ?",
                (webhook_id, user["id"]))
        conn.close()
        if cursor.rowcount != 1:
            return self._error("Вебхук не знайдено.", HTTPStatus.NOT_FOUND)
        self._send_json({"ok": True, "deleted": True})

    def action_create_api_token(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if (self.headers.get("Authorization") or "").startswith("Bearer "):
            conn.close()
            return self._error(
                "API-токени створюють лише з вебсесії.",
                HTTPStatus.FORBIDDEN)
        name = str(data.get("name") or "").strip()[:60]
        scope = str(data.get("scope") or "read")
        if not name or scope not in ("read", "write"):
            conn.close()
            return self._error("Назва й scope (read/write) токена.",
                               HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) FROM api_tokens WHERE user_id = ?"
            " AND revoked_at IS NULL", (user["id"],)).fetchone()[0]
        if count >= 10:
            conn.close()
            return self._error("Максимум 10 активних токенів.",
                               HTTPStatus.BAD_REQUEST)
        token = "orysa_" + secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=365)).isoformat(timespec="seconds")
        with conn:
            cursor = conn.execute(
                "INSERT INTO api_tokens (user_id, name, token_hash, scope,"
                " expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], name, _token_hash(token), scope, expires,
                 now_iso()))
        token_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": token_id, "token": token,
                             "scope": scope, "expires_at": expires},
                            HTTPStatus.CREATED)
        else:
            self._send_html(self._page(
                "API-токен",
                f"<h1>{icon('key')} {self._p('API-токен створено')}</h1><section class=\"card\">"
                "<p>Збережіть токен зараз — він більше не показується:</p>"
                f"<p><code>{esc(token)}</code></p>"
                "<p><a class=\"btn btn-primary\" href=\"/settings\">"
                "До налаштувань</a></p></section>", user))

    def action_revoke_api_token(self, token_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            cursor = conn.execute(
                "UPDATE api_tokens SET revoked_at = ?"
                " WHERE id = ? AND user_id = ? AND revoked_at IS NULL",
                (now_iso(), token_id, user["id"]))
        conn.close()
        if cursor.rowcount != 1:
            return self._error("Токен не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "revoked": True})
        else:
            self._redirect("/settings")


    def action_logout(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            data = {}
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if user is not None and not self._check_csrf(user, data):
                return
            token = self._session_cookie_value()
            if token:
                conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
                conn.commit()
        cleared = self._cookie_header("", 0)
        if self._wants_json():
            self._send_json({"ok": True}, 200, [cleared])
        else:
            self._redirect("/", [cleared])



    def action_change_email(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        email = normalize_email(data.get("email"))
        password = str(data.get("password") or "")
        if not verify_password(password, user["password_hash"]):
            conn.close()
            return self._error("Поточний пароль невірний.", HTTPStatus.FORBIDDEN)
        if not is_valid_email(email):
            conn.close()
            return self._error("Перевірте адресу email.", HTTPStatus.BAD_REQUEST)
        if email == (user["email"] or ""):
            conn.close()
            return self._error("Це вже ваш поточний email.", HTTPStatus.BAD_REQUEST)
        taken = conn.execute(
            "SELECT 1 FROM users WHERE email = ? AND id <> ?",
            (email, user["id"])).fetchone()
        if taken:
            conn.close()
            return self._error("Цей email уже використовується іншим акаунтом.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                conn.execute(
                    "UPDATE users SET email = ?, email_verified_at = NULL"
                    " WHERE id = ?", (email, user["id"]))
                queue_verification_mail(conn, user["id"], email)
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Цей email уже використовується іншим акаунтом.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "email": email, "verified": False})
        else:
            self._redirect("/settings")

    def action_resend_verification(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        if user["email"] and not user["email_verified_at"]:
            with conn:
                queue_verification_mail(conn, user["id"], user["email"])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/settings")


    def action_push_subscribe(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        endpoint = str(data.get("endpoint") or "").strip()
        keys = data.get("keys") if isinstance(data.get("keys"), dict) else {}
        parsed = urlparse(endpoint)
        host = (parsed.hostname or "").lower()
        # SSRF: push-сервіси — лише публічні імена, не IP/локальні хости.
        import ipaddress as _ip
        try:
            _ip.ip_address(host)
            host_is_ip = True
        except ValueError:
            host_is_ip = False
        if parsed.scheme != "https" or not host or host_is_ip \
                or "." not in host or host.endswith(".local") \
                or parsed.username or parsed.password \
                or len(endpoint) > 1000:
            conn.close()
            return self._error("Некоректний push endpoint.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO push_subscriptions"
                " (user_id, endpoint, p256dh, auth, created_at)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(endpoint) DO UPDATE SET"
                " p256dh = excluded.p256dh, auth = excluded.auth"
                " WHERE push_subscriptions.user_id = excluded.user_id",
                (user["id"], endpoint, str(keys.get("p256dh") or "")[:200],
                 str(keys.get("auth") or "")[:200], now_iso()))
        conn.close()
        self._send_json({"ok": True}, HTTPStatus.CREATED)

    def action_push_unsubscribe(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        endpoint = str(data.get("endpoint") or "").strip()
        with conn:
            conn.execute(
                "DELETE FROM push_subscriptions"
                " WHERE user_id = ? AND endpoint = ?",
                (user["id"], endpoint))
        conn.close()
        self._send_json({"ok": True})

    def action_revoke_other_sessions(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        current_hash = _token_hash(self._session_cookie_value() or "")
        with conn:
            conn.execute(
                "DELETE FROM sessions WHERE user_id = ? AND token_hash <> ?",
                (user["id"], current_hash))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'sessions_revoke_others', ?, ?)",
                (user["id"], self._client_ip(), now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/settings")

    def action_export_data(self) -> None:
        """Експорт усіх даних: лише POST + CSRF + пароль (аудит S3)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        with conn:
            if not verify_password(str(data.get("password") or ""),
                                   user["password_hash"]):
                return self._error("Пароль невірний.", HTTPStatus.FORBIDDEN)
            uid = user["id"]

            def rows(sql: str, params: tuple = ()) -> list[dict]:
                return [dict(r) for r in conn.execute(sql, params).fetchall()]

            payload = {
                "exported_at": now_iso(),
                "app": APP_NAME,
                "profile": {
                    "username": user["username"],
                    "display_name": user["display_name"],
                    "bio": user["bio"],
                    "email": user["email"],
                    "email_verified": bool(user["email_verified_at"]),
                    "created_at": user["created_at"],
                    "avatar": avatar_config_of(user),
                },
                "posts": rows(
                    "SELECT id, body, image_name, image_alt, media_kind, group_id,"
                    " repost_of_id, duet_of_id, created_at"
                    " FROM posts WHERE author_id = ? ORDER BY id", (uid,)),
                "comments": rows(
                    "SELECT id, post_id, body, created_at FROM comments"
                    " WHERE author_id = ? ORDER BY id", (uid,)),
                "likes": rows(
                    "SELECT post_id, created_at FROM likes WHERE user_id = ?"
                    " ORDER BY created_at", (uid,)),
                "following": rows(
                    "SELECT u.username, f.created_at FROM follows f"
                    " JOIN users u ON u.id = f.following_id"
                    " WHERE f.follower_id = ? ORDER BY f.created_at", (uid,)),
                "followers": rows(
                    "SELECT u.username, f.created_at FROM follows f"
                    " JOIN users u ON u.id = f.follower_id"
                    " WHERE f.following_id = ? ORDER BY f.created_at", (uid,)),
                "messages": rows(
                    "SELECT m.id, s.username AS sender, r.username AS recipient,"
                    " m.body, m.created_at, m.read_at FROM messages m"
                    " JOIN users s ON s.id = m.sender_id"
                    " JOIN users r ON r.id = m.recipient_id"
                    " WHERE (m.sender_id=? OR m.recipient_id=?)"
                    " AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=m.id)"
                    " AND NOT EXISTS ("
                    " SELECT 1 FROM dm_inbox i WHERE i.user_id=? AND i.peer_id="
                    " CASE WHEN m.sender_id=? THEN m.recipient_id ELSE m.sender_id END"
                    " AND m.id<=i.cleared_through) ORDER BY m.id",
                    (uid, uid, uid, uid, uid)),
                "inventory": rows(
                    "SELECT field, value, source, acquired_at FROM inventory"
                    " WHERE user_id = ? ORDER BY field, value", (uid,)),
                "mission_claims": rows(
                    "SELECT mission_key, claimed_at FROM mission_claims"
                    " WHERE user_id = ?", (uid,)),
                "crates": rows(
                    "SELECT id, source, created_at, opened_at, reward_field,"
                    " reward_value, reward_rarity FROM crates"
                    " WHERE user_id = ? ORDER BY id", (uid,)),
                "groups": rows(
                    "SELECT g.slug, g.name, gm.role, gm.joined_at"
                    " FROM group_members gm JOIN groups g ON g.id = gm.group_id"
                    " WHERE gm.user_id = ? ORDER BY gm.joined_at", (uid,)),
                "preferences": self._prefs(conn, uid),
                "stories": rows(
                    "SELECT id, body, image_name, media_kind, created_at,"
                    " expires_at FROM stories WHERE user_id = ? ORDER BY id",
                    (uid,)),
                "gifts": rows(
                    "SELECT g.id, s.username AS sender,"
                    " r.username AS recipient, g.field, g.value, g.message,"
                    " g.created_at FROM gifts g"
                    " JOIN users s ON s.id = g.sender_id"
                    " JOIN users r ON r.id = g.recipient_id"
                    " WHERE g.sender_id = ? OR g.recipient_id = ?"
                    " ORDER BY g.id", (uid, uid)),
                "animated_gifts": rows(
                    "SELECT g.id, s.username AS sender,"
                    " r.username AS recipient, g.gift_key, g.message,"
                    " g.created_at FROM animated_gifts g"
                    " JOIN users s ON s.id = g.sender_id"
                    " JOIN users r ON r.id = g.recipient_id"
                    " WHERE g.sender_id = ? OR g.recipient_id = ?"
                    " ORDER BY g.id", (uid, uid)),
                "wallet": {"balance": coin_balance(conn, uid)},
                "coin_transactions": rows(
                    "SELECT amount, reason, created_at FROM coin_transactions"
                    " WHERE user_id = ? ORDER BY id", (uid,)),
                "bookmarks": rows(
                    "SELECT post_id, created_at FROM bookmarks"
                    " WHERE user_id = ? ORDER BY created_at", (uid,)),
                "blocks": rows(
                    "SELECT u.username, b.created_at FROM blocks b"
                    " JOIN users u ON u.id = b.blocked_id"
                    " WHERE b.blocker_id = ? ORDER BY b.created_at", (uid,)),
                "poll_votes": rows(
                    "SELECT poll_id, option_id, created_at FROM poll_votes"
                    " WHERE user_id = ? ORDER BY created_at", (uid,)),
                "reports": rows(
                    "SELECT target_type, target_id, reason, status,"
                    " created_at FROM reports WHERE reporter_id = ?"
                    " ORDER BY id", (uid,)),
                "notifications": rows(
                    "SELECT kind, post_id, created_at, read_at"
                    " FROM notifications WHERE user_id = ? ORDER BY id",
                    (uid,)),
                "live": rows(
                    "SELECT id, title, started_at, ended_at"
                    " FROM live_sessions WHERE host_id = ? ORDER BY id",
                    (uid,)),
                "events": rows(
                    "SELECT event_id, created_at FROM event_rsvps"
                    " WHERE user_id = ?", (uid,)),
            }
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, 'data_export', ?, ?)",
                (uid, self._client_ip(), now_iso()))
        filename = f"orysa-{user['username']}-data.json"
        self._send_bytes(
            json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8"),
            "application/json; charset=utf-8",
            extra_headers=[("Content-Disposition",
                            f'attachment; filename="{filename}"')])

    def action_delete_account(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        confirm = str(data.get("confirm_username") or "").strip()
        password = str(data.get("password") or "")
        if confirm.lower() != user["username"].lower():
            conn.close()
            return self._error(
                "Введіть ваше ім'я користувача точно для підтвердження.",
                HTTPStatus.BAD_REQUEST)
        if not verify_password(password, user["password_hash"]):
            conn.close()
            return self._error("Пароль невірний.", HTTPStatus.FORBIDDEN)
        image_names = [row[0] for row in conn.execute(
            "SELECT image_name FROM posts WHERE author_id = ?"
            " AND image_name IS NOT NULL", (user["id"],)).fetchall()]
        image_names += [row[0] for row in conn.execute(
            "SELECT image_name FROM stories WHERE user_id = ?"
            " AND image_name IS NOT NULL", (user["id"],)).fetchall()]
        # Голосові DM і фото продуктів бренду: каскад прибирає рядки,
        # файли стирати треба явно, інакше лишаються сиротами.
        image_names += [row[0] for row in conn.execute(
            "SELECT voice_name FROM messages WHERE sender_id = ?"
            " AND voice_name IS NOT NULL", (user["id"],)).fetchall()]
        image_names += [row[0] for row in conn.execute(
            "SELECT attach_name FROM messages WHERE attach_kind='circle' AND (sender_id=? OR recipient_id=?)",
            (user["id"], user["id"]))]
        for (photos_json,) in conn.execute(
                "SELECT photos_json FROM product_submissions"
                " WHERE brand_id = ?", (user["id"],)).fetchall():
            try:
                for name in json.loads(photos_json or "[]"):
                    if isinstance(name, str):
                        image_names.append(name)
            except (ValueError, TypeError):
                pass
        with immediate(conn):
            # Чуже ескроу не горить при видаленні продавця: відкриті
            # пропозиції на його лотах повертаються покупцям.
            for offer in conn.execute(
                    "SELECT o.id, o.buyer_id, o.price_coins"
                    " FROM marketplace_offers o"
                    " JOIN marketplace_listings l ON l.id = o.listing_id"
                    " WHERE l.seller_id = ? AND o.buyer_id != ?"
                    " AND o.status IN ('pending', 'countered')",
                    (user["id"], user["id"])).fetchall():
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'declined',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), offer["id"]))
                if cursor.rowcount == 1:
                    self._credit_coins(
                        conn, offer["buyer_id"], offer["price_coins"],
                        "offer_refund", offer["id"])
            # Видання творця з чужими речами не каскадяться (500) і не
            # зникають: творець анонімізується в tombstone, роялті — йому.
            if conn.execute(
                    "SELECT 1 FROM limited_editions WHERE creator_id = ?",
                    (user["id"],)).fetchone():
                tomb = conn.execute(
                    "SELECT id FROM users WHERE username = 'orysa-deleted'"
                ).fetchone()
                if tomb is None:
                    cur = conn.execute(
                        "INSERT INTO users (username, display_name,"
                        " password_hash, is_private, created_at)"
                        " VALUES ('orysa-deleted', 'Видалений автор',"
                        " '!', 1, ?)", (now_iso(),))
                    tomb_id = cur.lastrowid
                else:
                    tomb_id = tomb["id"]
                conn.execute(
                    "UPDATE limited_editions SET creator_id = ?"
                    " WHERE creator_id = ?", (tomb_id, user["id"]))
            if user["email"]:
                conn.execute(
                    "DELETE FROM mail_outbox WHERE recipient = ?",
                    (user["email"],))
            # Каскад прибирає сесії, дописи, коментарі, повідомлення,
            # інвентар, власні спільноти тощо.
            conn.execute("DELETE FROM message_requests WHERE scope IN (?,?,?,?,?)",
                         (f"dm:{user['id']}", f"duel:{user['id']}", f"four:{user['id']}",
                          f"board:{user['id']}", f"together:{user['id']}"))
            conn.execute("UPDATE chat_groups SET revision=revision+1 WHERE id IN"
                         " (SELECT chat_id FROM chat_group_members WHERE user_id=?)", (user["id"],))
            conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
        conn.close()
        for image_name in image_names:
            self._remove_media_file(image_name)
        cleared = self._cookie_header("", 0)
        if self._wants_json():
            self._send_json({"ok": True, "deleted": True}, 200, [cleared])
        else:
            self._redirect("/", [cleared])




    def action_create_event(self, slug: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = conn.execute(
            "SELECT g.id FROM groups g JOIN group_members gm"
            " ON gm.group_id = g.id AND gm.user_id = ? WHERE g.slug = ?",
            (user["id"], slug)).fetchone()
        if group is None:
            conn.close()
            return self._error(
                "Події можуть створювати лише учасники спільноти.",
                HTTPStatus.FORBIDDEN)
        kind = str(data.get("kind") or "meetup")
        if kind == "meetup" and user["age_band"] != "18+":
            conn.close()
            return self._error(
                "Офлайн-зустрічі доступні лише дорослим.",
                HTTPStatus.FORBIDDEN)
        title = str(data.get("title") or "").strip()
        description = str(data.get("description") or "").strip()
        starts_raw = str(data.get("starts_at") or "").strip()
        try:
            starts_dt = datetime.fromisoformat(starts_raw)
        except ValueError:
            conn.close()
            return self._error("Вкажіть коректну дату й час події.",
                               HTTPStatus.BAD_REQUEST)
        if starts_dt.tzinfo is None:
            starts_dt = starts_dt.replace(tzinfo=timezone.utc)
        if starts_dt <= datetime.now(timezone.utc):
            conn.close()
            return self._error("Дата події має бути в майбутньому.",
                               HTTPStatus.BAD_REQUEST)
        starts_at = starts_dt.astimezone(timezone.utc).isoformat(
            timespec="seconds")
        ends_at = None
        ends_raw = str(data.get("ends_at") or "").strip()
        if ends_raw:
            try:
                ends_dt = datetime.fromisoformat(ends_raw)
            except ValueError:
                conn.close()
                return self._error("Некоректний дедлайн турніру.",
                                   HTTPStatus.BAD_REQUEST)
            if ends_dt.tzinfo is None:
                ends_dt = ends_dt.replace(tzinfo=timezone.utc)
            if ends_dt <= starts_dt:
                conn.close()
                return self._error(
                    "Дедлайн має бути після початку події.",
                    HTTPStatus.BAD_REQUEST)
            ends_at = ends_dt.astimezone(timezone.utc).isoformat(
                timespec="seconds")
        elif kind == "contest":
            ends_at = (starts_dt + timedelta(days=7)).astimezone(
                timezone.utc).isoformat(timespec="seconds")
        if kind not in ("meetup", "contest") or not title or len(title) > 80 \
                or len(description) > 300:
            conn.close()
            return self._error(
                "Назва події — до 80 символів, опис — до 300.",
                HTTPStatus.BAD_REQUEST)
        with conn:
            cursor = conn.execute(
                "INSERT INTO group_events (group_id, created_by, kind, title,"
                " description, starts_at, ends_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (group["id"], user["id"], kind, title, description,
                 starts_at, ends_at, now_iso()))
        event_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": event_id, "kind": kind,
                             "ends_at": ends_at}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_event_participate(self, event_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        self._finalize_due_contests(conn)
        event = conn.execute(
            "SELECT e.*, g.slug FROM group_events e"
            " JOIN groups g ON g.id = e.group_id WHERE e.id = ?",
            (event_id,)).fetchone()
        if event is None:
            conn.close()
            return self._error("Подію не знайдено.", HTTPStatus.NOT_FOUND)
        member = conn.execute(
            "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
            (event["group_id"], user["id"])).fetchone()
        if member is None:
            conn.close()
            return self._error(
                "Брати участь можуть лише учасники спільноти.",
                HTTPStatus.FORBIDDEN)
        if action == "rsvp":
            # sec-fresh4 P0-4: офлайн-зустрічі — лише 18+ учасники
            # (створення вже гейтиться, участь досі була без гейта).
            if event["kind"] == "meetup" and user["age_band"] != "18+":
                conn.close()
                return self._error(
                    "Офлайн-зустрічі доступні лише повнолітнім учасникам.",
                    HTTPStatus.FORBIDDEN)
            existing = conn.execute(
                "SELECT 1 FROM event_rsvps WHERE event_id = ? AND user_id = ?",
                (event_id, user["id"])).fetchone()
            with conn:
                if existing:
                    conn.execute(
                        "DELETE FROM event_rsvps"
                        " WHERE event_id = ? AND user_id = ?",
                        (event_id, user["id"]))
                    attending = False
                else:
                    conn.execute(
                        "INSERT INTO event_rsvps (event_id, user_id, created_at)"
                        " VALUES (?, ?, ?)", (event_id, user["id"], now_iso()))
                    attending = True
            result = {"ok": True, "attending": attending}
        else:  # enter contest with current look
            if event["kind"] != "contest":
                conn.close()
                return self._error("Це не турнір образів.",
                                   HTTPStatus.BAD_REQUEST)
            if event["status"] == "finished":
                conn.close()
                return self._error("Турнір уже завершено.",
                                   HTTPStatus.BAD_REQUEST)
            config = avatar_config_of(user)
            with conn:
                conn.execute(
                    "INSERT INTO contest_entries"
                    " (event_id, user_id, avatar_config, created_at)"
                    " VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(event_id, user_id) DO UPDATE SET"
                    " avatar_config = excluded.avatar_config",
                    (event_id, user["id"], json.dumps(config), now_iso()))
            result = {"ok": True, "entered": True}
        conn.close()
        if self._wants_json():
            self._send_json(result)
        else:
            self._redirect(f"/groups/{quote(event['slug'])}")

    def action_contest_vote(self, entry_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        self._finalize_due_contests(conn)
        entry = conn.execute(
            "SELECT ce.*, g.slug, e.group_id, e.status AS event_status"
            " FROM contest_entries ce"
            " JOIN group_events e ON e.id = ce.event_id"
            " JOIN groups g ON g.id = e.group_id WHERE ce.id = ?",
            (entry_id,)).fetchone()
        if entry is None:
            conn.close()
            return self._error("Заявку не знайдено.", HTTPStatus.NOT_FOUND)
        member = conn.execute(
            "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
            (entry["group_id"], user["id"])).fetchone()
        if member is None:
            conn.close()
            return self._error(
                "Голосувати можуть лише учасники спільноти.",
                HTTPStatus.FORBIDDEN)
        if entry["event_status"] == "finished":
            conn.close()
            return self._error("Турнір уже завершено: голосування закрито.",
                               HTTPStatus.BAD_REQUEST)
        if entry["user_id"] == user["id"]:
            conn.close()
            return self._error("За власний образ голосувати не можна.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], entry["user_id"]):
            conn.close()
            return self._error("Голосування недоступне.",
                               HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT 1 FROM contest_votes WHERE entry_id = ? AND user_id = ?",
            (entry_id, user["id"])).fetchone()
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM contest_votes WHERE entry_id = ? AND user_id = ?",
                    (entry_id, user["id"]))
                voted = False
            else:
                # Один голос на турнір: попередній за іншу заявку знімається.
                conn.execute(
                    "DELETE FROM contest_votes WHERE user_id = ?"
                    " AND entry_id IN (SELECT id FROM contest_entries"
                    " WHERE event_id = ?)",
                    (user["id"], entry["event_id"]))
                conn.execute(
                    "INSERT INTO contest_votes (entry_id, user_id, created_at)"
                    " VALUES (?, ?, ?)", (entry_id, user["id"], now_iso()))
                voted = True
        count = conn.execute(
            "SELECT COUNT(*) FROM contest_votes WHERE entry_id = ?",
            (entry_id,)).fetchone()[0]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "voted": voted, "vote_count": count})
        else:
            self._redirect(f"/groups/{quote(entry['slug'])}")


    def action_create_story(self) -> None:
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
        body = str(data.get("body") or "").strip()[:280]
        audience = str(data.get("audience") or "public")
        if user["age_band"] != "18+":
            audience = "close"  # історії дітей ніколи не публічні
        if audience not in ("public", "close"):
            conn.close()
            return self._error("Невідома аудиторія історії.",
                               HTTPStatus.BAD_REQUEST)
        upload = files.get("image")
        if upload is None:
            conn.close()
            return self._error("Додайте фото або відео до історії.",
                               HTTPStatus.BAD_REQUEST)
        _name, _type, payload = upload
        media_width = media_height = 0
        video = inspect_video(payload)
        if video is not None:
            if len(payload) > MAX_VIDEO_BYTES:
                conn.close()
                return self._error("Відео завелике.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            media_kind, extension = "video", video[0]
        else:
            if len(payload) > MAX_IMAGE_BYTES:
                conn.close()
                return self._error("Зображення завелике.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            inspected = inspect_image(payload)
            if inspected is None:
                conn.close()
                return self._error(
                    "Підтримуються зображення PNG/JPEG/GIF/WebP або відео MP4/WebM.",
                    HTTPStatus.BAD_REQUEST)
            media_kind, extension = "image", inspected[0]
            media_width, media_height = inspected[2], inspected[3]
        guard = self._media_guard(conn, user, len(payload))
        if guard:
            conn.close()
            return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        image_name = f"{secrets.token_hex(16)}.{extension}"
        upload_dir = Path(self.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        saved_path = upload_dir / image_name
        saved_path.write_bytes(strip_media_metadata(payload, extension))
        expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO stories (user_id, body, image_name,"
                    " media_kind, media_width, media_height, audience,"
                    " created_at, expires_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], body, image_name, media_kind, media_width,
                     media_height, audience, now_iso(), expires))
        except Exception:
            saved_path.unlink(missing_ok=True)
            conn.close()
            raise
        story_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": story_id,
                             "expires_at": expires}, HTTPStatus.CREATED)
        else:
            self._redirect(f"/stories/{quote(user['username'])}")

    def action_delete_story(self, story_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        story = conn.execute("SELECT * FROM stories WHERE id = ?",
                             (story_id,)).fetchone()
        if story is None:
            conn.close()
            return self._error("Історію не знайдено.", HTTPStatus.NOT_FOUND)
        if story["user_id"] != user["id"]:
            conn.close()
            return self._error("Можна видаляти лише власні історії.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            conn.execute("DELETE FROM stories WHERE id = ?", (story_id,))
        conn.close()
        self._remove_media_file(story["image_name"])
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/")

    def action_world_daily(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            if data.get("action") == "state":
                result = apply_daily(conn, user["id"], data)
            else:
                with immediate(conn):
                    result = apply_daily(conn, user["id"], data)
        finally:
            conn.close()
        if result is None:
            return self._error("Перевірте дію та доступні речі.", HTTPStatus.BAD_REQUEST)
        self._send_json(result)

    def action_world_choice(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            item, value = data.get("item"), data.get("value")
            if (item not in ("coat", "like", "bookmark") or type(value) is not int
                    or not 0 <= value <= (3 if item == "coat" else 1)):
                return self._error("Некоректний вибір.", HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                conn.execute("INSERT INTO world_choices(user_id,item,value) VALUES (?,?,?) "
                             "ON CONFLICT(user_id,item) DO UPDATE SET value=excluded.value",
                             (user["id"], item, value))
            self._send_json({"ok": True})
        finally:
            conn.close()

    def action_runway_checkout(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        uid = user["id"]
        try:
            try:
                items, total = runway.price_cart(data.get("items"), self._runway_prices())
            except ValueError:
                return self._error("Некоректний кошик.", HTTPStatus.BAD_REQUEST)
            if type(data.get("total")) is not int or data["total"] != total:
                return self._error("Ціна змінилася. Оновіть сторінку.", HTTPStatus.CONFLICT)
            replay = False
            try:
                with immediate(conn):
                    receipt = json.dumps({"items": sorted(items), "total": total})
                    self._idem_claim(conn, uid, data, receipt=receipt)
                    if owned_items(conn, uid) & items:
                        raise _RaceLost
                    debit = conn.execute(
                        "UPDATE wallets SET balance = balance - ?"
                        " WHERE user_id = ? AND balance >= ?", (total, uid, total))
                    if debit.rowcount != 1:
                        raise _RaceLost
                    stamp = now_iso()
                    for field, value in items:
                        conn.execute(
                            "INSERT INTO inventory (user_id, field, value, source,"
                            " acquired_at) VALUES (?, ?, ?, 'shop', ?)",
                            (uid, field, value, stamp))
                    conn.execute(
                        "INSERT INTO coin_transactions (user_id, amount, reason,"
                        " created_at) VALUES (?, ?, 'shop', ?)", (uid, -total, stamp))
            except _IdemReplay:
                replay = True
            except _IdemConflict:
                return self._error("Перевірте попередню покупку й оновіть кошик.",
                                   HTTPStatus.CONFLICT)
            except (_RaceLost, sqlite3.IntegrityError):
                return self._error("Не вистачає монет або річ уже куплено.",
                                   HTTPStatus.CONFLICT)
            self._send_json({"ok": True, "replay": replay, "balance": coin_balance(conn, uid),
                             "owned": [v for f, v in owned_items(conn, uid) & runway.PIECES]})
        finally:
            conn.close()

    def action_buy_item(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        destination = "/shop"
        if field in ITEM_FIELDS and value in ITEM_RARITY[field]:
            destination += "?piece=" + quote(value)
            number = runway.look_for(value, data.get("runway"))
            if number:
                destination += "&look=" + str(number)
        rarity = ITEM_RARITY.get(field, {}).get(value)
        other = {"decor": WORLD_DECOR, "pet_outfit": PET_SHOP}.get(field, {}).get(value)
        if not other and rarity not in SHOP_PRICES:
            conn.close()
            return self._error("Цю річ не продають у магазині.",
                               HTTPStatus.BAD_REQUEST)
        price = other[2] if other else SHOP_PRICES[rarity]
        if other and ("total" not in data or not data.get("idem")):
            conn.close()
            return self._error("Підтвердьте ціну речі.", HTTPStatus.BAD_REQUEST)
        if "total" in data and str(data["total"]) != str(price):
            conn.close()
            return self._error("Ціна змінилася. Оновіть сторінку.", HTTPStatus.CONFLICT)
        if not other and field not in ITEM_FIELDS:
            conn.close()
            return self._error("Цієї речі немає у каталозі.", HTTPStatus.BAD_REQUEST)
        # Route totals only increase. Check before claiming the receipt so a
        # failed attempt neither consumes the payment key nor debits the wallet.
        required = PET_PRODUCTS.get(value, {}).get("routes", 0) if field == "pet_outfit" else 0
        if required:
            row = conn.execute("SELECT routes FROM world_journey WHERE user_id=?", (user["id"],)).fetchone()
            if not row or row["routes"] < required:
                conn.close()
                return self._error(f"Спершу завершіть {required} кіл маршруту.", HTTPStatus.BAD_REQUEST)
        label = other[0] if other else dict(AVATAR_OPTIONS[field])[value]
        receipt = json.dumps({"field": field, "value": value, "price": price})
        replay = False
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data, receipt=receipt)
                if (field, value) in owned_items(conn, user["id"]):
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE wallets SET balance = balance - ?"
                    " WHERE user_id = ? AND balance >= ?",
                    (price, user["id"], price))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO inventory (user_id, field, value, source,"
                    " acquired_at) VALUES (?, ?, ?, 'shop', ?)",
                    (user["id"], field, value, now_iso()))
                if field == "pet_outfit":
                    # A pre-upgrade route selection must not equip itself the
                    # instant its owner buys that look. Wearing is a separate action.
                    pet, look = value.split(":", 1)
                    conn.execute("DELETE FROM world_pet_goals WHERE user_id=? AND pet=? AND outfit=?",
                                 (user["id"], pet, look))
                    conn.execute(
                        "UPDATE world_pet_wear SET outfit=?,revision=revision+1 "
                        "WHERE user_id=? AND pet=? AND outfit=?",
                        (PET_WARDROBES[pet][0]["id"], user["id"], pet, look))
                conn.execute(
                    "INSERT INTO coin_transactions (user_id, amount, reason,"
                    " created_at) VALUES (?, ?, 'shop', ?)",
                    (user["id"], -price, now_iso()))
        except _IdemConflict:
            conn.close()
            return self._error("Перевірте попередню покупку й оновіть кошик.",
                               HTTPStatus.CONFLICT)
        except _IdemReplay:
            # A receipt for a subsequently gifted item cannot unlock it again.
            if (field, value) not in owned_items(conn, user["id"]):
                conn.close()
                return self._error("Річ уже передано. Оновіть гардероб.", HTTPStatus.CONFLICT)
            replay = True
        except (_RaceLost, sqlite3.IntegrityError):
            already_owned = (field, value) in owned_items(conn, user["id"])
            balance = coin_balance(conn, user["id"])
            conn.close()
            if already_owned:
                return self._error("Ця річ уже у вашій колекції.", HTTPStatus.BAD_REQUEST)
            if balance < price:
                return self._error(
                    f"Не вистачає монет: треба {price}, у вас {balance}. "
                    "Заробляйте активністю та місіями.",
                    HTTPStatus.BAD_REQUEST)
            return self._error("Оновіть гардероб і повторіть спробу.", HTTPStatus.CONFLICT)
        new_balance = coin_balance(conn, user["id"])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "item": label, "price": price,
                             "balance": new_balance, "replay": replay})
        else:
            self._redirect(destination)


    def action_migrate_preview(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        raw = str(data.get("archive") or "")
        if str(data.get("own_archive") or "") not in ("1", "true", "on") \
                or len(raw) > 200000:
            conn.close()
            return self._error("Підтвердьте, що це ваш архів (до 200 КБ).",
                               HTTPStatus.BAD_REQUEST)
        try:
            names, posts = self._parse_archive(raw)
        except (ValueError, TypeError):
            conn.close()
            return self._error("Не вдалося прочитати JSON архіву.",
                               HTTPStatus.BAD_REQUEST)
        people = []
        for name in names:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                " AND id != ? AND age_band = '18+'"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))",
                (name, user["id"], user["id"], user["id"])).fetchone()
            if row is not None:
                people.append(row)
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True,
                "people": [u["username"] for u in people],
                "posts": len(posts)})
        self.page_migrate({"people": people, "posts": posts, "raw": raw})

    def action_migrate_import(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        raw = str(data.get("archive") or "")
        try:
            _names, posts = self._parse_archive(raw)
        except (ValueError, TypeError):
            conn.close()
            return self._error("Не вдалося прочитати JSON архіву.",
                               HTTPStatus.BAD_REQUEST)
        selected = data.get("follow")
        if isinstance(selected, str):
            selected = [selected]
        selected = [str(x) for x in (selected or [])][:500]
        followed = requested = imported = 0
        with conn:
            for name in selected:
                target = conn.execute(
                    "SELECT * FROM users WHERE username = ? COLLATE NOCASE"
                    " AND id != ?", (name, user["id"])).fetchone()
                if target is None or (target["age_band"] == "18+") != \
                        (user["age_band"] == "18+") or self._block_between(
                        conn, user["id"], target["id"]):
                    continue
                if target["is_private"]:
                    cur = conn.execute(
                        "INSERT OR IGNORE INTO follow_requests"
                        " (requester_id, target_id, created_at) VALUES (?, ?, ?)",
                        (user["id"], target["id"], now_iso()))
                    requested += cur.rowcount
                else:
                    cur = conn.execute(
                        "INSERT OR IGNORE INTO follows"
                        " (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                        (user["id"], target["id"], now_iso()))
                    if cur.rowcount:
                        followed += 1
                        self._notify(conn, target["id"], user["id"], "follow")
            if str(data.get("import_posts") or "") in ("1", "true", "on"):
                for body in posts:
                    exists = conn.execute(
                        "SELECT 1 FROM posts WHERE author_id = ? AND body = ?",
                        (user["id"], body)).fetchone()
                    if exists:
                        continue
                    risk = moderation.classify_text(body)
                    held = 1 if risk["action"] == "hold" else 0
                    cur = conn.execute(
                        "INSERT INTO posts (author_id, body, held, held_reason,"
                        " created_at) VALUES (?, ?, ?, ?, ?)",
                        (user["id"], body, held,
                         f"score={risk['score']}" if held else "", now_iso()))
                    if not held:
                        for tag in extract_hashtags(body):
                            conn.execute(
                                "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                                " VALUES (?, ?)", (cur.lastrowid, tag))
                    imported += 1
        conn.close()
        if self._wants_json():
            return self._send_json({"ok": True, "followed": followed,
                "requested": requested, "imported_posts": imported})
        self._redirect(f"/profile/{quote(user['username'])}")

    def action_create_ai_character(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        username = str(data.get("username") or "").strip()
        display_name = strip_bidi(str(data.get("display_name") or "")).strip()
        disclosure = str(data.get("ai_disclosure") or "").strip()
        if user["is_ai"] or user["age_band"] != "18+":
            conn.close()
            return self._error("ШІ-персонажів створюють лише дорослі люди.",
                               HTTPStatus.FORBIDDEN)
        if not USERNAME_RE.fullmatch(username) or username.lower() in RESERVED_USERNAMES:
            conn.close()
            return self._error("Некоректне або зарезервоване ім'я користувача.",
                               HTTPStatus.BAD_REQUEST)
        if not display_name or len(display_name) > LIMITS["display_name"] \
                or not 10 <= len(disclosure) <= 300 \
                or str(data.get("no_impersonation") or "") not in ("1", "true", "on"):
            conn.close()
            return self._error(
                "Потрібні ім'я, розкриття 10–300 символів і підтвердження, "
                "що це не імітація реальної особи.", HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) AS c FROM users WHERE is_ai = 1 AND ai_owner_id = ?",
            (user["id"],)).fetchone()["c"]
        if count >= 3:
            conn.close()
            return self._error("Щонайбільше 3 ШІ-персонажі на власника.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO users (username, display_name, bio, password_hash,"
                    " age_band, is_private, rules_accepted_at, is_ai, ai_owner_id,"
                    " ai_disclosure, created_at) VALUES (?, ?, ?, ?, '18+', 0, ?,"
                    " 1, ?, ?, ?)",
                    (username, display_name,
                     f"ШІ-персонаж. {disclosure}",
                     hash_password(secrets.token_urlsafe(48)),
                     now_iso(), user["id"], disclosure, now_iso()))
                conn.execute(
                    "INSERT OR IGNORE INTO user_prefs (user_id) VALUES (?)",
                    (cursor.lastrowid,))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Це ім'я користувача вже зайняте.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": cursor.lastrowid, "is_ai": True},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/ai")

    def action_ai_character(self, character_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        char = conn.execute(
            "SELECT * FROM users WHERE id = ? AND is_ai = 1 AND ai_owner_id = ?",
            (character_id, user["id"])).fetchone()
        if char is None or user["age_band"] != "18+":
            conn.close()
            return self._error("ШІ-персонажа не знайдено.", HTTPStatus.NOT_FOUND)
        if action == "toggle":
            with conn:
                conn.execute(
                    "UPDATE users SET ai_active = 1 - ai_active WHERE id = ?",
                    (character_id,))
                if char["ai_active"]:
                    conn.execute(
                        "UPDATE live_sessions SET ended_at = ? WHERE host_id = ?"
                        " AND ended_at IS NULL", (now_iso(), character_id))
            conn.close()
            return self._redirect("/ai") if not self._wants_json() else \
                self._send_json({"ok": True, "ai_active": 1 - char["ai_active"]})
        if not char["ai_active"]:
            conn.close()
            return self._error("ШІ-персонажа вимкнено власником.",
                               HTTPStatus.FORBIDDEN)
        if action == "post":
            body = str(data.get("body") or "").strip()
            if not body or len(body) > LIMITS["post"]:
                conn.close()
                return self._error("Допис: від 1 до "
                                   f"{LIMITS['post']} символів.",
                                   HTTPStatus.BAD_REQUEST)
            risk = moderation.classify_text(body)
            held = 1 if risk["action"] == "hold" else 0
            with conn:
                cursor = conn.execute(
                    "INSERT INTO posts (author_id, body, held, held_reason,"
                    " ai_generated, created_at) VALUES (?, ?, ?, ?, 1, ?)",
                    (character_id, body, held,
                     f"score={risk['score']}" if held else "", now_iso()))
                if not held:
                    for tag in extract_hashtags(body):
                        conn.execute(
                            "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                            " VALUES (?, ?)", (cursor.lastrowid, tag))
            conn.close()
            if self._wants_json():
                return self._send_json(
                    {"ok": True, "id": cursor.lastrowid, "ai_generated": True},
                    HTTPStatus.CREATED)
            return self._redirect(f"/profile/{quote(char['username'])}")
        # live
        title = str(data.get("title") or "").strip()[:80]
        with conn:
            conn.execute(
                "UPDATE live_sessions SET ended_at = ? WHERE host_id = ?"
                " AND ended_at IS NULL", (now_iso(), character_id))
            cursor = conn.execute(
                "INSERT INTO live_sessions (host_id, title, is_ai, started_at)"
                " VALUES (?, ?, 1, ?)", (character_id, title, now_iso()))
        conn.close()
        if self._wants_json():
            return self._send_json(
                {"ok": True, "id": cursor.lastrowid, "is_ai": True},
                HTTPStatus.CREATED)
        return self._redirect(f"/live/{quote(char['username'])}")






    def action_start_call(self) -> None:
        """Дзвінок 1-на-1: лише взаємні підписники, без незнайомців.

        Неповнолітнім — теж лише взаємні (дорослий незнайомець не
        додзвониться), блокування діє, антиспам: 5 дзвінків/10 хв,
        один активний дзвінок на людину.
        """
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        mode = str(data.get("mode") or "audio")
        if mode not in ("audio", "video", "avatar"):
            mode = "audio"
        name = str(data.get("to") or "").strip().lstrip("@")
        callee = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (name,)).fetchone()
        if callee is None or callee["id"] == user["id"] or callee["is_ai"] \
                or user["is_ai"]:
            conn.close()
            return self._error("Абонента не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], callee["id"]):
            conn.close()
            return self._error("Дзвінок недоступний.", HTTPStatus.FORBIDDEN)
        if {callee["age_band"], user["age_band"]} == {"18+", "13-15"}:
            conn.close()
            return self._error(
                "Дзвінки дорослого дитині 13–15 років недоступні.",
                HTTPStatus.FORBIDDEN)
        if not self._mutual_followers(conn, user["id"], callee["id"]):
            conn.close()
            return self._error(
                "Дзвонити можна лише взаємним підписникам.",
                HTTPStatus.FORBIDDEN)
        recent = (datetime.now(timezone.utc)
                  - timedelta(minutes=10)).isoformat(timespec="seconds")
        attempts = conn.execute(
            "SELECT COUNT(*) FROM calls WHERE caller_id = ?"
            " AND created_at >= ?", (user["id"], recent)).fetchone()[0]
        if attempts >= 5:
            conn.close()
            return self._error("Забагато дзвінків. Зачекайте трохи.",
                               HTTPStatus.TOO_MANY_REQUESTS,
                               [("Retry-After", "600")])
        busy = conn.execute(
            "SELECT 1 FROM calls WHERE status IN ('ringing', 'accepted')"
            " AND (caller_id IN (?, ?) OR callee_id IN (?, ?)) LIMIT 1",
            (user["id"], callee["id"], user["id"], callee["id"])).fetchone()
        if busy:
            conn.close()
            return self._error("Лінія зайнята.", HTTPStatus.CONFLICT)
        with conn:
            cur = conn.execute(
                "INSERT INTO calls (caller_id, callee_id, mode, created_at)"
                " VALUES (?, ?, ?, ?)",
                (user["id"], callee["id"], mode, now_iso()))
            call_id = cur.lastrowid
        conn.close()
        self.server.wakeups.notify(callee["id"], b"r")
        self._send_json({"ok": True, "id": call_id, "mode": mode,
                         "status": "ringing"}, HTTPStatus.CREATED)

    def action_radio_library(self, moderate="") -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            if moderate and (not user["is_admin"] or "api_token_id" in user.keys()):
                return self._error("Доступ лише для модераторів.", HTTPStatus.FORBIDDEN)
            with immediate(conn):
                if moderate == "approve":
                    if data.get("reviewed") != "1":
                        raise ValueError
                    radio_library.approve(conn, data.get("id"), user["id"])
                elif moderate == "remove":
                    radio_library.withdraw_approved(conn, data.get("id"))
                elif moderate == "dismiss":
                    radio_library.dismiss(conn, data.get("id"))
                else:
                    result = radio_library.change(conn, user["id"], data)
        except ValueError:
            if moderate and not self._wants_json():
                return self._error("Перевір назву, пряме HTTPS-посилання, дублікати та ліміт станцій.",
                                   HTTPStatus.BAD_REQUEST)
            return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
        except LookupError:
            return self._send_json({"ok": False}, HTTPStatus.NOT_FOUND)
        finally:
            conn.close()
        if moderate:
            return self._redirect("/moderation")
        self._send_json(result)





    def action_call(self, call_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        call = self._call_row(conn, call_id, user["id"])
        if call is None:
            conn.close()
            return self._error("Дзвінок не знайдено.", HTTPStatus.NOT_FOUND)
        other_id = (call["callee_id"] if call["caller_id"] == user["id"]
                    else call["caller_id"])
        if self._block_between(conn, user["id"], other_id):
            with conn:
                conn.execute(
                    "UPDATE calls SET status = 'ended', ended_at = ?"
                    " WHERE id = ?", (now_iso(), call_id))
            conn.close()
            return self._error("Дзвінок недоступний.", HTTPStatus.FORBIDDEN)
        if action == "signal":
            kind = str(data.get("kind") or "")
            payload = data.get("payload")
            if kind not in ("offer", "answer", "ice") or payload is None \
                    or call["status"] != "accepted":
                conn.close()
                return self._error("Некоректний сигнал дзвінка.",
                                   HTTPStatus.BAD_REQUEST)
            payload_text = json.dumps(payload)
            if len(payload_text) > 20000:
                conn.close()
                return self._error("Сигнал завеликий.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            with conn:
                cur = conn.execute(
                    "INSERT INTO webrtc_signals (sender_id, recipient_id,"
                    " kind, payload, call_id, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (user["id"], other_id, kind, payload_text, call_id,
                     now_iso()))
                signal_id = cur.lastrowid
            conn.close()
            self.server.wakeups.notify(other_id, b"s")
            return self._send_json({"ok": True, "id": signal_id},
                                   HTTPStatus.CREATED)
        if action in ("accept", "decline") and (
                call["callee_id"] != user["id"]
                or call["status"] != "ringing"):
            conn.close()
            return self._error("Дія з дзвінком недоступна.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            if action == "accept":
                conn.execute(
                    "UPDATE calls SET status = 'accepted', answered_at = ?"
                    " WHERE id = ?", (now_iso(), call_id))
                status = "accepted"
            elif action == "decline":
                conn.execute(
                    "UPDATE calls SET status = 'declined', ended_at = ?"
                    " WHERE id = ?", (now_iso(), call_id))
                status = "declined"
            else:  # end
                conn.execute(
                    "UPDATE calls SET status = 'ended', ended_at = ?"
                    " WHERE id = ? AND status IN ('ringing', 'accepted')",
                    (now_iso(), call_id))
                status = "ended"
        conn.close()
        self.server.wakeups.notify(other_id, b"c")
        self._send_json({"ok": True, "id": call_id, "status": status})




    def action_toggle_reaction(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        emoji = str(data.get("emoji") or "")
        if emoji not in REACTION_EMOJIS:
            conn.close()
            return self._error("Невідома реакція.", HTTPStatus.BAD_REQUEST)
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Реакція недоступна.", HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT emoji FROM post_reactions"
            " WHERE user_id = ? AND post_id = ?",
            (user["id"], post_id)).fetchone()
        mine = None
        with conn:
            if existing is not None and existing["emoji"] == emoji:
                conn.execute(
                    "DELETE FROM post_reactions"
                    " WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
            else:
                conn.execute(
                    "INSERT INTO post_reactions"
                    " (user_id, post_id, emoji, created_at)"
                    " VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(user_id, post_id)"
                    " DO UPDATE SET emoji = excluded.emoji,"
                    " created_at = excluded.created_at",
                    (user["id"], post_id, emoji, now_iso()))
                mine = emoji
        counts = {row["emoji"]: row["c"] for row in conn.execute(
            "SELECT emoji, COUNT(*) AS c FROM post_reactions"
            " WHERE post_id = ? GROUP BY emoji", (post_id,))}
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "mine": mine, "counts": counts})
        else:
            self._back("/")


    def action_marketing_spend(self) -> None:
        """Оператор вручну записує фактичні витрати каналу (№71).

        Це облік для CAC, не платіж: гроші тут не рухаються.
        """
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Витрати записує лише оператор.",
                               HTTPStatus.FORBIDDEN)
        channel = pricing.normalize_acquisition_source(data.get("channel"))
        try:
            amount_cents = round(float(data.get("amount_usd") or 0) * 100)
            period_start = datetime.strptime(
                str(data.get("period_start") or ""), "%Y-%m-%d").date()
            period_end = datetime.strptime(
                str(data.get("period_end") or ""), "%Y-%m-%d").date()
        except (TypeError, ValueError):
            conn.close()
            return self._error("Перевірте суму й дати періоду.",
                               HTTPStatus.BAD_REQUEST)
        if channel == "unknown" or amount_cents < 0 \
                or amount_cents > 100_000_000 \
                or period_end < period_start:
            conn.close()
            return self._error("Перевірте канал, суму й період.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            cur = conn.execute(
                "INSERT INTO marketing_spend"
                " (channel, amount_cents, period_start, period_end, note,"
                " created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (channel, amount_cents, period_start.isoformat(),
                 period_end.isoformat(),
                 str(data.get("note") or "").strip()[:160],
                 user["id"], now_iso()))
            spend_id = cur.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": spend_id,
                             "channel": channel,
                             "amount_cents": amount_cents},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/owner/metrics")

    def action_toggle_bookmark(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        post = self._post_visible(conn, user["id"], post_id)
        if post is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], post["author_id"]):
            conn.close()
            return self._error("Цей допис недоступний.", HTTPStatus.FORBIDDEN)
        existing = conn.execute(
            "SELECT 1 FROM bookmarks WHERE user_id = ? AND post_id = ?",
            (user["id"], post_id)).fetchone()
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM bookmarks WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
                saved = False
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO bookmarks (user_id, post_id, created_at)"
                    " VALUES (?, ?, ?)", (user["id"], post_id, now_iso()))
                self._learn_interests(conn, user["id"], post_id, 1.0)
                record_event(conn, user["id"], "meaningful_action",
                             {"type": "save"},
                             f"meaningful:save:{user['id']}:{post_id}")
                saved = True
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "saved": saved})
        else:
            self._back("/saved")

    def action_poll_vote(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            option_id = int(data.get("option_id"))
        except (TypeError, ValueError):
            conn.close()
            return self._error("Варіант не знайдено.", HTTPStatus.NOT_FOUND)
        poll = conn.execute(
            "SELECT p.id, po.author_id FROM polls p"
            " JOIN posts po ON po.id = p.post_id WHERE p.post_id = ?",
            (post_id,)).fetchone()
        option = None
        if poll is not None:
            option = conn.execute(
                "SELECT id FROM poll_options WHERE id = ? AND poll_id = ?",
                (option_id, poll["id"])).fetchone()
        if poll is None or option is None or self._post_visible(
                conn, user["id"], post_id) is None:
            conn.close()
            return self._error("Опитування або варіант не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if self._block_between(conn, user["id"], poll["author_id"]):
            conn.close()
            return self._error("Це опитування недоступне.",
                               HTTPStatus.FORBIDDEN)
        with conn:
            conn.execute(
                "INSERT INTO poll_votes (poll_id, option_id, user_id, created_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(poll_id, user_id) DO UPDATE SET"
                " option_id = excluded.option_id,"
                " created_at = excluded.created_at",
                (poll["id"], option_id, user["id"], now_iso()))
        results = self._attach_polls(
            conn, [{"id": post_id}], user["id"])[post_id]
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "total": results["total"],
                             "my_vote": results["my_vote"],
                             "options": results["options"]})
        else:
            self._back("/")



    def action_plus_subscribe(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        active = conn.execute(
            "SELECT 1 FROM subscriptions WHERE user_id = ?"
            " AND status = 'active' AND renews_at > ?",
            (user["id"], now_iso())).fetchone()
        if active:
            conn.close()
            return self._error("Orysa+ уже активна.", HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                if conn.execute(
                        "SELECT 1 FROM subscriptions WHERE user_id = ?"
                        " AND status = 'active' AND renews_at > ?",
                        (user["id"], now_iso())).fetchone():
                    raise _RaceLost
                if not self._spend_coins(conn, user["id"],
                                         PLUS_PRICE_COINS, "orysa_plus"):
                    raise _RaceLost
                renews = (datetime.now(timezone.utc)
                          + timedelta(days=30)).isoformat(timespec="seconds")
                conn.execute(
                    "INSERT INTO subscriptions (user_id, plan, status,"
                    " price_coins, started_at, renews_at)"
                    " VALUES (?, 'orysa_plus', 'active', ?, ?, ?)",
                    (user["id"], PLUS_PRICE_COINS, now_iso(), renews))
                record_event(conn, user["id"], "subscription_started",
                             {"plan": "orysa_plus"})
        except _RaceLost:
            conn.close()
            return self._error(
                f"Не вистачає монет: Orysa+ коштує {PLUS_PRICE_COINS} "
                "зароблених монет (тестовий режим).",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "plan": "orysa_plus"},
                            HTTPStatus.CREATED)
        else:
            self._back("/pricing")

    def action_plus_cancel(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            conn.execute(
                "UPDATE subscriptions SET status = 'cancelled',"
                " cancelled_at = ? WHERE user_id = ? AND status = 'active'",
                (now_iso(), user["id"]))
            record_event(conn, user["id"], "subscription_cancelled",
                         {"plan": "orysa_plus"})
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "cancelled": True})
        else:
            self._back("/pricing")


    def action_2fa_setup(self) -> None:
        """Початок увімкнення TOTP: секрет ще не діє до підтвердження кодом."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not verify_password(str(data.get("password") or ""),
                               user["password_hash"]):
            conn.close()
            return self._error("Невірний пароль.", HTTPStatus.FORBIDDEN)
        if user["totp_enabled_at"]:
            conn.close()
            return self._error("2FA вже увімкнено.", HTTPStatus.BAD_REQUEST)
        secret = totp_secret_new()
        with conn:
            conn.execute(
                "UPDATE users SET totp_secret = ?, totp_last_counter = -1"
                " WHERE id = ?", (secret, user["id"]))
        conn.close()
        uri = (f"otpauth://totp/{quote(APP_NAME)}:{quote(user['username'])}"
               f"?secret={secret}&issuer={quote(APP_NAME)}&digits=6&period=30")
        if self._wants_json():
            self._send_json({"ok": True, "secret": secret,
                             "otpauth_uri": uri})
        else:
            self._send_html(self._page(
                "Двофакторна автентифікація",
                f"<h1>{icon('lock')} {self._p('Двофакторна автентифікація')}</h1>"
                "<section class=\"card\"><p>Додайте секрет у застосунок-"
                "автентифікатор (Google Authenticator, Aegis, 1Password),"
                " потім підтвердьте кодом у налаштуваннях. Секрет"
                " показується лише зараз:</p>"
                f"<p><code>{esc(secret)}</code></p>"
                f"<p class=\"muted\">{esc(uri)}</p>"
                "<p><a class=\"btn btn-primary\" href=\"/settings\">"
                "До налаштувань</a></p></section>", user))

    def action_2fa_confirm(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if user["totp_enabled_at"] or not user["totp_secret"]:
            conn.close()
            return self._error("Спочатку почніть налаштування 2FA.",
                               HTTPStatus.BAD_REQUEST)
        counter = totp_verify(user["totp_secret"],
                              str(data.get("code") or ""))
        if counter is None:
            conn.close()
            return self._error("Невірний код. Перевірте час на пристрої.",
                               HTTPStatus.BAD_REQUEST)
        recovery = [secrets.token_hex(5).upper() for _ in range(8)]
        with conn:
            conn.execute(
                "UPDATE users SET totp_enabled_at = ?,"
                " totp_last_counter = ? WHERE id = ?",
                (now_iso(), counter, user["id"]))
            conn.execute("DELETE FROM recovery_codes WHERE user_id = ?",
                         (user["id"],))
            conn.executemany(
                "INSERT INTO recovery_codes (user_id, code_hash, created_at)"
                " VALUES (?, ?, ?)",
                [(user["id"], _token_hash(code), now_iso())
                 for code in recovery])
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "recovery_codes": recovery})
        else:
            codes = "".join(f"<li><code>{esc(c)}</code></li>"
                            for c in recovery)
            self._send_html(self._page(
                "2FA увімкнено",
                f"<h1>{icon('check')} {self._p('2FA увімкнено')}</h1><section class=\"card\">"
                "<p>Збережіть резервні коди в безпечному місці — кожен"
                " діє один раз і більше не показується:</p>"
                f"<ul>{codes}</ul>"
                "<p><a class=\"btn btn-primary\" href=\"/settings\">"
                "До налаштувань</a></p></section>", user))

    def action_2fa_disable(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not verify_password(str(data.get("password") or ""),
                               user["password_hash"]):
            conn.close()
            return self._error("Невірний пароль.", HTTPStatus.FORBIDDEN)
        code = str(data.get("code") or "").strip()
        counter = totp_verify(user["totp_secret"], code,
                              user["totp_last_counter"])
        recovery_ok = conn.execute(
            "SELECT 1 FROM recovery_codes WHERE user_id = ?"
            " AND code_hash = ? AND used_at IS NULL",
            (user["id"], _token_hash(code.replace("-", "").upper()))
            ).fetchone() is not None if code else False
        if not user["totp_enabled_at"] or (counter is None
                                           and not recovery_ok):
            conn.close()
            return self._error("Потрібен дійсний код 2FA або резервний.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "UPDATE users SET totp_secret = '', totp_enabled_at = NULL,"
                " totp_last_counter = -1 WHERE id = ?", (user["id"],))
            conn.execute("DELETE FROM recovery_codes WHERE user_id = ?",
                         (user["id"],))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "disabled": True})
        else:
            self._redirect("/settings")


    def action_create_edition(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        creator_type = ("brand" if user["is_business"]
                        and user["business_verified"] else "ugc")
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        title = str(data.get("title") or "").strip()[:100]
        try:
            edition_size = int(data.get("edition_size"))
            price = int(data.get("price_coins"))
            royalty = int(data.get("royalty_percent") or 5)
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри видання.",
                               HTTPStatus.BAD_REQUEST)
        group_id = None
        community_share = 0
        if data.get("group_slug"):
            group = conn.execute(
                "SELECT g.id FROM groups g JOIN group_members gm"
                " ON gm.group_id = g.id AND gm.user_id = ?"
                " WHERE g.slug = ? AND gm.role IN ('owner', 'moderator')",
                (user["id"], str(data["group_slug"]).strip().lower())).fetchone()
            if group is None:
                conn.close()
                return self._error(
                    "Дроп спільноти створює її власник або модератор.",
                    HTTPStatus.FORBIDDEN)
            group_id = group["id"]
            try:
                community_share = int(data.get("community_share_percent") or 10)
            except (TypeError, ValueError):
                community_share = -1
            if not 0 <= community_share <= 50:
                conn.close()
                return self._error("Частка спільноти: 0–50%.",
                                   HTTPStatus.BAD_REQUEST)
        release_at = None
        if data.get("release_at"):
            try:
                release_dt = datetime.fromisoformat(
                    str(data["release_at"]).strip())
            except ValueError:
                conn.close()
                return self._error("Некоректна дата дропу.",
                                   HTTPStatus.BAD_REQUEST)
            if release_dt.tzinfo is None:
                release_dt = release_dt.replace(tzinfo=timezone.utc)
            release_at = release_dt.astimezone(timezone.utc).isoformat(
                timespec="seconds")
        if (field not in ITEM_RARITY or value not in ITEM_RARITY[field]
                or not title or not 1 <= edition_size <= 100000
                or not 1 <= price <= 10_000_000
                or not 0 <= royalty <= 30):
            conn.close()
            return self._error("Некоректні параметри видання.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            cursor = conn.execute(
                "INSERT INTO limited_editions (creator_id, field, value,"
                " title, edition_size, price_coins, royalty_percent,"
                " creator_type, group_id, community_share_percent,"
                " release_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], field, value, title, edition_size, price,
                 royalty, creator_type, group_id, community_share,
                 release_at, now_iso()))
        edition_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": edition_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_drop_waitlist(self, edition_id: int) -> None:
        """Список очікування дропу: чесний сигнал попиту бренду,
        без таймерів тиску; повторний тап — вихід зі списку."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        edition = conn.execute(
            f"SELECT id FROM limited_editions WHERE id = ? AND {_ACTIVE_ITEM}",
            (edition_id,)).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        with conn:
            cur = conn.execute(
                "DELETE FROM drop_waitlist WHERE edition_id = ? AND user_id = ?",
                (edition_id, user["id"]))
            if cur.rowcount == 0:
                conn.execute(
                    "INSERT INTO drop_waitlist (edition_id, user_id, created_at)"
                    " VALUES (?, ?, ?)", (edition_id, user["id"], now_iso()))
        conn.close()
        self._back("/marketplace")


    def action_buy_edition(self, edition_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if self._idem_seen(conn, user["id"], data):
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect("/marketplace")
        edition = conn.execute(
            f"SELECT * FROM limited_editions WHERE id = ? AND {_ACTIVE_ITEM}",
            (edition_id,)).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        if edition["release_at"] and edition["release_at"] > now_iso():
            conn.close()
            return self._error(
                f"Дроп відкриється {format_datetime(edition['release_at'])}."
                " Тираж і умови вже відкриті — жодного тиску.",
                HTTPStatus.BAD_REQUEST)
        if edition["group_id"]:
            member = conn.execute(
                "SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?",
                (edition["group_id"], user["id"])).fetchone()
            if member is None:
                conn.close()
                return self._error(
                    "Цей дроп — лише для учасників спільноти.",
                    HTTPStatus.FORBIDDEN)
        if edition["creator_id"] == user["id"]:
            conn.close()
            return self._error("Не можна купити власне видання.",
                               HTTPStatus.BAD_REQUEST)
        owned = conn.execute(
            "SELECT COUNT(*) FROM edition_items"
            " WHERE edition_id = ? AND owner_id = ?",
            (edition_id, user["id"])).fetchone()[0]
        if owned >= edition["limit_per_user"]:
            conn.close()
            return self._error(
                "Ліміт на руки в цьому дропі вичерпано.",
                HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                self._idem_claim(conn, user["id"], data)
                owned_now = conn.execute(
                    "SELECT COUNT(*) FROM edition_items"
                    " WHERE edition_id = ? AND owner_id = ?",
                    (edition_id, user["id"])).fetchone()[0]
                if owned_now >= edition["limit_per_user"]:
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE limited_editions SET minted = minted + 1"
                    " WHERE id = ? AND minted < edition_size",
                    (edition_id,))
                if cursor.rowcount != 1:
                    raise _RaceLost
                serial = conn.execute(
                    "SELECT minted FROM limited_editions WHERE id = ?",
                    (edition_id,)).fetchone()[0]
                if not self._spend_coins(conn, user["id"],
                                         edition["price_coins"],
                                         "limited_edition"):
                    raise _RaceLost
                authenticity_code = self._authenticity_code()
                cursor = conn.execute(
                    "INSERT INTO edition_items (edition_id, serial,"
                    " owner_id, price_paid, acquired_at, authenticity_hash)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (edition_id, serial, user["id"],
                     edition["price_coins"], now_iso(),
                     _token_hash(authenticity_code)))
                item_id = cursor.lastrowid
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, ?, 'mint', ?)",
                    (item_id, edition["creator_id"], user["id"],
                     edition["price_coins"], now_iso()))
                # Комісія первинного дропу: бренди 15%, UGC 20%.
                commission_rate = (15 if edition["creator_type"] == "brand"
                                   else 20)
                creator_share = recipient_split(
                    edition["price_coins"], commission_rate)[0]
                community_coins = 0
                if edition["group_id"] and edition["community_share_percent"]:
                    community_coins = fee_share(
                        creator_share, edition["community_share_percent"])
                    owner = conn.execute(
                        "SELECT g.owner_id FROM groups g"
                        " JOIN users u ON u.id = g.owner_id"
                        " WHERE g.id = ? AND u.age_band = '18+'"
                        " AND u.is_ai = 0",
                        (edition["group_id"],)).fetchone()
                    if owner is None:
                        community_coins = 0
                    if owner is not None and community_coins:
                        self._credit_coins(conn, owner["owner_id"],
                                           community_coins, "community_drop")
                self._credit_coins(conn, edition["creator_id"],
                                   creator_share - community_coins,
                                   "edition_sale")
                self._ledger_platform(
                    conn, ("edition_platform"
                           if edition["creator_type"] == "brand"
                           else "ugc_platform"),
                    edition["price_coins"] - creator_share, user["id"],
                    edition["creator_id"], edition_id)
                grant_items(conn, user["id"],
                            [(edition["field"], edition["value"])],
                            "limited_edition")
                self._emit_webhook(conn, edition["creator_id"], "edition.sale", {
                    "edition_id": edition_id, "item_id": item_id,
                    "serial": serial, "price_coins": edition["price_coins"],
                    "buyer": user["username"]})
        except _IdemReplay:
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "replay": True})
            return self._redirect("/marketplace")
        except _RaceLost:
            conn.close()
            return self._error(
                "Тираж вичерпано або не вистачає монет.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "item_id": item_id,
                             "serial": serial,
                             "authenticity_code": authenticity_code,
                             "verify_url": f"/verify/item/{item_id}"},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_list_item(self, item_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        item = conn.execute(
            "SELECT * FROM edition_items WHERE id = ? AND owner_id = ?",
            (item_id, user["id"])).fetchone()
        if item is None:
            conn.close()
            return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
        try:
            price = int(data.get("price_coins"))
        except (TypeError, ValueError):
            price = 0
        if not 1 <= price <= 10_000_000:
            conn.close()
            return self._error("Ціна: 1–10 000 000 монет.",
                               HTTPStatus.BAD_REQUEST)
        edition = conn.execute(
            "SELECT resale_cooldown_hours FROM limited_editions"
            f" WHERE id = ? AND {_ACTIVE_ITEM}", (item["edition_id"],)).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.", HTTPStatus.NOT_FOUND)
        cooldown = edition["resale_cooldown_hours"]
        try:
            acquired = datetime.fromisoformat(item["acquired_at"])
            if acquired.tzinfo is None:
                acquired = acquired.replace(tzinfo=timezone.utc)
        except ValueError:
            acquired = datetime.now(timezone.utc)
        if datetime.now(timezone.utc) < acquired + timedelta(
                hours=cooldown):
            conn.close()
            return self._error(
                f"Період охолодження перепродажу: {cooldown} год "
                "від купівлі.", HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO marketplace_listings (item_id, seller_id,"
                    " price_coins, created_at) VALUES (?, ?, ?, ?)",
                    (item_id, user["id"], price, now_iso()))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Річ уже виставлено на продаж.",
                               HTTPStatus.BAD_REQUEST)
        listing_id = cursor.lastrowid
        cutoff = (datetime.now(timezone.utc)
                  - timedelta(days=1)).isoformat(timespec="seconds")
        watchers = conn.execute(
            "SELECT user_id FROM edition_watchlist WHERE edition_id = ?"
            " AND user_id != ?"
            " AND (last_alert_at IS NULL OR last_alert_at < ?)",
            (item["edition_id"], user["id"], cutoff)).fetchall()
        with conn:
            for w in watchers:
                self._notify(conn, w["user_id"], user["id"], "watch")
                conn.execute(
                    "UPDATE edition_watchlist SET last_alert_at = ?"
                    " WHERE edition_id = ? AND user_id = ?",
                    (now_iso(), item["edition_id"], w["user_id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": listing_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_buy_listing(self, listing_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        listing = conn.execute(
            "SELECT l.*, i.edition_id, e.creator_id, e.royalty_percent,"
            " e.field, e.value FROM marketplace_listings l"
            " JOIN edition_items i ON i.id = l.item_id"
            " JOIN limited_editions e ON e.id = i.edition_id"
            f" WHERE l.id = ? AND l.status = 'active' AND {_ACTIVE_EDITION}",
            (listing_id,)).fetchone()
        if listing is None:
            conn.close()
            return self._error("Лістинг не знайдено.", HTTPStatus.NOT_FOUND)
        if listing["seller_id"] == user["id"]:
            conn.close()
            return self._error("Не можна купити власну річ.",
                               HTTPStatus.BAD_REQUEST)
        if self._block_between(conn, user["id"], listing["seller_id"]):
            conn.close()
            return self._error("Купівля недоступна.", HTTPStatus.FORBIDDEN)
        price = listing["price_coins"]
        royalty = fee_share(price, listing["royalty_percent"])
        commission = fee_share(price, 5)  # Orysa 5%, округлення на користь продавця
        seller_share = price - royalty - commission
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_listings SET status = 'sold'"
                    " WHERE id = ? AND status = 'active'", (listing_id,))
                if cursor.rowcount != 1:
                    raise _RaceLost
                if not self._spend_coins(conn, user["id"], price,
                                         "marketplace_buy"):
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE edition_items SET owner_id = ?,"
                    " price_paid = ?, acquired_at = ?"
                    " WHERE id = ? AND owner_id = ?",
                    (user["id"], price, now_iso(), listing["item_id"],
                     listing["seller_id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, ?, 'resale', ?)",
                    (listing["item_id"], listing["seller_id"], user["id"],
                     price, now_iso()))
                self._credit_coins(conn, listing["seller_id"],
                                   seller_share, "marketplace_sale")
                self._credit_coins(conn, listing["creator_id"], royalty,
                                   "edition_royalty")
                self._ledger_platform(
                    conn, "resale_platform", commission, user["id"],
                    listing["seller_id"], listing_id)
                # Пряма купівля закриває всі відкриті пропозиції:
                # ескроу повертається одразу, не через 72 год.
                for offer in conn.execute(
                        "SELECT id, buyer_id, price_coins"
                        " FROM marketplace_offers WHERE listing_id = ?"
                        " AND status IN ('pending', 'countered')",
                        (listing_id,)).fetchall():
                    conn.execute(
                        "UPDATE marketplace_offers SET status = 'declined',"
                        " updated_at = ? WHERE id = ?",
                        (now_iso(), offer["id"]))
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"],
                                       "offer_refund", offer["id"])
                grant_items(conn, user["id"],
                            [(listing["field"], listing["value"])],
                            "marketplace")
                reconcile_resale(conn, listing)
        except _RaceLost:
            conn.close()
            return self._error("Лістинг уже продано або не вистачає монет.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "price": price,
                             "royalty": royalty,
                             "commission": commission,
                             "seller_share": seller_share})
        else:
            self._redirect("/marketplace")

    def action_cancel_listing(self, listing_id: int) -> None:
        """Продавець скасовує лот; ескроу пропозицій повертається."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_listings SET status = 'cancelled'"
                    " WHERE id = ? AND seller_id = ? AND status = 'active'",
                    (listing_id, user["id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                offers = conn.execute(
                    "SELECT id, buyer_id, price_coins"
                    " FROM marketplace_offers WHERE listing_id = ?"
                    " AND status IN ('pending', 'countered')",
                    (listing_id,)).fetchall()
                for offer in offers:
                    conn.execute(
                        "UPDATE marketplace_offers SET status = 'declined',"
                        " updated_at = ? WHERE id = ?",
                        (now_iso(), offer["id"]))
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"],
                                       "offer_refund", offer["id"])
        except _RaceLost:
            conn.close()
            return self._error("Активний лот не знайдено.",
                               HTTPStatus.NOT_FOUND)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "status": "cancelled"})
        else:
            self._redirect("/marketplace")

    # -- Пропозиції ціни (offer/counteroffer) з ескроу монет ---------------
    def action_make_offer(self, listing_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        self._expire_offers(conn)
        listing = conn.execute(
            "SELECT l.* FROM marketplace_listings l"
            " JOIN edition_items i ON i.id = l.item_id"
            " JOIN limited_editions e ON e.id = i.edition_id"
            f" WHERE l.id = ? AND l.status = 'active' AND {_ACTIVE_EDITION}",
            (listing_id,)).fetchone()
        if listing is None:
            conn.close()
            return self._error("Лістинг не знайдено.", HTTPStatus.NOT_FOUND)
        if listing["seller_id"] == user["id"]:
            conn.close()
            return self._error("Не можна пропонувати ціну за власну річ.",
                               HTTPStatus.BAD_REQUEST)
        blocked = conn.execute(
            "SELECT 1 FROM blocks WHERE (blocker_id = ? AND blocked_id = ?)"
            " OR (blocker_id = ? AND blocked_id = ?)",
            (user["id"], listing["seller_id"],
             listing["seller_id"], user["id"])).fetchone()
        if blocked:
            conn.close()
            return self._error("Пропозиція недоступна.", HTTPStatus.FORBIDDEN)
        try:
            price = int(data.get("price_coins"))
        except (TypeError, ValueError):
            price = 0
        floor = (listing["price_coins"] + 1) // 2
        if not floor <= price < listing["price_coins"]:
            conn.close()
            return self._error(
                f"Пропозиція: від {floor} до "
                f"{listing['price_coins'] - 1} монет (нижче — спам,"
                " за повну ціну просто купіть).", HTTPStatus.BAD_REQUEST)
        open_count = conn.execute(
            "SELECT COUNT(*) FROM marketplace_offers WHERE buyer_id = ?"
            " AND status IN ('pending', 'countered')",
            (user["id"],)).fetchone()[0]
        if open_count >= 10:
            conn.close()
            return self._error(
                "Забагато відкритих пропозицій (максимум 10).",
                HTTPStatus.BAD_REQUEST)
        expires = (datetime.now(timezone.utc)
                   + timedelta(hours=72)).isoformat(timespec="seconds")
        try:
            with immediate(conn):
                # Переперевірка в транзакції: гонка з cancel/buy не
                # заморозить ескроу на мертвому лоті (audit-sec2 P1).
                fresh = conn.execute(
                    "SELECT * FROM marketplace_listings"
                    " WHERE id = ? AND status = 'active'",
                    (listing_id,)).fetchone()
                if fresh is None or fresh["seller_id"] == user["id"] \
                        or not (fresh["price_coins"] + 1) // 2 <= price \
                        < fresh["price_coins"]:
                    raise _RaceLost
                open_now = conn.execute(
                    "SELECT COUNT(*) FROM marketplace_offers"
                    " WHERE buyer_id = ?"
                    " AND status IN ('pending', 'countered')",
                    (user["id"],)).fetchone()[0]
                if open_now >= 10:
                    raise _RaceLost
                # Ескроу: монети заморожуються до рішення продавця.
                if not self._spend_coins(conn, user["id"], price,
                                         "offer_escrow"):
                    raise _RaceLost
                cursor = conn.execute(
                    "INSERT INTO marketplace_offers (listing_id, buyer_id,"
                    " price_coins, expires_at, created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (listing_id, user["id"], price, expires,
                     now_iso(), now_iso()))
                offer_id = cursor.lastrowid
                conn.execute(
                    "UPDATE coin_transactions SET ref_id = ? WHERE id ="
                    " (SELECT MAX(id) FROM coin_transactions"
                    "  WHERE user_id = ? AND reason = 'offer_escrow'"
                    "  AND ref_id IS NULL)", (offer_id, user["id"]))
                self._notify(conn, listing["seller_id"], user["id"], "offer")
        except (sqlite3.IntegrityError, _RaceLost):
            conn.close()
            return self._error(
                "У вас уже є відкрита пропозиція на цю річ"
                " або не вистачає монет.", HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": offer_id,
                             "expires_at": expires}, HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_offer_decide(self, offer_id: int, decision: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        self._expire_offers(conn)
        offer = conn.execute(
            "SELECT o.*, l.seller_id, l.item_id, l.status AS listing_status,"
            " l.price_coins AS listing_price, i.edition_id,"
            " e.creator_id, e.royalty_percent, e.field, e.value"
            " FROM marketplace_offers o"
            " JOIN marketplace_listings l ON l.id = o.listing_id"
            " JOIN edition_items i ON i.id = l.item_id"
            " JOIN limited_editions e ON e.id = i.edition_id"
            " WHERE o.id = ?", (offer_id,)).fetchone()
        if offer is None:
            conn.close()
            return self._error("Пропозицію не знайдено.",
                               HTTPStatus.NOT_FOUND)
        is_seller = offer["seller_id"] == user["id"]
        is_buyer = offer["buyer_id"] == user["id"]
        if decision in ("accept", "counter") and (
                _retired_scene(offer) or self._block_between(conn, offer["seller_id"], offer["buyer_id"])):
            conn.close()
            return self._error("Пропозиція недоступна.",
                               HTTPStatus.FORBIDDEN)
        if decision == "withdraw":
            if not is_buyer or offer["status"] not in ("pending",
                                                       "countered"):
                conn.close()
                return self._error("Пропозиція недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'withdrawn',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), offer_id))
                if cursor.rowcount == 1:
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"], "offer_refund", offer_id)
            won = cursor.rowcount == 1
            conn.close()
            if not won:
                return self._error("Пропозицію вже змінено.",
                                   HTTPStatus.CONFLICT)
            return self._offer_reply({"ok": True, "status": "withdrawn"})
        if decision == "decline":
            # Продавець відхиляє pending; покупець відхиляє counter.
            allowed = (is_seller and offer["status"] == "pending") or \
                (is_buyer and offer["status"] == "countered")
            if not allowed:
                conn.close()
                return self._error("Пропозиція недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'declined',"
                    " updated_at = ? WHERE id = ?"
                    " AND status IN ('pending', 'countered')",
                    (now_iso(), offer_id))
                if cursor.rowcount == 1:
                    self._credit_coins(conn, offer["buyer_id"],
                                       offer["price_coins"], "offer_refund", offer_id)
                    self._notify(
                        conn,
                        offer["buyer_id"] if is_seller
                        else offer["seller_id"],
                        user["id"], "offer")
            won = cursor.rowcount == 1
            conn.close()
            if not won:
                return self._error("Пропозицію вже змінено.",
                                   HTTPStatus.CONFLICT)
            return self._offer_reply({"ok": True, "status": "declined"})
        if decision == "counter":
            if not is_seller or offer["status"] != "pending":
                conn.close()
                return self._error("Пропозиція недоступна.",
                                   HTTPStatus.BAD_REQUEST)
            try:
                counter = int(data.get("price_coins"))
            except (TypeError, ValueError):
                counter = 0
            if not offer["price_coins"] < counter < offer["listing_price"]:
                conn.close()
                return self._error(
                    "Зустрічна ціна має бути між пропозицією покупця"
                    " і ціною лістингу.", HTTPStatus.BAD_REQUEST)
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'countered',"
                    " counter_price = ?, updated_at = ? WHERE id = ?"
                    " AND status = 'pending'",
                    (counter, now_iso(), offer_id))
                if cursor.rowcount == 1:
                    self._notify(conn, offer["buyer_id"], user["id"],
                                 "offer")
            won = cursor.rowcount == 1
            conn.close()
            if not won:
                return self._error("Пропозицію вже змінено.",
                                   HTTPStatus.CONFLICT)
            return self._offer_reply({"ok": True, "status": "countered",
                                      "counter_price": counter})
        # accept: продавець приймає pending за price_coins; покупець
        # приймає countered за counter_price (різниця ескроу — доплата
        # або повернення в тій самій транзакції).
        expected_status = offer["status"]
        if is_seller and offer["status"] == "pending":
            final_price = offer["price_coins"]
        elif is_buyer and offer["status"] == "countered":
            final_price = offer["counter_price"]
        else:
            conn.close()
            return self._error("Пропозиція недоступна.",
                               HTTPStatus.BAD_REQUEST)
        royalty = fee_share(final_price, offer["royalty_percent"])
        commission = fee_share(final_price, 5)
        seller_share = final_price - royalty - commission
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE marketplace_listings SET status = 'sold'"
                    " WHERE id = ? AND status = 'active'",
                    (offer["listing_id"],))
                if cursor.rowcount != 1:
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE marketplace_offers SET status = 'accepted',"
                    " updated_at = ? WHERE id = ? AND status = ?",
                    (now_iso(), offer_id, expected_status))
                if cursor.rowcount != 1:
                    raise _RaceLost
                diff = final_price - offer["price_coins"]
                if diff > 0 and not self._spend_coins(
                        conn, offer["buyer_id"], diff, "offer_escrow"):
                    raise _RaceLost
                if diff < 0:
                    self._credit_coins(conn, offer["buyer_id"], -diff,
                                       "offer_refund", offer_id)
                # Інші відкриті пропозиції на цю річ — повернення ескроу.
                others = conn.execute(
                    "SELECT id, buyer_id, price_coins"
                    " FROM marketplace_offers WHERE listing_id = ?"
                    " AND id != ? AND status IN ('pending', 'countered')",
                    (offer["listing_id"], offer_id)).fetchall()
                for other in others:
                    conn.execute(
                        "UPDATE marketplace_offers SET status = 'declined',"
                        " updated_at = ? WHERE id = ?",
                        (now_iso(), other["id"]))
                    self._credit_coins(conn, other["buyer_id"],
                                       other["price_coins"], "offer_refund", other["id"])
                cursor = conn.execute(
                    "UPDATE edition_items SET owner_id = ?,"
                    " price_paid = ?, acquired_at = ? WHERE id = ?"
                    " AND owner_id = ?",
                    (offer["buyer_id"], final_price, now_iso(),
                     offer["item_id"], offer["seller_id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, ?, 'resale', ?)",
                    (offer["item_id"], offer["seller_id"],
                     offer["buyer_id"], final_price, now_iso()))
                self._credit_coins(conn, offer["seller_id"], seller_share,
                                   "marketplace_sale")
                self._ledger_platform(
                    conn, "resale_platform", commission,
                    offer["buyer_id"], offer["seller_id"],
                    offer["listing_id"])
                self._credit_coins(conn, offer["creator_id"], royalty,
                                   "edition_royalty")
                grant_items(conn, offer["buyer_id"],
                            [(offer["field"], offer["value"])],
                            "marketplace")
                reconcile_resale(conn, offer)
                self._notify(
                    conn,
                    offer["buyer_id"] if is_seller else offer["seller_id"],
                    user["id"], "offer")
        except _RaceLost:
            conn.close()
            return self._error(
                "Лістинг уже продано або не вистачає монет на різницю.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        return self._offer_reply({"ok": True, "status": "accepted",
                                  "price": final_price,
                                  "royalty": royalty,
                                  "commission": commission,
                                  "seller_share": seller_share})

    def action_submit_product(self) -> None:
        """Бренд подає фото реального продукту → 3D-скін на шаблоні слота."""
        files: dict = {}
        if (self.headers.get("Content-Type") or "").startswith(
                "multipart/form-data"):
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
        if not user["is_business"]:
            conn.close()
            return self._error(
                "Продукти подають бізнес-сторінки: увімкніть бізнес-профіль"
                " у налаштуваннях.", HTTPStatus.FORBIDDEN)
        if str(data.get("rights_confirmed") or "") not in ("1", "true", "on"):
            conn.close()
            return self._error(
                "Підтвердьте права на дизайн і товарний знак продукту.",
                HTTPStatus.BAD_REQUEST)
        slot = str(data.get("slot") or "")
        title = str(data.get("title") or "").strip()[:100]
        color = str(data.get("color") or "#22252a").strip()
        if slot not in SLOT_TEMPLATES or not title:
            conn.close()
            return self._error("Оберіть слот посадки й назву продукту.",
                               HTTPStatus.BAD_REQUEST)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            conn.close()
            return self._error("Колір — у форматі #rrggbb.",
                               HTTPStatus.BAD_REQUEST)
        try:
            edition_size = int(data.get("edition_size") or 100)
            price = int(data.get("price_coins") or 100)
            fit_data = json.loads(data["fit"]) if data.get("fit") else None
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри продукту.",
                               HTTPStatus.BAD_REQUEST)
        fit = validate_slot_fit(slot, fit_data)
        if fit is None or not 1 <= edition_size <= 100000 or price <= 0:
            conn.close()
            return self._error(
                "Посадка поза межами шаблону слота або некоректний тираж/ціна.",
                HTTPStatus.BAD_REQUEST)
        incoming = sum(len(files[f"photo{i}"][2]) for i in range(1, 9)
                       if files.get(f"photo{i}") is not None)
        guard = self._media_guard(conn, user, incoming)
        if guard:
            conn.close()
            return self._error(guard, HTTPStatus.INSUFFICIENT_STORAGE)
        photos: list[dict] = []
        saved: list[Path] = []
        upload_dir = Path(self.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        for index in range(1, 9):
            upload = files.get(f"photo{index}")
            if upload is None:
                continue
            _name, _type, payload = upload
            if len(payload) > MAX_IMAGE_BYTES:
                for path in saved:
                    path.unlink(missing_ok=True)
                conn.close()
                return self._error("Фото завелике.",
                                   HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            inspected = inspect_image(payload)
            if inspected is None:
                for path in saved:
                    path.unlink(missing_ok=True)
                conn.close()
                return self._error(
                    "Фото продукту: лише PNG/JPEG/GIF/WebP за сигнатурою.",
                    HTTPStatus.BAD_REQUEST)
            extension, _mime, width, height = inspected
            image_name = f"{secrets.token_hex(16)}.{extension}"
            path = upload_dir / image_name
            path.write_bytes(strip_media_metadata(payload, extension))
            saved.append(path)
            photos.append({"name": image_name, "width": width,
                           "height": height, "bytes": len(payload)})
        quality = product_photo_quality(slot, photos)
        status = "in_review" if quality["ready_for_review"] else "needs_photos"
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO product_submissions (brand_id, title, slot,"
                    " color, status, photos_json, quality_json, fit_json,"
                    " edition_size, price_coins, rights_confirmed,"
                    " created_at, updated_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                    (user["id"], title, slot, color, status,
                     json.dumps(photos), json.dumps(quality),
                     json.dumps(fit), edition_size, price,
                     now_iso(), now_iso()))
        except Exception:
            for path in saved:
                path.unlink(missing_ok=True)
            conn.close()
            raise
        submission_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json(
                {"ok": True, "id": submission_id, "status": status,
                 "quality": quality, "fit": fit,
                 "slot_template": SLOT_TEMPLATES[slot]["label"]},
                HTTPStatus.CREATED)
        else:
            self._redirect("/brand/products")


    def action_review_product(self, submission_id: int) -> None:
        """Модерація: approve публікує лімітований дроп, reject — з причиною."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Ревʼю продуктів — лише модерація.",
                               HTTPStatus.FORBIDDEN)
        decision = str(data.get("decision") or "")
        note = str(data.get("note") or "").strip()[:300]
        row = conn.execute(
            "SELECT * FROM product_submissions WHERE id = ?",
            (submission_id,)).fetchone()
        if row is None:
            conn.close()
            return self._error("Продукт не знайдено.", HTTPStatus.NOT_FOUND)
        if row["status"] not in ("in_review", "approved"):
            conn.close()
            return self._error(
                f"Продукт у стані {row['status']}: ревью недоступне.",
                HTTPStatus.BAD_REQUEST)
        if decision == "reject":
            if not note:
                conn.close()
                return self._error("Вкажіть причину відхилення.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                conn.execute(
                    "UPDATE product_submissions SET status = 'rejected',"
                    " review_note = ?, updated_at = ? WHERE id = ?",
                    (note, now_iso(), submission_id))
            conn.close()
            if self._wants_json():
                self._send_json({"ok": True, "status": "rejected"})
            else:
                self._redirect("/brand/products")
            return
        if decision != "approve":
            conn.close()
            return self._error("decision: approve або reject.",
                               HTTPStatus.BAD_REQUEST)
        template = SLOT_TEMPLATES[row["slot"]]
        with immediate(conn):
            cursor = conn.execute(
                "INSERT INTO limited_editions (creator_id, field, value,"
                " title, edition_size, price_coins, royalty_percent,"
                " creator_type, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, 5, 'brand', ?)",
                (row["brand_id"], template["field"], template["value"],
                 row["title"], row["edition_size"], row["price_coins"],
                 now_iso()))
            edition_id = cursor.lastrowid
            conn.execute(
                "UPDATE product_submissions SET status = 'published',"
                " edition_id = ?, review_note = ?, updated_at = ?"
                " WHERE id = ?", (edition_id, note, now_iso(), submission_id))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "status": "published",
                             "edition_id": edition_id}, HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    def action_rotate_authenticity(self, item_id: int) -> None:
        """Власник перевипускає код автентичності (старий перестає діяти)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        item = conn.execute(
            "SELECT id FROM edition_items WHERE id = ? AND owner_id = ?",
            (item_id, user["id"])).fetchone()
        if item is None:
            conn.close()
            return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
        code = self._authenticity_code()
        with conn:
            conn.execute(
                "UPDATE edition_items SET authenticity_hash = ? WHERE id = ?",
                (_token_hash(code), item_id))
        conn.close()
        self._send_json({"ok": True, "authenticity_code": code,
                         "verify_url": f"/verify/item/{item_id}"})

    def action_verify_item(self, item_id: int) -> None:
        data = self._read_body()
        code = str(data.get("code") or "").strip().upper()
        with connect(self.db_path) as conn:
            item = conn.execute(
                "SELECT authenticity_hash FROM edition_items WHERE id = ?",
                (item_id,)).fetchone()
        if item is None:
            return self._error("Річ не знайдено.", HTTPStatus.NOT_FOUND)
        genuine = bool(code and item["authenticity_hash"] and hmac.compare_digest(
            _token_hash(code), item["authenticity_hash"]))
        if self._wants_json():
            self._send_json({"ok": True, "genuine": genuine})
        else:
            verdict = (icon("check") + " Код справжній: річ належить власнику з реєстру."
                       if genuine else
                       icon("ban") + " Код не збігається з реєстром.")
            self._send_html(self._page(
                "Перевірка речі",
                f"<h1>{self._p('Перевірка автентичності')}</h1><p>{verdict}</p>"
                f'<p><a href="/verify/item/{item_id}">До реєстру речі</a></p>'))

    def action_create_partner_key(self) -> None:
        """Ключ створює лише вебсесія дорослого власника бренду;
        секрет (ory_pk_live_…) показується один раз, у базі — хеш."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if (self.headers.get("Authorization") or "").startswith("Bearer "):
            conn.close()
            return self._error(
                "Партнерські ключі створюють лише з вебсесії бренду.",
                HTTPStatus.FORBIDDEN)
        if not user["is_business"] or user["age_band"] != "18+":
            conn.close()
            return self._error("Кабінет бренду — для дорослих бізнес-сторінок.",
                               HTTPStatus.FORBIDDEN)
        name = str(data.get("name") or "").strip()[:60]
        raw_scopes = data.get("scopes") or ""
        if isinstance(raw_scopes, str):
            scopes = [sc.strip() for sc in raw_scopes.split(",")]
        else:
            scopes = [str(sc).strip() for sc in raw_scopes]
        # Вебформа: по одному checkbox на скоуп (parse_qs тримає
        # лише перше значення повторюваного імені поля).
        scopes += [sc for sc in PARTNER_SCOPES
                   if str(data.get(f"scope_{sc}") or "") in ("1", "on")]
        scopes = [sc for sc in dict.fromkeys(scopes) if sc in PARTNER_SCOPES]
        if not name or not scopes:
            conn.close()
            return self._error("Назва ключа й хоча б один скоуп зі списку.",
                               HTTPStatus.BAD_REQUEST)
        count = conn.execute(
            "SELECT COUNT(*) FROM partner_keys WHERE user_id = ?"
            " AND revoked_at IS NULL", (user["id"],)).fetchone()[0]
        if count >= 5:
            conn.close()
            return self._error("Максимум 5 активних партнерських ключів.",
                               HTTPStatus.BAD_REQUEST)
        secret = "ory_pk_live_" + secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=365)).isoformat(timespec="seconds")
        with conn:
            cursor = conn.execute(
                "INSERT INTO partner_keys (user_id, name, key_hash,"
                " key_prefix, scopes, expires_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], name, _token_hash(secret), secret[:18],
                 ",".join(scopes), expires, now_iso()))
        key_id = cursor.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": key_id, "key": secret,
                             "scopes": scopes, "expires_at": expires},
                            HTTPStatus.CREATED)
        else:
            self._send_html(self._page(
                "Партнерський ключ",
                f"<h1>{icon('key')} {self._p('Партнерський ключ створено')}</h1>"
                "<section class=\"card\">"
                "<p>Збережіть ключ зараз — він більше не показується:</p>"
                f"<p><code>{esc(secret)}</code></p>"
                f"<p class=\"muted\">Скоупи: {esc(', '.join(scopes))}</p>"
                "<p><a class=\"btn btn-primary\" href=\"/brand\">"
                "До кабінету бренду</a></p></section>", user))

    def action_revoke_partner_key(self, key_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        with conn:
            cursor = conn.execute(
                "UPDATE partner_keys SET revoked_at = ?"
                " WHERE id = ? AND user_id = ? AND revoked_at IS NULL",
                (now_iso(), key_id, user["id"]))
        conn.close()
        if cursor.rowcount != 1:
            return self._error("Ключ не знайдено.", HTTPStatus.NOT_FOUND)
        if self._wants_json():
            self._send_json({"ok": True, "revoked": True})
        else:
            self._redirect("/brand")


    def action_generate_codes(self, edition_id: int) -> None:
        """QR/NFC-коди в упаковку фізичного продукту (phygital)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        edition = conn.execute(
            "SELECT * FROM limited_editions WHERE id = ?"
            f" AND creator_id = ? AND {_ACTIVE_ITEM}", (edition_id, user["id"])).fetchone()
        if edition is None:
            conn.close()
            return self._error("Видання не знайдено.",
                               HTTPStatus.NOT_FOUND)
        try:
            count = int(data.get("count") or 10)
        except (TypeError, ValueError):
            count = 0
        if not 1 <= count <= 1000:
            conn.close()
            return self._error("Кількість кодів: 1–1000.",
                               HTTPStatus.BAD_REQUEST)
        codes = ["ORYSA-" + secrets.token_hex(6).upper()
                 for _ in range(count)]
        try:
            with immediate(conn):
                fresh = conn.execute(
                    "SELECT minted, edition_size FROM limited_editions"
                    " WHERE id = ?", (edition_id,)).fetchone()
                active_codes = conn.execute(
                    "SELECT COUNT(*) FROM phygital_codes"
                    " WHERE edition_id = ? AND redeemed_by IS NULL",
                    (edition_id,)).fetchone()[0]
                if (fresh["minted"] + active_codes + count
                        > fresh["edition_size"]):
                    raise _RaceLost
                conn.executemany(
                    "INSERT INTO phygital_codes (edition_id, code_hash,"
                    " created_at) VALUES (?, ?, ?)",
                    [(edition_id, _token_hash(code), now_iso())
                     for code in codes])
        except _RaceLost:
            conn.close()
            return self._error(
                "Кодів не може бути більше, ніж залишок тиражу.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "codes": codes},
                            HTTPStatus.CREATED)
        else:
            items = "".join(f"<li><code>{esc(c)}</code></li>"
                            for c in codes)
            self._send_html(self._page(
                "QR-коди",
                f"<h1>{self._p('QR-коди для упаковки')}</h1><section class=\"card\">"
                "<p>Кожен код один раз відкриває скін покупцю фізичного"
                " продукту. Коди показуються лише зараз:</p>"
                f"<ul>{items}</ul></section>", user))

    def action_redeem_phygital(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        code = str(data.get("code") or "").strip().upper()
        row = conn.execute(
            "SELECT c.*, e.field, e.value, e.creator_id"
            " FROM phygital_codes c"
            " JOIN limited_editions e ON e.id = c.edition_id"
            " WHERE c.code_hash = ?", (_token_hash(code),)).fetchone()
        if row is None or row["redeemed_by"] is not None or _retired_scene(row):
            conn.close()
            return self._error("Код недійсний або вже використаний.",
                               HTTPStatus.BAD_REQUEST)
        if row["creator_id"] == user["id"]:
            conn.close()
            return self._error("Творець не може погасити власний код.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                cursor = conn.execute(
                    "UPDATE phygital_codes SET redeemed_by = ?,"
                    " redeemed_at = ? WHERE id = ?"
                    " AND redeemed_by IS NULL",
                    (user["id"], now_iso(), row["id"]))
                if cursor.rowcount != 1:
                    raise _RaceLost
                cursor = conn.execute(
                    "UPDATE limited_editions SET minted = minted + 1"
                    " WHERE id = ? AND minted < edition_size",
                    (row["edition_id"],))
                if cursor.rowcount != 1:
                    raise _RaceLost
                serial = conn.execute(
                    "SELECT minted FROM limited_editions WHERE id = ?",
                    (row["edition_id"],)).fetchone()[0]
                authenticity_code = self._authenticity_code()
                cursor = conn.execute(
                    "INSERT INTO edition_items (edition_id, serial,"
                    " owner_id, price_paid, acquired_at, authenticity_hash)"
                    " VALUES (?, ?, ?, 0, ?, ?)",
                    (row["edition_id"], serial, user["id"], now_iso(),
                     _token_hash(authenticity_code)))
                item_id = cursor.lastrowid
                conn.execute(
                    "INSERT INTO ownership_history (item_id, from_user_id,"
                    " to_user_id, price_coins, kind, created_at)"
                    " VALUES (?, ?, ?, 0, 'mint', ?)",
                    (item_id, row["creator_id"], user["id"], now_iso()))
                grant_items(conn, user["id"],
                            [(row["field"], row["value"])], "phygital")
        except _RaceLost:
            conn.close()
            return self._error("Код уже використано або тираж вичерпано.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "item_id": item_id,
                             "serial": serial,
                             "authenticity_code": authenticity_code},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/marketplace")

    # -- UGC-дизайнери (№58) -------------------------------------------------
    # Дизайнер 18+ подає річ із підтвердженням прав; публікація лише
    # після модерації каталогу. Частка дизайнера 80% + роялті з
    # перепродажу; самовикуп і платний буст заборонені правилами ринку.

    def action_designer_submit(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        field = str(data.get("field") or "")
        value = str(data.get("value") or "")
        title = str(data.get("title") or "").strip()[:100]
        try:
            edition_size = int(data.get("edition_size"))
            price = int(data.get("price_coins"))
            royalty = int(data.get("royalty_percent") or 5)
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри речі.",
                               HTTPStatus.BAD_REQUEST)
        if data.get("rights_confirmed") != "1":
            conn.close()
            return self._error(
                "Підтвердьте, що це ваша власна робота.",
                HTTPStatus.BAD_REQUEST)
        if (field not in ITEM_RARITY or value not in ITEM_RARITY[field]
                or not title or not 1 <= edition_size <= 100000
                or not 1 <= price <= 10_000_000
                or not 0 <= royalty <= 30):
            conn.close()
            return self._error("Некоректні параметри речі.",
                               HTTPStatus.BAD_REQUEST)
        if moderation.classify_text(title)["action"] == "hold":
            conn.close()
            return self._error("Назва речі неприйнятна.",
                               HTTPStatus.BAD_REQUEST)
        design_hash = hashlib.sha256(
            f"{field}|{value}|{title.lower()}".encode()).hexdigest()
        copy = conn.execute(
            "SELECT designer_id FROM ugc_submissions"
            " WHERE design_hash = ? AND status IN ('pending', 'approved')"
            " AND designer_id <> ?", (design_hash, user["id"])).fetchone()
        if copy is not None:
            conn.close()
            return self._error(
                "Така річ уже подана іншим дизайнером.",
                HTTPStatus.CONFLICT)
        with conn:
            conn.execute(
                "INSERT INTO ugc_submissions (designer_id, field, value,"
                " title, edition_size, price_coins, royalty_percent,"
                " rights_confirmed, design_hash, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                (user["id"], field, value, title, edition_size, price,
                 royalty, design_hash, now_iso()))
        conn.close()
        self._redirect("/designer")

    def action_designer_review(self, submission_id: int,
                               decision: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Лише модератори каталогу.",
                               HTTPStatus.FORBIDDEN)
        submission = conn.execute(
            "SELECT * FROM ugc_submissions WHERE id = ?"
            " AND status = 'pending'", (submission_id,)).fetchone()
        if submission is None or (decision == "approve" and _retired_scene(submission)):
            conn.close()
            return self._error("Заявку не знайдено.", HTTPStatus.NOT_FOUND)
        note = str(data.get("note") or "").strip()[:200]
        with conn:
            if decision == "approve":
                cursor = conn.execute(
                    "INSERT INTO limited_editions (creator_id, field,"
                    " value, title, edition_size, price_coins,"
                    " royalty_percent, creator_type, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, 'ugc', ?)",
                    (submission["designer_id"], submission["field"],
                     submission["value"], submission["title"],
                     submission["edition_size"],
                     submission["price_coins"],
                     submission["royalty_percent"], now_iso()))
                conn.execute(
                    "UPDATE ugc_submissions SET status = 'approved',"
                    " edition_id = ?, review_note = ? WHERE id = ?",
                    (cursor.lastrowid, note, submission_id))
            else:
                conn.execute(
                    "UPDATE ugc_submissions SET status = 'rejected',"
                    " review_note = ? WHERE id = ?",
                    (note or "Не пройшла модерацію каталогу.",
                     submission_id))
        conn.close()
        self._redirect("/designer")






    def action_help_contact(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, viewer, data = ctx
        priority = str(data.get("priority") or "P2")
        if priority not in ("P0", "P1", "P2", "P3"):
            priority = "P2"
        subject = str(data.get("subject") or "").strip()[:120]
        body = str(data.get("body") or "").strip()[:2000]
        if not subject or not body:
            conn.close()
            return self._error("Заповніть тему й повідомлення.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute(
                "INSERT INTO support_tickets(user_id, priority, subject,"
                " body, created_at) VALUES (?, ?, ?, ?, ?)",
                (viewer["id"], priority, subject, body, now_iso()))
        conn.close()
        self._redirect("/help?sent=1")

