// Orysa Live over LiveKit (SFU): the host publishes once, any number of
// viewers subscribe, up to three invited guests publish too. Loaded by
// live-room.js only when the server marks the room data-sfu="1"; without
// LiveKit the direct WebRTC path stays in charge.
(() => {
  async function setup(ctx) {
    const {stage, isHost, host, liveId, tr, el, button, notify, postJson, setStop} = ctx;
    const LK = window.LivekitClient;
    if (!LK) throw new Error("livekit-client missing");
    const failure = tr("Відео недоступне. Спробуйте ще раз.", "Video unavailable. Try again.");
    const video = el("video", "live-video");       // main picture: the host
    video.muted = video.autoplay = video.playsInline = true;
    video.hidden = true;
    const guestsBox = el("div", "live-guests");     // one tile per guest
    const audios = new Set();
    const tools = el("div", "live-tools");
    let room = null, busy = false, micOn = false, guestMode = false;
    const publishing = () => isHost || guestMode;

    const control = button("live-camera", "", () => (room ? finish() : begin()));
    const sound = button("live-sound", "", async () => {
      if (!room) return;
      if (publishing()) {
        micOn = !micOn;
        try { await room.localParticipant.setMicrophoneEnabled(micOn); }
        catch { micOn = false; notify(tr("Мікрофон недоступний.", "Microphone unavailable.")); }
      } else {
        const muted = [...audios].some(a => !a.muted);
        audios.forEach(a => { a.muted = muted; if (!muted) a.play().catch(() => {}); });
      }
      updateSound();
    });
    const guestBtn = button("live-guest", "", async () => {
      guestBtn.disabled = true;
      try {
        if (guestMode) {                       // guest leaves on their own
          await postJson("/live/" + liveId + "/guest", {action: "leave"});
          finish();
          guestMode = false;
          guestBtn.hidden = true;
        } else {
          await postJson("/live/" + liveId + "/guest", {action: "accept"});
          finish();
          guestMode = true;
          await begin();
        }
      } catch (error) { notify(error.message); }
      finally { guestBtn.disabled = false; label(); }
    });
    guestBtn.hidden = true;
    sound.hidden = true;
    tools.append(control, sound, guestBtn);
    stage.append(video, guestsBox, tools);

    function label() {
      const on = !!room;
      const start = publishing() ? tr("Увімкнути камеру", "Start camera") : tr("Дивитися відео", "Watch video");
      const stop = publishing() ? tr("Вимкнути камеру", "Stop camera") : tr("Закрити відео", "Close video");
      control.textContent = on ? stop : start;
      control.setAttribute("aria-pressed", String(on));
      guestBtn.textContent = guestMode ? tr("Вийти з гостей", "Leave as guest")
                                       : tr("Приєднатися як гість", "Join as guest");
    }
    function updateSound() {
      const on = publishing() ? micOn : [...audios].some(a => !a.muted);
      const text = publishing()
        ? (on ? tr("Вимкнути мікрофон", "Mute microphone") : tr("Увімкнути мікрофон", "Turn on microphone"))
        : (on ? tr("Вимкнути звук", "Mute sound") : tr("Увімкнути звук", "Unmute sound"));
      sound.setAttribute("aria-label", text);
      sound.title = text;
      sound.textContent = on ? "\u{1F50A}" : "\u{1F507}";
      sound.setAttribute("aria-pressed", String(on));
    }

    const tiles = new Map();                        // track sid -> <video>
    function attach(track, participant) {
      if (track.kind === "video") {
        if (participant?.identity === host || (isHost && !participant)) {
          track.attach(video);
          video.hidden = false;
          video.play().catch(() => {});
        } else if (!tiles.has(track.sid)) {
          const tile = el("video", "live-guest-video");
          tile.muted = tile.autoplay = tile.playsInline = true;
          tile.setAttribute("aria-label", participant?.name || participant?.identity || "");
          track.attach(tile);
          tiles.set(track.sid, tile);
          guestsBox.append(tile);
        }
      } else if (track.kind === "audio" && participant && !participant.isLocal) {
        const node = track.attach();
        node.muted = false;
        audios.add(node);
        document.body.append(node);
        node.play().then(updateSound, () => { sound.hidden = false; updateSound(); });
      }
    }
    function detach(track) {
      track.detach().forEach(node => {
        audios.delete(node);
        if (node === video) video.hidden = true;
        else node.remove();
      });
      const tile = tiles.get(track.sid);
      if (tile) { tile.remove(); tiles.delete(track.sid); }
    }

    function ui(on) {
      sound.hidden = !on;
      if (!on) {
        video.srcObject = null;
        video.hidden = true;
        micOn = false;
        tiles.forEach(tile => tile.remove());
        tiles.clear();
        audios.forEach(node => node.remove());
        audios.clear();
      }
      label();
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
        if (!!reply.publish !== publishing()) throw new Error(failure);
        next = new LK.Room({adaptiveStream: true, dynacast: true});
        next.on(LK.RoomEvent.TrackSubscribed, (track, _pub, participant) => attach(track, participant));
        next.on(LK.RoomEvent.TrackUnsubscribed, track => detach(track));
        next.on(LK.RoomEvent.Disconnected, () => {
          if (room === next) { room = null; ui(false); }
        });
        await next.connect(reply.url, reply.token);
        room = next;
        for (const participant of next.remoteParticipants.values()) {
          for (const pub of participant.trackPublications.values()) {
            if (pub.track) attach(pub.track, participant);
          }
        }
        if (publishing()) {
          await next.localParticipant.setCameraEnabled(true);
          const pub = next.localParticipant.getTrackPublication(LK.Track.Source.Camera);
          if (isHost && pub?.track) attach(pub.track, null);
          else if (pub?.track) {
            // guests see themselves in a small tile too
            const tile = el("video", "live-guest-video");
            tile.muted = tile.autoplay = tile.playsInline = true;
            pub.track.attach(tile);
            tiles.set(pub.track.sid || "self", tile);
            guestsBox.append(tile);
          }
          if (guestMode) {
            micOn = true;
            try { await next.localParticipant.setMicrophoneEnabled(true); }
            catch { micOn = false; }
          }
        }
        ui(true);
      } catch (error) {
        next?.disconnect();
        room = null;
        ui(false);
        notify(error?.message === failure ? failure
          : publishing() ? tr("Камера недоступна. Перевірте дозвіл.", "Camera unavailable. Check permission.")
          : failure);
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

    // Called by live-room.js on every chat refresh with the server state
    // of this viewer's guest invitation: "invited", "accepted" or "".
    function guestState(state) {
      if (isHost) return;
      if (state) {
        if (!guestMode && guestBtn.hidden) {
          guestBtn.hidden = false;
          if (state === "invited") notify(tr("Ведучий запрошує вас в ефір.", "The host invited you on stage."));
        }
      } else if (guestMode || !guestBtn.hidden) {
        // invitation withdrawn or guest removed by the host
        guestBtn.hidden = true;
        if (guestMode) { guestMode = false; finish(); }
      }
      label();
    }

    setStop(finish);
    window.addEventListener("pagehide", finish);
    ui(false);
    return {guestState};
  }
  window.orysaLiveSfu = {setup};
})();
