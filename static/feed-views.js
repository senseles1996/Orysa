// Count a continuous second in the foreground. Receipts and deduplication
// stay in this document, including when it returns from the back/forward cache.
(() => {
  "use strict";
  const root = document.querySelector("main");
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content;
  if (!root || !csrf || !window.IntersectionObserver || root.hasAttribute("data-views-ready")) return;
  root.setAttribute("data-views-ready","");
  const scope = new AbortController();
  const {signal} = scope;

  const selector = ".post[data-feed-view],.slide[data-feed-view]";
  const cards = new Map(), seen = new Set(), batch = [];
  let observer, batchTimer, away = false;
  const visible = () => !away && document.visibilityState === "visible";
  function flush() {
    clearTimeout(batchTimer);
    batchTimer = null;
    while (batch.length) {
      fetch("/feed/views", {
        method: "POST", credentials: "same-origin", redirect: "error", keepalive: true,
        headers: {"Content-Type":"application/json", "X-CSRF-Token":csrf, "Accept":"application/json"},
        body: JSON.stringify({views:batch.splice(0, 50)})
      }).catch(() => {}); // Best effort. Never replay a view on another page.
    }
  }
  function cancel(state) {
    clearTimeout(state.timer);
    state.timer = null;
  }
  function remove(card) {
    const state = cards.get(card);
    if (!state) return;
    cancel(state);
    state.io.unobserve(card);
    sizes?.unobserve(card);
    cards.delete(card);
  }
  function qualify(card, state, timer) {
    // A scroll may have already queued a threshold change for delivery.
    const changes = state.io.takeRecords();
    if (changes.length) update(changes, state.io);
    if (!visible() || cards.get(card) !== state || state.timer !== timer) return;
    remove(card);
    const {id, receipt} = state;
    if (!card.isConnected || card.id !== state.key || card.dataset.feedView !== receipt || seen.has(id)) return;
    seen.add(id);
    batch.push({id, receipt});
    if (batchTimer == null) batchTimer = setTimeout(flush, 350);
  }

  // Share one observer for ordinary cards. For a tall card on screen,
  // trigger at half a viewport, even when half the card could never fit.
  function threshold(card, state, height) {
    const value = height > window.innerHeight ? 0.5 * window.innerHeight / height : 0.5;
    if (value === state.threshold) return;
    state.io.unobserve(card);
    state.threshold = value;
    state.io = value === 0.5 ? observer : new IntersectionObserver(update, {threshold:value});
    state.io.observe(card);
  }
  function update(entries, io) {
    if (!visible()) return;
    for (const entry of entries) {
      const card = entry.target, state = cards.get(card);
      if (!state || state.io !== io) continue;
      if (!card.isConnected || seen.has(state.id)) {
        remove(card);
        continue;
      }
      const height = entry.isIntersecting ? entry.boundingClientRect.height : 0;
      if (height && !state.height) sizes?.observe(card);
      if (!height && state.height) sizes?.unobserve(card);
      state.height = height;
      threshold(card, state, height);
      if (!height || !entry.boundingClientRect.width || entry.intersectionRatio < state.threshold) {
        cancel(state);
      } else if (state.timer == null) {
        const timer = setTimeout(() => qualify(card, state, timer), 1000);
        state.timer = timer;
      }
    }
  }
  const sizes = window.ResizeObserver && new ResizeObserver(entries => {
    for (const {target, borderBoxSize} of entries) {
      const state = cards.get(target);
      const height = borderBoxSize?.[0]?.blockSize;
      if (state?.height && height) {
        state.height = height;
        threshold(target, state, height);
      }
    }
  });
  window.addEventListener("resize", () => {
    for (const [card, state] of cards) if (state.height) threshold(card, state, state.height);
  }, {signal});
  function add(card) {
    if (!observer || !card.isConnected || cards.has(card)) return;
    const id = Number(/^(?:post|slide)-([1-9]\d*)$/.exec(card.id)?.[1]);
    const receipt = card.dataset.feedView;
    if (!Number.isSafeInteger(id) || seen.has(id) || !/^[a-f0-9]{32}$/.test(receipt)) return;
    cards.set(card, {id, receipt, key:card.id, io:observer, threshold:0.5});
    observer.observe(card);
  }
  function visit(node, action) {
    if (node.matches?.(selector)) action(node);
    if (node.childElementCount) node.querySelectorAll(selector).forEach(action);
  }
  const mutations = new MutationObserver(records => {
    for (const {addedNodes, removedNodes} of records) {
      for (const node of removedNodes) visit(node, remove);
      for (const node of addedNodes) visit(node, add);
    }
  });
  function sync() {
    if (!visible()) {
      mutations.disconnect();
      for (const card of cards.keys()) remove(card);
      observer?.disconnect();
      observer = null;
      flush();
    } else if (!observer) {
      observer = new IntersectionObserver(update, {threshold:0.5});
      root.querySelectorAll(selector).forEach(add);
      mutations.observe(root, {childList:true, subtree:true});
    }
  }
  document.addEventListener("visibilitychange", sync, {signal});
  window.addEventListener("pagehide", () => { away = true; sync(); }, {signal});
  window.addEventListener("pageshow", event => {
    if (event.persisted) { away = false; sync(); }
  }, {signal});
  window.addEventListener("orysa:depart", () => {
    away = true;
    sync();
    sizes?.disconnect();
    scope.abort();
  }, {once:true});
  sync();
})();
