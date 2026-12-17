/* Дзвінки 1-на-1: вибір пристроїв, демонстрація екрана й адаптивний бітрейт.
   Підключається окремим файлом перед calls.js; calls.js лише викликає
   bind() після створення peer і unbind() при завершенні. Без цього
   модуля дзвінок працює як раніше. Нічого не йде на сервер. */
(function (root) {
  "use strict";

  // Драбина якості відео: від найкращої до економної. scale — у скільки
  // разів зменшити роздільність; 0 = не торкатися.
  var TIERS = [
    { maxBitrate: 1500000, scale: 1, fps: 30 },
    { maxBitrate: 800000, scale: 1.5, fps: 30 },
    { maxBitrate: 400000, scale: 2, fps: 24 },
    { maxBitrate: 200000, scale: 3, fps: 15 }
  ];
  var DOWN_LOSS = 5, DOWN_RTT = 400, UP_LOSS = 1, UP_RTT = 200, UP_AFTER = 4;

  // Чиста функція: поточна сходинка + вимір мережі -> нова сходинка.
  // Гірше — одразу на крок униз; краще — лише після UP_AFTER хороших
  // вимірів поспіль, щоб не гойдатися на межі.
  function nextTier(state, sample) {
    var tier = state.tier, good = state.good || 0;
    var bad = sample.loss >= DOWN_LOSS || sample.rtt >= DOWN_RTT;
    var fine = sample.loss < UP_LOSS && sample.rtt < UP_RTT;
    if (bad) {
      return { tier: Math.min(TIERS.length - 1, tier + 1), good: 0 };
    }
    if (fine) {
      good += 1;
      if (good >= UP_AFTER && tier > 0) return { tier: tier - 1, good: 0 };
      return { tier: tier, good: good };
    }
    return { tier: tier, good: 0 };
  }

  // Вимір із RTCStatsReport: втрати (%) і RTT (мс) за звітом співрозмовника.
  function readSample(report) {
    var loss = null, rtt = null;
    report.forEach(function (s) {
      if (s.type === "remote-inbound-rtp" && (s.kind || s.mediaType) === "video") {
        if (typeof s.fractionLost === "number") loss = s.fractionLost * 100;
        if (typeof s.roundTripTime === "number") rtt = s.roundTripTime * 1000;
      }
      if (s.type === "candidate-pair" && s.state === "succeeded" && s.nominated &&
          rtt === null && typeof s.currentRoundTripTime === "number") {
        rtt = s.currentRoundTripTime * 1000;
      }
    });
    if (loss === null && rtt === null) return null;
    return { loss: loss || 0, rtt: rtt || 0 };
  }

  var api = { TIERS: TIERS, nextTier: nextTier, readSample: readSample };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (!root || !root.document) return;

  var uk = root.document.documentElement.lang === "uk";
  var T = uk ? {
    settings: "Пристрої", mic: "Мікрофон", cam: "Камера", spk: "Динамік",
    share: "Показати екран", stop: "Зупинити показ", def: "За замовчуванням",
    micFail: "Не вдалося перемкнути мікрофон.", camFail: "Не вдалося перемкнути камеру.",
    shareFail: "Не вдалося почати показ екрана.", sharing: "Ви показуєте екран.",
    shareStopped: "Показ екрана зупинено."
  } : {
    settings: "Devices", mic: "Microphone", cam: "Camera", spk: "Speaker",
    share: "Share screen", stop: "Stop sharing", def: "Default",
    micFail: "Could not switch the microphone.", camFail: "Could not switch the camera.",
    shareFail: "Could not start screen sharing.", sharing: "You are sharing your screen.",
    shareStopped: "Screen sharing stopped."
  };
  var AUDIO = { echoCancellation: true, noiseSuppression: true, autoGainControl: true };
  var md = root.navigator && root.navigator.mediaDevices;
  var session = null;

  function sender(pc, kind) {
    return pc.getSenders().filter(function (s) { return s.track && s.track.kind === kind; })[0] ||
      null;
  }

  // Попередній перегляд — лише косметика: його збій не має ламати дзвінок.
  function preview(el, source) {
    if (!el) return;
    try { el.srcObject = source; } catch (e) {}
  }

  function applyTier(pc, index) {
    var s = sender(pc, "video");
    if (!s || !s.getParameters) return Promise.resolve();
    var params = s.getParameters();
    if (!params.encodings || !params.encodings.length) return Promise.resolve();
    var t = TIERS[index];
    params.encodings[0].maxBitrate = t.maxBitrate;
    params.encodings[0].maxFramerate = t.fps;
    if (!session || !session.screen) params.encodings[0].scaleResolutionDownBy = t.scale;
    return s.setParameters(params).catch(function () {});
  }

  function bind(options) {
    unbind();
    if (!options || !options.pc || !options.stream) return;
    var pc = options.pc, stream = options.stream, card = options.card;
    var say = options.say || function () {};
    var s = session = { pc: pc, stream: stream, timers: [], cleanups: [], screen: null,
      state: { tier: 0, good: 0 } };
    var conn = root.navigator.connection;
    if (conn && conn.saveData) s.state.tier = 2; // економія трафіку з першої секунди

    // --- адаптивний бітрейт ---
    function tick() {
      if (session !== s || pc.connectionState !== "connected") return;
      pc.getStats().then(function (report) {
        if (session !== s) return;
        var sample = readSample(report);
        if (!sample) return;
        var next = nextTier(s.state, sample);
        var changed = next.tier !== s.state.tier;
        s.state = next;
        if (changed) applyTier(pc, next.tier);
      }).catch(function () {});
    }
    s.timers.push(setInterval(tick, 3000));
    if (s.state.tier) applyTier(pc, s.state.tier);

    // --- панель пристроїв ---
    var hangup = root.document.getElementById("call-hangup");
    if (!hangup || !md || !md.enumerateDevices) return;
    var panel = root.document.createElement("details");
    panel.className = "call-settings";
    var summary = root.document.createElement("summary");
    summary.textContent = T.settings;
    panel.appendChild(summary);
    s.panel = panel;
    hangup.parentNode.insertBefore(panel, hangup);

    function field(kind, label) {
      var wrap = root.document.createElement("label");
      wrap.textContent = label + " ";
      var select = root.document.createElement("select");
      select.dataset.callDevice = kind;
      wrap.appendChild(select);
      panel.appendChild(wrap);
      return select;
    }
    var mic = field("audioinput", T.mic);
    var cam = options.mode === "video" ? field("videoinput", T.cam) : null;
    var spk = field("audiooutput", T.spk);
    var remote = root.document.getElementById("call-remote");
    if (!remote || !remote.setSinkId) spk.parentNode.hidden = true;

    function fill(select, devices, kind, current) {
      select.textContent = "";
      var list = devices.filter(function (d) { return d.kind === kind; });
      list.forEach(function (d, i) {
        var o = root.document.createElement("option");
        o.value = d.deviceId;
        o.textContent = d.label || (T.def + " " + (i + 1));
        if (d.deviceId === current) o.selected = true;
        select.appendChild(o);
      });
      var unsupported = kind === "audiooutput" && (!remote || !remote.setSinkId);
      select.parentNode.hidden = unsupported || list.length < 2;
    }
    function currentId(track) {
      var st = track && track.getSettings ? track.getSettings() : {};
      return st.deviceId || "";
    }
    function refresh() {
      md.enumerateDevices().then(function (devices) {
        if (session !== s) return;
        fill(mic, devices, "audioinput", currentId(stream.getAudioTracks()[0]));
        if (cam) fill(cam, devices, "videoinput", currentId(stream.getVideoTracks()[0]));
        fill(spk, devices, "audiooutput", remote && remote.sinkId || "");
      }).catch(function () {});
    }
    refresh();
    md.addEventListener && md.addEventListener("devicechange", refresh);
    s.cleanups.push(function () {
      md.removeEventListener && md.removeEventListener("devicechange", refresh);
    });

    function swap(kind, constraints, failText) {
      return md.getUserMedia(constraints).then(function (fresh) {
        var track = fresh.getTracks()[0];
        if (session !== s) { track.stop(); return; }
        var snd = sender(pc, kind);
        var old = snd && snd.track;
        track.enabled = old ? old.enabled : true; // вимкнений мікрофон лишається вимкненим
        return (snd ? snd.replaceTrack(track) : Promise.reject(new Error("no sender")))
          .then(function () {
            if (old) { stream.removeTrack(old); old.stop(); }
            stream.addTrack(track);
          }).catch(function (e) { track.stop(); throw e; });
      }).catch(function () { say(failText); refresh(); });
    }
    mic.addEventListener("change", function () {
      swap("audio", { audio: Object.assign({ deviceId: { exact: mic.value } }, AUDIO),
        video: false }, T.micFail);
    });
    if (cam) cam.addEventListener("change", function () {
      if (s.screen) return;
      swap("video", { audio: false, video: { deviceId: { exact: cam.value } } }, T.camFail);
    });
    spk.addEventListener("change", function () {
      if (remote && remote.setSinkId) remote.setSinkId(spk.value).catch(function () { refresh(); });
    });

    // --- демонстрація екрана (лише у відеодзвінку, без перепогодження) ---
    if (options.mode === "video" && md.getDisplayMedia && sender(pc, "video")) {
      var share = root.document.createElement("button");
      share.type = "button";
      share.className = "btn btn-secondary call-share";
      share.textContent = T.share;
      share.setAttribute("aria-pressed", "false");
      panel.appendChild(share);
      var local = root.document.getElementById("call-local");

      var stopShare = function () {
        if (!s.screen) return Promise.resolve();
        var shown = s.screen, camera = shown.camera;
        s.screen = null;
        shown.track.onended = null;
        shown.track.stop();
        share.textContent = T.share;
        share.setAttribute("aria-pressed", "false");
        var snd = sender(pc, "video");
        var back = camera && camera.readyState === "live" ? Promise.resolve(camera) :
          md.getUserMedia({ audio: false, video: { facingMode: "user" } })
            .then(function (st) { return st.getVideoTracks()[0]; });
        return back.then(function (track) {
          if (session !== s) { track.stop(); return; }
          return snd.replaceTrack(track).then(function () {
            stream.getVideoTracks().forEach(function (t) { stream.removeTrack(t); });
            stream.addTrack(track);
            preview(local, stream);
            applyTier(pc, s.state.tier);
            say(T.shareStopped);
          });
        }).catch(function () { say(T.camFail); });
      };
      s.cleanups.push(function () {
        if (s.screen) { s.screen.track.onended = null; s.screen.track.stop(); s.screen = null; }
      });
      share.addEventListener("click", function () {
        if (s.screen) { stopShare(); return; }
        md.getDisplayMedia({ video: { frameRate: { max: 15 } }, audio: false })
          .then(function (display) {
            var track = display.getVideoTracks()[0];
            if (session !== s) { track.stop(); return; }
            if ("contentHint" in track) track.contentHint = "detail";
            var snd = sender(pc, "video");
            var camera = snd.track;
            return snd.replaceTrack(track).then(function () {
              s.screen = { track: track, camera: camera };
              track.onended = stopShare; // користувач натиснув «Зупинити» у браузері
              share.textContent = T.stop;
              share.setAttribute("aria-pressed", "true");
              preview(local, display);
              var params = snd.getParameters();
              if (params.encodings && params.encodings.length) {
                params.degradationPreference = "maintain-resolution";
                params.encodings[0].scaleResolutionDownBy = 1;
                snd.setParameters(params).catch(function () {});
              }
              say(T.sharing);
            });
          }).catch(function (e) {
            if (e && e.name === "NotAllowedError") return; // людина скасувала вибір
            say(T.shareFail);
          });
      });
    }
  }

  function unbind() {
    var s = session;
    if (!s) return;
    session = null;
    s.timers.forEach(clearInterval);
    s.cleanups.forEach(function (fn) { try { fn(); } catch (e) {} });
    if (s.panel && s.panel.parentNode) s.panel.parentNode.removeChild(s.panel);
  }

  api.bind = bind;
  api.unbind = unbind;
  root.orysaCallExtras = api;
})(typeof window !== "undefined" ? window : this);
