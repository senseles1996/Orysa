"""Help, beta, install methods."""

class HelpBetaMixin:
    """Help pages, beta application, install."""

    def page_help(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        query = (parse_qs(urlparse(self.path).query).get("q", [""])[0]
                 .strip().lower())
        items = []
        for slug, (title, text) in help_articles.ARTICLES.items():
            if query and query not in (title + " " + text).lower():
                continue
            items.append(f'<div class="person"><div class="person-meta">'
                         f'<a class="author-name" href="/help/{slug}">{esc(title)}</a>'
                         f'</div></div>')
        content = f"""
        <h1>{self._p('Довідка')}</h1>
        <form method="get" action="/help" class="search-form">
          <input type="search" name="q" enterkeyhint="search" value="{esc(query)}"
                 placeholder="Що сталося?" aria-label="Пошук у довідці">
          <button type="submit" class="btn btn-secondary">{self._p('Знайти')}</button>
        </form>
        <section class="card people-list">{''.join(items) or '<p class="muted">Нічого не знайдено. Напишіть підтримці нижче.</p>'}</section>
        {self._help_contact_form(viewer)}"""
        self._send_html(self._page("Довідка", content, viewer))

    def page_install(self) -> None:
        """Public, shareable setup page. No token or account link in the QR."""
        with connect(self.db_path) as conn:
            self.current_user(conn)
        uk = self._language() == "uk"

        def label(ua, en):
            return ua if uk else en

        title = label("Встановити Orysa", "Install Orysa")
        content = f"""
        <div class="intro">
          <div class="app-mark"><img src="/static/icon-192.png" width="88" height="88" alt=""></div>
          <h1>Orysa</h1>
          <p id="tag">{label("Стрічка, чати й ефіри в один дотик", "Feed, chats and live streams in one tap")}</p>
          <figure id="scan" hidden>
            <img src="/static/install-qr.svg" width="164" height="164" alt="{esc(title)}">
            <figcaption>{label("Скануй камерою телефона", "Scan with your phone camera")}</figcaption>
          </figure>
        </div>
        <div class="steps">
          <section id="guide">
            <h2>{label("На початковий екран", "Add to Home Screen")}</h2>
            <div id="choice" role="group" aria-label="{label("Пристрій", "Device")}" hidden>
              <button type="button" aria-controls="ios">iPhone / iPad</button>
              <button type="button" aria-controls="android">Android</button>
            </div>
            <div id="ios">
              <h3>Safari</h3>
              <ol>
                <li>{icon("globe")}<span>{label("Відкрий цю сторінку в", "Open this page in")} <b>Safari</b>.</span></li>
                <li>{icon("share")}<span>{label("Натисни", "Tap")} <b>{label("«Поширити»", "Share")}</b> {label("на панелі або в меню браузера.", "in the toolbar or browser menu.")}</span></li>
                <li>{icon("plus")}<span>{label("Вибери", "Choose")} <b>{label("«На Початковий екран»", "Add to Home Screen")}</b> {label("і натисни «Додати».", "and tap Add.")}</span></li>
              </ol>
              <details><summary>{label("Немає цього пункту?", "Can’t find the option?")}</summary>
                <p>{label("Унизу меню «Поширити» відкрий «Редагувати дії» й додай «На Початковий екран». Якщо є перемикач «Відкрити як вебпрограму», увімкни його.", "At the bottom of the Share menu, tap Edit Actions and add Add to Home Screen. If you see Open as Web App, turn it on.")}</p>
              </details>
            </div>
            <div id="android">
              <h3>Chrome</h3>
              <ol>
                <li>{icon("globe")}<span>{label("Відкрий цю сторінку в", "Open this page in")} <b>Chrome</b>.</span></li>
                <li>{icon("dots")}<span>{label("У меню браузера вибери «На головний екран» або «Установити й створити ярлик».", "In the browser menu, choose Add to Home screen or Install and create shortcut.")}</span></li>
                <li>{icon("check")}<span>{label("Підтвердь встановлення Orysa.", "Confirm installation of Orysa.")}</span></li>
              </ol>
            </div>
          </section>
          <div class="actions">
            <button type="button" id="prompt" class="primary" hidden>{icon("install")}{title}</button>
            <a href="/" id="open" class="primary">{label("Відкрити Orysa", "Open Orysa")}</a>
            <button type="button" id="send" hidden>{icon("share")}{label("Поділитися", "Share")}</button>
            <button type="button" id="copy" hidden>{icon("chain")}{label("Копіювати лінк", "Copy link")}</button>
          </div>
          <input type="url" id="manual" readonly hidden aria-label="{label("Посилання", "Link")}">
          <p id="notice" role="status"></p>
        </div>"""
        self._send_html(self._page(title, content, body_class="install-page"))

    def page_offline(self) -> None:
        content = """
        <section class="card empty">
          <h1>Ви офлайн</h1>
          <p>Orysa не може з'єднатися з мережею. Перевірте інтернет і
             спробуйте ще раз — ваші дані на місці.</p>
          <p><a class="btn btn-primary" href="/">Спробувати знову</a></p>
        </section>"""
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
        self._send_html(self._page("Офлайн", content, viewer))


    @staticmethod
    def action_beta_apply(self) -> None:
        if self._rate_limited("register", self._client_ip()):
            return
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        name = str(data.get("name") or "").strip()[:60]
        interest = str(data.get("interest") or "look")
        if interest not in ("look", "video", "design", "brand", "community"):
            interest = "look"
        contact = str(data.get("contact") or "").strip()[:120]
        if not name or not contact or not data.get("agree"):
            return self._error("Вкажіть ім'я й погодьтеся з правилами бети.",
                               HTTPStatus.BAD_REQUEST)
        with connect(self.db_path) as conn:
            with conn:
                conn.execute(
                    "INSERT INTO beta_applications (name, language, device,"
                    " interest, note, contact, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (name, str(data.get("language") or "").strip()[:10],
                     str(data.get("device") or "").strip()[:60], interest,
                     str(data.get("note") or "").strip()[:500], contact,
                     now_iso()))
        if self._wants_json():
            self._send_json({"ok": True}, HTTPStatus.CREATED)
        else:
            self._redirect("/beta?applied=1")

    def page_beta(self) -> None:
        """Закрита бета (№65): заявка, інвайт, фідбек, бейдж тестера.

        Жодної зовнішньої розсилки: коди створює лише оператор і передає
        сам; у базі лише хеш коду. Хвилі відкриваються за метриками.
        """
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            stats = conn.execute(
                "SELECT (SELECT COUNT(*) FROM users WHERE beta_tester = 1)"
                " AS testers, (SELECT COUNT(*) FROM beta_feedback)"
                " AS feedback, (SELECT COUNT(*) FROM beta_applications"
                " WHERE status = 'new') AS applications").fetchone()
            my_feedback = []
            admin_invites = []
            admin_applications = []
            if viewer is not None and viewer["is_admin"]:
                admin_invites = conn.execute(
                    "SELECT id, wave, uses, max_uses, expires_at,"
                    " revoked_at FROM beta_invites"
                    " ORDER BY id DESC LIMIT 20").fetchall()
                admin_applications = conn.execute(
                    "SELECT id, name, contact, language, interest, status"
                    " FROM beta_applications WHERE status = 'new'"
                    " ORDER BY id LIMIT 20").fetchall()
            if viewer is not None:
                my_feedback = conn.execute(
                    "SELECT kind, status, created_at FROM beta_feedback"
                    " WHERE user_id = ? ORDER BY id DESC LIMIT 10",
                    (viewer["id"],)).fetchall()
        csrf = esc(viewer["csrf_token"]) if viewer else ""
        applied_html = ('<section class="card" role="status"><h2>'
                        'Заявку отримано</h2><p>Запрошення передасть '
                        'оператор особисто. Подавати ще раз не треба.</p>'
                        '</section>'
                        if self.query.get("applied", [""])[0] == "1"
                        else "")
        admin_form = ""
        if viewer is not None and viewer["is_admin"]:
            invite_rows = "".join(
                f"<li>#{r['id']} · хвиля {r['wave']} · "
                f"{r['uses']}/{r['max_uses']} · до "
                f"{esc(format_date(r['expires_at']))}"
                + (" · відкликано" if r["revoked_at"] else
                   f' <form method="post" action="/beta/invites/revoke"'
                   f' class="inline-form">'
                   f'<input type="hidden" name="csrf_token" value="{csrf}">'
                   f'<input type="hidden" name="invite_id" value="{r["id"]}">'
                   f'<button class="btn btn-ghost" type="submit">'
                   f'Відкликати</button></form>')
                + "</li>" for r in admin_invites)
            application_rows = "".join(
                f"<li>{esc(r['name'])} · {esc(r['contact'])} · "
                f"{esc(r['language'])} · {esc(r['interest'])}"
                + "".join(
                    f' <form method="post"'
                    f' action="/beta/applications/status"'
                    f' class="inline-form">'
                    f'<input type="hidden" name="csrf_token" value="{csrf}">'
                    f'<input type="hidden" name="application_id"'
                    f' value="{r["id"]}">'
                    f'<input type="hidden" name="status" value="{st}">'
                    f'<button class="btn btn-ghost" type="submit">'
                    f'{label}</button></form>'
                    for st, label in (("invited", "Запрошено"),
                                      ("declined", "Відхилити")))
                + "</li>" for r in admin_applications)
            admin_form = f"""
        <section class="card"><h2>Оператор: створити інвайт</h2>
          <form method="post" action="/beta/invites" class="form">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <label>Хвиля <select name="wave">
              <option value="0">0 — внутрішня</option>
              <option value="1" selected>1 — закрита (100)</option>
              <option value="2">2 — розширена</option>
              <option value="3">3 — передпублічна</option></select></label>
            <label>Використань <input type="number" name="max_uses"
              min="1" max="100" value="1"></label>
            <label>Днів дії <input type="number" name="days"
              min="1" max="90" value="30"></label>
            <button class="btn btn-primary" type="submit">Створити код</button>
          </form>
          <p class="muted">Код показується один раз; у базі лише його хеш.
          Нових заявок: {stats["applications"]}.</p>
          <ul>{invite_rows or "<li>Інвайтів ще немає.</li>"}</ul>
          <h3>Заявки</h3><ul>{application_rows or "<li>Нових заявок немає.</li>"}</ul></section>"""
        redeem_form = ""
        feedback_form = ""
        if viewer is not None:
            badge = ("Ви бета-тестер"
                     + (f" хвилі {viewer['beta_wave']}"
                        if viewer["beta_wave"] is not None else "")
                     if viewer["beta_tester"] else "Ще не тестер")
            redeem_form = f"""
        <section class="card"><h2>{badge}</h2>
          <form method="post" action="/beta/redeem" class="form">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <label>Код запрошення
              <input type="text" name="code" maxlength="64" required
                     autocomplete="off"></label>
            <button class="btn btn-primary" type="submit">Активувати</button>
          </form></section>"""
            rows = "".join(
                f"<li>{esc(r['kind'])} · {esc(r['status'])} · "
                f"{esc(format_date(r['created_at']))}</li>"
                for r in my_feedback)
            feedback_form = f"""
        <section class="card"><h2>Фідбек бети</h2>
          <form method="post" action="/beta/feedback" class="form">
            <input type="hidden" name="csrf_token" value="{csrf}">
            <label>Тип <select name="kind">
              <option value="bug">Баг</option>
              <option value="idea" selected>Ідея</option>
              <option value="friction">Незручно</option>
              <option value="survey">Тижневий опитувальник</option>
              </select></label>
            <label>Оцінка 1–5 (необов'язково)
              <input type="number" name="rating" min="1" max="5"></label>
            <label>Сторінка <input type="text" name="page" maxlength="120"
              placeholder="/avatar"></label>
            <label>Повідомлення <textarea name="body" rows="4"
              maxlength="2000" required></textarea></label>
            <button class="btn btn-primary" type="submit">Надіслати</button>
          </form>
          <p class="muted">Без винагороди за позитивну оцінку і без
          примусу. Ваші звернення:</p><ul>{rows or '<li>Ще немає.</li>'}</ul>
        </section>"""
        content = f"""
        <h1>{icon('flask')} Закрита бета Orysa</h1>
        <section class="card">
          <p>Хвилі 100 → 300–500 → 1000 відкриваються за метриками
          (активація ≥60%, D7 ≥20%), а не за датою. Тестерів зараз:
          {stats["testers"]}, фідбеку отримано: {stats["feedback"]}.</p>
          <p class="muted">Бета нічого не продає за реальні гроші.
          Підлітки — окрема пізніша хвиля без фінансових механік.</p>
        </section>
        {admin_form}{redeem_form}{feedback_form}
        {applied_html}
        <section class="card"><h2>Заявка на участь</h2>
          <form method="post" action="/beta/apply" class="form">
            <label>Ім'я або нік <input type="text" name="name"
              maxlength="60" required></label>
            <label>Мова <input type="text" name="language" maxlength="10"
              placeholder="uk"></label>
            <label>Пристрій <input type="text" name="device" maxlength="60"
              placeholder="Android / iPhone / комп'ютер"></label>
            <label>Чим хочете займатися <select name="interest">
              <option value="look">Образ і гардероб</option>
              <option value="video">Відео</option>
              <option value="design">Дизайн речей</option>
              <option value="brand">Бренд</option>
              <option value="community">Спільнота</option></select></label>
            <label>Контакт для запрошення (email або @нік)
              <input type="text" name="contact" maxlength="120" required
                     autocomplete="email"></label>
            <label>Коротко про себе <textarea name="note" rows="3"
              maxlength="500"></textarea></label>
            <label><input type="checkbox" name="agree" value="1" required>
              Погоджуюся з правилами бети</label>
            <button class="btn btn-primary" type="submit">Подати заявку</button>
          </form>
          <p class="muted">Заявка не надсилає листів і нічого не обіцяє:
          запрошення передає оператор особисто.</p></section>"""
        self._send_html(self._page("Закрита бета", content, viewer))


    def action_beta_create_invite(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Інвайти створює лише оператор.",
                               HTTPStatus.FORBIDDEN)
        try:
            wave = min(3, max(0, int(data.get("wave") or 1)))
            max_uses = min(100, max(1, int(data.get("max_uses") or 1)))
            days = min(90, max(1, int(data.get("days") or 30)))
        except (TypeError, ValueError):
            conn.close()
            return self._error("Некоректні параметри інвайта.",
                               HTTPStatus.BAD_REQUEST)
        code = "ORYSA-" + secrets.token_urlsafe(12)
        expires = (datetime.now(timezone.utc)
                   + timedelta(days=days)).isoformat(timespec="seconds")
        with conn:
            conn.execute(
                "INSERT INTO beta_invites (code_hash, created_by, wave,"
                " max_uses, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (_token_hash(code), user["id"], wave, max_uses, expires,
                 now_iso()))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "code": code, "wave": wave,
                             "max_uses": max_uses, "expires_at": expires},
                            HTTPStatus.CREATED)
        else:
            self._send_html(self._page(
                "Інвайт створено",
                f"<h1>{icon("flask")} Інвайт хвилі {wave}</h1><section class=\"card\">"
                f"<p>Код (показується один раз): <code>{esc(code)}</code></p>"
                f"<p class=\"muted\">Використань: {max_uses}, діє до "
                f"{esc(format_date(expires))}. Передайте особисто.</p>"
                "<p><a href=\"/beta\">До бети</a></p></section>", user))

    def action_beta_revoke_invite(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Інвайти відкликає лише оператор.",
                               HTTPStatus.FORBIDDEN)
        try:
            invite_id = int(data.get("invite_id") or 0)
        except (TypeError, ValueError):
            invite_id = 0
        with conn:
            cur = conn.execute(
                "UPDATE beta_invites SET revoked_at = ?"
                " WHERE id = ? AND revoked_at IS NULL",
                (now_iso(), invite_id))
        conn.close()
        if cur.rowcount != 1:
            return self._error("Інвайт не знайдено або вже відкликано.",
                               HTTPStatus.BAD_REQUEST)
        if self._wants_json():
            self._send_json({"ok": True, "revoked": invite_id})
        else:
            self._redirect("/beta?revoked=1")

    def action_beta_application_status(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if not user["is_admin"]:
            conn.close()
            return self._error("Заявки обробляє лише оператор.",
                               HTTPStatus.FORBIDDEN)
        status = str(data.get("status") or "")
        if status not in ("invited", "declined"):
            conn.close()
            return self._error("Некоректний статус заявки.",
                               HTTPStatus.BAD_REQUEST)
        try:
            application_id = int(data.get("application_id") or 0)
        except (TypeError, ValueError):
            application_id = 0
        with conn:
            cur = conn.execute(
                "UPDATE beta_applications SET status = ?"
                " WHERE id = ? AND status = 'new'",
                (status, application_id))
        conn.close()
        if cur.rowcount != 1:
            return self._error("Заявку не знайдено або вже оброблено.",
                               HTTPStatus.BAD_REQUEST)
        if self._wants_json():
            self._send_json({"ok": True, "status": status})
        else:
            self._redirect("/beta")

    def action_beta_redeem(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        code = str(data.get("code") or "").strip()
        if user["is_ai"]:
            conn.close()
            return self._error("ШІ-персонажі не є тестерами.",
                               HTTPStatus.FORBIDDEN)
        invite = conn.execute(
            "SELECT * FROM beta_invites WHERE code_hash = ?",
            (_token_hash(code),)).fetchone() if code else None
        if (invite is None or invite["revoked_at"]
                or invite["uses"] >= invite["max_uses"]
                or (invite["expires_at"] and invite["expires_at"] < now_iso())):
            conn.close()
            return self._error("Код запрошення недійсний або вичерпаний.",
                               HTTPStatus.BAD_REQUEST)
        with conn:
            cur = conn.execute(
                "UPDATE beta_invites SET uses = uses + 1 WHERE id = ?"
                " AND uses < max_uses AND revoked_at IS NULL",
                (invite["id"],))
            if cur.rowcount != 1:
                conn.close()
                return self._error("Код запрошення вже вичерпаний.",
                                   HTTPStatus.BAD_REQUEST)
            conn.execute(
                "UPDATE users SET beta_tester = 1, beta_wave = ?"
                " WHERE id = ?", (invite["wave"], user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "beta_tester": True,
                             "wave": invite["wave"]})
        else:
            self._redirect("/beta?tester=1")

    def action_beta_feedback(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        kind = str(data.get("kind") or "idea")
        if kind not in ("bug", "idea", "friction", "survey"):
            kind = "idea"
        body = str(data.get("body") or "").strip()[:2000]
        if not body:
            conn.close()
            return self._error("Напишіть повідомлення фідбеку.",
                               HTTPStatus.BAD_REQUEST)
        rating = None
        if str(data.get("rating") or "").strip():
            try:
                rating = min(5, max(1, int(data["rating"])))
            except (TypeError, ValueError):
                rating = None
        with conn:
            cur = conn.execute(
                "INSERT INTO beta_feedback (user_id, kind, rating, body,"
                " page, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], kind, rating, body,
                 str(data.get("page") or "").strip()[:120], now_iso()))
            feedback_id = cur.lastrowid
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "id": feedback_id},
                            HTTPStatus.CREATED)
        else:
            self._redirect("/beta?feedback=1")
