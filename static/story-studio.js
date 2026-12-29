(() => {
  const shelf = document.querySelector('#moments');
  if (!shelf || shelf.dataset.ready) return;
  shelf.dataset.ready = '1';
  const main = shelf.closest('main');
  const head = main.querySelector('.screen-head');
  const toggle = head.querySelector('.moment-stack');
  const strip = shelf.querySelector('.moments-strip');
  const uk = document.documentElement.lang === 'uk';
  const t = (a,b) => uk ? a : b;
  head.after(shelf);
  let expanded = false, start, progress = 0;
  function paint(p) {
    progress = Math.min(1, Math.max(0, p));
    shelf.style.setProperty('--pull',progress);
    toggle.style.setProperty('--pull',progress);
  }
  function settle(open) {
    expanded = open;
    shelf.classList.remove('dragging');
    shelf.inert = !open;
    toggle.setAttribute('aria-expanded',String(open));
    paint(open ? 1 : 0);
  }
  toggle.onclick = () => settle(!expanded);
  main.addEventListener('touchstart', e => {
    start = null;
    if (e.touches.length !== 1 || window.scrollY > 1 ||
        e.target.closest('dialog,input,textarea,select,.new-chat,form, .inbox-filters')) return;
    const {clientX:x,clientY:y} = e.touches[0];
    start = {x,y};
  },{passive:true});
  main.addEventListener('touchmove', e => {
    if (!start) return;
    if (e.touches.length !== 1) return cancel();
    const dx = e.touches[0].clientX-start.x;
    const dy = e.touches[0].clientY-start.y;
    if (!start.active) {
      if (Math.max(Math.abs(dx),Math.abs(dy)) < 5) return;
      if (Math.abs(dy) <= Math.abs(dx) || (expanded ? dy>0 : dy<0) || !e.cancelable) {
        start = null;
        return;
      }
      start.active = true;
      shelf.classList.add('dragging');
    }
    if (e.cancelable) e.preventDefault();
    paint(Number(expanded)+dy/95);
  },{passive:false});
  function cancel() {
    if (start?.active) settle(expanded);
    start = null;
  }
  main.addEventListener('touchcancel',cancel);
  main.addEventListener('touchend',() => {
    if (start?.active) settle(progress > (expanded ? .61 : .39));
    start = null;
  });
  window.addEventListener('scroll',() => {
    if (expanded && !start && scrollY>10) settle(false);
  },{passive:true});
  shelf.onkeydown = e => {
    if (e.key==='Escape' && !e.target.closest('dialog')) { settle(false); toggle.focus(); }
  };
})();
