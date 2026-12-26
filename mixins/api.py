"""API methods extracted from SocialHandler."""

class ApiMixin:
    """Various API endpoints."""

    def api_oembed(self) -> None:
        """oEmbed (відкритий стандарт): зовнішні сайти вбудовують картку
        публічного дорослого профілю/допису без ключів і витрат.
        Приватні й неповнолітні ніколи не віддаються."""
        url = (self.query.get("url", [""])[0] or "").strip()
        path = urlparse(url).path if "://" in url else url
        m = re.fullmatch(r"/profile/([A-Za-z0-9_.-]+)", path)
        mp = re.fullmatch(r"/posts/(\d+)", path)
        with connect(self.db_path) as conn:
            if m:
                row = conn.execute(
                    "SELECT username, display_name FROM users"
                    " WHERE username = ? COLLATE NOCASE"
                    " AND is_private = 0 AND age_band = '18+'",
                    (m.group(1),)).fetchone()
                if row is None:
                    return self._error("Не знайдено.", HTTPStatus.NOT_FOUND)
                title = f"{row['display_name']} (@{row['username']}) · Orysa"
                author, author_url = row["display_name"], f"/profile/{row['username']}"
            elif mp:
                row = conn.execute(
                    "SELECT p.body, u.username, u.display_name FROM posts p"
                    " JOIN users u ON u.id = p.author_id"
                    " WHERE p.id = ? AND p.status = 'published'"
                    " AND p.held = 0 AND p.audience = 'public'"
                    " AND u.is_private = 0 AND u.age_band = '18+'"
                    " AND (p.group_id IS NULL OR EXISTS("
                    "SELECT 1 FROM groups gg WHERE gg.id = p.group_id"
                    " AND gg.privacy = 'public'))"
                    " AND (u.banned_until IS NULL OR u.banned_until <= ?)",
                    (int(mp.group(1)), now_iso())).fetchone()
                if row is None:
                    return self._error("Не знайдено.", HTTPStatus.NOT_FOUND)
                title = (row["body"] or "Допис в Orysa")[:120]
                author = row["display_name"]
                author_url = f"/profile/{row['username']}"
            else:
                return self._error("Непідтримуваний URL.",
                                   HTTPStatus.BAD_REQUEST)
        self._send_json({
            "version": "1.0", "type": "link", "title": title,
            "author_name": author, "author_url": author_url,
            "provider_name": APP_NAME, "provider_url": "/",
            "cache_age": 3600})

    def api_watch_friends(self):
        """A private picker. Never surface a hidden chat outside its lock."""
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if not user:
                return self._send_json({"ok": False}, HTTPStatus.UNAUTHORIZED)
            if user["is_ai"] or self._is_restricted(user):
                return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
            uid, age = user["id"], user["age_band"]
            term = self.query.get("q", [""])[0].strip().lstrip("@")[:50]
            rows = conn.execute("""
                SELECT u.username, u.display_name FROM users u
                JOIN follows f ON f.following_id=u.id AND f.follower_id=?
                JOIN follows b ON b.follower_id=u.id AND b.following_id=?
                LEFT JOIN dm_inbox i ON i.user_id=? AND i.peer_id=u.id
                WHERE COALESCE(i.hidden,0)=0 AND u.is_ai=0
                  AND (u.banned_until IS NULL OR u.banned_until<=?)
                  AND (u.restricted_until IS NULL OR u.restricted_until<=?)
                  AND (u.age_band=? OR (u.age_band!='13-15' AND ?!='13-15'))
                  AND NOT EXISTS (SELECT 1 FROM blocks x WHERE
                    (x.blocker_id=u.id AND x.blocked_id=?) OR (x.blocker_id=? AND x.blocked_id=u.id))
                  AND (instr(ulower(u.username), ?)=1 OR instr(ulower(u.display_name), ?)>0)
                ORDER BY f.created_at DESC, u.username LIMIT 50
            """, (uid, uid, uid, now_iso(), now_iso(), age, age, uid, uid, term.lower(), term.lower())).fetchall()
            pics = self._picture_urls(conn, uid, [r["username"] for r in rows])
            result = {"friends": [dict(username=r["username"], name=r["display_name"] or r["username"],
                                       picture=pics.get(r["username"])) for r in rows]}
            if "clip" in self.query:
                author = self._public_clip_author(conn, self.query["clip"][0], user)
                result["shareable"] = bool(author and author["id"] == uid)
                if result["shareable"] and getattr(self.server, "watch_link_lab", None):
                    result["link_lab"] = True
            self._send_json(result)

    def api_together(self, username):
        """Refresh an already joined live radio without polling or reading chat history."""
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if user is None:
                return self._send_json({"ok": False}, HTTPStatus.UNAUTHORIZED)
            conn.execute("BEGIN")
            peer = self._together_partner(conn, user, username, "together")
            if not peer or self._is_restricted(user):
                return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
            uid, pid = user["id"], peer["id"]
            if not self._chat_allowed(conn, user, "direct", pid):
                return self._send_json({"ok": False, "locked": True}, HTTPStatus.LOCKED)
            floor = chat_organization.state(conn, uid, pid)[1]
            state = watch_together.snapshot(conn, uid, pid, floor)
            if state and (not state["joined"] or "tuneVersion" not in state):
                state = None
        self._send_json({"together": state})



    def api_chat_media(self, username: str) -> None:
        """Only metadata for the two participants. Fetch bytes via the guarded media URLs."""
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if user is None:
                return self._send_json({"ok": False}, HTTPStatus.UNAUTHORIZED)
            peer = self._dm_partner(conn, user, username)
            if not peer:
                return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
            kind = self.query.get("kind", [""])[0]
            before = chat_spaces.number(self.query["before"][0]) if "before" in self.query else 2**63-1
            if kind not in ("photos","video","voice","files","hidden") or before < 1:
                return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
            page = chat_organization.media(conn, user["id"], peer["id"], kind, before)
        self._send_json(page)


    def api_message_poll(self, username: str) -> None:
        """Realtime-легкий poll: лише нові повідомлення пари + typing.
        Учасники лише; read_at оновлюється як на сторінці розмови."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._send_json({"ok": False}, HTTPStatus.UNAUTHORIZED)
            partner = self._dm_partner(conn, viewer, username)
            if partner is None:
                return self._send_json({"ok": False}, HTTPStatus.FORBIDDEN)
            is_hidden, floor = chat_organization.state(conn, viewer["id"], partner["id"])
            private_state = {"cleared_through": floor} if floor else {}
            if is_hidden:
                private_state["hidden"] = True
            # A gallery or a history window only needs edits, deletions and access checks.
            # Never advance the live cursor or acknowledge an unseen incoming message.
            if self.query.get("changes_only") == ["1"]:
                revision = chat_spaces.number(self.query.get("revision", [""])[0])
                if revision < 0:
                    return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
                revision, changes = self._changes_since(conn, viewer["id"], partner["id"], revision, floor)
                updates = {}
                if changes:
                    ids = [r["id"] for r in changes if not r["deleted"]]
                    updates["four_cards"] = chat_four.cards(conn, viewer["id"], partner["id"], ids, floor)
                    updates["board_cards"] = chat_boards.cards(conn, viewer["id"], partner["id"], ids, floor)
                return self._send_json({**private_state, **updates, "revision": revision, "changes": changes, "messages": []})
            if self.deliver_scheduled(conn, now_iso(), (partner["id"], viewer["id"])):
                self.server.wakeups.notify(partner["id"], b"m")
            after_raw = self.query.get("after", ["0"])[0]
            after = int(after_raw) if after_raw.isdecimal() and len(after_raw) <= 18 else 0
            after = max(after, floor)
            revision_raw = self.query.get("revision", [""])[0]
            revision, changes = None, []
            if revision_raw.isdecimal() and len(revision_raw) <= 18:
                revision, changes = self._changes_since(
                    conn, viewer["id"], partner["id"], int(revision_raw), floor)
            # Оригінал може бути старшим за курсор, але лише з цієї розмови.
            rows = conn.execute(
                """
                SELECT m.id, m.sender_id, m.body, m.voice_name, m.voice_seconds, m.world_share,
                       m.attach_name, m.attach_kind, m.attach_label, m.attach_size,
                       m.created_at, m.edited_at, m.pinned, q.id AS reply_to_id, q.sender_id AS original_sender,
                       m.forwarded_author_id, m.forwarded_label,
                       CASE WHEN q.id IS NOT NULL THEN m.quote_text END AS quote_text,
                       q.body AS original_body, q.attach_label AS original_file, q.voice_name AS original_voice,
                       (SELECT emoji FROM message_reactions WHERE message_id=m.id AND user_id=?) AS my_reaction,
                       (SELECT group_concat(t.emoji || ' ' || t.n, ',') FROM
                          (SELECT emoji, COUNT(*) AS n FROM message_reactions
                           WHERE message_id=m.id GROUP BY emoji) t) AS reactions
                FROM messages m
                LEFT JOIN messages q ON q.id = m.reply_to_id AND q.id < m.id AND q.id > ?
                    AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=q.id)
                    AND ((q.sender_id = m.sender_id AND q.recipient_id = m.recipient_id)
                      OR (q.sender_id = m.recipient_id AND q.recipient_id = m.sender_id))
                WHERE m.id > ? AND NOT EXISTS(SELECT 1 FROM dm_hides h WHERE h.user_id=? AND h.message_id=m.id)
                    AND ((m.sender_id = ? AND m.recipient_id = ?)
                                 OR (m.sender_id = ? AND m.recipient_id = ?))
                ORDER BY m.id ASC LIMIT 50
                """,
                (viewer["id"], floor, viewer["id"], after, viewer["id"], viewer["id"], partner["id"],
                 partner["id"], viewer["id"])).fetchall()
            forwards = self._forward_captions(conn, viewer, rows)
            # An idle poll should neither take a write lock nor mark a later
            # page (or a concurrent arrival) as read.
            incoming = [r["id"] for r in rows if r["sender_id"] == partner["id"]]
            if incoming:
                with conn:
                    chat_spaces.mark_direct_read(conn, viewer["id"], partner["id"], after, incoming[-1], now_iso())
            # A newer read receipt does not acknowledge a skipped earlier page.
            # Emit a contiguous prefix and at most one window of exact exceptions.
            outgoing = (viewer["id"], partner["id"], viewer["id"])
            gap = conn.execute(f"""SELECT min(id) FROM messages WHERE sender_id=? AND recipient_id=?
                                AND {chat_organization.VISIBLE} AND id>? AND read_at IS NULL""",
                               (*outgoing, floor)).fetchone()[0]
            read_through = conn.execute(
                f"""SELECT max(id) FROM messages WHERE sender_id=? AND recipient_id=?
                    AND {chat_organization.VISIBLE} AND id>? AND id<? AND read_at IS NOT NULL""",
                (*outgoing, floor, gap or 2**63-1)).fetchone()[0]
            if gap:
                batch_read = [r[0] for r in conn.execute(
                    f"""SELECT id FROM (
                           SELECT id,read_at FROM messages WHERE sender_id=? AND recipient_id=?
                           AND {chat_organization.VISIBLE} AND id>?
                           ORDER BY id DESC LIMIT 100
                       ) WHERE read_at IS NOT NULL""", (*outgoing, gap))]
                if batch_read:
                    private_state["read_ids"] = batch_read
            online = False
            ringing = None
            if not partner["is_ai"] and self._mutual_follow(conn, viewer["id"], partner["id"]):
                online = self.server.chat_presence(viewer["id"], partner["id"])
                ringing = conn.execute(
                    "SELECT id FROM calls WHERE callee_id = ? AND caller_id = ?"
                    " AND status = 'ringing' AND created_at >= ? ORDER BY id DESC LIMIT 1",
                    (viewer["id"], partner["id"], self._ring_cutoff())).fetchone()
            typing_row = conn.execute(
                "SELECT updated_at FROM typing_state"
                " WHERE user_id = ? AND partner_id = ?",
                (partner["id"], viewer["id"])).fetchone()
            pair = tuple(sorted((viewer["id"], partner["id"])))
            now = listening.clock()
            listening_state = listening.snapshot(conn, pair, now)
            apple_cue = listening.read_cue(conn, pair, viewer["id"], now)
            if listening_state and (listening_state["id"] <= floor or
                                    chat_organization.removed(conn, viewer["id"], listening_state["id"])):
                listening_state = None
            if apple_cue and (apple_cue["id"] <= floor or
                              chat_organization.removed(conn, viewer["id"], apple_cue["id"])):
                apple_cue = None
            card_ids = [r["id"] for r in rows] + [r["id"] for r in changes if not r["deleted"]]
            matches = pearl_duels.cards(conn, viewer["id"], partner["id"], card_ids, int(time.time()))
            four_cards = chat_four.cards(conn, viewer["id"], partner["id"], card_ids, floor)
            board_cards = chat_boards.cards(conn, viewer["id"], partner["id"], card_ids, floor)
            four = chat_four.snapshot(conn, viewer["id"], partner["id"], floor)
            room = self._watch_clip(conn, viewer["id"], partner["id"],
                                    watch_together.snapshot(conn, viewer["id"], partner["id"], floor))
        typing = bool(typing_row) and typing_row["updated_at"] > (
            datetime.now(timezone.utc) - timedelta(seconds=5)
        ).isoformat(timespec="seconds")
        self._send_json({**private_state, "ok": True, "typing": typing, "online": online, "listening": listening_state,
                         "apple_cue": apple_cue, "duels": matches,
                         "together": room, "four": four, "four_cards": four_cards, "board_cards": board_cards,
                         "ringing": ringing["id"] if ringing else None,
                         "revision": revision, "changes": changes,
                         "read_through": read_through, "messages": [
            {"id": r["id"], "mine": r["sender_id"] == viewer["id"],
             "body": r["body"], "voice": bool(r["voice_name"]),
             "edited": bool(r["edited_at"]), "pinned": bool(r["pinned"]),
             "my_reaction": r["my_reaction"] or "",
             "reactions": r["reactions"].split(",") if r["reactions"] else [],
             "reply_to_id": r["reply_to_id"], "quote_text": r["quote_text"], "world": bool(r["world_share"]),
             **({"original_author": (viewer if r["original_sender"] == viewer["id"] else partner)["display_name"]}
                if r["reply_to_id"] else {}),
             **forwards.get(r["id"], {}),
             "original": (r["original_file"] or ("Голосове повідомлення" if r["original_voice"]
                          else chat_preview(r["original_body"] or "")[:120])) if r["reply_to_id"] else None,
             "music": r["attach_label"] if r["attach_kind"] == "music" else None,
             "seconds": int(r["voice_seconds"] or 0),
             "attach": ({"kind": r["attach_kind"],
                         "label": r["attach_label"] or "Файл",
                         "size": int(r["attach_size"] or 0)}
                        if r["attach_name"] else None),
             "created_at": r["created_at"]} for r in rows]})




    def api_auth_token(self) -> None:
        if self._rate_limited("login", self._client_ip()):
            return
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")
        scope = str(data.get("scope") or "read")
        if scope not in ("read", "write"):
            return self._error("scope: read або write.",
                               HTTPStatus.BAD_REQUEST)
        with connect(self.db_path) as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
                (username,)).fetchone()
            if user is None or user["is_ai"] or not verify_password(
                    password, user["password_hash"]):
                return self._error("Невірні облікові дані.",
                                   HTTPStatus.UNAUTHORIZED)
            if user["totp_enabled_at"]:
                code = str(data.get("totp_code") or "").strip()
                counter = totp_verify(user["totp_secret"], code,
                                      user["totp_last_counter"])
                if counter is None:
                    return self._error("Потрібен код 2FA.",
                                       HTTPStatus.UNAUTHORIZED)
                with conn:
                    conn.execute(
                        "UPDATE users SET totp_last_counter = ? WHERE id = ?",
                        (counter, user["id"]))
            with conn:
                pair = self._issue_token_pair(
                    conn, user["id"], secrets.token_hex(16), scope)
        self._send_json(pair, HTTPStatus.CREATED)

    def api_auth_refresh(self) -> None:
        if self._rate_limited("login", self._client_ip()):
            return
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        token = str(data.get("refresh_token") or "")
        with connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM api_tokens WHERE token_hash = ?"
                " AND kind = 'refresh'", (_token_hash(token),)).fetchone()
            if row is None:
                return self._error("Refresh-токен недійсний.",
                                   HTTPStatus.UNAUTHORIZED)
            if row["revoked_at"] or (row["expires_at"]
                                     and row["expires_at"] <= now_iso()):
                # Повторне використання відкликаного refresh = крадіжка:
                # гасимо всю сім'ю пристрою.
                with conn:
                    conn.execute(
                        "UPDATE api_tokens SET revoked_at = ?"
                        " WHERE family_id = ? AND revoked_at IS NULL",
                        (now_iso(), row["family_id"]))
                return self._error(
                    "Refresh-токен уже використано; сесію пристрою відкликано.",
                    HTTPStatus.UNAUTHORIZED)
            with conn:
                conn.execute(
                    "UPDATE api_tokens SET revoked_at = ? WHERE id = ?",
                    (now_iso(), row["id"]))
                pair = self._issue_token_pair(
                    conn, row["user_id"], row["family_id"], row["scope"])
        self._send_json(pair, HTTPStatus.CREATED)

    def api_auth_revoke(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        token = str(data.get("refresh_token")
                    or data.get("access_token") or "")
        with connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT family_id FROM api_tokens WHERE token_hash = ?",
                (_token_hash(token),)).fetchone()
            if row is not None and row["family_id"]:
                with conn:
                    conn.execute(
                        "UPDATE api_tokens SET revoked_at = ?"
                        " WHERE family_id = ? AND revoked_at IS NULL",
                        (now_iso(), row["family_id"]))
        self._send_json({"ok": True, "revoked": True})





    def api_feed_updates(self) -> None:
        mode = self.query.get("mode", [""])[0]
        since = self.query.get("since", [""])[0]
        last = self.query.get("last", [""])[0]
        if (mode not in ("latest", "following") or not re.fullmatch(r"[0-9]{1,18}", last)
                or len(since) > 40):
            return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
        try:
            datetime.fromisoformat(since)
        except ValueError:
            return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if not viewer:
                return self._send_json({"ok": False}, HTTPStatus.UNAUTHORIZED)
            fresh, _ = self._fetch_posts(conn, viewer["id"], mode=mode, newer_than=(since, int(last)))
        self._send_json({"new": bool(fresh)})

    def api_feed(self) -> None:
        mode = self.query.get("mode", ["latest"])[0]
        if mode not in ("latest", "following", "foryou"):
            mode = "latest"
        page = self._page_number()
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            posts, comments = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=20, offset=(page - 1) * 20, mode=mode)
        self._send_json({"ok": True, "posts": [
            {
                "id": p["id"], "body": p["body"], "created_at": p["created_at"],
                "image_url": (f"/media/{p['image_name']}"
                              if p["image_name"] else None),
                "image_alt": p["image_alt"],
                "author": {"username": p["username"], "display_name": p["display_name"]},
                "like_count": p["like_count"], "liked_by_me": bool(p["liked_by_me"]),
                "comments": [
                    {"id": c["id"], "body": c["body"], "created_at": c["created_at"],
                     "author": {"username": c["username"], "display_name": c["display_name"]}}
                    for c in comments[p["id"]]
                ],
            } for p in posts
        ]})

    def api_v1_feed(self) -> None:
        """API v1: курсорна пагінація, problem+json, без offset."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            posts, _ = self._fetch_posts(
                conn, viewer["id"] if viewer else None,
                limit=limit + 1, offset=0, mode="latest",
                before_id=before_id)
        has_more = len(posts) > limit
        posts = posts[:limit]
        self._send_json({
            "data": [{
                "id": p["id"], "public_id": public_id("post", p["id"]),
                "body": p["body"],
                "created_at": p["created_at"],
                "author": {"username": p["username"],
                           "display_name": p["display_name"]},
                "collaborators": [
                    {"username": r["username"],
                     "display_name": r["display_name"]}
                    for r in getattr(self, "_collaborators", {}).get(
                        p["id"], []) if r["status"] == "accepted"],
                "like_count": p["like_count"],
                "comment_count": p["comment_count"],
            } for p in posts],
            "next_cursor": str(posts[-1]["id"]) if has_more and posts else None,
        })

    def api_v1_me(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        if viewer is None:
            return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                 "Потрібна авторизація")
        self._send_json({"data": {
            "public_id": public_id("user", viewer["id"]),
            "username": viewer["username"],
            "display_name": viewer["display_name"],
            "bio": viewer["bio"], "is_ai": bool(viewer["is_ai"])}})

    def api_v1_user(self, username: str) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            row = conn.execute(
                "SELECT id, username, display_name, bio, is_ai, ai_disclosure FROM users"
                " WHERE username = ? AND is_private = 0 AND age_band = '18+'"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))",
                (username, viewer["id"], viewer["id"])).fetchone()
        if row is None:
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Користувача не знайдено")
        data = dict(row); data["is_ai"] = bool(data["is_ai"])
        data["public_id"] = public_id("user", data.pop("id"))
        self._send_json({"data": data})

    def api_v1_post(self, post_id: int) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            row = conn.execute(
                "SELECT p.id, p.body, p.created_at, p.like_count,"
                " p.comment_count, p.ai_generated, u.username,"
                " u.display_name, u.is_ai AS author_is_ai"
                " FROM posts p JOIN users u ON u.id = p.author_id"
                " WHERE p.id = ? AND p.status = 'published' AND p.held = 0"
                " AND p.audience = 'public' AND p.group_id IS NULL"
                " AND u.is_private = 0 AND u.age_band = '18+'",
                (post_id,)).fetchone()
            if row is not None and viewer is not None and conn.execute(
                    "SELECT 1 FROM blocks b JOIN users au"
                    " ON au.username = ? WHERE"
                    " (b.blocker_id = ? AND b.blocked_id = au.id)"
                    " OR (b.blocker_id = au.id AND b.blocked_id = ?)",
                    (row["username"], viewer["id"],
                     viewer["id"])).fetchone():
                # Заблокований не читає автора і через API (той самий 404).
                row = None
            collaborators = []
            if row is not None:
                vid = viewer["id"] if viewer is not None else 0
                collaborators = conn.execute(
                    "SELECT u.username, u.display_name"
                    " FROM post_collaborators pc"
                    " JOIN users u ON u.id = pc.user_id"
                    " WHERE pc.post_id = ? AND pc.status = 'accepted'"
                    " AND u.is_private = 0 AND u.age_band = '18+'"
                    " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                    "  (b.blocker_id = ? AND b.blocked_id = u.id)"
                    "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                    " ORDER BY pc.created_at",
                    (post_id, vid, vid)).fetchall()
        if row is None:
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        self._send_json({"data": {
            "id": row["id"], "public_id": public_id("post", row["id"]),
            "body": row["body"],
            "created_at": row["created_at"],
            "like_count": row["like_count"],
            "comment_count": row["comment_count"],
            "ai_generated": bool(row["ai_generated"]),
            "author": {"username": row["username"],
                       "display_name": row["display_name"],
                       "is_ai": bool(row["author_is_ai"])},
            "collaborators": [
                {"username": r["username"],
                 "display_name": r["display_name"]}
                for r in collaborators]}})

    def api_v1_like(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        key = ((urlparse(self.path).path + "\n") +
               (self.headers.get("Idempotency-Key") or "").strip())[:256]
        if key.endswith("\n"):
            key = ""
        if key:
            saved = conn.execute(
                "SELECT response FROM idempotency_keys"
                " WHERE user_id = ? AND key = ?", (user["id"], key)).fetchone()
            if saved:
                conn.close()
                return self._send_json(json.loads(saved["response"]))
        post = self._post_visible(conn, user["id"], post_id)
        if post is None or post["status"] != "published" or post["held"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO likes (user_id, post_id, created_at)"
                " VALUES (?, ?, ?)", (user["id"], post_id, now_iso()))
            liked = cursor.rowcount == 1
            if not liked:
                conn.execute(
                    "DELETE FROM likes WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM likes WHERE post_id = ?",
                (post_id,)).fetchone()["c"]
            response = {"data": {"post_id": post_id, "liked": liked,
                                 "like_count": count}}
            if key:
                conn.execute(
                    "INSERT OR IGNORE INTO idempotency_keys"
                    " (user_id, key, response, created_at) VALUES (?, ?, ?, ?)",
                    (user["id"], key, json.dumps(response), now_iso()))
        conn.close()
        self._send_json(response)

    # -- API v1 далі (№16): дописи, коментарі, підписки, сповіщення, пошук --

    def api_v1_create_post(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        key, saved = self._api_idempotent(conn, user["id"])
        if saved is not None:
            conn.close()
            return self._send_json(saved, HTTPStatus.CREATED)
        body = str(data.get("body") or "").strip()
        # Двофазне медіа: допис може посилатися на завершене власне
        # завантаження (media_upload_id з фази 1–2) замість multipart.
        media = None
        if data.get("media_upload_id"):
            media = conn.execute(
                "SELECT * FROM media_uploads WHERE upload_id = ?"
                " AND user_id = ? AND status = 'uploaded'",
                (str(data["media_upload_id"]), user["id"])).fetchone()
            if media is None:
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "bad-media",
                    "Медіа не знайдено, не ваше або ще не завантажене")
        if len(body) > LIMITS["post"] or (not body and media is None):
            conn.close()
            return self._problem(
                HTTPStatus.BAD_REQUEST, "bad-post",
                f"Текст допису: 1–{LIMITS['post']} символів або медіа")
        risk = moderation.classify_text(body)
        held = 1 if risk["action"] == "hold" else 0
        with closing(conn), conn:
            cursor = conn.execute(
                "INSERT INTO posts (author_id, body, image_name,"
                " media_kind, media_width, media_height, held,"
                " held_reason, ai_generated, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], body,
                 media["media_name"] if media else None,
                 media["kind"] if media else "image",
                 media["media_width"] if media else 0,
                 media["media_height"] if media else 0, held,
                 f"score={risk['score']}" if held else "",
                 1 if user["is_ai"] else 0, now_iso()))
            post_id = cursor.lastrowid
            if media is not None:
                claimed = conn.execute(
                    "UPDATE media_uploads SET status = 'consumed'"
                    " WHERE id = ? AND status = 'uploaded'", (media["id"],))
                if not claimed.rowcount:
                    conn.rollback()
                    return self._problem(HTTPStatus.CONFLICT, "bad-media",
                                         "Медіа вже додано до допису")
                if media["kind"] == "video" and media_bucket.enabled_for_new():
                    conn.execute(
                        "INSERT INTO media_jobs(post_id, source_name, kind, created_at)"
                        " VALUES (?, ?, ?, ?)",
                        (post_id, media["media_name"], media_bucket.JOB_KIND, now_iso()))
            if not held:
                for tag in extract_hashtags(body):
                    conn.execute(
                        "INSERT OR IGNORE INTO post_tags (post_id, tag)"
                        " VALUES (?, ?)", (post_id, tag))
                self._notify_mentions(conn, user["id"], body, post_id)
            response = {"data": {"id": post_id, "held_for_review": bool(held)}}
            self._api_store_idempotent(conn, user["id"], key, response)
        self._send_json(response, HTTPStatus.CREATED)

    def api_v1_comments(self, post_id: int) -> None:
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            after_id = int(cursor) if cursor else 0
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            post = self._post_visible(conn, viewer["id"], post_id)
            if post is None or post["status"] != "published" or post["held"]:
                return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                     "Допис не знайдено")
            rows = conn.execute(
                "SELECT c.id, c.body, c.created_at, c.parent_id,"
                " u.username, u.display_name, u.is_ai AS author_is_ai"
                " FROM comments c JOIN users u ON u.id = c.author_id"
                " WHERE c.post_id = ? AND c.id > ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = c.author_id)"
                "  OR (b.blocker_id = c.author_id AND b.blocked_id = ?))"
                " ORDER BY c.id LIMIT ?",
                (post_id, after_id, viewer["id"], viewer["id"],
                 limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "body": r["body"],
                "created_at": r["created_at"], "parent_id": r["parent_id"],
                "author": {"username": r["username"],
                           "display_name": r["display_name"],
                           "is_ai": bool(r["author_is_ai"])}} for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    def api_v1_create_comment(self, post_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        key, saved = self._api_idempotent(conn, user["id"])
        if saved is not None:
            conn.close()
            return self._send_json(saved, HTTPStatus.CREATED)
        body = str(data.get("body") or "").strip()
        if not body or len(body) > LIMITS["comment"]:
            conn.close()
            return self._problem(
                HTTPStatus.BAD_REQUEST, "bad-comment",
                f"Текст коментаря: 1–{LIMITS['comment']} символів")
        post = self._post_visible(conn, user["id"], post_id)
        if post is None or post["status"] != "published" or post["held"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        blocked = conn.execute(
            "SELECT 1 FROM blocks WHERE (blocker_id = ? AND blocked_id = ?)"
            " OR (blocker_id = ? AND blocked_id = ?)",
            (user["id"], post["author_id"],
             post["author_id"], user["id"])).fetchone()
        if blocked:
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "blocked",
                                 "Коментування недоступне")
        risk = moderation.classify_text(body)
        if risk["action"] == "hold":
            conn.close()
            return self._problem(HTTPStatus.UNPROCESSABLE_ENTITY,
                                 "held-for-review",
                                 "Коментар утримано модерацією")
        with conn:
            cursor = conn.execute(
                "INSERT INTO comments (post_id, author_id, body, created_at)"
                " VALUES (?, ?, ?, ?)",
                (post_id, user["id"], body, now_iso()))
            self._notify(conn, post["author_id"], user["id"], "comment",
                         post_id=post_id)
            self._notify_mentions(conn, user["id"], body, post_id)
            response = {"data": {"id": cursor.lastrowid, "post_id": post_id}}
            self._api_store_idempotent(conn, user["id"], key, response)
        conn.close()
        self._send_json(response, HTTPStatus.CREATED)

    def api_v1_follow(self, username: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        target = conn.execute(
            "SELECT id, is_private, age_band FROM users"
            " WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if target is None or target["id"] == user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Користувача не знайдено")
        blocked = conn.execute(
            "SELECT 1 FROM blocks WHERE (blocker_id = ? AND blocked_id = ?)"
            " OR (blocker_id = ? AND blocked_id = ?)",
            (user["id"], target["id"], target["id"], user["id"])).fetchone()
        if blocked:
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "blocked",
                                 "Підписка недоступна")
        existing = conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ?"
            " AND following_id = ?", (user["id"], target["id"])).fetchone()
        if not existing and (user["age_band"] == "18+") != \
                (target["age_band"] == "18+"):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "age",
                                 "Підписка недоступна за віком")
        with conn:
            if existing:
                conn.execute(
                    "DELETE FROM follows WHERE follower_id = ?"
                    " AND following_id = ?", (user["id"], target["id"]))
                state = "unfollowed"
            elif target["is_private"] or target["age_band"] != "18+":
                conn.execute(
                    "INSERT OR IGNORE INTO follow_requests"
                    " (requester_id, target_id, created_at)"
                    " VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                state = "requested"
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO follows"
                    " (follower_id, following_id, created_at)"
                    " VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                self._notify(conn, target["id"], user["id"], "follow")
                state = "following"
        conn.close()
        self._send_json({"data": {"username": username, "state": state}})

    def api_v1_notifications(self) -> None:
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            rows = conn.execute(
                "SELECT n.id, n.kind, n.post_id, n.created_at, n.read_at,"
                " u.username AS actor_username,"
                " u.display_name AS actor_display_name"
                " FROM notifications n JOIN users u ON u.id = n.actor_id"
                " WHERE n.user_id = ? AND (? IS NULL OR n.id < ?)"
                f" AND {chat_organization.VISIBLE_ALERT}"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = n.user_id AND b.blocked_id = n.actor_id)"
                "  OR (b.blocker_id = n.actor_id"
                "   AND b.blocked_id = n.user_id))"
                " ORDER BY n.id DESC LIMIT ?",
                (viewer["id"], before_id, before_id, limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "kind": r["kind"], "post_id": r["post_id"],
                "created_at": r["created_at"],
                "read": r["read_at"] is not None,
                "actor": {"username": r["actor_username"],
                          "display_name": r["actor_display_name"]}}
                for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    def api_v1_search(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:100]
        if not query_text:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-query",
                                 "Параметр q обовʼязковий")
        pattern = "%" + query_text.replace("\\", "\\\\") \
            .replace("%", "\\%").replace("_", "\\_") + "%"
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            users = conn.execute(
                "SELECT username, display_name, is_ai FROM users"
                " WHERE (ulower(username) LIKE ulower(?) ESCAPE '\\'"
                "  OR ulower(display_name) LIKE ulower(?) ESCAPE '\\')"
                " AND is_private = 0 AND age_band = '18+'"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))"
                " ORDER BY follower_count DESC LIMIT 10",
                (pattern, pattern, viewer["id"], viewer["id"])).fetchall()
            posts = conn.execute(
                "SELECT p.id, p.body, p.created_at, u.username"
                " FROM posts p JOIN users u ON u.id = p.author_id"
                " WHERE ulower(p.body) LIKE ulower(?) ESCAPE '\\'"
                " AND p.status = 'published' AND p.held = 0"
                " AND p.audience = 'public' AND u.is_private = 0"
                " AND p.group_id IS NULL"
                " AND ((u.age_band = '18+') = (? = '18+'))"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = u.id)"
                "  OR (b.blocker_id = u.id AND b.blocked_id = ?))"
                " ORDER BY p.id DESC LIMIT 10",
                (pattern, viewer["age_band"], viewer["id"],
                 viewer["id"])).fetchall()
        self._send_json({"data": {
            "users": [{"username": u["username"],
                       "display_name": u["display_name"],
                       "is_ai": bool(u["is_ai"])} for u in users],
            "posts": [{"id": p["id"], "body": p["body"],
                       "created_at": p["created_at"],
                       "author": {"username": p["username"]}}
                      for p in posts],
        }})

    # -- API v1 фази 2–3: конфіг, каталоги, гаманець, PUT/DELETE ----------

    def api_v1_config(self) -> None:
        """Публічний конфіг клієнта: ліміти й чесні шанси ящиків.

        Жодних внутрішніх деталей: лише те, що клієнт і так бачить
        в інтерфейсі (шанси ящиків публічні за правилами етики)."""
        self._send_json({"data": {
            "api_version": "v1",
            "crate_odds": CRATE_ODDS,
            "limits": {"post": LIMITS["post"],
                       "comment": LIMITS["comment"],
                       "message": LIMITS["message"]},
            "languages": len(i18n.LOCALES),
        }})

    def api_v1_catalog_avatar(self) -> None:
        """Каталог опцій аватара — єдине джерело дозволених значень.

        Умовний GET: каталог змінюється рідко, ETag економить трафік
        мобільних клієнтів (API_DESIGN §3.6)."""
        data = {field: [{"value": value, "label": label}
                        for value, label in options]
                for field, options in AVATAR_OPTIONS.items()}
        etag = '"' + hashlib.sha256(json.dumps(
            data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:32] + '"'
        if (self.headers.get("If-None-Match") or "").strip() == etag:
            return self._send_bytes(b"", "application/json; charset=utf-8",
                                    HTTPStatus.NOT_MODIFIED,
                                    [("ETag", etag)])
        self._send_json({"data": data},
                        extra_headers=[("ETag", etag)])

    def api_v1_catalog_gifts(self) -> None:
        """Каталог подарунків із цінами — прозоро, без прихованих умов."""
        self._send_json({"data": [
            {"key": key, "label": item["label"],
             "label_en": item.get("label_en", item["label"]),
             "price": item["price"], "rarity": item["rarity"]}
            for key, item in GIFT_CATALOG.items()]})

    def api_v1_wallet(self) -> None:
        """Мій гаманець: баланс і курсорна історія власних транзакцій.

        Лише власні дані; жодних чужих балансів API не віддає."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            balance = coin_balance(conn, viewer["id"])
            rows = conn.execute(
                "SELECT id, amount, reason, created_at FROM coin_transactions"
                " WHERE user_id = ? AND (? IS NULL OR id < ?)"
                " ORDER BY id DESC LIMIT ?",
                (viewer["id"], before_id, before_id, limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({"data": {
            "balance": balance,
            "transactions": [{
                "id": r["id"], "amount": r["amount"], "reason": r["reason"],
                "created_at": r["created_at"]} for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        }})

    def api_v1_bookmarks(self) -> None:
        """Мої збережені дописи (курсор за часом збереження)."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            rows = conn.execute(
                "SELECT p.id, p.body, p.created_at, p.like_count,"
                " p.comment_count, u.username, u.display_name"
                " FROM bookmarks b JOIN posts p ON p.id = b.post_id"
                " JOIN users u ON u.id = p.author_id"
                " WHERE b.user_id = ? AND (? IS NULL OR p.id < ?)"
                " AND p.status = 'published' AND p.held = 0"
                " AND NOT EXISTS(SELECT 1 FROM blocks bl WHERE"
                "  (bl.blocker_id = ? AND bl.blocked_id = u.id)"
                "  OR (bl.blocker_id = u.id AND bl.blocked_id = ?))"
                " ORDER BY b.created_at DESC, p.id DESC LIMIT ?",
                (viewer["id"], before_id, before_id,
                 viewer["id"], viewer["id"], limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "public_id": public_id("post", r["id"]),
                "body": r["body"], "created_at": r["created_at"],
                "like_count": r["like_count"],
                "comment_count": r["comment_count"],
                "author": {"username": r["username"],
                           "display_name": r["display_name"]}}
                for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    # -- API v1 фаза 3: партнерські ключі бренду -------------------------

    def api_v1_brand_analytics(self) -> None:
        """Аналітика бренду для партнера: ті самі цифри, що й у кабінеті.
        Жодних даних про окремих користувачів чи неповнолітніх."""
        with connect(self.db_path) as conn:
            viewer = self._brand_api_user(conn, "brand:analytics:read")
            if viewer is None:
                return
            stats = self._brand_stats(conn, viewer["id"])
        self._send_json({"data": {
            "brand": viewer["business_name"],
            "revenue_coins": stats["revenue_coins"],
            "wearing_now": stats["wearing_now"],
            "editions": [{
                "id": e["id"], "title": e["title"],
                "edition_size": e["edition_size"], "minted": e["minted"],
                "owners": e["owners"], "resales": e["resales"],
                "price_coins": e["price_coins"],
                "release_at": e["release_at"],
            } for e in stats["editions"]]}})

    def api_v1_brand_products(self) -> None:
        """Продукти бренду в черзі 3D-конверсії (скоуп catalog:read)."""
        with connect(self.db_path) as conn:
            viewer = self._brand_api_user(conn, "brand:catalog:read")
            if viewer is None:
                return
            rows = conn.execute(
                "SELECT id, title, slot, color, status, edition_size,"
                " price_coins, review_note, edition_id, created_at,"
                " updated_at FROM product_submissions"
                " WHERE brand_id = ? ORDER BY id DESC LIMIT 100",
                (viewer["id"],)).fetchall()
        self._send_json({"data": [dict(r) for r in rows]})

    def api_v1_brand_create_product(self) -> None:
        """Створення продукту партнером (скоуп catalog:write).

        Фото продукту партнер завантажує двофазним медіа-API й передає
        media_upload_id-и; права на продукт підтверджуються явно
        (rights_confirmed), без нього — 422, як і у вебформі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_business"] or user["age_band"] != "18+":
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Кабінет бренду не знайдено")
        if not self._partner_scope_ok(user, "brand:catalog:write"):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN,
                                 "insufficient-scope",
                                 "Ключу бракує скоупу brand:catalog:write")
        title = str(data.get("title") or "").strip()[:120]
        slot = str(data.get("slot") or "").strip()
        if not title or slot not in SLOT_TEMPLATES:
            conn.close()
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-product",
                                 "Потрібні title і відомий slot продукту")
        if data.get("rights_confirmed") is not True:
            conn.close()
            return self._problem(
                HTTPStatus.UNPROCESSABLE_ENTITY, "rights-not-confirmed",
                "Підтвердьте права на продукт (rights_confirmed)")
        try:
            edition_size = int(data.get("edition_size") or 100)
            price = int(data.get("price_coins") or 100)
        except (TypeError, ValueError):
            edition_size, price = 0, 0
        if not (1 <= edition_size <= 100000 and price > 0):
            conn.close()
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-product",
                                 "edition_size 1–100000, price_coins > 0")
        color = str(data.get("color") or "#22252a").strip()[:16]
        photos = []
        upload_ids = data.get("media_upload_ids") or []
        if not isinstance(upload_ids, list) or len(upload_ids) > 8:
            conn.close()
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-media",
                                 "media_upload_ids: список до 8")
        for upload_id in upload_ids:
            row = conn.execute(
                "SELECT * FROM media_uploads WHERE upload_id = ?"
                " AND user_id = ? AND status = 'uploaded'",
                (str(upload_id), user["id"])).fetchone()
            if row is None or row["kind"] != "image":
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "bad-media",
                    "Медіа не знайдено, не ваше або ще не завантажене")
            photos.append({"name": row["media_name"],
                           "width": row["media_width"],
                           "height": row["media_height"],
                           "bytes": row["size"]})
        quality = product_photo_quality(slot, photos)
        status = "in_review" if quality["ready_for_review"] \
            else "needs_photos"
        fit = validate_slot_fit(slot, data.get("fit")) or {}
        with conn:
            cursor = conn.execute(
                "INSERT INTO product_submissions (brand_id, title, slot,"
                " color, status, photos_json, quality_json, fit_json,"
                " edition_size, price_coins, rights_confirmed,"
                " created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
                (user["id"], title, slot, color, status,
                 json.dumps(photos), json.dumps(quality), json.dumps(fit),
                 edition_size, price, now_iso(), now_iso()))
            submission_id = cursor.lastrowid
            for upload_id in upload_ids:
                conn.execute(
                    "UPDATE media_uploads SET status = 'consumed'"
                    " WHERE upload_id = ? AND user_id = ?",
                    (str(upload_id), user["id"]))
        conn.close()
        self._send_json({"data": {"id": submission_id, "status": status,
                                  "quality": quality}},
                        HTTPStatus.CREATED)

    # -- API v1: двофазне медіа ------------------------------------------

    def api_v1_media_init(self) -> None:
        """Фаза 1: оголосити завантаження (kind + розмір) → upload_id
        і короткий URL фази 2. Файл на цій фазі не приймається."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        kind = str(data.get("kind") or "")
        try:
            size = int(data.get("size") or 0)
        except (TypeError, ValueError):
            size = 0
        limit = MAX_IMAGE_BYTES if kind == "image" else \
            MAX_VIDEO_BYTES if kind == "video" else 0
        if not limit or not (0 < size <= limit):
            conn.close()
            return self._problem(
                HTTPStatus.BAD_REQUEST, "bad-media-init",
                "kind: image|video; size у межах ліміту типу")
        guard = self._media_guard(conn, user, size)
        if guard:
            conn.close()
            return self._problem(HTTPStatus.INSUFFICIENT_STORAGE,
                                 "media-quota", guard)
        upload_id = secrets.token_hex(16)
        expires = (datetime.now(timezone.utc)
                   + timedelta(hours=MEDIA_UPLOAD_TTL_HOURS)).isoformat(
                       timespec="seconds")
        with conn:
            conn.execute(
                "INSERT INTO media_uploads (upload_id, user_id, kind,"
                " declared_size, expires_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (upload_id, user["id"], kind, size, expires, now_iso()))
        conn.close()
        self._send_json({"data": {
            "upload_id": upload_id,
            "upload_url": f"/api/v1/media/uploads/{upload_id}/content",
            "method": "PUT", "max_bytes": limit, "expires_at": expires}},
            HTTPStatus.CREATED)

    def api_v1_media_status(self, upload_id: str) -> None:
        """Стан власного завантаження; чуже — 404 без оракула."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED,
                                     "unauthorized", "Потрібна авторизація")
            row = conn.execute(
                "SELECT upload_id, kind, status, media_name, size,"
                " media_width, media_height, expires_at"
                " FROM media_uploads WHERE upload_id = ? AND user_id = ?",
                (upload_id, viewer["id"])).fetchone()
        if row is None:
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Завантаження не знайдено")
        data = dict(row)
        if data["media_name"]:
            data["url"] = f"/media/{data['media_name']}"
        self._send_json({"data": data})

    def api_v1_media_content(self, upload_id: str) -> None:
        """Фаза 2: сирі байти файлу. Валідація за сигнатурою (не за
        Content-Type клієнта), EXIF/GPS стрипиться, як у вебзавантаженні.
        Повтор із тими самими байтами — ідемпотентний успіх; з іншими —
        409."""
        conn = connect(self.db_path)
        user = self.current_user(conn)
        if user is None:
            conn.close()
            return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                 "Потрібна авторизація")
        if "partner_key_id" in user.keys() and user["partner_key_id"]:
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "forbidden",
                                 "Партнерським ключам медіа недоступне")
        if "api_token_id" not in user.keys() or not user["api_token_id"]:
            supplied = self.headers.get("X-CSRF-Token") or ""
            if not supplied or not hmac.compare_digest(
                    supplied, user["csrf_token"] or ""):
                conn.close()
                return self._problem(HTTPStatus.FORBIDDEN, "bad-csrf",
                                     "Потрібен X-CSRF-Token сесії")
        row = conn.execute(
            "SELECT * FROM media_uploads WHERE upload_id = ?"
            " AND user_id = ?", (upload_id, user["id"])).fetchone()
        if row is None:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Завантаження не знайдено")
        limit = MAX_IMAGE_BYTES if row["kind"] == "image" \
            else MAX_VIDEO_BYTES
        try:
            length = self._content_length(limit)
        except ValueError:
            conn.close()
            return self._problem(HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                                 "media-too-large", "Файл завеликий")
        payload = self._read_exactly(length) if length else b""
        if row["kind"] == "image":
            inspected = inspect_image(payload)
            if inspected is None:
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "media-unsupported",
                    "Зображення лише PNG/JPEG/GIF/WebP за сигнатурою")
            extension, _mime, width, height = inspected
        else:
            video = inspect_video(payload)
            if video is None:
                conn.close()
                return self._problem(
                    HTTPStatus.BAD_REQUEST, "media-unsupported",
                    "Відео лише MP4/WebM за сигнатурою")
            extension, _mime = video
            width = height = 0
        cleaned = strip_media_metadata(payload, extension)
        digest = hashlib.sha256(cleaned).hexdigest()
        if row["status"] == "uploaded":
            conn.close()
            if hmac.compare_digest(row["sha256"] or "", digest):
                return self._send_json({"data": {
                    "upload_id": upload_id, "status": "uploaded",
                    "media_name": row["media_name"],
                    "url": f"/media/{row['media_name']}",
                    "size": row["size"]}})
            return self._problem(HTTPStatus.CONFLICT, "media-conflict",
                                 "Завантаження вже має інший файл")
        if row["status"] != "initiated" or row["expires_at"] <= now_iso():
            conn.close()
            return self._problem(HTTPStatus.GONE, "media-expired",
                                 "Завантаження прострочене або використане")
        if row["declared_size"] and len(payload) != row["declared_size"]:
            conn.close()
            return self._problem(
                HTTPStatus.BAD_REQUEST, "media-size-mismatch",
                "Розмір файлу не збігається з оголошеним у фазі 1")
        guard = self._media_guard(conn, user, len(payload))
        if guard:
            conn.close()
            return self._problem(HTTPStatus.INSUFFICIENT_STORAGE,
                                 "media-quota", guard)
        media_name = f"{secrets.token_hex(16)}.{extension}"
        upload_dir = Path(self.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / media_name).write_bytes(cleaned)
        with conn:
            conn.execute(
                "UPDATE media_uploads SET status = 'uploaded',"
                " media_name = ?, size = ?, media_width = ?,"
                " media_height = ?, sha256 = ?, completed_at = ?"
                " WHERE id = ?",
                (media_name, len(cleaned), width, height, digest,
                 now_iso(), row["id"]))
        conn.close()
        self._send_json({"data": {
            "upload_id": upload_id, "status": "uploaded",
            "media_name": media_name, "url": f"/media/{media_name}",
            "size": len(cleaned), "width": width, "height": height}},
            HTTPStatus.CREATED)

    def api_v1_user_posts(self, username: str) -> None:
        """Дописи публічного дорослого автора; ті самі ворота, що й
        api_v1_user: приватний/неповнолітній/заблокований — 404."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
            cursor = self.query.get("cursor", [None])[0]
            before_id = int(cursor) if cursor else None
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-cursor",
                                 "Невірний курсор або limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            author = conn.execute(
                "SELECT id FROM users WHERE username = ?"
                " AND is_private = 0 AND age_band = '18+'"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))",
                (username, viewer["id"], viewer["id"])).fetchone()
            if author is None:
                return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                     "Користувача не знайдено")
            rows = conn.execute(
                "SELECT id, body, created_at, like_count, comment_count"
                " FROM posts WHERE author_id = ? AND status = 'published'"
                " AND held = 0 AND audience = 'public' AND group_id IS NULL"
                " AND (? IS NULL OR id < ?) ORDER BY id DESC LIMIT ?",
                (author["id"], before_id, before_id, limit + 1)).fetchall()
        has_more = len(rows) > limit
        rows = rows[:limit]
        self._send_json({
            "data": [{
                "id": r["id"], "public_id": public_id("post", r["id"]),
                "body": r["body"], "created_at": r["created_at"],
                "like_count": r["like_count"],
                "comment_count": r["comment_count"]} for r in rows],
            "next_cursor": str(rows[-1]["id"]) if has_more and rows else None,
        })

    def api_v1_set_like(self, post_id: int, liked: bool) -> None:
        """PUT/DELETE лайка: ідемпотентний стан, не toggle."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        post = self._api_visible_post(conn, user, post_id)
        if post is None:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            if liked:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO likes (user_id, post_id,"
                    " created_at) VALUES (?, ?, ?)",
                    (user["id"], post_id, now_iso()))
                if cur.rowcount:
                    self._learn_interests(conn, user["id"], post_id, 0.3)
                    self._notify(conn, post["author_id"], user["id"], "like",
                                 post_id=post_id)
            else:
                conn.execute(
                    "DELETE FROM likes WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM likes WHERE post_id = ?",
                (post_id,)).fetchone()["c"]
        conn.close()
        self._send_json({"data": {"post_id": post_id,
                                  "public_id": public_id("post", post_id),
                                  "liked": liked, "like_count": count}})

    def api_v1_set_bookmark(self, post_id: int, saved: bool) -> None:
        """PUT/DELETE закладки: повторний PUT безпечний."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        post = self._api_visible_post(conn, user, post_id)
        if post is None:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            if saved:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO bookmarks (user_id, post_id,"
                    " created_at) VALUES (?, ?, ?)",
                    (user["id"], post_id, now_iso()))
                if cur.rowcount:
                    self._learn_interests(conn, user["id"], post_id, 1.0)
            else:
                conn.execute(
                    "DELETE FROM bookmarks WHERE user_id = ? AND post_id = ?",
                    (user["id"], post_id))
        conn.close()
        self._send_json({"data": {"post_id": post_id,
                                  "public_id": public_id("post", post_id),
                                  "saved": saved}})

    def api_v1_set_follow(self, username: str, want: bool) -> None:
        """PUT/DELETE підписки: відомий кінцевий стан без toggle.

        PUT на приватного/неповнолітнього створює запит (як POST-версія);
        повторний PUT стан не змінює. DELETE знімає і підписку, і запит."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        target = conn.execute(
            "SELECT id, is_private, age_band FROM users"
            " WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if target is None or target["id"] == user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Користувача не знайдено")
        if self._block_between(conn, user["id"], target["id"]):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "blocked",
                                 "Підписка недоступна")
        existing = conn.execute(
            "SELECT 1 FROM follows WHERE follower_id = ? AND following_id = ?",
            (user["id"], target["id"])).fetchone()
        requested = conn.execute(
            "SELECT 1 FROM follow_requests WHERE requester_id = ?"
            " AND target_id = ?", (user["id"], target["id"])).fetchone()
        if want and not existing and not requested and \
                (user["age_band"] == "18+") != (target["age_band"] == "18+"):
            conn.close()
            return self._problem(HTTPStatus.FORBIDDEN, "age",
                                 "Підписка недоступна за віком")
        with conn:
            if not want:
                conn.execute(
                    "DELETE FROM follows WHERE follower_id = ?"
                    " AND following_id = ?", (user["id"], target["id"]))
                conn.execute(
                    "DELETE FROM follow_requests WHERE requester_id = ?"
                    " AND target_id = ?", (user["id"], target["id"]))
                state = "none"
            elif existing:
                state = "following"
            elif requested:
                state = "requested"
            elif target["is_private"] or target["age_band"] != "18+":
                conn.execute(
                    "INSERT OR IGNORE INTO follow_requests"
                    " (requester_id, target_id, created_at) VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                state = "requested"
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO follows"
                    " (follower_id, following_id, created_at) VALUES (?, ?, ?)",
                    (user["id"], target["id"], now_iso()))
                self._notify(conn, target["id"], user["id"], "follow")
                state = "following"
        conn.close()
        self._send_json({"data": {"username": username, "state": state}})

    def api_v1_delete_post(self, post_id: int) -> None:
        """DELETE власного допису; чужий — 404 (без оракула існування)."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        post = conn.execute("SELECT * FROM posts WHERE id = ?",
                            (post_id,)).fetchone()
        if post is None or post["author_id"] != user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Допис не знайдено")
        with conn:
            clawback_coins(conn, user["id"], "post", post_id)
            conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        conn.close()
        self._remove_media_file(post["image_name"])
        self._send_json({"data": {"deleted": True,
                                  "public_id": public_id("post", post_id)}})

    def api_v1_delete_comment(self, comment_id: int) -> None:
        """DELETE власного коментаря; чужий — 404."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _data = ctx
        comment = conn.execute("SELECT * FROM comments WHERE id = ?",
                               (comment_id,)).fetchone()
        if comment is None or comment["author_id"] != user["id"]:
            conn.close()
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Коментар не знайдено")
        with conn:
            clawback_coins(conn, user["id"], "comment", comment_id)
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        conn.close()
        self._send_json({"data": {
            "deleted": True,
            "public_id": public_id("comment", comment_id)}})

    def api_v1_trends(self) -> None:
        """API v1: тренди за унікальними людьми (ті самі агрегати, що /trending)."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-limit",
                                 "Невірний limit")
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            tags = self._trending_tags(conn, limit=limit)
        self._send_json({"data": [{
            "tag": t["tag"], "people": t["people"], "uses": t["uses"],
            "score": t["score"],
            "url": f"/tags/{quote(t['tag'])}"} for t in tags]})

    @staticmethod
    def api_v1_communities(self) -> None:
        """API v1: спільноти. Приватні видно лише учасникам."""
        try:
            limit = min(50, max(1, int(self.query.get("limit", ["20"])[0])))
        except ValueError:
            return self._problem(HTTPStatus.BAD_REQUEST, "bad-limit",
                                 "Невірний limit")
        kind = (self.query.get("kind", [""])[0] or "").strip().lower()
        if kind not in ("community", "campus"):
            kind = ""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            rows = conn.execute(
                """
                SELECT g.slug, g.name, g.description, g.privacy,
                       g.language, g.city, g.category, g.kind, g.created_at,
                       (SELECT COUNT(*) FROM group_members gm
                        WHERE gm.group_id = g.id) AS member_count,
                       (SELECT COUNT(*) FROM posts p
                        WHERE p.group_id = g.id
                          AND p.status = 'published' AND p.held = 0)
                           AS post_count,
                       EXISTS(SELECT 1 FROM group_members gm
                              WHERE gm.group_id = g.id AND gm.user_id = ?)
                           AS is_member
                FROM groups g
                JOIN users o ON o.id = g.owner_id
                WHERE (g.privacy = 'public' OR EXISTS(
                           SELECT 1 FROM group_members gm
                           WHERE gm.group_id = g.id AND gm.user_id = ?))
                  AND ((o.age_band = '18+') = (? = '18+')
                       OR EXISTS(SELECT 1 FROM group_members gm
                                 WHERE gm.group_id = g.id
                                   AND gm.user_id = ?))
                  AND (? = '' OR g.kind = ?)
                ORDER BY member_count DESC, g.created_at ASC
                LIMIT ?
                """,
                (viewer["id"], viewer["id"], viewer["age_band"],
                 viewer["id"], kind, kind, limit)).fetchall()
        self._send_json({"data": [self._api_community_row(r) for r in rows]})

    def api_v1_community(self, slug: str) -> None:
        """API v1: одна спільнота; приватна для не-учасника — 404."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._problem(HTTPStatus.UNAUTHORIZED, "unauthorized",
                                     "Потрібна авторизація")
            row = conn.execute(
                """
                SELECT g.slug, g.name, g.description, g.privacy, g.rules,
                       g.language, g.city, g.category, g.kind, g.created_at,
                       (SELECT COUNT(*) FROM group_members gm
                        WHERE gm.group_id = g.id) AS member_count,
                       (SELECT COUNT(*) FROM posts p
                        WHERE p.group_id = g.id
                          AND p.status = 'published' AND p.held = 0)
                           AS post_count,
                       EXISTS(SELECT 1 FROM group_members gm
                              WHERE gm.group_id = g.id AND gm.user_id = ?)
                           AS is_member,
                       (SELECT u.username FROM users u
                        WHERE u.id = g.owner_id AND u.is_private = 0
                          AND u.age_band = '18+') AS owner_username
                FROM groups g
                JOIN users o ON o.id = g.owner_id
                WHERE g.slug = ? COLLATE NOCASE
                  AND (g.privacy = 'public' OR EXISTS(
                           SELECT 1 FROM group_members gm
                           WHERE gm.group_id = g.id AND gm.user_id = ?))
                  AND ((o.age_band = '18+') = (? = '18+')
                       OR EXISTS(SELECT 1 FROM group_members gm
                                 WHERE gm.group_id = g.id
                                   AND gm.user_id = ?))
                """,
                (viewer["id"], slug, viewer["id"], viewer["age_band"],
                 viewer["id"])).fetchone()
        if row is None:
            return self._problem(HTTPStatus.NOT_FOUND, "not-found",
                                 "Спільноту не знайдено")
        data = self._api_community_row(row)
        data["rules"] = row["rules"]
        # Власника показуємо лише публічного дорослого: приватні й
        # неповнолітні власники через API не розкриваються.
        data["owner"] = ({"username": row["owner_username"]}
                         if row["owner_username"] else None)
        self._send_json({"data": data})

    def api_users(self) -> None:
        query_text = (self.query.get("q", [""])[0] or "").strip()[:LIMITS["search"]]
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._send_json(
                    {"ok": False, "error": "Потрібно увійти."},
                    HTTPStatus.UNAUTHORIZED)
            if not query_text:
                return self._send_json({"ok": True, "users": []})
            like = like_pattern(query_text)
            rows = conn.execute(
                "SELECT username, display_name, bio FROM users"
                " WHERE is_private = 0 AND age_band = '18+' AND id != ?"
                " AND (username LIKE ? ESCAPE '\\'"
                " OR display_name LIKE ? ESCAPE '\\')"
                " AND NOT EXISTS (SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = users.id)"
                "  OR (b.blocker_id = users.id AND b.blocked_id = ?))"
                " ORDER BY username ASC LIMIT 20",
                (viewer["id"], like, like, viewer["id"], viewer["id"]),
            ).fetchall()
        self._send_json({"ok": True, "users": [dict(r) for r in rows]})

    # -- дії ------------------------------------------------------------------





    def api_vapid_public_key(self) -> None:
        key = os.environ.get("VAPID_PUBLIC_KEY", "")
        self._send_json({"ok": bool(key), "public_key": key})






    def api_call_status(self, call_id: int) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            call = self._call_row(conn, call_id, user["id"])
            if call is None:
                return self._error("Дзвінок не знайдено.",
                                   HTTPStatus.NOT_FOUND)
        self._send_json({"id": call["id"], "mode": call["mode"],
                         "status": call["status"],
                         "caller": call["caller_username"],
                         "callee": call["callee_username"]})

    @staticmethod
    def api_arena(self):
        """Same-site cookie + CSRF in the opening frame, never in the URL."""
        origin = self.headers.get("Origin")
        if not self.server.wakeups.enabled:
            return self.send_error(503)
        if (self.command != "GET" or self.headers.get("Upgrade", "").lower() != "websocket"
                or origin not in self._allowed_origins() or len(self.headers.get_all("Origin", [])) != 1
                or (os.getenv("COOKIE_SECURE") == "1" and not origin.startswith("https://"))):
            return self.send_error(403)

        def viewer(conn):
            user = self.current_user(conn)
            if (not self._chat_session(user) or self._is_restricted(user)
                    or (user["banned_until"] and user["banned_until"] > now_iso())):
                return None
            return user

        with connect(self.db_path) as conn:
            user = viewer(conn)
            if not user:
                return self.send_error(401)
            uid = user["id"]

        def verify(conn, hello):
            user = viewer(conn)
            if (not user or user["id"] != uid or not isinstance(hello, dict)
                    or not isinstance(hello.get("csrf"), str) or not hello["csrf"].isascii()
                    or not hmac.compare_digest(hello["csrf"], user["csrf_token"])
                    or not isinstance(hello.get("peer"), str)):
                raise LookupError
            if hello["peer"] == "" and type(hello.get("id")) is int and hello["id"] < 0:
                mid = hello["id"]
                game = self.server.practice.sport(uid, 0, mid)
                return (uid, 0, mid), game, [0, 0], 0, True
            peer = self._together_partner(conn, user, hello["peer"], "board")
            if not peer or not self._chat_allowed(conn, user, "direct", peer["id"]):
                raise LookupError
            pid, mid = peer["id"], hello.get("id")
            if type(mid) is not int or not 0 < abs(mid) < 2**53:
                raise ValueError
            if mid < 0:
                game = self.server.practice.sport(uid, pid, mid)
                return (uid, pid, mid), game, [0, 0], 0, True
            floor = chat_organization.state(conn, uid, pid)[1]
            found = chat_boards.cards(conn, uid, pid, [mid], floor)
            if (not found or found[0]["status"] != "active"
                    or found[0]["game"] not in chat_solo.SPORTS or not found[0]["board"].get("live")):
                raise LookupError
            card = found[0]
            return (*sorted((uid, pid)), mid), card["game"], card["board"]["scores"], card["me"], False

        def authenticate(hello):
            nonlocal opening
            with connect(self.db_path) as conn:
                checked = verify(conn, hello)
            opening = hello
            return checked

        def save(scores, done, winner):
            # Persist only points, never pointer packets. Always recheck membership
            # in the write transaction so a closed/hidden match cannot be revived.
            with connect(self.db_path) as conn:
                conn.execute("BEGIN IMMEDIATE")
                (low, high, mid), _, before, _, _ = verify(conn, opening)
                if sum(scores) != sum(before)+1 or min(a-b for a,b in zip(scores, before)) < 0:
                    raise LookupError
                state = dict(chat_boards.live_card(), scores=list(scores), winner=winner, done=done)
                conn.execute("""UPDATE chat_boards SET data=?, status=?, revision=revision+1, expires=?
                                WHERE message_id=? AND status='active'""",
                             (json.dumps(state), "complete" if done else "active",
                              int(time.time())+chat_boards.TTL, mid))
                self._note_change(conn, low, high, mid)
            for target in (low, high):
                self.server.wakeups.notify(target, b"m")

        opening = None
        with self.server.tables.reserve(uid) as granted:
            if not granted:
                return self.send_error(503)
            try:
                chat_sockets.serve(self, origin, uid, authenticate, save)
            except (OSError, sqlite3.Error):
                self.close_connection = True

    def api_events(self):
        hub = self.server.wakeups
        if not hub.enabled:
            return self.send_error(503)
        origin = self.headers.get("Origin")
        if (self.command != "GET" or self.headers.get("Upgrade", "").lower() != "websocket"
                or origin not in self._allowed_origins() or len(self.headers.get_all("Origin", [])) != 1
                or (os.getenv("COOKIE_SECURE") == "1" and not origin.startswith("https://"))):
            return self.send_error(403)
        token = self._session_cookie_value()
        if not token:
            return self.send_error(401)
        digest = _token_hash(token)

        def session_user():
            cutoff = (datetime.now(timezone.utc) - timedelta(days=SESSION_IDLE_DAYS)).isoformat(timespec="seconds")
            with connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT user_id FROM sessions WHERE token_hash = ? AND expires_at > ?"
                    " AND (last_seen_at = '' OR last_seen_at > ?)",
                    (digest, now_iso(), cutoff)).fetchone()
                return row[0] if row else None

        user_id = session_user()
        if user_id is None:
            return self.send_error(401)
        with hub.listen(user_id) as reader:
            if reader is None:
                return self.send_error(503)
            try:
                realtime.serve(self, reader, origin, lambda: session_user() == user_id)
            except (OSError, sqlite3.Error):
                self.close_connection = True

    def api_radio_library(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            result = radio_library.read(conn, user["id"])
        self._send_json(result)

    def api_discovery(self) -> None:
        if self.query.get("videos") == ["1"]:
            return self._send_json(discovery.video_edition())
        if "image" in self.query:
            data = discovery.photo(self.query["image"][0])
            if not data:
                return self._send_json({}, 404)
            return self._send_bytes(data, "image/jpeg", extra_headers=[
                ("Cache-Control", "public, max-age=1800")])
        self._send_json(discovery.edition())

    def api_radio(self) -> None:
        """Fetch public metadata only. Keep sessions and chat data on Orysa."""
        with connect(self.db_path) as conn:
            if self._require_user(conn) is None:
                return
        try:
            if self.query.keys() == {"now"}:
                station, = self.query["now"]
                return self._send_json(radio_directory.now_playing(station))
            region, = self.query.get("region", ["UA"])
            if self.query.keys() - {"region"}:
                raise ValueError
            result = radio_directory.directory(region)
        except ValueError:
            return self._send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
        self._send_json(result)

    def api_poll(self) -> None:
        """Об'єднаний поллінг масштабу: бейджі + вхідні дзвінки одним
        запитом і одним з'єднанням замість кількох поллерів."""
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            stale = self._ring_cutoff()
            if conn.execute(
                    "SELECT 1 FROM calls WHERE callee_id = ?"
                    " AND status = 'ringing' AND created_at < ?"
                    " LIMIT 1", (user["id"], stale)).fetchone():
                with conn:
                    conn.execute(
                        "UPDATE calls SET status = 'missed', ended_at = ?"
                        " WHERE callee_id = ? AND status = 'ringing'"
                        " AND created_at < ?",
                        (now_iso(), user["id"], stale))
            row = chat_counts(conn, user)
            inbox = chat_spaces.inbox_stamp(conn, user["id"]) if self.headers.get("X-Orysa-Inbox") == "1" else None
            calls = conn.execute(
                "SELECT c.id, c.mode, c.created_at,"
                " u.username AS caller_username,"
                " u.display_name AS caller_name"
                " FROM calls c JOIN users u ON u.id = c.caller_id"
                " WHERE c.callee_id = ? AND c.status = 'ringing'"
                " AND c.created_at >= ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = c.caller_id)"
                "  OR (b.blocker_id = c.caller_id AND b.blocked_id = ?))"
                " ORDER BY c.id DESC LIMIT 5",
                (user["id"], stale, user["id"], user["id"])).fetchall()
        self._send_json({
            "unread_messages": row["m"],
            "unread_notifications": row["n"],
            "unread_total": row["m"] + row["n"] - row["duplicate"],
            "inbox": inbox,
            "viewer": user["username"],
            "version": APP_VERSION,
            "incoming": [
                {"id": r["id"], "mode": r["mode"],
                 "from": r["caller_username"], "name": r["caller_name"]}
                for r in calls]})

    def api_calls_incoming(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            # Пропущені: дзвінки старші за 60 с без відповіді.
            stale = self._ring_cutoff()
            # Sweep лише своїх прострочених (індекс callee), полінг не
            # пише глобально кожні 5 с.
            if conn.execute(
                    "SELECT 1 FROM calls WHERE callee_id = ?"
                    " AND status = 'ringing' AND created_at < ?"
                    " LIMIT 1", (user["id"], stale)).fetchone():
                with conn:
                    conn.execute(
                        "UPDATE calls SET status = 'missed', ended_at = ?"
                        " WHERE callee_id = ? AND status = 'ringing'"
                        " AND created_at < ?",
                        (now_iso(), user["id"], stale))
            rows = conn.execute(
                "SELECT c.id, c.mode, c.created_at,"
                " u.username AS caller_username,"
                " u.display_name AS caller_name"
                " FROM calls c JOIN users u ON u.id = c.caller_id"
                " WHERE c.callee_id = ? AND c.status = 'ringing'"
                " AND c.created_at >= ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = c.caller_id)"
                "  OR (b.blocker_id = c.caller_id AND b.blocked_id = ?))"
                " ORDER BY c.id DESC LIMIT 5",
                (user["id"], stale, user["id"], user["id"])).fetchall()
        self._send_json({"incoming": [
            {"id": r["id"], "mode": r["mode"],
             "from": r["caller_username"], "name": r["caller_name"]}
            for r in rows]})

    def api_call_signal_poll(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            rows = conn.execute(
                "SELECT s.*, u.username AS sender_username"
                " FROM webrtc_signals s JOIN users u ON u.id = s.sender_id"
                " WHERE s.recipient_id = ? AND s.delivered_at IS NULL"
                " AND s.call_id IS NOT NULL"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = s.sender_id)"
                "  OR (b.blocker_id = s.sender_id AND b.blocked_id = ?))"
                " ORDER BY s.id ASC LIMIT 50",
                (user["id"], user["id"], user["id"])).fetchall()
            if rows:
                with conn:
                    conn.executemany(
                        "UPDATE webrtc_signals SET delivered_at = ?"
                        " WHERE id = ?",
                        [(now_iso(), row["id"]) for row in rows])
        self._send_json({"signals": [
            {"id": row["id"], "call_id": row["call_id"],
             "from": row["sender_username"], "kind": row["kind"],
             "payload": json.loads(row["payload"])} for row in rows]})

    def api_group_call_state(self, room_id: int) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            room = self._group_call_room(conn, room_id)
            if room is None:
                return self._error("Дзвінок не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            _, _, problem = self._group_call_channel(
                conn, room["group_slug"], room["channel_id"], user)
            if problem:
                return self._error(problem[0], problem[1])
            state = self._group_call_state(conn, room, user)
        self._send_json(state)

    def api_group_call_signal_poll(self, room_id: int) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            room = self._group_call_room(conn, room_id)
            if room is None:
                return self._error("Дзвінок не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            participant = conn.execute(
                "SELECT 1 FROM group_call_participants WHERE room_id = ?"
                " AND user_id = ? AND left_at IS NULL"
                " AND kicked_at IS NULL", (room_id, user["id"])).fetchone()
            if participant is None or room["status"] != "active":
                return self._error("Ви не у цьому дзвінку.",
                                   HTTPStatus.FORBIDDEN)
            rows = conn.execute(
                "SELECT s.*, u.username AS sender_username"
                " FROM webrtc_signals s JOIN users u ON u.id = s.sender_id"
                " WHERE s.recipient_id = ? AND s.delivered_at IS NULL"
                " AND s.group_call_id = ?"
                " AND NOT EXISTS(SELECT 1 FROM blocks b WHERE"
                "  (b.blocker_id = ? AND b.blocked_id = s.sender_id)"
                "  OR (b.blocker_id = s.sender_id AND b.blocked_id = ?))"
                " ORDER BY s.id ASC LIMIT 100",
                (user["id"], room_id, user["id"], user["id"])).fetchall()
            if rows:
                with conn:
                    conn.executemany(
                        "UPDATE webrtc_signals SET delivered_at = ?"
                        " WHERE id = ?",
                        [(now_iso(), row["id"]) for row in rows])
        self._send_json({"signals": [{
            "id": row["id"], "group_call_id": row["group_call_id"],
            "from": row["sender_username"], "from_id": row["sender_id"],
            "kind": row["kind"], "payload": json.loads(row["payload"]),
        } for row in rows]})

    def api_live_signal_poll(self) -> None:
        with connect(self.db_path) as conn:
            user = self._require_user(conn)
            if user is None:
                return
            rows = conn.execute(
                """
                SELECT s.*, u.username AS sender_username
                FROM webrtc_signals s JOIN users u ON u.id = s.sender_id
                WHERE s.recipient_id = ? AND s.delivered_at IS NULL
                  AND s.call_id IS NULL AND s.group_call_id IS NULL
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = ? AND b.blocked_id = s.sender_id)
                      OR (b.blocker_id = s.sender_id AND b.blocked_id = ?))
                ORDER BY s.id ASC LIMIT 50
                """, (user["id"], user["id"], user["id"])).fetchall()
            if rows:
                with conn:
                    conn.executemany(
                        "UPDATE webrtc_signals SET delivered_at = ?"
                        " WHERE id = ?",
                        [(now_iso(), row["id"]) for row in rows])
        self._send_json({"signals": [
            {"id": row["id"], "from": row["sender_username"],
             "kind": row["kind"], "payload": json.loads(row["payload"])}
            for row in rows]})


    def api_product_preview(self, submission_id: int) -> None:
        """Превʼю посадки: конфіг аватара з річчю на шаблоні слота."""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._error("Потрібно увійти.", HTTPStatus.UNAUTHORIZED)
            row = conn.execute(
                "SELECT * FROM product_submissions WHERE id = ?",
                (submission_id,)).fetchone()
            if row is None:
                return self._error("Продукт не знайдено.",
                                   HTTPStatus.NOT_FOUND)
            if row["brand_id"] != viewer["id"] and not viewer["is_admin"]:
                return self._error("Превʼю доступне бренду й модерації.",
                                   HTTPStatus.FORBIDDEN)
        template = SLOT_TEMPLATES[row["slot"]]
        config = avatar_config_of(viewer)
        config[template["field"]] = template["value"]
        if row["color"] in {v for v, _ in
                            AVATAR_OPTIONS[template["color_field"]]}:
            config[template["color_field"]] = row["color"]
        self._send_json({
            "ok": True, "title": row["title"], "slot": row["slot"],
            "status": row["status"], "avatar_config": config,
            "fit": json.loads(row["fit_json"] or "{}"),
            "quality": json.loads(row["quality_json"] or "{}"),
            "skin_budget": SKIN_BUDGET})

    def api_brand_report(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None or not viewer["is_business"]:
                return self._error("Кабінет бренду — для бізнес-сторінок.",
                                   HTTPStatus.FORBIDDEN)
            stats = self._brand_stats(conn, viewer["id"])
        self._send_json({
            "ok": True, "brand": viewer["business_name"],
            "revenue_coins": stats["revenue_coins"],
            "wearing_now": stats["wearing_now"],
            "editions": [{
                "id": e["id"], "title": e["title"],
                "edition_size": e["edition_size"], "minted": e["minted"],
                "owners": e["owners"], "resales": e["resales"],
                "price_coins": e["price_coins"],
                "release_at": e["release_at"],
            } for e in stats["editions"]],
            "note": "Тестовий режим: монети зароблені, не реальні гроші."})
