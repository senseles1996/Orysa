"""Moderation, reports, appeals methods."""

class ModerationMixin:
    """Reports, moderation queue, appeals, blocks."""

    def page_moderation(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            if not viewer["is_admin"]:
                return self._error("Доступ лише для модераторів.",
                                   HTTPStatus.FORBIDDEN)
            reports = conn.execute(
                """
                SELECT r.*, u.username AS reporter_name,
                       p.body AS post_body, p.author_id AS post_author_id,
                       pu.username AS post_author_name,
                       tu.username AS target_user_name,
                       co.body AS comment_body, cu.username AS comment_author_name,
                       me.body AS message_body, mu.username AS message_author_name,
                       st.body AS story_body, su.username AS story_author_name,
                       gr.name AS group_name, gu.username AS group_owner_name,
                       lv.title AS live_title, lu.username AS live_host_name
                FROM reports r
                JOIN users u ON u.id = r.reporter_id
                LEFT JOIN posts p ON r.target_type = 'post' AND p.id = r.target_id
                LEFT JOIN users pu ON pu.id = p.author_id
                LEFT JOIN users tu ON r.target_type = 'user' AND tu.id = r.target_id
                LEFT JOIN comments co ON r.target_type = 'comment' AND co.id = r.target_id
                LEFT JOIN users cu ON cu.id = co.author_id
                LEFT JOIN messages me ON r.target_type = 'message' AND me.id = r.target_id
                LEFT JOIN users mu ON mu.id = me.sender_id
                LEFT JOIN stories st ON r.target_type = 'story' AND st.id = r.target_id
                LEFT JOIN users su ON su.id = st.user_id
                LEFT JOIN groups gr ON r.target_type = 'group' AND gr.id = r.target_id
                LEFT JOIN users gu ON gu.id = gr.owner_id
                LEFT JOIN live_sessions lv ON r.target_type = 'live' AND lv.id = r.target_id
                LEFT JOIN users lu ON lu.id = lv.host_id
                WHERE r.status = 'open'
                ORDER BY r.priority DESC,
                         (SELECT COUNT(*) FROM reports r2
                          WHERE r2.target_type = r.target_type
                            AND r2.target_id = r.target_id
                            AND r2.status = 'open') DESC,
                         r.id ASC LIMIT 100
                """).fetchall()
        type_labels = {"post": "допис", "user": "користувач",
                       "comment": "коментар", "message": "повідомлення",
                       "story": "історія", "group": "спільнота",
                       "live": "ефір"}
        items = []
        for report in reports:
            live_fields = {
                "post": (report["post_author_name"], report["post_body"]),
                "user": (report["target_user_name"], ""),
                "comment": (report["comment_author_name"],
                            report["comment_body"]),
                "message": (report["message_author_name"],
                            report["message_body"]),
                "story": (report["story_author_name"], report["story_body"]),
                "group": (report["group_owner_name"], report["group_name"]),
                "live": (report["live_host_name"], report["live_title"]),
            }
            author_name, snippet = live_fields.get(
                report["target_type"], (None, None))
            if not snippet and report["snapshot"]:
                try:
                    snap = json.loads(report["snapshot"])
                    author_name = author_name or snap.get("author_name")
                    snippet = snap.get("snippet") or ""
                except (ValueError, TypeError):
                    pass
            target = (f'{type_labels.get(report["target_type"], report["target_type"])} '
                      f'@{esc(author_name or "?")}: '
                      f'«{esc((snippet or "[вміст недоступний]")[:200])}»')
            if report["target_type"] == "user":
                delete_btn = ""
            else:
                delete_btn = f"""
                <form method="post" action="/moderation/reports/{report["id"]}/delete-post"
                      class="inline-form" data-confirm="Видалити вміст і закрити скаргу?">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-secondary">{self._p('Видалити вміст')}</button>
                </form>"""
            items.append(f"""
            <section class="card mod-card">
              <p><strong>Скарга #{report["id"]}</strong> від
                 @{esc(report["reporter_name"])} на {target}</p>
              <p class="muted">Категорія: {esc(REPORT_CATEGORIES.get(report["category"], (report["category"], 0))[0])}
                 · пріоритет {report["priority"]} · Причина: {esc(report["reason"])} ·
                 {esc(format_datetime(report["created_at"]))}</p>
              {''.join(
                  f'<form method="post" class="inline-form" '
                  f'action="/moderation/reports/{report["id"]}/{act}">'
                  f'<input type="hidden" name="csrf_token" '
                  f'value="{esc(viewer["csrf_token"])}">'
                  f'<button type="submit" class="btn btn-secondary">{label}</button>'
                  f'</form> '
                  for act, label in (("warn", icon("warn") + " Попередження/страйк"),
                                     ("restrict", icon("mute") + " Обмежити 7 днів"),
                                     ("ban7", icon("ban") + " Бан 7 днів"),
                                     ("ban30", icon("ban") + " Бан 30 днів"),
                                     ("ban-permanent", icon("ban") + " Бан назавжди")))}
              <form method="post" action="/moderation/reports/{report["id"]}/resolve"
                    class="inline-form">
                <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                <button type="submit" class="btn btn-primary">{self._p('Закрити без дій')}</button>
              </form>
              {delete_btn}
            </section>""")
        listing = "".join(items) or f'<section class="card empty"><p>{icon("check")} Відкритих скарг немає</p></section>'
        with connect(self.db_path) as conn:
            appeals = conn.execute(
                "SELECT a.*, u.username FROM appeals a"
                " JOIN users u ON u.id = a.user_id"
                " WHERE a.status = 'open' ORDER BY a.id ASC"
                " LIMIT 100").fetchall()
            radio_suggestions = radio_library.pending(conn)
            community_radio = radio_library.approved(conn)
            held_posts = conn.execute(
                "SELECT p.id, p.body, p.held_reason, u.username FROM posts p"
                " JOIN users u ON u.id = p.author_id"
                " WHERE p.held = 1 ORDER BY p.id ASC LIMIT 50").fetchall()
        appeals_html = "".join(
            f'<section class="card mod-card"><p><strong>Апеляція #{a["id"]}</strong>'
            f' від @{esc(a["username"])}: {esc(a["body"])}</p>'
            + "".join(
                f'<form method="post" class="inline-form" '
                f'action="/moderation/appeals/{a["id"]}/{act}">'
                f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">'
                f'<button type="submit" class="btn btn-secondary">{label}</button>'
                f'</form> '
                for act, label in (("overturn", "Скасувати санкцію"),
                                   ("uphold", "Лишити в силі")))
            + "</section>" for a in appeals)
        held_html = "".join(
            f'<section class="card mod-card"><p>{icon("shield")} На модерації: допис'
            f' @{esc(h["username"])}: {esc(h["body"][:200])}'
            f'<br><span class="muted">{esc(h["held_reason"])}</span></p></section>'
            for h in held_posts)
        # Pending addresses are text, never live links or media sources.
        stations_html = "".join(
            f'<section class="card mod-card"><strong>{esc(item["name"])}</strong>'
            f'<p dir="ltr"><code>{esc(item["url"])}</code></p>'
            '<form method="post" action="/moderation/radio/approve">'
            f'<input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">'
            f'<input type="hidden" name="id" value="{esc(item["id"])}">'
            '<label><input type="checkbox" name="reviewed" value="1" required> '
            'Перевірено публічну адресу, безпечність, відтворення й дозвіл станції.</label>'
            '<button type="submit" class="btn btn-primary">Додати для всіх</button></form>'
            '<form method="post" action="/moderation/radio/dismiss">'
            f'<input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">'
            f'<input type="hidden" name="id" value="{esc(item["id"])}">'
            '<button type="submit" class="btn btn-secondary">Відхилити</button>'
            '</form></section>' for item in radio_suggestions)
        published_html = "".join(
            f'<section class="card mod-card"><strong>{esc(item["name"])}</strong>'
            f'<p dir="ltr"><code>{esc(item["stream"])}</code></p>'
            '<form method="post" action="/moderation/radio/remove" data-confirm="Прибрати станцію з каталогу?">'
            f'<input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">'
            f'<input type="hidden" name="id" value="{esc(sid)}">'
            '<button type="submit" class="btn btn-secondary">Прибрати з каталогу</button>'
            '</form></section>' for sid, item in community_radio.items())
        self._send_html(self._page(
            "Модерація",
            "<h1>Черга модерації</h1>" + listing
            + ("<h2>Запропоновані радіостанції</h2>" + stations_html if stations_html else "")
            + ("<h2>Радіо від спільноти</h2>" + published_html if published_html else "")
            + ("<h2>Апеляції</h2>" + appeals_html if appeals_html else "")
            + ("<h2>Автофільтр спаму</h2>" + held_html if held_html else ""),
            viewer))

    def action_report(self, target_type: str, target_id: int) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        reason = str(data.get("reason") or "").strip()[:300]
        category = str(data.get("category") or "other").strip().lower()
        if category not in REPORT_CATEGORIES:
            conn.close()
            return self._error("Невідома категорія скарги.",
                               HTTPStatus.BAD_REQUEST)
        if target_type not in REPORT_TARGET_TYPES:
            conn.close()
            return self._error("Невідомий тип скарги.",
                               HTTPStatus.BAD_REQUEST)
        target = self._report_target(conn, user, target_type, target_id)
        if target is None:
            conn.close()
            return self._error("Об'єкт скарги не знайдено.",
                               HTTPStatus.NOT_FOUND)
        if target["author_id"] == user["id"]:
            conn.close()
            return self._error("Не можна скаржитися на власний вміст.",
                               HTTPStatus.BAD_REQUEST)
        snapshot = json.dumps({
            "author_id": target["author_id"],
            "author_name": target["author_name"],
            "snippet": (target["snippet"] or "")[:300],
            "media_name": target["media_name"],
        }, ensure_ascii=False)
        # Одна відкрита скарга від користувача на ціль — без спаму черги.
        duplicate = conn.execute(
            "SELECT 1 FROM reports WHERE reporter_id = ? AND target_type = ?"
            " AND target_id = ? AND status = 'open'",
            (user["id"], target_type, target_id)).fetchone()
        if duplicate:
            # Дублікат не глушить ескалацію: тяжча категорія піднімає
            # пріоритет відкритої скарги й тригерить провізорний hold.
            new_priority = REPORT_CATEGORIES[category][1]
            with conn:
                conn.execute(
                    "UPDATE reports SET category = ?, priority = ?,"
                    " reason = ? WHERE reporter_id = ? AND target_type = ?"
                    " AND target_id = ? AND status = 'open' AND priority < ?",
                    (category, new_priority, reason, user["id"], target_type,
                     target_id, new_priority))
                self._provisional_hold(conn, target_type, target_id, category)
            conn.close()
            if self._wants_json():
                return self._send_json({"ok": True, "duplicate": True})
            return self._back("/")
        with conn:
            conn.execute(
                "INSERT INTO reports (reporter_id, target_type, target_id,"
                " category, priority, reason, snapshot, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], target_type, target_id, category,
                 REPORT_CATEGORIES[category][1], reason, snapshot,
                 now_iso()))
            self._provisional_hold(conn, target_type, target_id, category)
            record_event(conn, user["id"], "report_filed",
                         {"category": category, "target": target_type})
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True}, HTTPStatus.CREATED)
        else:
            self._back("/")

    @staticmethod
    def action_moderate(self, report_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Доступ лише для модераторів.", HTTPStatus.FORBIDDEN)
        report = conn.execute("SELECT * FROM reports WHERE id = ?",
                              (report_id,)).fetchone()
        if report is None:
            conn.close()
            return self._error("Скаргу не знайдено.", HTTPStatus.NOT_FOUND)
        # Цільовий користувач санкцій — для кожного типу скарги
        # (message→sender, story→user, group→owner, live→host);
        # якщо вміст уже зник, автора беремо зі знімка скарги.
        target_user_id = None
        post_row = None
        content_row = None
        if report["target_type"] == "post":
            post_row = conn.execute(
                "SELECT * FROM posts WHERE id = ?",
                (report["target_id"],)).fetchone()
            content_row = post_row
            target_user_id = post_row["author_id"] if post_row else None
        elif report["target_type"] == "user":
            target_user_id = report["target_id"]
        elif report["target_type"] == "comment":
            content_row = conn.execute(
                "SELECT * FROM comments WHERE id = ?",
                (report["target_id"],)).fetchone()
            target_user_id = (content_row["author_id"]
                              if content_row else None)
        elif report["target_type"] == "message":
            content_row = conn.execute(
                "SELECT * FROM messages WHERE id = ?",
                (report["target_id"],)).fetchone()
            target_user_id = (content_row["sender_id"]
                              if content_row else None)
        elif report["target_type"] == "story":
            content_row = conn.execute(
                "SELECT * FROM stories WHERE id = ?",
                (report["target_id"],)).fetchone()
            target_user_id = (content_row["user_id"]
                              if content_row else None)
        elif report["target_type"] == "group":
            content_row = conn.execute(
                "SELECT * FROM groups WHERE id = ?",
                (report["target_id"],)).fetchone()
            target_user_id = (content_row["owner_id"]
                              if content_row else None)
        elif report["target_type"] == "live":
            content_row = conn.execute(
                "SELECT * FROM live_sessions WHERE id = ?",
                (report["target_id"],)).fetchone()
            target_user_id = (content_row["host_id"]
                              if content_row else None)
        if target_user_id is None and report["snapshot"]:
            try:
                target_user_id = json.loads(
                    report["snapshot"]).get("author_id")
            except (ValueError, TypeError, AttributeError):
                pass
        image_name = post_row["image_name"] if post_row else None
        extra_media: list = []
        if report["target_type"] == "story" and content_row:
            extra_media.append(content_row["image_name"])
        if report["target_type"] == "message" and content_row:
            extra_media.append(content_row["attach_name"] if content_row["attach_kind"] == "circle"
                               else content_row["voice_name"])
        now = datetime.now(timezone.utc)
        with conn:
            if action == "delete-post" and content_row is not None \
                    and report["target_type"] != "post":
                snap_body = ""
                if report["target_type"] == "comment":
                    snap_body = content_row["body"]
                    conn.execute("DELETE FROM comments WHERE id = ?",
                                 (report["target_id"],))
                elif report["target_type"] == "message":
                    snap_body = content_row["body"]
                    self._remove_message(conn, content_row)
                elif report["target_type"] == "story":
                    snap_body = content_row["body"]
                    conn.execute("DELETE FROM stories WHERE id = ?",
                                 (report["target_id"],))
                elif report["target_type"] == "group":
                    snap_body = content_row["name"]
                    conn.execute("DELETE FROM groups WHERE id = ?",
                                 (report["target_id"],))
                elif report["target_type"] == "live":
                    snap_body = content_row["title"]
                    conn.execute(
                        "UPDATE live_sessions SET ended_at = ?"
                        " WHERE id = ? AND ended_at IS NULL",
                        (now_iso(), report["target_id"]))
                conn.execute(
                    "INSERT INTO moderation_evidence (report_id,"
                    " target_type, target_id, snapshot, media_name,"
                    " created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (report_id, report["target_type"],
                     report["target_id"],
                     json.dumps({"body": snap_body,
                                 "author_id": target_user_id,
                                 "category": report["category"]},
                                ensure_ascii=False),
                     extra_media[0] if extra_media else None, now_iso()))
            if action == "delete-post" and post_row is not None:
                # Карантин доказів: знімок і медіа зберігаються для
                # апеляцій/правоохоронців, публічно вміст зникає.
                snapshot = json.dumps({
                    "body": post_row["body"],
                    "author_id": post_row["author_id"],
                    "image_name": image_name,
                    "created_at": post_row["created_at"],
                    "category": report["category"],
                }, ensure_ascii=False)
                conn.execute(
                    "INSERT INTO moderation_evidence (report_id,"
                    " target_type, target_id, snapshot, media_name,"
                    " created_at) VALUES (?, 'post', ?, ?, ?, ?)",
                    (report_id, report["target_id"], snapshot, image_name,
                     now_iso()))
                if image_name:
                    source = Path(self.upload_dir) / image_name
                    quarantine = (Path(self.upload_dir).parent
                                  / "quarantine-evidence")
                    quarantine.mkdir(parents=True, exist_ok=True)
                    if source.is_file():
                        (quarantine / image_name).write_bytes(
                            source.read_bytes())
                conn.execute("DELETE FROM posts WHERE id = ?",
                             (report["target_id"],))
            if action in ("delete-post", "warn", "restrict", "ban7",
                          "ban30", "ban-permanent") and target_user_id:
                expires = None
                if report["category"] not in SEVERE_CATEGORIES:
                    expires = (now + timedelta(days=90)).isoformat(
                        timespec="seconds")
                conn.execute(
                    "INSERT INTO strikes (user_id, category, reason,"
                    " report_id, moderator_id, created_at, expires_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (target_user_id, report["category"], report["reason"],
                     report_id, user["id"], now_iso(), expires))
                if action == "restrict":
                    conn.execute(
                        "UPDATE users SET restricted_until = ? WHERE id = ?",
                        ((now + timedelta(days=7)).isoformat(
                            timespec="seconds"), target_user_id))
                elif action in ("ban7", "ban30", "ban-permanent"):
                    days = {"ban7": 7, "ban30": 30}.get(action)
                    until = ((now + timedelta(days=days)).isoformat(
                        timespec="seconds") if days
                        else "9999-12-31T00:00:00+00:00")
                    conn.execute(
                        "UPDATE users SET banned_until = ? WHERE id = ?",
                        (until, target_user_id))
                    conn.execute(
                        "DELETE FROM sessions WHERE user_id = ?",
                        (target_user_id,))
                    conn.execute(
                        "UPDATE api_tokens SET revoked_at = ?"
                        " WHERE user_id = ? AND revoked_at IS NULL",
                        (now_iso(), target_user_id))
            conn.execute(
                "UPDATE reports SET status = 'resolved', resolved_at = ?"
                " WHERE id = ?", (now_iso(), report_id))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, ?, ?, ?)",
                (user["id"], f"moderation_{action}",
                 f"report={report_id} category={report['category']}"
                 f" target_user={target_user_id}", now_iso()))
        conn.close()
        if action == "delete-post":
            self._remove_media_file(image_name)
            for extra in extra_media:
                self._remove_media_file(extra)
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/moderation")

    def action_create_appeal(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        body = str(data.get("body") or "").strip()[:2000]
        if len(body) < 10:
            conn.close()
            return self._error("Опишіть апеляцію (від 10 символів).",
                               HTTPStatus.BAD_REQUEST)
        strike_id = None
        raw = str(data.get("strike_id") or "").strip()
        if raw:
            try:
                strike_id = int(raw)
            except ValueError:
                conn.close()
                return self._error("Некоректний страйк.",
                                   HTTPStatus.BAD_REQUEST)
            own = conn.execute(
                "SELECT 1 FROM strikes WHERE id = ? AND user_id = ?",
                (strike_id, user["id"])).fetchone()
            if own is None:
                conn.close()
                return self._error("Страйк не знайдено.",
                                   HTTPStatus.NOT_FOUND)
        with conn:
            conn.execute(
                "INSERT INTO appeals (user_id, strike_id, body, created_at)"
                " VALUES (?, ?, ?, ?)",
                (user["id"], strike_id, body, now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True}, HTTPStatus.CREATED)
        else:
            self._back("/settings")

    def action_moderate_appeal(self, appeal_id: int, action: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Доступ лише для модераторів.",
                               HTTPStatus.FORBIDDEN)
        appeal = conn.execute("SELECT * FROM appeals WHERE id = ?",
                              (appeal_id,)).fetchone()
        if appeal is None or appeal["status"] != "open":
            conn.close()
            return self._error("Апеляцію не знайдено.", HTTPStatus.NOT_FOUND)
        # Апеляцію розглядає інший модератор, не автор страйку (№86).
        if appeal["strike_id"]:
            strike = conn.execute(
                "SELECT moderator_id FROM strikes WHERE id = ?",
                (appeal["strike_id"],)).fetchone()
            admins = conn.execute(
                "SELECT COUNT(*) FROM users WHERE is_admin = 1"
            ).fetchone()[0]
            if strike is not None and strike["moderator_id"] == user["id"] \
                    and admins > 1:
                conn.close()
                return self._error(
                    "Апеляцію має розглянути інший модератор.",
                    HTTPStatus.FORBIDDEN)
        with conn:
            conn.execute(
                "UPDATE appeals SET status = ?, resolved_at = ? WHERE id = ?",
                ("overturned" if action == "overturn" else "upheld",
                 now_iso(), appeal_id))
            if action == "overturn":
                if appeal["strike_id"]:
                    conn.execute("DELETE FROM strikes WHERE id = ?",
                                 (appeal["strike_id"],))
                conn.execute(
                    "UPDATE users SET banned_until = NULL,"
                    " restricted_until = NULL WHERE id = ?",
                    (appeal["user_id"],))
            conn.execute(
                "INSERT INTO audit_log (user_id, action, detail, created_at)"
                " VALUES (?, ?, ?, ?)",
                (user["id"], f"moderation_appeal_{action}",
                 f"appeal={appeal_id} user={appeal['user_id']}", now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._back("/moderation")
