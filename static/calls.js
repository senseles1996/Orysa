/* Дзвінки Orysa 1-на-1: голос, відео, аватар-режим (голос + 3D-образ).
   Сигналізація — наявний WebRTC-шар сервера (/calls/<id>/signal).
   Камера/мікрофон лише після дотику користувача. */
(function () {
  "use strict";
  var card = document.querySelector("[data-call-target]");
  if (!card) return;
  var target = card.getAttribute("data-call-target");
  var statusEl = document.getElementById("call-status");
  var hangup = document.getElementById("call-hangup");
  var csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  var pc = null, stream = null, callId = null, mode = "audio";
  var pollTimer = null, waitTimer = null, busy = false, generation = 0;
  var disconnectTimer = null, connectTimer = null;
  var qualityTimer = null, qualityEl = null, pipBtn = null;
  var minimized = false;
  var pollInFlight = false, pendingIce = [];
  var uk = document.documentElement.lang === "uk";
  var T = uk ? {
    error: "Помилка дзвінка", connected: "На зв'язку 🎙",
    failed: "Не вдалося з'єднатися.", ended: "Дзвінок завершено.",
    calling: "Дзвонимо… чекаємо відповіді.",
    declined: "Абонент відхилив дзвінок.", connecting: "З'єднуємо…",
    noAccess: "Немає доступу до мікрофона/камери. Перевірте дозволи браузера.",
    incoming: "Вхідний дзвінок (", acceptQ: "). Прийняти?",
    accept: "📞 Прийняти", decline: "Відхилити",
    declinedDone: "Дзвінок відхилено.",
    reconnecting: "Зв'язок перервався, відновлюємо…",
    pip: "🗔 Мінімізувати відео",
    pipFallback: "Картинка-в-картинці недоступна в цьому браузері — відео зменшено на сторінці.",
    pipRestored: "Відео повернуто на сторінку.",
    quality: "Якість зв'язку: ", qGood: "добра", qOk: "середня",
    qPoor: "слабка", qMs: " мс", qLoss: "втрати пакетів "
  } : {
    error: "Call error", connected: "Connected 🎙",
    failed: "Could not connect.", ended: "Call ended.",
    calling: "Calling… waiting for an answer.",
    declined: "The person declined the call.", connecting: "Connecting…",
    noAccess: "No access to the microphone/camera. Check browser permissions.",
    incoming: "Incoming call (", acceptQ: "). Accept?",
    accept: "📞 Accept", decline: "Decline",
    declinedDone: "Call declined.",
    reconnecting: "Connection interrupted, reconnecting…",
    pip: "🗔 Minimize video",
    pipFallback: "Picture-in-picture is unavailable in this browser — the video was shrunk on the page instead.",
    pipRestored: "Video restored on the page.",
    quality: "Connection quality: ", qGood: "good", qOk: "fair",
    qPoor: "poor", qMs: " ms", qLoss: "packet loss "
  };

  function say(text) { if (statusEl) statusEl.textContent = text; }
  var labels = uk ? {audio:"Голос", video:"Відео", avatar:"Аватар"}
                  : {audio:"Voice", video:"Video", avatar:"Avatar"};
  card.querySelectorAll("[data-call-mode]").forEach(function (button) {
    var choice = button.dataset.callMode;
    var icon = button.querySelector("svg");
    if (!icon || !labels[choice]) return;
    button.replaceChildren(icon, labels[choice]);
  });
  if (hangup) {
    hangup.textContent = uk ? "Завершити" : "Hang up";
    var phone = document.querySelector("main h1 svg");
    if (phone) hangup.prepend(phone.cloneNode(true));
  }
  var hint = card.querySelector(".call-actions + p.muted");
  if (hint) hint.textContent = uk ? "Аватар — голос і 3D-образ без камери." :
    "Avatar uses your voice and 3D look without the camera.";
  say(uk ? "Камера й мікрофон вмикаються лише після вибору режиму." :
    "Camera and microphone are only requested after you choose a mode.");
  function api(path, body) {
    return fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json",
                 "Accept": "application/json", "X-CSRF-Token": csrf },
      body: JSON.stringify(body || {})
    }).then(function (r) {
      return r.json().catch(function () { return {}; })
        .then(function (data) {
          if (!r.ok) throw new Error(data.error || T.error);
          return data;
        });
    });
  }
  function signal(kind, payload) {
    // ICE-кандидат не має ставати необробленим rejection, якщо мережа
    // моргнула: наступні кандидати все одно дійдуть.
    return api("/calls/" + callId + "/signal",
               { kind: kind, payload: payload }).catch(function () {});
  }
  function setBusy(value) {
    busy = value;
    card.toggleAttribute("data-busy", value);
    document.querySelectorAll("[data-call-mode]").forEach(function (btn) {
      btn.disabled = value;
    });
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
  function media(mine) {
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
  // --- Мінімізація відео: PiP, де браузер уміє; чесний фолбек — ---
  // --- зменшення відео прямо на сторінці, без удавання PiP.     ---
  function toggleMinimize() {
    var remote = document.getElementById("call-remote");
    if (!remote) return;
    if (document.pictureInPictureElement) {
      document.exitPictureInPicture().catch(function () {});
      return;
    }
    if (remote.requestPictureInPicture &&
        document.pictureInPictureEnabled && !remote.disablePictureInPicture) {
      remote.requestPictureInPicture().catch(function () {
        shrinkFallback(remote);
      });
    } else if (remote.webkitSetPresentationMode &&
               remote.webkitSupportsPresentationMode &&
               remote.webkitSupportsPresentationMode("picture-in-picture")) {
      // Safari/iOS: свій шлях до PiP замість стандартного API.
      remote.webkitSetPresentationMode(
        remote.webkitPresentationMode === "picture-in-picture"
          ? "inline" : "picture-in-picture");
    } else {
      shrinkFallback(remote);
    }
  }
  function shrinkFallback(remote) {
    minimized = !minimized;
    remote.style.width = minimized ? "180px" : "";
    remote.style.maxWidth = minimized ? "60vw" : "";
    say(minimized ? T.pipFallback : T.pipRestored);
  }
  // --- Індикатор якості за getStats: RTT активного candidate-pair ---
  // --- і втрати пакетів inbound-rtp; без вигаданих цифр.          ---
  function pollQuality() {
    if (!pc || !qualityEl) return;
    var mine = generation;
    pc.getStats().then(function (report) {
      if (mine !== generation || !pc) return;
      var rtt = null, lost = 0, received = 0;
      report.forEach(function (s) {
        if (s.type === "candidate-pair" &&
            (s.nominated || s.state === "succeeded") &&
            typeof s.currentRoundTripTime === "number") {
          rtt = s.currentRoundTripTime * 1000;
        } else if (s.type === "inbound-rtp" && !s.isRemote) {
          lost += Math.max(0, s.packetsLost || 0);
          received += s.packetsReceived || 0;
        }
      });
      if (rtt === null && !received) { qualityEl.hidden = true; return; }
      var loss = received + lost ? (100 * lost / (received + lost)) : 0;
      var grade = (rtt === null || rtt < 150) && loss < 2 ? 3
        : (rtt === null || rtt < 300) && loss < 5 ? 2 : 1;
      var dots = grade === 3 ? "●●●" : grade === 2 ? "●●○" : "●○○";
      var label = grade === 3 ? T.qGood : grade === 2 ? T.qOk : T.qPoor;
      qualityEl.textContent = dots + " " + T.quality + label +
        (rtt === null ? "" : " · " + Math.round(rtt) + T.qMs) +
        " · " + T.qLoss + loss.toFixed(1) + "%";
      qualityEl.hidden = false;
    }).catch(function () { /* статистика недоступна — індикатор мовчить */ });
  }
  function startQuality() {
    if (qualityTimer) return;
    pollQuality();
    qualityTimer = setTimeout(function tick() { pollQuality(); qualityTimer = setTimeout(tick, 3000); }, 3000);
  }
  function stopQuality() {
    if (qualityTimer) clearTimeout(qualityTimer);
    qualityTimer = null;
    if (qualityEl) { qualityEl.hidden = true; qualityEl.textContent = ""; }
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
  // Keep pause state per device, including across a physical disconnection.
  function deviceControl(kind, names) {
    var video = kind === "video";
    var button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-secondary call-device";
    button.id = "call-" + kind;
    button.hidden = true;
    var icon = card.querySelector('[data-call-mode="' + kind + '"] svg').cloneNode(true);
    var label = document.createElement("span");
    button.append(icon, label);
    hangup.before(button);
    var sender, paused, pending, replacement;

    function update() {
      if (!sender) return;
      var lost = sender.track.readyState === "ended";
      button.disabled = pending;
      button.dataset.state = lost ? "lost" : paused ? "paused" : "on";
      label.textContent = pending ? "…" : lost ? (uk ? "Повторити" : "Retry") : names.name;
      button.setAttribute("aria-label", pending ? (uk ? "Підключення" : "Connecting") :
        lost ? names.reconnect : paused ? names.resume : names.pause);
      if (video) card.toggleAttribute("data-local-video", !lost && !paused && !pending);
    }
    function watch(track) {
      track.addEventListener("ended", function () {
        if (sender && sender.track === track) {
          update();
          say(names.lost);
        }
      }, {once:true});
    }
    button.addEventListener("click", async function () {
      if (!sender || pending) return;
      var old = sender.track;
      if (old.readyState !== "ended") {
        paused = !paused;
        old.enabled = !paused;
        update();
        return;
      }
      var current = generation;
      pending = true;
      update();
      var fresh;
      try {
        var capture = await navigator.mediaDevices.getUserMedia({
          audio: video ? false : AUDIO, video: video ? {facingMode:"user"} : false
        });
        if (current !== generation) {
          capture.getTracks().forEach(function (t) { t.stop(); });
          return;
        }
        replacement = fresh = capture.getTracks()[0];
        fresh.enabled = false;
        await sender.replaceTrack(fresh);
        if (current !== generation) return;
        stream.removeTrack(old);
        stream.addTrack(fresh);
        watch(fresh);
        if (fresh.readyState === "ended") throw new Error();
        fresh.enabled = !paused;
        if (statusEl && statusEl.textContent === names.lost) say(names.restored);
      } catch (err) {
        if (fresh) fresh.stop();
        if (current === generation) say(names.lost);
      } finally {
        if (current === generation) {
          replacement = null;
          pending = false;
          update();
        }
      }
    });
    return function bind(next) {
      if (replacement) replacement.stop();
      replacement = null;
      sender = next;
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
  function peer(turn) {
    pc = window.orysaCallPeer ? window.orysaCallPeer(turn) :
      new RTCPeerConnection({iceServers: [{ urls: "stun:stun.l.google.com:19302" }]});
    stream.getTracks().forEach(function (track) { devices[track.kind](pc.addTrack(track, stream)); });
    pc.ontrack = function (event) {
      var remote = document.getElementById("call-remote");
      if (remote && event.streams[0]) remote.srcObject = event.streams[0];
      if (event.streams[0]) lipSync(event.streams[0]);
      if (event.track && event.track.kind === "video") {
        // Кнопка мінімізації — лише коли є справжнє відео співрозмовника;
        // у голосі/аватарі мінімізувати нічого.
        card.setAttribute("data-remote-video", "");
        if (pipBtn) pipBtn.hidden = false;
        if (remote) {
          try { remote.autoPictureInPicture = true; } catch (e) {}
        }
      }
    };
    pc.onicecandidate = function (event) {
      if (event.candidate) signal("ice", event.candidate.toJSON());
    };
    pc.onconnectionstatechange = function () {
      if (pc.connectionState === "connected") {
        clearTimeout(disconnectTimer); disconnectTimer = null;
        clearTimeout(connectTimer); connectTimer = null;
        say(T.connected);
        startQuality();
      } else if (pc.connectionState === "disconnected") {
        // Короткий провал мережі (ліфт, перемикання Wi-Fi) не вбиває
        // дзвінок одразу: 6 с на відновлення, далі чесне завершення.
        say(T.reconnecting);
        clearTimeout(disconnectTimer);
        var mine = generation;
        disconnectTimer = setTimeout(function () {
          if (mine === generation && pc &&
              pc.connectionState !== "connected") endCall(true);
        }, 6000);
      } else if (pc.connectionState === "failed" ||
                 pc.connectionState === "closed") {
        endCall(true);
        say(T.failed);
      }
    };
    return pc;
  }
  // A stalled read must not block subsequent signalling or remote hangups.
  function readCall(url, handle) {
    var request = new AbortController();
    var timer = setTimeout(function () { request.abort(); }, 8000);
    return fetch(url, {headers: {"Accept": "application/json"}, cache:"no-store", signal:request.signal})
      .then(handle).finally(function () { clearTimeout(timer); });
  }
  function pollSignals() {
    // Повільна мережа не має складати паралельні полінги один на одного.
    if (pollInFlight || !pc || pc.connectionState === "connected") return;
    pollInFlight = true;
    var mine = generation;
    readCall("/calls/signal", function (r) {
      if (!r.ok) throw new Error(T.error);
      return r.json();
    })
      .then(function (data) {
        if (mine !== generation || !pc) return;
        (data.signals || []).forEach(function (s) {
          if (s.call_id !== callId || !pc) return;
          if (s.kind === "offer") {
            pc.setRemoteDescription(s.payload)
              .then(function () {
                if (mine !== generation) return;
                flushIce();
                return pc.createAnswer();
              })
              .then(function (answer) {
                if (mine !== generation) return;
                return pc.setLocalDescription(answer).then(function () {
                  if (mine === generation) return signal("answer", pc.localDescription.toJSON());
                });
              }).catch(function () { if (mine === generation) say(T.failed); });
          } else if (s.kind === "answer") {
            pc.setRemoteDescription(s.payload)
              .then(function () { if (mine === generation) flushIce(); }).catch(function () {});
          } else if (s.kind === "ice") {
            // ICE може прийти раніше offer/answer: без черги кандидат
            // губиться і дзвінок інколи не з'єднується взагалі.
            if (pc.remoteDescription) {
              pc.addIceCandidate(s.payload).catch(function () {});
            } else pendingIce.push(s.payload);
          }
        });
      }).catch(function () {})
      .then(function () { if (mine === generation) pollInFlight = false; });
  }
  function startPolling() {
    pollTimer = setInterval(pollSignals, 1500);
    pollSignals();
  }
  function endCall(notify) {
    clearTimeout(connectTimer); connectTimer = null;
    pollInFlight = false;
    generation += 1; // застарілі async-відповіді більше не діють
    if (pollTimer) clearInterval(pollTimer);
    if (waitTimer) clearInterval(waitTimer);
    clearTimeout(disconnectTimer); disconnectTimer = null;
    pollTimer = waitTimer = null;
    stopQuality();
    if (pipBtn) pipBtn.hidden = true;
    if (document.pictureInPictureElement) {
      document.exitPictureInPicture().catch(function () {});
    }
    if (minimized) {
      minimized = false;
      var remote = document.getElementById("call-remote");
      if (remote) { remote.style.width = ""; remote.style.maxWidth = ""; }
    }
    pendingIce = [];
    devices.audio(null);
    devices.video(null);
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    if (pc) {
      pc.ontrack = pc.onicecandidate = pc.onconnectionstatechange = null;
      pc.close();
    }
    if (lipTimer) clearInterval(lipTimer);
    lipTimer = null;
    if (lipCtx) lipCtx.close().catch(function () {});
    lipCtx = null;
    window.dispatchEvent(new CustomEvent("orysa:speaking", {detail: 0}));
    card.removeAttribute("data-local-video");
    card.removeAttribute("data-remote-video");
    card.querySelectorAll("video").forEach(function (video) { video.srcObject = null; });
    pc = null; stream = null;
    if (hangup) hangup.hidden = true;
    say(T.ended);
    if (notify && callId) api("/calls/" + callId + "/end", {}).catch(function () {});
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
      pipBtn.className = "btn btn-secondary";
      pipBtn.textContent = T.pip;
      pipBtn.hidden = true;
      pipBtn.addEventListener("click", toggleMinimize);
      actions.appendChild(pipBtn);
    }
    if (statusEl && statusEl.parentNode) {
      qualityEl = document.createElement("p");
      qualityEl.className = "muted call-quality";
      qualityEl.hidden = true;
      statusEl.parentNode.insertBefore(qualityEl, statusEl.nextSibling);
    }
  })();

  // Track the server call even while a permission prompt or ICE is pending.
  // A remote hangup can arrive before any peer connection exists.
  function watchCall(mine, isCaller) {
    var inFlight = false, offered = false;
    waitTimer = setInterval(function () {
      if (inFlight || mine !== generation) return;
      inFlight = true;
      readCall("/calls/" + callId, function (r) {
          if ([401, 403, 404].includes(r.status)) return {status: "ended"};
          if (!r.ok) throw new Error(T.error);
          return r.json();
        })
        .then(function (data) {
          if (mine !== generation) return;
          if (["ended", "missed", "declined"].includes(data.status)) {
            endCall(false);
            if (data.status === "declined") say(T.declined);
            return;
          }
          if (data.status !== "accepted" || !pc) return;
          if (!connectTimer && pc.connectionState !== "connected") {
            connectTimer = setTimeout(function () {
              if (mine !== generation || !pc || pc.connectionState === "connected") return;
              endCall(true);
              say(uk ? "Медіаз’єднання не встановлено. Перевірте мережу та спробуйте ще раз." :
                "Media connection failed. Check your network and try again.");
            }, 35000);
          }
          if (!isCaller || offered) return;
          offered = true;
          say(T.connecting);
          return pc.createOffer()
            .then(function (offer) { if (mine === generation) return pc.setLocalDescription(offer); })
            .then(function () { if (mine === generation) return signal("offer", pc.localDescription.toJSON()); })
            .catch(function () {
              if (mine !== generation) return;
              endCall(true);
              say(T.failed);
            });
        })
        .catch(function () { /* Retry transient status failures on the next tick. */ })
        .finally(function () { inFlight = false; });
    }, 1500);
  }

  function begin(isCaller, turn) {
    var mine = generation;
    if (hangup) {
      hangup.hidden = false;
      hangup.focus();
    }
    say(T.connecting);
    watchCall(mine, isCaller);
    return Promise.resolve().then(function () {
      if (mine !== generation) throw new Error(T.ended);
      return media(mine);
    }).then(function (s) {
      if (mine !== generation) { // поклали слухавку, поки вмикалась камера
        s.getTracks().forEach(function (t) { t.stop(); });
        return;
      }
      stream = s;
      var local = document.getElementById("call-local");
      if (local && mode === "video") {
        local.srcObject = s;
        card.setAttribute("data-local-video", "");
      }
      peer(turn);
      if (hangup) hangup.hidden = false;
      startPolling();
      if (isCaller) say(T.calling);
    }).catch(function () {
      if (mine !== generation) return;
      // Камера/мікрофон недоступні: не лишаємо співрозмовника чекати.
      var message = stream ? T.failed : T.noAccess;
      endCall(true);
      say(message);
    });
  }

  document.querySelectorAll("[data-call-mode]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (busy) return; // подвійний дотик не створює два дзвінки/потоки
      setBusy(true);
      generation += 1;
      var mine = generation;
      if (hangup) hangup.hidden = false;
      mode = btn.getAttribute("data-call-mode");
      if (["audio", "video", "avatar"].indexOf(mode) < 0) mode = "audio";
      api("/calls", { to: target, mode: mode })
        .then(function (data) {
          if (mine !== generation) { // скасували, поки сервер створював
            return api("/calls/" + data.id + "/end", {}).catch(function () {});
          }
          callId = data.id; return begin(true, data.turn);
        })
        .catch(function (err) {
          if (mine !== generation) return;
          endCall(false);
          say(err.message);
        });
    });
  });

  // Вхідний дзвінок: /calls/<from>?incoming=<id>&mode=<mode>
  var params = new URLSearchParams(location.search);
  var incoming = params.get("incoming");
  if (incoming) {
    card.setAttribute("data-incoming", "");
    callId = parseInt(incoming, 10);
    mode = params.get("mode") || "audio";
    if (["audio", "video", "avatar"].indexOf(mode) < 0) mode = "audio";
    say(T.incoming + labels[mode] + T.acceptQ);
    var accept = document.createElement("button");
    accept.className = "btn btn-primary";
    accept.textContent = T.accept;
    accept.addEventListener("click", function () {
      if (busy) return;
      setBusy(true);
      accept.disabled = decline.disabled = true;
      generation += 1;
      var mine = generation;
      api("/calls/" + callId + "/accept", {})
        .then(function (data) {
          if (mine !== generation) return;
          card.removeAttribute("data-incoming");
          accept.remove(); decline.remove(); return begin(false, data.turn);
        })
        .catch(function (err) {
          if (mine !== generation) return;
          say(err.message); setBusy(false);
          accept.disabled = decline.disabled = false;
        });
    });
    var decline = document.createElement("button");
    decline.className = "btn btn-secondary";
    decline.textContent = T.decline;
    decline.addEventListener("click", function () {
      if (busy) return;
      accept.disabled = decline.disabled = true;
      api("/calls/" + callId + "/decline", {})
        .then(function () {
          callId = null;
          card.removeAttribute("data-incoming");
          say(T.declinedDone); accept.remove(); decline.remove();
        })
        .catch(function (err) {
          say(err.message);
          accept.disabled = decline.disabled = false;
        });
    });
    card.querySelector(".call-actions").appendChild(accept);
    card.querySelector(".call-actions").appendChild(decline);
  }
  // Закриття вкладки під час дзвінка: сервер дізнається одразу,
  // а не після таймауту пропущеного.
  window.addEventListener("pagehide", function () {
    if (callId && navigator.sendBeacon) {
      var body = new Blob([JSON.stringify({ csrf_token: csrf })],
                          { type: "application/json" });
      navigator.sendBeacon("/calls/" + callId + "/end", body);
    }
    if (busy) {
      if (accept) accept.remove();
      if (decline) decline.remove();
      card.removeAttribute("data-incoming");
      endCall(false);
    }
  });
})();
