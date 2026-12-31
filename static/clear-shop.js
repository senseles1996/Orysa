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
  const params = new URLSearchParams(location.search);
  const nav = make("nav","store-tabs");
  nav.setAttribute("aria-label",label("Магазин","Shop"));
  for (const [path,name] of [["/shop",label("Каталог","Catalogue")],["/shop/runway",label("Подіум","Runway")],
      ["/marketplace",label("Маркетплейс","Marketplace")]]) {
    const anchor=make("a",path==="/marketplace"?"shop-market":"",name);
    anchor.href=path;
    if(location.pathname===path) anchor.setAttribute("aria-current","page");
    nav.append(anchor);
  }
  head.querySelector(".runway-link")?.remove();
  head.after(nav);
  if (market) main.querySelector(".catalog-fallback")?.remove();
  const query = make("input","shop-query");
  query.type = "search";
  query.placeholder = label("Знайти річ", "Find an item");
  query.setAttribute("aria-label", query.placeholder);
  query.autocomplete = "off";
  query.value=params.get("q")?.slice(0,90)||"";
  function updateUrl(state, q, category, collection) {
    const oldURL=location.href;
    const url=new URL(oldURL);
    // A new marketplace query exits any earlier edition deep link. Leaving
    // the fragment behind would keep its hidden card highlighted and could
    // focus an obsolete result on reload or Back.
    const clearEdition=!!market && new URLSearchParams(url.hash.slice(1)).has("edition");
    if(clearEdition) url.hash="";
    url.searchParams.delete("piece");
    url.searchParams.delete("look");
    if(collection) url.searchParams.set("collection",collection); else url.searchParams.delete("collection");
    if(q) url.searchParams.set("q",q); else url.searchParams.delete("q");
    if(category) url.searchParams.set("slot",category); else url.searchParams.delete("slot");
    try {
      history.replaceState({...history.state,...state},"",url);
      // replaceState does not dispatch hashchange; notify the existing
      // edition-link cleanup without pushing a new browser history entry.
      if(clearEdition) window.dispatchEvent(new HashChangeEvent("hashchange",{
        oldURL,newURL:location.href
      }));
    }catch{}
    sharedSearch();
  }
  function sharedSearch() {
    for (const a of main.querySelectorAll('.store-tabs a, .market-tabs a')) {
      if(!['/shop','/marketplace'].includes(a.pathname))continue;
      const u=new URL(a.pathname===location.pathname && a.closest(".store-tabs") ? location.href : a.href);
      if(query.value.trim()) u.searchParams.set('q',query.value.trim());
      else u.searchParams.delete('q');
      a.href=u.pathname+u.search;
    }
  }
  if (market) {
    head.querySelector("h1").textContent=label("Магазин","Shop");
    // The personal GLB preview button may share a row with the heading.
    const headingFor=grid=>{
      const before=grid.previousElementSibling;
      return before?.matches(".market-tools")?before.querySelector("h2"):before;
    };
    const showcase=main.querySelector(".basic3d-grid");
    const header=showcase && headingFor(showcase);
    if(header?.matches("h2"))header.textContent=label("3D · Лише огляд","3D · Preview only");
    const feedback=make('div','shop-feedback');
    const note=make('span','shop-results');
    note.setAttribute("role","status");
    const clear=make("button","shop-reset",label("Скинути","Reset"));
    clear.type="button";
    feedback.append(note,clear);
    market.before(query,feedback);
    const cards=[...main.querySelectorAll('.market-card,.basic3d-card')];
    for(const card of cards) {
      if(card.matches('.basic3d-card')) {
        const badge=card.querySelector('.rarity-tag'), info=card.querySelector('.market-meta');
        if(badge)badge.textContent=label("3D · Огляд","3D · Preview");
        if(info)info.textContent=label("Поверніть модель пальцем. Лише для перегляду.","Drag to rotate. Display only.");
        continue;
      }
      const key=card.dataset.piece;
      if(!key || !stylePieces.some(c=>c[0]===key))continue;
      const link=make('a','market-compare',label("Базова річ у каталозі","Base item in catalogue"));
      link.href='/shop?piece='+encodeURIComponent(key);
      card.append(link);
    }
    function search(){
      const q=query.value.trim().toLocaleLowerCase();
      for(const card of cards) {
        const piece=stylePieces.find(p=>p[0]===card.dataset.piece);
        const name=card.querySelector("strong,h3")?.textContent||card.textContent;
        card.hidden=!([name,card.dataset.piece,...(piece||[])].join(" ").toLocaleLowerCase().includes(q));
      }
      for(const grid of main.querySelectorAll('.item-grid')) {
        if(!grid.querySelector('.market-card,.basic3d-card'))continue;
        grid.hidden=!grid.querySelector(':scope > :not([hidden])');
        const title=headingFor(grid);
        if(title?.matches('h2'))title.hidden=grid.hidden;
      }
      const n=cards.filter(c=>!c.hidden).length;
      feedback.hidden=!q;
      note.textContent=n?label("Знайдено · ","Results · ")+n:label("Спробуйте пошук у каталозі","Try searching the catalogue");
      sharedSearch();
    }
    query.oninput=()=>{search();updateUrl({},query.value.trim());};
    clear.onclick=()=>{query.value="";query.oninput();query.focus();};
    search();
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
  const wardrobe = make("a","shop-closet",label("Гардероб","Wardrobe"));
  const defaultWardrobe=guest?"/login#wardrobe":"/me?tab=wardrobe";
  wardrobe.href=defaultWardrobe;
  if(guest)head.querySelector("h1").after(wardrobe);
  else {
    const routes=make("nav","shop-personal");
    routes.setAttribute("aria-label",label("Мій образ","My look"));
    const room=make("a","",label("Мій світ","My world"));
    room.href="/me?tab=world";
    const studio=make("a","",label("3D-студія","3D Studio"));
    studio.href="/me?tab=studio";
    routes.append(room,wardrobe,studio);
    head.after(routes);
  }
  // Replace the automatic index (including a dead link to collapsed history)
  // with filters that do not require horizontal swiping.
  main.querySelector(":scope > .toc-rail")?.remove();
  const controls = make("div", "shop-controls");
  const choose = make("select", "shop-filter");
  choose.setAttribute("aria-label", label("Категорія речей", "Item category"));
  choose.add(new Option(label("Усі речі", "All items"), ""));
  const result = make("p","shop-results");
  result.setAttribute("role","status");
  const reset = make("button","shop-reset",label("Скинути","Reset"));
  reset.type = "button";
  controls.append(query,choose);
  const collections=make("div","shop-collections");
  collections.setAttribute("role","group");
  collections.setAttribute("aria-label",label("Колекції","Collections"));
  const collectionsById=new Map([
    ["",label("Усі","All")],["orysa","Orysa"],["sofia","Sofia"],["ss27","SS27"],["atelier","Atelier"]
  ]);
  if(!guest)collectionsById.set("owned",label("Мої","Mine"));
  for(const [key,name] of collectionsById) {
    const tab=make("button","",name);
    tab.type="button";
    tab.dataset.collection=key;
    if(key==="atelier")tab.setAttribute("aria-label","Andrii Atelier");
    if(key==="owned")tab.setAttribute("aria-label",label("Мої речі","My items"));
    tab.onclick=()=>{
      if(collection===key&&!target)return;
      collection=key;
      target=null;
      filter(true);
    };
    collections.append(tab);
  }
  const feedback = make("div","shop-feedback");
  feedback.append(result,reset);
  const wallet = make("button", "shop-wallet");
  wallet.type = "button";
  const coins=Number(balance.dataset.balance ?? balance.textContent.trim());
  const canBuy=!guest && balance.dataset.purchase!=="0";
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
  if(!guest) {
    const links=make("div","shop-earn");
    for(const [path,text] of [["/missions",label("Заробити монети","Earn coins")],["/wallet",label("Гаманець","Wallet")]]) {
      const a=make("a","",text);
      a.href=path;
      links.append(a);
    }
    intro.after(links);
  }
  const guide=make("a","shop-guide",label("−10% за образ на подіумі","10% off a runway look"));
  guide.href="/shop/runway";
  reset.before(guide);
  const scope=make("p","shop-scope");
  const mine=make("a","",label("Мої 3D","My 3D"));
  mine.href=guest?"/login#mine":"/model#mine";
  const collectionOnly=label("Лише для колекції. Примірка на особистій 3D-моделі недоступна.",
    "Collection only. This item cannot be tried on with a personal 3D model.");
  const roomHint=label("Щоб змінити фон кімнати, виберіть сцену в гардеробі та збережіть її.",
    "To change your room background, select the scene in your wardrobe and save it.");
  const fittingHint=label("Для примірки виберіть сумісну модель у «Мої 3D» в цьому браузері. Крій і колір можуть відрізнятися.",
    "To try this on, select a compatible model in My 3D in this browser. Cut and colour may vary.");
  function describe(entry) {
    const slot=entry?.card.dataset.slot || choose.value;
    let text=label("Покупка додає річ до колекції. Ваш образ автоматично не зміниться.",
      "Purchases add items to your collection. Your outfit stays the same until you change it.");
    if(slot==="scene") text=roomHint;
    else if(["hair_style","accessory"].includes(slot) || entry?.fits===false) text=collectionOnly;
    else if(entry?.fits || slot==="fit3d") text=fittingHint;
    else if(!entry && hasFitting) text=label(
      "Для примірки позначених речей вибери сумісну модель у «Мої 3D».",
      "Choose a compatible model in My 3D to try on marked items.");
    if(!guest && !canBuy) text=label("Покупки й «Мої 3D» доступні для особистих акаунтів від 18 років.",
      "Purchases and My 3D require a personal account aged 18 or over.");
    if(guest && text.includes(mine.textContent)) text+=" "+label("Потрібен вхід в особистий акаунт 18+.","Sign in with an 18+ personal account.");
    if(collection==="atelier")text="Andrii Atelier · "+text;
    if(scope.textContent===text)return;
    const parts=text.split(mine.textContent);
    if(parts.length===2 && (canBuy||guest))scope.replaceChildren(parts[0],mine,parts[1]);
    else scope.textContent=text;
  }
  nav.after(details, scope, controls, collections, feedback);
  const groups = [
    ["top", label("Верхній одяг", "Tops")],
    ["bottoms", label("Низ", "Bottoms")],
    ["shoes", label("Взуття", "Footwear")],
    ["accessory", label("Аксесуари", "Accessories")],
    ["hair_style", label("Зачіски", "Hair")],
    ["scene", label("Кімнати", "Rooms")]
  ];
  const rank = card => groups.findIndex(([key]) => key === card.dataset.slot);
  const headings = [label("Рідкісні", "Rare"), label("Епічні", "Epic"), label("Легендарні", "Legendary"), label("Базові речі","Essentials")];
  for (const [key, name] of groups) {
    if (main.querySelector('.item-card[data-slot="' + key + '"]')) choose.add(new Option(name, key));
  }
  const catalogue=[];
  let hasFitting=false;
  const requestedLook=params.get("look");
  let target=params.get("piece");
  // A scene uses a full room background. Keep the server icon in its
  // square until scrolling or filtering brings that card near the viewport.
  function showRoom(stage) {
    const room=make("span","room-art");
    room.dataset.scene=stage.closest(".item-card").dataset.piece;
    stage.append(room);
  }
  const roomPreviews=typeof IntersectionObserver==="function" && new IntersectionObserver((entries,observer)=>{
    for(const entry of entries) {
      if(!entry.isIntersecting)continue;
      observer.unobserve(entry.target);
      showRoom(entry.target);
    }
  },{rootMargin:"240px 0px"});
  rails.forEach((rail, index) => {
    if (headings[index]) rail.previousElementSibling.textContent = headings[index];
    for (const card of [...rail.children].sort((a, b) => rank(a) - rank(b))) {
      const stage = card.querySelector(".item-stage");
      const title = card.querySelector("strong");
      const go = card.querySelector(".btn-try");
      const piece = card.dataset.piece;
      if (!stage || !title || !go || !piece) continue;
      rail.append(card);
      if (card.dataset.slot==="scene") {
        if(roomPreviews && target!==piece)roomPreviews.observe(stage);
        else showRoom(stage);
      } else if (typeof addGarmentPicture === "function") addGarmentPicture(stage, piece);
      const original=title.textContent;
      const description=stylePieces.find(([key]) => key===piece);
      if (!uk) title.textContent=description?.[2]||piece.replaceAll("_"," ").replace(/^./,c=>c.toUpperCase());
      const price = card.querySelector(".price-tag");
      const buy = card.querySelector(".btn-price");
      const name = title.textContent.trim();
      const owned = !guest && (card.dataset.owned === "1" ||
        (card.dataset.owned === undefined && !!card.querySelector(".owned-tag")));
      const cost = Number(card.dataset.price ?? (price || buy)?.textContent.trim());
      const looks = (card.dataset.looks || card.dataset.look || "").split(",").filter(n=>/^[1-6]$/.test(n));
      const collection = piece.startsWith("sofia_") ? "sofia" : piece.startsWith("orysa_") ? "orysa" : looks.length ? "ss27" : "";
      const atelier=card.dataset.atelier;
      const terms = [original,name,piece,...(description||[]),collection];
      if(atelier)terms.push("Andrii Atelier",atelier);
      const entry={card,owned,collection,terms:terms.join(" ").toLocaleLowerCase(),looks,go};
      catalogue.push(entry);
      const tag=card.querySelector(".owned-tag");
      if(tag)tag.lastChild.textContent=owned?label(" У колекції"," In collection"):label("Безкоштовно","Free");
      if (price && canBuy) {
        if(Number.isFinite(coins)&&Number.isFinite(cost)&&coins<cost) {
          const need=make("a","shop-need",label("Бракує ","Need ")+(cost-coins)+" OC");
          entry.need=need;
          need.href="/missions#shop="+encodeURIComponent(piece);
          need.setAttribute("aria-label",need.textContent+" · "+label("Заробити на місіях","Earn coins on missions"));
          price.after(need);
        }
      }
      if (buy) {
        buy.setAttribute("aria-label", label("Купити ", "Buy ") + name + " · " + buy.textContent.trim() + label(" монет", " coins"));
        buy.prepend(document.createTextNode(label("Купити ", "Buy ")));
        if(buy.form?.dataset.confirm && Number.isFinite(coins) && Number.isFinite(cost) && coins>=cost) {
          const question=label(
            "Додати «"+name+"» до колекції за "+cost+" OC? Залишиться "+(coins-cost)+" OC.",
            "Add “"+name+"” to your collection for "+cost+" OC? You’ll have "+(coins-cost)+" OC left."
          );
          entry.confirm=hint=>{buy.form.dataset.confirm=question+" "+hint;};
          entry.confirm(card.dataset.slot==="scene"?roomHint:["accessory","hair_style"].includes(card.dataset.slot)?
            collectionOnly:label("Покупка не змінить образ автоматично.","This won’t change your outfit automatically."));
        }
      }
      entry.href=(guest ? "/login#piece=" : "/me?tab=wardrobe&piece=") + encodeURIComponent(piece);
      go.href=entry.href;
      go.className = "shop-open";
      const garment=["top","bottoms","shoes"].includes(card.dataset.slot);
      const openLabel=guest ? label("Увійти","Sign in") :
        owned && garment ? label("Скласти образ","Build a look") : label("Переглянути","Preview");
      go.setAttribute("aria-label", openLabel+" · "+name+" · "+label("Гардероб","Wardrobe"));
      stage.append(make("span","shop-fit",openLabel));
      go.replaceChildren(stage, title);
      card.prepend(go);
      if (looks.length) {
        if(buy?.form) {
          const context=make("input","");
          context.type="hidden";
          context.name="runway";
          context.disabled=true;
          buy.form.append(context);
          entry.context=context;
        }
        const row=make("div","shop-looks");
        row.append(make("span","",label("Подіум","Runway")));
        for(const number of looks) {
          if(!studioRunwayCast[number])continue;
          const outfit = make("a","shop-outfit","0"+number);
          outfit.href = "/shop/runway?look="+number+"&piece="+encodeURIComponent(piece);
          outfit.setAttribute("aria-label",name+" · "+label("Образ ","Look ")+"0"+number);
          row.append(outfit);
        }
        if(row.childElementCount>1)card.append(row);
      }
    }
  });
  if(!catalogue.some(({card})=>card.dataset.piece===target)) target=null;
  if(target) query.value="";
  const group=params.get("slot")??history.state?.shopCategory;
  const initial=params.get("collection")??group;
  let collection=!target&&collectionsById.has(initial)?initial:"";
  if(!target && [...choose.options].some(o=>o.value===group)) choose.value=group;
  // A shared entitlement (e.g. cargo) has different colours in different
  // outfits. Keep the image, outfit builder link and purchase route together.
  function styleLook(entry) {
    const {looks,card,context,href,go}=entry;
    const look=target && looks.includes(requestedLook)?requestedLook:collection==="ss27"?looks[0]:"";
    if(look===entry.look)return;
    entry.look=look;
    go.href=look?href+"&runway="+look:href;
    if(entry.need)entry.need.href="/missions#shop="+encodeURIComponent(card.dataset.piece)+(look?"&look="+look:"");
    if(context) {
      context.value=look;
      context.disabled=!look;
    }
    if(looks.length && typeof addGarmentPicture==="function") {
      const stage=card.querySelector(".item-stage");
      stage.querySelector(".garment-photo")?.remove();
      addGarmentPicture(stage,card.dataset.piece,look,card.dataset.slot);
    }
    entry.swatch?.remove();
    if(!look)return;
    const color=card.dataset.colors?.split(",")[looks.indexOf(look)];
    const swatch=make("span","shop-swatch",label("Колір образу 0","Look colour 0")+look);
    if(/^#[a-f\d]{6}$/i.test(color))swatch.style.setProperty("--swatch",color);
    go.after(swatch);
    entry.swatch=swatch;
  }
  function filter(save = false) {
    const text = query.value.trim().toLocaleLowerCase();
    main.classList.toggle("shop-focus",!!target);
    wardrobe.href=defaultWardrobe;
    describe(target && catalogue.find(entry=>entry.card.dataset.piece===target));
    reset.textContent=target?label("Усі речі","All items"):label("Скинути","Reset");
    let count = 0;
    for (const tab of collections.children) {
      tab.setAttribute("aria-pressed", String(tab.dataset.collection===collection));
    }
    for(const entry of catalogue) {
      const {card}=entry;
      const matches=collection==="owned" ? entry.owned : collection==="atelier" ?
        !!card.dataset.atelier : !collection || entry.collection===collection;
      const inCategory=choose.value==="fit3d" ? entry.fits : !choose.value || card.dataset.slot===choose.value;
      card.hidden=target ? card.dataset.piece!==target : !matches || !inCategory || !entry.terms.includes(text);
      if(!card.hidden) {
        count++;
        if(entry.looks.length)styleLook(entry);
        if(target) wardrobe.href=entry.go.getAttribute("href");
      }
    }
    for (const rail of rails) {
      const empty = !rail.querySelector(".item-card:not([hidden])");
      rail.hidden = rail.previousElementSibling.hidden = empty;
    }
    guide.hidden=collection!=="ss27"||count===0;
    result.hidden=!guide.hidden;
    feedback.hidden = !text && !choose.value && !target && !collection;
    result.textContent = target ? label("Деталі речі","Item details") :
      count ? label("Знайдено · ","Results · ") + count
      : label("Таких речей немає","No matching items");
    if (save) updateUrl({shopCategory:choose.value},query.value.trim(),choose.value,collection);
    else sharedSearch();
  }
  reset.onclick = () => {
    target=null;query.value = choose.value = collection = "";
    filter(true);
    query.focus({preventScroll:true});
  };
  choose.addEventListener("change", () => {target=null; filter(true);});
  query.addEventListener("input", () => {target=null; filter(true);});
  window.addEventListener("pageshow", () => filter());
  filter();
  // Capability is per garment. The owner and active local rig are resolved only
  // in the wardrobe. Keep the catalogue usable if the optional module is offline.
  if(guest || canBuy) import("/static/personal-fit.js?v=1").then(({canFit})=>{
    const badge=label("Мої 3D","My 3D");
    for(const entry of catalogue) {
      const {card,go}=entry;
      const {piece,slot}=card.dataset;
      if(!["top","bottoms","shoes"].includes(slot))continue;
      entry.fits=canFit(slot,piece);
      if(!entry.fits) {entry.confirm?.(collectionOnly);continue;}
      hasFitting=true;
      go.querySelector(".item-stage").append(make("span","shop-3d",badge));
      if(canBuy && !entry.owned){
        const fit=label("Приміряти","Try on");
        go.querySelector(".shop-fit").textContent=fit;
        go.setAttribute("aria-label",fit+" · "+go.querySelector("strong").textContent+" · "+wardrobe.textContent);
      }
      go.setAttribute("aria-label",go.getAttribute("aria-label")+" · "+badge);
      entry.terms+=" "+badge.toLocaleLowerCase();
      entry.confirm?.(label(
        "На активній сумісній моделі в «Мої 3D» крій і колір можуть відрізнятися. Щоб змінити образ, натисніть «Одягнути» в гардеробі.",
        "Cut and colour may vary on your active compatible model in My 3D. Choose Wear in the wardrobe to change your outfit."));
    }
    if(hasFitting) {
      choose.add(new Option(label("Примірка 3D","3D try-on"),"fit3d"),1);
      if(!target && group==="fit3d" && new URLSearchParams(location.search).get("slot")==="fit3d") choose.value="fit3d";
    }
    filter();
  },()=>{});
})();
