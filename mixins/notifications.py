"""Notifications methods."""

class NotificationsMixin:
    """Notifications list and related actions."""

    def page_notifications(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            rows = conn.execute(
                """
                SELECT n.*, u.username AS actor_username, u.username,
                       u.display_name AS actor_name, u.display_name, u.avatar_config,
                       fr.id AS pending_request, a.follower_id AS follows_me,
                       mine.following_id AS i_follow
                FROM notifications n JOIN users u ON u.id = n.actor_id
                LEFT JOIN follow_requests fr ON n.kind = 'follow'
                    AND fr.requester_id = u.id AND fr.target_id = n.user_id
                LEFT JOIN follows a ON n.kind = 'follow'
                    AND a.follower_id = u.id AND a.following_id = n.user_id
                LEFT JOIN follows mine ON n.kind = 'follow'
                    AND mine.follower_id = n.user_id AND mine.following_id = u.id
                WHERE n.user_id = ? AND """ + chat_organization.VISIBLE_ALERT + """
                  AND (n.kind != 'follow' OR (
                      (u.age_band = '18+') = ?
                      AND (u.banned_until IS NULL OR u.banned_until <= ?)
                      AND (fr.id IS NOT NULL OR a.follower_id IS NOT NULL OR mine.following_id IS NOT NULL)))
                  AND NOT EXISTS(SELECT 1 FROM blocks b WHERE
                      (b.blocker_id = n.user_id AND b.blocked_id = n.actor_id)
                      OR (b.blocker_id = n.actor_id
                          AND b.blocked_id = n.user_id))
                ORDER BY n.id DESC LIMIT 100
                """,
                self._incoming_params(viewer)).fetchall()
            self._picture_urls(conn, viewer["id"], [r["username"] for r in rows])
            with conn:
                conn.execute(
                    "UPDATE notifications SET read_at = ?"
                    " WHERE user_id = ? AND read_at IS NULL",
                    (now_iso(), viewer["id"]))
        texts = {
            "like": "вподобав(ла) ваш допис",
            "comment": "прокоментував(ла) ваш допис",
            "follow": "підписався(лася) на вас",
            "message": "написав(ла) вам повідомлення",
            "mention": "згадав(ла) вас",
            "repost": "поділився(лася) вашим дописом",
            "gift": "подарував(ла) вам річ для аватара",
            "duet": "зробив(ла) дуєт із вашим відео",
            "collab": "запросив(ла) вас до співавторства або прийняв(ла) його",
            "watch": "виставив(ла) на продаж річ, за якою ви стежите",
            "offer": "надіслав(ла) пропозицію ціни на маркетплейсі",
            "referral": "зареєструвався(лася) за вашим запрошенням — ви обоє отримали набір",
        }
        icons = {"like": "heart", "comment": "comment", "follow": "person",
                 "message": "comment", "mention": "sparkles",
                 "repost": "repost", "gift": "gift", "duet": "play",
                 "collab": "users", "watch": "eye", "offer": "coin",
                 "referral": "gift"}
        # Бандлінг P2: однакові дії на один допис за день — одним рядком
        # «Анна і ще N людей вподобали ваш допис».
        bundled: list = []
        bundle_index: dict = {}
        for row in rows:
            if row["kind"] in ("like", "repost", "duet") and row["post_id"]:
                key = (row["kind"], row["post_id"],
                       row["created_at"][:10])
                if key in bundle_index:
                    bundle_index[key]["extra"] += 1
                    continue
                entry = {"row": row, "extra": 0}
                bundle_index[key] = entry
                bundled.append(entry)
            else:
                bundled.append({"row": row, "extra": 0})
        items = []
        for bundle in bundled:
            row = bundle["row"]
            description = texts.get(row["kind"], "")
            if row["kind"] == "message":
                href = f"/messages/{quote(row['actor_username'])}"
            elif row["kind"] in ("watch", "offer"):
                href = "/marketplace"
            elif row["kind"] == "follow":
                uk = self._language(viewer) == "uk"
                href = f"/profile/{quote(row['actor_username'])}"
                # Legacy "follow" events also represent requests and approvals.
                # Report the current relationship, never imply a reciprocal follow.
                if row["follows_me"]:
                    description = texts["follow"] if uk else "follows you"
                elif row["pending_request"]:
                    description = "хоче підписатися на вас" if uk else "wants to follow you"
                    href = "/connections?tab=requests&amp;q=" + quote(row["actor_username"], safe="")
                else:
                    description = "ви підписані на цей профіль" if uk else "you follow this account"
            elif row["post_id"]:
                href = f"/#post-{row['post_id']}"
            else:
                href = "/"
            unread_cls = " notif-unread" if not row["read_at"] else ""
            items.append(f"""
            <a class="person dialog{unread_cls}" href="{href}">
              {self._mini_avatar(row)}
              <span class="person-meta">
                <span><strong>{esc(row["actor_name"])}</strong>
                  {f'і ще {bundle["extra"]} людей ' if bundle["extra"] else ''}<span class="notif-icon">{icon(icons[row["kind"]]) if row["kind"] in icons else ""}</span>{esc(description)}</span>
                <span class="muted">{esc(relative_time(row["created_at"]))}</span>
              </span>
            </a>""")
        listing = "".join(items) or (
            '<p class="muted">Поки що тихо. Лайки, коментарі, підписки й '
            'повідомлення зʼявляться тут.</p>')
        content = (f'<h1>{self._p('Сповіщення')}</h1>'
                   f'<section class="card people-list">{listing}</section>')
        self._send_html(self._page("Сповіщення", content, viewer))
