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
    let active = null, micOn = false;

    const control = button("live-camera", start, () => {
      ctx.cancelWatching?.();
      active ? finish() : begin();
    });
    const replay = button("live-playback", tr("Відтворити відео", "Play video"), play);
    replay.hidden = true;
    const sound = button("live-sound", "", async () => {
      const session = active;
      if (!session?.ready || sound.disabled) return;
      sound.disabled = true;
      try {
        if (publishing) {
          const pub = await session.room.localParticipant.setMicrophoneEnabled(!micOn);
          if (active !== session) return pub?.track?.stop();
          micOn = !micOn;
        } else if (audio.paused) await audio.play();
        else audio.pause();
      } catch {
        if (active === session) notify(publishing
          ? tr("Мікрофон недоступний.", "Microphone unavailable.") : failure);
      } finally {
        if (active === session) {
          sound.disabled = false;
          updateSound();
        }
      }
    });
    tools.append(control, replay, sound);
    stage.append(video, audio, tools);
    audio.addEventListener("pause", updateSound);
    audio.addEventListener("playing", updateSound);
    video.addEventListener("playing", () => { replay.hidden = true; });

    async function play() {
      const stream = video.srcObject;
      if (!stream || document.hidden) return;
      try { await video.play(); }
      catch {
        if (video.srcObject === stream && video.paused && !document.hidden) replay.hidden = false;
      }
    }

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

    function attach(session, track) {
      if (active !== session) return;
      const kind = track.kind;
      const media = kind === "video" ? video : kind === "audio" && !publishing ? audio : null;
      if (!media || session[kind] === track) return;
      session[kind]?.detach(media);
      session[kind] = track;
      track.attach(media);
      if (media === video) {
        stage.toggleAttribute("data-video-active", true);
        video.hidden = false;
        play();
      } else {
        audio.play().catch(updateSound);
      }
      ui();
    }

    function ui() {
      control.textContent = !active ? start : active.ready ? stop : tr("Скасувати", "Cancel");
      control.setAttribute("aria-pressed", String(!!active));
      sound.hidden = !active?.ready || (!publishing && !active.audio);
      updateSound();
    }

    async function begin() {
      if (active || document.hidden) return;
      const session = active = {controller:new AbortController()};
      ui();
      try {
        const reply = await postJson("/live/" + liveId + "/token", {}, session.controller.signal);
        if (active !== session) return;
        if (!reply.token || !reply.url || !!reply.publish !== publishing) throw new Error(failure);
        const next = session.room = new LK.Room({adaptiveStream: true, dynacast: true});
        next.on(LK.RoomEvent.TrackSubscribed, track => {
          if (!publishing) attach(session, track);
        });
        next.on(LK.RoomEvent.TrackUnsubscribed, track => {
          if (active !== session || session[track.kind] !== track) return;
          session[track.kind] = null;
          track.detach(track.kind === "video" ? video : audio);
          if (track.kind === "video") {
            video.hidden = replay.hidden = true;
            stage.removeAttribute("data-video-active");
          }
          ui();
        });
        next.on(LK.RoomEvent.Disconnected, () => {
          if (active === session) finish(false);
        });
        await next.connect(reply.url, reply.token);
        if (active !== session) return disconnect(next);
        if (publishing) {
          const pub = await next.localParticipant.setCameraEnabled(true);
          // A browser permission prompt can resolve after pagehide or Cancel.
          const track = pub?.track || next.localParticipant.getTrackPublication(LK.Track.Source.Camera)?.track;
          if (active !== session) {
            track?.stop();
            return disconnect(next);
          }
          if (!track) throw new Error(failure);
          attach(session, track);
        } else {
          for (const participant of next.remoteParticipants.values()) {
            for (const pub of participant.trackPublications.values()) {
              if (pub.track) attach(session, pub.track);
            }
          }
        }
        session.ready = true;
        ui();
      } catch (error) {
        if (active !== session) return;
        finish();
        notify(publishing ? cameraError(error, failure) : failure);
      }
    }

    async function disconnect(room) {
      try { await room.disconnect(); } catch { /* already disconnected */ }
    }

    function finish(close = true) {
      const session = active;
      if (!session) return;
      active = null;
      session.controller.abort();
      session.video?.detach(video);
      session.audio?.detach(audio);
      if (publishing) session.video?.stop();
      if (close && session.room) disconnect(session.room);
      video.pause();
      audio.pause();
      video.srcObject = audio.srcObject = null;
      video.hidden = replay.hidden = true;
      stage.removeAttribute("data-video-active");
      sound.disabled = micOn = false;
      ui();
    }

    setStop(finish);
    window.addEventListener("pagehide", () => finish());
    document.addEventListener("visibilitychange", () => {
      if (publishing && document.hidden) finish();
      else if (!document.hidden && video.paused && replay.hidden) play();
    });
    ui();
    if ((publishing ? ctx.startFromPreview : ctx.watchOnEntry) && !document.hidden) await begin();
  }
  window.orysaLiveSfu = {setup};
})();
