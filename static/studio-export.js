// Експорт монтажу автора на пристрої: відео + фільтр + текст поверх
// записуються у вертикальний WebM без водяного знака. Нічого не
// надсилається на сервер; оригінал і монтаж лишаються у автора.
(function () {
  "use strict";
  var T = document.documentElement.lang === "uk" ? {
    noExport: "Цей браузер не вміє експортувати відео.",
    noRecord: "Цей браузер не підтримує запис відео.",
    done: "Відео експортовано без водяного знака ✓",
    exporting: "Експортуємо на пристрої… 🎬",
    playFailed: "Не вдалося відтворити відео для експорту.",
  } : {
    noExport: "This browser cannot export video.",
    noRecord: "This browser does not support video recording.",
    done: "Video exported without a watermark ✓",
    exporting: "Exporting on your device… 🎬",
    playFailed: "Could not play the video for export.",
  };
  var FILTERS = {
    none: "none",
    dawn: "sepia(0.35) saturate(1.25) hue-rotate(-8deg) brightness(1.05)",
    plum: "sepia(0.2) saturate(1.1) hue-rotate(18deg) brightness(0.96)",
    warm: "sepia(0.45) saturate(1.15) brightness(1.03)",
    mono: "grayscale(1) contrast(1.08)"
  };
  document.querySelectorAll("[data-testid='studio-export']").forEach(
    function (button) {
      button.addEventListener("click", function () {
        var box = button.closest(".studio-export");
        var video = box && box.querySelector(".studio-export-source");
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
          button.disabled = false;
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
        button.disabled = true;
        say(T.exporting);
        video.muted = false;
        video.playbackRate = speed;
        video.currentTime = trimStart;
        video.play().then(function () {
          recorder.start(250);
          requestAnimationFrame(draw);
        }).catch(function () {
          button.disabled = false;
          say(T.playFailed);
        });
      });
    });
})();
