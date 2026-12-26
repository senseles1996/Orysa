// Personal chat portraits are chosen on the server. Never substitute another
// user's face when a photo is missing, withheld, or removed during navigation.
(() => {
  const faceImage = ".chat-face > img";
  function showImage(img) {
    if (!img.matches(faceImage) || !img.complete) return;
    if (!img.naturalWidth) {
      img.parentElement.classList.remove("face-ready");
      img.remove();
      return;
    }
    img.parentElement.classList.add("face-ready");
  }
  for (const event of ["load","error"]) document.addEventListener(event, e => {
    if (e.target instanceof HTMLImageElement) showImage(e.target);
  }, true);
  for (const img of document.querySelectorAll(faceImage)) showImage(img);

  const link = document.querySelector(".direct-chat .conversation-head .chat-portrait");
  const face = link?.querySelector(".chat-face");
  const name = document.querySelector(".conversation-head .author-name")?.textContent.trim();
  const box = document.querySelector(".conversation[data-poll-user]");
  if (!face || !name || !box || !window.HTMLDialogElement?.prototype.showModal) return;
  const uk = document.documentElement.lang === "uk";
  const t = (a,b) => uk ? a : b;
  function add(parent, tag, css, label) {
    const el = document.createElement(tag);
    el.className = css;
    if (label) el.textContent = label;
    parent.append(el);
    return el;
  }
  function icon(parent, d) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    const path = document.createElementNS(svg.namespaceURI,"path");
    path.setAttribute("d",d);
    svg.append(path);
    parent.append(svg);
  }
  link.title = t("Переглянути аватар","View avatar");
  link.setAttribute("aria-label",link.title + " · " + name);
  link.setAttribute("aria-haspopup","dialog");
  let active;
  link.addEventListener("click", event => {
    if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (!link.hasAttribute("href")) return;
    event.preventDefault();
    if (active) return;
    const dialog = active = add(document.body,"dialog","chat-portrait-card");
    dialog.setAttribute("aria-label",link.getAttribute("aria-label"));
    const hero = add(dialog,"div","portrait-stage");
    const portrait = face.cloneNode(true);
    const image = portrait.querySelector("img");
    if (image) image.loading = "eager";
    hero.append(portrait);
    if (image) showImage(image);
    const close = add(dialog,"button","portrait-dismiss");
    close.type = "button";
    close.setAttribute("aria-label",t("Закрити","Close"));
    icon(close,"M6 6l12 12M6 18 18 6");
    close.onclick = () => dialog.close();
    const info = add(dialog,"div","portrait-info");
    add(info,"h2","portrait-name",name).dir = "auto";
    add(info,"p","portrait-address","@" + box.dataset.pollUser).dir = "ltr";
    const profile = add(info,"a","portrait-profile",t("Переглянути профіль","View profile"));
    profile.href = link.href;
    icon(profile,"M5 12h14m-6-6 6 6-6 6");
    dialog.addEventListener("click",e => {
      if (e.target !== dialog) return;
      const bounds = dialog.getBoundingClientRect();
      if (e.clientX < bounds.left || e.clientX > bounds.right ||
          e.clientY < bounds.top || e.clientY > bounds.bottom) dialog.close();
    });
    dialog.onclose = () => {
      dialog.remove();
      active = null;
      link.focus({preventScroll:true});
    };
    dialog.showModal();
  });
  window.addEventListener("pagehide",() => active?.close());
  box.addEventListener("chatdenied",() => {
    active?.close();
    face.classList.remove("face-ready");
    face.replaceChildren();
    link.removeAttribute("href");
    link.removeAttribute("aria-haspopup");
    link.removeAttribute("title");
    link.setAttribute("aria-label",name);
  });
})();
