// Keep the fitting links usable even before the gallery or share API is ready.
(() => {
  const card = document.querySelector('.outfit-card');
  if (!card) return;
  const uk = document.documentElement.lang === 'uk';
  // The wardrobe only offers runway sets with a current model. A retired
  // look can still be explored piece by piece, never as a substitute set.
  const set = card.querySelector('[data-ss27]');
  if (set && window.studioRunwayCast?.[set.dataset.ss27]) {
    set.href += '&runway=' + set.dataset.ss27;
    set.querySelector('span').textContent = uk ? 'Приміряти комплект SS27' : 'Try the SS27 set';
  }
  const sheets = new Map();
  for (const link of card.querySelectorAll('[data-outfit-piece]')) {
    const {outfitPiece, slot} = link.dataset;
    const art = link.querySelector('.oc-art');
    if (slot !== 'accessory' && window.addGarmentPicture) {
      const variant = new URL(link.href).searchParams.get('runway');
      const src = versioned(variant ? '/static/wardrobe-ss27.webp' : '/static/wardrobe-collection.webp');
      if (!sheets.has(src)) {
        const img = new Image();
        img.src = src;
        sheets.set(src, img.decode().then(() => true, () => false));
      }
      sheets.get(src).then(ready => {
        if (ready) addGarmentPicture(art, outfitPiece, variant, slot);
      });
    }
  }

  const button = card.querySelector('[data-outfit-share]');
  const status = card.querySelector('.oc-status');
  const manual = card.querySelector('.oc-link');
  const url = location.origin + location.pathname;
  let timer;
  button.hidden = false;
  button.addEventListener('click', async () => {
    clearTimeout(timer);
    status.textContent = '';
    manual.hidden = true;
    try {
      if (navigator.share) {
        await navigator.share({title:document.title, url});
        return;
      }
    } catch (error) {
      if (error.name === 'AbortError') return;
    }
    try {
      await navigator.clipboard.writeText(url);
      status.textContent = uk ? 'Посилання скопійовано' : 'Link copied';
      timer = setTimeout(() => { status.textContent = ''; }, 3000);
    } catch {
      manual.value = url;
      manual.hidden = false;
      manual.focus();
      manual.select();
      status.textContent = uk ? 'Скопіюй посилання нижче' : 'Copy the link below';
    }
  });
})();
