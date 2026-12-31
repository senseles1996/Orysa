/* Passkeys (WebAuthn): вхід Face ID / відбитком / PIN пристрою.
   Приватний ключ ніколи не покидає пристрій; сервер бачить лише
   публічний ключ і підпис challenge. Без підтримки браузера кнопки
   ховаються, пароль лишається запасним шляхом. */
"use strict";
(() => {
  const T = document.documentElement.lang === "uk" ? {
    error: "Помилка. Спробуйте ще раз.",
    loginPending: "Очікуємо на ключ доступу…",
    loginCancelled: "Вхід скасовано.",
    createCancelled: "Створення скасовано.",
  } : {
    error: "Something went wrong. Please try again.",
    loginPending: "Waiting for your passkey…",
    loginCancelled: "Sign-in cancelled.",
    createCancelled: "Creation cancelled.",
  };
  const supported = "PublicKeyCredential" in window &&
    navigator.credentials && navigator.credentials.create;
  const b64urlToBuf = (s) => {
    const pad = "=".repeat((4 - (s.length % 4)) % 4);
    const raw = atob((s + pad).replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from(raw, (c) => c.charCodeAt(0)).buffer;
  };
  const bufToB64url = (buf) => btoa(String.fromCharCode(
    ...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_")
    .replace(/=+$/, "");
  const csrf = () => (document.querySelector('meta[name="csrf-token"]') || {})
    .content || "";
  const post = async (url, body) => {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json",
                 "Accept": "application/json", "X-CSRF-Token": csrf() },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || T.error);
    return data;
  };

  const loginBtn = document.getElementById("passkey-login");
  if (loginBtn && supported && typeof navigator.credentials.get === "function") {
    const status = document.getElementById("passkey-status");
    loginBtn.addEventListener("click", async () => {
      if (loginBtn.disabled) return;
      loginBtn.disabled = true;
      loginBtn.setAttribute("aria-busy", "true");
      if (status) status.textContent = T.loginPending;
      try {
        const options = await post("/login/passkey/options");
        const cred = await navigator.credentials.get({ publicKey: {
          challenge: b64urlToBuf(options.challenge),
          rpId: options.rp_id, timeout: 120000,
          userVerification: "required",
        }});
        await post("/login/passkey", {
          id: cred.id,
          client_data: bufToB64url(cred.response.clientDataJSON),
          auth_data: bufToB64url(cred.response.authenticatorData),
          signature: bufToB64url(cred.response.signature),
        });
        const loginForm = document.querySelector('.auth-card form[action^="/login#"]');
        if (status) status.textContent = "";
        window.location.href = loginForm ? "/" + new URL(loginForm.action).hash : "/";
      } catch (e) {
        const cancelled = e.name === "NotAllowedError" || e.name === "AbortError";
        if (status) status.textContent = cancelled ? T.loginCancelled :
          e.name === "Error" && e.message ? e.message : T.error;
      } finally {
        loginBtn.disabled = false;
        loginBtn.removeAttribute("aria-busy");
      }
    });
    loginBtn.hidden = false;
  }

  const addBtn = document.getElementById("passkey-add");
  if (addBtn) {
    if (!supported) {
      addBtn.hidden = true;
      const note = document.getElementById("passkey-unsupported");
      if (note) note.hidden = false;
    } else addBtn.addEventListener("click", async () => {
      const status = document.getElementById("passkey-add-status");
      try {
        const password = document.getElementById("passkey-password");
        if (!password?.reportValidity()) return;
        addBtn.disabled = true;
        const options = await post("/settings/passkeys/options",{password:password.value});
        password.value = "";
        const cred = await navigator.credentials.create({ publicKey: {
          challenge: b64urlToBuf(options.challenge),
          rp: { id: options.rp_id, name: "Orysa" },
          user: { id: b64urlToBuf(options.user_handle),
                  name: options.username,
                  displayName: options.display_name },
          pubKeyCredParams: [{ type: "public-key", alg: -7 }],
          authenticatorSelection: { residentKey: "preferred",
                                    userVerification: "required" },
          attestation: "none", timeout: 120000,
          excludeCredentials: (options.exclude || []).map((id) => ({
            type: "public-key", id: b64urlToBuf(id) })),
        }});
        const label = (document.getElementById("passkey-label") || {})
          .value || "";
        await post("/settings/passkeys/register", {
          label,
          client_data: bufToB64url(cred.response.clientDataJSON),
          attestation: bufToB64url(cred.response.attestationObject),
          transports: cred.response.getTransports
            ? cred.response.getTransports() : [],
        });
        window.location.reload();
      } catch (e) {
        if (status) status.textContent =
          e.name === "NotAllowedError" ? T.createCancelled : e.message;
      } finally {
        addBtn.disabled = false;
      }
    });
  }
})();
