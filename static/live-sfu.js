// Orysa Live over LiveKit (SFU): the host publishes once, any number of
// viewers subscribe. Loaded by live-room.js only when the server marks the
// room data-sfu="1"; without LiveKit the direct WebRTC path stays in charge.
(() => {
  async function setup(ctx) {
    const {stage, publishing, liveId, tr, el, button, notify, postJson, setStop, cameraError} = ctx;
    const LK = window.LivekitClient;
    if (!LK) throw new Error("livekit-client missing");
    const start = publishing ? tr("Увімкнути камеру", "Start camera") : tr("Дивитися відео", "Watch video");
    const stop = publishing ? tr("Вимкнути камеру", "Stop camera") : tr("Закрити відео", "Close video");
    const failure = tr("Відео недоступне. Спробуйте ще раз.", "Video unavailable. Try again.");
    const video = el("video", "live-video");
    video.muted = video.autoplay = video.playsInline = true;
    video.hidden = true;
    const audio = el("audio", "");
    const tools = el("div", "live-tools");
    let room = null, busy = false, micOn = false;

    const control = button("live-camera", start, () => {
      ctx.cancelWatching?.();
      room ? finish() : begin();
    });
    control.setAttribute("aria-pressed", "false");
    const sound = button("live-sound", "", async () => {
      if (!room) return;
      if (publishing) {
        micOn = !micOn;
        try { await room.localParticipant.setMicrophoneEnabled(micOn); }
        catch { micOn = false; notify(tr("Мікрофон недоступний.", "Microphone unavailable.")); }
      } else if (audio.paused) {
        try { await audio.play(); } catch { notify(failure); }
      } else audio.pause();
      updateSound();
    });
    sound.hidden = true;
    tools.append(control, sound);
    stage.append(video, audio, tools);

    function updateSound() {
      const on = publishing ? micOn : !audio.paused;
      const label = publishing
        ? (on ? tr("Вимкнути мікрофон", "Mute microphone") : tr("Увімкнути мікрофон", "Turn on microphone"))
        : (on ? tr("Вимкнути звук", "Mute sound") : tr("Увімкнути звук", "Unmute sound"));
      sound.setAttribute("aria-label", label);
      sound.title = label;
      sound.textContent = on ? "\u{1F50A}" : "\u{1F507}";
      sound.setAttribute("aria-pressed", String(on));
    }

    function attach(track) {
      if (track.kind === "video") {
        track.attach(video);
        video.hidden = false;
        video.play().catch(() => {});
      } else if (track.kind === "audio" && !publishing) {
        track.attach(audio);
        audio.play().then(updateSound, () => { sound.hidden = false; updateSound(); });
      }
    }

    function ui(on) {
      control.textContent = on ? stop : start;
      control.setAttribute("aria-pressed", String(on));
      sound.hidden = !on;
      if (!on) {
        video.srcObject = null;
        audio.srcObject = null;
        video.hidden = true;
        micOn = false;
      }
      updateSound();
    }

    async function begin() {
      if (busy || room) return;
      busy = true;
      control.disabled = true;
      let next;
      try {
        const reply = await postJson("/live/" + liveId + "/token", {});
        if (!reply.token || !reply.url) throw new Error(failure);
        if (!!reply.publish !== publishing) throw new Error(failure);
        next = new LK.Room({adaptiveStream: true, dynacast: true});
        next.on(LK.RoomEvent.TrackSubscribed, track => attach(track));
        next.on(LK.RoomEvent.TrackUnsubscribed, track => {
          track.detach();
          if (track.kind === "video") video.hidden = true;
        });
        next.on(LK.RoomEvent.Disconnected, () => {
          if (room === next) { room = null; ui(false); }
        });
        await next.connect(reply.url, reply.token);
        room = next;
        if (publishing) {
          await next.localParticipant.setCameraEnabled(true);
          const pub = next.localParticipant.getTrackPublication(LK.Track.Source.Camera);
          if (pub?.track) attach(pub.track);
        } else {
          for (const participant of next.remoteParticipants.values()) {
            for (const pub of participant.trackPublications.values()) {
              if (pub.track) attach(pub.track);
            }
          }
        }
        ui(true);
      } catch (error) {
        next?.disconnect();
        room = null;
        ui(false);
        notify(publishing ? cameraError(error, failure) : failure);
      } finally {
        busy = false;
        control.disabled = false;
      }
    }

    function finish() {
      const old = room;
      room = null;
      old?.disconnect();
      ui(false);
    }

    setStop(finish);
    window.addEventListener("pagehide", finish);
    ui(false);
    if ((publishing ? ctx.startFromPreview : ctx.watchOnEntry) && !document.hidden) await begin();
  }
  window.orysaLiveSfu = {setup};
})();
