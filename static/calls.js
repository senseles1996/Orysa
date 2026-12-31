/* Дзвінки Orysa 1-на-1: голос, відео, аватар-режим (голос + 3D-образ).
   Сигналізація — наявний WebRTC-шар сервера (/calls/<id>/signal).
   Камера/мікрофон лише після дотику користувача. */
(function () {
  "use strict";
  var card = document.querySelector("[data-call-target]");
  if (!card) return;
  // Android must start the microphone service while the activity is visible.
  // Acceptance plus live capture is enough. ICE can still be negotiating and
  // the UI must not claim the participants can already hear each other.
  const android = navigator.userAgent?.includes("OrysaAndroid/");
  const ios = navigator.userAgent?.includes("OrysaIOS/");
  let serviceActive = false, reportService;
  function holdAndroidCall(active) {
    if ((!android&&!ios) || active === serviceActive) return;
    if (active && !stream?.getAudioTracks().some(track => track.readyState === "live")) return;
    serviceActive = active;
    reportService?.();
    if(ios)try{
      window.webkit.messageHandlers.orysaCall.postMessage(active?"connected":"ended");
    }catch{}
  }
  if (android) {
    window.addEventListener("message", function bindCall(event) {
      if (event.data !== "orysa-call-state" || event.source || !event.ports.length) return;
      window.removeEventListener("message", bindCall);
      const port = event.ports[0];
      reportService = () => {
        try { port.postMessage(serviceActive ? "connected" : "ended"); }
        catch { /* The native activity may already have detached the port. */ }
      };
      document.addEventListener("visibilitychange", reportService);
      reportService();
    });
  }
  var target = card.getAttribute("data-call-target");
  var statusEl = document.getElementById("call-status");
  var hangup = document.getElementById("call-hangup");
  var csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  var pc = null, stream = null, callId = null, mode = "audio";
  var pollTimer = null, waitTimer = null, busy = false, generation = 0;
  var disconnectTimer = null, connectTimer = null, stopWatching = null;
  const reconnectWindowMs = 90000;
  var caller = false, wasConnected = false, restartAt = 0, nextSignalCheck = 0;
  var makingRestart = false, restartRetried = false;
  var qualityTimer = null, qualityEl = null, pipBtn = null;
  var upgradeBtn = null, upgradeRequest = null, peerDevices = null;
  var startBtn = document.getElementById("call-start");
  var entryMode = "audio", autoStartPending = false;
  const retryAudio = document.createElement("button");
  retryAudio.className = "btn call-audio-fallback";
  retryAudio.type = "button";
  retryAudio.hidden = true;
  const micIcon = card.querySelector('[data-call-icon="audio"] svg');
  if (micIcon) retryAudio.append(micIcon.cloneNode(true));
  retryAudio.append(document.documentElement.lang === "uk" ? "Зателефонувати голосом" : "Make a voice call");
  retryAudio.onclick = () => startCall("audio");
  startBtn?.after(retryAudio);
  var floating = false, floatBtn = null;
  var pollInFlight = false, pendingIce = [];
  var uk = document.documentElement.lang === "uk";
  var T = uk ? {
    error: "Помилка дзвінка", connected: "На зв'язку",
    failed: "Не вдалося з'єднатися.", ended: "Дзвінок завершено.",
    calling: "Дзвонимо… чекаємо відповіді.",
    declined: "Абонент відхилив дзвінок.", connecting: "З'єднуємо…",
    noAccess: "Немає доступу до мікрофона/камери. Перевірте дозволи браузера.",
    incoming: "Вхідний дзвінок (", acceptQ: "). Прийняти?",
    accept: "Прийняти", decline: "Відхилити",
    declinedDone: "Дзвінок відхилено.",
    reconnecting: "Зв'язок перервався, відновлюємо…",
    pip: "Згорнути відео",
    pipFallback: "Відео згорнуто у плаваюче вікно: перетягуйте його по екрану — воно лишається поверх чату.",
    pipRestored: "Відео повернуто на сторінку.",
    qGood: "добра", qOk: "середня",
    qPoor: "слабка", qMs: " мс", qLoss: "втрати пакетів "
  } : {
    error: "Call error", connected: "Connected",
    failed: "Could not connect.", ended: "Call ended.",
    calling: "Calling… waiting for an answer.",
    declined: "The person declined the call.", connecting: "Connecting…",
    noAccess: "No access to the microphone/camera. Check browser permissions.",
    incoming: "Incoming call (", acceptQ: "). Accept?",
    accept: "Accept", decline: "Decline",
    declinedDone: "Call declined.",
    reconnecting: "Connection interrupted, reconnecting…",
    pip: "Minimize video",
    pipFallback: "Video minimized to a floating window: drag it around the screen — it stays on top of the chat.",
    pipRestored: "Video restored on the page.",
    qGood: "good", qOk: "fair",
    qPoor: "poor", qMs: " ms", qLoss: "packet loss "
  };

  // Keep elapsed time outside the live status region.
  var clock, ticker=null, since=null, elapsed=0;
  function updateClock(connected, reset=false) {
    if (!statusEl) return;
    const now=performance.now();
    if (since!==null) elapsed+=now-since;
    since=connected?now:null;
    if (ticker!==null) clearInterval(ticker);
    ticker=null;
    if (reset) elapsed=0;
    if (!connected) {
      if(clock) clock.hidden=true;
      return;
    }
    if(!clock) {
      clock=document.createElement("span");
      clock.className="call-elapsed";
      clock.setAttribute("role","timer");
      statusEl.after(clock);
    }
    clock.hidden=false;
    function render() {
      if(since===null)return;
      const seconds=Math.floor((elapsed+performance.now()-since)/1000);
      const pair=n=>String(n).padStart(2,"0");
      clock.textContent=(seconds>=3600?Math.floor(seconds/3600)+":":"")+
        pair(Math.floor(seconds/60)%60)+":"+pair(seconds%60);
    }
    render();
    ticker=setInterval(render,1000);
  }
  function say(text) { if (statusEl && statusEl.textContent !== text) statusEl.textContent = text; }
  var labels = uk ? {audio:"Голос", video:"Відео", avatar:"Аватар"}
                  : {audio:"Voice", video:"Video", avatar:"Avatar"};
  if (hangup) {
    hangup.textContent = uk ? "Завершити" : "Hang up";
    hangup.setAttribute("aria-label", uk ? "Завершити дзвінок" : "Hang up");
    var phone = document.querySelector("main h1 svg");
    if (phone) hangup.prepend(phone.cloneNode(true));
  }
  function api(path, body, requestSignal) {
    return fetch(path, {
      method: "POST", signal: requestSignal,
      headers: { "Content-Type": "application/json",
                 "Accept": "application/json", "X-CSRF-Token": csrf },
      body: JSON.stringify(body || {})
    }).then(function (r) {
      return r.json().catch(function () { return {}; })
        .then(function (data) {
          if (!r.ok) {
            var error = new Error(data.error || T.error);
            error.status = r.status;
            throw error;
          }
          return data;
        });
    });
  }
  function signal(kind, payload) {
    var path = "/calls/" + callId + "/signal";
    var body = {kind: kind, payload: payload};
    if (kind === "ice" || !window.orysaCallDescriptions) return api(path, body).catch(function () {});
    window.orysaCallDescriptions.start(pc, api, path, body);
  }
  // Gate only new outgoing calls. Incoming invitations have their own
  // freshness check, and an established peer may still carry audio.
  var reachable = navigator.onLine;
  var offlineNote = document.createElement("div");
  offlineNote.setAttribute("role", "status");
  offlineNote.className = "muted call-offline";
  offlineNote.textContent = uk ? "Немає мережі. Дзвінки недоступні." : "Offline. Calls unavailable.";
  offlineNote.hidden = true;
  card.querySelector(".call-actions").after(offlineNote);
  function updateChoices() {
    offlineNote.hidden = reachable || busy || ringing;
    if (busy || ringing) retryAudio.hidden = true;
    retryAudio.disabled = !reachable;
    // Кнопка старту — лише запасний шлях (браузер не дав медіа без
    // дотику, або дзвінок уже завершився): у звичайному флоу виклик
    // стартує сам, і кнопка лишається схованою.
    if (startBtn) {
      startBtn.hidden = busy || ringing;
      startBtn.disabled = !reachable;
    }
  }
  // A late create response may arrive after a newer call has ended.
  // Keep distinct IDs in this page only, never in persistent storage.
  var pendingEnds = new Map();
  function notifyEnd(id, retried = false) {
    if (!reachable) {
      pendingEnds.set(id, retried);
      return;
    }
    var request = new AbortController();
    var deadline = setTimeout(function () { request.abort(); }, 5000);
    api("/calls/" + id + "/end", {}, request.signal).catch(function (error) {
      // The first POST after a handoff can fail even while online. Ending
      // the same call is idempotent. Never retry creation or acceptance.
      if (retried || (error.status && error.status < 500)) return;
      setTimeout(function () { notifyEnd(id, true); }, 1000);
    }).finally(function () { clearTimeout(deadline); });
  }
  function cancelOfflineCapture() {
    endCall(true);
    say(uk ? "Виклик скасовано через втрату мережі." : "Call cancelled after losing connection.");
  }
  function syncNetwork(event) {
    var next = event.type === "orysa:reachable" || navigator.onLine;
    if (next === reachable) return;
    reachable = next;
    // Reconnecting before the accept response must not revive capture.
    if (!reachable && accepting) acceptInterrupted = true;
    // Invalidate pending creation too. A late ID can still be used to
    // close that invitation, but must never start capture after reconnect.
    if (!reachable && busy && !ringing && !stream) {
      cancelOfflineCapture();
      return;
    }
    if (reachable) {
      pendingEnds.forEach(function (retried, id) { notifyEnd(id, retried); });
      pendingEnds.clear();
      // Сторінка відкрилася без мережі: автостарт не спалюємо, а
      // запускаємо виклик, щойно зв'язок повернувся.
      if (autoStartPending && !busy && !ringing) {
        autoStartPending = false;
        startCall(entryMode);
      }
    }
    updateChoices();
  }
  function setBusy(value) {
    busy = value;
    card.toggleAttribute("data-busy", value);
    updateChoices();
  }
  function flushIce() {
    if (!pc || !pc.remoteDescription) return;
    var queued = pendingIce;
    pendingIce = [];
    queued.forEach(function (candidate) {
      pc.addIceCandidate(candidate).catch(function () {});
    });
  }
  // Шумоподавлення, прибирання луни й автопідсилення: без них голос у
  // гучномовці свистить луною, а тихий мікрофон ледве чути. Це ideal-
  // побажання, не exact: браузер без підтримки просто їх ігнорує.
  var AUDIO = { echoCancellation: true, noiseSuppression: true,
                autoGainControl: true };
  // Where available, tell the OS this is two-way call audio. Don't disturb
  // other audio before a call, after a permission denial or after hangup.
  let releaseAudioSession, interrupted = false;
  function useCallAudio() {
    try {
      const session = navigator.audioSession;
      if (!session || releaseAudioSession) return;
      const previous = session.type;
      const changed = () => {
        if (session.state === "interrupted") {
          interrupted = true;
          rememberMic();
        } else if (interrupted) {
          interrupted = false;
          restoreMic();
        }
      };
      session.type = "play-and-record";
      releaseAudioSession = () => {
        interrupted = false;
        try {
          session.removeEventListener?.("statechange", changed);
          if (session.type === "play-and-record") session.type = previous;
        } catch { /* The browser may revoke the audio session. */ }
      };
      session.addEventListener?.("statechange", changed);
    } catch { /* Standard WebRTC remains available without Audio Session. */ }
  }
  window.addEventListener("orysa:native-interruption",e=>{
    if(!serviceActive)return;
    interrupted=e.detail===true;
    if(interrupted)rememberMic?.();
    else {
      restoreMic?.();
      window.dispatchEvent(new Event("orysa:native-resume"));
    }
  });
  function media(mine) {
    useCallAudio();
    var constraints = mode === "video"
      ? { audio: AUDIO, video: { facingMode: "user" } }
      : { audio: AUDIO, video: false }; // голос і аватар-режим без камери
    return navigator.mediaDevices.getUserMedia(constraints)
      .catch(function (err) {
        // Рідкісний браузер може відхилити самі constraints: чесний
        // повтор зі звичайним аудіо замість мертвого дзвінка. Відмову
        // в доступі (NotAllowedError) не повторюємо — це вибір людини.
        if (mine === generation && err && err.name === "OverconstrainedError") {
          constraints.audio = true;
          return navigator.mediaDevices.getUserMedia(constraints);
        }
        throw err;
      });
  }
  // --- Згортання відео. Спершу нативний PiP: лише він тримає відео
  // поверх інших застосунків, коли людина виходить із вкладки Orysa.
  // Де PiP немає (напр. Firefox) — плаваюче віконце всередині
  // застосунку: перетягується по екрану й лишається поверх відкритого
  // чату під час дзвінка, як на концепті власника. Плаваюче вікно живе
  // на сторінці дзвінка: повний перехід на іншу сторінку застосунку
  // дзвінок завершує (це багаторінкова архітектура, не SPA).
  var stageEl = card.querySelector(".call-stage");
  function restoreStage() {
    if (!stageEl) return;
    stageEl.style.left = stageEl.style.top = "";
    stageEl.style.right = stageEl.style.bottom = "";
    if (stageEl.parentNode !== card && statusEl) {
      // Серверне місце сцени в картці — перед статусом дзвінка.
      card.insertBefore(stageEl, statusEl);
    }
  }
  function watchThreadPanel(panel) {
    if (!panel || panel.dataset.floatWatched) return;
    panel.dataset.floatWatched = "1";
    panel.addEventListener("close", function () {
      // Чат закрили, а дзвінок згорнутий: вікно повертається на екран
      // дзвінка й лишається плаваючим, а не зникає разом із діалогом.
      if (floating && stageEl && stageEl.parentNode === panel) restoreStage();
    });
  }
  function setFloating(on) {
    if (!stageEl) return;
    var panel = document.querySelector("dialog.call-thread");
    if (on) {
      floating = true;
      card.setAttribute("data-floating", "");
      if (floatBtn) floatBtn.hidden = false;
      if (panel) {
        watchThreadPanel(panel);
        if (panel.open) { panel.appendChild(stageEl); say(T.pipFallback); return; }
      }
      say(T.pipFallback);
      // Як на концепті: під згорнутим відео одразу відкривається чат.
      var openBtn = card.querySelector(".call-chat-open");
      if (openBtn && busy && clock && !clock.hidden) openBtn.click();
    } else {
      floating = false;
      card.removeAttribute("data-floating");
      if (floatBtn) floatBtn.hidden = true;
      if (panel?.open) panel.close();
      restoreStage();
      if (statusEl?.textContent === T.pipFallback) say(pc?.connectionState === "connected" ? T.connected : T.pipRestored);
    }
  }
  function toggleMinimize() {
    var remote = document.getElementById("call-remote");
    if (!remote) return;
    if (floating) { setFloating(false); return; }
    if (document.pictureInPictureElement) {
      document.exitPictureInPicture().catch(function () {});
      return;
    }
    if (remote.requestPictureInPicture &&
        document.pictureInPictureEnabled && !remote.disablePictureInPicture) {
      const attempt = generation;
      remote.requestPictureInPicture().catch(function () {
        if (attempt === generation && busy) setFloating(true);
      });
    } else if (remote.webkitSetPresentationMode &&
               remote.webkitSupportsPresentationMode &&
               remote.webkitSupportsPresentationMode("picture-in-picture")) {
      // Safari/iOS: свій шлях до PiP замість стандартного API.
      remote.webkitSetPresentationMode(
        remote.webkitPresentationMode === "picture-in-picture"
          ? "inline" : "picture-in-picture");
    } else {
      setFloating(true);
    }
  }
  // Перетягування плаваючого вікна по екрану (лише у floating-режимі).
  if (stageEl) {
    var floatDrag = null;
    stageEl.addEventListener("pointerdown", function (e) {
      if (!floating || (e.target.closest && e.target.closest("#call-expand"))) return;
      var r = stageEl.getBoundingClientRect();
      floatDrag = { id: e.pointerId, dx: e.clientX - r.left, dy: e.clientY - r.top };
      if (stageEl.setPointerCapture) {
        try { stageEl.setPointerCapture(e.pointerId); } catch (err) {}
      }
    });
    stageEl.addEventListener("pointermove", function (e) {
      if (!floatDrag || e.pointerId !== floatDrag.id) return;
      var w = stageEl.offsetWidth, h = stageEl.offsetHeight;
      var x = Math.max(0, Math.min(window.innerWidth - w, e.clientX - floatDrag.dx));
      var y = Math.max(0, Math.min(window.innerHeight - h, e.clientY - floatDrag.dy));
      stageEl.style.left = x + "px";
      stageEl.style.top = y + "px";
      stageEl.style.right = "auto";
      stageEl.style.bottom = "auto";
    });
    ["pointerup", "pointercancel"].forEach(function (type) {
      stageEl.addEventListener(type, function () { floatDrag = null; });
    });
    // Чат відкрили, коли вікно вже плаває на екрані дзвінка: сцена
    // переїжджає в діалог, щоб лишитися поверх нього.
    card.addEventListener("click", function (e) {
      if (!floating || !e.target.closest || !e.target.closest(".call-chat-open")) return;
      setTimeout(function () {
        var panel = document.querySelector("dialog.call-thread");
        if (floating && panel && panel.open && stageEl.parentNode !== panel) {
          watchThreadPanel(panel);
          panel.appendChild(stageEl);
        }
      }, 0);
    });
  }
  function pollQuality() {
    window.orysaCallStats?.update(qualityEl, pc, T, mode === "video");
  }
  function startQuality() {
    if (qualityTimer) return;
    pollQuality();
    qualityTimer = setTimeout(function tick() { pollQuality(); qualityTimer = setTimeout(tick, 3000); }, 3000);
  }
  function stopQuality() {
    if (qualityTimer) clearTimeout(qualityTimer);
    qualityTimer = null;
    window.orysaCallStats?.reset(qualityEl);
  }
  var lipCtx = null, lipTimer = null;
  function lipSync(mediaStream) {
    // Lip-sync аватара за амплітудою голосу співрозмовника:
    // аудіо нікуди не записується й не надсилається.
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC || lipCtx) return;
      lipCtx = new AC();
      var src = lipCtx.createMediaStreamSource(mediaStream);
      var analyser = lipCtx.createAnalyser();
      analyser.fftSize = 512;
      src.connect(analyser);
      var data = new Uint8Array(analyser.frequencyBinCount);
      lipTimer = setInterval(function () {
        analyser.getByteTimeDomainData(data);
        var sum = 0;
        for (var i = 0; i < data.length; i++) {
          var v = (data[i] - 128) / 128; sum += v * v;
        }
        var level = Math.min(1, Math.sqrt(sum / data.length) * 4);
        window.dispatchEvent(new CustomEvent("orysa:speaking",
          { detail: level }));
      }, 80);
    } catch (e) { /* без lip-sync дзвінок працює як раніше */ }
  }
  // Shared static SVG paths keep the same controls on phones without symbol fonts.
  function controlIcon(path) {
    return '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" ' +
      'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="' + path + '"/></svg>';
  }
  const expandIcon = controlIcon("M14 4h6v6M20 4l-7 7M10 20H4v-6m0 6 7-7");
  // Only inspect available cameras after this call has a video track.
  // Keep the original camera available until the sender encodes the new feed.
  const flip = document.createElement("button");
  flip.id = "call-flip";
  flip.className = "btn btn-secondary";
  flip.type = "button";
  flip.hidden = true;
  flip.setAttribute("aria-label", uk ? "Перемкнути камеру" : "Switch camera");
  flip.innerHTML = controlIcon("M4 9a8.5 8.5 0 0 1 14-3l2 2m0-5v5h-5M20 15a8.5 8.5 0 0 1-14 3l-2-2m0 5v-5h5M9.5 12a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0");
  flip.append(uk ? "Змінити" : "Flip");
  hangup.before(flip);
  const deviceNotice = document.createElement("span");
  deviceNotice.id = "call-device-note";
  deviceNotice.className = "call-notice";
  deviceNotice.setAttribute("role", "status");
  statusEl?.before(deviceNotice);
  let noticeTimer;
  function notice(message) {
    clearTimeout(noticeTimer);
    deviceNotice.textContent = message;
    if (message) noticeTimer = setTimeout(() => notice(""), 3200);
  }
  // A muted sender can still transmit black frames or silence. Use explicit
  // peer state, never silence detection. Calls with older clients need no channel.
  function shareDevices(connection) {
    const label = "orysa-devices-v1";
    let channel, sent = "", removed = false, hasVideo = false, camera;
    const indicators = document.createElement("div");
    indicators.className = "call-peer-states";
    indicators.setAttribute("role","status");
    indicators.setAttribute("aria-atomic","true");
    deviceNotice.before(indicators);
    const icon = kind => card.querySelector('[data-call-icon="' + kind + '"] svg')?.cloneNode(true);
    function tag(kind, text) {
      const item = document.createElement("span");
      const glyph = icon(kind);
      if (glyph) item.append(glyph);
      item.append(text);
      indicators.append(item);
    }
    function video() {
      // Keep the remote element playing audio while a portrait covers
      // the paused video. Do not detach or renegotiate the media stream.
      const paused = !!(hasVideo && camera && camera !== "on");
      card.toggleAttribute("data-remote-video", hasVideo);
      card.toggleAttribute("data-peer-camera-off", paused);
      if (!hasVideo || paused) {
        if (floating) setFloating(false);
        if (document.pictureInPictureElement === document.getElementById("call-remote")) {
          document.exitPictureInPicture?.().catch(() => {});
        }
      }
      if (pipBtn) pipBtn.hidden = !hasVideo || paused;
    }
    function render(audio, nextCamera) {
      camera = nextCamera;
      indicators.replaceChildren();
      if (audio === "paused") tag("audio",uk ? "Мікрофон вимкнено" : "Mic muted");
      if (audio === "lost") tag("audio",uk ? "Немає мікрофона" : "Mic unavailable");
      if (camera === "lost") tag("video",uk ? "Немає камери" : "Camera unavailable");
      if (camera === "paused" || (camera === "off" && mode === "video")) {
        tag("video",uk ? "Без камери" : "Camera off");
      }
      if (indicators.childElementCount) {
        const person = document.createElement("strong");
        person.textContent = card.querySelector(".call-name")?.textContent.trim() || target;
        indicators.prepend(person);
      }
      video();
    }
    function send() {
      if (removed || !channel || channel.readyState !== "open") return;
      const message = (card.dataset.audioState || "lost") + "/" + (card.dataset.videoState || "off");
      if (message === sent) return;
      try { channel.send(message); sent = message; } catch { /* Optional channel. */ }
    }
    function bind(dc) {
      if (removed || channel || dc.label !== label) return;
      channel = dc;
      dc.onopen = send;
      dc.onmessage = ({data}) => {
        if (removed || typeof data !== "string" || data.length > 13 ||
            !/^(on|paused|lost)\/(on|paused|lost|off)$/.test(data)) return;
        render(...data.split("/"));
      };
      dc.onclose = () => { if (!removed) render(); };
      send();
    }
    const receive = event => bind(event.channel);
    try {
      if (caller) bind(connection.createDataChannel(label));
      else connection.addEventListener("datachannel",receive);
    } catch { /* Keep audio and video usable without a data channel. */ }
    return {
      send,
      track(track) {
        hasVideo = true;
        video();
        track.addEventListener("ended", () => {
          if (!removed && connection.getReceivers().every(r => r.track?.kind !== "video" ||
                r.track.readyState === "ended")) {
            hasVideo = false;
            video();
          }
        }, {once:true});
      },
      close() {
        removed = true;
        indicators.remove();
        connection.removeEventListener?.("datachannel",receive);
        if (channel) {
          channel.onopen = channel.onmessage = channel.onclose = null;
          channel.close();
        }
      }
    };
  }

  let rememberMic, restoreMic, checkMic;
  // Keep pause state per device, including across a physical disconnection.
  function deviceControl(kind, names) {
    var video = kind === "video";
    var button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-secondary call-device";
    button.id = "call-" + kind;
    button.hidden = true;
    // Іконка — декоративна: її відсутність не має права вбивати модуль
    // дзвінків (сигналізація й вхідні важливіші за картинку кнопки).
    var iconEl = card.querySelector('[data-call-icon="' + kind + '"] svg');
    var label = document.createElement("span");
    if (iconEl) button.append(iconEl.cloneNode(true), label);
    else button.append(label);
    flip.before(button);
    var sender, paused, pending, replacement;
    var attempt = 0, permissionTimer = null;
    function cancelPermission() {
      if (permissionTimer === null) return;
      clearTimeout(permissionTimer);
      permissionTimer = null;
      attempt++;
      pending = false;
      update();
    }
    // Only recover a previously active microphone interrupted by the OS.
    // Never infer permission from local storage or re-enable a muted device.
    let suspendedMic, resumeUntil = 0, recoveryUntil = 0, confirmed = false;
    if (!video) {
      rememberMic = () => {
        confirmed = false;
        if (!pending && !paused && sender?.track?.enabled &&
            sender.track.readyState === "live") {
          suspendedMic = sender.track;
          resumeUntil = recoveryUntil = 0;
        }
      };
      // An OS interruption may deliver 'ended' just after visibilitychange.
      // Only recognize a new loss during the first eight seconds. Once observed,
      // let the server confirm the same call through a slower network handoff.
      restoreMic = () => {
        if (!suspendedMic || document.hidden || interrupted || resumeUntil) return;
        const now = Date.now();
        recoveryUntil = now + reconnectWindowMs;
        resumeUntil = suspendedMic.readyState === "ended" ? recoveryUntil : now + 8000;
      };
      checkMic = async (accepted = false) => {
        const old = suspendedMic;
        if (!old || !resumeUntil || interrupted || document.hidden) return;
        if (Date.now() > resumeUntil) { suspendedMic = null; return; }
        if (old.readyState === "ended") resumeUntil = recoveryUntil;
        if (accepted) confirmed = true;
        if (!confirmed || old !== sender?.track || old.readyState !== "ended" || paused || pending) return;
        suspendedMic = null;
        const current = generation, ticket = attempt;
        try {
          const permission = await navigator.permissions.query({name:"microphone"});
          if (permission.state === "granted" && confirmed && current === generation && ticket === attempt &&
              Date.now() <= resumeUntil && sender?.track === old && !paused && !pending &&
              !document.hidden && !interrupted && pc && pc.connectionState !== "closed") button.click();
        } catch { /* Keep the manual reconnect control on unsupported browsers. */ }
      };
    }
    document.addEventListener("visibilitychange", function () {
      if (!video) document.hidden ? rememberMic() : restoreMic();
      if (document.hidden) cancelPermission();
    });
    var preview = video && document.getElementById("call-local");
    let alternate, switching, failedCamera, scan = 0;
    async function findCamera() {
      const current = ++scan;
      const old = sender?.track;
      alternate = null;
      flip.hidden = true;
      if (!old || old.readyState !== "live" || !navigator.mediaDevices?.enumerateDevices) return;
      try {
        const id = old.getSettings?.().deviceId;
        if (!id) return;
        const all = await navigator.mediaDevices.enumerateDevices();
        if (scan !== current || sender?.track !== old || old.readyState !== "live") return;
        const ids = Array.from(new Set(all.filter(d => d.kind === "videoinput" && d.deviceId)
          .map(d => d.deviceId)));
        if (ids.length < 2 || !ids.includes(id)) return;
        const next = (ids.indexOf(id) + 1) % ids.length;
        alternate = ids[next] === failedCamera && ids.length > 2 ? ids[(next + 1) % ids.length] : ids[next];
        flip.hidden = false;
        flip.disabled = !!switching || !!pending || paused;
      } catch { /* A single camera call still works if enumeration is restricted. */ }
    }
    // A live preview doesn't guarantee that a camera's format can be encoded.
    // Inspect only this sender during a switch. Missing stats are inconclusive.
    async function encodingStalled(op) {
      if (!sender.getStats) return false;
      const deadline = performance.now() + 3000;
      let first;
      try {
        while (switching === op && !paused && !document.hidden && pc?.connectionState === "connected") {
          const report = await Promise.race([sender.getStats(), new Promise(r => setTimeout(r, 500))]);
          const video = report && [...report.values()].find(s =>
            s.type === "outbound-rtp" && (s.kind || s.mediaType) === "video");
          const count = video?.framesEncoded;
          if (!Number.isFinite(count) || video.active === false) return false;
          if (first === undefined || count < first) first = count;
          if (count - first >= 3) return false;
          if (performance.now() >= deadline) return pc?.connectionState === "connected";
          await new Promise(r => setTimeout(r, 250));
        }
      } catch { /* Some browsers expose getStats without sender-level reports. */ }
      return false;
    }
    if (video) {
      navigator.mediaDevices?.addEventListener?.("devicechange", findCamera);
      flip.onclick = async () => {
        if (!alternate || !sender || pending || switching || paused || document.hidden) return;
        const old = sender.track;
        if (old.readyState !== "live") return;
        const op = switching = {id:alternate};
        const valid = () => switching === op;
        flip.disabled = true;
        flip.setAttribute("aria-busy", "true");
        const cancel = () => {
          if (valid() && !op.track) {
            switching = null;
            update();
          }
        };
        const timeout = setTimeout(cancel, 10000);
        const hide = () => {
          if (!document.hidden || !valid()) return;
          paused = true;
          old.enabled = false;
          if (op.track) op.track.enabled = false;
          cancel();
          update();
        };
        document.addEventListener("visibilitychange", hide);
        try {
          const capture = await navigator.mediaDevices.getUserMedia({
            audio:false, video:{deviceId:{exact:op.id}}
          });
          const next = capture.getVideoTracks()[0];
          if (!valid() || document.hidden || paused || !next || next.readyState !== "live") {
            capture.getTracks().forEach(t => t.stop());
            return;
          }
          op.track = next;
          next.enabled = false;
          await sender.replaceTrack(next);
          if (!valid()) { next.stop(); return; }
          old.enabled = false;
          next.enabled = !paused && !document.hidden;
          update();
          const stalled = await encodingStalled(op);
          if (!valid()) return;
          if (stalled || next.readyState !== "live" || (paused && old.readyState === "live")) {
            throw new Error("Interrupted camera switch");
          }
          stream.removeTrack(old);
          stream.addTrack(next);
          old.stop();
          watch(next);
          notice(uk ? "Камеру перемкнено" : "Camera switched");
          findCamera();
        } catch {
          if (!valid()) return;
          const replaced = sender.track === op.track;
          if (replaced) {
            op.track.enabled = false;
            try {
              if (old.readyState === "live") await sender.replaceTrack(old);
            } catch { /* Leave the retry control available if both cameras were lost. */ }
            if (!valid()) return;
          }
          op.track?.stop();
          const restored = sender.track === old && old.readyState === "live";
          if (restored) old.enabled = !paused && !document.hidden;
          else old.stop();
          if (!paused) {
            failedCamera = op.id;
            if (!restored) notice(names.lost);
            else if (replaced) notice(uk ? "Відео не передається. Повернули попередню камеру." :
              "No video sent. Switched back to the previous camera.");
            else notice(uk ? "Не вдалося перемкнути камеру" : "Could not switch cameras");
          }
          findCamera();
        } finally {
          clearTimeout(timeout);
          document.removeEventListener("visibilitychange", hide);
          if (valid()) {
            switching = null;
            update();
          }
        }
      };
    }

    // The phone may suspend the video element independently of the sender.
    // Resume playback only. Never request hardware or change track.enabled here.
    function syncPreview() {
      if (!preview) return;
      var track = sender && sender.track;
      var active = !!track && track.readyState === "live" && track.enabled && !paused && !pending;
      card.toggleAttribute("data-local-video", active);
      if (!active) {
        preview.srcObject = null;
        return;
      }
      if (document.hidden) return;
      // Rebind the replaced camera even when the outgoing stream kept its ID.
      if (preview.srcObject?.getVideoTracks()[0] !== track) {
        preview.muted = true;
        preview.srcObject = new MediaStream([track]);
      }
      if (preview.paused) preview.play().catch(function () {
        // A pause or hangup can cancel play before the first frame arrives.
      });
    }
    if (preview) document.addEventListener("visibilitychange", syncPreview);

    function update() {
      if (!sender) return;
      var lost = sender.track.readyState === "ended";
      button.disabled = pending || !!(lost && switching);
      button.dataset.state = lost ? "lost" : paused ? "paused" : "on";
      label.textContent = pending ? "…" : lost ? (uk ? "Повторити" : "Retry") : names.name;
      button.setAttribute("aria-label", pending ? (uk ? "Підключення" : "Connecting") :
        lost ? names.reconnect : paused ? names.resume : names.pause);
      card.setAttribute("data-" + kind + "-state", button.dataset.state);
      peerDevices?.send();
      button.title = button.getAttribute("aria-label");
      if (video) {
        flip.disabled = !!switching || lost || pending || paused;
        if (!switching) flip.removeAttribute("aria-busy");
        card.toggleAttribute("data-rear-camera", sender.track.getSettings?.().facingMode === "environment");
      }
      syncPreview();
    }
    function watch(track) {
      if (preview) track.addEventListener("unmute", function () {
        if (sender && sender.track === track) syncPreview();
      });
      track.addEventListener("ended", function () {
        if (sender && sender.track === track) {
          update();
          say(names.lost);
          if (!video) checkMic();
        }
      }, {once:true});
    }
    button.addEventListener("click", async function () {
      if (!sender || pending) return;
      suspendedMic = null;
      var old = sender.track;
      if (old.readyState !== "ended") {
        paused = !paused;
        old.enabled = !paused;
        update();
        return;
      }
      var current = generation;
      if (document.hidden) return;
      var mine = ++attempt;
      pending = true;
      permissionTimer = setTimeout(cancelPermission, 12000);
      update();
      var fresh;
      try {
        var capture = await navigator.mediaDevices.getUserMedia({
          audio: video ? false : AUDIO, video: video ? {facingMode:"user"} : false
        });
        // A permission prompt cannot be aborted. Dispose of a late stream
        // without touching the active attempt or its independent mute state.
        if (current !== generation || mine !== attempt || document.hidden) {
          capture.getTracks().forEach(function (t) { t.stop(); });
          return;
        }
        clearTimeout(permissionTimer);
        permissionTimer = null;
        replacement = fresh = capture.getTracks()[0];
        fresh.enabled = false;
        await sender.replaceTrack(fresh);
        if (current !== generation) return;
        stream.removeTrack(old);
        stream.addTrack(fresh);
        watch(fresh);
        if (video) findCamera();
        if (fresh.readyState === "ended") throw new Error();
        fresh.enabled = !paused;
        if (statusEl && statusEl.textContent === names.lost) say(names.restored);
      } catch (err) {
        if (fresh) fresh.stop();
        if (current === generation && mine === attempt) say(names.lost);
      } finally {
        if (current === generation && mine === attempt) {
          clearTimeout(permissionTimer);
          permissionTimer = null;
          replacement = null;
          pending = false;
          update();
        }
      }
    });
    return function bind(next) {
      suspendedMic = null;
      resumeUntil = recoveryUntil = 0;
      confirmed = false;
      clearTimeout(permissionTimer);
      permissionTimer = null;
      attempt++;
      if (replacement) replacement.stop();
      replacement = null;
      if (video) {
        switching?.track?.stop();
        switching = null;
        failedCamera = null;
        flip.removeAttribute("aria-busy");
        card.removeAttribute("data-rear-camera");
      }
      sender = next;
      card.removeAttribute("data-" + kind + "-state");
      if (video) findCamera();
      paused = pending = false;
      button.hidden = !sender;
      if (sender) {
        watch(sender.track);
        update();
      }
    };
  }
  var devices = {
    audio: deviceControl("audio", uk ? {
      name:"Мікрофон", pause:"Вимкнути мікрофон", resume:"Увімкнути мікрофон",
      reconnect:"Підключити мікрофон", lost:"Мікрофон недоступний.", restored:"Мікрофон підключено."
    } : {
      name:"Mic", pause:"Mute microphone", resume:"Unmute microphone",
      reconnect:"Reconnect microphone", lost:"Microphone unavailable.", restored:"Microphone reconnected."
    }),
    video: deviceControl("video", uk ? {
      name:"Камера", pause:"Призупинити відео", resume:"Відновити відео",
      reconnect:"Підключити камеру", lost:"Камера недоступна.", restored:"Камеру підключено."
    } : {
      name:"Camera", pause:"Pause video", resume:"Resume video",
      reconnect:"Reconnect camera", lost:"Camera unavailable.", restored:"Camera reconnected."
    })
  };
  // Control only local playback. The OS still chooses the physical output.
  const playback = document.getElementById("call-remote");
  const speaker = document.createElement("button");
  speaker.type = "button";
  speaker.id = "call-speaker";
  speaker.className = "btn btn-secondary call-device";
  speaker.hidden = true;
  speaker.innerHTML = controlIcon("M3 9h4l5-4v14l-5-4H3zM16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12");
  speaker.append(uk ? "Динамік" : "Speaker");
  document.getElementById("call-video")?.before(speaker);
  function syncSpeaker() {
    const on = !playback.muted;
    speaker.dataset.state = on ? "on" : "paused";
    speaker.setAttribute("aria-pressed", String(on));
    speaker.title = uk ? (on ? "Вимкнути звук співрозмовника" : "Увімкнути звук співрозмовника")
      : (on ? "Mute incoming sound" : "Unmute incoming sound");
  }
  playback?.addEventListener("volumechange", syncSpeaker);
  speaker.onclick = () => {
    playback.muted = !playback.muted;
    syncSpeaker();
    if (!playback.muted && playback.srcObject && playback.paused) {
      // The existing playback prompt handles blocked autoplay.
      playback.play().catch(() => {});
    }
  };
  function startConnectDeadline(mine) {
    // Accepted status continues to arrive throughout an outage. Never let
    // the initial 35 s admission timer cut short an established call's grace.
    if (!wasConnected && !connectTimer && pc.connectionState !== "connected") {
      connectTimer = setTimeout(function () {
        if (mine !== generation || wasConnected || !pc || pc.connectionState === "connected") return;
        endCall(true);
        say(uk ? "Медіаз’єднання не встановлено. Перевірте мережу та спробуйте ще раз." :
          "Media connection failed. Check your network and try again.");
      }, 35000);
    }
  }
  var closeRunway;
  function peer(turn) {
    pc = window.orysaCallPeer ? window.orysaCallPeer(turn) :
      new RTCPeerConnection({iceServers: [{ urls: "stun:stun.l.google.com:19302" }]});
    stream.getTracks().forEach(function (track) { devices[track.kind](pc.addTrack(track, stream)); });
    if (playback) {
      playback.muted = false;
      syncSpeaker();
      speaker.hidden = false;
    }
    // Голосовий/аватар-дзвінок можна перевести на відео однією кнопкою,
    // не кладучи слухавку: кнопка ховається лише у відеорежимі.
    if (upgradeBtn) upgradeBtn.hidden = true;
    peerDevices = shareDevices(pc);
    closeRunway = window.attachRunway?.(pc, caller, card);
    pc.ontrack = function (event) {
      var remote = document.getElementById("call-remote");
      if (remote && event.streams[0]) {
        if (window.orysaCallPlayback) window.orysaCallPlayback.attach(remote, event.streams[0], card);
        else remote.srcObject = event.streams[0];
      }
      if (event.track?.kind === "audio" && event.streams[0] && !event.streams[0].getVideoTracks().length) lipSync(event.streams[0]);
      if (event.track && event.track.kind === "video") {
        // Кнопка мінімізації — лише коли є справжнє відео співрозмовника;
        // у голосі/аватарі мінімізувати нічого.
        peerDevices?.track(event.track);
        if (remote) {
          try { remote.autoPictureInPicture = true; } catch (e) {}
        }
      }
    };
    pc.onicecandidate = function (event) {
      if (event.candidate) signal("ice", event.candidate.toJSON());
    };
    pc.onconnectionstatechange = function () {
      if (upgradeBtn) upgradeBtn.hidden = mode === "video" || pc.connectionState !== "connected";
      if (pc.connectionState === "connected") card.setAttribute("data-connection", "connected");
      else if (wasConnected || ["disconnected", "failed"].includes(pc.connectionState)) {
        card.setAttribute("data-connection", "reconnecting");
      }
      updateClock(pc.connectionState === "connected");
      if (pc.connectionState === "connected") {
        wasConnected = true;
        restartAt = 0;
        clearTimeout(disconnectTimer); disconnectTimer = null;
        clearTimeout(connectTimer); connectTimer = null;
        say(T.connected);
        peerDevices?.send();
        startQuality();
      } else if (!wasConnected && pc.remoteDescription &&
                 (pc.connectionState === "failed" || pc.connectionState === "disconnected")) {
        // Both peers must stay available for the caller's single ICE restart.
        // An incoming offer can arrive before the first accepted-status poll.
        startConnectDeadline(generation);
        say(T.reconnecting);
      } else if (pc.connectionState === "disconnected" ||
                 (wasConnected && pc.connectionState === "failed")) {
        if (disconnectTimer) return;
        stopQuality();
        say(T.reconnecting);
        var mine = generation;
        // Allow a short handoff to heal on its own before renegotiation.
        restartRetried = false;
        if (wasConnected) restartAt = Date.now() + (caller ? 1500 : 5000);
        // A backgrounded phone may suspend both JS and the network.
        // Give both peers time to recover, bounded even if one disappears.
        disconnectTimer = setTimeout(function () {
          if (mine !== generation || !pc || pc.connectionState === "connected") return;
          endCall(true);
          say(T.failed);
        }, wasConnected ? reconnectWindowMs : 6000);
      } else if (pc.connectionState === "failed" ||
                 pc.connectionState === "closed") {
        endCall(true);
        say(T.failed);
      }
    };
    return pc;
  }
  // A stalled read must not block subsequent signalling or remote hangups.
  function readCall(url, handle, request, timeoutMs = 8000) {
    request = request || new AbortController();
    var timer = setTimeout(function () { request.abort(); }, timeoutMs);
    return fetch(url, {headers: {"Accept": "application/json"}, cache:"no-store", signal:request.signal})
      .then(handle).finally(function () { clearTimeout(timer); });
  }
  // Stagger restart offers. A successful status read confirms
  // signalling is reachable again, even if the browser missed "online".
  async function restartIce(connection, initial) {
    if (!initial && (!restartAt || Date.now() < restartAt)) return;
    if (connection.signalingState !== "stable") return;
    var deadline = initial ? connectTimer : disconnectTimer;
    if (!deadline) return;
    restartAt = 0;
    makingRestart = true;
    try {
      var offer = await connection.createOffer({iceRestart: true});
      if (pc !== connection || !makingRestart || deadline !== (initial ? connectTimer : disconnectTimer) ||
          connection.connectionState === "connected" || connection.signalingState !== "stable") return;
      await connection.setLocalDescription(offer);
      if (pc === connection && makingRestart) signal("offer", connection.localDescription.toJSON());
    } catch (error) {
      // A network change can briefly prevent the browser from creating SDP.
      // Retry through the existing status poll, within the same outage only.
      if (initial && error?.name === "OperationError" && pc === connection &&
          makingRestart && deadline === connectTimer && !wasConnected &&
          connection.connectionState !== "connected" && connection.signalingState === "stable")
        return true;
      if (!initial && error?.name === "OperationError" && !restartRetried &&
          pc === connection && makingRestart && deadline === disconnectTimer &&
          connection.connectionState !== "connected" && connection.signalingState === "stable") {
        restartRetried = true;
        restartAt = Date.now() + 1000;
      }
    } finally {
      if (pc === connection) makingRestart = false;
    }
  }
  var lastRemoteOffer = null, retryAnswer = false;
  async function answerOffer(connection, retry) {
    try {
      var answer = await connection.createAnswer();
      if (connection !== pc) return;
      await connection.setLocalDescription(answer);
      if (connection === pc) signal("answer", connection.localDescription.toJSON());
    } catch (error) {
      if (connection !== pc) return;
      if (!retry && error?.name === "OperationError" && connection.signalingState === "have-remote-offer") {
        retryAnswer = true;
      } else {
        say(T.failed);
      }
    }
  }
  var signalWake = null;
  window.addEventListener("orysa:signal", function () {
    if (!pc || signalWake || document.hidden) return;
    var mine = generation;
    signalWake = setTimeout(function () {
      signalWake = null;
      if (mine !== generation || !pc || document.hidden) return;
      nextSignalCheck = 0;
      pollSignals();
    }, 35);
  });
  function pollSignals() {
    // Повільна мережа не має складати паралельні полінги один на одного.
    if (pollInFlight || !pc) return;
    // The other end may still see "connected" during a one-sided outage.
    if (pc.connectionState === "connected" && pc.signalingState === "stable") {
      if (Date.now() < nextSignalCheck) return;
      nextSignalCheck = Date.now() + 4000;
    }
    pollInFlight = true;
    var mine = generation, connection = pc;
    readCall("/calls/signal", function (r) {
      if (!r.ok) throw new Error(T.error);
      return r.json();
    }).then(async function (data) {
      if (connection !== pc) return;
      // Retry on the next successful poll, unless a newer offer supersedes it.
      var pendingAnswer = retryAnswer && lastRemoteOffer;
      // Apply SDP in order, including candidates received before a new ufrag.
      for (var s of data.signals || []) {
        if (connection !== pc) return;
        if (s.call_id !== callId) continue;
        try {
          if (s.kind === "offer") {
            // On simultaneous offers the original caller wins. On the
            // receiving side setRemoteDescription rolls back a local offer.
            if (caller && (!wasConnected || makingRestart || connection.signalingState !== "stable")) continue;
            // A lost HTTP acknowledgement can redeliver the same offer.
            if (lastRemoteOffer && s.payload.sdp === lastRemoteOffer) continue;
            makingRestart = false;
            restartAt = 0;
            await connection.setRemoteDescription(s.payload);
            if (connection !== pc) return;
            lastRemoteOffer = s.payload.sdp;
            retryAnswer = false;
            flushIce();
            await answerOffer(connection, false);
          } else if (s.kind === "answer" && connection.signalingState === "have-local-offer") {
            await connection.setRemoteDescription(s.payload);
            if (connection === pc) {
              window.orysaCallDescriptions?.stop(pc);
              flushIce();
            }
          } else if (s.kind === "ice") {
            var desc = connection.remoteDescription;
            var fragment = s.payload?.usernameFragment;
            if (!desc || (fragment && !desc.sdp.includes("a=ice-ufrag:" + fragment + "\r\n"))) {
              if (pendingIce.length < 64) pendingIce.push(s.payload);
            } else {
              await connection.addIceCandidate(s.payload);
            }
          }
        } catch {
          if (connection === pc && s.kind === "offer") say(T.failed);
        }
      }
      if (connection === pc && pendingAnswer && pendingAnswer === lastRemoteOffer) {
        retryAnswer = false;
        if (connection.signalingState === "have-remote-offer") await answerOffer(connection, true);
      }
    }).catch(function () {})
      .finally(function () { if (mine === generation) pollInFlight = false; });
  }
  // Only accelerate the first exchange after acceptance. One signal read
  // at a time, including on slow links. Return to idle pacing after 8 s.
  var fastSignalsUntil = 0;
  function startPolling(accelerate) {
    clearTimeout(pollTimer);
    if (accelerate) fastSignalsUntil = performance.now() + 8000;
    function read() {
      if (!pc) return;
      pollSignals();
      var fast = !wasConnected && performance.now() < fastSignalsUntil;
      pollTimer = setTimeout(read, fast ? 350 : 1500);
    }
    read();
  }
  function endCall(notify) {
    window.orysaRingtone?.stop(callId);
    const duration = wasConnected ? clock?.textContent : "";
    updateClock(false,true);
    peerDevices?.close();
    peerDevices = null;
    upgradeRequest?.cancel();
    holdAndroidCall(false);
    card.removeAttribute("data-connection");
    notice("");
    window.orysaCallDescriptions?.stop(pc);
    lastRemoteOffer = null;
    retryAnswer = false;
    clearTimeout(connectTimer); connectTimer = null;
    pollInFlight = false;
    restartAt = nextSignalCheck = 0;
    wasConnected = makingRestart = false;
    generation += 1; // застарілі async-відповіді більше не діють
    clearTimeout(pollTimer);
    fastSignalsUntil = 0;
    if (waitTimer) clearInterval(waitTimer);
    if (stopWatching) { stopWatching(); stopWatching = null; }
    clearTimeout(disconnectTimer); disconnectTimer = null;
    pollTimer = waitTimer = null;
    stopQuality();
    if (pipBtn) pipBtn.hidden = true;
    if (upgradeBtn) upgradeBtn.hidden = true;
    if (document.pictureInPictureElement) {
      document.exitPictureInPicture().catch(function () {});
    }
    if (floating) setFloating(false); // сцена повертається в картку
    pendingIce = [];
    devices.audio(null);
    devices.video(null);
    speaker.hidden = true;
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    if (pc) {
      closeRunway?.();
      closeRunway = null;
      pc.ontrack = pc.onicecandidate = pc.onconnectionstatechange = null;
      pc.close();
    }
    if (lipTimer) clearInterval(lipTimer);
    lipTimer = null;
    if (lipCtx) lipCtx.close().catch(function () {});
    lipCtx = null;
    releaseAudioSession?.();
    releaseAudioSession = null;
    window.dispatchEvent(new CustomEvent("orysa:speaking", {detail: 0}));
    card.removeAttribute("data-local-video");
    card.removeAttribute("data-remote-video");
    card.removeAttribute("data-peer-camera-off");
    window.orysaCallPlayback?.detach(document.getElementById("call-remote"));
    card.querySelectorAll("video").forEach(function (video) { video.srcObject = null; });
    pc = null; stream = null;
    if (hangup) hangup.hidden = true;
    say(duration ? (uk ? "Дзвінок завершено · " : "Call ended · ") + duration : T.ended);
    if (notify && callId) notifyEnd(callId);
    callId = null;
    setBusy(false);
  }
  if (hangup) hangup.addEventListener("click", function () { endCall(true); });
  // Кнопка PiP та індикатор якості створюються тут, щоб розмітка
  // сторінки лишалась незмінною; обидва приховані до відео/з'єднання.
  (function setupCallUi() {
    var actions = card.querySelector(".call-actions");
    if (actions) {
      pipBtn = document.createElement("button");
      pipBtn.type = "button";
      pipBtn.className = "btn btn-secondary call-minimize";
      pipBtn.title = T.pip;
      pipBtn.setAttribute("aria-label", pipBtn.title);
      pipBtn.innerHTML = '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="2" y="4" width="20" height="16" rx="4"/><rect x="11" y="11" width="8" height="6" rx="1.3" fill="currentColor" stroke="none"/><path d="m5 7 3 3m-3 0h3V7"/></svg>';
      pipBtn.hidden = true;
      pipBtn.addEventListener("click", toggleMinimize);
      card.appendChild(pipBtn);
      upgradeBtn = document.createElement("button");
      upgradeBtn.type = "button";
      upgradeBtn.className = "btn btn-secondary call-upgrade";
      upgradeBtn.textContent = labels.video;
      upgradeBtn.setAttribute("aria-label", uk ? "Увімкнути відео" : "Enable video");
      const videoIcon = card.querySelector('[data-call-icon="video"] svg');
      if (videoIcon) upgradeBtn.prepend(videoIcon.cloneNode(true));
      upgradeBtn.hidden = true;
      hangup.before(upgradeBtn);
    }
    if (stageEl) {
      floatBtn = document.createElement("button");
      floatBtn.type = "button";
      floatBtn.id = "call-expand";
      floatBtn.className = "call-expand";
      floatBtn.innerHTML = expandIcon;
      floatBtn.setAttribute("aria-label",
        uk ? "Розгорнути відео" : "Expand video");
      floatBtn.hidden = true;
      floatBtn.addEventListener("click", function () { setFloating(false); });
      stageEl.appendChild(floatBtn);
    }
    if (statusEl && statusEl.parentNode) {
      qualityEl = document.createElement("details");
      qualityEl.className = "muted call-quality";
      qualityEl.hidden = true;
      qualityEl.addEventListener("toggle", function () {
        if (qualityEl.open) qualityEl.scrollIntoView({block: "nearest", behavior: "instant"});
      });
      (actions || statusEl).after(qualityEl);
    }
  })();

  // Перехід голос/аватар → відео під час розмови: додаємо відеотрек до
  // наявного з'єднання й перепогоджуємо offer через той самий сигнальний
  // канал. Дзвінок, статус і лічильник при цьому не скидаються.
  if (upgradeBtn) upgradeBtn.addEventListener("click", async function () {
    if (!pc || !stream || upgradeRequest || mode === "video" || document.hidden ||
        pc.connectionState !== "connected" || pc.signalingState !== "stable") return;
    const connection = pc, previous = mode;
    let sender, track, timeout;
    function active() { return pc === connection && upgradeRequest === request; }
    function onHide() { if (document.hidden && !sender) request.cancel(); }
    const request = upgradeRequest = {cancel() {
      if (upgradeRequest !== request) return;
      clearTimeout(timeout);
      document.removeEventListener("visibilitychange",onHide);
      upgradeRequest = null;
      upgradeBtn.disabled = false;
      upgradeBtn.removeAttribute("aria-busy");
    }};
    upgradeBtn.disabled = true;
    upgradeBtn.setAttribute("aria-busy","true");
    document.addEventListener("visibilitychange",onHide);
    timeout = setTimeout(() => {
      request.cancel();
      notice(uk ? "Камеру не ввімкнено. Спробуйте ще раз." : "Camera was not enabled. Try again.");
    },12000);
    try {
      const capture = await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:"user"}});
      track = capture.getVideoTracks()[0];
      if (!active() || document.hidden || !track || track.readyState !== "live" ||
          connection.connectionState !== "connected" || connection.signalingState !== "stable") {
        capture.getTracks().forEach(t => t.stop());
        if (active()) notice(uk ? "Камеру не ввімкнено" : "Camera was not enabled");
        return;
      }
      clearTimeout(timeout);
      sender = connection.addTrack(track,stream);
      stream.addTrack(track);
      devices.video(sender);
      mode = "video";
      card.setAttribute("data-mode",mode);
      upgradeBtn.hidden = true;
      const offer = await connection.createOffer();
      if (!active()) return;
      await connection.setLocalDescription(offer);
      if (active()) signal("offer",connection.localDescription.toJSON());
    } catch {
      if (!active()) return;
      if (track) track.stop();
      if (sender) {
        try { connection.removeTrack(sender); } catch { /* Already closed. */ }
        stream.removeTrack(track);
        devices.video(null);
        card.removeAttribute("data-local-video");
        document.getElementById("call-local").srcObject = null;
        mode = previous;
        card.setAttribute("data-mode",mode);
        upgradeBtn.hidden = connection.connectionState !== "connected";
        peerDevices?.send();
      }
      notice(uk ? "Камеру не ввімкнено. Голосовий зв’язок збережено." :
                  "Camera unavailable. Your audio call is still active.");
    } finally {
      request.cancel();
    }
  });

  // Track the server call even while a permission prompt or ICE is pending.
  // A remote hangup can arrive before any peer connection exists.
  function watchCall(mine, isCaller) {
    var inFlight = null, offered = false, initialRetryAt = null;
    var negotiating = false, startRetried = false, initialRestartRetried = false;
    function checkStatus() {
      if (inFlight || mine !== generation) return;
      var request = inFlight = new AbortController();
      readCall("/calls/" + callId, function (r) {
          if ([401, 403, 404].includes(r.status)) return {status: "ended"};
          if (!r.ok) throw new Error(T.error);
          return r.json();
        }, request)
        .then(function (data) {
          if (mine !== generation || request !== inFlight) return;
          negotiating = true;
          if (["ended", "missed", "declined"].includes(data.status)) {
            endCall(false);
            if (data.status === "declined") say(T.declined);
            if (isCaller && data.status === "missed") say(uk ? "Немає відповіді." : "No answer.");
            return;
          }
          if(isCaller&&data.status==="ringing")window.orysaRingtone?.start(callId,false);
          if(data.status==="accepted")window.orysaRingtone?.stop(callId);
          if (data.status !== "accepted" || !pc) return;
          holdAndroidCall(true);
          if (wasConnected) checkMic(true);
          startConnectDeadline(mine);
          if (restartAt) return restartIce(pc);
          // Only the caller retries a stalled first connection, and only
          // after the first answer. Keep the original 35 s admission deadline.
          if (isCaller && offered && !wasConnected && pc.remoteDescription &&
              pc.signalingState === "stable" && !disconnectTimer) {
            if (initialRetryAt === null) initialRetryAt = Date.now() + 10000;
            if (initialRetryAt !== Infinity &&
                ((!initialRestartRetried && pc.connectionState === "failed") || Date.now() >= initialRetryAt)) {
              initialRetryAt = Infinity;
              say(T.reconnecting);
              var current = pc;
              return restartIce(current, true).then(function (retryable) {
                // A local SDP failure sent nothing. Allow one more attempt
                // on the same call without extending its admission deadline.
                if (retryable && !initialRestartRetried && mine === generation &&
                    pc === current && !wasConnected && connectTimer) {
                  initialRestartRetried = true;
                  initialRetryAt = Date.now() + 1000;
                }
              });
            }
          }
          if (!isCaller || offered) return;
          offered = true;
          startPolling(true);
          say(T.connecting);
          return pc.createOffer()
            .then(function (offer) { if (mine === generation) return pc.setLocalDescription(offer); })
            .then(function () { if (mine === generation) return signal("offer", pc.localDescription.toJSON()); })
            .catch(function (error) {
              if (mine !== generation) return;
              // Retry only before SDP exists. The next status poll confirms
              // acceptance again without extending the connection deadline.
              if (!startRetried && error?.name === "OperationError" && connectTimer &&
                  pc?.signalingState === "stable" && !pc.localDescription && !pc.remoteDescription) {
                startRetried = true;
                offered = false;
                return;
              }
              endCall(true);
              say(T.failed);
            });
        })
        .catch(function () { /* Retry transient status failures on the next tick. */ })
        .finally(function () {
          if (inFlight === request) { inFlight = null; negotiating = false; }
        });
    }
    // Replace only a stale, read-only status request. Never interrupt an
    // offer or a signal read, which can consume queued peer messages.
    function resume() {
      if (document.hidden || negotiating || mine !== generation) return;
      if (inFlight) inFlight.abort();
      inFlight = null;
      checkStatus();
    }
    function restore() {
      if (document.hidden || mine !== generation) return;
      if (wasConnected && pc) {
        // A frozen document can miss a state event while ICE changes paths.
        // Reconcile the current transport before draining signals or retrying.
        if ((!disconnectTimer && ["disconnected", "failed"].includes(pc.connectionState)) ||
            (disconnectTimer && pc.connectionState === "connected")) pc.onconnectionstatechange();
        restoreMic();
        nextSignalCheck = 0;
        pollSignals();
      }
      if (wasConnected && disconnectTimer && pc?.signalingState === "stable" && !makingRestart)
        restartAt = Date.now() + (isCaller ? 0 : 3500);
      resume();
    }
    window.addEventListener("pageshow", restore);
    window.addEventListener("online", restore);
    document.addEventListener("resume", restore);
    document.addEventListener("visibilitychange", restore);
    window.addEventListener("orysa:native-resume", restore);
    window.addEventListener("orysa:call", checkStatus);
    stopWatching = function () {
      window.removeEventListener("orysa:call", checkStatus);
      window.removeEventListener("online", restore);
      document.removeEventListener("resume", restore);
      document.removeEventListener("visibilitychange", restore);
      window.removeEventListener("orysa:native-resume", restore);
      window.removeEventListener("pageshow", restore);
      if (inFlight) inFlight.abort();
    };
    waitTimer = setInterval(checkStatus, 1500);
    return checkStatus;
  }

  function begin(isCaller, turn) {
    if (!reachable) return cancelOfflineCapture();
    caller = isCaller;
    var mine = generation;
    if (hangup) {
      hangup.hidden = false;
      hangup.focus();
    }
    say(T.connecting);
    var checkReady = watchCall(mine, isCaller);
    return Promise.resolve().then(function () {
      if (mine !== generation) throw new Error(T.ended);
      return media(mine);
    }).then(function (s) {
      if (mine !== generation) { // поклали слухавку, поки вмикалась камера
        s.getTracks().forEach(function (t) { t.stop(); });
        return;
      }
      stream = s;
      peer(turn);
      // Incoming calls reached begin() through a verified /accept response.
      if (!isCaller) holdAndroidCall(true);
      if (hangup) hangup.hidden = false;
      startPolling(!isCaller);
      if (isCaller) say(T.calling);
      checkReady();
    }).catch(function () {
      if (mine !== generation) return;
      // Камера/мікрофон недоступні: не лишаємо співрозмовника чекати.
      var message = stream ? T.failed : T.noAccess;
      const offerVoice = isCaller && !stream && mode === "video";
      endCall(true);
      retryAudio.hidden = !offerVoice;
      say(message);
    });
  }

  // Єдиний шлях старту вихідного дзвінка: автостарт при завантаженні
  // сторінки (режим — із точки входу) і запасна кнопка #call-start.
  function startCall(chosenMode) {
    if (!reachable) return;
    if (busy) return; // подвійний старт не створює два дзвінки/потоки
    setBusy(true);
    generation += 1;
    var mine = generation;
    if (hangup) hangup.hidden = false;
    mode = chosenMode;
    if (["audio", "video", "avatar"].indexOf(mode) < 0) mode = "audio";
    card.setAttribute("data-mode", mode);
    say(uk ? "Створюємо виклик…" : "Starting call…");
      // Release the controls without replaying creation. A late ID still
      // lets us close the invitation during its 60-second ringing window.
      var request = new AbortController();
      var expires = Date.now() + 10000;
      function expireStart() {
        if (mine !== generation) return;
        endCall(false);
        say(uk ? "Час очікування минув. Перевірте зв’язок." :
          "Call request timed out. Check your connection.");
      }
      var deadline = setTimeout(expireStart, 10000);
      var stopWaiting = setTimeout(function () { request.abort(); }, 60000);
      api("/calls", { to: target, mode: mode }, request.signal)
        .finally(function () {
          clearTimeout(deadline);
          clearTimeout(stopWaiting);
        })
        .then(function (data) {
          if (!Number.isSafeInteger(data?.id) || data.id <= 0) throw new Error(T.error);
          // Background tabs may resume a response before overdue timers.
          if (Date.now() >= expires) expireStart();
          if (mine !== generation) { // скасували, поки сервер створював
            return notifyEnd(data.id);
          }
          callId = data.id; return begin(true, data.turn);
        })
        .catch(function (err) {
          if (mine !== generation) return;
          endCall(false);
          say(err.message);
        });
  }
  if (startBtn) startBtn.addEventListener("click", function () {
    startCall(entryMode);
  });

  // Режим задає точка входу: ?mode=video|avatar із чату, інакше голос.
  // Проміжного екрана немає — нижче на цій сторінці виклик стартує сам.
  var callParams = new URLSearchParams(location.search);
  entryMode = callParams.get("mode");
  if (["audio", "video", "avatar"].indexOf(entryMode) < 0) entryMode = "audio";
  mode = entryMode;
  card.setAttribute("data-mode", mode);

  // An incoming link is a reference, not ownership of a call. Another tab
  // or device may answer while this screen is open.
  var incoming = callParams.get("incoming");
  var ringing = false, accepting = false, ringRequest = null, ringTimer = null;
  var uncertainAction = null, acceptInterrupted = false, leftDuringAccept = false;
  function pauseIncoming() {
    clearTimeout(ringTimer);
    ringTimer = null;
    // Invalidate first: abort listeners run synchronously, including on pagehide.
    var previous = ringRequest;
    ringRequest = null;
    if (previous) previous.abort();
  }
  function clearIncoming() {
    window.orysaRingtone?.stop(callId);
    ringing = accepting = false;
    pauseIncoming();
    card.removeAttribute("data-incoming");
    acceptVoice.remove();
    accept.remove();
    decline.remove();
  }
  function finishIncoming(message) {
    clearIncoming();
    callId = null;
    setBusy(false);
    say(message);
  }
  function checkIncoming() {
    if (!ringing || busy) return;
    pauseIncoming();
    // The other device may already have answered while this page was away.
    accept.disabled = acceptVoice.disabled = decline.disabled = true;
    if (document.hidden || !navigator.onLine) {
      window.orysaRingtone?.stop(callId);
      say(uk ? "Очікуємо на зв’язок…" : "Waiting for a connection…");
      // A phone may reconnect without firing online. Only probe while visible.
      if (!document.hidden) ringTimer = setTimeout(readIncoming, 2500);
      return;
    }
    say(uk ? "Перевіряємо дзвінок…" : "Checking call…");
    // A foreground read blocks both buttons. Give a stalled response one
    // early retry, then keep the normal deadline even on a slow network.
    readIncoming(true);
  }
  function readIncoming(foreground = false) {
    if (!ringing || busy || document.hidden || ringRequest) return;
    ringTimer = null;
    var request = ringRequest = new AbortController();
    // A deadline must release the slot even if the body reader ignores abort.
    // Late results and the old finally handler cannot replace a newer probe.
    function finishRead() {
      if (request !== ringRequest) return;
      ringRequest = null;
      if (!ringing || busy || document.hidden) return;
      if (foreground && request.signal.aborted && navigator.onLine) readIncoming();
      else ringTimer = setTimeout(readIncoming, navigator.onLine ? 1500 : 2500);
    }
    function failRead() {
      if (request !== ringRequest) return;
      accept.disabled = acceptVoice.disabled = decline.disabled = true;
      say(uk ? "Перевіряємо дзвінок…" : "Checking call…");
      finishRead();
    }
    request.signal.addEventListener("abort", failRead, {once: true});
    readCall("/calls/" + callId, function (response) {
      if ([401, 403, 404].includes(response.status)) return {status:"ended"};
      if (!response.ok) throw new Error(T.error);
      return response.json();
    }, request, foreground ? 3500 : undefined).then(function (data) {
      if (request !== ringRequest) return;
      mode = data.mode;
      card.setAttribute("data-mode", mode);
      if (data.id !== callId || data.caller !== target ||
          ["audio", "video", "avatar"].indexOf(mode) < 0) {
        finishIncoming(T.ended);
        return;
      }
      if (data.status === "accepted" && uncertainAction === "accept") {
        finishIncoming(uk ? "Не вдалося підтвердити відповідь. Мікрофон не ввімкнено." :
          "Answer could not be confirmed. Your microphone is off.");
        return;
      }
      if (data.status !== "ringing") {
        finishIncoming(data.status === "accepted" ?
          (uk ? "На дзвінок уже відповіли." : "Call already answered.") : T.ended);
        return;
      }
      syncNetwork({type: "orysa:reachable"});
      uncertainAction = null;
      accept.disabled = acceptVoice.disabled = decline.disabled = false;
      acceptVoice.hidden = mode !== "video";
      say(T.incoming + labels[mode] + T.acceptQ);
      window.orysaRingtone?.start(callId);
    }).catch(failRead).finally(finishRead);
  }
  function resumeIncoming() {
    // A successful app poll is stronger evidence than a stale navigator.onLine.
    // Keep any read already in progress and don't wake a suspended call.
    if (!ringing || busy || document.hidden || ringRequest || !accept.disabled || ringTimer === null) return;
    clearTimeout(ringTimer);
    readIncoming();
  }
  function answerIncoming(action, voiceOnly = false) {
    if (!ringing || busy || accept.disabled) return;
    pauseIncoming();
    window.orysaRingtone?.stop(callId);
    accepting = action === "accept";
    acceptInterrupted = leftDuringAccept = false;
    setBusy(true);
    accept.disabled = acceptVoice.disabled = decline.disabled = true;
    var mine = ++generation;
    // The server may have applied the action before the response was lost.
    // Never replay it or start media without an acceptance confirmation.
    var actionRequest = new AbortController();
    var deadline = setTimeout(function () { actionRequest.abort(); }, 8000);
    say(uk ? "Перевіряємо дзвінок…" : "Checking call…");
    api("/calls/" + callId + "/" + action, {}, actionRequest.signal)
      .finally(function () { clearTimeout(deadline); })
      .then(function (data) {
        if (mine !== generation) return;
        if (action === "decline") return finishIncoming(T.declinedDone);
        if (!data.ok || data.id !== callId || data.status !== "accepted") throw new Error(T.error);
        clearIncoming();
        // Only the confirmed acceptance belongs to this tab. An ambiguous
        // result still follows the read-only status check below.
        if (leftDuringAccept) return endCall(true);
        if (acceptInterrupted) return cancelOfflineCapture();
        if (voiceOnly) {
          mode = "audio";
          card.setAttribute("data-mode",mode);
        }
        return begin(false, data.turn);
      })
      .catch(function () {
        if (mine !== generation || !ringing) return;
        uncertainAction = action;
        accepting = false;
        say(uk ? "Перевіряємо дзвінок…" : "Checking call…");
        setBusy(false);
        readIncoming();
      });
  }
  if (incoming && /^[1-9]\d*$/.test(incoming) && Number.isSafeInteger(Number(incoming))) {
    ringing = true;
    callId = Number(incoming);
    card.setAttribute("data-incoming", "");
    say(uk ? "Перевіряємо дзвінок…" : "Checking call…");
    var accept = document.createElement("button");
    accept.className = "btn btn-primary";
    accept.dataset.answer = "accept";
    accept.textContent = T.accept;
    var acceptVoice = document.createElement("button");
    acceptVoice.type = "button";
    acceptVoice.className = "btn btn-secondary call-voice-answer";
    acceptVoice.hidden = true;
    acceptVoice.innerHTML = controlIcon("M3 3l18 18M9 5h5a2 2 0 0 1 2 2v5l5-4v8l-2-1.6M14 19H5a2 2 0 0 1-2-2V7");
    acceptVoice.append(uk ? "Відповісти без камери" : "Answer without camera");
    acceptVoice.onclick = () => answerIncoming("accept",true);
    var decline = document.createElement("button");
    decline.className = "btn btn-secondary";
    decline.dataset.answer = "decline";
    decline.textContent = T.decline;
    accept.disabled = acceptVoice.disabled = decline.disabled = true;
    accept.onclick = function () { answerIncoming("accept"); };
    decline.onclick = function () { answerIncoming("decline"); };
    if (phone) {
      accept.prepend(phone.cloneNode(true));
      decline.prepend(phone.cloneNode(true));
    }
    card.querySelector(".call-actions").append(accept, decline, acceptVoice);
    window.addEventListener("orysa:reachable", resumeIncoming);
    window.addEventListener("online", checkIncoming);
    window.addEventListener("offline", checkIncoming);
    document.addEventListener("visibilitychange", checkIncoming);
    window.addEventListener("pageshow", function (e) { if (e.persisted) checkIncoming(); });
    checkIncoming();
  }
  ["online", "offline", "pageshow", "orysa:reachable"].forEach(function (type) {
    window.addEventListener(type, syncNetwork);
  });
  updateChoices();
  // Закриття вкладки під час дзвінка: сервер дізнається одразу,
  // а не після таймауту пропущеного.
  window.addEventListener("pagehide", function (event) {
    if (event?.persisted && busy && !ringing) return;
    // Until /accept succeeds this tab cannot end a call another device owns.
    if (ringing) {
      if (accepting) leftDuringAccept = true;
      pauseIncoming();
      accept.disabled = acceptVoice.disabled = decline.disabled = true;
      return;
    }
    if (callId && navigator.sendBeacon) {
      var body = new Blob([JSON.stringify({ csrf_token: csrf })],
                          { type: "application/json" });
      navigator.sendBeacon("/calls/" + callId + "/end", body);
    }
    if (busy) {
      endCall(false);
    }
  });
  // Keep the peer connection and media elements mounted while chatting.
  function setupConversation() {
    const stage = card.querySelector(".call-stage");
    const mic = card.querySelector("#call-audio");
    if (!stage || !mic || !hangup || !window.HTMLDialogElement) return;
    const path = "/messages/" + encodeURIComponent(target);
    const preview = stage.querySelector("#call-local");
    if (preview && window.ResizeObserver) {
      const points = new Map();
      const clamp = (n,max)=>Math.max(0,Math.min(n,max));
      function place(x,y) {
        const surface = preview.offsetParent || stage;
        preview.style.left=clamp(x,surface.clientWidth-preview.offsetWidth)+"px";
        preview.style.top=clamp(y,surface.clientHeight-preview.offsetHeight)+"px";
      }
      function distance() {
        const [a,b]=points.values();
        return Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY);
      }
      preview.onpointerdown=e=>{
        if (points.size>=2) return;
        preview.setPointerCapture(e.pointerId);
        points.set(e.pointerId,e);
      };
      preview.onlostpointercapture=e=>points.delete(e.pointerId);
      preview.onpointermove=e=>{
        const old=points.get(e.pointerId);
        if (!old) return;
        const previous=points.size===2 && distance();
        points.set(e.pointerId,e);
        if (previous) {
          const width=Math.min(stage.clientWidth*.6,Math.max(68,preview.offsetWidth*distance()/previous));
          preview.style.width=width+"px";
          place(preview.offsetLeft,preview.offsetTop);
        } else {
          place(preview.offsetLeft+e.clientX-old.clientX,preview.offsetTop+e.clientY-old.clientY);
        }
      };
      new ResizeObserver(()=>{
        if (preview.offsetWidth && preview.style.left) place(preview.offsetLeft,preview.offsetTop);
      }).observe(stage);
    }
    function add(parent, tag, name, text) {
      const el = document.createElement(tag);
      el.className = name;
      if (text) el.textContent = text;
      parent.append(el);
      return el;
    }
    const open = add(card, "button", "call-chat-open");
    open.innerHTML = controlIcon("M5 9l7 7 7-7");
    open.append(uk ? "Чат" : "Chat");
    card.prepend(open);
    const panel = add(document.body, "dialog", "call-thread");
    panel.setAttribute("aria-label", uk ? "Чат під час дзвінка" : "In-call chat");
    add(panel,"strong","",document.querySelector("main h1")?.textContent.trim() || target);
    const bar = add(panel,"div","call-strip");
    const wave = add(bar,"span","call-wave");
    for (let i=0;i<5;i++) add(wave,"i","");
    const time = add(bar,"span","", "00:00");
    const back = add(bar,"button","mini-expand");
    back.innerHTML = expandIcon;
    back.setAttribute("aria-label",uk ? "Розгорнути дзвінок" : "Expand call");
    const mute = add(bar,"button","mini-mic");
    const video = card.querySelector("#call-video");
    const camera = add(bar,"button","mini-video");
    camera.hidden = true;
    const stop = add(bar,"button","mini-end");
    stop.setAttribute("aria-label",hangup.textContent);
    stop.append(hangup.querySelector("svg")?.cloneNode(true) || hangup.textContent);
    const list = add(panel,"div","call-lines");
    list.setAttribute("role","log");
    const note = add(panel,"span","");
    note.setAttribute("role","status");
    const form = add(panel,"form","call-write");
    const input = add(form,"input","");
    input.placeholder = uk ? "Повідомлення…" : "Message…";
    input.setAttribute("aria-label",input.placeholder);
    input.maxLength = 1000;
    const send = add(form,"button","");
    send.innerHTML = controlIcon("M12 20V4m-7 7 7-7 7 7");
    send.setAttribute("aria-label",uk ? "Надіслати" : "Send");
    let cursor = null, cleared = 0, timer, request, sending = false, retry;
    let protectedChat = false, expiry, locked = false;
    function restrict() {
      locked = true;
      clearInterval(timer);
      clearTimeout(expiry);
      request?.abort();
      request = retry = cursor = null;
      list.replaceChildren();
      input.value = "";
      input.disabled = send.disabled = true;
      delete note.dataset.retry;
      note.textContent = uk ? "Чат замкнено. Відкрий його в «Прихованих»." :
        "Chat locked. Unlock it in Hidden chats.";
    }
    document.addEventListener("visibilitychange", () => {
      if (document.hidden && protectedChat) restrict();
    });
    // An edited message is a new intent, even if identical to an older send.
    input.addEventListener("input", () => {
      retry = null;
      if (!note.dataset.retry) note.textContent = "";
    });
    function line(body, mine) {
      add(list,"p",mine ? "own" : "",body || (uk ? "Вкладення" : "Attachment")).dir="auto";
      if (list.childElementCount>100) list.firstElementChild.remove();
    }
    async function refresh() {
      if (!panel.open || request || document.hidden) return;
      const controller = request = new AbortController();
      const options = {signal:controller.signal,cache:"no-store",headers:{"X-Requested-With":"fetch"}};
      const timeout = setTimeout(()=>controller.abort(),10000);
      try {
        const bottom = list.scrollHeight-list.clientHeight-list.scrollTop < 60;
        if (cursor===null) {
          const response = await fetch(path,options);
          if (request!==controller) return;
          if ([401,403,423].includes(response.status)) return restrict();
          const doc = new DOMParser().parseFromString(await response.text(),"text/html");
          const box = doc.querySelector(".conversation[data-poll-user]");
          if (request!==controller) return;
          if (!response.ok || box?.dataset.pollUser!==target) throw Error();
          const seconds = Number(doc.querySelector('meta[name="orysa-chat-until"]')?.content);
          protectedChat = box.dataset.hidden === "1";
          clearTimeout(expiry);
          if (protectedChat) {
            if (!seconds || document.hidden) return restrict();
            expiry = setTimeout(restrict, Math.min(300,seconds)*1000);
          }
          locked = false;
          input.disabled = false;
          if (!sending) send.disabled = false;
          list.replaceChildren();
          box.querySelectorAll(".bubble-row").forEach(row =>
            line(row.querySelector(".bubble > p")?.textContent,row.classList.contains("mine")));
          cleared = Number(box.dataset.clearedThrough) || 0;
          cursor = Math.max(cleared, Number(box.dataset.lastId));
        } else {
          const response = await fetch(path+"/poll?after="+cursor,options);
          if (request!==controller) return;
          if ([401,403,423].includes(response.status)) return restrict();
          const data = await response.json();
          if (request!==controller) return;
          if (!data.ok) throw Error();
          if (data.hidden && !protectedChat) return restrict();
          if (Number(data.cleared_through) > cleared) {
            cleared = cursor = Number(data.cleared_through);
            list.replaceChildren();
          }
          for (const msg of data.messages) {
            if (msg.id<=cursor) continue;
            line(msg.body,msg.mine);
            cursor=msg.id;
          }
        }
        if (bottom) list.scrollTop=list.scrollHeight;
        if (note.dataset.retry) { note.textContent=""; delete note.dataset.retry; }
      } catch {
        if (request===controller && !retry) {
          note.dataset.retry="1";
          note.textContent=uk ? "Відновлюємо чат…" : "Retrying chat…";
        }
      } finally {
        clearTimeout(timeout);
        if (request===controller) request=null;
      }
    }
    form.onsubmit=async event=>{
      event.preventDefault();
      const body=input.value.trim();
      if (!body || sending || locked) return;
      const id = retry?.body === body ? retry.id : newMessageId();
      sending=send.disabled=input.readOnly=true;
      note.textContent="";
      delete note.dataset.retry;
      try {
        const response=await fetch(path,{method:"POST",headers:{Accept:"application/json"},
          body:new URLSearchParams({csrf_token:csrf,body,client_message_id:id}),signal:AbortSignal.timeout(15000)});
        if (locked || [401,403,423].includes(response.status)) return restrict();
        if (!response.ok || !(await response.json()).ok) throw Error();
        retry=null;
        input.value="";
        list.scrollTop=list.scrollHeight;
        refresh();
      } catch {
        if (locked) return;
        retry={body,id};
        note.textContent=uk ? "Надсилання не підтверджено. Спробуй надіслати ще раз." :
          "Delivery unconfirmed. Tap Send to retry.";
      } finally { sending=input.readOnly=false; send.disabled=locked; }
    };
    function sync() {
      if (!busy || clock?.hidden || !clock) { if (panel.open) panel.close(); return; }
      if (!panel.open) return;
      time.textContent=clock.textContent;
      camera.hidden = !video || video.hidden;
      if (!camera.hidden) {
        camera.disabled = video.disabled;
        camera.dataset.state = video.dataset.state;
        camera.setAttribute("aria-label", video.getAttribute("aria-label"));
        if (!camera.firstChild) camera.append(video.querySelector("svg")?.cloneNode(true) || labels.video);
      }
      mute.disabled=mic.disabled || mic.hidden;
      mute.dataset.state=mic.dataset.state;
      mute.setAttribute("aria-label",mic.getAttribute("aria-label") || mic.textContent);
      mute.replaceChildren(mic.querySelector("svg")?.cloneNode(true) || mic.textContent);
    }
    new MutationObserver(sync).observe(card,{childList:true,subtree:true,attributes:true,
      attributeFilter:["data-busy","hidden","disabled","data-state"]});
    open.onclick=()=>{
      if (!busy || !clock || clock.hidden) return;
      if (locked) { note.textContent = uk ? "Перевіряємо доступ…" : "Checking access…"; note.dataset.retry="1"; }
      panel.showModal();
      sync();
      refresh();
      clearInterval(timer);
      timer=setInterval(refresh,2500);
    };
    panel.onclose=()=>{
      if (panel.open) return;
      clearInterval(timer);
      request?.abort();
      request=null;
      if (protectedChat) restrict();
      else if (!busy) { list.replaceChildren(); cursor=null; }
    };
    back.onclick=()=>floating ? setFloating(false) : panel.close();
    mute.onclick=()=>mic.click();
    camera.onclick=()=>video?.click();
    stop.onclick=()=>hangup.click();
    window.addEventListener("orysa:speaking",event=>{
      const level=Math.min(1,Math.max(0,Number(event.detail)||0));
      stage.style.setProperty("--voice",level);
      if(panel.open) wave.style.setProperty("--voice",level);
    });
  }
  setupConversation();
  // Автостарт вихідного дзвінка: натискання кнопки в чаті — це і є
  // дія користувача, тож жодного проміжного екрана чи другого
  // натискання. Вхідні (?incoming=) автостарту не мають — там людина
  // сама тисне «Прийняти». Без мережі чекаємо на її повернення
  // (autoStartPending у syncNetwork). Якщо браузер не віддасть
  // камеру/мікрофон без дотику до цієї сторінки, begin чесно впаде в
  // помилку доступу — і updateChoices покаже кнопку #call-start для
  // одного дотику, а не мовчазний мертвий екран.
  if (!incoming) {
    if (reachable) startCall(entryMode);
    else autoStartPending = true;
  }
})();
