// The server grants time-limited access for this session. Nothing in the DOM,
// history or browser storage is a credential for opening a hidden conversation.
(() => {
  const gate = document.getElementById("hidden-gate");
  const until = document.querySelector('meta[name="orysa-chat-until"]');
  if (!gate && !until) return;
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  function make(parent, tag, name, text) {
    const el = document.createElement(tag);
    if (name) el.className = name;
    if (text) el.textContent = text;
    if (tag === "button") el.type = "button";
    parent.append(el);
    return el;
  }
  const paths = {
    lock:"M7 10V7a5 5 0 0 1 10 0v3M7 10h10q3 0 3 3v5q0 3-3 3H7q-3 0-3-3v-5q0-3 3-3ZM12 14v3",
    back:"m14.5 5-7 7 7 7",
    face:"M3 8V5q0-2 2-2h3m8 0h3q2 0 2 2v3m0 8v3q0 2-2 2h-3M8 21H5q-2 0-2-2v-3M7.5 8v2m9-2v2M12 8v4l-1 .5M8 15a6 6 0 0 0 8 0",
    eye:"M2 12s3-7 10-7 10 7 10 7-3 7-10 7S2 12 2 12Zm7 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0Z",
    slash:"M3 3l18 18M8 5.7q2-.7 4-.7c7 0 10 7 10 7a15 15 0 0 1-3 4M5 8a16 16 0 0 0-3 4s3 7 10 7q2 0 4-.6M10 10a3 3 0 0 0 4 4"
  };
  function icon(el,key) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    const path = document.createElementNS(svg.namespaceURI,"path");
    path.setAttribute("d",paths[key]);
    svg.append(path);
    el.prepend(svg);
    return path;
  }
  async function post(action, data={}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const res = await fetch("/messages/lock/" + action, {
        method:"POST", body:JSON.stringify(data), cache:"no-store", credentials:"same-origin",
        signal:controller.signal, keepalive:action === "close", redirect:"error",
        headers:{"Content-Type":"application/json","Accept":"application/json",
          "X-CSRF-Token":document.querySelector('meta[name="csrf-token"]')?.content || ""}
      });
      if (!res.ok) throw Object.assign(new Error(),{
        status:res.status,retry:Math.min(3600,Number(res.headers.get("Retry-After")) || 0)
      });
      const reply = await res.json();
      if (action !== "options" && reply.ok !== true) throw new Error();
      return reply;
    } catch (error) {
      if (controller.signal.aborted) throw new DOMException("Timed out","TimeoutError");
      throw error;
    } finally { clearTimeout(timer); }
  }
  // Broadcast the lock only. No account, conversation, credential or
  // message information crosses tabs. A fresh page still checks the server.
  let channel;
  try { channel = new BroadcastChannel("orysa:chat-lock"); } catch {}
  function notifyClosed() {
    try { channel?.postMessage("closed"); } catch {}
  }
  async function revoke() {
    await post("close");
    notifyClosed();
  }
  function timeText(ms) {
    const seconds = Math.max(0,Math.ceil(ms/1000));
    return Math.floor(seconds/60) + ":" + String(seconds%60).padStart(2,"0");
  }
  function decode(s) {
    return Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")), c => c.charCodeAt(0));
  }
  function encode(buf) {
    return btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
  }
  async function verify(signal) {
    const opts = await post("options");
    signal.throwIfAborted();
    const key = await navigator.credentials.get({signal,publicKey:{
      challenge:decode(opts.challenge), rpId:opts.rp_id, timeout:60000,
      allowCredentials:opts.allow.map(id => ({type:"public-key",id:decode(id)})),
      userVerification:"required"
    }});
    signal.throwIfAborted();
    if (!key || document.hidden) throw new DOMException("Cancelled","AbortError");
    await post("passkey",{id:key.id,client_data:encode(key.response.clientDataJSON),
      auth_data:encode(key.response.authenticatorData),signature:encode(key.response.signature)});
  }
  if (gate) {
    gate.replaceChildren();
    const back = make(gate,"a","gate-back",t("Чати","Chats"));
    back.href = "/messages";
    icon(back,"back");
    const form = make(gate,"form","gate-entry");
    form.method = "post";
    form.action = "/messages/lock/password";
    const badge = make(form,"div","gate-emblem");
    badge.setAttribute("aria-hidden","true");
    icon(make(badge,"span"),"lock");
    make(form,"h1","",t("Приховані чати","Hidden chats"));
    make(form,"p","gate-info",t("Підтвердь, що це ти. Доступ діятиме до 5 хвилин.",
      "Confirm it’s you for up to 5 minutes of access."));
    const hasKey = gate.dataset.passkeys === "1";
    const supported = window.PublicKeyCredential && navigator.credentials?.get;
    let key;
    if (hasKey && supported) {
      key = make(form,"button","gate-primary",t("Face ID або ключ доступу","Face ID or passkey"));
      key.id = "hidden-passkey";
      icon(key,"face");
      make(form,"div","gate-divider",t("або","or"));
    }
    const field = make(form,"div","gate-field");
    const password = make(field,"input");
    password.type = "password";
    password.required = true;
    password.id = "hidden-password";
    password.autocomplete = "current-password";
    password.enterKeyHint = "go";
    password.placeholder = t("Пароль Orysa","Orysa password");
    password.setAttribute("aria-label",password.placeholder);
    const peek = make(field,"button","gate-reveal");
    const eye = icon(peek,"eye");
    function reveal(show) {
      password.type = show ? "text" : "password";
      peek.setAttribute("aria-label",show ? t("Сховати пароль","Hide password") : t("Показати пароль","Show password"));
      eye.setAttribute("d",show ? paths.slash : paths.eye);
    }
    reveal(false);
    peek.onclick = () => reveal(password.type === "password");
    const open = make(form,"button",key ? "gate-secondary" : "gate-primary",t("Відкрити чати","Unlock chats"));
    open.id = "hidden-open";
    open.type = "submit";
    const status = make(form,"p","gate-status");
    status.id = "hidden-status";
    status.setAttribute("role","status");
    password.setAttribute("aria-describedby",status.id);
    if (!hasKey && supported) {
      const link = make(form,"a","gate-setup",t("Налаштувати Face ID або ключ доступу","Set up Face ID or a passkey"));
      link.href = "/settings#passkeys";
      icon(link,"face");
    }
    let pending;
    const holds = new Map();
    function clear() { password.value = ""; reveal(false); }
    function setBusy(active) {
      form.setAttribute("aria-busy",String(active));
      for (const el of form.elements) el.disabled = active || holds.has(el);
    }
    function waitForRetry(button,delay) {
      const until = Date.now() + delay*1000;
      const clock = make(button,"span","gate-clock");
      clock.setAttribute("aria-hidden","true");
      holds.set(button,until);
      button.disabled = true;
      function update() {
        const remaining = until - Date.now();
        if (remaining <= 0) {
          holds.delete(button);
          clock.remove();
          button.disabled = !!pending;
          if (!holds.size && status.dataset.hold) status.textContent = "";
          return;
        }
        clock.textContent = timeText(remaining);
        setTimeout(update,Math.min(remaining,1000));
      }
      update();
    }
    window.addEventListener("pagehide",() => {
      clear();
      pending?.abort();
    });
    window.addEventListener("pageshow",e => {
      if (e.persisted) {
        clear();
        pending = null;
        setBusy(false);
        status.textContent = "";
      }
    });
    document.addEventListener("visibilitychange",() => { if (document.hidden) clear(); });
    async function unlock(useKey) {
      const control = useKey ? key : open;
      if (pending || document.hidden || holds.has(control)) return;
      const attempt = pending = new AbortController();
      delete status.dataset.hold;
      setBusy(true);
      status.textContent = t("Перевіряємо…","Verifying…");
      try {
        const request = useKey ? verify(attempt.signal) : post("password",{password:password.value});
        clear();
        await request;
        if (attempt.signal.aborted || document.hidden) {
          await revoke();
          throw new DOMException("Cancelled","AbortError");
        }
        location.reload();
      } catch (e) {
        if (attempt !== pending) return;
        pending = null;
        setBusy(false);
        if (e.status === 429) {
          status.dataset.hold = "1";
          status.textContent = t("Забагато спроб. Зачекай трохи або вибери інший спосіб.",
            "Too many attempts. Wait a moment or use another method.");
          if (e.retry > 0) waitForRetry(control,e.retry);
        } else if (["AbortError","NotAllowedError"].includes(e.name)) {
          status.textContent = t("Вхід не завершено. Спробуй ще раз або введи пароль.",
            "Sign-in didn’t finish. Try again or enter your password.");
          if (useKey) key.focus({preventScroll:true});
        } else if (useKey) status.textContent = t("Не вдалося підтвердити вхід. Спробуй ще раз або введи пароль.",
          "Couldn’t verify. Try again or enter your password.");
        else if ([401,403].includes(e.status)) {
          status.textContent = t("Перевір пароль Orysa й спробуй ще раз.","Check your Orysa password and try again.");
          password.focus();
        } else status.textContent = t("Не вдалося відкрити чати. Перевір з’єднання.","Couldn’t unlock chats. Check your connection.");
      }
    }
    if (channel) channel.onmessage = e => {
      if (e.data === "closed") {
        clear();
        pending?.abort();
      }
    };
    if (key) key.onclick = () => unlock(true);
    form.onsubmit = e => { e.preventDefault(); unlock(false); };
    return;
  }

  // A restored history entry must fetch a fresh access decision before revealing anything.
  const head = document.querySelector("main.chat-inbox .screen-head, .chat-tools .sheet-head, .group-options .sheet-head, main[data-peer] > header");
  let lock, clock;
  if (head) {
    lock = make(head,"button","hidden-lock-now");
    lock.title = t("Замкнути приховані чати","Lock hidden chats");
    lock.setAttribute("aria-label",lock.title);
    icon(lock,"lock");
    clock = make(lock,"span","hidden-lock-time");
    clock.id = "hidden-lock-time";
    clock.dir = "ltr";
    clock.setAttribute("role","timer");
    clock.setAttribute("aria-live","off");
    lock.setAttribute("aria-describedby",clock.id);
    head.querySelector(".broadcast-icon")?.before(lock);
    lock.onclick = () => closeAccess(true);
  }
  const duration = Math.min(300,Number(until.content) || 0)*1000;
  const deadline = Date.now() - performance.now() + duration;
  let leaving = false, closing = false, hidden = false, picker = false, timer;
  function obscure() {
    document.documentElement.classList.add("chats-obscured");
    document.body.inert = true;
    for (const media of document.querySelectorAll("audio,video")) media.pause();
  }
  function dismiss() {
    if (leaving || closing) return;
    closing = true;
    clearTimeout(timer);
    obscure();
    location.reload();
  }
  if (channel) channel.onmessage = e => {
    if (e.data === "closed") dismiss();
  };
  async function closeAccess(manual=false) {
    if (leaving || closing) return;
    closing = true;
    document.querySelector(".gate-retry")?.remove();
    clearTimeout(timer);
    obscure();
    try {
      await revoke();
      if (!leaving) manual ? location.replace("/messages") : location.reload();
    } catch {
      // A dialog in the top layer would leave the retry button inert.
      // Keep the conversation obscured even if the network is unavailable.
      if (leaving) return;
      for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
      closing = false;
      const retry = make(document.documentElement,"button","gate-retry",t("Перевір з’єднання й повтори блокування","Check connection and retry locking"));
      retry.onclick = () => closeAccess(manual);
      retry.focus({preventScroll:true});
    }
  }
  function check() {
    clearTimeout(timer);
    if (leaving || closing) return;
    const ms = Math.min(deadline - Date.now(), duration - performance.now());
    if (ms <= 0) return closeAccess();
    if (clock) {
      clock.textContent = timeText(ms);
      lock.classList.toggle("lock-soon",ms <= 30000);
    }
    timer = setTimeout(check,Math.min(ms,1000));
  }
  // A short system photo picker can temporarily hide Safari while attaching a file.
  document.addEventListener("click", e => {
    const input = e.target;
    if (!(input instanceof HTMLInputElement) || input.type !== "file") return;
    picker = true;
    const clear = () => {
      input.removeEventListener("change",clear);
      input.removeEventListener("cancel",clear);
      clearTimeout(expiry);
      picker = false;
    };
    input.addEventListener("change",clear,{once:true});
    input.addEventListener("cancel",clear,{once:true});
    const expiry = setTimeout(() => {
      clear();
      if (hidden) closeAccess();
    },15000);
  },true);
  document.addEventListener("visibilitychange",() => {
    if (leaving || closing) return;
    if (document.hidden) {
      obscure();
      hidden = true;
      // A normal page transition also hides the document, then fires pagehide.
      setTimeout(() => { if (!leaving && hidden && !picker) closeAccess(); },100);
    } else if (hidden) {
      hidden = false;
      if (!picker) return closeAccess();
      picker = false;
      check();
      if (!closing) {
        document.documentElement.classList.remove("chats-obscured");
        document.body.inert = false;
      }
    }
  });
  window.addEventListener("pagehide",() => {
    leaving = true;
    clearTimeout(timer);
    obscure();
  });
  window.addEventListener("pageshow", e => {
    if (e.persisted) { leaving = closing = false; dismiss(); }
  });
  if (document.hidden) {
    hidden = true;
    obscure();
  }
  document.addEventListener("orysa:chat-locked",dismiss);
  check();
})();
