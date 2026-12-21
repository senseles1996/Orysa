// The links work without JS. Keep the feed dock out of the welcome screen,
// including when returning via browser history, keyboard navigation or a hash.
(() => {
  const intro = document.getElementById("arrival");
  if (!intro) return;
  const sync = () => {
    document.body.classList.toggle("arrival-below", intro.getBoundingClientRect().bottom < innerHeight * .35);
  };
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(sync, {threshold:[0, .33, .35, .36, .5, 1]});
    observer.observe(intro);
  } else {
    window.addEventListener("scroll", sync, {passive:true});
  }
  window.addEventListener("pageshow", sync);
  window.addEventListener("resize", sync);
  sync();
})();
