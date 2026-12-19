/* Keep the live editor and its native controls. Group secondary actions below
   the fitting rail and preserve the two separate photo permissions. */
(() => {
  // A fragment is never sent to the server. Migrate old bookmarks once,
  // including links shared before wardrobe selection moved into the profile.
  if(location.pathname==='/avatar'){
    const piece=/^#piece=([a-z0-9_]{1,48})$/.exec(location.hash)?.[1];
    const look=new URLSearchParams(location.search).get('runway');
    location.replace('/me?tab=wardrobe'+(piece?'&piece='+piece:/^[1-6]$/.test(look)?'&runway='+look:''));
    return;
  }
  const uk = document.documentElement.lang === "uk";
  const text = (ua, en) => uk ? ua : en;
  const studio = document.querySelector(".wardrobe.avatar-studio");
  const photo = document.getElementById("photo3d-root");
  if (studio) {
    const title = studio.querySelector(".studio-heading h1");
    const models = document.createElement("a");
    title.textContent = text("Примірка","Fitting");
    const account = document.querySelector('.bottom-nav a[href^="/profile/"]');
    models.href = account ? account.pathname+"#studio" : "/model";
    models.className = "studio-models";
    models.textContent = text("3D-студія", "3D Studio");
    title.after(models);
    const picker = studio.querySelector(".compact-picker");
    const more = picker.querySelector(".wardrobe-more");
    picker.setAttribute("role", "group");
    picker.setAttribute("aria-label", text("Що змінити", "Edit your look"));
    more.title = text("Зовнішність, аксесуари, поза й кімната", "Appearance, accessories, pose and room");
    picker.addEventListener("keydown", e => {
      if (e.key === "Escape" && more.getAttribute("aria-expanded") === "true") {
        more.click();
        more.focus();
      }
    });

    // A shop shortcut reveals the item, never applies or saves it. Only use
    // known button values. The original editor still checks locked inventory.
    function showPiece() {
      if (!location.hash.startsWith("#piece=")) return;
      const key = new URLSearchParams(location.hash.slice(1)).get("piece");
      const item = [...studio.querySelectorAll("button[data-avatar-value]")]
        .find(b => b.dataset.avatarValue === key && b.dataset.locked !== undefined);
      if (!item) return;
      const tab = [...picker.querySelectorAll("[data-avatar-section]")]
        .find(b => b.dataset.avatarSection === item.dataset.avatarField);
      if (!tab) return;
      tab.click();
      const catalog = item.closest("details");
      if (catalog) catalog.open = true;
      requestAnimationFrame(() => {
        if (!item.getClientRects().length) return;
        item.focus({preventScroll:true});
        item.classList.add("studio-target");
        item.addEventListener("blur", () => item.classList.remove("studio-target"), {once:true});
        item.scrollIntoView({block:"nearest", inline:"center"});
      });
    }
    const shop=document.createElement("a");
    shop.className="studio-shop-link";
    shop.href="/shop";
    shop.textContent=text("Магазин","Shop");
    const links=studio.querySelector(".studio-links");
    if (links) links.append(shop);
    for (const button of studio.querySelectorAll('button[data-locked="1"]')) {
      button.addEventListener("click",()=>{
        shop.href="/shop?piece="+encodeURIComponent(button.dataset.avatarValue);
        shop.textContent=text("У магазин","Find in shop");
      });
    }
    showPiece();
    window.addEventListener("hashchange", showPiece);

    const tools = studio.querySelector(".wardrobe-tools");
    if (tools) {
      const heading = document.createElement("h2");
      heading.className = "studio-share-title";
      heading.textContent = text("Поділитися образом", "Share your look");
      tools.before(heading);
    }
    const photoLink = studio.querySelector('.studio-links a[href="/photo3d"]');
    if (photoLink) photoLink.parentElement.prepend(photoLink);
  }
  if (photo) {
    // Keep the native form, CSRF token, cancellation and confirmation handlers.
    // A reset immediately writes to the saved profile, so separate it from upload.
    const reset = photo.querySelector('input[name="reset"]')?.form;
    if (reset) {
      const details = document.createElement("details");
      details.className = "studio-reset-options";
      const summary = document.createElement("summary");
      summary.textContent = text("Скинути пропорції", "Reset proportions");
      const warning = document.createElement("p");
      warning.textContent = text("Після підтвердження обличчя й статура повернуться до стандартних пропорцій. Одяг залишиться.", "Confirm to restore the default face and body proportions. Your outfit will stay the same.");
      reset.before(details);
      details.append(summary, warning, reset);
      reset.querySelector("button").textContent = text("Підтвердити скидання", "Confirm reset");
    }
    const heading = photo.querySelector("h1");
    const back = document.createElement("a");
    back.className = "studio-return";
    back.href = "/me?tab=wardrobe";
    back.textContent = text("Примірка", "Fitting");
    heading.setAttribute("aria-label", heading.textContent.trim());
    heading.append(back);
    // Keep both unselected checkboxes and their original, independent handlers.
    const copy = [
      ["photo3d-consent", text("Даю згоду на обробку мого фото на цьому пристрої для створення 3D-образу.", "I consent to my photo being processed on this device to create my 3D look.")],
      ["photo3d-own", text("Це моє фото. Мені є 18 років.", "This is my own photo. I am 18 or older.")],
      ["photo3d-file", text("Зробіть селфі при доброму освітленні. Тримайте обличчя в центрі.", "Use a well-lit selfie with your face centered.")]
    ];
    for (const [id, label] of copy) {
      const input = document.getElementById(id);
      const caption = input?.closest("label");
      if (!caption || !photo.contains(caption)) continue;
      const node = [...caption.childNodes].find(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
      if (node) node.textContent = " " + label;
    }
  }
})();
