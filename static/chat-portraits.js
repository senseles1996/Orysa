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
  box.addEventListener("chatdenied",() => {
    face.classList.remove("face-ready");
    face.replaceChildren();
    link.removeAttribute("href");
    link.removeAttribute("aria-haspopup");
    link.removeAttribute("title");
    link.setAttribute("aria-label",name);
  });
})();
