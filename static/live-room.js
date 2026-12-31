// Progressive enhancement for the existing server-rendered avatar broadcast.
(() => {
  const stage = document.querySelector(".live-room");
  const panel = stage?.nextElementSibling;
  const chat = panel?.querySelector(".live-chat");
  const host = stage?.querySelector('a[href^="/profile/"]');
  if (!host || !chat) return;
  const uk = document.documentElement.lang === "uk";
  const tr = (a, b) => uk ? a : b;
  const username = host.pathname.split("/").pop();
  const form = panel.querySelector("form.comment-form");

  const report = panel.querySelector(".post-menu");
  const main = stage.parentElement;
  const title = main.querySelector("h1");
  const ai = main.querySelector(".ai-label");
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  // Optional extras stay folded so they never cover the camera controls.
  const extras = el("details", "live-extras");
  extras.append(el("summary", "chip", uk ? "Ще" : "More"));
  form ? form.before(extras) : panel.append(extras);
  // Quick poll (needs el/button, so it is created after them)
  const pollBtn = button("chip", uk ? "Попередній перегляд опитування" : "Poll preview", () => {
    const q = prompt(uk ? "Питання опитування:" : "Poll question:");
    if (!q) return;
    const a = prompt(uk ? "Варіант 1:" : "Option 1:");
    const b = prompt(uk ? "Варіант 2:" : "Option 2:");
    if (!a || !b) return;
    const box = el("div", "live-poll card");
    box.append(el("strong", "", q), el("br", ""), button("chip", a, () => {}), button("chip", b, () => {}));
    box.querySelectorAll("button").forEach(btn => btn.onclick = () => {
      btn.textContent += " ✓";
      btn.disabled = true;
    });
    chat.prepend(box);
  });
  extras.append(pollBtn);
  const portrait = stage.querySelector('canvas[data-live-cover="1"]');
  if (portrait) {
    const showAvatar = button("chip live-view-avatar", tr("Показати 3D-аватар","Show 3D avatar"), () => {
      portrait.dispatchEvent(new Event("orysa:live-avatar"));
      showAvatar.remove();
      extras.open = false;
    });
    extras.prepend(showAvatar);
  }
  const icons = {
    chat:"M21 11a9 9 0 0 1-13 8l-5 2 1.5-5A9 9 0 1 1 21 11Z",
    exit:"M6 6l12 12M6 18L18 6",
    report:"M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM12 7v5m0 4v.1",
    send:"M12 20V4m-7 7 7-7 7 7",
    gift:"M3 8h18v4H3zM5 12v9h14v-9M12 8v13M12 8C2 8 5 0 9 3q2 1 3 5C22 8 19 0 15 3q-2 1-3 5",
    share:"M12 15V3m-5 5 5-5 5 5M5 11H3v10h18V11h-2"
  };
  function icon(node, key, label) {
    node.setAttribute("aria-label", label);
    node.title = label;
    node.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="' + icons[key] + '"/></svg>';
    return node;
  }
  function button(cls, text, fn) {
    const b = el("button", cls, text);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  }
  function sheet(name) {
    const dialog = el("dialog", "broadcast-sheet");
    dialog.setAttribute("aria-label", name);
    const head = el("header", "sheet-head");
    head.append(el("h2", "", name), icon(button("broadcast-icon", "", () => dialog.close()),
      "exit", tr("Закрити", "Close")));
    dialog.append(head);
    dialog.addEventListener("click", e => {
      if (e.target === dialog && e.clientY < dialog.getBoundingClientRect().top) dialog.close();
    });
    document.body.append(dialog);
    return dialog;
  }
  const head = el("div", "broadcast-head");
  const byline = el("div", "broadcast-host");
  host.textContent = host.textContent.trim();
  byline.append(host, title);
  const badge = el("span", "broadcast-badge", "LIVE");
  const exit = icon(el("a", "broadcast-icon"), "exit", tr("До ефірів", "Back to live"));
  exit.href = "/live";
  head.append(badge, byline);
  // Floating reactions
  const reactions = ["❤️","🔥","👏","😂","😍","💯"];
  const reactBar = el("div", "live-react-bar");
  reactions.forEach(emoji => {
    const b = button("chip", emoji, () => {
      const floater = el("span", "live-floater", emoji);
      if (emoji === "❤️") {
        floater.classList.add("pulse-live");
        floater.setAttribute("aria-hidden","true");
        const prior = stage.querySelectorAll(".live-floater.pulse-live");
        if(prior.length >= 6) prior[0].remove();
      }
      floater.style.left = (20 + Math.random()*60) + "%";
      stage.append(floater);
      setTimeout(() => floater.remove(), 1200);
    });
    if (emoji === "❤️") {
      b.classList.add("pulse-live");
      b.setAttribute("aria-label",tr("Серце","Heart"));
    }
    reactBar.append(b);
  });
  extras.append(reactBar);
  // Sound effects
  const sfxBar = el("div", "live-sfx");
  const sounds = [
    ["👏", "applause"],
    ["😂", "laugh"],
    ["🔔", "ding"],
    ["🎉", "cheer"]
  ];
  sounds.forEach(([emoji, name]) => {
    const b = button("chip", emoji, () => {
      // Visual + optional beep via Web Audio
      const floater = el("span", "live-floater", emoji);
      stage.append(floater);
      setTimeout(() => floater.remove(), 1000);
      try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const o = ctx.createOscillator();
        const g = ctx.createGain();
        o.connect(g); g.connect(ctx.destination);
        o.frequency.value = name === "ding" ? 880 : name === "laugh" ? 300 : 440;
        g.gain.value = 0.08;
        o.onended = () => ctx.close().catch(() => {});
        o.start(); o.stop(ctx.currentTime + 0.15);
      } catch {}
    });
    sfxBar.append(b);
  });
  extras.append(sfxBar);

  // Host text overlay
  if (document.querySelector("[data-live-session]")) {
    const overlayInput = el("input", "live-overlay-input");
    overlayInput.placeholder = uk ? "Текст на екрані…" : "On-screen text…";
    const overlayText = el("div", "live-overlay-text");
    overlayInput.addEventListener("input", () => { overlayText.textContent = overlayInput.value; });
    stage.append(overlayText);
    if (!report) extras.append(overlayInput);  // host only; viewers just see the text
  }

  if (report) {
    const name = report.querySelector("summary").textContent.trim();
    const dialog = sheet(name);
    dialog.append(report.querySelector("form"));
    report.remove();
    head.append(icon(button("broadcast-icon", "", () => dialog.showModal()), "report", name));
  }
  const toggle = icon(button("broadcast-icon", "", () => {
    chat.hidden = !chat.hidden;
    toggle.setAttribute("aria-expanded", String(!chat.hidden));
    const label = chat.hidden ? tr("Показати чат", "Show chat") : tr("Сховати чат", "Hide chat");
    toggle.setAttribute("aria-label", label);
    toggle.title = label;
    if (!chat.hidden) latest();
    jump.hidden = true;
  }), "chat", tr("Сховати чат", "Hide chat"));
  chat.id = "broadcast-chat";
  toggle.setAttribute("aria-controls", chat.id);
  toggle.setAttribute("aria-expanded", "true");
  head.append(toggle, exit);

  // Only the host receives a chat form without a report menu.
  if (form && !report) {
    const name = tr("Вийти з ефіру?", "Leave live?");
    const leave = sheet(name);
    const back = el("a", "btn btn-secondary", tr("Вийти й залишити ефір активним", "Leave and keep streaming"));
    back.href = exit.pathname;
    const error = el("p", "gift-info");
    error.setAttribute("role", "alert");
    const end = button("btn btn-primary", tr("Завершити для всіх", "End for everyone"), async () => {
      if (end.disabled) return;
      end.disabled = true;
      error.textContent = "";
      try {
        // /live/stop targets the current session. Reject an obsolete open tab.
        const page = await readPage(location.pathname);
        if (page.querySelector(".comment-form")?.getAttribute("action") !== form.getAttribute("action")
            || page.querySelector(".live-room + section .post-menu")) {
          location.reload();
          return;
        }
        if (!leave.open) return;
        const result = await postJson("/live/stop", {});
        if (!result.ok || result.live !== false) throw new Error(T.requestError);
        stopped = true;
        stopVideo?.();
        pause();
        location.replace("/live");
      } catch (e) {
        error.textContent = e.message;
        end.disabled = false;
      }
    });
    leave.classList.add("broadcast-leave");
    leave.append(back, end, error);
    exit.setAttribute("aria-label", name);
    exit.title = name;
    exit.addEventListener("click", e => {
      e.preventDefault();
      leave.showModal();
    });
  }
  main.prepend(head);
  stage.querySelector("p.muted").remove();
  const actions = el("div", "broadcast-actions");
  const status = el("div", "broadcast-status");
  status.setAttribute("role", "status");
  const giftLink = panel.querySelector('a[href^="/profile/"]');
  giftLink?.parentElement.remove();
  if (form) {
    form.classList.remove("comment-form");
    const input = form.elements.body;
    input.placeholder = tr("Напиши щось…", "Say something…");
    form.querySelector("button").className = "broadcast-icon";
    icon(form.querySelector("button"), "send", tr("Надіслати", "Send"));
    actions.append(form);
  } else {
    const login = el("a", "broadcast-login", tr("Увійти в чат", "Sign in to chat"));
    login.href = "/login";
    actions.append(login);
  }
  panel.append(status, actions);
  stage.classList.remove("card");
  panel.classList.remove("card");
  document.body.classList.add("broadcast");
  // Mobile keyboards can shrink the visual viewport without resizing 100dvh.
  const viewport = window.visualViewport;
  function fitKeyboard() {
    const covered = viewport.scale === 1
      ? Math.max(0, innerHeight - viewport.height - viewport.offsetTop) : 0;
    document.body.style.setProperty("--live-keyboard", covered + "px");
  }
  viewport?.addEventListener("resize", fitKeyboard);
  viewport?.addEventListener("scroll", fitKeyboard);
  if (viewport) fitKeyboard();
  chat.tabIndex = 0;
  chat.setAttribute("aria-label", tr("Чат ефіру", "Live chat"));
  const jump = button("broadcast-jump", tr("Нові повідомлення ↓", "New messages ↓"), () => {
    latest();
    chat.focus({preventScroll:true});
  });
  jump.hidden = true;
  chat.after(jump);
  function latest() {
    chat.scrollTop = chat.scrollHeight;
    jump.hidden = true;
  }
  function nearBottom() {
    return chat.scrollHeight - chat.scrollTop - chat.clientHeight < 40;
  }
  chat.addEventListener("scroll", () => { if (nearBottom()) jump.hidden = true; });
  // Host moderation: the × next to a viewer's message removes and bans them.
  chat.addEventListener("click", async event => {
    const ban = event.target.closest(".live-ban");
    if (!ban || ban.disabled) return;
    const name = ban.dataset.user;
    if (!confirm(tr("Видалити з ефіру й заблокувати @", "Remove from live and ban @") + name + "?")) return;
    ban.disabled = true;
    try {
      const id = location.pathname && form?.getAttribute("action").match(/\/live\/(\d+)\//)[1];
      await postJson("/live/" + id + "/moderate", {action:"ban", username:name});
      notify(tr("Глядача видалено", "Viewer removed"));
    } catch (error) {
      ban.disabled = false;
      notify(error.message);
    }
  });
  latest();
  function notify(text) {
    status.textContent = text;
    clearTimeout(notify.timer);
    notify.timer = setTimeout(() => { status.textContent = ""; }, 4500);
  }
  const share = button("broadcast-icon", "", async () => {
    try {
      if (navigator.share) await navigator.share({title:document.title, url:location.href});
      else {
        await navigator.clipboard.writeText(location.href);
        notify(tr("Посилання скопійовано", "Link copied"));
      }
    } catch (error) {
      if (error.name !== "AbortError") notify(tr("Не вдалося поділитися", "Could not share"));
    }
  });
  actions.append(icon(share, "share", tr("Поділитися", "Share")));

  // No dedicated chat read endpoint. Read only this room's authorised HTML.
  async function readPage(path, signal) {
    const response = await fetch(path, {cache:"no-store", signal, redirect:"error"});
    if (!response.ok) throw Object.assign(new Error(T.requestError), {status:response.status});
    return new DOMParser().parseFromString(await response.text(), "text/html");
  }
  let timer, pending, stopped = false;
  let stopVideo, checkVideo;
  function pause() {
    clearTimeout(timer);
    pending?.abort();
  }
  async function refresh(sent = false) {
    pause();
    if (document.hidden || stopped) return;
    const request = pending = new AbortController();
    try {
      const page = await readPage(location.pathname, request.signal);
      if (request.signal.aborted) return;
      const fresh = page.querySelector(".live-chat");
      if (!fresh || (form && page.querySelector(".comment-form")?.getAttribute("action") !== form.getAttribute("action"))) {
        stopped = true;
        stopVideo?.();
        location.reload();
        return;
      }
      checkVideo?.(page);
      if (fresh.innerHTML !== chat.innerHTML) {
        const follow = sent || nearBottom();
        chat.replaceChildren(...fresh.childNodes);
        if (follow) latest();
        else if (!chat.hidden) jump.hidden = false;
      }
    } catch (error) {
      if (request.signal.aborted) return;
      if ([401,403,404].includes(error.status)) {
        stopped = true;
        stopVideo?.();
        location.reload();
        return;
      }
      if (sent) notify(tr("Надіслано. Оновлюємо чат…", "Sent. Refreshing chat…"));
    } finally {
      if (!request.signal.aborted && !stopped) timer = setTimeout(refresh, 6000);
    }
  }
  form?.addEventListener("submit", async event => {
    event.preventDefault();
    const input = form.elements.body;
    const body = input.value.trim();
    if (!body || form.dataset.busy) return;
    form.dataset.busy = "1";
    try {
      const response = await postJson(form.getAttribute("action"), {body});
      if (!response.ok) throw new Error(T.requestError);
      if (input.value.trim() === body) input.value = "";
      if (chat.hidden) toggle.click();
      refresh(true);
    } catch (error) { notify(error.message); }
    finally { delete form.dataset.busy; }
  });
  timer = setTimeout(refresh, 6000);
  document.addEventListener("visibilitychange", () => document.hidden ? pause() : refresh());
  window.addEventListener("pagehide", pause);
  window.addEventListener("pageshow", e => { if (e.persisted) refresh(); });

  // Consume the explicit preview action once, in the newly created room.
  // Opening a URL or switching accounts can never initiate camera capture.
  let cameraRequest;
  if (form && !report && username === stage.dataset.liveViewer) {
    try {
      const key = "orysa:live:camera";
      cameraRequest = JSON.parse(sessionStorage.getItem(key));
      sessionStorage.removeItem(key);
    } catch { cameraRequest = null; }
  }
  function requestedCamera(mode) {
    const request = cameraRequest;
    cameraRequest = null;
    const ttl = request?.until - Date.now();
    return !!request && request.owner === username && request.mode === mode &&
      String(request.id) === stage.dataset.liveSession && ttl > 0 && ttl <= 20000 &&
      !document.hidden && !stopped && performance.getEntriesByType("navigation")[0]?.type === "navigate";
  }
  // Consent for a viewer can follow intentional swipes only. It never
  // grants capture, never persists across reloads and is scoped to one room.
  const watchKey = "orysa:live:watch-swipe";
  let followSwipes = false;
  if (form && report && !ai) {
    try {
      const next = JSON.parse(sessionStorage.getItem(watchKey));
      sessionStorage.removeItem(watchKey);
      const ttl = next?.until - Date.now();
      followSwipes = !!next && next.viewer === stage.dataset.liveViewer &&
        next.id === stage.dataset.liveSession && next.path === location.pathname &&
        ttl > 0 && ttl <= 20000 && !document.hidden &&
        performance.getEntriesByType("navigation")[0]?.type === "navigate";
    } catch {}
  }
  // Swipe only over the picture. Chat scrolling, inputs, gifts, and guest
  // controls retain their own gestures. Ask the server for a fresh audience-
  // filtered list only on a deliberate swipe, never on background refresh.
  if (report || !form) {
    let start, moving;
    const idle = () => !stopped && !document.hidden &&
      !document.querySelector("dialog[open],.guest-tile:not([hidden])") &&
      !form?.elements.body.value.trim();
    const jump = async direction => {
      if (!idle() || moving) return;
      const controller = moving = new AbortController();
      const timer = setTimeout(() => controller.abort(), 6000);
      try {
        const res = await fetch("/live?directory=1", {cache:"no-store",redirect:"error",
          signal:controller.signal,headers:{Accept:"application/json"}});
        if (!res.ok) throw Error();
        const data = await res.json();
        if (data.viewer !== stage.dataset.liveViewer || !idle() || controller.signal.aborted) return;
        const template = document.createElement("template");
        template.innerHTML = data.items;
        const links = [...template.content.querySelectorAll(".live-card a.person-photo")]
          .map(link => ({path:link.getAttribute("href"), id:link.parentElement.dataset.room}))
          .filter(link => /^\/live\/[a-zA-Z0-9_]+$/.test(link.path) && link.path !== "/live/"+data.viewer);
        const index = links.findIndex(link => link.id === stage.dataset.liveSession);
        const target = links[index < 0 ? 0 : (index + direction + links.length) % links.length];
        if (!target || target.path === location.pathname)
          return notify(tr("Інших ефірів зараз немає", "No other live rooms right now"));
        if (followSwipes) {
          try {
            sessionStorage.setItem(watchKey,JSON.stringify({...target,viewer:data.viewer,until:Date.now()+20000}));
          } catch {} // The next room will ask again if storage is unavailable.
        }
        stopVideo?.();
        location.replace(target.path);
      } catch {
        if (!document.hidden) notify(tr("Не вдалося оновити ефіри", "Could not refresh live rooms"));
      } finally { clearTimeout(timer); moving = null; }
    };
    document.addEventListener("touchstart", event => {
      start = null;
      if (event.touches.length !== 1 || !idle() ||
          event.target.closest("button,a,input,textarea,summary,dialog,.live-chat,.live-tools,.guest-tile,[role=button]")) return;
      const touch = event.touches[0], rect = stage.getBoundingClientRect();
      if (touch.clientX < rect.left+20 || touch.clientX > rect.right-20 ||
          touch.clientY < rect.top+48 || touch.clientY > rect.bottom-45) return;
      start = {x:touch.clientX, y:touch.clientY, time:performance.now()};
    }, {passive:true});
    document.addEventListener("touchcancel", () => { start = null; }, {passive:true});
    document.addEventListener("touchend", event => {
      const from = start;
      start = null;
      if (!from || event.touches.length || performance.now()-from.time > 750) return;
      const touch = event.changedTouches[0];
      const dy = touch.clientY-from.y;
      if (Math.abs(dy) > Math.max(70, Math.abs(touch.clientX-from.x)*2)) jump(dy < 0 ? 1 : -1);
    }, {passive:true});
    window.addEventListener("pagehide", () => { moving?.abort(); start = null; });
  }

  // One-way WebRTC. Only signed-in viewers can use the session signalling API.
  if (form && !ai) stage.dataset.sfu ? setupSfu() : setupVideo();

  function cameraError(error, fallback) {
    if (!navigator.mediaDevices?.getUserMedia)
      return tr("Відкрийте Orysa через HTTPS у браузері з підтримкою камери.",
        "Open Orysa over HTTPS in a browser with camera support.");
    if (error?.name === "NotAllowedError")
      return tr("Дозвольте доступ до камери в браузері.", "Allow camera access in your browser.");
    if (error?.name === "NotFoundError")
      return tr("Камеру не знайдено. Перевірте підключення.", "No camera found. Check the connection.");
    if (error?.name === "NotReadableError")
      return tr("Камера недоступна. Закрийте інші застосунки, які її використовують.",
        "Camera unavailable. Close other apps using it.");
    return fallback;
  }

  // LiveKit SFU: no viewer limit, the host uploads one stream.
  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = resolve;
      script.onerror = () => reject(new Error(src));
      document.head.append(script);
    });
  }
  async function setupSfu() {
    try {
      await loadScript("/static/livekit-client.umd.js");
      await loadScript(versioned("/static/live-sfu.js"));
      await window.orysaLiveSfu.setup({
        stage, publishing: !report, tr, el, button, notify, postJson, cameraError,
        startFromPreview: requestedCamera("sfu"), watchOnEntry:followSwipes,
        cancelWatching: () => { followSwipes = false; },
        liveId: form.getAttribute("action").match(/\/live\/(\d+)\//)[1],
        setStop: fn => { stopVideo = fn; },
      });
    } catch (error) {
      setupVideo(); // SFU недоступний: лишаємо пряме WebRTC
    }
  }

  function setupVideo() {
    const publishing = !report;
    const room = form.getAttribute("action");
    const start = publishing ? tr("Увімкнути камеру", "Start camera") : tr("Дивитися відео", "Watch video");
    const stop = publishing ? tr("Вимкнути камеру", "Stop camera") : tr("Закрити відео", "Close video");
    const prompt = sheet(start);
    const consent = button("btn btn-primary", start, () => begin());
    prompt.append(el("p", "", publishing ?
      tr("До чотирьох глядачів. Мікрофон вмикається окремо. За прямого з’єднання вони можуть бачити вашу IP-адресу.",
        "Up to four viewers. Turn on the microphone separately. Direct connections may reveal your IP address to viewers.") :
      tr("Ваша камера й мікрофон залишаться вимкненими. За прямого з’єднання ведучий може бачити вашу IP-адресу.",
        "Your camera and mic stay off. A direct connection may reveal your IP address to the host.")), consent);
    if (!publishing) {
      const option = el("label","live-watch-swipes");
      const box = el("input","");
      box.type = "checkbox";
      option.append(box, tr("Підключати відео наступних ведучих під час гортання. Вони теж можуть бачити вашу IP-адресу.",
        "Connect to the next hosts’ video when swiping. They may also see your IP address."));
      consent.before(option);
      consent.addEventListener("click", () => { followSwipes = box.checked; });
    }
    const control = button("live-camera", start, () => {
      followSwipes = false;
      active ? finish() : prompt.showModal();
    });
    control.setAttribute("aria-pressed", "false");
    const video = el("video", "live-video");

    const tools = el("div", "live-tools");
    video.muted = video.autoplay = video.playsInline = true;
    video.hidden = true;
    const options = el("details", "live-options");
    options.append(el("summary", "", tr("Камера", "Camera")));
    options.hidden = true;
    if (window.OrysaFilters) {
      const bar = OrysaFilters.picker(name => OrysaFilters.apply(video, name));
      bar.classList.add("live-filters");
      options.append(bar);
    }
    const audio = el("audio", "");
    let mic, failures = 0, resuming = false;
    const sound = button("live-sound", "", async () => {
      if (!active) return;
      const {signal} = active;
      if (!publishing) {
        if (!audio.paused) audio.pause();
        else {
          try { await audio.play(); }
          catch { if (!signal.aborted) notify(failure); }
        }
        updateSound();
        return;
      }
      if (mic) return mute();
      sound.disabled = true;
      try {
        const stream = await navigator.mediaDevices.getUserMedia({audio:true, video:false});
        const track = stream.getAudioTracks()[0];
        if (signal.aborted) return track.stop();
        mic = track;
        track.onended = () => { if (mic === track) mute(); };
        await Promise.all([...peers.values()].map(peer => setMic(peer)));
      } catch {
        if (!signal.aborted) {
          mute();
          notify(tr("Перевірте доступ до мікрофона", "Check microphone access"));
        }
      } finally {
        if (!signal.aborted) updateSound();
      }
    });
    function updateSound() {
      const on = publishing ? !!mic : !audio.paused;
      sound.textContent = publishing ?
        (on ? tr("Вимкнути мікрофон", "Mute mic") : tr("Увімкнути мікрофон", "Start mic")) :
        (on ? tr("Вимкнути звук", "Mute") : tr("Увімкнути звук", "Listen"));
      sound.setAttribute("aria-pressed", String(on));
      sound.disabled = false;
      sound.hidden = publishing ? !source : !audio.srcObject;
    }
    async function setMic(peer) {
      if (!peer.voice) return;
      try { await peer.voice.replaceTrack(mic || null); }
      catch (error) { if (peer.pc.signalingState !== "closed") throw error; }
    }
    function mute() {
      mic?.stop();
      mic = null;
      for (const peer of peers.values()) setMic(peer).catch(() => {});
      updateSound();
    }
    sound.hidden = true;
    tools.append(control, sound, options);
    const waiting = el("div", "live-waiting");
    waiting.setAttribute("role", "status");
    waiting.hidden = true;
    stage.append(video, audio, waiting, tools);
    function waitForVideo(message) {
      // Let the existing IntersectionObserver suspend 3D while the browser
      // negotiates WebRTC or renders the camera in front of the avatar.
      stage.toggleAttribute("data-video-active", true);
      waiting.textContent = message;
      waiting.hidden = false;
    }
    const peers = new Map();
    let active, source, pollTimer, deadline, retryTimer;
    const failure = tr("Відео недоступне. Спробуйте ще раз.", "Video unavailable. Try again.");

    function drop(name) {
      const peer = peers.get(name);
      if (!peer) return;
      peers.delete(name);
      clearTimeout(peer.timeout);
      peer.pc.close();
    }
    function finish(message) {
      active?.abort();
      active = null;
      clearTimeout(pollTimer);
      clearTimeout(deadline);
      clearTimeout(retryTimer);
      waiting.hidden = true;
      stage.removeAttribute("data-video-active");
      for (const name of peers.keys()) drop(name);
      source?.getTracks().forEach(track => track.stop());
      source = video.srcObject = null;
      audio.pause();
      audio.srcObject = null;
      mute();
      options.hidden = true;
      options.open = false;
      failures = 0;
      resuming = false;
      video.hidden = true;
      control.textContent = start;
      control.setAttribute("aria-pressed", "false");
      if (message) notify(message);
    }
    function play() {
      const current = video.srcObject;
      if (!current || document.hidden) return;
      video.play().catch(() => {
        if (video.srcObject === current && !document.hidden && video.paused) finish(failure);
      });
    }
    function show(stream) {
      stage.toggleAttribute("data-video-active", true);
      video.srcObject = stream;
      video.hidden = false;
      control.textContent = stop;
      updateSound();
      play();
    }
    // The generic signal route is not proof of a private follow relationship.
    // Fail closed for private hosts and stale or signed-out tabs.
    stopVideo = finish;
    async function verifyHost(signal, page) {
      // Use the anonymous room view to check public access without reading settings.
      const publicRoom = await fetch(location.pathname, {
        credentials:"omit", cache:"no-store", signal, redirect:"error"
      });
      if (!publicRoom.ok || page.querySelector(".live-room + section .post-menu") ||
          page.querySelector(".comment-form")?.getAttribute("action") !== room) {
        throw new Error("Unavailable");
      }
    }
    const unavailable = tr("Для відео потрібен активний ефір з публічного профілю. Перевірте доступ і спробуйте ще раз.",
      "Video requires an active live room on a public profile. Check access and try again.");
    checkVideo = page => {
      if (!publishing || !active) return;
      const {signal} = active;
      verifyHost(signal, page).catch(() => { if (!signal.aborted) finish(unavailable); });
    };
    function resumeViewer(expiresAt) {
      finish();
      resuming = true;
      begin(expiresAt);
    }
    function noRoute(peer, desc) {
      // Only complete descriptions are exchanged here. A candidate on
      // either end may still allow a peer-reflexive connection.
      return !peer.sentCandidates && !/^a=candidate:/m.test(desc.sdp);
    }
    function connect(name, id) {
      drop(name);
      const pc = window.orysaCallPeer();
      const peer = {pc, id};
      peers.set(name, peer);
      function failed() {
        if (peers.get(name) !== peer) return;
        if (publishing) drop(name);
        else if (peer.wasConnected && !resuming && !stopped && !document.hidden) {
          // Replace a failed viewer connection once after a network handoff.
          resumeViewer();
        } else finish(failure);
      }
      peer.timeout = setTimeout(failed, 20000);
      pc.onconnectionstatechange = () => {
        if (pc.connectionState === "connected") {
          peer.wasConnected = true;
          clearTimeout(peer.timeout);
        }
        if (pc.connectionState === "disconnected") {
          clearTimeout(peer.timeout);
          peer.timeout = setTimeout(failed, 4000);
        }
        if (["failed", "closed"].includes(pc.connectionState)) failed();
      };
      return peer;
    }
    // Include gathered candidates in one SDP so out-of-order ICE cannot be lost.
    async function send(name, peer, description, signal) {
      const pc = peer.pc;
      await pc.setLocalDescription(description);
      if (pc.iceGatheringState !== "complete") {
        await new Promise(resolve => {
          const timeout = setTimeout(done, 3000);
          function done() {
            clearTimeout(timeout);
            pc.onicegatheringstatechange = null;
            resolve();
          }
          pc.onicegatheringstatechange = () => {
            if (pc.iceGatheringState === "complete") done();
          };
        });
      }
      if (signal.aborted || peers.get(name) !== peer) return;
      const sdp = pc.localDescription.sdp;
      peer.sentCandidates = /^a=candidate:/m.test(sdp);
      await postJson("/live/signal", {to:name, kind:description.type,
        payload:{room, id:peer.id, sdp}}, signal);
    }
    async function handle({from, kind, payload}, signal) {
      if (payload?.room !== room || typeof payload.sdp !== "string" ||
          typeof payload.id !== "string" || payload.id.length !== 36) return;
      const desc = {type:kind, sdp:payload.sdp};
      if (!publishing) {
        const peer = peers.get(username);
        if (kind !== "answer" || from !== username || peer?.id !== payload.id ||
            peer.pc.signalingState !== "have-local-offer") return;
        clearTimeout(retryTimer);
        await peer.pc.setRemoteDescription(desc);
        if (signal.aborted || peers.get(username) !== peer) return;
        if (noRoute(peer, desc)) {
          finish(tr("Не вдалося підключити відео. Спробуйте іншу мережу.",
            "Could not connect video. Try another network."));
        }
        return;
      }
      if (kind !== "offer" || !source || (peers.size >= 4 && !peers.has(from))) return;
      const peer = connect(from, payload.id);
      try {
        await peer.pc.setRemoteDescription(desc);
        if (signal.aborted || peers.get(from) !== peer) return;
        peer.pc.addTrack(source.getVideoTracks()[0], source);
        // Negotiate a send slot even when the host starts with the mic off.
        const voice = peer.pc.getTransceivers().find(t => t.receiver.track.kind === "audio");
        if (voice) {
          voice.direction = "sendonly";
          peer.voice = voice.sender;
          await setMic(peer);
        }
        await send(from, peer, await peer.pc.createAnswer(), signal);
        if (peers.get(from) === peer && noRoute(peer, desc)) drop(from);
      } catch {
        if (peers.get(from) === peer) drop(from);
      }
    }
    async function poll(signal) {
      if (signal.aborted) return;
      try {
        const response = await fetch("/live/signal", {cache:"no-store", signal});
        if ([401, 403, 404].includes(response.status)) {
          if (!signal.aborted) finish(failure);
          return;
        }
        if (!response.ok) throw new Error();
        const {signals} = await response.json();
        if (signal.aborted) return;
        failures = 0;
        for (const item of signals) handle(item, signal).catch(() => {
          if (!signal.aborted && !publishing) finish(failure);
        });
      } catch {
        if (signal.aborted) return;
        if (++failures >= 5) return finish(failure);
        if (failures === 1) notify(tr("Відновлюємо зв’язок…", "Reconnecting…"));
        pollTimer = setTimeout(() => poll(signal), Math.min(4000, failures * 1000));
        return;
      }
      pollTimer = setTimeout(() => poll(signal), 1500);
    }
    async function begin(expiresAt = performance.now() + 18000) {
      prompt.close();
      if (active || stopped) return;
      active = new AbortController();
      const {signal} = active;
      control.textContent = tr("Скасувати", "Cancel");
      control.setAttribute("aria-pressed", "true");
      try {
        if (publishing) {
          try { await verifyHost(signal, await readPage(location.pathname, signal)); }
          catch {
            if (!signal.aborted) finish(unavailable);
            return;
          }
          if (signal.aborted) return;
          // Effects are optional. If the module cannot load, keep the native
          // camera available. Never retry a denied camera permission.
          let openCamera;
          if (HTMLCanvasElement.prototype.captureStream && signal.throwIfAborted) {
            try { ({openCamera} = await import(versioned("/static/camera-tools.js"))); }
            catch { /* use the browser video track below */ }
            if (signal.aborted) return;
          }
          if (openCamera) {
            const camera = await openCamera(signal, notify, () => { if (!signal.aborted) finish(failure); });
            if (signal.aborted) return;
            source = camera.stream();
            options.append(camera.controls);
            options.hidden = false;
          } else {
            const stream = await navigator.mediaDevices.getUserMedia({video:true, audio:false});
            if (signal.aborted) return stream.getTracks().forEach(t => t.stop());
            source = stream;
          }
          const track = source.getVideoTracks()[0];
          track.onended = () => { if (!signal.aborted) finish(failure); };
          track.onunmute = () => { if (!signal.aborted) play(); };
          show(source);
        } else {
          waitForVideo(resuming ? tr("Відновлюємо ефір…", "Reconnecting…") :
            tr("Підключаємо відео…", "Connecting video…"));
          const peer = connect(username, crypto.randomUUID());
          // If the local browser had no route, a delayed answer must not
          // mislabel a network failure as the host having no camera.
          deadline = setTimeout(() => {
            if (signal.aborted || peers.get(username) !== peer) return;
            finish(peer.sentCandidates === false
              ? tr("Не вдалося підключити відео. Спробуйте іншу мережу.",
                "Could not connect video. Try another network.")
              : tr("Немає відео від ведучого.", "No video from host."));
          }, expiresAt - performance.now());
          peer.pc.addTransceiver("video", {direction:"recvonly"});
          peer.pc.addTransceiver("audio", {direction:"recvonly"});
          peer.pc.ontrack = ({track}) => {
            if (signal.aborted) return;
            if (track.kind === "audio") {
              audio.srcObject = new MediaStream([track]);
              updateSound();
              return;
            }
            const display = () => {
              if (!signal.aborted) show(new MediaStream([track]));
            };
            track.onmute = () => {
              if (signal.aborted) return;
              video.hidden = true;
              waitForVideo(tr("Відновлюємо ефір…", "Reconnecting…"));
              clearTimeout(deadline);
              deadline = setTimeout(() => finish(failure), 8000);
            };
            track.onunmute = display;
            if (!track.muted) display();
            track.onended = () => { if (!signal.aborted) finish(); };
          };
          await send(username, peer, await peer.pc.createOffer(), signal);
          if (signal.aborted) return;
          // A lost answer has already been drained from the signalling queue.
          // Retry once with a new ID so stale answers cannot replace this peer.
          if (!resuming) {
            retryTimer = setTimeout(() => {
              if (signal.aborted || peer.pc.remoteDescription || stopped || document.hidden) return;
              // Keep the original startup deadline, including this retry.
              if (expiresAt - performance.now() >= 6000) resumeViewer(expiresAt);
            }, 7000);
          }
        }
        poll(signal);
      } catch (error) {
        if (!signal.aborted) finish(publishing ? cameraError(error, failure) : failure);
      }
    }
    audio.addEventListener("pause", updateSound);
    video.addEventListener("playing", () => {
      if (!active || !video.srcObject || video.hidden) return;
      waiting.hidden = true;
      clearTimeout(deadline);
      resuming = false;
    });
    document.addEventListener("visibilitychange", () => {
      if (publishing && document.hidden) finish();
      else play();
    });
    window.addEventListener("pagehide", () => finish());
    if (publishing ? requestedCamera("direct") : followSwipes) begin();
  }

  // Only other signed-in viewers of a human host have a report form.
  if (!form || !report || ai || !giftLink) return;
  const gifts = sheet(tr("Подарунки", "Gifts") + " · @" + username);
  const tabs = el("div", "gift-tabs");
  const grid = el("div", "gift-grid");
  const info = el("p", "gift-info");
  info.setAttribute("role", "status");
  const confirm = el("div", "gift-review");
  const send = button("btn btn-primary", tr("Підтвердити", "Confirm"), deliver);
  const note = el("input", "");
  note.type = "text";
  note.maxLength = 200;
  note.placeholder = tr("Повідомлення за бажанням", "Optional message");
  note.setAttribute("aria-label", note.placeholder);
  const summary = el("p", "");
  const review = el("div", "gift-overview");
  const preview = el("div", "gift-sample");
  const replay = button("gift-replay", tr("Переглянути ще раз", "Replay preview"), previewChoice);
  const details = el("div", "");
  summary.setAttribute("aria-live", "polite");
  details.append(summary, replay);
  review.append(preview, details);
  confirm.append(review, note, send);
  confirm.hidden = true;
  const budget = el("select", "gift-budget");
  budget.setAttribute("aria-label", tr("Ціна подарунка", "Gift price"));
  budget.add(new Option(tr("Усі ціни", "All prices"), "all"));
  const affordable = new Option(tr("За балансом", "Within balance"), "balance");
  budget.add(affordable);
  for (const cap of [50, 250, 1000]) budget.add(new Option(tr("До ", "Up to ") + cap + " ◈", String(cap)));
  let balance = null;
  const toolbar = el("div", "gift-tools");
  toolbar.append(info, budget);
  const empty = el("p", "gift-info");
  empty.setAttribute("role", "status");
  const shelf = el("div", "gift-shelf");
  shelf.append(grid);
  gifts.classList.add("gift-picker");
  gifts.append(tabs, toolbar, empty, shelf, confirm);
  gifts.addEventListener("orysa:free-selected", () => {
    selected = null;
    confirm.hidden = true;
    for (const tile of grid.querySelectorAll('[aria-pressed="true"]')) tile.setAttribute("aria-pressed","false");
  });
  budget.addEventListener("change", () => {
    const cap = budget.value === "balance" ? balance : Number(budget.value);
    let count = 0;
    for (const tile of grid.children) {
      tile.hidden = budget.value !== "all" && Number(tile.dataset.price) > cap;
      if (!tile.hidden) count++;
      else if (tile.getAttribute("aria-pressed") === "true") {
        tile.setAttribute("aria-pressed", "false");
        selected = null;
        confirm.hidden = true;
      }
    }
    empty.textContent = count ? "" : tr("За цю суму подарунків немає", "No gifts in this price range");
    shelf.scrollTop = 0;
  });
  const animateTab = button("", tr("Подарунки", "Gifts"), () => load(false));
  const wardrobeTab = button("", tr("Гардероб", "Wardrobe"), () => load(true));
  tabs.append(animateTab, wardrobeTab);
  const open = button("broadcast-icon broadcast-gift", "", () => {
    gifts.showModal();
    if (!sending) load(false);
  });
  actions.insertBefore(icon(open, "gift", tr("Подарунки", "Gifts")), share);
  let loading, selected, sending = false;
  gifts.addEventListener("close", () => { loading?.abort(); if (!sending) note.value = ""; });
  function artwork(item) {
    const art = el("span", "gift-art");
    art.setAttribute("aria-hidden", "true");
    if (item.value) addGarmentPicture(art, item.value);
    if (!art.children.length) art.textContent = item.emoji || "🎁";
    return art;
  }
  function previewChoice() {
    if (!selected) return;
    const sample = artwork(selected);
    sample.classList.add("orysa-gift-preview");
    preview.replaceChildren(sample);
  }
  function showEffect(item) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const effect = el("div", "live-effect");
    effect.setAttribute("aria-hidden", "true");
    effect.append(artwork(item));
    stage.append(effect);
    effect.addEventListener("animationend", e => { if (e.target === effect) effect.remove(); });
    setTimeout(() => effect.remove(), 3000);
  }
  function addChoice(item) {
    const tile = button("gift-tile", "", () => {
      if (sending || gifts.dataset.freeSending) return;
      gifts.dispatchEvent(new Event("orysa:reset-free"));
      selected = item;
      for (const other of grid.children) other.setAttribute("aria-pressed", String(other === tile));
      summary.textContent = item.value
        ? tr("«" + item.label + "» перейде з твого гардероба до @", "Transfer “" + item.label + "” from your wardrobe to @") + username
        : item.description + " → @" + username;
      send.textContent = item.price ? tr("Списати " + item.price + " ◈ і подарувати", "Spend " + item.price + " ◈ and send")
        : tr("Передати річ", "Transfer item");
      send.disabled = balance !== null && Number(item.price) > balance;
      if (send.disabled) send.textContent = tr("Бракує ", "Short by ") + (Number(item.price) - balance) + " ◈";
      previewChoice();
      confirm.hidden = false;
      tile.scrollIntoView({block:"nearest"});
      confirm.scrollIntoView({block:"nearest"});
    });
    tile.setAttribute("aria-pressed", "false");
    if (item.value) addGarmentPicture(tile, item.value);
    if (!tile.children.length) tile.append(el("span", "gift-symbol", item.emoji));
    tile.append(el("span", "", item.label));
    if (item.price) tile.dataset.price = item.price;
    if (item.price) tile.append(el("small", "", item.price + " ◈"));
    grid.append(tile);
  }
  async function load(wardrobe) {
    if (sending || gifts.dataset.freeSending) return;
    gifts.dataset.catalog = wardrobe ? "wardrobe" : "gifts";
    gifts.dispatchEvent(new Event("orysa:reset-free"));
    shelf.scrollTop = 0;
    loading?.abort();
    const request = loading = new AbortController();
    selected = null;
    balance = null;
    send.disabled = false;
    budget.hidden = true;
    budget.value = "all";
    empty.textContent = "";
    grid.replaceChildren();
    confirm.hidden = true;
    info.textContent = tr("Завантаження…", "Loading…");
    animateTab.setAttribute("aria-pressed", String(!wardrobe));
    wardrobeTab.setAttribute("aria-pressed", String(wardrobe));
    try {
      const doc = await readPage(wardrobe ? "/collections" : host.pathname, request.signal);
      if (request.signal.aborted) return;
      if (wardrobe) {
        for (const source of doc.querySelectorAll('form[action="/gifts"]')) {
          const {field, value, idem} = source.elements;
          if (!["top","bottoms","shoes","accessory"].includes(field.value)) continue;
          const label = source.closest(".item-card").querySelector("strong").textContent;
          addChoice({label, value:value.value, emoji:"🎁",
            url:"/gifts", data:{username, field:field.value, value:value.value, idem:idem.value}});
        }
        info.textContent = grid.children.length ? tr("Передача власної речі", "Transfer an item you own")
          : tr("Немає речей для передачі", "No items available to transfer");
      } else {
        const path = "/users/" + username + "/gift";
        const source = doc.querySelector('form[action="' + path + '"]');
        if (!source) throw new Error(T.requestError);
        for (const option of source.elements.gift_key.options) {
          const description = option.textContent.trim();
          const match = description.match(/^(\S+) (.+) — (\d+)/);
          if (!match) continue;
          addChoice({label:match[2], emoji:match[1], price:match[3], description,
            url:path, data:{gift_key:option.value, idem:source.elements.idem.value}});
        }
        if (!grid.children.length) throw new Error(T.requestError);
        const label = source.querySelector(".coin-inline")?.nextSibling?.textContent.trim().replace(/[)]$/, "");
        if (/^\d+$/.test(label)) balance = Number(label);
        affordable.disabled = balance === null;
        info.textContent = balance === null ? "" : tr("Баланс ", "Balance ") + balance + " ◈";
        budget.hidden = false;
      }
    } catch {
      if (request.signal.aborted) return;
      info.textContent = tr("Не вдалося завантажити. ", "Could not load. ");
      info.append(button("gift-retry", T.itemRetry, () => load(wardrobe)));
    }
  }
  async function deliver() {
    if (!selected || sending || gifts.dataset.freeSending) return;
    gifts.dataset.paidSending = "1";
    const item = selected;
    sending = budget.disabled = send.disabled = animateTab.disabled = wardrobeTab.disabled = true;
    try {
      const data = await postJson(item.url, {...item.data, message:note.value.trim()});
      if (!data.ok) throw new Error(T.requestError);
      gifts.close();
      note.value = "";
      if (!data.replay) showEffect(item);
      notify(data.replay ? tr("Запит уже виконано", "Already processed") : tr("Подарунок надіслано", "Gift sent"));
    } catch (error) {
      if (gifts.open) info.textContent = error.message;
      else notify(error.message);
    } finally {
      delete gifts.dataset.paidSending;
      sending = budget.disabled = send.disabled = animateTab.disabled = wardrobeTab.disabled = false;
    }
  }
})();

const style = document.createElement("style");
style.textContent = "@keyframes floatUp{from{opacity:1;transform:translateY(0)}to{opacity:0;transform:translateY(-80px)}}";
document.head.append(style);
