"""Auth-related methods extracted from SocialHandler."""

class AuthMixin:
    """Login, register, password recovery, passkeys."""

    def page_login(self) -> None:
        with connect(self.db_path) as conn:
            if self.current_user(conn) is not None:
                return self._redirect("/")
        self._send_html(self._auth_page("login"))


    def action_login(self) -> None:
        try:
            data = self._read_body()
        except ValueError:
            return self._error("Запит завеликий.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        username = str(data.get("username") or "").strip()
        password = str(data.get("password") or "")[:LIMITS["password_max"] + 1]
        ip = self._client_ip()
        if self._rate_limited("login_ip", ip):
            return
        if self._rate_limited("login", f"{ip}:{username.lower()}"):
            return
        with connect(self.db_path) as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?"
                " OR (email = ? AND email_verified_at IS NOT NULL)",
                (username, normalize_email(username))).fetchone()
            stored_hash = (user["password_hash"] if user is not None
                           else _dummy_password_hash())
            password_ok = verify_password(password, stored_hash)
            if (user is not None and user["banned_until"]
                    and user["banned_until"] > now_iso()):
                message = ("Акаунт заблоковано за порушення правил. "
                           "Деталі й апеляція — після звернення до підтримки.")
                if self._wants_json():
                    return self._send_json({"ok": False, "error": message},
                                           HTTPStatus.FORBIDDEN)
                return self._send_html(
                    self._auth_page("login", message, {"username": username}),
                    HTTPStatus.FORBIDDEN)
            if user is None or not password_ok:
                message = "Невірне ім'я користувача або пароль."
                if self._wants_json():
                    return self._send_json({"ok": False, "error": message},
                                           HTTPStatus.UNAUTHORIZED)
                return self._send_html(
                    self._auth_page("login", message, {"username": username}),
                    HTTPStatus.UNAUTHORIZED)
            if user["totp_enabled_at"]:
                code = str(data.get("totp_code") or "").strip()
                counter = totp_verify(user["totp_secret"], code,
                                      user["totp_last_counter"])
                if counter is not None:
                    with conn:
                        conn.execute(
                            "UPDATE users SET totp_last_counter = ?"
                            " WHERE id = ?", (counter, user["id"]))
                else:
                    # Резервний код: одноразовий, у базі лише хеш.
                    recovery = conn.execute(
                        "SELECT id FROM recovery_codes WHERE user_id = ?"
                        " AND code_hash = ? AND used_at IS NULL",
                        (user["id"],
                         _token_hash(code.replace("-", "").upper()))
                        ).fetchone() if code else None
                    if recovery is None:
                        message = ("Введіть код двофакторної автентифікації"
                                   " або резервний код.")
                        if self._wants_json():
                            return self._send_json(
                                {"ok": False, "error": message,
                                 "requires_2fa": True},
                                HTTPStatus.UNAUTHORIZED)
                        return self._send_html(
                            self._auth_page("login", message,
                                            {"username": username, "requires_2fa": True}),
                            HTTPStatus.UNAUTHORIZED)
                    with conn:
                        conn.execute(
                            "UPDATE recovery_codes SET used_at = ?"
                            " WHERE id = ?", (now_iso(), recovery["id"]))
            # Ротація: сесія, з якою прийшли на вхід, більше не діє.
            presented = self._session_cookie_value()
            if presented:
                with conn:
                    conn.execute(
                        "DELETE FROM sessions WHERE token_hash = ?",
                        (_token_hash(presented),))
            token, _ = create_session(
                conn, user["id"], self.headers.get("User-Agent") or "")
        # Успішний вхід скидає лічильник спроб для цього імені.
        self.rate_limiter.reset(f"login:{ip}:{username.lower()}")
        cookie = self._cookie_header(token, SESSION_DAYS * 24 * 3600)
        if self._wants_json():
            self._send_json({"ok": True, "username": user["username"]}, 200, [cookie])
        else:
            self._redirect("/", [cookie])
