// Small, local effects. Never send new presence signals or read the draft for content.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const portrait = document.querySelector(".conversation-head .chat-portrait");
  const editor = document.querySelector(".message-form #reply-box");
  if (!box || !portrait || !editor || portrait.querySelector('[data-face="assistant"]')) return;
  const main = box.closest("main");
  const motion = matchMedia("(prefers-reduced-motion: reduce), (forced-colors: active)");
  const history = ["saved", "q", "before", "around", "unread"].some(k => new URLSearchParams(location.search).has(k));
  let closed = false, timer, typingUntil = 0, nextSpark = 0, nextSmile = 0;
  const key = box.dataset.catUser && "orysa:moments:1:" + box.dataset.catUser;
  const modes = ["all", "cats", "off"];
  const intervals = {rare:45000, normal:18000, often:7000};
  let mode = "all", frequency = "normal";
  try {
    const saved = key && JSON.parse(localStorage.getItem(key));
    if (modes.includes(saved?.mode)) mode = saved.mode;
    if (Object.hasOwn(intervals, saved?.frequency)) frequency = saved.frequency;
  } catch {}
  const enabled = () => mode !== "off" && !closed && !motion.matches && !document.hidden && box.isConnected;
  const quiet = () => !enabled() || history || box.matches(".msg-selecting") ||
    document.querySelector("dialog[open],.chats-obscured,.incoming-call,[data-recording]");

  function effect(host, kind) {
    const node = document.createElement("span");
    node.className = "chat-moment moment-" + kind;
    node.setAttribute("aria-hidden", "true");
    host.append(node);
    setTimeout(() => node.remove(), kind === 'peek' ? 4400 : 3000);
    return node;
  }

  // Only peek into unused horizontal room alongside a visible message.
  // Each pet supplies its own local portrait crop in chat-moments.css.
  function peek() {
    if (!enabled()) return;
    timer = setTimeout(peek, 7500);
    if (quiet() || box.querySelector(".moment-word") || navigator.connection?.saveData || box.dataset.chatPet === "none") return;
    const top = portrait.closest(".conversation-head").getBoundingClientRect().bottom;
    const bottom = editor.form.getBoundingClientRect().top;
    const candidates = box.querySelectorAll(".bubble-row[id]:not(.ob-row,.four-row,.duel-row) > .bubble:has(> p,.note-disc,.voice-note,.chat-photo):not(:has(dialog[open]))");
    for (const bubble of Array.from(candidates).reverse()) {
      const rect = bubble.getBoundingClientRect();
      if (rect.bottom <= top) break;
      if (rect.top < top || rect.bottom > bottom || rect.height < 28 || bubble.offsetParent === null) continue;
      const row = bubble.parentElement.getBoundingClientRect();
      const fromRight = rect.left - row.left > row.right - rect.right;
      if ((fromRight ? rect.left-row.left : row.right-rect.right) < 42) continue;
      const node = effect(bubble, "peek");
      node.classList.toggle("from-right", fromRight);
      node.dataset.pet = mode === "cats" ? "miso" : box.dataset.chatPet || "miso";
      clearTimeout(timer);
      timer = setTimeout(peek, intervals[frequency] * 2 + Math.random() * 8000);
      break;
    }
  }

  // Match complete words only in newly committed, visible plain text.
  // Handle both the optimistic server acknowledgement and later polls once.
  const cues = [
    [/(?:усик|usyk)/u,"🥊"], [/(?:мессі|месі|messi)/u,"⚽","10"],
    [/(?:роналду|ronaldo)/u,"⚽","7"], [/(?:футбол|football|soccer)/u,"⚽"],
    [/(?:котик|кіт|киця|kitty|cat)/u,"🐱"], [/(?:що ти|шо ти|what s up)/u,"🦝"],
    [/(?:ого|нічого собі|вау|wow)/u,"🦉"], [/(?:я злюся|я злюсь|i m angry|i am angry)/u,"🦔","!"]
  ].map(([pattern,emoji,badge]) => [new RegExp(" " + pattern.source + " ", "u"),emoji,badge]);
  let latest = Number(box.dataset.lastId) || 0, nextWord = 0, wordTimer;
  function onNew(id) {
    if (!Number.isSafeInteger(id) || id <= latest) return;
    latest = id;
    if (quiet() || performance.now() < nextWord) return;
    const row = document.getElementById("msg-" + id);
    if (!row?.matches(".bubble-row.bubble-new") || !box.contains(row)) return;
    const bubble = row.querySelector(".bubble");
    const body = bubble?.querySelector(":scope > p");
    if (!body || bubble.querySelector(".forwarded-from,.msg-edited") ||
        body.querySelector("button,a,code,q,img,audio,video") || /https?:|\|\|/i.test(body.textContent)) return;
    const words = " " + body.textContent.toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim() + " ";
    const cue = cues.find(([pattern,emoji]) => (mode === "all" || emoji === "🐱") && pattern.test(words));
    if (!cue) return;
    clearTimeout(wordTimer);
    // The thread may still be scrolling to the new row.
    wordTimer = setTimeout(() => {
      if (quiet() || !bubble.isConnected || !box.contains(row) ||
          row.matches(".ob-row,.duel-row,.four-row") || bubble.querySelector(".msg-edited")) return;
      const rect = bubble.getBoundingClientRect(), bounds = row.getBoundingClientRect();
      if (rect.top < portrait.closest(".conversation-head").getBoundingClientRect().bottom ||
          rect.bottom > editor.form.getBoundingClientRect().top || rect.height < 28) return;
      const left = rect.left - bounds.left, right = bounds.right - rect.right;
      if (Math.max(left,right) < 46) return;
      box.querySelector(".moment-peek")?.remove();
      const node = effect(bubble,"word");
      node.classList.toggle("from-right",left > right);
      node.dataset.emoji = cue[1];
      if (cue[2]) node.dataset.badge = cue[2];
      nextWord = performance.now() + intervals[frequency];
    },420);
  }
  box.addEventListener("chatack", () => onNew(Number(box.dataset.lastId)));
  box.addEventListener("chatupdate", ({detail}) => {
    for (const message of detail.messages || []) onNew(message.id);
  });

  // The existing dots own the peer's typing timeout. A single passing spark,
  // even when both people keep typing for a while.
  function spark() {
    const now = performance.now();
    if (mode !== "all" || now >= typingUntil || now < nextSpark || !portrait.parentElement.querySelector(".peer-typing:not([hidden])") ||
        portrait.querySelector(".moment-smile") || quiet()) return;
    const node = effect(portrait, "spark");
    node.dataset.letter = Array.from(box.dataset.selfName?.trim() || "•")[0];
    nextSpark = now + 10000;
  }
  editor.addEventListener("input", () => {
    if (editor !== document.activeElement || !editor.value.trim()) { typingUntil = 0; return; }
    typingUntil = performance.now() + 2800;
    spark();
  });
  const stop = () => { typingUntil = 0; };
  editor.addEventListener("blur", stop);
  editor.form.addEventListener("submit", stop);

  // Seed from rendered history. Only an increase acknowledged by the server
  // triggers a grin, never reopening a chat, removing a reaction or editing text.
  const laughs = new WeakMap();
  const count = text => Number(text?.match(/😂 (\d+)/u)?.[1] || 0);
  for (const bar of box.querySelectorAll(".bubble-reactions")) {
    laughs.set(bar.closest(".bubble-row"), count(bar.textContent));
  }
  box.addEventListener("chatupdate", ({detail}) => {
    for (const change of detail.changes || []) {
      const row = document.getElementById("msg-" + change.id);
      if (change.deleted || !box.contains(row)) continue;
      const before = laughs.get(row) || 0;
      const after = count(change.reactions?.join(" "));
      laughs.set(row, after);
      if (mode !== "all" || after <= before || performance.now() < nextSmile || quiet()) continue;
      nextSmile = performance.now() + 4000;
      portrait.querySelector(".moment-spark")?.remove();
      effect(portrait, "smile");
    }
    if (detail.typing) spark();
  });

  const tools = document.querySelector("dialog.chat-tools");
  if (tools) {
    const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
    const settings = document.createElement("details");
    settings.className = "moments-settings";
    const title = document.createElement("summary");
    title.textContent = t("Живі слова","Word effects");
    settings.append(title);
    function choice(label, values, labels, selected) {
      const line = document.createElement("label");
      const select = document.createElement("select");
      values.forEach((v,i) => select.add(new Option(labels[i],v)));
      select.value = selected;
      line.append(label, select);
      settings.append(line);
      return select;
    }
    const show = choice(t("Показувати","Show"), modes,
      t(["Усі ефекти","Лише котики","Вимкнено"],["All effects","Cats only","Off"]), mode);
    const rate = choice(t("Частота","Frequency"), Object.keys(intervals),
      t(["Рідко","Звичайна","Часто"],["Rarely","Normal","Often"]), frequency);
    rate.disabled = mode === "off";
    settings.addEventListener("change", () => {
      mode = show.value;
      frequency = rate.value;
      rate.disabled = mode === "off";
      nextWord = 0;
      try { if (key) localStorage.setItem(key, JSON.stringify({mode,frequency})); } catch {}
      refresh();
    });
    tools.insertBefore(settings, tools.querySelector(".chat-manage-row,.chat-block-link"));
  }

  function refresh() {
    clearTimeout(wordTimer);
    clearTimeout(timer);
    stop();
    main.querySelectorAll(".chat-moment").forEach(n => n.remove());
    main.classList.toggle("moments-ready", enabled());
    if (enabled() && !history) timer = setTimeout(peek, 2400 + Math.random() * 1200);
  }
  function close() {
    closed = true;
    refresh();
    motion.removeEventListener("change", refresh);
  }
  box.addEventListener("chatdenied", close);
  document.addEventListener("orysa:chat-locked", close);
  window.addEventListener("orysa:depart", close);
  document.addEventListener("visibilitychange", refresh);
  motion.addEventListener("change", refresh);
  refresh();
})();
