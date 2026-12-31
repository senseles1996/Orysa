// Keep the player in its own origin. No third-party script executes in the chat.
// The iframe message bridge is best effort: native YouTube controls stay usable
// if its protocol changes, embedding is restricted or a phone requires a tap.
(() => {
  "use strict";
  const host = "https://www.youtube-nocookie.com";
  const validTime = ms => Number.isFinite(ms) && ms >= 0 && ms <= Number.MAX_SAFE_INTEGER;
  let serial = 0;

  function create(mount, videoId, initialPositionMs, handlers = {}) {
    if (typeof videoId !== "string" || !/^[\w-]{11}$/.test(videoId)) throw new TypeError("Invalid YouTube id");
    const start = validTime(initialPositionMs) ? initialPositionMs : 0;
    const id = ++serial;
    const frame = document.createElement("iframe");
    frame.className = "together-youtube";
    frame.title = document.documentElement.lang === "uk" ? "Відео YouTube" : "YouTube video";
    frame.width = "100%";
    frame.height = "100%";
    frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    frame.allowFullscreen = true;
    frame.referrerPolicy = "origin";
    const query = new URLSearchParams({
      enablejsapi:"1", origin:location.origin, autoplay:"0", playsinline:"1", controls:"1"
    });
    if (start >= 1000) query.set("start", Math.floor(start / 1000));
    frame.src = host + "/embed/" + videoId + "?" + query;

    let alive = true, ready = false, waiting = null, lastStatus = "";
    let state = -1, running = false, expecting = null, pausedAt = null;
    let position = start, sampled = 0, live = false, rate = 1;
    let ignoreSeek = 0, lastCorrection = 0, corrections = 0;
    let handshake, timeout, playbackTimer;
    function report(status) {
      if (!alive && status !== "unsupported" && status !== "error") return;
      if (status === lastStatus) return;
      lastStatus = status;
      handlers.onStatus?.(status);
    }
    function send(message) {
      if (alive) frame.contentWindow?.postMessage(JSON.stringify({...message,id,channel:"widget"}), host);
    }
    const command = (func, ...args) => send({event:"command", func, args});
    function listen() {
      if (alive && !ready) send({event:"listening"});
    }
    function stopListening() {
      alive = false;
      clearInterval(handshake);
      clearTimeout(timeout);
      clearTimeout(playbackTimer);
      frame.removeEventListener("load", listen);
      window.removeEventListener("message", receive);
      waiting = null;
    }
    function approximate(now) {
      return position + (sampled && state === 1 ? (now - sampled) * rate : 0);
    }
    function jump(ms) {
      if (live) return;
      const now = performance.now();
      ignoreSeek = now + 1700;
      position = ms;
      sampled = now;
      command("seekTo", ms / 1000, true);
    }
    function reposition(ms) {
      if (live || Math.abs(approximate(performance.now()) - ms) < 650) return;
      // seekTo() can start a cued video. Leave it cued until someone presses play.
      if (state === 1 || state === 2 || running) jump(ms);
      else {
        position = ms;
        sampled = 0;
        command("cueVideoById", videoId, ms / 1000);
      }
    }
    function blocked() {
      clearTimeout(playbackTimer);
      expecting = null;
      report("blocked");
    }
    function visible() {
      if (document.hidden || !frame.isConnected || document.querySelector("dialog[open]")) return false;
      const rect = frame.getBoundingClientRect(), viewport = window.visualViewport;
      const x = viewport?.offsetLeft || 0, y = viewport?.offsetTop || 0;
      const width = Math.min(rect.right, x + (viewport?.width || innerWidth)) - Math.max(rect.left, x);
      const height = Math.min(rect.bottom, y + (viewport?.height || innerHeight)) - Math.max(rect.top, y);
      return rect.width >= 200 && rect.height >= 200 && width > 0 && height > 0 &&
        width * height > rect.width * rect.height / 2;
    }
    function apply(action, ms) {
      if (!alive) return;
      const now = performance.now();
      if (!validTime(ms)) ms = approximate(now);
      if (!ready) {
        waiting = {action:action === "seek" && waiting ? waiting.action : action, ms, now};
        return;
      }
      corrections = lastCorrection = 0;
      if (action === "seek") {
        reposition(ms);
        return;
      }
      clearTimeout(playbackTimer);
      // A newer command can arrive before the previous one is acknowledged.
      // Keep its expected state until it wins, even if it matches the last
      // observed state. Never echo the intervening transition to the peer.
      const pending = expecting !== null;
      pausedAt = null;
      expecting = null;
      if (action === "play") {
        if (!visible()) return blocked();
        if (!live && Math.abs(approximate(now) - ms) >= 650) jump(ms);
        if (state !== 1 || pending) {
          expecting = 1;
          playbackTimer = setTimeout(() => {
            if (state === 1) expecting = null;
            else if (state === 3) {
              // A slow connection can buffer for longer than an autoplay
              // decision. Keep the original play request outstanding.
              report("buffering");
              playbackTimer = setTimeout(() => {
                if (expecting === 1) report("slow");
              }, 9500);
            }
            else blocked();
          }, 5500);
          command("playVideo");
        }
      } else if (state === 1 || state === 3 || running || pending) {
        expecting = 2;
        pausedAt = ms;
        playbackTimer = setTimeout(() => {
          expecting = pausedAt = null;
        }, 2500);
        command("pauseVideo");
      } else {
        command("pauseVideo");
        reposition(ms);
        if (lastStatus === "blocked") report("ready");
      }
    }
    function connect() {
      if (ready) return;
      ready = true;
      clearInterval(handshake);
      clearTimeout(timeout);
      for (const event of ["onStateChange","onError","onAutoplayBlocked"]) command("addEventListener", event);
      const pending = waiting;
      waiting = null;
      report("ready");
      if (pending) apply(pending.action, pending.ms + (pending.action === "play" ? performance.now() - pending.now : 0));
    }
    function update(info) {
      const now = performance.now(), prior = approximate(now);
      const ms = Number.isFinite(info.currentTime) ? info.currentTime * 1000 : -1;
      if (typeof info.videoData?.isLive === "boolean") live = info.videoData.isLive;
      if (Number.isFinite(info.playbackRate) && info.playbackRate > 0) rate = info.playbackRate;
      const next = info.playerState;
      const changed = next === 1 && !running || next === 2 && running;
      const sought = !live && sampled && validTime(ms) && now > ignoreSeek &&
        !expecting && !changed && now - sampled < 2200 && Math.abs(ms - prior) > 1700;
      if (validTime(ms)) {
        position = ms;
        sampled = now;
      }
      if ([-1,0,1,2,3,5].includes(next) && state !== next) {
        if (!validTime(ms)) {
          position = prior;
          sampled = now;
        }
        state = next;
        if (next === 0) {
          running = false;
          expecting = pausedAt = null;
          clearTimeout(playbackTimer);
          report("ended");
          return;
        }
        // Buffering is transient, not a pause request from the viewer.
        if (next === 3 && expecting === 1) report("buffering");
        if (next === 1 || next === 2) {
          const local = changed && !expecting;
          running = next === 1;
          if (expecting === next) {
            expecting = null;
            clearTimeout(playbackTimer);
          }
          if (!running && pausedAt !== null) {
            reposition(pausedAt);
            pausedAt = null;
          }
          if (!expecting) report(running ? "playing" : "ready");
          if (local && alive) handlers.onControl?.(running ? "play" : "pause", Math.round(position));
        }
      }
      if (sought && alive && (running || state === 2)) {
        ignoreSeek = now + 800;
        handlers.onControl?.("seek", Math.round(ms));
      }
    }
    function receive(e) {
      if (!alive || e.origin !== host || !frame.contentWindow || e.source !== frame.contentWindow) return;
      let data = e.data;
      if (typeof data === "string") {
        try { data = JSON.parse(data); } catch { return; }
      }
      if (!data || typeof data !== "object") return;
      const info = data.info;
      if (data.event === "onError" || info?.videoData?.video_id && info.videoData.video_id !== videoId) {
        // Suggested videos and embedding errors must never drive the other viewer.
        stopListening();
        report(data.event === "onError" ? "error" : "unsupported");
      } else if (data.event === "onAutoplayBlocked") {
        if (expecting === 1) blocked();
      }
      else if (data.event === "onReady") connect();
      else if (data.event === "onStateChange") update({playerState:info});
      else if (["initialDelivery","infoDelivery"].includes(data.event) && info && typeof info === "object") {
        update(info);
        if (alive) connect();
      }
    }
    window.addEventListener("message", receive);
    frame.addEventListener("load", listen);
    mount.replaceChildren(frame);
    handshake = setInterval(listen, 350);
    timeout = setTimeout(() => {
      clearInterval(handshake);
      waiting = null;
      report("manual");
    }, 10000);
    return {
      play: ms => apply("play", ms),
      pause: ms => apply("pause", ms),
      seek: ms => apply("seek", ms),
      sync(ms) {
        const now = performance.now();
        if (!ready || !alive || !validTime(ms) || !sampled || live || rate !== 1 ||
            state !== 1 || expecting || now < ignoreSeek || now - sampled > 2000 ||
            document.hidden || lastStatus === "blocked") return;
        if (Math.abs(approximate(now) - ms) < 1000) return;
        if (lastCorrection && now - lastCorrection < 8000) return;
        if (corrections >= 2) return report("manual");
        lastCorrection = now;
        corrections++;
        jump(ms);
      },
      destroy() {
        stopListening();
        frame.remove();
      }
    };
  }

  // The session clock measures viewing time from the beginning of the cut.
  // Only local gestures go back to the room. Ignore our own corrections.
  function local(mount, info, initial, handlers, existing = null) {
    const video = existing || document.createElement("video");
    const start = info.trimStart || 0, speed = info.speed || 1;
    let pending = initial, active = true, playing = false, seeking = null, ended = false;
    const time = () => Math.max(0, (video.currentTime - start) * 1000 / speed);
    const end = () => info.trimEnd > start ? Math.min(video.duration, info.trimEnd) : video.duration;
    function seek(ms, tolerance = .08) {
      pending = ms;
      if (!video.readyState || !validTime(ms)) return;
      const next = Math.max(start, Math.min(start + ms * speed / 1000, end() - .02));
      if (Math.abs(video.currentTime - next) > tolerance) {
        seeking = next;
        video.currentTime = next;
      }
    }
    function finish() {
      if (!active || ended) return;
      ended = true;
      playing = false;
      video.pause();
      handlers.onStatus("ended");
    }
    video.playsInline = video.muted = video.controls = true;
    video.className = "together-clip";
    video.preload = "metadata";
    video.onloadedmetadata = () => {
      video.playbackRate = speed;
      seek(pending);
    };
    video.onratechange = () => { if (video.playbackRate !== speed) video.playbackRate = speed; };
    video.onplay = () => {
      if (!active || !handlers.canPlay()) {
        playing = false;
        video.pause();
        return;
      }
      ended = false;
      if (!playing) handlers.onControl("play", time());
      playing = true;
    };
    video.onplaying = () => handlers.onStatus("playing");
    video.onwaiting = () => handlers.onStatus("buffering");
    video.onpause = () => {
      if (video.ended) return finish();
      if (playing && !video.seeking) handlers.onControl("pause", time());
      playing = false;
    };
    video.onseeked = () => {
      const correction = seeking !== null && Math.abs(video.currentTime - seeking) < .35;
      seeking = null;
      if (video.currentTime < start - .01) return seek(0, 0);
      if (video.currentTime >= end()) return finish();
      if (!correction) handlers.onControl("seek", time());
    };
    video.ontimeupdate = () => { if (video.currentTime >= end()) finish(); };
    video.onended = finish;
    video.onerror = () => { if (active) handlers.onStatus("error"); };
    video.src = info.src;
    if (!existing) mount.replaceChildren(video);
    return {
      seek,
      play(ms) {
        playing = true;
        ended = false;
        seek(ms);
        video.play().catch(error => {
          if (active && playing && error.name !== "AbortError") {
            playing = false;
            handlers.onStatus("blocked");
          }
        });
      },
      pause(ms) { playing = false; video.pause(); seek(ms); },
      sync(ms) { if (playing && !video.seeking && !video.paused) seek(ms, .95 * speed); },
      destroy() {
        active = playing = false;
        video.pause();
        video.removeAttribute("src");
        video.load();
        video.remove();
      }
    };
  }

  // No provider document, script or URL parameter. Only the fixed local
  // frame can load off-site media, and only after a local opt-in.
  function direct(mount, info, initial, handlers) {
    const frame = document.createElement("iframe");
    frame.className = "together-direct";
    frame.title = document.documentElement.lang === "uk" ? "Відео за посиланням" : "Linked video";
    frame.referrerPolicy = "no-referrer";
    frame.allow = "autoplay; picture-in-picture; fullscreen";
    frame.allowFullscreen = true;
    let active = true, engine = null, playing = false, ms = initial, sampled = performance.now();
    const timeout = setTimeout(() => { if (active && !engine) handlers.onStatus("error"); }, 12000);
    frame.addEventListener("load", () => {
      clearTimeout(timeout);
      if (!active || !frame.isConnected) return;
      const video = frame.contentDocument?.querySelector("video");
      if (!video) return handlers.onStatus("error");
      video.setAttribute("aria-label", frame.title);
      frame.contentDocument.documentElement.lang = document.documentElement.lang === "uk" ? "uk" : "en";
      engine = local(mount, {src:info.src}, ms, handlers, video);
      if (playing) engine.play(ms + performance.now() - sampled);
    }, {once:true});
    frame.src = "/watch/direct-player";
    mount.replaceChildren(frame);
    function apply(action, position) {
      if (!active) return;
      if (engine) return engine[action](position);
      // Preserve the newest clock update if the frame is still loading.
      if (action === "play" || action === "pause") playing = action === "play";
      ms = position;
      sampled = performance.now();
    }
    return {
      play: pos => apply("play", pos),
      pause: pos => apply("pause", pos),
      seek: pos => apply("seek", pos),
      sync: pos => apply("sync", pos),
      destroy() {
        active = false;
        clearTimeout(timeout);
        engine?.destroy();
        frame.remove();
      }
    };
  }

  window.OrysaVideo = Object.freeze({create, local, direct});
})();
