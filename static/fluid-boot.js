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
