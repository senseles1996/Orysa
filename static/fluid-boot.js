try {
  const mode = localStorage.getItem("orysa-fluid");
  if (mode === "calm" || mode === "fluid" || mode === "lively" || mode === "off")
    document.documentElement.dataset.fluid = mode;
} catch (e) {}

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
