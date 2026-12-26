const $ = selector => document.querySelector(selector);
const {looks, prices, owned, balance, uid, csrf, version, canPurchase} = JSON.parse(document.body.dataset.runway);
const uk = document.documentElement.lang === 'uk';
const t = (ua,en) => uk ? ua : en;
if (uk) document.querySelectorAll('[data-uk]').forEach(el => el.textContent = el.dataset.uk);
const previewOnly = !!uid && !canPurchase;
if (previewOnly) {
  $('.collection-note').textContent=t('Примірка у «Мої 3D» й покупки доступні для особистих акаунтів від 18 років.',
    'My 3D try-on and purchases require a personal account aged 18 or over.');
  $('.fit-info').textContent=$('.collection-note').textContent;
} else {
  const mine=node('a','fit-link',t('Мої 3D','My 3D'));
  mine.href=uid?'/model#mine':'/login#mine';
  const info=$('#credits .fit-info');
  const [before,after]=info.textContent.split(mine.textContent);
  info.replaceChildren(before,mine,after);
}
// Keys are zero-based SS27 collection indices. Only the renderer, posters
// and studio drafts take actor IDs. Prices and saved bags use the collection.
const cast = {
  1:{model:15,name:t('Марта','Marta')}, 2:{model:17,name:t('Денис','Denys')},
  3:{model:16,name:t('Соломія','Solomiia')}, 5:{model:17,name:t('Денис','Denys')}
};
const visible = Object.keys(cast).map(Number);
const step = dir=>visible[(visible.indexOf(current)+dir+visible.length)%visible.length];
const ordinal = index=>visible.indexOf(index)+1;
// A colour variant goes to the outfit builder. The runway model opens
// separately as a 3D draft and never depends on an OC purchase.
function outfitUrl(index, key) {
  return '/me?tab=wardrobe&'+(key?'piece='+encodeURIComponent(key)+'&':'')+'runway='+(index+1);
}
const draftUrl = i=>(uid?'/me?tab=studio&look=':'/model?look=')+cast[i].model;
const previewUrl = (i,key)=>'/shop/runway?studio=1&model='+cast[i].model+'&look='+(i+1)+(key?'&piece='+encodeURIComponent(key):'');
const runwayUrl = (i,key)=>'/shop/runway?look='+(i+1)+(key?'&piece='+encodeURIComponent(key):'');
const shopUrl = key=>key?'/shop?piece='+encodeURIComponent(key)+'&look='+(current+1):'/shop?collection=ss27';
const previewEntry = $('nav a[href*="studio"]');
const runwayEntry = $('nav a[href="/shop/runway"]');
const catalogue = $('nav a[href="/shop"]');
const pieceLink = $('.pin-link');
const outfit = $('#outfit');
const wear = $('#wear');
const baseNames = {
  sweater:t('Светр','Sweater'),hoodie:t('Худі','Hoodie'),blazer:t('Піджак','Blazer'),jacket:t('Куртка','Jacket'),
  cargo:t('Карго','Cargo'),skirt:t('Спідниця','Skirt'),shorts:t('Шорти','Shorts'),
  boots:t('Черевики','Boots'),shoes:t('Туфлі','Shoes'),platform:t('Платформа','Platforms')
};
const pieces = [
  ['Светр із рваним краєм','Distressed Knit Sweater','Чорний','Black'],
  ['Джинси карго','Baggy Cargo Denim','Світлий денім','Light wash'],
  ['Масивні туфлі','Chunky Shoes','Чорно-сірий','Black / Grey'],
  ['Вільне худі','Oversized Hoodie','Графіт','Charcoal'],
  ['Штани карго','Cargo Pants','Чорний','Black'],
  ['Високі черевики','Combat Boots','Чорна шкіра','Black leather'],
  ['Піджак без обробки','Raw-Hem Blazer','Чорний','Black'],
  ['Прямі карго','Straight Cargo Denim','Вигорілий чорний','Washed black'],
  ['Черевики на платформі','Platform Boots','Чорний','Black'],
  ['Куртка-бомбер','Bomber Jacket','Графіт','Graphite'],
  ['Широкі карго','Wide Cargo Pants','Попелястий','Ash grey'],
  ['Светр оверсайз','Oversized Knit','Чорний','Black'],
  ['Плісирована спідниця','Pleated Skirt','Сірий','Grey'],
  ['Туфлі на платформі','Platform Shoes','Чорний','Black'],
  ['Куртка з капюшоном','Utility Jacket','Чорний','Black'],
  ['Бермуди','Bermuda Shorts','Чорна шкіра','Black leather']
];
const photos = [[0,1,2],[3,4,5],[6,7,8],[9,10,5],[11,12,13],[14,15,2]];
const num = n => String(n).padStart(2,'0');
const coin = n => n.toLocaleString(uk?'uk-UA':'en-US')+' OC';
const stage = $('.stage'), dialog = $('dialog'), bagButton = $('#bag'), checkout = $('#checkout');
const figures = [], ticks = [], pins = [];
const posterUrl=i=>'/static/portrait-'+cast[i].model+'.webp?v='+version;
const params = new URLSearchParams(location.search);
const inStudio = params.get('studio')==='1' || location.pathname==='/avatar';
const credits = $('#credits');
$('.credits-open').onclick = () => {
  stop();
  const name=looks[current].name;
  $('#credits-title').textContent=name;
  const model=$('.compare-model');
  model.href=previewEntry.href;
  label(model,name+t(' · Огляд 360°',' · 360° preview'));
  model.querySelector('img').src=posterUrl(current);
  const list=$('.compare-pieces');
  list.replaceChildren();
  // The avatar is illustrative. Show the exact catalogue sprites used in the bag.
  for(const p of trio()) {
    const link=node('a');
    link.href=outfitUrl(p.look,p.id);
    if(selected===p.slot)link.setAttribute('aria-current','true');
    const copy=about(p);
    copy.querySelector('.tone').remove();
    link.append(thumb(p),copy);
    list.append(link);
  }
  $('.compare-all').href=outfitUrl(current);
  credits.scrollTop=0;
  credits.showPopover();
};
$('#credits .close').onclick = () => credits.hidePopover();

const mobile = matchMedia('(max-width:860px)');
const inventory = new Set(owned);
const choices = [['S','M','L','XL'],['S','M','L','XL'],['38','40','42','44']];
const cart = new Map();
let wallet = balance, current = 0, selected = -1, expanded = -1, detail = false;
let autoplay, viewer, syncRunwayMotion, pending = false, angle = 0, orderKey, drag;
const storage = 'orysa-runway-' + uid;

function node(tag, cls, text) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
}
function label(button, name) {
  button.title = name;
  button.setAttribute('aria-label',name);
}
function action(button, text) {
  button.replaceChildren(text, node('span','arrow'));
}
function read(key) {
  try { return JSON.parse(sessionStorage.getItem(key)) || {}; } catch { return {}; }
}
function write(key,value) {
  try { sessionStorage.setItem(key,JSON.stringify(value)); } catch {}
}
function item(look,slot) {
  const id = looks[look].items[slot], photo = photos[look][slot], info = pieces[photo];
  return {id, slot, look, photo, title:info[uk?0:1], color:info[uk?2:3], price:prices[id]};
}
function trio() { return looks[current].items.map((_,slot)=>item(current,slot)); }
function remember() {
  orderKey = null;
  write(storage, {items:[...cart.values()].map(p=>[p.look,p.slot]),sizes, current});
}
let returning = location.hash === '#bag' && uid;
const resumeBag = !inStudio && uid && !previewOnly && location.hash==='#resume';
const saved = read(storage), guest = returning ? read('orysa-runway-0') : {};
const sizes = {...saved.sizes,...guest.sizes};
for (const source of [saved, guest]) {
  if (!Array.isArray(source.items)) continue;
  for (const row of source.items) {
    if (!Array.isArray(row)) continue;
    const [a,b] = row;
    if (!Number.isInteger(a) || !Number.isInteger(b) || !looks[a]?.items[b]) continue;
    const p = item(a,b);
    if (!inventory.has(p.id)) cart.set(p.id,p);
  }
}
if (returning) write('orysa-runway-0',{});
const size = p => choices[p.slot].includes(sizes[p.id]) ? sizes[p.id] : choices[p.slot][p.slot===2?2:1];
function applySizes(target=viewer) {
  target?.fit(trio().map(p => .055*(choices[p.slot].indexOf(size(p))-(p.slot===2?2:1))));
}
function thumb(p) {
  const box = node('span','thumb');
  // The card shows the catalogue variant. The wardrobe adapts its cut to
  // a compatible personal rig, separately from the runway model.
  const image=node('span','wearable');
  image.style.backgroundImage='url(/static/wardrobe-ss27.webp?v='+version+')';
  image.style.backgroundPosition=(p.slot*50)+'% '+(p.look*20)+'%';
  box.dataset.slot=p.slot;
  box.append(image);
  return box;
}
function about(p) {
  const copy = node('span','about');
  copy.append(node('span','title',baseNames[p.id]),node('span','tone',looks[p.look].name),
    node('span','cost',inventory.has(p.id)?t('У колекції','Owned'):coin(p.price)));
  return copy;
}
function add(p) {
  stop();
  if (!cart.has(p.id) && !inventory.has(p.id)) cart.set(p.id,p);
  remember();
  update();
  openBag();
}
function products() {
  const list = $('.products');
  list.replaceChildren();
  list.scrollTop = 0;
  trio().forEach(p => {
    const section = node('div','product');
    const row = node('button','row');
    row.append(thumb(p), about(p));
    row.onclick = () => {
      focusPiece(selected===p.slot?-1:p.slot);
      if (mobile.matches) stage.scrollIntoView({block:'start'});
    };
    const plus = node('button','plus');
    const picker = node('div','choices');
    picker.hidden = true;
    picker.append(node('small',null,t('Розмір лише для подіуму','Runway preview size only')));
    for (const option of choices[p.slot]) {
      const button = node('button','size',option);
      button.setAttribute('aria-pressed',size(p)===option);
      button.onclick = () => {
        sizes[p.id] = option;
        for (const child of picker.querySelectorAll('.size')) child.setAttribute('aria-pressed',child===button);
        applySizes();
        remember();
      };
      picker.append(button);
    }
    const addButton = node('button','add',t('Додати','Add'));
    addButton.onclick = () => add(p);
    picker.append(addButton);
    plus.onclick = () => {
      if (previewOnly || inventory.has(p.id)) location.assign(outfitUrl(p.look,p.id));
      else if (cart.has(p.id)) openBag();
      else {
        stop();
        expanded = expanded===p.slot ? -1 : p.slot;
        if (expanded!==-1) {
          focusPiece(p.slot);
          if (mobile.matches) section.scrollIntoView({block:'nearest'});
        }
        else update();
      }
    };
    section.append(row,plus,picker);
    list.append(section);
  });
  update();
}
function update() {
  const goods = trio();
  goods.forEach((p,k) => {
    const section = $('.products').children[k], toggle = section.querySelector('.plus');
    section.querySelector('.row').setAttribute('aria-pressed',selected===k);
    const canOpen = previewOnly || inventory.has(p.id);
    const taken = canOpen || cart.has(p.id);
    const show = !taken && expanded===k;
    section.querySelector('.choices').hidden = !show;
    toggle.classList.toggle('done',taken);
    toggle.textContent = canOpen?t('Відкрити','Open'):cart.has(p.id)?t('У кошику','In bag'):'';
    const verb = toggle.textContent||t('Розмір','Size');
    label(toggle,verb+' · '+baseNames[p.id]);
    if (!taken) toggle.setAttribute('aria-expanded', show);
    else toggle.removeAttribute('aria-expanded');
    if (show && !mobile.matches) {
      const list = $('.products');
      const diff = section.getBoundingClientRect().bottom-list.getBoundingClientRect().bottom;
      if (diff>0) list.scrollTop+=diff;
      else if (section.getBoundingClientRect().top<list.getBoundingClientRect().top)
        list.scrollTop+=section.getBoundingClientRect().top-list.getBoundingClientRect().top;
    }
  });
  const available = goods.filter(p=>!inventory.has(p.id));
  const full = available.length===3;
  const preview = previewOnly || !available.length;
  const order = new Map(cart);
  for(const p of available) order.set(p.id,p);
  const {discount,due}=bill(order);
  const mixed=[...cart.keys()].some(id=>!goods.some(p=>p.id===id));
  const price = $('.price');
  price.replaceChildren();
  if (!preview && discount) price.append(node('s',null,coin(due+discount)));
  if (!preview) price.append(node('strong',null,coin(due)));
  $('.summary small').textContent =
    !available.length ? t('Усі речі в колекції','All pieces owned') :
    previewOnly ? t('Покупки для особистих акаунтів 18+','Purchases for personal accounts aged 18+') :
    mixed ? t('Увесь кошик із цим образом','Bag total including this look') :
    full ? t('Усі 3 речі зі знижкою 10%','Bundle all 3 and save 10%') : t('Лише відсутні речі','Only missing pieces');
  action($('#bundle'),preview?t('Відкрити образ у гардеробі','Open look in wardrobe'):
    available.every(p=>cart.has(p.id))?t('Відкрити кошик','View bag'):
    full?t('Весь комплект у кошик','Add set to bag'):t('Додати відсутні речі','Add missing pieces'));
  bagButton.hidden=previewOnly;
  $('#bag span').textContent = cart.size;
  label(bagButton,t('Кошик','Bag')+' · '+cart.size);
}
$('#bundle').onclick = () => {
  if (previewOnly || trio().every(p=>inventory.has(p.id))) return location.assign(outfitUrl(current));
  for (const p of trio()) if (!inventory.has(p.id) && !cart.has(p.id)) cart.set(p.id,p);
  remember();
  update();
  openBag();
};

// There are six possible trios. Compare every disjoint combination so
// a cheaper earlier outfit never consumes an item from a bigger saving.
function bill(order=cart) {
  const total=[...order.values()].reduce((sum,p)=>sum+p.price,0);
  function best(start,remaining) {
    let saving=0;
    for(let i=start;i<looks.length;i++) {
      const keys=looks[i].items;
      if(!keys.every(id=>remaining.has(id)))continue;
      const rest=new Set(remaining);
      keys.forEach(id=>rest.delete(id));
      const amount=keys.reduce((sum,id)=>sum+prices[id],0);
      saving=Math.max(saving,Math.floor(amount/10)+best(i+1,rest));
    }
    return saving;
  }
  const discount=best(0,new Set(order.keys()));
  return {discount,due:total-discount};
}
function openBag() {
  stop();
  $('#bagTitle').textContent=t('Кошик','Shopping bag');
  if (!dialog.open) dialog.showModal();
  dialog.classList.remove('receipt');
  const lines = $('.lines'), summary = $('.bill'), status = $('dialog p');
  lines.replaceChildren();
  summary.replaceChildren();
  status.textContent = '';
  for (const p of cart.values()) {
    const line = node('div','line');
    const copy = about(p);
    const remove = node('button',null,t('Вилучити','Remove'));
    label(remove,t('Вилучити','Remove')+' · '+baseNames[p.id]);
    remove.onclick = () => {
      if (pending) return;
      cart.delete(p.id);
      remember();
      update();
      openBag();
    };
    const itemLink=node('a','bag-item');
    itemLink.href=outfitUrl(p.look,p.id);
    label(itemLink,t('Відкрити в гардеробі · ','Open in wardrobe · ')+baseNames[p.id]);
    itemLink.append(thumb(p),copy);
    line.append(itemLink,remove);
    lines.append(line);
  }
  const {discount,due} = bill();
  function amount(name,value) {
    const line = node('div');
    line.append(node('span',null,name),node('strong',null,coin(value)));
    summary.append(line);
  }
  if (discount) amount(t('Знижка за комплект','Bundle saving'),-discount);
  if (due) amount(t('Разом','Total'),due);
  if (uid) amount(t('Баланс','Balance'),wallet);
  checkout.disabled = false;
  if (!due) {
    status.textContent = t('Ваш кошик порожній.','Your bag is empty.');
    action(checkout,t('До подіуму','Back to runway'));
    checkout.onclick = () => dialog.close();
  } else if (!uid) {
    status.textContent = t('Увійдіть, щоб придбати речі за монети Orysa.','Sign in to spend your Orysa coins.');
    action(checkout,t('Увійти','Sign in'));
    checkout.onclick = () => location.assign('/login#runway');
  } else if (previewOnly) {
    status.textContent=t('Покупки для особистих акаунтів 18+','Purchases for personal accounts aged 18+');
    action(checkout,t('До подіуму','Back to runway'));
    checkout.onclick=()=>dialog.close();
  } else if (wallet < due) {
    status.textContent = t('Бракує ','You need ')+coin(due-wallet)+t(' для покупки.',' more.');
    action(checkout,t('До місій','Earn coins'));
    checkout.onclick = () => location.assign('/missions#bag='+(current+1));
  } else {
    status.textContent = t('Спільну річ оплачуєте один раз. Покупка поповнить колекцію. Щоб змінити вбрання в «Мої 3D», натисніть «Одягнути» в гардеробі.',
      'Pay once per shared item. Purchases add items to your collection. Choose Wear in the wardrobe to change your My 3D outfit.');
    action(checkout,t('Купити за ','Buy for ')+coin(due));
    checkout.onclick = purchase;
  }
}
function receipt(order) {
  dialog.classList.add('receipt');
  $('#bagTitle').textContent=t('Покупку завершено','Purchase complete');
  const lines=$('.lines');
  lines.replaceChildren();
  for(const p of order) {
    const link=node('a','line');
    link.href=outfitUrl(p.look,p.id);
    link.append(thumb(p),about(p),node('span','wear-line',t('Відкрити','Open')));
    lines.append(link);
  }
  const looksBought=new Set(order.map(p=>p.look));
  const first=order[0];
  const complete=looksBought.size===1 && looks[first.look].items.every(id=>inventory.has(id));
  $('dialog p').textContent=t('Додано до колекції. У гардеробі приміряйте вбрання на активній моделі з «Мої 3D» у цьому браузері й натисніть «Одягнути».',
    'Added to your collection. Try on the outfit with your active My 3D model in this browser, then choose Wear in the wardrobe.');
  const one=order.length===1;
  const destination=one?outfitUrl(first.look,first.id):complete?outfitUrl(first.look):'/shop?collection=owned';
  action(checkout,one?t('Відкрити річ','Open item'):complete?t('Відкрити образ','Open look'):t('Моя колекція','My collection'));
  checkout.onclick=()=>location.assign(destination);
}
async function purchase() {
  if (pending || !cart.size || !canPurchase || !uid) return;
  const order=[...cart.values()];
  pending = checkout.disabled = true;
  $('.lines').inert=true;
  orderKey ||= Date.now()+'-'+crypto.getRandomValues(new Uint32Array(2)).join('-');
  try {
    const response = await fetch('/shop/checkout', {
      method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},
      body:JSON.stringify({items:[...cart.keys()],total:bill().due,idem:orderKey,csrf_token:csrf})
    });
    const result = await response.json();
    if (!result.ok) { $('dialog p').textContent = result.error; return; }
    if (!Number.isSafeInteger(result.balance) || !Array.isArray(result.owned) ||
        !order.every(p=>result.owned.includes(p.id))) throw Error('Incomplete order');
    wallet = result.balance;
    result.owned.forEach(id => {inventory.add(id); cart.delete(id);});
    remember();
    products();
    openBag();
    receipt(order);
  } catch {
    $('dialog p').textContent = t('Не вдалося підтвердити покупку. Повторіть спробу.','Could not confirm purchase. Try again.');
  } finally { $('.lines').inert=false; pending = checkout.disabled = false; }
}
bagButton.onclick = openBag;
$('dialog .close').onclick = () => { if (!pending) dialog.close(); };
dialog.oncancel = e => { if (pending) e.preventDefault(); };
dialog.onclick = e => {
  const r = dialog.getBoundingClientRect();
  if (!pending && (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) && e.target===dialog)
    dialog.close();
};

// The renderer projects the moving joints in model-height units. Posters
// (including WebGL fallback) use the same coordinate system in their rest pose.
const points = [[-.052,.29],[.05,.62],[-.06,.94]];
const layer = $('.pins');
const close = $('#focus .close');
let landmarks, markerFrame, shot = 0;
function onLandmarks(coords, id) {
  if (id!==cast[current]?.model) return;
  landmarks = coords;
  queueMarkers();
}
function queueMarkers() {
  if (!markerFrame) markerFrame=requestAnimationFrame(placeMarkers);
}
function placeMarkers() {
  markerFrame=0;
  const figure = inStudio ? $('.studio-figure') : figures[current];
  const frame = layer.getBoundingClientRect();
  const box = figure.getBoundingClientRect();
  if (!frame.height || !box.height) return;
  const coords = figure.classList.contains('live') && landmarks || points;
  const center = box.left + box.width/2 - frame.left;
  const top = box.top - frame.top;
  // Read the interpolated transform as well as the final pose. Never scale
  // the touch targets with the camera or leave a second, stationary dot.
  pins.forEach((pin,k)=>{
    if (pin.hidden) return;
    const [u,v] = coords[k];
    const x = center + u*box.height;
    const y = top + v*box.height;
    const pos = 'translate('+x.toFixed(2)+'px,'+y.toFixed(2)+'px)';
    pin.style.transform = pos+' translate(-50%,-50%)';
    if (k!==selected) return;
    const right = frame.width-x-(inStudio && mobile.matches && shot!==3 ? 76 : 12);
    const left = x-(detail ? 76 : 12);
    // Leave the rotation tools clear. Prefer one side until there is no room.
    const wasBefore=pieceLink.classList.contains('before');
    const before=wasBefore ? left>=133 || left>right : right<133 && left>right;
    pieceLink.classList.toggle('before',before);
    pieceLink.style.maxWidth = Math.floor((before?left:right)-24)+'px';
    pieceLink.style.transform = pos+(before?' translate(-100%,-50%)':' translateY(-50%)');
  });
  if (figure.getAnimations().some(a=>a.transitionProperty)) queueMarkers();
}
function markers(chosen) {
  pins.forEach((pin,k)=>{
    pin.classList.toggle('active',selected===k);
    pin.hidden = selected>=0 ? selected!==k : (shot===1 && k!==0 || shot===2 && k===2);
    pin.setAttribute('aria-pressed',selected===k);
    label(pin,item(current,k).title);
  });
  pieceLink.hidden=!chosen;
  if(chosen) {
    pieceLink.href=outfitUrl(current,chosen.id);
    pieceLink.textContent=mobile.matches ? baseNames[chosen.id] : chosen.title;
    label(pieceLink,t('Відкрити в гардеробі · ','Open in wardrobe · ')+chosen.title);
  }
  queueMarkers();
}
function camera() {
  if(inStudio)return;
  const stageH = stage.clientHeight;
  stage.classList.toggle('zoom',selected!==-1);
  const modelH = stageH * .76;
  const zoom = selected<0 ? 1 : Math.min(mobile.matches ? 2 : 2.3, stage.clientWidth/modelH*2.9);
  const [,y] = points[selected] || [0,.5];
  const dy = selected<0 ? 0 : stageH*((selected===2 ? .68 : .5)-.535) - (y-.5)*modelH*zoom;
  const figure = figures[current];
  figure.style.setProperty('--zoom',zoom);
  figure.style.setProperty('--dy',dy+'px');
  const chosen=selected<0 ? null : item(current,selected);
  previewEntry.href=previewUrl(current,chosen?.id);
  wear.href=draftUrl(current);
  label(wear,t('У 3D-студію · ','Open in 3D studio · ')+cast[current].name+' · '+looks[current].name);
  outfit.href=outfitUrl(current,chosen?.id);
  label(outfit,t('Гардероб · ','Wardrobe · ')+(chosen?baseNames[chosen.id]:looks[current].name));
  markers(chosen);
  catalogue.href=shopUrl(chosen?.id);
  const url=new URL(location.href);
  if(!returning) {
    const next=runwayUrl(current,chosen?.id);
    if(url.pathname+url.search!==next)history.replaceState({...history.state,runwayLook:current},'',next);
  }
  $('.hint').textContent = selected<0 ? t('Торкніться крапки, щоб наблизити річ','Tap a dot to zoom in') :
    t('Торкніться поруч, щоб віддалити','Tap beside the piece to zoom out');
}
function explore(open) {
  detail = open;
  stage.classList.toggle('explore',open);
  $('#focus').hidden = !open;
  for (const el of stage.querySelectorAll('.intro')) el.inert = open;
  figures.forEach((fig,i) => { fig.inert = open && i!==current; });
}
function focusPiece(k=-1) {
  stop();
  explore(true);
  selected = k;
  if (expanded!==k) expanded = -1;
  camera();
  update();
}
function back() {
  selected = expanded = -1;
  explore(false);
  camera();
  update();
  figures[current].focus({preventScroll:true});
}
close.onclick = back;
for (const btn of document.querySelectorAll('.close')) label(btn,t('Закрити','Close'));
stage.addEventListener('click',e=>{
  if (!detail || e.target.closest('button,a,.motion-tools')) return;
  if (selected!==-1) focusPiece();
  else back();
});
for (let k=0;k<3;k++) {
  const pin = node('button','pin');
  pin.append(node('b'));
  pin.onclick = () => focusPiece(selected===k ? -1 : k);
  layer.append(pin);
  pins.push(pin);
}
let drawRevision=0;
async function draw() {
  const index=current, request=++drawRevision;
  $('#rotate').disabled = true;
  if (!viewer) return;
  try {
    await viewer.select(figures[index],cast[index].model-1);
    if (request!==drawRevision) return;
    syncRunwayMotion?.();
    applySizes();
    viewer.turn(angle);
    if (figures[index].classList.contains('live')) {
      stage.classList.remove('poster');
      $('#rotate').disabled = false;
      $('.copy p').textContent = t('Перетягніть, щоб повернути. Торкніться, щоб обрати річ.',
        'Drag to rotate. Tap to explore the pieces.');
    } else stage.classList.add('poster');
  } catch {
    // Retain the matching actor poster when 3D is unavailable.
    if(request===drawRevision)stage.classList.add('poster');
  }
}
function show(i,manual=true) {
  if (manual) stop();
  if (detail) back();
  current = visible.includes(i)?i:visible[0];
  if (history.state?.runwayLook !== current) {
    history.replaceState({...history.state,runwayLook:current},'');
  }
  landmarks=null;
  angle = 0;
  expanded = selected = -1;
  const look = looks[current];
  $('h1').textContent = look.name;
  figures.forEach((fig,j)=>{
    const offset = (ordinal(j)-ordinal(current)+visible.length+2)%visible.length-2;
    fig.dataset.pos = offset;
    fig.tabIndex = offset===0?0:-1;
    fig.setAttribute('aria-hidden',offset!==0);
    if (!offset) ticks[j].setAttribute('aria-current','true');
    else ticks[j].removeAttribute('aria-current');
  });
  $('#name').textContent = $('.caption strong').textContent = look.name;
  $('.caption span').textContent = t('Образ ','Look ')+num(ordinal(current));
  $('.sr').textContent = look.name;
  $('#fit').textContent = look.fit;
  $('#index').textContent = num(ordinal(current));
  camera();
  products();
  draw();
}
for (const i of visible) {
  const look=looks[i];
  const fig = node('button','figure');
  const img = node('img');
  img.draggable = false;
  img.alt = '';
  if (inStudio) img.loading = 'lazy';
  img.src = posterUrl(i);
  fig.append(img);
  label(fig,cast[i].name+' · '+look.name+' · '+t('Розглянути образ','Explore look'));
  fig.onclick = e => {

    if (i!==current) show(i);
    else if (selected!==-1 || !detail) focusPiece();
    else back();
  };
  $('#cast').append(fig);
  figures[i]=fig;
  const tick = node('button',null,num(ordinal(i)));
  tick.append(node('span',null,look.name));
  label(tick,num(ordinal(i))+' '+look.name);
  tick.onclick = () => show(i);
  $('.ticks').append(tick);
  ticks[i]=tick;
}
stage.addEventListener('pointerdown',e=>{
  drag = null;
  if (!e.isPrimary || e.button!==0 || e.target.closest('a,.controls,.pin,.close,.axis,.motion-tools')) return;
  const rotate = e.target.closest('.figure')===figures[current] && figures[current].classList.contains('live');
  drag = {id:e.pointerId,x:e.clientX,y:e.clientY,origin:angle,rotate};
});
stage.addEventListener('pointermove',e=>{
  if (drag?.id!==e.pointerId) return;
  const dx = e.clientX-drag.x;
  if (!drag.moved && (Math.abs(dx)<6 || Math.abs(dx)<Math.abs(e.clientY-drag.y))) return;
  if (!drag.moved) {
    stop();
    stage.setPointerCapture(e.pointerId);
    drag.moved = true;
  }
  if (drag.rotate) {
    angle = drag.origin + dx*.015;
    viewer.turn(angle);
  }
});
stage.addEventListener('pointerup',e=>{
  if (drag?.id!==e.pointerId) return;
  drag.id = null;
  const dx = e.clientX-drag.x;
  if (!detail && !drag.rotate && drag.moved && Math.abs(dx)>42) show(step(-Math.sign(dx)));
});
stage.addEventListener('pointercancel',()=>{ drag=null; });
stage.addEventListener('click',e=>{
  if (drag?.moved && e.detail) {e.stopImmediatePropagation(); drag=null;}
},true);
let nextScroll = 0;
stage.addEventListener('wheel',e=>{
  if (detail || e.ctrlKey || mobile.matches) return;
  const change = Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY;
  if (Math.abs(change)<4) return;
  if (stage.getBoundingClientRect().bottom>innerHeight+1 && change>0) return;
  e.preventDefault();
  if (performance.now()>nextScroll) {
    nextScroll=performance.now()+680;
    show(step(Math.sign(change)));
  }
},{passive:false});
const play = $('#play');
const toggleSpin = makeSpinner($('#rotate'),delta => { if(viewer) viewer.turn(angle+=delta); });
function makeSpinner(button,onTurn) {
  let frame = 0, last = 0;
  function pause() {
    cancelAnimationFrame(frame);
    frame = last = 0;
    button.setAttribute('aria-pressed','false');
    label(button,t('Обертати на 360°','Rotate 360°'));
  }
  function step(now) {
    if (last) onTurn(Math.min(64,now-last)*.00054);
    last = now;
    frame = requestAnimationFrame(step);
  }
  button.onclick = () => {
    if (frame) return pause();
    stop();
    button.setAttribute('aria-pressed','true');
    label(button,t('Зупинити обертання','Pause rotation'));
    frame = requestAnimationFrame(step);
  };
  document.addEventListener('visibilitychange',()=>{ if (document.hidden) pause(); });
  pause();
  return pause;
}
function stop() {
  toggleSpin();
  clearInterval(autoplay);
  autoplay = null;
  play.setAttribute('aria-pressed','false');
  label(play,t('Автопоказ','Autoplay'));
}
play.onclick = () => {
  if (autoplay) return stop();
  toggleSpin();
  autoplay = setInterval(()=>show(step(1),false),4500);
  play.setAttribute('aria-pressed','true');
  label(play,t('Пауза','Pause'));
};
document.addEventListener('visibilitychange',()=>{if(document.hidden) stop();});
for (const [selector,direction,text] of [['#prev',-1,t('Попередній образ','Previous look')],['#next',1,t('Наступний образ','Next look')]]) {
  label($(selector),text);
  $(selector).onclick=()=>show(step(direction));
}
document.addEventListener('keydown',e=>{
  if (inStudio || credits.matches(":popover-open") || dialog.open || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key==='Escape' && detail) selected!==-1 ? focusPiece() : back();
  if (e.key==='ArrowRight' || e.key==='ArrowLeft') {
    e.preventDefault();
    const dir = e.key==='ArrowRight'?1:-1;
    if (detail && viewer) viewer.turn(angle+=dir*Math.PI/8);
    else show(step(dir));
  }
});
new ResizeObserver(camera).observe(stage);
// A trip to the wardrobe or another tab can change inventory.
window.addEventListener('pageshow',event=>{ if(event.persisted) location.reload(); });
// Older 360° links used the collection number in the model parameter.
const requestedId = Number(params.get(inStudio?'model':'look'));
// Denys presents two outfits. Preserve the chosen collection when entering 360°.
const requestedLook = Number(params.get('look')) - 1;
const oldLooks = {8:1,10:2,13:3,14:5};
const requested = !inStudio || cast[requestedLook]?.model===requestedId ? requestedLook :
  visible.find(i=>cast[i].model===requestedId) ?? oldLooks[requestedId] ?? requestedId-1;
const piece = params.get('piece');
show(returning && Number.isInteger(guest.current) && looks[guest.current] ? guest.current :
  looks[requested] ? requested : looks[history.state?.runwayLook] ? history.state.runwayLook : visible[0]);
if(!inStudio&&!returning&&piece){
  const index=looks[current].items.indexOf(piece);
  if(index>=0)focusPiece(index);
}
// Only a sign-in handoff can merge a guest bag. Missions reopen this
// account's bag with current prices, balance and ownership from the server.
if (returning || resumeBag) {
  remember();
  returning=false;
  history.replaceState(history.state,'',runwayUrl(current));
  if(!previewOnly)openBag();
}
if (inStudio) openStudio();
else import('/static/runway-3d.js?v='+version).then(module=>{
  viewer = module.viewer(version,{wide:true,preview:mobile.matches,onLandmarks});
  syncRunwayMotion=motionTools(stage,()=>viewer,0);
  if (!viewer) stage.classList.add('poster');
  draw();
}).catch(()=>stage.classList.add('poster'));

async function openStudio() {
  const area = $('#studio'), panel = $('.studio-view'), model = $('.studio-figure');
  const slider = $('.spin-control input'), output = $('.spin-control output');
  const status = $('.studio-status'), reset = $('#reset-angle');
  const frames = [...document.querySelectorAll('.frames button')];
  const entry=previewEntry, exit=runwayEntry;
  document.title = '3D Studio · Orysa';
  $('main').hidden = true;
  area.hidden = false;
  $('nav [aria-current]').removeAttribute('aria-current');
  entry.setAttribute('aria-current','page');
  label(slider,t('Кут повороту','Rotation angle'));
  $('.frames').setAttribute('aria-label', t('Ракурс','Framing'));
  const switcher = $('.studio-switch select');
  visible.forEach(i=>switcher.add(new Option(cast[i].name+' · '+looks[i].name,i)));
  switcher.setAttribute('aria-label',t('Модель','Model'));
  let index = current, revision = 0;
  let phi = 0, motion, object, nextFrame;
  const pause = makeSpinner($('#spin'), delta => turn(phi+delta));
  const syncMotion=motionTools(area,()=>object,1,pause);
  function turn(next) {
    phi = Math.atan2(Math.sin(next), Math.cos(next));
    const deg = Math.round(phi * 180 / Math.PI);
    slider.value = deg;
    output.value = deg+'°';
    if (!nextFrame) nextFrame = requestAnimationFrame(()=>{
      nextFrame = 0;
      object?.turn(phi);
    });
  }
  function frame(n,slot=n===3?2:-1) {
    shot=n;
    area.classList.toggle('shoes',n===3);
    selected=slot;
    const width=panel.clientWidth;
    const height=Math.min(panel.clientHeight*.94,panel.clientHeight-28,width*3);
    model.style.height=height+'px';
    // Keep the top dot on the garment just below the face in portrait.
    const scale=[1,2.85,1.94,3.2][n];
    const zoom=Math.min(scale,width/height*(n===1?5:2.95));
    const y=selected>=0 ? points[selected][1] : [ .5, .154, .44 ][n];
    const drift=(.5-y)*height*zoom + (n===3 ? .1*height : 0);
    model.style.transform='translate(-50%,-50%) translateY('+drift+'px) scale('+zoom+')';
    frames.forEach((btn,i)=>btn.setAttribute('aria-pressed',n===i));
    const chosen=selected<0 ? null : item(index,selected);
    markers(chosen);
    $('.studio-me').href=outfitUrl(index,chosen?.id);
    exit.href=$('.studio-exit').href=runwayUrl(index,chosen?.id);
    entry.href=previewUrl(index,chosen?.id);
    catalogue.href=shopUrl(chosen?.id);
    if (entry.pathname+entry.search!==location.pathname+location.search) {
      history.replaceState({...history.state,runwayLook:index},'',entry.href);
    }
  }
  panel.append(layer,pieceLink);
  pins.forEach((pin,k)=>pin.onclick=()=>{
    pause();
    if (selected===k) frame(0);
    else frame(k===2?3:2,k);
  });
  frames.forEach((btn,i)=>btn.onclick=()=>frame(i));
  function stepCamera(dir) {
    const n = Math.max(0, Math.min(frames.length-1, shot+dir));
    if (n !== shot) frame(n);
  }
  let wheelAt = 0;
  panel.addEventListener('wheel',e=>{
    if (e.ctrlKey || Math.abs(e.deltaY)<4 || area.getBoundingClientRect().bottom>innerHeight+1) return;
    if (document.documentElement.scrollHeight>innerHeight) return;
    e.preventDefault();
    if (performance.now() > wheelAt) {
      stepCamera(Math.sign(e.deltaY));
      wheelAt = performance.now()+540;
    }
  },{passive:false});
  selected=looks[index].items.indexOf(piece);
  shot=selected===2?3:selected<0?0:2;
  new ResizeObserver(()=>frame(shot,selected)).observe(panel);
  reset.onclick = ()=>{ pause(); turn(0); frame(0); };
  panel.addEventListener('pointerdown',e=>{
    if (e.button || !e.isPrimary || !object || e.target.closest('a,button')) return;
    pause();
    motion={id:e.pointerId,x:e.clientX,origin:phi};
    panel.setPointerCapture(e.pointerId);
  });
  panel.addEventListener('pointermove',e=>{
    if (motion?.id===e.pointerId) turn(motion.origin+(e.clientX-motion.x)*.013);
  });
  panel.addEventListener('lostpointercapture',()=>{ motion=null; });
  slider.oninput=()=>{pause();turn(Number(slider.value)*Math.PI/180);};
  document.addEventListener('keydown',e=>{
    if (dialog.open || e.ctrlKey || e.metaKey || e.altKey || e.target===slider || e.target===switcher) return;
    if (e.key==='ArrowLeft'||e.key==='ArrowRight') {
      pause();
      turn(phi + (e.key==='ArrowRight'?1:-1)*Math.PI/12);
      e.preventDefault();
    }
    if (e.key==='ArrowUp' || e.key==='ArrowDown') {
      stepCamera(e.key==='ArrowUp' ? -1 : 1);
      e.preventDefault();
    }
    if (e.key==='Escape') reset.click();
  });
  const spin = $('#spin');
  async function changeModel(next) {
    const request = ++revision;
    current=index=next;
    landmarks=null;
    // A full cast member opens an editable draft of the exact model. Only
    // an explicit studio save may replace an existing profile portrait.
    const draft=$('.studio-draft');
    draft.href=draftUrl(index);
    label(draft,t('Відкрити в 3D-студії · ','Edit in 3D studio · ')+cast[index].name);
    pause();
    slider.disabled = spin.disabled = true;
    switcher.value=index;

    model.classList.remove('live');
    const image = model.querySelector('img');
    image.src=posterUrl(index);
    image.alt=cast[index].name+' · '+looks[index].name;
    frame(shot,selected);
    status.textContent=t('Завантажуємо 3D…','Loading 3D…');
    try {
      const mod = await import('/static/runway-3d.js?v='+version);
      if (revision!==request) return;
      object ||= mod.viewer(version,{wide:true,preview:mobile.matches,onLandmarks});
      await object.select(model,cast[index].model-1);
      if (revision!==request) return;
      applySizes(object);
      syncMotion();
      const live=model.classList.contains('live');
      slider.disabled = spin.disabled = !live;
      object.turn(phi);
      status.textContent=live?'':t('Статичний перегляд','Still preview');
    } catch {
      if (revision!==request) return;
      object?.dispose();
      object = null;
      syncMotion();
      status.textContent = t('Доступне фото. ','Photo only. ');
      const retry = node('button','retry',t('Повторити 3D','Retry 3D'));
      retry.onclick = ()=>changeModel(index);
      status.append(retry);
    }
  }
  switcher.onchange=()=>{
    const next=Number(switcher.value);
    if(next===index||!visible.includes(next))return;
    changeModel(next);
  };
  await changeModel(index);
}

// Shared controls for the active skinned model, independent of camera rotation.
function motionTools(area, get, preset, stopSpin=stop) {
  const group = node('div','motion-tools');
  group.setAttribute('role','group');
  group.setAttribute('aria-label',t('Рух і світло','Motion and lighting'));
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  let walk=false, paused=reduced.matches, motion=0;
  reduced.addEventListener('change',()=>{
    paused=reduced.matches;
    if(paused)stopSpin();
    sync();
  });
  function tool(id,title,paths,handler) {
    const btn=node('button');
    btn.id=id;
    btn.type='button';
    btn.innerHTML='<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+paths+'</svg>';
    btn.onclick=handler;
    label(btn,title);
    group.append(btn);
    return btn;
  }
  const choices=[
    ['Living',t('Живий образ','Living portrait'),0],['Step',t('Крок','Step'),1],
    ['Nod',t('Кивок','Nod'),3],['Glance',t('Погляд','Glance'),4],
    ['Smile',t('Усмішка','Smile'),7],['Waving',t('Помах','Wave'),10],
    ['Waving-Gesture',t('Привітання','Greeting'),11],
    ['HipHop',t('Хіп-хоп','Hip-hop'),8],['Salsa',t('Сальса','Salsa'),9],
    ['Idle',t('Стійка','Idle'),12],['Walking-InPlace',t('Хода','Walk'),13],
    ['Peace',t('Знак миру','Peace'),14],['ThumbsUp',t('Клас','Thumbs up'),15],
    ['Salute',t('Привіт','Say hi'),16],['Clapping',t('Оплески','Clap'),17],
    ['Talking',t('Розмова','Talking'),18],['Samba',t('Самба','Samba'),19],
    ['ArmWave',t('Хвиля','Arm Wave'),20],
    ['RunningMan',t('Running Man','Running Man'),21],
    ['Charleston',t('Чарльстон','Charleston'),22],
    ['Bboy',t('Бі-бой','Bboy'),23]
  ];
  const picker=node('label','move-picker');
  const caption=node('span','',t('Рухи','Moves'));
  const menu=node('select');
  menu.setAttribute('aria-label',t('Рухи аватара','Avatar moves'));
  choices.forEach(([id,title])=>menu.add(new Option(title,id)));
  picker.append(caption,menu);
  group.prepend(picker);
  menu.onkeydown=menu.onclick=e=>e.stopPropagation();
  function choose(id) {
    paused=false;
    stopSpin();
    menu.value=id;
    motion=choices[menu.selectedIndex][2];
    walk=motion===1||motion===13;
    caption.textContent=menu.selectedOptions[0].text;
    picker.title=caption.textContent;
    sync();
  }
  menu.onchange=()=>choose(menu.value);
  menu.selectedIndex=-1;
  const gait=tool('gait',t('Крок','Step'),'<circle cx="13.5" cy="4" r="2"/><path d="m5 13 2.5-4L12 8l-2.1 6 4.7 2.4L16 22M12 8l4 4 3 .4M9.6 16.5l-1.5 3-3.6 2"/>',()=>{
    choose(walk?'Idle':'Walking-InPlace');
  });
  const light=tool('light',t('Змінити освітлення','Change lighting'),'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',()=>{
    preset=(preset+1)%3;sync();
  });
  const pause=tool('still','','<path d="M9 6v12m6-12v12"/><path d="M7 4 19 12 7 20Z"/>',()=>{
    paused=!paused;
    if(paused)stopSpin();
    sync();
  });
  function sync() {
    const view=get();
    area.dataset.lighting=preset;
    area.classList.toggle('paused',paused);
    group.hidden=!view||!area.querySelector('.live canvas');
    if (!view) return;
    view.light(preset);
    view.portrait({motion});
    view.pose(motion===1?'walk':'idle');
    suspend();
    gait.setAttribute('aria-pressed',String(walk && !paused));
    pause.setAttribute('aria-pressed',String(paused));
    label(pause,paused?t('Відновити рух','Resume motion'):t('Зупинити рух','Pause motion'));
    label(light,t('Змінити освітлення','Change lighting')+' · '+[t('День','Day'),t('Вечір','Evening'),t('Сутінки','Dusk')][preset]);
  }
  area.append(group);
  area.addEventListener('pointermove',e=>{
    const r=area.getBoundingClientRect();
    get()?.gaze((e.clientX-r.left)*2/r.width-1);
  });
  area.addEventListener('pointerleave',()=>get()?.gaze(0));
  function suspend() {
    const locked=dialog.open || credits.matches(':popover-open');
    if(locked)stopSpin();
    area.classList.toggle('obscured',locked);
    get()?.suspend(locked||paused);
  }
  credits.addEventListener('toggle',suspend);
  new MutationObserver(suspend).observe(dialog,{attributes:true,attributeFilter:['open']});
  if(!reduced.matches && choices.some(([key])=>key===params.get('move')))choose(params.get('move'));
  else sync();
  return sync;
}
