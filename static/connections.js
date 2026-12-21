// The server owns filtering and visibility. Keep the keyboard open while
// typing, with ordinary GET links and a working search form as fallback.
(() => {
  const root = document.querySelector(".cx-directory");
  if (!root) return;
  const form = root.querySelector("form");
  const input = form.elements.q;
  const results = root.querySelector(".cx-results");
  const status = root.querySelector(".cx-status");
  const uk = document.documentElement.lang === "uk";
  const csrf = doc => doc.querySelector('meta[name="csrf-token"]')?.content;
  let timer, request;

  function cancel() {
    clearTimeout(timer);
    request?.abort();
    request = null;
    results.removeAttribute("aria-busy");
  }
  function target(tab) {
    const url = new URL(form.action);
    url.searchParams.set("tab", tab);
    const term = input.value.trim();
    if (term) url.searchParams.set("q", term);
    return url;
  }
  async function search() {
    cancel();
    const url = target(form.elements.tab.value);
    const controller = new AbortController();
    request = controller;
    results.setAttribute("aria-busy", "true");
    const deadline = setTimeout(() => controller.abort(), 9000);
    try {
      const response = await fetch(url, {signal:controller.signal, cache:"no-store"});
      if (request !== controller) return;
      if (response.redirected) { location.replace(url); return; }
      if (!response.ok) throw Error();
      const html = await response.text();
      if (request !== controller) return;
      const doc = new DOMParser().parseFromString(html, "text/html");
      if (!csrf(document) || csrf(doc) !== csrf(document) ||
          doc.documentElement.lang !== document.documentElement.lang) {
        location.replace(url);
        return;
      }
      const next = doc.querySelector(".cx-results");
      if (!next) throw Error();
      history.replaceState(history.state, "", url);
      results.replaceChildren(...next.childNodes);
      results.querySelectorAll("canvas[data-studio-preview]").forEach(canvas => paintIdentity(canvas));
      status.textContent = "";
      const count = results.querySelectorAll(".cx-person").length;
      document.getElementById("live-region").textContent =
        results.querySelector(".cx-empty p")?.textContent || (uk ? "На сторінці " : "On this page ") + count;
    } catch {
      if (request !== controller) return;
      status.textContent = uk ? "Не вдалося оновити список. Натисніть пошук ще раз." :
        "Could not update the list. Press Search to retry.";
    } finally {
      clearTimeout(deadline);
      if (request === controller) cancel();
    }
  }
  input.addEventListener("input", event => {
    cancel();
    if (!event.isComposing) timer = setTimeout(search, 260);
  });
  form.addEventListener("submit", event => { event.preventDefault(); search(); });
  root.addEventListener("click", event => {
    const tab = event.target.closest(".cx-tabs a");
    if (tab) tab.href = target(new URL(tab.href).searchParams.get("tab"));
    if (event.target.closest("a")) cancel();
  });
  window.addEventListener("pagehide", cancel);
  window.addEventListener("pageshow", event => {
    if (event.persisted) location.reload();
  });
})();
