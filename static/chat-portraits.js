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
  // The server already links both the name and the portrait to the profile.
  if (!face || !name || !box) return;
  // Both portraits come from this authorized conversation. A name is never
  // an identifier, and a forward must keep its own server-filtered source.
  const self = document.getElementById("dm-self-face");
  const target = ".quote-preview[data-quote-side] > .quote-author, .bubble-reactions > .reaction-chip";
  function decorate(el) {
    if (el.querySelector(".chat-face")) return;
    function portrait(side) {
      const source = side === "peer" ? face : side === "self" ? self?.content.firstElementChild : null;
      if (!source) return;
      const copy = source.cloneNode(true);
      copy.dataset.side = side;
      copy.classList.remove("face-ready");
      if (el.matches(".quote-author")) el.prepend(copy);
      else el.append(copy);
      const img = copy.querySelector("img");
      if (img) showImage(img);
    }
    if (el.matches(".quote-author")) {
      portrait(el.parentElement.dataset.quoteSide);
      return;
    }
    // In a DM each participant can have exactly one reaction. Preserve the
    // original emoji and count, including when both chose the same emoji.
    const count = Number(el.textContent.split(" ").pop());
    const mine = el.getAttribute("aria-pressed") === "true";
    if (mine) portrait("self");
    if (count > Number(mine)) portrait("peer");
  }
  for (const el of box.querySelectorAll(target)) decorate(el);
  const updates = new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes) {
      if (node.nodeType !== 1 || node.matches(".chat-face")) continue;
      if (node.matches(target)) decorate(node);
      for (const el of node.querySelectorAll(target)) decorate(el);
    }
  });
  updates.observe(box, {childList:true, subtree:true});
  box.addEventListener("chatdenied",() => {
    updates.disconnect();
    self?.remove();
    for (const el of box.querySelectorAll(".bubble .chat-face, .forwarded-avatar")) el.remove();
    face.classList.remove("face-ready");
    face.replaceChildren();
    link.removeAttribute("href");
    link.removeAttribute("aria-haspopup");
    link.removeAttribute("title");
    link.setAttribute("aria-label",name);
  });
})();
