try {
  const mode = localStorage.getItem("orysa-fluid");
  if (mode === "calm" || mode === "fluid" || mode === "lively" || mode === "off")
    document.documentElement.dataset.fluid = mode;
} catch (e) {}

// The browser may reveal or replace the document before deferred app.js
// runs. A cancelled snapshot rejects ready even without a shared element.
for (const event of ["pagereveal", "pageswap"]) {
  window.addEventListener?.(event, e => e.viewTransition?.ready?.catch(() => {}));
}

// A cross-document snapshot captures taps until its last animation ends.
// Bound that wait on peer tabs even when a heavy profile stalls the first
// frame. Read the active mode without forcing layout during page reveal.
(() => {
  const schedule = window.setTimeout.bind(window);
  const cancel = window.clearTimeout.bind(window);
  window.addEventListener?.("pagereveal", event => {
    const vt = event.viewTransition;
    if (!vt?.finished || !vt.skipTransition) return;
    const mode = document.documentElement.dataset.fluid;
    const duration = {off: 0, lively: 150, calm: 420}[mode] ?? 240;
    const from = (event.activation || window.navigation?.activation)?.from?.url;
    const timer = schedule(() => {
      if (vt.types?.has?.("tab-next") || vt.types?.has?.("tab-prev")) {
        vt.skipTransition();
        return;
      }
      // Deferred app.js can miss pagereveal on a cold load. In that case
      // use the actual dock links rather than assuming every profile is a tab.
      if (!from) return;
      const previous = new URL(from);
      if (previous.origin !== location.origin || previous.pathname === location.pathname) return;
      const tabs = Array.from(document.querySelectorAll("nav.bottom-nav:not([data-guest]) > a"), a => a.pathname);
      if (tabs.includes(previous.pathname) && tabs.includes(location.pathname)) vt.skipTransition();
    }, duration + 60);
    const done = () => cancel(timer);
    vt.finished.then(done, done);
  });
})();

// Install before page scripts and before portable radio wraps page timers.
// A navigation must not silently cancel the deadline of an in-flight request.
(() => {
  if (typeof AbortSignal === "undefined" || typeof AbortController !== "function" ||
      typeof AbortSignal.timeout === "function") return;
  const schedule = window.setTimeout.bind(window);
  Object.defineProperty(AbortSignal, "timeout", {
    configurable: true, writable: true,
    value(milliseconds) {
      if (!Number.isSafeInteger(milliseconds) || milliseconds < 0 || milliseconds > 2147483647)
        throw new RangeError("Invalid request timeout");
      const controller = new AbortController();
      schedule(() => controller.abort(new DOMException("Request timed out", "TimeoutError")), milliseconds);
      return controller.signal;
    }
  });
})();

// No third-party client, page URL, user text or error message. One report per page.
(() => {
  if (!document.querySelector('meta[name="orysa-diagnostics"]')) return;
  const token = document.querySelector('meta[name="csrf-token"]')?.content;
  if (!token) return;
  function report(event) {
    if (!event.filename || !event.lineno) return;
    const src = new URL(event.filename, location.href);
    if (src.origin !== location.origin || !/^\/static\/[a-z-]+\.js$/.test(src.pathname)) return;
    removeEventListener("error", report);
    fetch("/diagnostics/client", {
      method:"POST", credentials:"same-origin", redirect:"error",
      headers:{"Content-Type":"application/json", "X-CSRF-Token":token},
      body:JSON.stringify({file:src.pathname.slice(8), line:event.lineno})
    }).catch(() => {});
  }
  addEventListener("error", report);
})();
