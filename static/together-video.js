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
      if (!video.readyState || !validTime(ms) || !Number.isFinite(video.duration)) return;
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
    let cancelStall=()=>{};
    let active = true, engine = null, playing = false, ms = initial, sampled = performance.now();
    const timeout = setTimeout(() => { if (active && !engine) handlers.onStatus("error"); }, 12000);
    frame.addEventListener("load", () => {
      clearTimeout(timeout);
      if (!active || !frame.isConnected) return;
      const video = frame.contentDocument?.querySelector("video");
      if (!video) return handlers.onStatus("error");
      video.setAttribute("aria-label", frame.title);
      frame.contentDocument.documentElement.lang = document.documentElement.lang === "uk" ? "uk" : "en";
      const stalled=setTimeout(()=>{
        if(active && !video.readyState) handlers.onStatus("slow");
      },12000);
      const clearStall=()=>clearTimeout(stalled);
      video.addEventListener("loadedmetadata",clearStall,{once:true});
      video.addEventListener("error",clearStall,{once:true});
      cancelStall=clearStall;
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
        cancelStall();
        engine?.destroy();
        frame.remove();
      }
    };
  }


  // A link is never sent to a resolver or loaded without the viewer's consent.
  // Only the explicitly recognized providers get iframes; other URLs are
  // attempted as media, not navigated as arbitrary documents.
  // Normalize only local input. Room data still goes through source unchanged.
  function pasted(raw) {
    if (typeof raw !== "string") return null;
    let value=raw.trim();
    const found=value.match(/https?:\/\/[^\s<>"«»]+/gi);
    if (found && found.length!==1) return null;
    if (found && value!==found[0]) {
      if (/^[a-z][\w+.-]*:/i.test(value) && !/^https?:\/\//i.test(value)) return null;
      value=found[0].replace(/[.,!…]+$/u,"");
      if (value.endsWith(")") && !value.includes("(")) value=value.slice(0,-1);
    }
    if (/^[\w.-]+\.[a-z]{2,63}(?:\/|$)/i.test(value)) value="https://"+value;
    value=value.replace(/^http:\/\//i,"https://");
    if (!/^https:\/\/[a-z0-9.-]+(?::443)?(?:[/?#]|$)/i.test(value)) return null;
    try { return source(value.replace(/[^\x00-\x7f]+/gu,encodeURIComponent)); }
    catch { return null; }
  }

  function source(raw) {
    if (typeof raw !== "string" || raw.length > 2048 || /[^\x21-\x7e]|\\|%(?![0-9a-f]{2})/i.test(raw)) return null;
    const match = /^https:\/\/([a-z0-9.-]+)(?::443)?(\/[^?#]*)?(?:\?([^#]*))?(?:#(.*))?$/i.exec(raw);
    if (!match) return null;
    const host = match[1].toLowerCase(), labels = host.split("."), suffix = labels.at(-1);
    if (host.length > 253 || labels.length < 2 || !/^[a-z]{2,63}$/.test(suffix) ||
        /^(localhost|local|localdomain|lan|intranet|private|home|internal|corp|test|example|invalid|onion|arpa|alt)$/.test(suffix) ||
        labels.some(x => !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(x))) return null;
    const path = match[2] || "/", query = match[3] || "", fragment = match[4] || "";
    try {
      if (path.split("/").some(x => {
        const v = decodeURIComponent(x);
        return v === "." || v === ".." || /[\x00-\x1f\x7f/\\?#]/.test(v);
      }) || [query,fragment].some(x => /[\x00-\x1f\x7f\\]/.test(decodeURIComponent(x)))) return null;
    } catch { return null; }
    const params = new URLSearchParams(query);
    const fragmentParams = new URLSearchParams(fragment);
    if (Array.from(params).length > 80 || Array.from(fragmentParams).length > 80 || [...params.keys(),...fragmentParams.keys()].some(k =>
      /token|signature|credential|password|passwd|secret|authorization|session|private|api.?key|access.?key|^sig$|^auth$|^key$|^policy$|^expires$|^x-amz-|^x-goog-/i.test(k))) return null;
    const url = "https://" + host + path + (query ? "?" + query : "") + (fragment ? "#" + fragment : "");
    const on = (...names) => names.includes(host);
    if (on("youtu.be","www.youtu.be","youtube.com","www.youtube.com","m.youtube.com","music.youtube.com","youtube-nocookie.com","www.youtube-nocookie.com")) {
      const p = path.replace(/\/$/, "");
      const id = on("youtu.be","www.youtu.be") ? p.slice(1) : p === "/watch" ? params.get("v") :
        /^\/(?:shorts|live|embed)\/([\w-]{11})$/.exec(p)?.[1];
      const times = [...params.getAll("t"), ...params.getAll("start"), ...(fragment.startsWith("t=") ? [fragment.slice(2)] : [])];
      let start = 0;
      if (times.length === 1) {
        const value = times[0];
        if (/^[0-9]{1,5}$/.test(value)) start = Number(value);
        else {
          const m = /^(?:([0-9]{1,2})h)?(?:([0-9]{1,4})m)?(?:([0-9]{1,5})s)?$/.exec(value);
          start = value && m ? Number(m[1]||0)*3600+Number(m[2]||0)*60+Number(m[3]||0) : NaN;
        }
      }
      if (/^[\w-]{11}$/.test(id||"") && times.length <= 1 && start < 86400 &&
          params.getAll("v").length === (p === "/watch" ? 1 : 0)) return {url, kind:"youtube", id, start:start*1000};
      return {url, kind:"external"};
    }
    if (on("www.tiktok.com","tiktok.com","m.tiktok.com")) {
      const id = /^\/(?:@[^/]+\/video|player\/v1|embed\/v2)\/([0-9]{10,25})\/?$/.exec(path)?.[1];
      if (id) return {url,kind:"tiktok",id};
      return {url,kind:"external"};
    }
    if (on("vimeo.com","www.vimeo.com","player.vimeo.com")) {
      const id = /^\/(?:video\/)?([0-9]{1,15})\/?$/.exec(path)?.[1];
      if (id && !params.has("h")) return {url,kind:"vimeo",id};
      return {url,kind:"external"};
    }
    if (on("vm.tiktok.com","vt.tiktok.com","instagram.com","www.instagram.com","facebook.com","www.facebook.com","fb.watch",
           "dailymotion.com","www.dailymotion.com","dai.ly","twitch.tv","www.twitch.tv","x.com","twitter.com","www.netflix.com",
           "netflix.com","drive.google.com","www.dropbox.com","dropbox.com")) return {url,kind:"external"};
    return {url,kind:/\.(mp4|m4v|webm|mov|ogv|ogg|m3u8)$/i.test(path) ? "file" : "candidate"};
  }

  // Fixed-origin provider bridge. A provider's native controls are retained.
  // Never trust messages from sibling windows or any other domain.
  function provider(mount, info, initial, handlers) {
    const tik = info.kind === "tiktok";
    const origin = tik ? "https://www.tiktok.com" : "https://player.vimeo.com";
    const frame = document.createElement("iframe");
    frame.className = "together-youtube";
    frame.title = tik ? "TikTok" : "Vimeo";
    frame.width = frame.height = "100%";
    frame.allow = "autoplay; fullscreen; picture-in-picture";
    frame.allowFullscreen = true;
    frame.referrerPolicy = "origin";
    frame.src = origin + (tik ? "/player/v1/"+info.id+"?autoplay=0&loop=0" : "/video/"+info.id+"?autoplay=0&dnt=1");
    let active = true, ready = false, playing = false, actual = false, position = initial,
        desired = initial, sampled = 0, suppressed = 0, corrected = 0, lastStatus = "";
    function report(code) {
      if (active && code !== lastStatus) { lastStatus = code; handlers.onStatus(code); }
    }
    function post(method, value) {
      if (!active) return;
      frame.contentWindow?.postMessage(tik ? {"x-tiktok-player":true,type:method,value} :
        {method,value}, origin);
    }
    function seek(ms) {
      if (!validTime(ms)) return;
      desired = ms;
      if (!ready) return;
      suppressed = performance.now()+1600;
      post(tik ? "seekTo" : "setCurrentTime",ms/1000);
    }
    function apply(play, ms) {
      playing = play;
      desired = ms;
      if (!ready) return;
      if (Math.abs(position-ms)>600 || !sampled) seek(ms);
      suppressed = performance.now()+1600;
      post(play?"play":"pause");
    }
    function receive(e) {
      if (!active || e.origin !== origin || e.source !== frame.contentWindow) return;
      let data = e.data;
      try { if(typeof data==="string") data=JSON.parse(data); } catch { return; }
      if (!data || typeof data!=="object" || (tik && data["x-tiktok-player"]!==true)) return;
      const type = tik ? data.type : data.event || data.method;
      if (type === (tik?"onPlayerReady":"ready") || (!tik && type==="ping")) {
        if (ready) return;
        ready=true;
        clearTimeout(timeout);
        if (!tik) for (const name of ["play","pause","ended","timeupdate","seeked","bufferstart","error"]) post("addEventListener",name);
        // A paused cue must not autoplay. The room's next play aligns it.
        if (playing) apply(true,desired);
        else if(desired>0) seek(desired);
        report("ready");
        return;
      }
      if (!ready) return;
      const now=performance.now();
      if (type === "onCurrentTime" || type === "timeupdate" || type === "seeked") {
        const seconds = tik ? data.value?.currentTime : data.data?.seconds;
        if (!validTime(seconds*1000)) return;
        const next=seconds*1000;
        // A deliberate seek or discontinuous jump outside a local correction.
        if (now>suppressed && sampled &&
            (type==="seeked" || (tik && Math.abs(next-position-(actual?now-sampled:0))>1800)))
          handlers.onControl("seek",next);
        position=next; sampled=now;
        return;
      }
      if (type==="onPlayerError" || type==="onError" || type==="error") {
        report(data.value?.errorCode===3002?"blocked":"error"); return;
      }
      const state=tik && type==="onStateChange" ? data.value : !tik ?
        ({play:1,pause:2,ended:0,bufferstart:3})[type] : undefined;
      if(state===1) {
        if(!handlers.canPlay()) { actual=false; playing=false; post("pause"); return; }
        if(!actual && now>suppressed && !playing) handlers.onControl("play",position);
        actual=true; report("playing");
      } else if(state===2) {
        if(actual && now>suppressed && playing) handlers.onControl("pause",position);
        actual=false; report("paused");
      } else if(state===0) { actual=false; report("ended"); }
      else if(state===3) report("buffering");
    }
    window.addEventListener("message",receive);
    if(!tik) frame.addEventListener("load",()=>post("ping"),{once:true});
    const timeout=setTimeout(()=>{if(!ready) report("error");},12000);
    mount.replaceChildren(frame);
    return {
      play: ms=>apply(true,ms), pause: ms=>apply(false,ms), seek,
      sync(ms) {
        const now=performance.now();
        if(ready && actual && sampled && now>suppressed && now-corrected>8000 &&
           Math.abs(position+now-sampled-ms)>1600) {corrected=now;seek(ms);}
      },
      destroy(){active=false;clearTimeout(timeout);window.removeEventListener("message",receive);frame.remove();}
    };
  }

  function linked(mount, info, initial, handlers) {
    const link = source(info.src);
    if (!link || link.kind === "external") {
      mount.replaceChildren();
      const timer = setTimeout(()=>handlers.onStatus(link?"external":"error"),0);
      return {play(){},pause(){},seek(){},sync(){},destroy(){clearTimeout(timer);}};
    }
    if (link.kind === "youtube") return create(mount,link.id,initial || link.start,handlers);
    if (link.kind === "tiktok" || link.kind === "vimeo") return provider(mount,link,initial,handlers);
    return direct(mount,{src:link.url},initial,handlers);
  }

  window.OrysaVideo = Object.freeze({create, local, direct, source, pasted, linked});
})();
