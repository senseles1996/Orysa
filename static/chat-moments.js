// Small, local effects. Never send new presence signals or read the draft for content.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const portrait = document.querySelector(".conversation-head .chat-portrait");
  const editor = document.querySelector(".message-form #reply-box");
  if (!box || !portrait || !editor || portrait.querySelector('[data-face="assistant"]')) return;
  const main = box.closest("main");
  const motion = matchMedia("(prefers-reduced-motion: reduce), (forced-colors: active)");
  const history = ["saved", "q", "before", "around"].some(k => new URLSearchParams(location.search).has(k));
  let closed = false, timer, typingUntil = 0, nextSpark = 0, nextSmile = 0;
  const enabled = () => !closed && !motion.matches && !document.hidden && box.isConnected;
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
    if (quiet() || navigator.connection?.saveData || box.dataset.chatPet === "none") return;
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
      node.dataset.pet = box.dataset.chatPet || "miso";
      clearTimeout(timer);
      timer = setTimeout(peek, 32000 + Math.random() * 16000);
      break;
    }
  }

  // The existing dots own the peer's typing timeout. A single passing spark,
  // even when both people keep typing for a while.
  function spark() {
    const now = performance.now();
    if (now >= typingUntil || now < nextSpark || !portrait.parentElement.querySelector(".peer-typing:not([hidden])") ||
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
      if (after <= before || performance.now() < nextSmile || quiet()) continue;
      nextSmile = performance.now() + 4000;
      portrait.querySelector(".moment-spark")?.remove();
      effect(portrait, "smile");
    }
    if (detail.typing) spark();
  });

  function refresh() {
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
