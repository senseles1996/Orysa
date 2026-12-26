"""Missions, collections, seasons methods."""

class MissionsMixin:
    """Missions, collections, seasonal content."""

    def page_missions(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            progress = mission_progress(conn, viewer["id"])
            claimed = {row["mission_key"] for row in conn.execute(
                "SELECT mission_key FROM mission_claims WHERE user_id = ?",
                (viewer["id"],)).fetchall()}
            crates = conn.execute(
                "SELECT COUNT(*) AS c FROM crates"
                " WHERE user_id = ? AND opened_at IS NULL",
                (viewer["id"],)).fetchone()["c"]
            history = conn.execute(
                "SELECT * FROM crates WHERE user_id = ? AND opened_at IS NOT NULL"
                " ORDER BY id DESC LIMIT 10", (viewer["id"],)).fetchall()
        cards = []
        for mission in MISSIONS:
            done = progress[mission["metric"]] >= mission["target"]
            current = min(progress[mission["metric"]], mission["target"])
            percent = round(current / mission["target"] * 100)
            if mission["key"] in claimed:
                action = '<span class="muted">Нагороду отримано ✓</span>'
            elif done:
                action = f"""
                <form method="post" action="/missions/{mission["key"]}/claim">
                  <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                  <button type="submit" class="btn btn-primary">{self._p('Забрати ящик')} {icon('bag')}</button>
                </form>"""
            else:
                action = f'<span class="muted">{current} / {mission["target"]}</span>'
            cards.append(f"""
            <section class="card mission">
              <div class="mission-meta">
                <strong>{esc(mission["title"])}</strong>
                <span class="muted">{esc(mission["description"])}</span>
                <div class="progress" role="progressbar"
                     aria-label="{esc(mission["title"])}"
                     aria-valuenow="{percent}" aria-valuemin="0"
                     aria-valuemax="100"
                     aria-valuetext="{current} / {mission["target"]}">
                  <div class="progress-fill" aria-hidden="true"
                       data-pct="{percent}"></div></div>
              </div>
              {action}
            </section>""")
        odds = " · ".join(
            f"{RARITY_LABELS[r]} — {CRATE_ODDS[r]}%"
            for r in ("rare", "epic", "legendary"))
        history_items = "".join(
            f'<li>{esc(dict(AVATAR_OPTIONS[h["reward_field"]])[h["reward_value"]])} '
            f'<span class="rarity-tag rarity-{h["reward_rarity"]}">'
            f'{esc(RARITY_LABELS[h["reward_rarity"]])}</span> '
            f'<span class="muted">{esc(format_date(h["opened_at"]))}</span></li>'
            for h in history if h["reward_field"] and
            h["reward_value"] in ITEM_RARITY.get(h["reward_field"], {}))
        history_html = (f'<section class="card"><h2>{self._p('Історія відкриттів')}</h2>'
                        f'<ul class="crate-history">{history_items}</ul></section>'
                        if history_items else "")
        lang = self._language(viewer)
        week_items = "".join(
            f"<li><strong>{c['day']}. "
            f"{esc(c['title'] if lang == 'uk' else c['title_en'])}</strong> — "
            f"{esc(c['action'] if lang == 'uk' else c['action_en'])} "
            f"<span class=\"muted\">({esc(c['reward'] if lang == 'uk' else c['reward_en'])})</span></li>"
            for c in catalogs.WEEK_CHALLENGES)
        week_html = f"""
        <section class="card">
          <h2>{self._p('Перший тиждень')}</h2>
          <ol>{week_items}</ol>
          <p class="muted">{self._p('Пропустив день — прогрес не згорає, доробляєш будь-коли. Без таймерів тиску.')}</p>
        </section>"""
        content = f"""
        <h1>{self._p('Місії та нагороди')}</h1>
        <section class="card crate-card">
          <div class="crate-visual" aria-hidden="true">{icon("gift", "icon crate-icon")}</div>
          <div>
            <p><strong>Нагородних ящиків: {crates}</strong></p>
            <p class="muted">Усередині — одна косметична річ, якої у вас ще немає.
               Ймовірності: {esc(odds)}. Ящики заробляються лише активністю
               й не продаються.</p>
            <form method="post" action="/crates/open" id="crate-open-form">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <input type="hidden" name="idem" value="{secrets.token_urlsafe(12)}">
              <button type="submit" class="btn btn-primary" id="crate-open"
                      {"disabled" if crates == 0 else ""}>Відкрити ящик</button>
            </form>
            <p id="crate-result" role="status"></p>
          </div>
        </section>
        {''.join(cards)}
        {week_html}
        {history_html}"""
        self._send_html(self._page("Місії", content, viewer))

    def page_collections(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            self._sweep_gift_tickets(conn, viewer["id"])
            owned = owned_items(conn, viewer["id"])
        owned = {(key, value) for key, value in owned
                 if value in ITEM_RARITY.get(key, {})}
        total = sum(len(v) for v in ITEM_RARITY.values())
        sections = []
        for rarity in ("mythic", "legendary", "epic", "rare", "common"):
            cards = []
            for field in ITEM_FIELDS:
                for value, item_rarity in ITEM_RARITY[field].items():
                    if item_rarity != rarity:
                        continue
                    label = dict(AVATAR_OPTIONS[field])[value]
                    have = (field, value) in owned
                    gift_form = ""
                    if have and rarity != "common":
                        gift_form = f"""
                      <details>
                        <summary>{icon('gift')} {self._p('Подарувати')}</summary>
                        <form method="post" action="/gifts" class="form"
                              data-confirm="Подарувати «{esc(label)}»? Річ перейде іншому користувачу.">
                          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                          <input type="hidden" name="idem" value="{secrets.token_urlsafe(12)}">
                          <input type="hidden" name="field" value="{esc(field)}">
                          <input type="hidden" name="value" value="{esc(value)}">
                          <input type="text" name="username" required
                                 placeholder="@ім'я користувача"
                                 aria-label="Кому подарувати" autocapitalize="none" spellcheck="false">
                          <input type="text" name="message" maxlength="200"
                                 placeholder="Повідомлення (необов'язково)"
                                 aria-label="Повідомлення">
                          <button type="submit" class="btn btn-secondary">{self._p('Надіслати подарунок')}</button>
                        </form>
                        <form method="post" action="/gift-link" class="form"
                              data-confirm="Створити посилання-подарунок «{esc(label)}»? Річ чекатиме в ескроу 30 днів.">
                          <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
                          <input type="hidden" name="field" value="{esc(field)}">
                          <input type="hidden" name="value" value="{esc(value)}">
                          <button type="submit" class="btn">{icon('gift')} {self._p('Подарунок за посиланням')}</button>
                        </form>
                      </details>"""
                    cards.append(f"""
                    <div class="item-card rarity-border-{rarity}{"" if have else " item-locked"}">
                      <span class="item-icon">{icon("check") if have else icon("lock")}</span>
                      <strong>{esc(label)}</strong>
                      <span class="muted">{esc(AVATAR_LABELS[field])}</span>
                      <span class="rarity-tag rarity-{rarity}">{esc(RARITY_LABELS[rarity])}</span>
                      {gift_form}
                    </div>""")
            if cards:
                sections.append(
                    f'<h2>{esc(RARITY_LABELS[rarity])} речі</h2>'
                    f'<div class="item-rail">{"".join(cards)}</div>')
        percent = round(len(owned) / total * 100) if total else 0
        content = f"""
        <h1>{self._p('Мої колекції')}</h1>
        <section class="card">
          <p><strong>{len(owned)} з {total}</strong> речей зібрано ({percent}%)</p>
          <div class="progress" role="progressbar" aria-valuenow="{percent}"
               aria-valuemin="0" aria-valuemax="100">
            <div class="progress-fill" data-pct="{percent}"></div>
          </div>
          <p class="muted">Нові речі відкриваються з нагородних ящиків, які
             заробляються активністю: дописами, коментарями, місіями.
             Жодного платного азарту — лише косметика.</p>
          <p><a class="btn btn-primary" href="/me?tab=wardrobe">{self._p('Приміряти')}</a></p>
        </section>
        {''.join(sections)}
        <h2>{self._p('Колекції моди')}</h2>
        <p class="muted">12 колекцій по 8 речей. Повний образ збирається без
           платної випадковості; міфічні речі — лише сезонні нагороди
           за активність, пропущене повертається наступного року.</p>
        {''.join(
            f'<section class="card"><h3>{esc(c["label"])}'
            f' <span class="muted">{esc(c["label_en"])}</span></h3>'
            f'<div class="item-rail">' + ''.join(
                f'<div class="item-card rarity-border-{i["rarity"]}">'
                f'<strong>{esc(i["label"])}</strong>'
                f'<span class="rarity-tag rarity-{i["rarity"]}">'
                f'{esc(RARITY_LABELS[i["rarity"]])}</span></div>'
                for i in c["items"]) + '</div></section>'
            for c in catalogs.FASHION_COLLECTIONS)}"""
        self._send_html(self._page("Колекції", content, viewer))


    def action_completion(self, post_id: int) -> None:
        """Додивлення відео: частка 0..1 одним запитом при свайпі далі."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            fraction = float(data.get("fraction"))
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректна частка перегляду.",
                               HTTPStatus.BAD_REQUEST)
        fraction = max(0.0, min(1.0, fraction))
        # sec-fresh4 P1-1: дія за id лише на видимий допис (інакше оракул
        # існування + навчання інтересів за чужими тегами).
        if self._post_visible(conn, user["id"], post_id) is None:
            conn.close()
            return self._error("Допис не знайдено.", HTTPStatus.NOT_FOUND)
        if not self._personalizes(conn, user["id"]):
            conn.close()
            return self._send_json({"ok": True})
        # Only the first crossing counts. A loop, page reload or parallel
        # request must not credit the same completion again.
        with immediate(conn):
            previous = conn.execute(
                "SELECT fraction FROM post_completions WHERE user_id = ? AND post_id = ?",
                (user["id"], post_id)).fetchone()
            conn.execute(
                "INSERT INTO post_completions (user_id, post_id, fraction,"
                " created_at) VALUES (?, ?, ?, ?)"
                " ON CONFLICT(user_id, post_id) DO UPDATE SET"
                " fraction = MAX(fraction, excluded.fraction),"
                " created_at = excluded.created_at",
                (user["id"], post_id, fraction, now_iso()))
            if fraction >= 0.8 and (not previous or previous["fraction"] < 0.8):
                self._learn_interests(conn, user["id"], post_id, 0.5)
        conn.close()
        self._send_json({"ok": True})

    def action_claim_season(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        season = self._season_info()
        posts_count = conn.execute(
            "SELECT COUNT(*) AS c FROM posts"
            " WHERE author_id = ? AND created_at >= ? AND created_at < ?",
            (user["id"], season["start"].isoformat(timespec="seconds"),
             season["end"].isoformat(timespec="seconds"))).fetchone()["c"]
        if posts_count < season["challenge_target"]:
            conn.close()
            return self._error("Сезонний челендж ще не виконано.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO mission_claims (user_id, mission_key, claimed_at)"
                    " VALUES (?, ?, ?)", (user["id"], season["key"], now_iso()))
                conn.execute(
                    "INSERT INTO crates (user_id, source, created_at)"
                    " VALUES (?, ?, ?)",
                    (user["id"], season["key"], now_iso()))
                earn_coins(conn, user["id"], "season")
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Сезонну нагороду вже отримано.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "crate": True})
        else:
            self._redirect("/season")



    def action_claim_mission(self, key: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        mission = MISSION_BY_KEY.get(key)
        if mission is None:
            conn.close()
            return self._error("Місію не знайдено.", HTTPStatus.NOT_FOUND)
        progress = mission_progress(conn, user["id"])
        if progress[mission["metric"]] < mission["target"]:
            conn.close()
            return self._error("Місію ще не виконано.", HTTPStatus.BAD_REQUEST)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO mission_claims (user_id, mission_key, claimed_at)"
                    " VALUES (?, ?, ?)", (user["id"], key, now_iso()))
                conn.execute(
                    "INSERT INTO crates (user_id, source, created_at)"
                    " VALUES (?, ?, ?)", (user["id"], f"mission:{key}", now_iso()))
                earn_coins(conn, user["id"], "mission")
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Нагороду за цю місію вже отримано.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "crate": True})
        else:
            self._redirect("/missions")

    def action_season_pass(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, _ = ctx
        season = self._season_info()
        existing = conn.execute(
            "SELECT 1 FROM season_passes WHERE user_id = ?"
            " AND season_key = ?", (user["id"], season["key"])).fetchone()
        if existing:
            conn.close()
            return self._error("Сезонний пропуск уже ваш.",
                               HTTPStatus.BAD_REQUEST)
        try:
            with immediate(conn):
                if not self._spend_coins(conn, user["id"],
                                         SEASON_PASS_PRICE_COINS,
                                         "season_pass"):
                    raise _RaceLost
                # Чесний пропуск: expires_at = NULL, прогрес не згорає.
                conn.execute(
                    "INSERT INTO season_passes (user_id, season_key, track,"
                    " price_coins, purchased_at, expires_at)"
                    " VALUES (?, ?, 'premium', ?, ?, NULL)",
                    (user["id"], season["key"], SEASON_PASS_PRICE_COINS,
                     now_iso()))
        except (_RaceLost, sqlite3.IntegrityError):
            conn.close()
            return self._error(
                "Сезонний пропуск уже ваш або не вистачає монет.",
                HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "season": season["key"]},
                            HTTPStatus.CREATED)
        else:
            self._back("/season")
