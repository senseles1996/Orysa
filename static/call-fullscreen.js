// Повноекранний дзвінок: під час відеорозмови кнопки керування самі
// ховаються після кількох секунд без дотику й повертаються від дотику —
// як у FaceTime/Telegram. Сигналізації WebRTC цей файл не торкається:
// лише спостерігає атрибути картки, які виставляє calls.js.
(function () {
  "use strict";
  var card = document.querySelector("[data-call-target]");
  if (!card) return;
  var IDLE_MS = 3500;
  var timer = null;
  function active() {
    return card.hasAttribute("data-remote-video") &&
           card.dataset.connection === "connected" && card.hasAttribute("data-busy") &&
           !card.hasAttribute("data-floating") && !card.hasAttribute("data-peer-camera-off") &&
           !card.querySelector(".call-quality[open], .shared-runway:not([hidden]), .call-playback:not([hidden]), [aria-busy=true], :focus-visible");
  }
  function arm() {
    if (timer !== null) clearTimeout(timer);
    timer = null;
    card.classList.remove("controls-idle");
    if (!active()) return;
    timer = setTimeout(function () {
      timer = null;
      if (active()) card.classList.add("controls-idle");
    }, IDLE_MS);
  }
  ["pointerdown", "touchstart", "mousemove", "focusin", "focusout", "keydown"].forEach(function (type) {
    card.addEventListener(type, arm, { passive: true });
  });
  new MutationObserver(records => {
    if (records.some(r => r.oldValue !== r.target.getAttribute(r.attributeName))) arm();
  }).observe(card, {
    subtree: true, attributes: true, attributeOldValue: true,
    attributeFilter: ["data-remote-video", "data-peer-camera-off", "data-busy", "data-connection", "data-floating", "open", "hidden", "aria-busy", "data-state"]
  });
  arm();
})();
