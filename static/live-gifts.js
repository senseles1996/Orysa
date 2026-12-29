// Free room reactions never call the wallet or inventory APIs.
(() => {
  const stage = document.querySelector(".live-room[data-live-session]");
  if (!stage?.dataset.liveViewer || document.querySelector("main > .ai-label")) return;
  const endpoint = "/live/" + stage.dataset.liveSession + "/gifts";
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const kinds = {
    bloom:[t("Квітка", "Bloom"), "M16 14 C-2 -1 34 -1 16 14 C32 -4 38 23 19 17 C42 18 17 43 16 20 C15 43 -10 18 13 17 C-6 23 0 -4 16 14Z"],
    comet:[t("Комета", "Comet"), "M21 2 Q22 10 30 11 Q22 12 21 20 Q20 12 12 11 Q20 10 21 2Z M15 14 Q4 18 2 29 Q6 20 16 18Z M18 19 L10 29 L20 21Z"],
    heart:[t("Серце", "Heart"), "M16 28 C-8 14 7 -3 16 9 C25 -3 40 14 16 28Z"],
    wave:[t("Хвиля", "Wave"), "M2 22 Q8 24 12 14 Q17 1 29 11 Q21 8 21 16 Q23 21 30 17 Q27 26 18 26 Q10 26 2 22Z M3 17 Q8 16 9 11 Q12 6 17 5 Q12 8 11 13 Q10 19 3 17Z"]
  };
  function make(tag, cls, text) {
    const node = document.createElement(tag);
    node.className = cls;
    if (text) node.textContent = text;
    return node;
  }
  function art(kind) {
    const node = make("span", "live-charm");
    node.dataset.kind = kind;
    node.setAttribute("aria-hidden", "true");
    node.innerHTML = '<svg viewBox="0 0 32 32" fill="currentColor"><path d="' + kinds[kind][1] +
      '"/></svg>';
    return node;
  }

  // live-room.js is loaded on demand. Wait for the room controls on both
  // cached and cold navigation before attaching to the existing gift sheet.
  if (document.body.classList.contains("broadcast")) start();
  else {
    const ready = new MutationObserver(() => {
      if (!document.body.classList.contains("broadcast")) return;
      ready.disconnect();
      start();
    });
    ready.observe(document.body, {attributes:true, attributeFilter:["class"]});
  }

  function start() {
    const toast = make("div", "live-applause");
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-atomic", "true");
    stage.append(toast);
    let highest = 0, received = 0, hide, timer, request, gone = false, closed = false;
    let backoff = 0;
    const cadence = navigator.connection?.saveData ? 4800 : 2200;
    const active = () => !closed && !gone && !document.hidden && navigator.onLine !== false;
    const batch = [];
    function display() {
      if (!active() || !batch.length) return;
      const gift = batch.shift();
      const label = gift.mine ? t("Ви", "You") : gift.name || t("Глядач", "Viewer");
      const effect = make("div", "live-applause-pill");
      const symbol = art(gift.kind);
      for (let i=0; i<6; i++) symbol.append(document.createElement("i"));
      const name = make("strong", "", label);
      name.dir = "auto";
      effect.append(symbol, name, make("span", "", kinds[gift.kind][0]));
      toast.replaceChildren(effect);
      if (gift.kind === "heart") {
        const pulse = make("span","live-floater pulse-live");
        pulse.setAttribute("aria-hidden","true");
        pulse.style.left = "79%";
        stage.append(pulse);
        setTimeout(()=>pulse.remove(),1200);
      }
      hide = setTimeout(() => {
        hide = null;
        toast.replaceChildren();
        display();
      }, 2200);
    }
    function enqueue(gift) {
      if (!active() || !Object.hasOwn(kinds, gift.kind)) return;
      if (gift.mine) batch.unshift(gift);
      else batch.push(gift);
      if (batch.length > 3) batch.splice(1, 1);
      if (!hide) display();
    }
    function schedule(delay) {
      clearTimeout(timer);
      if (active() && !request) timer = setTimeout(poll, delay);
    }
    async function poll() {
      if (!active() || request) return;
      const controller = request = new AbortController();
      const limit = setTimeout(() => controller.abort(), 6000);
      try {
        const response = await fetch(endpoint + "?after=" + highest, {
          cache:"no-store", signal:controller.signal, redirect:"error", headers:{Accept:"application/json"}
        });
        if (request !== controller || !active()) return;
        if ([401, 403, 404].includes(response.status)) return finish();
        if (!response.ok) throw Error();
        const data = await response.json();
        if (request !== controller || !active()) return;
        if (data.viewer !== stage.dataset.liveViewer) return finish();
        backoff = 0;
        for (const gift of data.events) {
          if (gift.id <= highest) continue;
          highest = gift.id;
          if (gift.mine && gift.id <= received) continue;
          if (gift.mine) received = gift.id;
          enqueue(gift);
        }
      } catch {
        if (request === controller) backoff = Math.min(30000, (backoff || cadence) * 2);
      } finally {
        clearTimeout(limit);
        if (request === controller) { request = null; schedule(backoff || cadence); }
      }
    }
    function pause() {
      clearTimeout(timer);
      request?.abort();
      request = null;
      clearTimeout(hide);
      hide = null;
      batch.length = 0;
      toast.replaceChildren();
    }
    function finish() {
      closed = true;
      pause();
      const section = document.querySelector(".live-free-gifts");
      if (section) section.textContent = t("Ефір більше недоступний.", "This live is no longer available.");
    }
    document.addEventListener("visibilitychange", () => document.hidden ? pause() : schedule(0));
    window.addEventListener("offline", pause);
    window.addEventListener("online", () => schedule(0));
    window.addEventListener("pagehide", () => { gone = true; pause(); });
    window.addEventListener("pageshow", e => { gone = false; if (e.persisted) schedule(0); });
    schedule(0);

    const tabs = document.querySelector(".broadcast-sheet .gift-tabs");
    if (!tabs) return; // Host receives animations without a send control.
    const dialog = tabs.closest("dialog");
    const tray = make("section", "live-free-gifts");
    const title = make("div","live-free-label");
    title.append(make("strong","",t("Безкоштовно", "Free")),
                 make("span","",t("Видно всім в ефірі", "Visible to the room")));
    const choices = make("div", "live-free-list");
    const status = make("div","live-free-status");
    status.setAttribute("role", "status");
    tray.append(title, choices, status);
    tabs.before(tray);
    let busy = false, cooldown;
    function lock(value) {
      busy = value;
      for (const item of choices.children) item.disabled = value;
    }
    for (const kind of Object.keys(kinds)) {
      const button = make("button", "live-free-gift");
      button.type = "button";
      button.dataset.kind = kind;
      const label = kinds[kind][0];
      button.setAttribute("aria-label", t("Надіслати безкоштовно · ", "Send for free · ") + label);
      button.append(art(kind), make("span","",label));
      button.onclick = async () => {
        if (busy || closed || !dialog.open || dialog.querySelector(".gift-review:not([hidden])")) return;
        lock(true);
        status.textContent = t("Надсилаємо…", "Sending…");
        let wait = 0;
        const controller = new AbortController();
        const deadline = setTimeout(() => controller.abort(), 8500);
        try {
          const nonce = crypto.randomUUID();
          const result = await postJson(endpoint, {kind, nonce}, controller.signal);
          if (closed) return;
          if (!result.ok) throw Error();
          if (dialog.open && !dialog.querySelector(".gift-review:not([hidden])")) dialog.close();
          if (result.id > received) {
            received = result.id;
            enqueue({kind, mine:true});
          }
          wait = 4000;
          status.textContent = t("Подарунок надіслано", "Gift sent");
        } catch (err) {
          if ([401, 404].includes(err.status)) return finish();
          if (err.status === 429) wait = 4000;
          status.textContent = wait ? t("Зачекай перед наступним подарунком.", "Please wait before sending again.") :
            t("Не вдалося надіслати. Спробуй ще раз.", "Could not send. Please try again.");
        } finally {
          clearTimeout(deadline);
          clearTimeout(cooldown);
          if (wait) cooldown = setTimeout(() => { lock(false); status.textContent = ""; }, wait);
          else lock(false);
        }
      };
      choices.append(button);
    }
  }
})();
