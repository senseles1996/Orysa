// One invited guest. A viewer and a publisher both opt in before opening a
// peer connection. Publishing never starts from a poll or a push event.
(() => {
  const stage = document.querySelector('.live-room[data-live-public="1"]');
  if (!stage?.dataset.liveViewer || document.querySelector(".ai-label")) return;
  const url = "/live/" + stage.dataset.liveSession + "/guests";
  const uk = document.documentElement.lang === "uk";
  const t = (a,b) => uk ? a : b;
  const node = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const button = (cls, label, action) => {
    const el = node("button", cls, label);
    el.type = "button";
    el.onclick = action;
    return el;
  };
  const icon = t("Гість ефіру", "Live guest");
  const battle = t("Батл 1 на 1", "1v1 battle");
  const title = node("strong", "guest-name");
  const panel = node("dialog", "broadcast-sheet guest-sheet");
  panel.setAttribute("aria-label", icon);
  const body = node("section", "guest-actions");
  const error = node("p", "guest-error");
  error.setAttribute("role", "status");
  const head = node("header", "sheet-head");
  const close = button("broadcast-icon", "×", () => panel.close());
  close.setAttribute("aria-label", t("Закрити","Close"));
  head.append(node("h2", "", icon),close);
  const guide = node("section", "guest-battle");
  guide.hidden = true;
  const next = node("p", "guest-battle-next");
  next.setAttribute("aria-live", "polite");
  guide.append(node("strong","",battle + t(" · 2 хв", " · 2 min")),next,
    node("small","",t("Подарунок глядача дає обраній стороні 1 бал. Останні 20 с — по 2 бали.",
      "Each spectator gift scores 1 point for the chosen side. Double points in the final 20 seconds.")));
  panel.append(head,guide,body,error);
  const launcher = button("broadcast-icon guest-open","", () => {
    updateGuide();
    panel.showModal();
    error.textContent = "";
    refresh();
  });
  launcher.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="1.85" aria-hidden="true"><circle cx="9" cy="8" r="4"/><path d="M2 20a7 6 0 0 1 14 0m1-10h6m-3-3v6"/></svg>';
  launcher.setAttribute("aria-label",icon);
  launcher.setAttribute("aria-haspopup","dialog");
  launcher.title = icon;
  const battleLabel = node("span", "guest-battle-label", t("Батл", "1v1"));
  battleLabel.hidden = true;
  const tip = node("span", "guest-tip");
  tip.setAttribute("aria-live", "polite");
  tip.hidden = true;
  launcher.append(battleLabel,tip);
  const tile = node("aside","guest-tile");
  tile.hidden = true;
  const video = node("video","guest-screen");
  video.playsInline = true;
  const controls = node("div", "guest-controls");
  const sound = button("guest-sound","",async () => {
    if (!session) return;
    if (session.source) {
      const track = session.source.getAudioTracks()[0];
      track.enabled = !track.enabled;
    } else {
      video.muted = video.paused ? false : !video.muted;
      if (video.paused) {
        try { await video.play(); } catch { return; }
      }
    }
    audioLabel();
  });
  const waiting = node("span", "guest-waiting", t("З’єднання…", "Connecting…"));
  waiting.setAttribute("role", "status");
  const exit = button("guest-stop", "×", () => stop());
  controls.append(sound,exit);
  tile.append(video,waiting,title,controls);

  let previewFilters;
  let info, timer, controller, session, busy = false, previous, capture;
  const unavailable = t("Гість зараз недоступний", "Guest unavailable");
  function audioLabel() {
    const mic = session?.source?.getAudioTracks()[0];
    const on = mic ? mic.enabled : !video.muted && !video.paused;
    sound.setAttribute("aria-pressed",String(on));
    sound.textContent = mic ? (on ? t("Мікр. увімк.", "Mic on") : t("Мікр. вимк.", "Mic off")) :
      (on ? t("Звук увімк.", "Sound on") : t("Звук вимк.", "Sound off"));
  }
  video.onplaying = audioLabel;
  video.onpause = audioLabel;
  // The room's existing scoreboard owns the single start/rematch action.
  // Opening this sheet must never capture media, connect peers or start a round.
  function updateGuide() {
    guide.hidden = battleLabel.hidden = !info?.host;
    if (!info?.host) return;
    const {seat, requests} = info;
    const board = stage.parentElement.querySelector(".duel-board:not([hidden])");
    let step;
    if (!seat) {
      step = requests.length ? t("Запроси одного з глядачів нижче. Він зможе обрати відео.",
        "Invite one viewer below. They can choose to join with video.") :
        t("Попроси глядача з публічним профілем натиснути «Попроситися в ефір».",
          "Ask a viewer with a public profile to tap “Ask to join”.");
    } else if (seat.state === "invited") {
      step = t("Чекаємо, поки гість обере «З камерою і мікрофоном».",
        "Waiting for the guest to choose “Join with camera and mic”.");
    } else if (seat.state === "audio") {
      step = t("Для батлу гість має вийти зі сцени та знову приєднатися з камерою.",
        "For a battle, the guest must leave the stage and rejoin with video.");
    } else if (!session) {
      step = t("Підключися до відео гостя нижче.", "Connect to the guest’s video below.");
    } else if (!stage.querySelector(".live-video:not([hidden])")) {
      step = t("Закрий це меню й увімкни свою камеру в ефірі.", "Close this menu and start your camera in the room.");
    } else if (!waiting.hidden || !board) {
      step = t("Чекаємо на з’єднання з гостем…", "Waiting for the guest connection…");
    } else if (board.disabled) {
      step = t("Стеж за рахунком над відео.", "Follow the score above the video.");
    } else {
      step = board.querySelector(".duel-bar[hidden]") ?
        t("Натисни «Батл 1 на 1» над відео, щоб почати.", "Tap “Battle 1 vs 1” above the video to start.") :
        t("Натисни «Реванш» над відео для нового раунду.", "Tap “Rematch” above the video for another round.");
    }
    if (next.textContent !== step) next.textContent = step;
  }
  function view() {
    updateGuide();
    const signature = JSON.stringify([info,!!session]);
    if (signature === previous) return;
    previous = signature;
    body.replaceChildren();
    const note = text => body.append(node("p","guest-info",text));
    const action = (name,label,fn,main=false) => body.append(button(
      "guest-"+name+" btn "+(main ? "btn-primary" : "btn-secondary"),label,
      () => act(fn)));
    if (!info) {
      note(t("Завантаження…", "Loading…"));
      return;
    }
    const {seat, mine, requests, host} = info;
    const live = seat && seat.state !== "invited";
    const invited = mine?.state === "invited";
    tip.textContent = invited ? "!" : host && requests.length ? String(requests.length) : live ? "•" : "";
    tip.hidden = !tip.textContent;
    launcher.title = (invited ? t("Вас запросили в ефір","You’re invited") :
      live ? icon + " · @" + seat.username : icon) + (host ? " · " + battle : "");
    launcher.setAttribute("aria-label",launcher.title);
    if (session) {
      note(session.source ? t("Ти в ефірі", "You’re live") : "@"+seat.username);
      action("end",session.source ? t("Залишити сцену", "Leave stage") :
        t("Відключитися від гостя", "Disconnect guest stream"),() => {stop();panel.close();});
    } else if (invited) {
      note(t("Ведучий запрошує тебе в ефір. Трансляцію можуть бачити ведучий і до чотирьох глядачів. За прямого з’єднання їм може бути видно твою IP-адресу.",
        "The host invited you. The host and up to four viewers can receive your stream. Direct links may reveal your IP address."));
      note(t("Відео й звук ведучого вмикаються окремо у вікні ефіру.",
        "You can turn on the host’s video and sound separately in the room."));
      note(t("Якщо приєднаєшся з камерою, ведучий зможе почати батл 1 на 1.",
        "If you join with video, the host can start a 1v1 battle."));
      action("audio", t("Вийти з мікрофоном", "Join with mic"),() => publish(mine,"audio"),true);
      action("video", t("З камерою і мікрофоном", "Join with camera and mic"),() => publish(mine,"video"));
    } else if (live && mine?.ticket !== seat.ticket) {
      note("@"+seat.username+" · "+(seat.state === "video" ? t("Відео", "Video") : t("Аудіо", "Audio")));
      note(t("Перегляд гостя не вмикає камеру чи мікрофон. За прямого з’єднання гість може бачити твою IP-адресу.",
        "Watching the guest does not activate your camera or mic. A direct link may reveal your IP address to the guest."));
      if (host) note(t("Щоб гість почув тебе, увімкни камеру й мікрофон ведучого.",
        "For the guest to hear you, turn on your host camera and mic."));
      action("watch", t("Підключитися до гостя", "Watch guest"),() => listen(seat),true);
    } else if (live) {
      note(t("Ти в ефірі з іншої вкладки", "You are live in another tab"));
    } else if (host && !seat) {
      if (!requests.length) note(t("Заявки з’являться тут на 90 секунд.",
        "Requests appear here for 90 seconds."));
      for (const request of requests) {
        note("@"+request.username);
        action("invite",t("Запросити", "Invite"),() => api("invite",request.ticket),true);
        action("decline",t("Відхилити", "Decline"),() => api("remove",request.ticket));
      }
    } else if (seat && host) {
      note(t("Запрошення надіслано · @", "Invited · @")+seat.username);
    } else if (mine) {
      note(t("Заявка надіслана. Залишайся в кімнаті. Коли ведучий підтвердить, вибереш звук або відео.",
        "Request sent. Stay in this room. Once accepted, choose audio or video."));
    } else if (info.canRequest) {
      note(t("Ведучий побачить твою заявку. Камера й мікрофон вмикаються лише після твого підтвердження.",
        "The host will see your request. You decide when to turn on your camera and mic."));
      action("request",t("Попроситися в ефір", "Ask to join"),() => api("request"),true);
    } else note(t("Для участі потрібен публічний профіль", "A public profile is required to join."));
    if (host && seat) action("remove",live ? t("Зняти гостя з ефіру","Remove guest") :
      t("Скасувати запрошення","Cancel invitation"),() => api("remove",seat.ticket));
    if (mine && !session) action("withdraw",invited ? t("Відмовитися","Decline") : live ?
      t("Залишити сцену", "Leave stage") : t("Скасувати заявку","Withdraw request"),() => api("leave",mine.ticket));
  }
  function api(action,ticket,extra={},signal) {
    return postJson(url,{action,ticket,...extra},signal || AbortSignal.timeout(8000));
  }
  async function act(fn) {
    if (busy) return;
    busy = true;
    error.textContent = "";
    body.inert = true;
    try { await fn(); }
    catch (e) {
      error.textContent = e.name === "NotAllowedError" ? t("Перевір доступ до пристрою","Check device permissions") :
        e.status === 429 ? t("Усі місця зайняті","All spots taken") : unavailable;
    } finally {
      busy = false;
      body.inert = false;
      refresh();
    }
  }
  async function refresh() {
    clearTimeout(timer);
    controller?.abort();
    if (document.hidden) return;
    const query = controller = new AbortController();
    const deadline = setTimeout(() => query.abort(), 6500);
    try {
      const response = await fetch(url,{cache:"no-store",redirect:"error",signal:query.signal,headers:{Accept:"application/json"}});
      if (!response.ok) throw Object.assign(Error(),{status:response.status});
      const data = await response.json();
      if (query !== controller) return;
      if (data.viewer !== stage.dataset.liveViewer) {stop(); location.reload(); return;}
      info = data;
      if (session && data.seat?.ticket !== session.ticket) stop(false);
      view();
    } catch (e) {
      if (query !== controller) return;
      if ([401,403,404].includes(e.status)) {
        info = null;
        launcher.hidden = true;
        stop(false);
        panel.close();
        return;
      }
      error.textContent = t("Немає зв’язку. Повторюємо…","Offline. Retrying…");
    } finally {
      clearTimeout(deadline);
      if (controller === query && !document.hidden && !launcher.hidden)
        timer = setTimeout(refresh, panel.open ? 1700 : 5000);
    }
  }
  function cleanup(s) {
    clearTimeout(s.timer);
    clearTimeout(s.deadline);
    clearTimeout(s.connectionTimer);
    s.controller.abort();
    for (const pc of s.peers.values()) pc.close();
    s.source?.getTracks().forEach(track => track.stop());
  }
  function stop(tell=true) {
    const s = session;
    if (!s) return;
    session = null;
    cleanup(s);
    previewFilters?.remove();
    previewFilters = null;
    video.style.removeProperty("filter");
    delete video.dataset.filter;
    video.srcObject = null;
    tile.hidden = true;
    if (tell) api(s.source ? "leave" : "disconnect",s.ticket,{peer:s.peer}).catch(()=>{}).finally(refresh);
    view();
  }
  function open(seat, source) {
    const s = session = {source, ticket:seat.ticket, controller:new AbortController(), peers:new Map()};
    s.signal = s.controller.signal;
    s.deadline = setTimeout(() => {if (session === s) stop();},14000);
    title.textContent = source ? t("Ти в ефірі","You’re live") : "@"+seat.username;
    exit.setAttribute("aria-label",source ? t("Залишити сцену","Leave stage") : t("Відключитися від гостя","Disconnect guest stream"));
    waiting.hidden = !!source;
    if (!source) {
      s.connectionTimer = setTimeout(() => { if (session === s) stop(); }, 20000);
    }
    tile.hidden = false;
    video.hidden = seat.state === "audio";
    const filters = window.OrysaFilters;
    if (source && seat.state === "video" && filters?.picker && filters.apply) {
      previewFilters = filters.picker(name => filters.apply(video, name));
      previewFilters.setAttribute("aria-label", t("Фільтри попереднього перегляду", "Preview filters"));
      tile.append(previewFilters);
    }
    video.muted = !!source;
    video.srcObject = source || new MediaStream();
    video.play().catch(()=>{});
    panel.close();
    audioLabel();
    view();
    return s;
  }
  async function publish(invitation,mode) {
    const token = capture = {};
    const source = await navigator.mediaDevices.getUserMedia({
      video: mode === "video" && {facingMode:"user",width:{ideal:480},height:{ideal:640},frameRate:{ideal:20}},
      audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}
    });
    try {
      const deviceLost = () => source.getTracks().some(track => track.readyState !== "live");
      if (capture !== token || document.hidden || !panel.open || deviceLost()) return;
      const result = await api("join", invitation.ticket,{mode});
      if (capture !== token || document.hidden || !panel.open || deviceLost()) {
        api("leave", invitation.ticket).catch(()=>{});
        return;
      }
      const s = open({...invitation,state:mode}, source);
      s.publisher = result.publisher;
      for (const track of source.getTracks()) track.onended = () => {if(session===s)stop();};
      sync(s);
    } finally {
      if (session?.source !== source) source.getTracks().forEach(track => track.stop());
    }
  }
  panel.onclose = () => {capture = null;};
  async function description(pc, desc) {
    await pc.setLocalDescription(desc);
    if (pc.iceGatheringState !== "complete") await new Promise(resolve => {
      const timeout = setTimeout(done,3000);
      function done() {
        clearTimeout(timeout);
        pc.onicegatheringstatechange = null;
        resolve();
      }
      pc.onicegatheringstatechange = () => {if (pc.iceGatheringState === "complete") done();};
    });
    return pc.localDescription.sdp;
  }
  function peerFor(s,key) {
    const pc = window.orysaCallPeer();
    s.peers.set(key,pc);
    pc.onconnectionstatechange = () => {
      if (session !== s) return;
      if (!s.source && pc.connectionState === "connected") {
        waiting.hidden = true;
        clearTimeout(s.connectionTimer);
      }
      if (!s.source && pc.connectionState === "disconnected") {
        waiting.hidden = false;
        clearTimeout(s.connectionTimer);
        s.connectionTimer = setTimeout(() => { if (session === s) stop(); }, 6000);
      }
      if (pc.connectionState === "failed") {
        if (s.source) pc.close();
        else stop();
      }
    };
    return pc;
  }
  async function listen(seat) {
    const s = open(seat,null);
    s.peer = crypto.randomUUID();
    try {
      const pc = peerFor(s,s.peer);
      pc.addTransceiver("audio",{direction:"recvonly"});
      if (seat.state === "video") pc.addTransceiver("video",{direction:"recvonly"});
      const play = () => {
        if (session !== s) return;
        video.play().catch(e => {
          if (session !== s || e.name !== "NotAllowedError") return;
          video.muted = true;
          video.play().catch(audioLabel);
          audioLabel();
        });
      };
      pc.ontrack = event => {
        if (session !== s) return;
        video.srcObject.addTrack(event.track);
        event.track.onunmute = play;
        play();
      };
      const sdp = await description(pc,await pc.createOffer());
      if (session !== s) return;
      await api("watch",s.ticket,{peer:s.peer,sdp},s.signal);
      sync(s);
    } catch (e) {
      if (session !== s) return;
      stop();
      panel.showModal();
      throw e;
    }
  }
  async function respond(s,link) {
    const pc = peerFor(s,link.peer);
    try {
      await pc.setRemoteDescription({type:"offer",sdp:link.offer});
      if (s.signal.aborted) return;
      for (const track of s.source.getTracks()) pc.addTrack(track, s.source);
      for (const tr of pc.getTransceivers()) tr.direction = tr.sender.track ? "sendonly" : "inactive";
      const sdp = await description(pc,await pc.createAnswer());
      if (!s.signal.aborted && s.peers.get(link.peer) === pc)
        await api("answer",s.ticket,{peer:link.peer,sdp,publisher:s.publisher},s.signal);
    } catch {
      pc.close();
      if (s.peers.get(link.peer) === pc) s.peers.delete(link.peer);
    }
  }
  async function sync(s) {
    if (s.signal.aborted) return;
    try {
      if (s.source) {
        if (document.hidden || s.source.getTracks().some(track => track.readyState !== "live")) {
          stop();
          return;
        }
        const data = await api("publish",s.ticket,{publisher:s.publisher},s.signal);
        if (session !== s) return;
        for (const [id,pc] of s.peers) if (!data.links.some(l => l.peer === id)) {
          pc.close();
          s.peers.delete(id);
        }
        for (const link of data.links)
          if (link.offer && !s.peers.has(link.peer)) respond(s,link);
      } else {
        const pc = s.peers.get(s.peer);
        const data = await api("listen",s.ticket,{peer:s.peer,connected:!!pc.remoteDescription},s.signal);
        if (session !== s) return;
        if (data.answer && !pc.remoteDescription)
          await pc.setRemoteDescription({type:"answer",sdp:data.answer});
      }
      // Close capture even if a subsequent request stalls indefinitely.
      clearTimeout(s.deadline);
      s.deadline = setTimeout(() => {if (session===s)stop();},14000);
      s.timer = setTimeout(() => sync(s),s.source ? 1500 :
        (s.peers.get(s.peer)?.remoteDescription ? 4500 : 950));
    } catch {
      if (session === s) stop();
    }
  }
  function mount() {
    const row = document.querySelector(".broadcast-head");
    if (!row) return false;
    row.insertBefore(launcher,row.querySelector(":scope > a"));
    document.body.append(panel);
    stage.append(tile);
    view();
    refresh();
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        capture = null;
        clearTimeout(timer);
        controller?.abort();
        stop();
      } else refresh();
    });
    window.addEventListener("pagehide",() => {
      capture = null;
      clearTimeout(timer);
      controller?.abort();
      stop();
    });
    window.addEventListener("pageshow", e => { if (e.persisted) refresh(); });
    return true;
  }
  if (!mount()) {
    const observer = new MutationObserver(() => { if(mount()) observer.disconnect(); });
    observer.observe(stage.parentElement,{childList:true});
    setTimeout(()=>observer.disconnect(),15000);
  }
})();
