/* Keep native GET forms, the original suggestion keyboard model and the
   server's visibility filters. Enhance only search and people listings. */
(() => {
  const form = document.querySelector('main > form.search-form:is([action="/search"],[action="/people"])');
  if (!form) return;
  const main = form.parentElement;
  const field = form.elements.namedItem("q");
  const submit = form.querySelector('button[type="submit"]');
  const uk = document.documentElement.lang === "uk";
  const people = form.getAttribute("action") === "/people";
  main.classList.add("find-view", people ? "find-people" : "find-all");
  // The keyboard covers the dock. Fit only the field and its scrolling
  // results to the visible part of the page, including vertical panning on iOS.
  const viewport = window.visualViewport;
  if (viewport) {
    const suggestions = main.querySelector(".search-matches");
    const header = document.querySelector("body > header.topbar");
    let frame;
    function fitSearch() {
      frame = 0;
      const editing = field === document.activeElement || suggestions?.contains(document.activeElement);
      const covered = innerHeight - viewport.height;
      if (!editing || viewport.scale !== 1 || covered < 80) {
        main.classList.remove("find-short");
        main.style.removeProperty("--find-covered");
        main.style.removeProperty("--find-room");
        return;
      }
      main.classList.toggle("find-short", viewport.height < 240);
      main.style.setProperty("--find-covered", Math.ceil(covered) + "px");
      const top = Math.max(viewport.offsetTop, main.classList.contains("find-short") ? 0 :
        header?.getBoundingClientRect().bottom || 0) + 4;
      const bottom = viewport.offsetTop + viewport.height - 8;
      const rect = form.getBoundingClientRect();
      // Leave one complete row under the input, even in landscape.
      const delta = Math.min(rect.top - top, Math.max(0, rect.bottom + 84 - bottom));
      if (Math.abs(delta) >= 1) window.scrollBy({top:Math.ceil(delta), behavior:"instant"});
      if (suggestions && !suggestions.hidden) {
        const room = bottom - suggestions.getBoundingClientRect().top;
        main.style.setProperty("--find-room", Math.max(44, Math.floor(room)) + "px");
      }
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(fitSearch);
    }
    viewport.addEventListener("resize", schedule);
    viewport.addEventListener("scroll", schedule, {passive:true});
    window.addEventListener("pageshow", schedule);
    main.addEventListener("focusin", schedule);
    main.addEventListener("focusout", schedule);
    if (suggestions) new MutationObserver(schedule).observe(suggestions, {attributeFilter:["hidden"]});
  }
  const label = document.createElement("span");
  label.className = "visually-hidden";
  label.textContent = submit.textContent;
  submit.replaceChildren(label);
  submit.title = label.textContent;
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.setAttribute("viewBox", "0 0 24 24");
  icon.setAttribute("aria-hidden", "true");
  icon.innerHTML = '<circle cx="10.5" cy="10.5" r="7"/><path d="M16 16l5 5"/>';
  submit.append(icon);
  if (people) {
    const heading = main.querySelector(".screen-head h1");
    const back = document.createElement("a");
    back.className = "find-back";
    back.href = "/search";
    back.setAttribute("aria-label", uk ? "До пошуку" : "Back to search");
    heading.before(back);
    if (document.documentElement.lang === "en") {
      field.placeholder = "Name or @username";
      field.setAttribute("aria-label", "Find people");
    }
    const empty = main.querySelector(".discover-grid .empty-state");
    if (empty) {
      const retry = document.createElement("a");
      retry.href = field.value ? "/people" : "/search";
      retry.textContent = field.value ? (uk ? "Усі люди" : "All people") : (uk ? "До пошуку" : "Back to search");
      empty.append(retry);
    }
    return;
  }
  const style = main.querySelector(".search-style");
  if (style) {
    const market = style.querySelector('a[href="/marketplace"]');
    const shop = style.querySelector('a[href="/shop"]');
    if (market) market.textContent = uk ? "Речі від авторів" : "Creator items";
    if (shop) shop.textContent = uk ? "Магазин Orysa" : "Orysa shop";
  }
  const matches = main.querySelector(".search-matches");
  const tabs = main.querySelector(":scope > .feed-tabs");
  if (!matches) return;
  const initial = field.value.trim();
  // Results must never be mistaken for matches to an edited query. Give a
  // way to abandon editing without storing the user's searches in storage.
  const reset = document.createElement("a");
  reset.href = "/search";
  reset.className = "find-reset";
  reset.textContent = uk ? "До пошуку" : "Back to search";
  if (tabs) {
    matches.after(reset);
    const selected = tabs.querySelector('[aria-current]');
    const links = Array.from(tabs.querySelectorAll('a'));
    function reveal(link) {
      if (!link || !tabs.clientWidth) return;
      const row = tabs.getBoundingClientRect(), item = link.getBoundingClientRect();
      if (item.left < row.left || item.right > row.right) {
        tabs.scrollBy({left:item.left + item.width / 2 - row.left - row.width / 2, behavior:'instant'});
      }
    }
    const align = () => requestAnimationFrame(() => reveal(tabs.contains(document.activeElement) ? document.activeElement : selected));
    window.addEventListener('pageshow', align);
    window.addEventListener('resize', align);
    document.fonts?.ready.then(align);
    tabs.addEventListener('keydown', event => {
      if (event.altKey || event.metaKey || event.ctrlKey || event.shiftKey) return;
      const index = links.indexOf(event.target);
      const step = getComputedStyle(tabs).direction === 'rtl' ? -1 : 1;
      const next = {ArrowLeft:index-step, ArrowRight:index+step, Home:0, End:links.length-1}[event.key];
      if (index < 0 || !Number.isInteger(next)) return;
      event.preventDefault();
      const target = links[(next + links.length) % links.length];
      target.focus({preventScroll:true});
      reveal(target);
    });
    const all = links.find(a => new URL(a.href).searchParams.get('tab') === 'all');
    const empty = main.querySelector(':scope > section.card.empty');
    if (empty && all && selected && selected !== all) {
      const retry = document.createElement('a');
      retry.className = 'find-everywhere';
      retry.href = all.href;
      retry.textContent = uk ? 'Шукати в усіх категоріях' : 'Search all categories';
      empty.prepend(retry);
      empty.querySelector('p').textContent = uk ? 'У цій категорії збігів немає' : 'No matches in this category';
    }
    const undo = document.createElement('button');
    undo.type = 'button';
    undo.className = 'find-undo';
    undo.textContent = uk ? 'Повернути результати' : 'Restore results';
    undo.addEventListener('click', () => {
      field.value = initial;
      field.dispatchEvent(new Event('input', {bubbles:true}));
      field.blur();
      requestAnimationFrame(() => {
        selected?.focus({preventScroll:true});
        reveal(selected);
      });
    });
    reset.before(undo);
    const updateUndo = () => { undo.hidden = field.value.trim() === initial; };
    field.addEventListener('input', updateUndo);
    window.addEventListener('pageshow', updateUndo);
    updateUndo();
  }
  const sync = () => {
    const changed = field.value.trim() !== initial;
    main.classList.toggle("find-editing", changed || !matches.hidden);
    reset.hidden = !changed;
  };
  field.addEventListener("input", sync);
  window.addEventListener("pageshow", sync);
  new MutationObserver(sync).observe(matches, {attributes:true, attributeFilter:["hidden"]});
  sync();
})();
