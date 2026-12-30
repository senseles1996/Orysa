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
  let timer, request, deciding = false;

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
  async function search(url = target(form.elements.tab.value), notice = "") {
    if (deciding) return;
    cancel();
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
      const {cxReturn, ...state} = history.state || {};
      history.replaceState(state, "", url);
      results.replaceChildren(...next.childNodes);
      const tabs = results.querySelector(".cx-tabs");
      tabs?.classList.add("mobile-tab-row");
      const selected = tabs?.querySelector("[aria-current=page]");
      if (selected && tabs.scrollWidth > tabs.clientWidth) {
        const a = selected.getBoundingClientRect(), b = tabs.getBoundingClientRect();
        if (a.right > b.right || a.left < b.left) tabs.scrollLeft += a.left - b.left - (b.width-a.width)/2;
      }
      results.querySelectorAll("canvas[data-studio-preview]").forEach(canvas => paintIdentity(canvas));
      status.textContent = notice;
      const count = results.querySelectorAll(".cx-person").length;
      document.getElementById("live-region").textContent =
        results.querySelector(".cx-empty p")?.textContent || (uk ? "На сторінці " : "On this page ") + count;
    } catch {
      if (request !== controller) return;
      status.textContent = [notice, uk ? "Не вдалося оновити список. Натисніть пошук ще раз." :
        "Could not update the list. Press Search to retry."].filter(Boolean).join(" ");
    } finally {
      clearTimeout(deadline);
      if (request === controller) cancel();
    }
  }
  // Delegate to the stable container because a search replaces individual forms.
  // Never retry a write on timeout. Read back the actual inbox instead.
  results.addEventListener("submit", async event => {
    const decision = event.target;
    if (event.defaultPrevented || !decision.closest(".cx-decisions") || typeof postJson !== "function") return;
    event.preventDefault();
    if (deciding) return;
    cancel();
    deciding = true;
    const active = document.activeElement === decision.querySelector("button");
    const buttons = results.querySelectorAll(".cx-decisions button");
    buttons.forEach(button => { button.disabled = true; });
    const controller = new AbortController();
    const deadline = setTimeout(() => controller.abort(), 10000);
    const wasLast = results.querySelectorAll(".cx-person").length === 1;
    const page = Number(decision.elements.page.value);
    let notice, done = false;
    try {
      const data = await postJson(decision.action, {}, controller.signal);
      if (!data.ok || typeof data.approved !== "boolean") throw Error();
      done = true;
      notice = data.approved ? (uk ? "Запит прийнято" : "Request accepted")
        : (uk ? "Запит відхилено" : "Request declined");
    } catch (error) {
      if (error.rejected && error.status === 404) {
        done = true;
        notice = uk ? "Запит уже недоступний" : "Request no longer available";
      } else {
        notice = error.rejected ? error.message :
          (uk ? "Не вдалося підтвердити дію. Перевірте список." : "Action unconfirmed. Check the list.");
      }
    } finally {
      clearTimeout(deadline);
      deciding = false;
    }
    if (done) decision.closest("li").remove();
    const url = target("requests");
    if (page > 1 && input.value.trim() === decision.elements.q.value) {
      const next = done && wasLast ? page - 1 : page;
      if (next > 1) url.searchParams.set("page", next);
    }
    if (active && document.activeElement === document.body) {
      status.tabIndex = -1;
      status.focus({preventScroll:true});
    }
    status.textContent = notice;
    await search(url, notice);
    buttons.forEach(button => { button.disabled = false; });
  });
  input.addEventListener("input", event => {
    cancel();
    if (!event.isComposing) timer = setTimeout(search, 260);
  });
  form.addEventListener("submit", event => { event.preventDefault(); search(); });
  root.addEventListener("click", event => {
    const link = event.target.closest("a[href]");
    if (!link || event.defaultPrevented) return;
    const tab = link.closest(".cx-tabs");
    const term = input.value.trim();
    const pending = term !== (new URL(location.href).searchParams.get("q") || "");
    if (tab) link.href = target(new URL(link.href).searchParams.get("tab"));
    if (event.button || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey || link.target) return;
    // Results still belong to the previous query during debounce or a slow fetch.
    // Its page numbers are invalid for the new query.
    if (pending && link.closest(".cx-pages")) {
      event.preventDefault();
      search();
      return;
    }
    if (pending && (tab || link.closest(".cx-person,.cx-chat"))) {
      history.replaceState(history.state, "", target(form.elements.tab.value));
    }
    if (tab && link.href === location.href) {
      event.preventDefault();
      if (pending) search();
      return;
    }
    if (link.matches(".cx-person,.cx-chat")) {
      const cxReturn = {page:location.href, link:link.getAttribute("href"), top:link.getBoundingClientRect().top};
      try { history.replaceState({...history.state,cxReturn}, ""); } catch {}
    }
    cancel();
  });
  window.addEventListener("pagehide", cancel);
  window.addEventListener("pageshow", event => {
    if (event.persisted) { location.reload(); return; }
    const saved = history.state?.cxReturn;
    if (!saved || saved.page !== location.href || !Number.isFinite(saved.top)) return;
    requestAnimationFrame(() => {
      const link = [...results.querySelectorAll(".cx-person,.cx-chat")]
        .find(a => a.getAttribute("href") === saved.link);
      if (document.activeElement !== document.body || !root.isConnected) return;
      if (!link?.getClientRects().length) {
        input.focus({preventScroll:true});
        return;
      }
      const offset = link.getBoundingClientRect().top - saved.top;
      if (Math.abs(offset) > 1) scrollBy({top:offset,behavior:"instant"});
      link.focus({preventScroll:true});
    });
  });
})();
