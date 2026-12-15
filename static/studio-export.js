// Експорт монтажу автора на пристрої: відео + фільтр + текст поверх
// записуються у вертикальний WebM без водяного знака. Нічого не
// надсилається на сервер; оригінал і монтаж лишаються у автора.
(function () {
  "use strict";
  var T = document.documentElement.lang === "uk" ? {
    preview: "Перегляд субтитрів на оригіналі", time: "Час ",
    download: "Завантажити субтитри VTT", full: "Для таймкоду бракує місця в полі.",
    unreadable: "Відео не відтворюється. Субтитри можна редагувати й завантажувати.",
    ignored: "Текст до першого таймкоду не потрапить у субтитри.",
    hint: "Виберіть рядок і натисніть «Час», щоб задати його початок на оригіналі.",
    noExport: "Цей браузер не вміє експортувати відео.",
    noRecord: "Цей браузер не підтримує запис відео.",
    done: "Відео експортовано без водяного знака ✓",
    exporting: "Експортуємо на пристрої… 🎬",
    playFailed: "Не вдалося відтворити відео для експорту.",
  } : {
    preview: "Caption preview on original video", time: "Time ",
    download: "Download VTT captions", full: "Not enough space for a timestamp.",
    unreadable: "Video unavailable. You can still edit and download captions.",
    ignored: "Text before the first timestamp will be omitted.",
    hint: "Select a line and press Time to set its start on the original video.",
    noExport: "This browser cannot export video.",
    noRecord: "This browser does not support video recording.",
    done: "Video exported without a watermark ✓",
    exporting: "Exporting on your device… 🎬",
    playFailed: "Could not play the video for export.",
  };
  // Match captions_to_vtt, including continuations and implicit cue ends.
  function captionCues(value) {
    const cues = [], plain = [];
    for (const raw of value.split(/\r?\n/)) {
      const line = raw.trim().replaceAll("-->", "->");
      if (!line) continue;
      const m = line.match(/^\[(\d{1,2}):([0-5]\d)(?:\s*-\s*(\d{1,2}):([0-5]\d))?\]\s*(.*)$/);
      if (m) {
        cues.push({start: m[1] * 60 + Number(m[2]),
          end: m[3] ? m[3] * 60 + Number(m[4]) : 0, text: m[5]});
      } else if (cues.length) {
        cues[cues.length - 1].text += "\n" + line;
      } else plain.push(line);
    }
    if (!cues.length && plain.length) return {cues: [{start: 0, end: 600, text: plain.join("\n")}], ignored: false};
    cues.sort((a, b) => a.start - b.start);
    cues.forEach((cue, i) => {
      if (cue.end <= cue.start) {
        cue.end = cues[i + 1] ? Math.max(cue.start + 1, cues[i + 1].start) : cue.start + 4;
      }
    });
    return {cues, ignored: plain.length > 0};
  }

  const pad = n => String(n).padStart(2, "0");
  const clock = n => pad(Math.floor(n / 60)) + ":" + pad(Math.floor(n % 60));
  const stamp = n => pad(Math.floor(n / 3600)) + ":" + clock(n % 3600) + ".000";

  function setupCaptions(video) {
    const form = video.closest(".card")?.querySelector('form[action^="/studio/edit/"]');
    if (!form || !form.elements.captions || !form.elements.captions_en) return;
    const fields = [form.elements.captions, form.elements.captions_en];
    const panel = document.createElement("div");
    panel.className = "caption-panel";
    fields[0].closest("label").before(panel);
    video.controls = true;
    video.removeAttribute("aria-hidden");
    video.setAttribute("aria-label", T.preview);
    panel.append(video);
    const bar = document.createElement("div");
    bar.className = "caption-bar";
    panel.append(bar);
    function action(label, handler) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = label;
      btn.addEventListener("click", handler);
      bar.append(btn);
      return btn;
    }
    let active = 0, cues = [];
    const track = window.VTTCue && video.addTextTrack("captions", T.preview);
    const tabs = fields.map((field, i) => {
      field.addEventListener("focus", () => select(i));
      field.addEventListener("input", () => select(i));
      return action(i ? "EN" : "UA", () => select(i));
    });
    const insert = action("", () => {
      const field = fields[active];
      const pos = field.selectionStart;
      const start = field.value.slice(0, pos).lastIndexOf("\n") + 1;
      const line = field.value.slice(start).split("\n", 1)[0];
      const prefix = line.match(/^\s*\[\d{1,2}:[0-5]\d(\s*-\s*\d{1,2}:[0-5]\d)?\]\s*/);
      const end = start + (prefix ? prefix[0].length : 0);
      const value = "[" + clock(video.currentTime) + (prefix?.[1] || "") + "] ";
      if (field.value.length + value.length - (end - start) > field.maxLength) {
        note.textContent = T.full;
        return;
      }
      video.pause();
      field.setRangeText(value, start, end, "end");
      field.focus();
      field.dispatchEvent(new Event("input", {bubbles: true}));
    });
    const save = action("↓ VTT", () => {
      const lines = ["WEBVTT", ""];
      for (const c of cues) lines.push(stamp(c.start) + " --> " + stamp(c.end), c.text, "");
      const url = URL.createObjectURL(new Blob([lines.join("\n")], {type: "text/vtt;charset=utf-8"}));
      const link = document.createElement("a");
      link.href = url;
      link.download = "orysa-" + (active ? "en" : "uk") + ".vtt";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    });
    save.setAttribute("aria-label", T.download);
    const note = document.createElement("small");
    note.setAttribute("role", "status");
    panel.append(note);
    function select(i) {
      active = i;
      tabs.forEach((tab, j) => tab.setAttribute("aria-pressed", String(i === j)));
      const result = captionCues(fields[i].value);
      cues = result.cues;
      save.disabled = !cues.length;
      note.textContent = video.error ? T.unreadable : (result.ignored ? T.ignored : T.hint);
      if (track) {
        track.mode = "showing";
        while (track.cues.length) track.removeCue(track.cues[0]);
        for (const c of cues) track.addCue(new VTTCue(c.start, c.end, c.text));
      }
    }
    function sync() {
      insert.textContent = T.time + clock(video.currentTime);
      insert.disabled = !!video.error || !video.controls || video.readyState < 1 || video.currentTime >= 6000;
    }
    for (const event of ["loadedmetadata", "timeupdate", "emptied", "controlschange"]) {
      video.addEventListener(event, sync);
    }
    video.addEventListener("error", () => { note.textContent = T.unreadable; sync(); });
    select(0);
    sync();
  }

  var FILTERS = {
    none: "none",
    dawn: "sepia(0.35) saturate(1.25) hue-rotate(-8deg) brightness(1.05)",
    plum: "sepia(0.2) saturate(1.1) hue-rotate(18deg) brightness(0.96)",
    warm: "sepia(0.45) saturate(1.15) brightness(1.03)",
    mono: "grayscale(1) contrast(1.08)"
  };
  document.querySelectorAll("[data-testid='studio-export']").forEach(
    function (button) {
      const box = button.closest(".studio-export");
      const video = box && box.querySelector(".studio-export-source");
      if (video) setupCaptions(video);
      function exporting(busy) {
        button.disabled = busy;
        video.controls = !busy;
        video.dispatchEvent(new Event("controlschange"));
      }
      button.addEventListener("click", function () {
        var status = box && box.querySelector("[data-export-status]");
        function say(text) { if (status) status.textContent = text; }
        if (!video || typeof MediaRecorder === "undefined" ||
            !document.createElement("canvas").captureStream) {
          say(T.noExport);
          return;
        }
        var mime = ["video/webm;codecs=vp9", "video/webm;codecs=vp8",
                    "video/webm", "video/mp4"].find(function (m) {
          return MediaRecorder.isTypeSupported(m);
        });
        if (!mime) { say(T.noRecord); return; }
        var trimStart = parseFloat(video.dataset.trimStart || "0") || 0;
        var trimEnd = parseFloat(video.dataset.trimEnd || "0") || 0;
        var speed = parseFloat(video.dataset.speed || "1") || 1;
        var text = video.dataset.text || "";
        var out = document.createElement("canvas");
        out.width = 720; out.height = 1280;
        var ctx = out.getContext("2d");
        var stream = out.captureStream(30);
        // Звук оригіналу, якщо браузер віддає його з відеоелемента.
        try {
          var vs = video.captureStream && video.captureStream();
          if (vs) vs.getAudioTracks().forEach(function (t) {
            stream.addTrack(t);
          });
        } catch (e) { /* експорт лишиться без звуку, чесно скажемо */ }
        var recorder = new MediaRecorder(stream,
          { mimeType: mime, videoBitsPerSecond: 3000000 });
        var chunks = [];
        recorder.ondataavailable = function (e) {
          if (e.data.size) chunks.push(e.data);
        };
        recorder.onstop = function () {
          video.pause();
          var blob = new Blob(chunks, { type: mime.split(";")[0] });
          var link = document.createElement("a");
          link.href = URL.createObjectURL(blob);
          link.download = mime.startsWith("video/mp4")
            ? "orysa-export.mp4" : "orysa-export.webm";
          link.click();
          setTimeout(function () { URL.revokeObjectURL(link.href); }, 4000);
          exporting(false);
          say(T.done);
        };
        function draw() {
          ctx.fillStyle = "#12101A";
          ctx.fillRect(0, 0, 720, 1280);
          if (video.videoWidth) {
            var scale = Math.max(720 / video.videoWidth,
                                 1280 / video.videoHeight);
            var w = video.videoWidth * scale;
            var h = video.videoHeight * scale;
            ctx.filter = FILTERS[video.dataset.filter] || "none";
            try {
              ctx.drawImage(video, (720 - w) / 2, (1280 - h) / 2, w, h);
            } catch (e) { /* кадр лишиться фоном */ }
            ctx.filter = "none";
          }
          if (text) {
            ctx.font = "600 44px system-ui, sans-serif";
            ctx.textAlign = "center";
            ctx.shadowColor = "rgba(0,0,0,0.65)";
            ctx.shadowBlur = 12;
            ctx.fillStyle = "#FAF6F0";
            ctx.fillText(text, 360, 1180, 660);
            ctx.shadowBlur = 0;
          }
          var end = trimEnd > trimStart ? trimEnd
            : (isFinite(video.duration) ? video.duration : 0);
          if (!video.ended && (!end || video.currentTime < end)) {
            requestAnimationFrame(draw);
          } else if (recorder.state === "recording") {
            recorder.stop();
          }
        }
        exporting(true);
        say(T.exporting);
        video.muted = false;
        video.playbackRate = speed;
        video.currentTime = trimStart;
        video.play().then(function () {
          recorder.start(250);
          requestAnimationFrame(draw);
        }).catch(function () {
          exporting(false);
          say(T.playFailed);
        });
      });
    });
})();
