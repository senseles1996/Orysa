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
      if (!res.ok) throw Object.assign(new Error(),{status:res.status});
      const reply = await res.json();
      if (action !== "options" && reply.ok !== true) throw new Error();
      return reply;
    } finally { clearTimeout(timer); }
  }
  function decode(s) {
    return Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")), c => c.charCodeAt(0));
  }
  function encode(buf) {
    return btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
  }
  async function verify() {
    const opts = await post("options");
    const key = await navigator.credentials.get({publicKey:{
      challenge:decode(opts.challenge), rpId:opts.rp_id, timeout:60000,
      allowCredentials:opts.allow.map(id => ({type:"public-key",id:decode(id)})),
      userVerification:"required"
    }});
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
    let busy = false;
    function clear() { password.value = ""; reveal(false); }
    window.addEventListener("pagehide",clear);
    document.addEventListener("visibilitychange",() => { if (document.hidden) reveal(false); });
    async function unlock(useKey) {
      if (busy) return;
      busy = true;
      form.setAttribute("aria-busy","true");
      for (const el of form.elements) el.disabled = true;
      status.textContent = t("Перевіряємо…","Verifying…");
      try {
        const request = useKey ? verify() : post("password",{password:password.value});
        clear();
        await request;
        location.reload();
      } catch (e) {
        busy = false;
        for (const el of form.elements) el.disabled = false;
        form.removeAttribute("aria-busy");
        if (e.status === 429) status.textContent = t("Забагато спроб. Спробуй пізніше.","Too many attempts. Try later.");
        else if (useKey) status.textContent = t("Не вдалося підтвердити вхід. Спробуй ще раз або введи пароль.",
          "Couldn’t verify. Try again or enter your password.");
        else if ([401,403].includes(e.status)) {
          status.textContent = t("Перевір пароль Orysa й спробуй ще раз.","Check your Orysa password and try again.");
          password.focus();
        } else status.textContent = t("Не вдалося відкрити чати. Перевір з’єднання.","Couldn’t unlock chats. Check your connection.");
      }
    }
    if (key) key.onclick = () => unlock(true);
    form.onsubmit = e => { e.preventDefault(); unlock(false); };
    return;
  }

  // A restored history entry must fetch a fresh access decision before revealing anything.
  const head = document.querySelector("main.chat-inbox .screen-head, .chat-tools .sheet-head, .group-options .sheet-head");
  if (head) {
    const lock = make(head,"button","hidden-lock-now");
    lock.title = t("Замкнути приховані чати","Lock hidden chats");
    lock.setAttribute("aria-label",lock.title);
    icon(lock,"lock");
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
    obscure();
    if (!leaving) location.reload();
  }
  async function closeAccess(manual=false) {
    if (leaving || closing) return;
    closing = true;
    document.querySelector(".gate-retry")?.remove();
    clearTimeout(timer);
    obscure();
    try {
      await post("close");
      if (!leaving) manual ? location.replace("/messages") : location.reload();
    } catch {
      // Never uncover stale content when a phone loses the network.
      if (leaving) return;
      closing = false;
      const retry = make(document.documentElement,"button","gate-retry",t("Перевір з’єднання й повтори блокування","Check connection and retry locking"));
      retry.onclick = () => closeAccess(manual);
    }
  }
  function check() {
    clearTimeout(timer);
    const ms = Math.min(deadline - Date.now(), duration - performance.now());
    if (ms <= 0) closeAccess();
    else timer = setTimeout(check,ms);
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
    const expiry = setTimeout(clear,15000);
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
  window.addEventListener("pagehide",() => { leaving = true; obscure(); });
  window.addEventListener("pageshow", e => {
    if (e.persisted) { leaving = false; dismiss(); }
  });
  document.addEventListener("orysa:chat-locked",dismiss);
  check();
})();
