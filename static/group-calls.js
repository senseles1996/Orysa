/* Групові дзвінки каналів Orysa: WebRTC mesh до 8 учасників.
   Голос, відео й аватар-режим (голос + образ замість камери) для кожного.
   Камера/мікрофон лише після дотику; запису немає. Транспорт — mesh, незалежно
   від наявності токена для майбутнього SFU. */
(function () {
  "use strict";
  var root = document.querySelector("[data-group-call]");
  if (!root) return;
  if (navigator.userAgent?.includes("OrysaAndroid/")) {
    window.addEventListener("message", function bindCall(event) {
      if (event.data !== "orysa-call-state" || event.source || !event.ports.length) return;
      window.removeEventListener("message", bindCall);
      const port = event.ports[0];
      const update = () => port.postMessage(root.hasAttribute("data-connected") ? "connected" : "ended");
      new MutationObserver(update).observe(root, {attributes:true, attributeFilter:["data-connected"]});
      document.addEventListener("visibilitychange", update);
      update();
    });
  }
  var group = root.getAttribute("data-group");
  var channel = root.getAttribute("data-channel");
  var roomId = parseInt(root.getAttribute("data-room") || "0", 10) || null;
  var grid = document.getElementById("group-call-grid");
  var statusEl = document.getElementById("group-call-status");
  var muteBtn = document.getElementById("group-call-mute");
  var cameraBtn = document.createElement("button");
  cameraBtn.type = "button";
  cameraBtn.id = "group-call-camera";
  cameraBtn.className = "btn btn-secondary";
  cameraBtn.hidden = true;
  muteBtn.after(cameraBtn);
  var muteRequest = null, localMute = false, moderatorMute = false, cameraPaused = false;
  var leaveBtn = document.getElementById("group-call-leave");
  var endBtn = document.getElementById("group-call-end");
  var csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
  var stream = null, mode = "audio", me = null;
  var turn = null;
  var peers = Object.create(null), tiles = Object.create(null), stateTimer = null, signalTimer = null;
  var joined = false, joining = false;
  var members = new Map(), deferredSignals = [];
  var negotiation = new WeakMap(), recovery = new WeakMap(), lastOffer = new WeakMap();
  var pendingStarts = new WeakMap(), pendingAnswers = new WeakMap();
  var pendingIce = Object.create(null), generation = 0, stateSeq = 0;
  var disconnectTimers = Object.create(null);
  var qualityTimer = null;
  var stateInterval = 2500, signalInterval = 1200;
  var stateDelay = stateInterval, signalDelay = signalInterval;
  // uk — українська; інші мови — чесний англійський fallback.
  var uk = document.documentElement.lang === "uk";
  var T = uk ? {
    error: "Помилка дзвінка", audio: "🎙 голос", video: "🎥 відео",
    avatar: "🧍 аватар", host: "ведучий", muted: "мікрофон вимкнено",
    unmute: "Увімкнути звук", mute: "Вимкнути звук", kick: "Видалити",
    unmuteShort: "Зняти мьют", micOn: "Увімкнути мікрофон",
    paused: "Відео на паузі",
    pauseCamera: "Призупинити відео", resumeCamera: "Відновити відео",
    moderated: "Мікрофон вимкнув модератор",
    localOnly: "Мікрофон вимкнено на пристрої. Не вдалося оновити стан дзвінка.",
    micOff: "Вимкнути мікрофон", ended: "Дзвінок завершено.",
    inCall: "У дзвінку: ", removed: "Ви більше не у дзвінку.",
    starting: "Вмикаємо мікрофон", camera: " і камеру",
    noAccess: "Немає доступу до мікрофона/камери.",
    left: "Ви вийшли з дзвінка.", endedAll: "Дзвінок завершено для всіх.",
    pip: "🗔 Мінімізувати", videoOf: "Відео учасника: ",
    pipFallback: "Картинка-в-картинці недоступна в цьому браузері — плитку зменшено на сторінці.",
    pipRestored: "Плитку повернуто.",
    qGood: "●●● добра", qOk: "●●○ середня", qPoor: "●○○ слабка",
    qMs: " мс", qLoss: "втрати "
  } : {
    error: "Call error", audio: "🎙 voice", video: "🎥 video",
    avatar: "🧍 avatar", host: "host", muted: "microphone muted",
    unmute: "Unmute", mute: "Mute", kick: "Remove",
    unmuteShort: "Unmute", micOn: "Unmute microphone",
    paused: "Video paused",
    pauseCamera: "Pause video", resumeCamera: "Resume video",
    moderated: "Microphone muted by moderator",
    localOnly: "Microphone muted on this device. Could not update the call status.",
    micOff: "Mute microphone", ended: "Call ended.",
    inCall: "In call: ", removed: "You are no longer in this call.",
    starting: "Turning on the microphone", camera: " and camera",
    noAccess: "No access to the microphone/camera.",
    left: "You left the call.", endedAll: "Call ended for everyone.",
    pip: "🗔 Minimize", videoOf: "Participant video: ",
    pipFallback: "Picture-in-picture is unavailable in this browser — the tile was shrunk on the page instead.",
    pipRestored: "Tile restored.",
    qGood: "●●● good", qOk: "●●○ fair", qPoor: "●○○ poor",
    qMs: " ms", qLoss: "loss "
  };

  function say(text) { if (statusEl) statusEl.textContent = text; }
  function api(path, body, signal) {
    return fetch(path, {
      method: "POST", signal: signal,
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
  function getJson(path) {
    var request = new AbortController();
    var timer = setTimeout(function () { request.abort(); }, 8000);
    return fetch(path, { headers: { "Accept": "application/json" },
                         signal: request.signal, cache: "no-store" })
      .then(function (r) {
        if (!r.ok) return r.json().catch(function () { return {}; })
          .then(function (data) { throw new Error(data.error || T.error); });
        return r.json();
      }).finally(function () { clearTimeout(timer); });
  }
  function signal(pc, toId, kind, payload) {
    var path = "/group-calls/" + roomId + "/signal";
    var body = {to_id:toId, kind:kind, payload:payload};
    if (kind === "ice" || !window.orysaCallDescriptions) return api(path, body).catch(function () {});
    window.orysaCallDescriptions.start(pc, api, path, body);
  }
  function initials(name) {
    return (name || "?").trim().split(/\s+/).slice(0, 2)
      .map(function (part) { return part.charAt(0).toUpperCase(); }).join("");
  }
  // Мінімізація відео учасника: PiP, де браузер уміє (Safari — свій
  // webkit-шлях); чесний фолбек — зменшення плитки на сторінці.
  function toggleMinimize(tile) {
    var video = tile.querySelector("video");
    if (!video) return;
    if (document.pictureInPictureElement === video) {
      document.exitPictureInPicture().catch(function () {});
      return;
    }
    if (video.requestPictureInPicture &&
        document.pictureInPictureEnabled && !video.disablePictureInPicture) {
      video.requestPictureInPicture().catch(function () {
        shrinkTile(tile);
      });
    } else if (video.webkitSetPresentationMode &&
               video.webkitSupportsPresentationMode &&
               video.webkitSupportsPresentationMode("picture-in-picture")) {
      video.webkitSetPresentationMode(
        video.webkitPresentationMode === "picture-in-picture"
          ? "inline" : "picture-in-picture");
    } else {
      shrinkTile(tile);
    }
  }
  function shrinkTile(tile) {
    var small = tile.dataset.minimized === "1";
    tile.dataset.minimized = small ? "" : "1";
    tile.style.maxWidth = small ? "" : "200px";
    say(small ? T.pipRestored : T.pipFallback);
  }
  // Якість зв'язку з кожним учасником за getStats його peer-з'єднання:
  // RTT активного candidate-pair + втрати пакетів inbound-rtp.
  function pollQuality() {
    Object.keys(peers).forEach(function (username) {
      var pc = peers[username];
      var tile = tiles[username];
      if (pc && tile) window.orysaCallStats?.update(tile.querySelector(".group-call-quality"), pc, T);
    });
  }
  function startQuality() {
    if (qualityTimer) return;
    pollQuality();
    qualityTimer = setTimeout(function tick() { pollQuality(); qualityTimer = setTimeout(tick, 3000); }, 3000);
  }
  function stopQuality() {
    if (qualityTimer) clearTimeout(qualityTimer);
    qualityTimer = null;
  }
  function tileFor(person) {
    var tile = tiles[person.username];
    if (tile) return tile;
    tile = document.createElement("article");
    tile.className = "group-call-tile";
    tile.innerHTML =
      '<div class="group-call-avatar" aria-hidden="true"></div>' +
      '<video autoplay playsinline></video>' +
      '<div class="group-call-meta"><strong></strong>' +
      '<span class="muted"></span>' +
      '<span class="group-call-recovery" role="status" hidden></span>' +
      '<details class="muted group-call-quality" hidden></details></div>' +
      '<button type="button" class="btn btn-secondary group-call-pip" ' +
      'hidden></button>' +
      '<div class="group-call-mod"></div>';
    tile.querySelector("video").setAttribute(
      "aria-label", T.videoOf + person.name);
    tile.querySelector(".group-call-avatar").textContent = initials(person.name);
    tile.querySelector("strong").textContent = person.name;
    var pipBtn = tile.querySelector(".group-call-pip");
    pipBtn.textContent = T.pip;
    pipBtn.addEventListener("click", function () {
      toggleMinimize(tile);
    });
    grid.appendChild(tile);
    tiles[person.username] = tile;
    return tile;
  }
  function removeTile(username) {
    if (tiles[username]) {
      var video = tiles[username].querySelector("video");
      window.orysaCallPlayback?.detach(video);
      video.srcObject = null;
      tiles[username].remove();
    }
    delete tiles[username];
  }
  function closePeer(username, keepTile) {
    clearTimeout(disconnectTimers[username]);
    delete disconnectTimers[username];
    window.orysaCallStats?.reset(tiles[username]?.querySelector(".group-call-quality"));
    var previous = peers[username];
    delete peers[username];
    if (previous) {
      window.orysaCallDescriptions?.stop(previous);
      previous.close();
    }
    delete pendingIce[username];
    if (keepTile === true) window.orysaCallPlayback?.detach(tiles[username]?.querySelector("video"));
    else removeTile(username);
  }
  function flushIce(username) {
    var pc = peers[username];
    if (!pc || !pc.remoteDescription) return;
    var queued = pendingIce[username] || [];
    pendingIce[username] = [];
    queued.forEach(function (candidate) {
      pc.addIceCandidate(candidate).catch(function () {});
    });
  }
  function peerFor(person) {
    if (peers[person.username]) return peers[person.username];
    var pc = window.orysaCallPeer ? window.orysaCallPeer(turn) :
      new RTCPeerConnection({iceServers: [{ urls: "stun:stun.l.google.com:19302" }]});
    peers[person.username] = pc;
    if (stream) {
      stream.getTracks().forEach(function (track) {
        pc.addTrack(track, stream);
      });
    }
    pc.ontrack = function (event) {
      if (peers[person.username] !== pc) return;
      var tile = tileFor(person);
      var video = tile.querySelector("video");
      if (event.streams[0]) {
        if (window.orysaCallPlayback) window.orysaCallPlayback.attach(video, event.streams[0], root);
        else video.srcObject = event.streams[0];
      }
      video.hidden = person.mode !== "video";
      tile.querySelector(".group-call-avatar").hidden =
        person.mode === "video";
    };
    pc.onicecandidate = function (event) {
      if (peers[person.username] === pc && event.candidate) {
        signal(pc, person.id, "ice", event.candidate.toJSON());
      }
    };
    pc.onconnectionstatechange = function () {
      var name = person.username;
      if (peers[name] !== pc) return;
      var badge = tiles[name]?.querySelector(".group-call-recovery");
      var state = pc.connectionState;
      if (state === "closed") return closePeer(name);
      if (state === "connected") {
        clearTimeout(disconnectTimers[name]);
        delete disconnectTimers[name];
        recovery.delete(pc);
        if (badge) badge.hidden = true;
        return;
      }
      if (state !== "disconnected" && state !== "failed") return;
      window.orysaCallStats?.reset(tiles[name]?.querySelector(".group-call-quality"));
      if (recovery.has(pc)) return;
      // Leave short interruptions alone. Either side may be the only one
      // reporting failure, so the answerer can also initiate recovery.
      clearTimeout(disconnectTimers[name]);
      disconnectTimers[person.username] = setTimeout(function () {
        delete disconnectTimers[name];
        if (peers[name] === pc && pc.connectionState !== "connected") {
          if (badge) {
            badge.textContent = uk ? "Відновлюємо зв’язок…" : "Reconnecting…";
            badge.hidden = false;
          }
          recovery.set(pc, {person:person, due:Date.now() + (members.get(me) < person.id ? 0 : 2500)});
        }
      }, state === "failed" ? 0 : 6000);
    };
    return pc;
  }
  function serialize(pc, work) {
    var previous = negotiation.get(pc) || Promise.resolve();
    negotiation.set(pc, previous.then(work).catch(function () {}));
  }
  function showNegotiationError(name, retry) {
    var badge = tiles[name]?.querySelector(".group-call-recovery");
    if (badge) {
      badge.textContent = retry ? (uk ? "Відновлюємо зв’язок…" : "Reconnecting…") :
        (uk ? "Не вдалося підключитися. Увійдіть у дзвінок ще раз." :
          "Could not connect. Rejoin the call.");
      badge.hidden = false;
    }
  }
  async function answerPeer(pc, name, id, retried) {
    try {
      var answer = await pc.createAnswer();
      if (peers[name] !== pc) return;
      await pc.setLocalDescription(answer);
      if (peers[name] === pc) signal(pc, id, "answer", pc.localDescription.toJSON());
    } catch (error) {
      if (peers[name] !== pc || pc.signalingState !== "have-remote-offer") return;
      var retry = !retried && error?.name === "OperationError";
      if (retry) pendingAnswers.set(pc, {id:id, sdp:lastOffer.get(pc)});
      if (!pc.localDescription) showNegotiationError(name, retry);
    }
  }
  function offerTo(person, attempt, retryStart) {
    var name = person.username;
    var pc = peerFor(person);
    serialize(pc, async function () {
      function current() {
        return peers[name] === pc && (!attempt || recovery.get(pc) === attempt);
      }
      if (!current() || pc.signalingState !== "stable" || attempt?.sent) return;
      // An incoming offer may have completed while this retry was queued.
      if (retryStart && (pc.localDescription || pc.remoteDescription || recovery.has(pc))) return;
      try {
        var offer = await pc.createOffer(attempt ? {iceRestart:true} : {});
        if (!current()) return;
        await pc.setLocalDescription(offer);
      } catch (error) {
        // A local failure before the first SDP leaves the peer in "new".
        // No connection-state notification will start normal ICE recovery.
        if (attempt || !current() || pc.signalingState !== "stable" ||
            pc.localDescription || pc.remoteDescription) return;
        var retry = !retryStart && error.name === "OperationError";
        if (retry) pendingStarts.set(pc, person);
        showNegotiationError(name, retry);
        return;
      }
      if (peers[name] !== pc) return;
      if (attempt) attempt.sent = true;
      signal(pc, person.id, "offer", pc.localDescription.toJSON());
    });
  }
  // A successful signalling poll confirms reachability. Don't spend the retry
  // or tear down the media while the device is offline.
  function recoverPeers() {
    Object.keys(peers).forEach(function (name) {
      var pc = peers[name], attempt = recovery.get(pc);
      var answer = pendingAnswers.get(pc);
      if (answer) {
        pendingAnswers.delete(pc);
        serialize(pc, function () {
          // New offers in this poll take precedence over the queued retry.
          if (peers[name] !== pc || members.get(name) !== answer.id ||
              lastOffer.get(pc) !== answer.sdp || pc.signalingState !== "have-remote-offer") return;
          return answerPeer(pc, name, answer.id, true);
        });
      }
      var pending = pendingStarts.get(pc);
      if (pending) {
        pendingStarts.delete(pc);
        if (!attempt && members.get(name) === pending.id) offerTo(pending, null, true);
      }
      if (!attempt || members.get(name) !== attempt.person.id || Date.now() < attempt.due) return;
      if (!attempt.deadline) attempt.deadline = Date.now() + 20000;
      if (Date.now() >= attempt.deadline) {
        // An unanswered offer may leave signalling stuck in have-local-offer.
        // Rebuild just this link, even if we originally answered the call.
        closePeer(name, true);
        offerTo(attempt.person);
      } else if (!attempt.sent) offerTo(attempt.person, attempt);
    });
  }
  function showParticipant(tile, person) {
    var video = tile.querySelector("video");
    var portrait = tile.querySelector(".group-call-avatar");
    var self = person.username === me;
    if (!self || mode !== "video" || !joined) {
      video.hidden = person.mode !== "video" || !video.srcObject;
      portrait.hidden = !video.hidden;
    }
    tile.querySelector(".group-call-pip").hidden = self || video.hidden;
    var config = person.mode === "avatar" && person.avatar
      ? JSON.stringify(person.avatar) : "";
    if (portrait.dataset.config === config) return;
    portrait.dataset.config = config;
    portrait.textContent = initials(person.name);
    if (config && typeof initPosters === "function") {
      var canvas = document.createElement("canvas");
      canvas.width = 360;
      canvas.height = 420;
      canvas.dataset.initials = portrait.textContent;
      canvas.dataset.avatarPoster = config;
      portrait.replaceChildren(canvas);
      initPosters(portrait);
    }
  }
  // A permanently ended track needs a new permission request. Temporary
  // "mute" events (for instance while backgrounded) must not trigger one.
  var restoring = {};
  function lost(kind) {
    return stream && stream.getTracks().some(function (track) {
      return track.kind === kind && track.readyState === "ended";
    });
  }
  function watchDevice(track) {
    var owner = stream;
    if (track.kind === "video") {
      track.addEventListener("unmute", function () {
        if (stream === owner && owner.getVideoTracks()[0] === track) syncPreview();
      });
    }
    track.addEventListener("ended", function () {
      if (stream !== owner || !joined || !owner.getTracks().includes(track)) return;
      syncMic();
      syncCamera();
    }, {once: true});
  }
  async function reconnect(kind) {
    if (restoring[kind] || !joined || !lost(kind)) return;
    var current = generation;
    var video = kind === "video";
    var old = video ? stream.getVideoTracks()[0] : stream.getAudioTracks()[0];
    restoring[kind] = true;
    syncMic();
    syncCamera();
    var fresh;
    try {
      var capture = await navigator.mediaDevices.getUserMedia({
        audio: !video, video: video ? {facingMode: "user"} : false
      });
      fresh = capture.getTracks()[0];
      if (current !== generation || !joined) {
        capture.getTracks().forEach(function (track) { track.stop(); });
        return;
      }
      // Keep the replacement silent until all existing senders have switched.
      // New peers take the same disabled track directly from the local stream.
      fresh.enabled = false;
      stream.removeTrack(old);
      stream.addTrack(fresh);
      watchDevice(fresh);
      await Promise.all(Object.keys(peers).map(function (name) {
        var pc = peers[name];
        var sender = pc.getSenders().find(function (s) { return s.track && s.track.kind === kind; });
        if (!sender) throw new Error(T.error);
        return sender.replaceTrack(fresh).catch(function (err) {
          if (peers[name] === pc) throw err;
        });
      }));
      if (fresh.readyState === "ended") throw new Error(T.noAccess);
    } catch (err) {
      if (fresh) fresh.stop();
      if (current === generation) say(uk ? "Не вдалося підключити пристрій. Спробуйте ще раз." :
        "Could not reconnect the device. Try again.");
    } finally {
      if (current === generation) {
        delete restoring[kind];
        syncMic();
        syncCamera();
      }
    }
  }
  function showMediaState() {
    if (!tiles[me]) return;
    var label = tiles[me].querySelector(".muted");
    var extra = [];
    if (localMute || moderatorMute) extra.push(T.muted);
    if (lost("audio")) extra.push(uk ? "Мікрофон недоступний" : "Microphone unavailable");
    if (lost("video")) extra.push(uk ? "Камера недоступна" : "Camera unavailable");
    else if (cameraPaused) extra.push(T.paused);
    var text = [label.dataset.base].concat(extra).join(" · ");
    if (label.textContent !== text) label.textContent = text;
  }
  function syncMic() {
    var off = localMute || moderatorMute || lost("audio") || !!restoring.audio;
    stream.getAudioTracks().forEach(function (track) { track.enabled = !off; });
    showMediaState();
    muteBtn.dataset.paused = String(off);
    muteBtn.disabled = moderatorMute || !!muteRequest || !!restoring.audio;
    muteBtn.textContent = moderatorMute ? T.moderated :
      restoring.audio ? (uk ? "Підключення…" : "Connecting…") :
      lost("audio") ? (uk ? "Підключити мікрофон" : "Reconnect microphone") :
      (off ? T.micOn : T.micOff);
  }
  // Resuming playback must never change capture permissions or device state.
  function syncPreview() {
    if (!joined || !stream || !tiles[me] || mode !== "video") return;
    var video = tiles[me].querySelector("video");
    var track = stream.getVideoTracks()[0];
    var active = track && track.readyState === "live" && track.enabled &&
      !cameraPaused && !restoring.video;
    video.hidden = !active;
    tiles[me].querySelector(".group-call-avatar").hidden = !!active;
    if (!active) {
      if (video.srcObject) video.srcObject = null;
      return;
    }
    video.muted = true;
    video.classList.add("self-preview");
    if (!video.srcObject || video.srcObject.getVideoTracks()[0] !== track) {
      video.srcObject = new MediaStream([track]);
    }
    if (!document.hidden && video.paused) video.play().catch(function () {});
  }
  function syncCamera() {
    showMediaState();
    cameraBtn.hidden = mode !== "video" || !stream.getVideoTracks().length;
    var unavailable = lost("video") || !!restoring.video;
    cameraBtn.disabled = !!restoring.video;
    cameraBtn.textContent = restoring.video ? (uk ? "Підключення…" : "Connecting…") :
      unavailable ? (uk ? "Підключити камеру" : "Reconnect camera") :
      cameraPaused ? T.resumeCamera : T.pauseCamera;
    cameraBtn.dataset.paused = String(cameraPaused || unavailable);
    stream.getVideoTracks().forEach(function (track) { track.enabled = !cameraPaused && !unavailable; });
    syncPreview();
  }
  cameraBtn.addEventListener("click", function () {
    if (!joined || cameraBtn.hidden) return;
    if (lost("video")) return reconnect("video");
    cameraPaused = !cameraPaused;
    syncCamera();
  });
  var endRequest = null, endNotice = "";
  function render(state) {
    if (state.status !== "active" || (joined && !state.joined)) {
      say(state.status !== "active" ? T.ended : T.removed);
      if (state.status !== "active") roomId = null;
      cleanup(false);
      return;
    }
    me = state.me;
    members = new Map();
    state.participants.forEach(function (person) {
      members.set(person.username, person.id);
      var tile = tileFor(person);
      var labels = { audio: T.audio, video: T.video, avatar: T.avatar };
      var label = tile.querySelector(".muted");
      label.dataset.base = "@" + person.username + " · " + (labels[person.mode] || person.mode) +
        (person.host ? " · " + T.host : "");
      if (!joined || person.username !== me) {
        var description = label.dataset.base + (person.muted ? " · " + T.muted : "");
        if (label.textContent !== description) label.textContent = description;
      }
      showParticipant(tile, person);
      var mod = tile.querySelector(".group-call-mod");
      var iAmStaff = state.participants.some(function (p) {
        return p.username === me &&
          (p.host || p.group_role === "owner" ||
           p.group_role === "moderator");
      });
      // Кнопки модерації перебудовуються лише коли щось змінилось:
      // інакше полінг кожні 2.5 с краде фокус із клавіатури.
      var modSig = [joined, iAmStaff, person.username === me,
                    person.moderator_muted].join("|");
      if (tile.dataset.modSig === modSig) {
        // без змін — наявні кнопки й фокус лишаються
      } else if (joined && iAmStaff && person.username !== me) {
        tile.dataset.modSig = modSig;
        mod.textContent = "";
        [["mute", person.moderator_muted ? T.unmute : T.mute],
         ["kick", T.kick]].forEach(function (pair) {
          var btn = document.createElement("button");
          btn.type = "button";
          btn.className = "btn btn-secondary";
          btn.textContent = pair[0] === "mute" && person.moderator_muted
            ? T.unmuteShort : pair[1];
          btn.addEventListener("click", function () {
            var action = pair[0] === "mute" && person.moderator_muted
              ? "unmute" : pair[0];
            api("/group-calls/" + roomId + "/moderate",
                { user: person.username, moderation: action })
              .then(refreshState).catch(function (err) { say(err.message); });
          });
          mod.appendChild(btn);
        });
      } else {
        tile.dataset.modSig = modSig;
        mod.textContent = "";
      }
      if (joined && person.username !== me && !peers[person.username]) {
        // Детермінований offerer проти glare: менший id пропонує.
        var mine = state.participants.filter(function (p) {
          return p.username === me;
        })[0];
        if (mine && mine.id < person.id) offerTo(person);
        else peerFor(person);
      }
    });
    Object.keys(tiles).forEach(function (username) {
      if (!members.has(username)) closePeer(username);
    });
    // A new participant's signals can arrive before the next roster poll.
    // Resolve them once against that roster, never create a peer from a signal.
    deferredSignals.splice(0).forEach(queueSignal);
    var mine = state.participants.filter(function (p) {
      return p.username === me;
    })[0];
    if (mine && stream) {
      moderatorMute = !!mine.moderator_muted;
      // A poll may close the microphone, never reopen it without a local tap.
      if (mine.muted) localMute = true;
      syncMic();
      syncCamera();
    }
    endBtn.hidden = !(joined && state.participants.some(function (p) {
      return p.username === me &&
        (p.host || p.group_role === "owner" ||
         p.group_role === "moderator");
    }));
    if (endBtn.hidden && endSheet.open) endSheet.close();
    // A routine roster refresh must not erase the host's pending action.
    if (joined && (endBtn.hidden || !endNotice || statusEl.textContent !== endNotice)) {
      say(T.inCall + state.participants.length + "/" +
          state.max_participants +
          " · mesh");
    }
  }
  function refreshState() {
    if (!roomId) return Promise.resolve();
    var seq = ++stateSeq;
    return getJson("/group-calls/" + roomId)
      .then(function (state) {
        stateDelay = stateInterval;
        if (seq === stateSeq) render(state); // застаріла відповідь — геть
      })
      .catch(function (err) {
        if (seq !== stateSeq) return;
        stateDelay = Math.min(15000, stateDelay * 2);
        say(err.message);
      });
  }
  function readState() {
    stateTimer = null;
    var current = generation;
    refreshState().then(function () { if (current === generation) scheduleState(); });
  }
  function scheduleState() {
    if (joined) stateTimer = setTimeout(readState, stateDelay);
  }
  function readSignals() {
    signalTimer = null;
    var current = generation;
    pollSignals().then(function () { if (current === generation) scheduleSignals(); });
  }
  function scheduleSignals() {
    if (joined) signalTimer = setTimeout(readSignals, signalDelay);
  }
  // Wake sleeping polls on a network change. A null timer means a read is
  // already in progress. Never race or abort a signal read that drains the queue.
  function wakePolls(retryingOnly) {
    if (!joined) return;
    if (stateTimer !== null && (!retryingOnly || stateDelay > stateInterval)) {
      clearTimeout(stateTimer);
      readState();
    }
    if (signalTimer !== null && (!retryingOnly || signalDelay > signalInterval)) {
      clearTimeout(signalTimer);
      readSignals();
    }
  }
  window.addEventListener("online", function () { wakePolls(false); });
  // A successful app poll may be the only indication the phone is back online.
  // Do not increase request rates for healthy room or signalling polls.
  window.addEventListener("orysa:reachable", function () {
    if (!document.hidden) wakePolls(true);
  });
  // Returning from a phone lock or app switch need not fire "online".
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") {
      syncPreview();
      wakePolls(false);
    }
  });
  function queueSignal(s) {
    var pc = peers[s.from];
    if (!pc || members.get(s.from) !== s.from_id || s.group_call_id !== roomId) return;
    // Serialize descriptions and candidates for this connection only.
    serialize(pc, async function () {
      if (peers[s.from] !== pc) return;
      if (s.kind === "offer") {
        // On glare the lower ID keeps its offer. The other side rolls back
        // implicitly in setRemoteDescription.
        if (pc.signalingState === "have-local-offer" && members.get(me) < s.from_id) return;
        if (lastOffer.has(pc) && lastOffer.get(pc) === s.payload.sdp) return;
        await pc.setRemoteDescription(s.payload);
        window.orysaCallDescriptions?.stop(pc);
        var attempt = recovery.get(pc);
        if (attempt) attempt.sent = true;
        if (peers[s.from] !== pc) return;
        lastOffer.set(pc, s.payload.sdp);
        pendingAnswers.delete(pc);
        flushIce(s.from);
        await answerPeer(pc, s.from, s.from_id, false);
      } else if (s.kind === "answer" && pc.signalingState === "have-local-offer") {
        await pc.setRemoteDescription(s.payload);
        if (peers[s.from] === pc) {
          window.orysaCallDescriptions?.stop(pc);
          flushIce(s.from);
        }
      } else if (s.kind === "ice") {
        var desc = pc.remoteDescription, fragment = s.payload?.usernameFragment;
        if (desc && (!fragment || desc.sdp.includes("a=ice-ufrag:" + fragment + "\r\n"))) {
          await pc.addIceCandidate(s.payload);
        } else {
          var early = pendingIce[s.from] || (pendingIce[s.from] = []);
          if (early.length < 64) early.push(s.payload);
        }
      }
    });
  }
  function pollSignals() {
    if (!roomId || !joined) return Promise.resolve();
    var mine = generation;
    return getJson("/group-calls/" + roomId + "/signal")
      .then(function (data) {
        if (mine !== generation || !joined) return;
        signalDelay = signalInterval;
        (data.signals || []).forEach(function (s) {
          if (s.group_call_id !== roomId || s.from === me) return;
          if (members.has(s.from) && peers[s.from]) queueSignal(s);
          else if (deferredSignals.length < 100) deferredSignals.push(s);
        });
        recoverPeers();
      }).catch(function () {
        if (mine === generation) signalDelay = Math.min(8000, signalDelay * 2);
      });
  }
  function media(mine) {
    // Шумоподавлення, прибирання луни й автопідсилення мікрофона —
    // ideal-побажання: браузер без підтримки просто їх ігнорує.
    var constraints = {
      audio: { echoCancellation: true, noiseSuppression: true,
               autoGainControl: true },
      video: mode === "video" ? { facingMode: "user" } : false
    };
    return navigator.mediaDevices.getUserMedia(constraints)
      .catch(function (err) {
        // Браузер відхилив самі constraints — повтор зі звичайним
        // аудіо; відмову в доступі людини не повторюємо.
        if (mine === generation && err && err.name === "OverconstrainedError") {
          constraints.audio = true;
          return navigator.mediaDevices.getUserMedia(constraints);
        }
        throw err;
      });
  }
  // Keep cancellation available while the server confirms room admission.
  var joinRequest = null;
  function cancelJoin() {
    if (!joining) return;
    if (stream) {
      // Membership may belong to another device. Never replay a join or
      // leave automatically when this tab did not receive confirmation.
      cleanup(false);
      say(uk ? "Пристрої вимкнено. Вхід не підтверджено." :
        "Devices off. Could not confirm joining.");
    } else {
      generation += 1;
      resetJoin();
      say(uk ? "Вхід скасовано." : "Joining cancelled.");
    }
  }
  var cancelBtn = document.createElement("button");
  cancelBtn.type = "button";
  cancelBtn.id = "group-call-cancel";
  cancelBtn.className = "btn btn-secondary";
  cancelBtn.textContent = uk ? "Скасувати" : "Cancel";
  cancelBtn.hidden = true;
  leaveBtn.before(cancelBtn);
  cancelBtn.addEventListener("click", function () {
    if (!joining) return;
    cancelJoin();
    root.querySelector('[data-group-call-mode="' + mode + '"]').focus();
  });
  function resetJoin() {
    joining = false;
    cancelBtn.hidden = true;
    root.removeAttribute("data-joining");
    updateChoices();
  }
  var leavePending = false, unconfirmedRoom = null;
  // Membership belongs to the account, not the tab. Never replay a leave
  // automatically after a network handoff or a join on another device.
  var retryLeave = document.createElement("button");
  retryLeave.type = "button";
  retryLeave.className = "btn btn-secondary";
  retryLeave.id = "group-call-retry-leave";
  retryLeave.textContent = uk ? "Повторити вихід" : "Retry leaving";
  retryLeave.setAttribute("aria-describedby", "group-call-status");
  retryLeave.hidden = true;
  leaveBtn.after(retryLeave);
  retryLeave.addEventListener("click", function () {
    if (reachable && unconfirmedRoom && !leavePending && !joining && !joined) {
      sendLeave(unconfirmedRoom);
    }
  });
  var reachable = navigator.onLine;
  var offlineNote = document.createElement("div");
  offlineNote.className = "muted group-call-offline";
  offlineNote.setAttribute("role", "status");
  offlineNote.textContent = uk ? "Без мережі приєднатися неможливо." : "Cannot join while offline.";
  offlineNote.hidden = true;
  statusEl.after(offlineNote);
  function updateChoices() {
    retryLeave.hidden = !unconfirmedRoom || joining || joined || leavePending;
    retryLeave.disabled = leavePending || !reachable;
    offlineNote.hidden = reachable || joined || joining || !!unconfirmedRoom;
    root.querySelectorAll("[data-group-call-mode]").forEach(function (btn) {
      btn.disabled = !reachable || joining || joined || leavePending;
    });
  }
  function syncNetwork(event) {
    var next = event.type === "orysa:reachable" || navigator.onLine;
    if (next === reachable) return;
    reachable = next;
    if (!reachable && muteRequest) muteRequest.abort();
    if (!reachable && joining) return cancelJoin();
    updateChoices();
  }
  ["online", "offline", "pageshow", "orysa:reachable"].forEach(function (type) {
    window.addEventListener(type, syncNetwork);
  });
  updateChoices();
  function cleanup(notify) {
    turn = null;
    if (endSheet.open) endSheet.close();
    if (joinRequest) joinRequest.abort();
    joinRequest = null;
    if (endRequest) endRequest.abort();
    endRequest = null;
    endNotice = "";
    endBtn.disabled = false;
    generation += 1;
    stateSeq += 1;
    root.removeAttribute("data-connected");
    members.clear();
    deferredSignals = [];
    stateDelay = stateInterval; signalDelay = signalInterval;
    restoring = {};
    muteBtn.disabled = false;
    cameraBtn.hidden = true;
    if (muteRequest) muteRequest.abort();
    localMute = moderatorMute = cameraPaused = false;
    Object.keys(tiles).forEach(removeTile);
    if (stateTimer) clearTimeout(stateTimer);
    if (signalTimer) clearTimeout(signalTimer);
    stateTimer = signalTimer = null;
    stopQuality();
    if (document.pictureInPictureElement) {
      document.exitPictureInPicture().catch(function () {});
    }
    Object.keys(peers).forEach(closePeer);
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    stream = null;
    joined = false;
    resetJoin();
    muteBtn.hidden = true;
    leaveBtn.hidden = true;
    endBtn.hidden = true;
    if (notify && roomId) {
      // The last departure ends the room. Resolve the channel again on
      // the next tap and never race the previous leave with a new join.
      var leaving = roomId;
      roomId = null;
      sendLeave(leaving);
    }
  }
  function sendLeave(id) {
    unconfirmedRoom = id;
    if (!reachable) {
      say(uk ? "Пристрої вимкнено. Повторіть вихід після відновлення мережі." :
        "Devices off. Retry leaving when back online.");
      updateChoices();
      return;
    }
    leavePending = true;
    updateChoices();
    say(uk ? "Виходимо…" : "Leaving…");
    var request = new AbortController();
    var timeout = setTimeout(function () { request.abort(); }, 10000);
    api("/group-calls/" + id + "/leave", {}, request.signal).then(function (result) {
      if (result.ok !== true) throw new Error(T.error);
      unconfirmedRoom = null;
      say(T.left);
    }).catch(function () {
      say(uk ? "Пристрої вимкнено. Сервер не підтвердив вихід." :
        "Devices stopped. The server did not confirm you left.");
    }).finally(function () {
      clearTimeout(timeout);
      leavePending = false;
      updateChoices();
    });
  }
  function join(selectedMode) {
    if (joined || joining) return; // подвійний дотик — один потік
    if (leavePending || !reachable) return;
    joining = true;
    retryLeave.hidden = true;
    root.dataset.joining = "true";
    generation += 1;
    stateSeq += 1;
    var mine = generation;
    document.querySelectorAll("[data-group-call-mode]")
      .forEach(function (btn) { btn.disabled = true; });
    mode = selectedMode;
    say(T.starting + (mode === "video" ? T.camera : "") + "…");
    cancelBtn.hidden = false;
    cancelBtn.focus();
    Promise.resolve().then(function () {
      if (mine !== generation) throw new Error(T.ended);
      return media(mine);
    }).then(function (s) {
      if (mine !== generation) {
        s.getTracks().forEach(function (t) { t.stop(); });
        throw new Error(T.ended);
      }
      say(uk ? "Підключення…" : "Connecting…");
      stream = s;
      stream.getTracks().forEach(watchDevice);
      var path = roomId
        ? "/group-calls/" + roomId + "/join"
        : "/groups/" + encodeURIComponent(group) + "/channels/" +
          channel + "/call/start";
      var request = joinRequest = new AbortController();
      var deadline = setTimeout(function () {
        if (joinRequest === request) cancelJoin();
      }, 10000);
      return api(path, { mode: mode }, request.signal).finally(function () {
        clearTimeout(deadline);
        if (joinRequest === request) joinRequest = null;
      });
    }).then(function (data) {
      if (mine !== generation) return;
      cancelBtn.hidden = true;
      joining = false;
      root.removeAttribute("data-joining");
      root.dataset.connected = "true";
      unconfirmedRoom = null;
      roomId = data.room.id;
      turn = data.turn || null;
      joined = true;
      muteBtn.hidden = false;
      leaveBtn.hidden = false;
      render(data.room);
      if (!joined) return;
      startQuality();
      scheduleState();
      readSignals();
    }).catch(function (err) {
      if (mine !== generation) return;
      cleanup(joined);
      say(err.name === "Error" ? err.message : T.noAccess);
    });
  }
  document.querySelectorAll("[data-group-call-mode]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!joined) join(btn.getAttribute("data-group-call-mode"));
    });
  });
  muteBtn.addEventListener("click", function () {
    if (!joined || muteBtn.disabled || moderatorMute) return;
    if (lost("audio")) return reconnect("audio");
    var target = !localMute;
    var path = "/group-calls/" + roomId;
    localMute = true;
    if (!reachable) {
      syncMic();
      say(T.localOnly);
      return;
    }
    var request = muteRequest = new AbortController();
    var timer = setTimeout(function () { request.abort(); }, 8000);
    function finish() {
      clearTimeout(timer);
      if (muteRequest !== request) return;
      muteRequest = null;
      if (joined && stream) syncMic();
    }
    request.signal.addEventListener("abort", function () {
      finish();
      if (joined) say(T.localOnly);
    }, {once:true});
    syncMic();
    // Never replay a toggle after network loss. Read the room again on
    // the next explicit unmute, even if a late response reports success.
    function toggle() {
      return api(path + "/mute", {}, request.signal);
    }
    var change = target ? toggle() : getJson(path).then(function (state) {
      if (muteRequest !== request) return;
      render(state);
      if (muteRequest !== request || moderatorMute) return;
      var self = state.participants.find(function (p) { return p.username === me; });
      if (!self) throw new Error(T.error);
      return self.muted ? toggle() : {muted: false};
    });
    change.then(function (result) {
      if (muteRequest !== request || !result) return;
      stateSeq += 1;
      if (!target && !moderatorMute && result.muted === false) localMute = false;
      // The user must be able to mute again before the roster arrives.
      finish();
      refreshState();
    }).catch(function () {
      if (muteRequest === request) say(T.localOnly);
    }).finally(finish);
  });
  leaveBtn.addEventListener("click", function () {
    cleanup(true);
  });
  var endSheet = document.createElement("dialog");
  endSheet.className = "broadcast-sheet group-end-sheet";
  endSheet.setAttribute("aria-labelledby", "group-end-title");
  var heading = document.createElement("h2");
  heading.id = "group-end-title";
  heading.textContent = uk ? "Завершити дзвінок для всіх?" : "End the call for everyone?";
  var cancelEnd = document.createElement("button");
  cancelEnd.type = "button";
  cancelEnd.className = "btn btn-secondary";
  cancelEnd.textContent = uk ? "Скасувати" : "Cancel";
  var confirmEnd = document.createElement("button");
  confirmEnd.type = "button";
  confirmEnd.className = "btn btn-danger";
  confirmEnd.textContent = uk ? "Завершити для всіх" : "End for everyone";
  endSheet.append(heading, cancelEnd, confirmEnd);
  document.body.append(endSheet);
  endBtn.setAttribute("aria-haspopup", "dialog");
  cancelEnd.addEventListener("click", function () { endSheet.close(); });
  endBtn.addEventListener("click", function () {
    if (!joined || endBtn.hidden || endBtn.disabled) return;
    endSheet.showModal();
    cancelEnd.focus();
  });
  confirmEnd.addEventListener("click", function () {
    if (!endSheet.open) return;
    endSheet.close();
    if (!joined || !roomId || endBtn.hidden || endBtn.disabled) return;
    var current = generation;
    endBtn.disabled = true;
    var request = endRequest = new AbortController();
    var deadline = setTimeout(function () { request.abort(); }, 8000);
    endNotice = uk ? "Завершуємо дзвінок…" : "Ending call…";
    say(endNotice);
    api("/group-calls/" + roomId + "/end", {}, request.signal).then(function (result) {
      if (current !== generation) return;
      if (!result.ok || result.status !== "ended") throw new Error(T.error);
      roomId = null;
      cleanup(false);
      say(T.endedAll);
    }).catch(function (err) {
      if (current !== generation) return;
      // The server may have ended the room. Never replay this action.
      endBtn.disabled = false;
      endNotice = err.status ? err.message : (uk ?
        "Завершення не підтверджено. Перевірте стан дзвінка." :
        "Could not confirm the call ended. Check the call status.");
      say(endNotice);
    }).finally(function () {
      clearTimeout(deadline);
      if (endRequest === request) endRequest = null;
    });
  });
  window.addEventListener("pagehide", function (event) {
    if (event?.persisted && joined) return;
    if (joined && roomId && navigator.sendBeacon) {
      var body = new Blob([JSON.stringify({ csrf_token: csrf })],
                          { type: "application/json" });
      navigator.sendBeacon("/group-calls/" + roomId + "/leave", body);
    }
    cleanup(false);
  });
  if (roomId) refreshState();
})();
