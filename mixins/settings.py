"""Settings, profile, theme, language methods."""

class SettingsMixin:
    """User settings, profile editing, theme, language."""

    def page_settings(self) -> None:
        with connect(self.db_path) as conn:
            viewer = self.current_user(conn)
            if viewer is None:
                return self._redirect("/login")
            prefs = self._prefs(conn, viewer["id"])
            less_count = conn.execute(
                "SELECT COUNT(*) AS c FROM feed_less WHERE user_id = ?",
                (viewer["id"],)).fetchone()["c"]
            hidden_count = conn.execute(
                "SELECT COUNT(*) FROM feed_hidden_posts WHERE user_id = ?",
                (viewer["id"],)).fetchone()[0]
            follow_requests = conn.execute(
                "SELECT f.id, u.username, u.display_name " + self._incoming_from
                + " ORDER BY f.created_at LIMIT 100", self._incoming_params(viewer)).fetchall()
            close_friends = conn.execute(
                "SELECT u.username, u.display_name FROM close_friends cf"
                " JOIN users u ON u.id = cf.friend_id WHERE cf.owner_id = ?"
                " ORDER BY cf.created_at LIMIT 100", (viewer["id"],)).fetchall()
            following_people = conn.execute(
                "SELECT u.username, u.display_name FROM follows f"
                " JOIN users u ON u.id = f.following_id"
                " WHERE f.follower_id = ? ORDER BY u.display_name LIMIT 100",
                (viewer["id"],)).fetchall()
            api_tokens = conn.execute(
                "SELECT id, name, scope, last_used_at, expires_at,"
                " created_at FROM api_tokens WHERE user_id = ?"
                " AND revoked_at IS NULL ORDER BY id DESC",
                (viewer["id"],)).fetchall()
            passkeys = conn.execute(
                "SELECT id, label, created_at, last_used_at FROM passkeys"
                " WHERE user_id = ? ORDER BY id", (viewer["id"],)).fetchall()
            sessions = conn.execute(
                "SELECT token_hash, created_at, last_seen_at, user_agent"
                " FROM sessions WHERE user_id = ? AND expires_at > ?"
                " ORDER BY last_seen_at DESC LIMIT 50",
                (viewer["id"], now_iso())).fetchall()
        current_hash = _token_hash(self._session_cookie_value() or "")
        session_items = "".join(
            f'<li>{esc(format_datetime(sess["last_seen_at"] or sess["created_at"]))}'
            f' · {esc((sess["user_agent"] or "Невідомий пристрій")[:80])}'
            f'{" · <strong>Цей пристрій</strong>" if sess["token_hash"] == current_hash else ""}</li>'
            for sess in sessions)

        def checkbox(name: str, label: str) -> str:
            checked = " checked" if prefs[name] else ""
            return (f'<label class="check-row"><input type="checkbox" '
                    f'name="{name}" value="1"{checked}> {label}</label>')

        reminder_options = "".join(
            f'<option value="{value}"'
            f'{" selected" if prefs["time_reminder_minutes"] == value else ""}>'
            f'{label}</option>'
            for value, label in [(0, "Вимкнено"), (15, "Кожні 15 хвилин"),
                                 (30, "Кожні 30 хвилин"), (60, "Кожну годину")])
        email = viewer["email"] or ""
        if email and viewer["email_verified_at"]:
            email_status = f"<p>Email: <strong>{esc(email)}</strong> ✓ підтверджено</p>"
            resend_form = ""
        elif email:
            email_status = (f"<p>Email: <strong>{esc(email)}</strong> — "
                            "ще не підтверджено. Перевірте пошту.</p>")
            resend_form = f"""
            <form method="post" action="/settings/email/resend">
              <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
              <button type="submit" class="btn btn-secondary">
                Надіслати лист підтвердження ще раз</button>
            </form>"""
        else:
            email_status = ("<p class=\"muted\">Email не вказано. Додайте його, "
                            "щоб відновлювати пароль і входити за адресою.</p>")
            resend_form = ""
        current_lang = i18n.normalize(prefs.get("language"))
        language_options = "".join(
            f'<option value="{code}"{" selected" if code == current_lang else ""}>'
            f'{esc(i18n.native_name(code))}</option>'
            for code in i18n.LOCALES)
        content = f"""
        <h1>{self._p('Налаштування')}</h1>
        <section class="card" id="language" data-setting-note="{esc(i18n.native_name(current_lang))}">
          <h2>{icon('globe')} {self._t("language", current_lang)}</h2>
          <form method="post" action="/settings/language" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>{self._t("language", current_lang)}
              <select name="language">{language_options}</select>
            </label>
            <button type="submit" class="btn btn-primary">{self._p('Зберегти')}</button>
          </form>
        </section>
        {f'''
        <section class="card" id="age">
          <h2>{icon('clock')} {self._p('Вік')}</h2>
          <p class="muted">Якщо вам уже виповнилося 16 або 18, підтвердьте
             дату народження — обмеження знімуться. Дата не зберігається,
             лише вікова смуга.</p>
          <form method="post" action="/settings/age" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Дата народження
              <input type="date" name="date_of_birth" required></label>
            <label>Поточний пароль
              <input type="password" name="password" required
                     autocomplete="current-password"></label>
            <button type="submit" class="btn btn-primary">Підтвердити вік</button>
          </form>
        </section>''' if viewer["age_band"] != "18+" else ""}
        <section class="card" id="username" data-setting-note="@{esc(viewer['username'])}">
          <h2>{icon('person')} {self._p('Нік (username)')}</h2>
          <p class="muted">Ваш нік: <strong>@{esc(viewer["username"])}</strong>.
            Новий нік: 3–30 символів (латиниця, цифри, _). Змінювати можна
            раз на {USERNAME_CHANGE_COOLDOWN_DAYS} днів; старий нік одразу
            звільняється, а посилання на старий профіль перестануть працювати.</p>
          <form method="post" action="/settings/username" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Новий нік
              <input type="text" name="username" required
                     pattern="[A-Za-z0-9_]{{3,30}}" maxlength="30"
                     autocapitalize="none" spellcheck="false"
                     autocomplete="username">
              <span class="field-hint"></span>
            </label>
            <button type="submit" class="btn btn-primary">Змінити нік</button>
          </form>
        </section>
        <section class="card" id="security">
          <h2>{icon('lock')} {self._p('Email і пароль')}</h2>
          {email_status}
          {resend_form}
          <form method="post" action="/settings/email" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>{"Новий email" if email else "Email"}
              <input type="email" name="email" maxlength="{EMAIL_MAX}" required
                     autocomplete="email" autocapitalize="none" spellcheck="false">
            </label>
            <label>Поточний пароль
              <input type="password" name="password" required
                     maxlength="{LIMITS["password_max"]}"
                     autocomplete="current-password">
            </label>
            <button type="submit" class="btn btn-primary">{self._p('Зберегти email')}</button>
          </form>
          <form method="post" action="/settings/password" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Поточний пароль
              <input type="password" name="current_password" required
                     maxlength="{LIMITS["password_max"]}"
                     autocomplete="current-password">
            </label>
            <label>Новий пароль
              <input type="password" name="new_password" required
                     minlength="{LIMITS["password_min"]}"
                     maxlength="{LIMITS["password_max"]}"
                     autocomplete="new-password">
            </label>
            <button type="submit" class="btn btn-primary">{self._p('Змінити пароль')}</button>
          </form>
        </section>
        <section class="card" id="two-factor" data-enabled="{int(bool(viewer['totp_enabled_at']))}">
          <h2>{icon('shield')} {self._p('Двофакторна автентифікація (2FA)')}</h2>
          {f'<p>{icon("check")} Увімкнено. Вхід вимагає код із застосунку-автентифікатора.</p>' if viewer["totp_enabled_at"] else '<p class="muted">Код із застосунку-автентифікатора (TOTP) захищає акаунт, навіть якщо пароль витік.</p>'}
          {f"""
          <form method="post" action="/settings/2fa/disable" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <label>Пароль <input type="password" name="password" required
                   autocomplete="current-password"></label>
            <label>Код 2FA <input type="text" name="code" maxlength="6"
                   inputmode="numeric" autocomplete="one-time-code" required></label>
            <button type="submit" class="btn btn-secondary">{self._p('Вимкнути 2FA')}</button>
          </form>""" if viewer["totp_enabled_at"] else f"""
          <form method="post" action="/settings/2fa/setup" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <label>Пароль <input type="password" name="password" required
                   autocomplete="current-password"></label>
            <button type="submit" class="btn btn-primary">{self._p('Почати налаштування 2FA')}</button>
          </form>
          <form method="post" action="/settings/2fa/confirm" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <label>Код із застосунку <input type="text" name="code" maxlength="6"
                   inputmode="numeric" autocomplete="one-time-code" required></label>
            <button type="submit" class="btn btn-secondary">{self._p('Підтвердити й увімкнути')}</button>
          </form>"""}
        </section>
        <section class="card" id="student">
          <h2>{icon('cap')} Бейдж студента</h2>
          <p class="muted">Добровільно. Вкажіть університетську пошту —
          збережемо лише її домен, не саму адресу й не документи.
          Університет ніколи не отримує ваших приватних даних.</p>
          {f'<p>{icon("cap")} Студент: ' + esc(viewer["student_domain"]) + '</p>' if viewer["student_domain"] else ''}
          <form method="post" action="/settings/student" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <label>Університетська пошта
              <input type="email" name="student_email" maxlength="120"
                     placeholder="name@university.edu" autocapitalize="none" spellcheck="false"></label>
            <button type="submit" class="btn btn-secondary">Зберегти бейдж</button>
          </form>
          <form method="post" action="/settings/student" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer['csrf_token'])}">
            <input type="hidden" name="remove" value="1">
            <button type="submit" class="btn btn-secondary">Прибрати бейдж</button>
          </form>
        </section>
        <section class="card" id="passkeys">
          <h2>{icon('key')} Passkeys</h2>
          <p class="muted">Вхід Face ID, відбитком або PIN пристрою —
             без пароля й захищено від фішингу: ключ привʼязаний до
             домену Orysa й ніколи не покидає пристрій. Пароль і 2FA
             лишаються запасним шляхом.</p>
          <ul>{''.join(
              f'<li>{esc(pk["label"] or "Passkey")} · додано '
              f'{esc(format_datetime(pk["created_at"]))}'
              + (f' · востаннє {esc(format_datetime(pk["last_used_at"]))}'
                 if pk["last_used_at"] else '')
              + f' <form method="post" class="inline-form" '
                f'action="/settings/passkeys/{pk["id"]}/delete">'
                f'<input type="hidden" name="csrf_token" '
                f'value="{esc(viewer["csrf_token"])}">'
                f'<button type="submit" class="btn btn-secondary">'
                f'Видалити</button></form></li>'
              for pk in passkeys) or '<li class="muted">Ще немає passkey.</li>'}</ul>
          <label>Назва пристрою
            <input type="text" id="passkey-label" maxlength="60"
                   placeholder="Наприклад: iPhone"></label>
          <label for="passkey-password">{"Пароль Orysa для додавання ключа" if self._language(viewer) == "uk" else "Orysa password to add a passkey"}</label>
          <input type="password" id="passkey-password" autocomplete="current-password" required>
          <button type="button" id="passkey-add" data-testid="passkey-add"
                  class="btn btn-primary">{self._p('Додати passkey')}</button>
          <p id="passkey-unsupported" class="muted" hidden>
             Цей браузер не підтримує passkeys.</p>
          <p id="passkey-add-status" class="muted" role="status"></p>
          <script src="/static/passkeys.js?v={static_version()}" defer></script>
        </section>
        <section class="card" id="tokens">
          <h2>{icon('key')} {self._p('API-токени')}</h2>
          <p class="muted">Для власних застосунків і скриптів:
             <code>Authorization: Bearer orysa_…</code>. Read — лише читання,
             write — також публікація. Токен показується один раз,
             у базі лише хеш, термін — рік.</p>
          <ul>{''.join(
              f'<li>{esc(t["name"])} · {esc(t["scope"])} · '
              f'створено {esc(format_datetime(t["created_at"]))}'
              f'{" · використано " + esc(format_datetime(t["last_used_at"])) if t["last_used_at"] else ""} '
              f'<form method="post" class="inline-form" '
              f'action="/settings/api-tokens/{t["id"]}/revoke">'
              f'<input type="hidden" name="csrf_token" '
              f'value="{esc(viewer["csrf_token"])}">'
              f'<button type="submit" class="btn btn-secondary">{self._p('Відкликати')}</button>'
              f'</form></li>' for t in api_tokens) or '<li class="muted">Немає токенів.</li>'}</ul>
          <form method="post" action="/settings/api-tokens" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer['csrf_token'])}">
            <label>Назва токена
              <input type="text" name="name" maxlength="60" required
                     placeholder="Мій застосунок"></label>
            <label>Доступ
              <select name="scope">
                <option value="read">Лише читання</option>
                <option value="write">Читання й запис</option>
              </select></label>
            <button type="submit" class="btn btn-primary">{self._p('Створити токен')}</button>
          </form>
        </section>
        <section class="card" id="business">
          <h2>{icon('building')} {self._p('Бізнес-сторінка')}</h2>
          <form method="post" action="/settings/business" class="form">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer["csrf_token"])}">
            <label class="checkbox-row">
              <input type="checkbox" name="is_business" value="1"
                     {'checked' if viewer["is_business"] else ''}>
              Це бізнес-сторінка
            </label>
            <label>Назва бізнесу
              <input type="text" name="business_name" maxlength="80"
                     value="{esc(viewer["business_name"])}">
            </label>
            <label>Категорія
              <input type="text" name="business_category" maxlength="60"
                     value="{esc(viewer["business_category"])}">
            </label>
            <button type="submit" class="btn btn-secondary">{self._p('Зберегти')}</button>
          </form>
          <p class="muted"><a href="/pricing">{self._p('Як Orysa заробляє')}</a> —
             Orysa+, сезонний пропуск, 70% авторам.</p>
        </section>
        <section class="card" id="install-app">
          <h2>{icon('install')} {"Встановити Orysa" if self._language(viewer) == "uk" else "Install Orysa"}</h2>
          <a class="btn btn-secondary" href="/install">{"Інструкція та посилання для друзів" if self._language(viewer) == "uk" else "Setup and sharing"}</a>
        </section>
        <section class="card" id="appearance">
          <h2>{icon('palette')} {self._p('Тема оформлення')}</h2>
          <p class="muted">Темна, світла або як у системі.</p>
          <a class="btn btn-secondary" href="/theme/dark">{icon('moon')} {self._p('Темна')}</a>
          <a class="btn btn-secondary" href="/theme/light">{icon('sun')} {self._p('Світла')}</a>
          <a class="btn btn-secondary" href="/theme/system">{icon('monitor')} {self._p('Системна')}</a>
        </section>
        <section class="card" id="privacy" data-private="{int(viewer['is_private'])}">
          <h2>{icon('lock')} {self._p('Приватність')}</h2>
          <p class="muted">Приватний акаунт: дописи бачать лише схвалені
             підписники, нові підписки — за вашим схваленням.
             {'Зараз акаунт приватний.' if viewer["is_private"] else 'Зараз акаунт публічний.'}</p>
          <form method="post" action="/settings/privacy">
            <input type="hidden" name="csrf_token"
                   value="{esc(viewer["csrf_token"])}">
            <label class="checkbox-row">
              <input type="checkbox" name="is_private" value="1"
                     {'checked' if viewer["is_private"] else ''}>
              Приватний акаунт
            </label>
            <button type="submit" class="btn btn-secondary">{self._p('Зберегти')}</button>
          </form>
          {''.join(
              f'<p>Запит на підписку: {esc(r["display_name"])} '
              f'(@{esc(r["username"])}) '
              f'<form method="post" class="inline-form" '
              f'action="/follow-requests/{r["id"]}/approve">'
              f'<input type="hidden" name="csrf_token" '
              f'value="{esc(viewer["csrf_token"])}">'
              f'<button type="submit" class="btn btn-primary">{self._p('Схвалити')}</button>'
              f'</form> '
              f'<form method="post" class="inline-form" '
              f'action="/follow-requests/{r["id"]}/reject">'
              f'<input type="hidden" name="csrf_token" '
              f'value="{esc(viewer["csrf_token"])}">'
              f'<button type="submit" class="btn btn-secondary">{self._p('Відхилити')}</button>'
              f'</form></p>' for r in follow_requests)}
        </section>
        <section class="card" id="push">
          <h2>{icon('bell')} {self._p('Push-сповіщення')}</h2>
          <p class="muted">Сповіщення браузера про лайки, коментарі та
             повідомлення. Вмикається лише за вашою згодою, вимикається
             тут або в налаштуваннях браузера.</p>
          <button type="button" class="btn btn-secondary" id="push-toggle">
            Увімкнути push</button>
          <p class="muted" id="push-status" role="status"></p>
        </section>
        <section class="card" id="close-friends">
          <h2>{icon('heart')} {self._p('Близькі друзі')}</h2>
          <p class="muted">Дописи й історії «лише для близьких» бачить тільки
             це коло. Додавайте людей, яким довіряєте.</p>
          <ul>{''.join(
              f'<li>{esc(f["display_name"])} (@{esc(f["username"])}) '
              f'<form method="post" class="inline-form" '
              f'action="/close-friends/{quote(f["username"])}/toggle">'
              f'<input type="hidden" name="csrf_token" '
              f'value="{esc(viewer["csrf_token"])}">'
              f'<button type="submit" class="btn btn-secondary">{self._p('Прибрати')}</button>'
              f'</form></li>' for f in close_friends) or '<li class="muted">Поки порожньо.</li>'}</ul>
          {''.join(
              f'<form method="post" class="inline-form" '
              f'action="/close-friends/{quote(f["username"])}/toggle">'
              f'<input type="hidden" name="csrf_token" '
              f'value="{esc(viewer["csrf_token"])}">'
              f'<button type="submit" class="btn btn-secondary">'
              f'{icon("heart")} {esc(f["display_name"])}</button></form> '
              for f in following_people
              if f["username"] not in {c["username"] for c in close_friends})}
        </section>
        <section class="card" id="sessions">
          <h2>{icon('monitor')} {self._p('Активні сесії')}</h2>
          <p class="muted">Сесія без активності понад {SESSION_IDLE_DAYS} днів
             завершується автоматично.</p>
          <ul>{session_items}</ul>
          <form method="post" action="/settings/sessions/revoke-others">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <button type="submit" class="btn btn-secondary">
              Вийти на інших пристроях</button>
          </form>
        </section>
        <section class="card" id="data">
          <h2>{icon('doc')} {self._p('Ваші дані')}</h2>
          <p class="muted">Завантажте копію своїх даних у форматі JSON:
             профіль, дописи, коментарі, повідомлення, колекцію та активність.</p>
          <form method="post" action="/settings/export" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Пароль для підтвердження
              <input type="password" name="password" required
                     maxlength="{LIMITS["password_max"]}"
                     autocomplete="current-password">
            </label>
            <button type="submit" class="btn btn-secondary">
              Завантажити мої дані</button>
          </form>
        </section>
        <section class="card danger-zone" id="delete">
          <h2>{icon('trash')} {self._p('Видалення акаунта')}</h2>
          <p class="muted">Це незворотно: профіль, дописи, фото, повідомлення
             та колекція будуть видалені. Спочатку варто завантажити копію даних.</p>
          <form method="post" action="/settings/delete-account" class="form"
                data-confirm="Видалити акаунт назавжди? Це не можна скасувати.">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            <label>Введіть ваше ім'я користувача (@{esc(viewer["username"])}) для підтвердження
              <input type="text" name="confirm_username" required autocomplete="off">
            </label>
            <label>Пароль
              <input type="password" name="password" required
                     maxlength="{LIMITS["password_max"]}"
                     autocomplete="current-password">
            </label>
            <button type="submit" class="btn btn-danger">{self._p('Видалити акаунт назавжди')}</button>
          </form>
        </section>
        <section class="card" id="notifications">
          <h2>{icon('bell')} {self._p('Сповіщення')}</h2>
          <p class="muted">Ви самі вирішуєте, про що ми сповіщаємо. Жодних
             нав'язливих пушів заради залученості.</p>
          <form method="post" action="/settings" class="form">
            <input type="hidden" name="csrf_token" value="{esc(viewer["csrf_token"])}">
            {checkbox("notify_likes", "Лайки моїх дописів")}
            {checkbox("notify_comments", "Коментарі до моїх дописів")}
            {checkbox("notify_follows", "Нові підписники")}
            {checkbox("notify_messages", "Особисті повідомлення")}
            {checkbox("notify_mentions", "Згадки @мене у дописах і коментарях")}
            <label>Нагадування про час у застосунку
              <select name="time_reminder_minutes">{reminder_options}</select>
            </label>
            <label>Тихі години: пуші не турбують з
              <input type="number" name="quiet_start" min="0" max="23"
                     value="{prefs.get('quiet_start', 22)}"> до
              <input type="number" name="quiet_end" min="0" max="23"
                     value="{prefs.get('quiet_end', 8)}">
              (однакові значення — вимкнено)</label>
            <label>Зсув часового поясу, хвилини від UTC
              <input type="number" name="tz_offset_minutes" min="-720"
                     max="840" value="{prefs.get('tz_offset_minutes', 0)}">
            </label>
            <label class="check-row">
              <input type="checkbox" name="push_social" value="1"
                     {'checked' if prefs.get('push_social') else ''}>
              Push також про лайки й підписки (типово лише особисте:
              повідомлення, згадки, подарунки)</label>
            <button type="submit" class="btn btn-primary">{self._p('Зберегти')}</button>
          </form>
        </section>
        {self._interest_controls(viewer, prefs, less_count, hidden_count)}
        <p class="muted app-version">Orysa {APP_VERSION}{' · ' + esc(BUILD_COMMIT_SHA[:7]) if BUILD_COMMIT_SHA != "unknown" else ""}</p>"""
        self._send_html(self._page("Налаштування", content, viewer))

    def action_save_settings(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        try:
            reminder = int(data.get("time_reminder_minutes") or 0)
        except (ValueError, TypeError):
            reminder = 0
        if reminder not in (0, 15, 30, 60):
            reminder = 0
        values = [1 if str(data.get(name) or "") in ("1", "on", "true") else 0
                  for name in ("notify_likes", "notify_comments",
                               "notify_follows", "notify_messages",
                               "notify_mentions")]
        def _hour(name, default):
            try:
                value = int(data.get(name))
            except (TypeError, ValueError):
                return default
            return value if 0 <= value <= 23 else default
        quiet_start = _hour("quiet_start", 22)
        quiet_end = _hour("quiet_end", 8)
        try:
            tz_offset = max(-720, min(840, int(
                data.get("tz_offset_minutes") or 0)))
        except (TypeError, ValueError):
            tz_offset = 0
        push_social = 1 if str(data.get("push_social") or "") in (
            "1", "on", "true") else 0
        with conn:
            conn.execute(
                "INSERT INTO user_prefs (user_id, notify_likes, notify_comments,"
                " notify_follows, notify_messages, notify_mentions,"
                " time_reminder_minutes, quiet_start, quiet_end,"
                " tz_offset_minutes, push_social)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(user_id) DO UPDATE SET"
                " notify_likes = excluded.notify_likes,"
                " notify_comments = excluded.notify_comments,"
                " notify_follows = excluded.notify_follows,"
                " notify_messages = excluded.notify_messages,"
                " notify_mentions = excluded.notify_mentions,"
                " time_reminder_minutes = excluded.time_reminder_minutes,"
                " quiet_start = excluded.quiet_start,"
                " quiet_end = excluded.quiet_end,"
                " tz_offset_minutes = excluded.tz_offset_minutes,"
                " push_social = excluded.push_social",
                (user["id"], *values, reminder, quiet_start, quiet_end,
                 tz_offset, push_social))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/settings")

    def action_change_username(self) -> None:
        """Зміна ніка: валідація, резерв, унікальність, кулдаун 30 днів."""
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        if user["is_ai"]:
            conn.close()
            return self._error("ШІ-акаунти не змінюють нік.",
                               HTTPStatus.FORBIDDEN)
        new_name = str(data.get("username") or "").strip()
        if not USERNAME_RE.fullmatch(new_name):
            conn.close()
            return self._error(
                "Нік: 3–30 символів, лише латинські літери, цифри або _.",
                HTTPStatus.BAD_REQUEST)
        if new_name.lower() == str(user["username"]).lower():
            conn.close()
            return self._error("Це ваш поточний нік.",
                               HTTPStatus.BAD_REQUEST)
        reserved = {name.strip().lower() for name in
                    os.environ.get("ADMIN_USERNAMES", "").split(",")
                    if name.strip()}
        if new_name.lower() in RESERVED_USERNAMES | reserved:
            conn.close()
            return self._error("Цей нік зарезервовано.",
                               HTTPStatus.BAD_REQUEST)
        changed_at = user["username_changed_at"] \
            if "username_changed_at" in user.keys() else None
        if changed_at:
            try:
                last = datetime.fromisoformat(str(changed_at))
                if last.tzinfo is None:
                    last = last.replace(tzinfo=timezone.utc)
                wait = timedelta(days=USERNAME_CHANGE_COOLDOWN_DAYS) \
                    - (datetime.now(timezone.utc) - last)
                if wait.total_seconds() > 0:
                    days = max(1, -(-wait.days // 1))
                    conn.close()
                    return self._error(
                        f"Нік можна змінювати раз на "
                        f"{USERNAME_CHANGE_COOLDOWN_DAYS} днів. "
                        f"Залишилося днів: {days}.",
                        HTTPStatus.BAD_REQUEST)
            except ValueError:
                pass
        taken = conn.execute(
            "SELECT id FROM users WHERE username = ? COLLATE NOCASE"
            " AND id <> ?", (new_name, user["id"])).fetchone()
        if taken is not None:
            conn.close()
            return self._error("Цей нік уже зайнятий.",
                               HTTPStatus.BAD_REQUEST)
        old_name = user["username"]
        try:
            with conn:
                conn.execute(
                    "UPDATE users SET username = ?, username_changed_at = ?"
                    " WHERE id = ?",
                    (new_name, now_iso(), user["id"]))
                conn.execute(
                    "INSERT INTO audit_log (user_id, action, detail,"
                    " created_at) VALUES (?, 'username_change', ?, ?)",
                    (user["id"], f"{old_name} -> {new_name}", now_iso()))
        except sqlite3.IntegrityError:
            conn.close()
            return self._error("Цей нік уже зайнятий.",
                               HTTPStatus.BAD_REQUEST)
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "username": new_name})
        else:
            self._redirect(f"/profile/{quote(new_name)}")


    def action_theme(self, mode: str) -> None:
        if mode not in ("dark", "light", "system"):
            return self._error("Невідома тема.", HTTPStatus.NOT_FOUND)
        parts = [f"orysa_theme={mode}", "Path=/",
                 f"Max-Age={365 * 24 * 3600}", "SameSite=Lax"]
        if os.environ.get("COOKIE_SECURE") == "1":
            parts.append("Secure")
        next_url = self.query.get("next", ["/settings"])[0]
        self._redirect(safe_local_url(next_url),
                       [("Set-Cookie", "; ".join(parts))])

    def action_set_language(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        code = str(data.get("language") or "")
        if not i18n.is_supported(code):
            conn.close()
            return self._error("Мову не підтримуємо.", HTTPStatus.BAD_REQUEST)
        lang = i18n.normalize(code)
        with conn:
            conn.execute(
                "INSERT INTO user_prefs (user_id, language) VALUES (?, ?)"
                " ON CONFLICT(user_id) DO UPDATE SET language = excluded.language",
                (user["id"], lang))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "language": lang,
                             "dir": i18n.direction(lang)},
                            200, [self._language_cookie(lang)])
        else:
            self._redirect("/settings", [self._language_cookie(lang)])


    def action_language_cookie(self, code: str) -> None:
        """Перемикач мови для гостей: cookie + безпечний return-URL."""
        if code != "auto" and not i18n.is_supported(code):
            return self._error("Мову не підтримуємо.", HTTPStatus.NOT_FOUND)
        lang = "" if code == "auto" else i18n.normalize(code)
        next_url = self.query.get("next", ["/"])[0]
        self._redirect(safe_local_url(next_url),
                       [self._language_cookie(lang)])


    def action_profile_photo(self, remove: bool) -> None:
        """Save only a freshly decoded, re-encoded square. No original, post or face scan."""
        def reject(code, reason):
            self.close_connection = True
            self._send_json({"error": reason}, code, [("Connection", "close")])

        if self.headers.get("Authorization") or not self._session_cookie_value():
            return reject(401, "session")
        if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) > 1:
            return reject(400, "length")
        try:
            length = self._content_length(512 * 1024)
        except _TooLarge:
            return reject(413, "size")
        except _BadRequest:
            return reject(400, "length")
        if remove == bool(length):
            return reject(400, "length")
        with connect(self.db_path) as conn:
            user = self.current_user(conn)
            if not user or "session_last_seen" not in user.keys():
                return reject(401, "session")
            csrf = self.headers.get("X-CSRF-Token", "")
            if (not csrf or not csrf.isascii() or not hmac.compare_digest(csrf, user["csrf_token"]) or
                    self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin" or user["is_ai"] or
                    (not remove and self._is_restricted(user))):
                return reject(403, "permission")
            uid = user["id"]
            if not self.rate_limiter.allow(f"profile_photo:{uid}", *self.rate_limits["profile_photo"])[0]:
                return reject(429, "rate")
            expected = self.headers.get("X-Photo-Revision", "")
            if expected != "new" and not re.fullmatch("[a-f0-9]{32}", expected):
                return reject(409, "stale")
            if not remove:
                if self.headers.get_content_type() != "image/jpeg":
                    return reject(415, "type")
                raw = self._read_exactly(length)
                if inspect_image(raw) != ("jpg", "image/jpeg", 512, 512) or not raw.endswith(b"\xff\xd9"):
                    return reject(400, "image")
                import subprocess
                try:
                    # Decode from a bounded pipe with an explicit still-image
                    # codec. Signed-in users cannot select a filename or URL.
                    photo = subprocess.run([
                        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1",
                        "-max_pixels", "262144", "-protocol_whitelist", "pipe",
                        "-f", "mjpeg", "-i", "pipe:0", "-map_metadata", "-1", "-frames:v", "1",
                        "-threads", "1", "-pix_fmt", "yuvj420p", "-q:v", "3", "-f", "mjpeg", "pipe:1"
                    ], input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                       check=True, timeout=5).stdout
                except subprocess.CalledProcessError:
                    return reject(400, "image")
                except (OSError, subprocess.TimeoutExpired):
                    return reject(503, "unavailable")
                photo = strip_media_metadata(photo, "jpg")
                if len(photo) > 262144 or inspect_image(photo) != ("jpg", "image/jpeg", 512, 512):
                    return reject(400, "image")
                if self._media_guard(conn, user, len(photo), replacing_photo=True):
                    return reject(507, "quota")
            with immediate(conn):
                session = conn.execute("SELECT 1 FROM sessions WHERE token_hash=? AND user_id=? AND expires_at>?",
                    (_token_hash(self._session_cookie_value()), uid, now_iso())).fetchone()
                if not session:
                    return reject(401, "session")
                prior = conn.execute("SELECT revision FROM profile_photos WHERE user_id=?", (uid,)).fetchone()
                if expected != (prior[0] if prior else "new"):
                    return reject(409, "stale")
                revision = "new"
                if remove:
                    conn.execute("DELETE FROM profile_photos WHERE user_id=?", (uid,))
                else:
                    revision = secrets.token_hex(16)
                    conn.execute("INSERT INTO profile_photos(user_id,revision,photo) VALUES(?,?,?) "
                                 "ON CONFLICT(user_id) DO UPDATE SET revision=excluded.revision, photo=excluded.photo",
                                 (uid, revision, photo))
        self._send_json({"ok": True, "revision": revision})


    def action_passkey_register_options(self) -> None:
        ctx = self._authed_write()
        if not ctx:
            return
        conn, viewer, data = ctx
        try:
            session = self._chat_session(viewer)
            if viewer["is_ai"] or not session:
                return self._error("Ключ недоступний.", HTTPStatus.FORBIDDEN)
            if not self._chat_password(viewer, data):
                return
            challenge = chat_lock.challenge(self, conn, viewer["id"], session, "enroll")
            exclude = [row["credential_id"] for row in conn.execute(
                "SELECT credential_id FROM passkeys WHERE user_id = ?",
                (viewer["id"],)).fetchall()]
        finally:
            conn.close()
        self._send_json({
            "challenge": challenge, "rp_id": self._rp_id(),
            "user_handle": self._b64url(
                f"orysa-user-{viewer['id']}".encode()),
            "username": viewer["username"],
            "display_name": viewer["display_name"], "exclude": exclude})

    def action_passkey_register(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            try:
                client_data = self._b64url_decode(data.get("client_data"))
                attestation = self._b64url_decode(data.get("attestation"))
                att_obj, _ = webauthn.cbor_decode(attestation)
                if not isinstance(att_obj, dict) \
                        or att_obj.get("fmt") != "none":
                    raise ValueError("attestation_none_only")
                parsed = webauthn.parse_auth_data(att_obj["authData"])
            except (ValueError, KeyError, TypeError):
                return self._error("Некоректна відповідь автентифікатора.",
                                   HTTPStatus.BAD_REQUEST)
            challenge = self._client_challenge(client_data)
            if not webauthn.check_client_data(
                    client_data, "webauthn.create", challenge,
                    self._allowed_origins()):
                return self._error("Origin не збігається.",
                                   HTTPStatus.BAD_REQUEST)
            with conn:
                valid_enrollment = chat_lock.consume(self, conn, viewer["id"], self._chat_session(viewer),
                                                     "enroll", challenge)
            if not valid_enrollment:
                return self._error("Challenge застарів. Спробуйте ще раз.",
                                   HTTPStatus.BAD_REQUEST)
            if parsed["rp_id_hash"] != hashlib.sha256(
                    self._rp_id().encode()).digest() \
                    or not parsed["user_present"] \
                    or not parsed["user_verified"] \
                    or not parsed["credential_id"] \
                    or not parsed["public_key"]:
                return self._error("Автентифікатор не підтвердив особу.",
                                   HTTPStatus.BAD_REQUEST)
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM passkeys WHERE user_id = ?",
                (viewer["id"],)).fetchone()["c"]
            if count >= 10:
                return self._error("Максимум 10 passkey на акаунт.",
                                   HTTPStatus.BAD_REQUEST)
            label = str(data.get("label") or "").strip()[:60]
            transports = ",".join(
                str(t)[:20] for t in (data.get("transports") or [])
                if isinstance(t, str))[:100]
            pub_x, pub_y = parsed["public_key"]
            try:
                with conn:
                    conn.execute(
                        "INSERT INTO passkeys (user_id, credential_id,"
                        " public_key_x, public_key_y, sign_count, label,"
                        " transports, created_at)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (viewer["id"],
                         self._b64url(parsed["credential_id"]),
                         format(pub_x, "064x"), format(pub_y, "064x"),
                         parsed["sign_count"], label, transports, now_iso()))
            except sqlite3.IntegrityError:
                return self._error("Цей passkey уже додано.",
                                   HTTPStatus.CONFLICT)
        self._send_json({"ok": True}, HTTPStatus.CREATED)

    def action_passkey_delete(self, passkey_id: int) -> None:
        data = self._read_body()
        with connect(self.db_path) as conn:
            viewer = self._require_user(conn)
            if viewer is None:
                return
            if not self._check_csrf(viewer, data):
                return
            with conn:
                conn.execute(
                    "DELETE FROM passkeys WHERE id = ? AND user_id = ?",
                    (passkey_id, viewer["id"]))
        self._redirect("/settings")

    def action_passkey_login_options(self) -> None:
        if self._rate_limited("login", self._client_ip()):
            return
        with connect(self.db_path) as conn:
            challenge = self._issue_challenge(conn, "login", None)
        self._send_json({"challenge": challenge, "rp_id": self._rp_id()})

    def action_passkey_login(self) -> None:
        if self._rate_limited("login", self._client_ip()):
            return
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.",
                               HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            client_data = self._b64url_decode(data.get("client_data"))
            auth_data = self._b64url_decode(data.get("auth_data"))
            signature = self._b64url_decode(data.get("signature"))
            parsed = webauthn.parse_auth_data(auth_data)
        except (ValueError, TypeError):
            return self._error("Некоректна відповідь автентифікатора.",
                               HTTPStatus.BAD_REQUEST)
        challenge = self._client_challenge(client_data)
        if not webauthn.check_client_data(
                client_data, "webauthn.get", challenge,
                self._allowed_origins()):
            return self._error("Origin не збігається.",
                               HTTPStatus.BAD_REQUEST)
        credential_id = str(data.get("id") or "")
        with connect(self.db_path) as conn:
            if not self._consume_challenge(conn, "login", challenge):
                return self._error("Challenge застарів. Спробуйте ще раз.",
                                   HTTPStatus.BAD_REQUEST)
            row = conn.execute(
                "SELECT p.*, u.banned_until, u.is_ai FROM passkeys p"
                " JOIN users u ON u.id = p.user_id"
                " WHERE p.credential_id = ?", (credential_id,)).fetchone()
            if row is None or row["is_ai"]:
                return self._error("Passkey не знайдено.",
                                   HTTPStatus.UNAUTHORIZED)
            if row["banned_until"] and row["banned_until"] > now_iso():
                return self._error("Акаунт тимчасово заблоковано.",
                                   HTTPStatus.FORBIDDEN)
            if parsed["rp_id_hash"] != hashlib.sha256(
                    self._rp_id().encode()).digest() \
                    or not parsed["user_present"] \
                    or not parsed["user_verified"]:
                return self._error("Автентифікатор не підтвердив особу.",
                                   HTTPStatus.BAD_REQUEST)
            # Лічильник: 0 дозволений (синхронізовані passkey), але
            # зменшення означає можливий клон — відхиляємо.
            if parsed["sign_count"] and row["sign_count"] \
                    and parsed["sign_count"] <= row["sign_count"]:
                return self._error("Passkey відхилено з міркувань безпеки.",
                                   HTTPStatus.UNAUTHORIZED)
            signed = auth_data + hashlib.sha256(client_data).digest()
            if not webauthn.ecdsa_verify(
                    int(row["public_key_x"], 16),
                    int(row["public_key_y"], 16), signed, signature):
                return self._error("Підпис не підтверджено.",
                                   HTTPStatus.UNAUTHORIZED)
            with conn:
                conn.execute(
                    "UPDATE passkeys SET sign_count = ?, last_used_at = ?"
                    " WHERE id = ?",
                    (max(parsed["sign_count"], row["sign_count"]),
                     now_iso(), row["id"]))
            token, _csrf = create_session(
                conn, row["user_id"],
                self.headers.get("User-Agent") or "")
        self._send_json({"ok": True}, HTTPStatus.OK,
                        [self._cookie_header(token, SESSION_DAYS * 86400)])

    def action_forgot_password(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        if self._rate_limited("password_reset", self._client_ip()):
            return
        email = normalize_email(data.get("email"))
        # Відповідь однакова незалежно від існування акаунта: жодного
        # перебору адрес для з'ясування, хто зареєстрований.
        if is_valid_email(email):
            with connect(self.db_path) as conn:
                user = conn.execute(
                    "SELECT id FROM users WHERE email = ?"
                    " AND email_verified_at IS NOT NULL", (email,)).fetchone()
                if user is not None:
                    with conn:
                        queue_reset_mail(conn, user["id"], email)
        message = (("Якщо акаунт із таким підтвердженим email існує, "
                    "ми надіслали посилання для скидання пароля.")
                   if os.environ.get("RESEND_API_KEY") else
                   ("Пошта в закритій беті ще не підключена: лист не "
                    "прийде. Напишіть команді бети з каналу запрошення — "
                    "скинемо пароль вручну."))
        if self._wants_json():
            self._send_json({"ok": True, "message": message})
        else:
            self.page_forgot_password(message)

    def action_reset_password(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        if self._rate_limited("password_reset", self._client_ip()):
            return
        token = str(data.get("token") or "")
        password = str(data.get("password") or "")
        if not LIMITS["password_min"] <= len(password) <= LIMITS["password_max"]:
            message = f"Пароль має містити щонайменше {LIMITS['password_min']} символів."
            if self._wants_json():
                return self._send_json({"ok": False, "error": message},
                                       HTTPStatus.BAD_REQUEST)
            self.query = {"token": [token]}
            return self.page_reset_password(message)
        with connect(self.db_path) as conn:
            row = find_auth_token(conn, token, "reset_password")
            if row is None:
                return self._error("Посилання недійсне або застаріле.",
                                   HTTPStatus.BAD_REQUEST)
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
                        "UPDATE users SET password_hash = ? WHERE id = ?",
                        (hash_password(password), row["user_id"]))
                    # Усі старі сесії гаснуть: скидання = вихід звідусіль.
                    conn.execute("DELETE FROM sessions WHERE user_id = ?",
                                 (row["user_id"],))
                    conn.execute(
                        "UPDATE api_tokens SET revoked_at = ?"
                        " WHERE user_id = ? AND revoked_at IS NULL",
                        (now_iso(), row["user_id"]))
                    scrub_mail_tokens(conn, token)
            except _RaceLost:
                return self._error("Посилання недійсне або застаріле.",
                                   HTTPStatus.BAD_REQUEST)
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect("/login")

    def action_change_password(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        current = str(data.get("current_password") or "")
        new = str(data.get("new_password") or "")
        if not verify_password(current, user["password_hash"]):
            conn.close()
            return self._error("Поточний пароль невірний.", HTTPStatus.FORBIDDEN)
        if not LIMITS["password_min"] <= len(new) <= LIMITS["password_max"]:
            conn.close()
            return self._error(
                f"Пароль має містити щонайменше {LIMITS['password_min']} символів.",
                HTTPStatus.BAD_REQUEST)
        with conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?",
                         (hash_password(new), user["id"]))
            # Ротація: усі сесії гаснуть, поточна отримує новий токен.
            conn.execute("DELETE FROM sessions WHERE user_id = ?",
                         (user["id"],))
            conn.execute(
                "UPDATE api_tokens SET revoked_at = ?"
                " WHERE user_id = ? AND revoked_at IS NULL",
                (now_iso(), user["id"]))
        token, _ = create_session(
            conn, user["id"], self.headers.get("User-Agent") or "")
        conn.close()
        cookie = self._cookie_header(token, SESSION_DAYS * 24 * 3600)
        if self._wants_json():
            self._send_json({"ok": True}, extra_headers=[cookie])
        else:
            self._redirect("/settings", [cookie])

    def action_privacy_settings(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        is_private = 1 if str(data.get("is_private") or "") in (
            "1", "true", "on") else 0
        if user["age_band"] != "18+":
            is_private = 1  # неповнолітні завжди приватні (QA P0)
        with conn:
            conn.execute("UPDATE users SET is_private = ? WHERE id = ?",
                         (is_private, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "is_private": bool(is_private)})
        else:
            self._back("/settings")

    def action_group_settings(self, slug: str) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        group = self._group_staff(conn, slug, user["id"])
        if group is None or group["owner_id"] != user["id"]:
            conn.close()
            return self._error("Налаштування спільноти — лише власник.",
                               HTTPStatus.FORBIDDEN)
        privacy = str(data.get("privacy") or "public")
        rules = str(data.get("rules") or "").strip()[:1000]
        description = str(data.get("description")
                          or group["description"]).strip()[:300]
        if privacy not in ("public", "private"):
            conn.close()
            return self._error("Приватність: public або private.",
                               HTTPStatus.BAD_REQUEST)
        # sec-fresh4 P0-4: спільнота неповнолітнього власника не може
        # стати (чи лишитися) публічною через налаштування.
        if user["age_band"] != "18+" and privacy == "public":
            conn.close()
            return self._error(
                "Спільноти неповнолітніх можуть бути лише приватними.",
                HTTPStatus.FORBIDDEN)
        if user["age_band"] != "18+":
            privacy = "private"
        with conn:
            conn.execute(
                "UPDATE groups SET privacy = ?, rules = ?,"
                " description = ? WHERE id = ?",
                (privacy, rules, description, group["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "privacy": privacy})
        else:
            self._redirect(f"/groups/{quote(slug)}")

    def action_business_settings(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        is_business = 1 if str(data.get("is_business") or "") in (
            "1", "true", "on") else 0
        name = str(data.get("business_name") or "").strip()[:80]
        category = str(data.get("business_category") or "").strip()[:60]
        with conn:
            conn.execute(
                "UPDATE users SET is_business = ?, business_name = ?,"
                " business_category = ? WHERE id = ?",
                (is_business, name, category, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True, "is_business": bool(is_business)})
        else:
            self._back("/settings")

    @staticmethod
    def action_edit_profile(self) -> None:
        ctx = self._authed_write()
        if ctx is None:
            return
        conn, user, data = ctx
        display_name = strip_bidi(str(data.get("display_name") or "")).strip()
        bio = str(data.get("bio") or "").strip()
        if not display_name or len(display_name) > LIMITS["display_name"]:
            conn.close()
            return self._error(f"Ім'я має містити від 1 до {LIMITS['display_name']} символів.",
                               HTTPStatus.BAD_REQUEST)
        if len(bio) > LIMITS["bio"]:
            conn.close()
            return self._error(f"Опис «про себе» — щонайбільше {LIMITS['bio']} символів.",
                               HTTPStatus.BAD_REQUEST)
        # Редагуємо лише профіль користувача з сесії — чужий змінити неможливо.
        with conn:
            conn.execute("UPDATE users SET display_name = ?, bio = ? WHERE id = ?",
                         (display_name, bio, user["id"]))
        conn.close()
        if self._wants_json():
            self._send_json({"ok": True})
        else:
            self._redirect(f"/profile/{quote(user['username'])}")

