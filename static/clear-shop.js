// The server decides ownership, price and purchase eligibility. Reuse its links,
// forms and confirmation handlers, including when filtering the catalogue.
(() => {
  const main = document.querySelector("main");
  const head = main?.querySelector(".screen-head");
  if (!head) return;
  const uk = document.documentElement.lang === "uk";
  const label = (ua, en) => uk ? ua : en;
  const make = (tag, name, text) => {
    const node = document.createElement(tag);
    node.className = name;
    if (text) node.textContent = text;
    return node;
  };
  const market = main.querySelector(".market-tabs");
  if (market) {
    main.classList.add("clear-market");
    // Move notification controls out of the purchase path. Preserve each real
    // form, including any active alert, the current price and the seller.
    for (const card of main.querySelectorAll(".market-card")) {
      const stage = card.querySelector(".market-stage");
      if (stage && card.dataset.piece && typeof addGarmentPicture === "function") {
        addGarmentPicture(stage, card.dataset.piece);
      }
      const alerts = [...card.querySelectorAll(":scope > .market-waitlist")];
      if (!alerts.length) continue;
      const group = make("details", "edition-alerts");
      const summary = make("summary", "", label("Сповіщення", "Alerts"));
      group.append(summary);
      alerts[0].before(group);
      group.append(...alerts);
      if (group.querySelector('[aria-pressed="true"]')) group.open = true;
    }
    // Keep the same destination when shopping from the marketplace as a guest.
    const link = main.querySelector('.empty-state a[href="/shop"]');
    const empty = link?.closest(".empty-state");
    if (empty && main.querySelector(".basic3d-grid, .market-card")) {
      empty.classList.add("market-availability");
      empty.querySelector(".muted")?.remove();
      empty.querySelector("p").textContent = label("Лімітованих видань поки немає", "No limited editions yet");
      link.textContent = label("До магазину", "Open shop");
    }
    if (!link && main.querySelector(".market-card")) {
      const shop = make("a", "shop-market", label("До магазину", "Open shop"));
      shop.href = "/shop";
      main.querySelector(".rules-card")?.before(shop);
    }
    const pets = market.querySelector('a[href$="?cat=pets"]');
    if (uk && pets) pets.textContent = "Улюбленці";
    return;
  }
  const rails = [...main.querySelectorAll(":scope > .item-rail")];
  const details = main.querySelector(":scope > .rules-card");
  const summary = details?.querySelector("summary");
  const balance = head.querySelector(".balance-pill");
  const intro = main.querySelector(":scope > .screen-sub");
  if (!rails.length || !summary || !balance || !intro || !rails.every(rail =>
      rail.previousElementSibling?.matches("h2"))) return;
  main.classList.add("clear-shop");
  const guest = !!document.querySelector(".bottom-nav[data-guest]");
  const runway = head.querySelector(".runway-link");
  if (runway) runway.textContent = label("Подіум","Runway");
  // Replace the automatic index (including a dead link to collapsed history)
  // with filters that do not require horizontal swiping.
  main.querySelector(":scope > .toc-rail")?.remove();
  const controls = make("div", "shop-controls");
  const choose = make("select", "shop-filter");
  choose.setAttribute("aria-label", label("Категорія речей", "Item category"));
  choose.add(new Option(label("Усі речі", "All items"), ""));
  const toMarket = make("a", "shop-market", label("Маркетплейс", "Marketplace"));
  toMarket.href = "/marketplace";
  const query = make("input","shop-query");
  query.type = "search";
  query.placeholder = label("Знайти річ", "Find an item");
  query.setAttribute("aria-label", query.placeholder);
  query.autocomplete = "off";
  const result = make("p","shop-results");
  result.setAttribute("role","status");
  const reset = make("button","shop-reset",label("Скинути","Reset"));
  reset.type = "button";
  controls.append(query,choose,toMarket);
  const feedback = make("div","shop-feedback");
  feedback.append(result,reset);
  const wallet = make("button", "shop-wallet");
  wallet.type = "button";
  wallet.append(...balance.childNodes);
  const walletName = label("Баланс монет", "Coin balance") + " " + wallet.textContent.trim()
    + ". " + summary.textContent.trim();
  wallet.setAttribute("aria-label", walletName);
  details.id ||= "shop-balance";
  wallet.setAttribute("aria-controls", details.id);
  const sync = () => wallet.setAttribute("aria-expanded", String(details.open));
  details.addEventListener("toggle", () => {
    sync();
    if (!details.open && details.contains(document.activeElement)) wallet.focus();
  });
  wallet.addEventListener("click", () => { details.open = !details.open; sync(); });
  sync();
  balance.replaceWith(wallet);
  summary.after(intro);
  head.after(details, controls, feedback);
  const groups = [
    ["top", label("Верхній одяг", "Tops")],
    ["bottoms", label("Низ", "Bottoms")],
    ["shoes", label("Взуття", "Footwear")],
    ["accessory", label("Аксесуари", "Accessories")],
    ["hair_style", label("Зачіски", "Hair")],
    ["scene", label("Кімнати", "Rooms")]
  ];
  const rank = card => groups.findIndex(([key]) => key === card.dataset.slot);
  const headings = [label("Рідкісні", "Rare"), label("Епічні", "Epic"), label("Легендарні", "Legendary")];
  for (const [key, name] of groups) {
    if (main.querySelector('.item-card[data-slot="' + key + '"]')) choose.add(new Option(name, key));
  }
  rails.forEach((rail, index) => {
    if (headings[index]) rail.previousElementSibling.textContent = headings[index];
    for (const card of [...rail.children].sort((a, b) => rank(a) - rank(b))) {
      const stage = card.querySelector(".item-stage");
      const title = card.querySelector("strong");
      const go = card.querySelector(".btn-try");
      const piece = card.dataset.piece;
      if (!stage || !title || !go || !piece) continue;
      rail.append(card);
      if (typeof addGarmentPicture === "function") addGarmentPicture(stage, piece);
      if (!uk && document.documentElement.lang === "en" && typeof stylePieces !== "undefined") {
        const english = stylePieces.find(([key]) => key === piece)?.[2];
        if (english) title.textContent = english;
      }
      const price = card.querySelector(".price-tag");
      const buy = card.querySelector(".btn-price");
      const name = title.textContent.trim();
      if (price && !guest) {
        price.title = label("Недостатньо монет", "Not enough coins");
        price.append(make("span", "visually-hidden", label(" монет. Недостатній баланс", " coins. Insufficient balance")));
      }
      if (buy) {
        buy.setAttribute("aria-label", label("Купити ", "Buy ") + name + " · " + buy.textContent.trim() + label(" монет", " coins"));
        buy.prepend(document.createTextNode(label("Купити ", "Buy ")));
      }
      go.href = (guest ? "/login" : "/avatar") + "#piece=" + encodeURIComponent(piece);
      go.className = "shop-open";
      go.setAttribute("aria-label", (guest ? label("Увійти для примірки · ","Sign in to try on · ")
          : label("У студії · ", "View in studio · ")) + name);
      go.replaceChildren(stage, title);
      card.prepend(go);
      if (card.dataset.look) {
        const outfit = make("a","shop-outfit",label("Образ ","Look ")+"0"+card.dataset.look);
        outfit.href = "/shop/runway?look=" + card.dataset.look;
        outfit.setAttribute("aria-label", name + " · " + outfit.textContent);
        card.append(outfit);
      }
    }
  });
  function filter(save = false) {
    const text = query.value.trim().toLocaleLowerCase();
    let count = 0;
    for (const rail of rails) {
      for (const card of rail.children) {
        card.hidden = (!!choose.value && card.dataset.slot !== choose.value) ||
          !card.querySelector("strong").textContent.toLocaleLowerCase().includes(text);
        if (!card.hidden) count++;
      }
      const empty = !rail.querySelector(".item-card:not([hidden])");
      rail.hidden = rail.previousElementSibling.hidden = empty;
    }
    feedback.hidden = !text && !choose.value;
    result.textContent = count ? label("Знайдено · ","Results · ") + count
      : label("Таких речей немає","No matching items");
    if (save) {
      try { history.replaceState({...history.state,shopCategory:choose.value}, ""); } catch {}
    }
  }
  reset.onclick = () => {
    query.value = choose.value = "";
    filter(true);
    query.focus({preventScroll:true});
  };
  if (history.state?.shopCategory) choose.value = history.state.shopCategory;
  choose.addEventListener("change", () => filter(true));
  query.addEventListener("input", () => filter());
  window.addEventListener("pageshow", () => filter());
  filter();
})();
