const $ = selector => document.querySelector(selector);
const {looks, prices, owned, balance, uid, csrf, version} = JSON.parse(document.body.dataset.runway);
const uk = document.documentElement.lang === 'uk';
const t = (ua,en) => uk ? ua : en;
if (uk) document.querySelectorAll('[data-uk]').forEach(el => el.textContent = el.dataset.uk);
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

const mobile = matchMedia('(max-width:860px)');
const inventory = new Set(owned);
const choices = [['S','M','L','XL'],['S','M','L','XL'],['38','40','42','44']];
const cart = new Map();
let wallet = balance, current = 0, selected = -1, expanded = -1, detail = false;
let autoplay, viewer, pending = false, angle = 0, orderKey, drag;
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
const returning = location.hash === '#bag' && uid;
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
function applySizes() {
  viewer?.fit(trio().map(p => .055*(choices[p.slot].indexOf(size(p))-(p.slot===2?2:1))));
}
function thumb(p, badges=false) {
  const box = node('span','thumb');
  box.style.setProperty('--left',p.photo%4*100/3+'%');
  box.style.setProperty('--top',Math.floor(p.photo/4)*100/3+'%');
  if (badges) {
    if (!p.slot) box.append(node('span','new','NEW'));
    box.append(node('span','chip',p.slot+1));
  }
  return box;
}
function about(p) {
  const copy = node('span','about');
  copy.append(node('span','tone',p.color),node('span','title',p.title),
    node('span','cost',inventory.has(p.id)?t('У гардеробі','Owned'):coin(p.price)));
  return copy;
}
function goWardrobe() {
  location.assign('/avatar?runway='+(current+1));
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
    row.append(thumb(p,true), about(p));
    row.onclick = () => {
      focusPiece(p.slot);
      if (mobile.matches) stage.scrollIntoView({block:'start'});
    };
    const plus = node('button','plus');
    const picker = node('div','choices');
    picker.hidden = true;
    picker.append(node('small',null,t('Розмір для примірки','Preview size')));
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
      if (inventory.has(p.id)) location.assign('/avatar#piece='+p.id);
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
    const taken = inventory.has(p.id) || cart.has(p.id);
    const show = !taken && expanded===k;
    section.querySelector('.choices').hidden = !show;
    toggle.classList.toggle('done',taken);
    toggle.textContent = taken?'✓':'';
    const verb = inventory.has(p.id)?t('Гардероб','Wardrobe'):cart.has(p.id)?t('Кошик','Bag'):t('Розмір','Size');
    label(toggle,verb+' · '+p.title);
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
  const total = available.reduce((sum,p)=>sum+p.price,0);
  const price = $('.price');
  price.replaceChildren();
  if (full) price.append(node('s',null,coin(total)));
  if (total) price.append(node('strong',null,coin(full?total-Math.floor(total/10):total)));
  $('.summary small').textContent = full ? t('Усі 3 речі зі знижкою 10%','Bundle all 3 and save 10%') :
    available.length ? t('Лише відсутні речі','Only missing pieces') : t('Усі речі в гардеробі','All pieces owned');
  action($('#bundle'),!total?t('Приміряти в гардеробі','Try on in wardrobe'):
    available.every(p=>cart.has(p.id))?t('Відкрити кошик','View bag'):
    full?t('Додати весь образ','Add full look to bag'):t('Доповнити образ','Complete the look'));
  $('#bag span').textContent = cart.size;
  label(bagButton,t('Кошик','Bag')+' · '+cart.size);
}
$('#bundle').onclick = () => {
  if (trio().every(p=>inventory.has(p.id))) return goWardrobe();
  for (const p of trio()) if (!inventory.has(p.id)) cart.set(p.id,p);
  remember();
  update();
  openBag();
};

function bill() {
  const remaining = new Set(cart.keys());
  const total = [...cart.values()].reduce((sum,p)=>sum+p.price,0);
  let discount = 0;
  for (const look of looks) {
    if (!look.items.every(id=>remaining.has(id))) continue;
    discount += Math.floor(look.items.reduce((sum,id)=>sum+prices[id],0)/10);
    look.items.forEach(id=>remaining.delete(id));
  }
  return {discount, due:total-discount};
}
function openBag() {
  stop();
  if (!dialog.open) dialog.showModal();
  const lines = $('.lines'), summary = $('.bill'), status = $('dialog p');
  lines.replaceChildren();
  summary.replaceChildren();
  status.textContent = '';
  for (const p of cart.values()) {
    const line = node('div','line');
    const copy = about(p);
    copy.querySelector('.tone').append(' · '+size(p));
    const remove = node('button',null,t('Зняти','Remove'));
    label(remove,t('Вилучити','Remove')+' · '+p.title);
    remove.onclick = () => {
      if (pending) return;
      cart.delete(p.id);
      remember();
      update();
      openBag();
    };
    line.append(thumb(p),copy,remove);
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
  } else if (wallet < due) {
    status.textContent = t('Бракує ','You need ')+coin(due-wallet)+t(' для покупки.',' more.');
    action(checkout,t('До місій','Earn coins'));
    checkout.onclick = () => location.assign('/missions');
  } else {
    status.textContent = t('OC — монети Orysa. Колір можна змінити в гардеробі. Розмір лише для примірки.','OC are Orysa coins. Colours are editable in your wardrobe. Sizes are for preview only.');
    action(checkout,t('Купити за ','Buy for ')+coin(due));
    checkout.onclick = purchase;
  }
}
async function purchase() {
  if (pending || !cart.size) return;
  pending = checkout.disabled = true;
  orderKey ||= Date.now()+'-'+crypto.getRandomValues(new Uint32Array(2)).join('-');
  try {
    const response = await fetch('/shop/checkout', {
      method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},
      body:JSON.stringify({items:[...cart.keys()],total:bill().due,idem:orderKey,csrf_token:csrf})
    });
    const result = await response.json();
    if (!result.ok) { $('dialog p').textContent = result.error; return; }
    wallet = result.balance;
    result.owned.forEach(id => {inventory.add(id); cart.delete(id);});
    remember();
    products();
    openBag();
    $('dialog p').textContent = t('Покупку завершено. Речі вже у вашому гардеробі.','Purchased. Your pieces are in your wardrobe.');
    action(checkout,t('До гардероба','Open wardrobe'));
    checkout.onclick = goWardrobe;
  } catch {
    $('dialog p').textContent = t('Не вдалося підтвердити покупку. Повторіть спробу.','Could not confirm purchase. Try again.');
  } finally { pending = checkout.disabled = false; }
}
bagButton.onclick = openBag;
$('dialog .close').onclick = () => { if (!pending) dialog.close(); };
dialog.oncancel = e => { if (pending) e.preventDefault(); };
dialog.onclick = e => {
  const r = dialog.getBoundingClientRect();
  if (!pending && (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) && e.target===dialog)
    dialog.close();
};

// Stage coordinates are fractions of model height from the head.
const points = [[.01,.292],[-.058,.64],[-.062,.96]];
const close = $('#focus .close');
function camera() {
  const stageH = stage.clientHeight;
  stage.classList.toggle('zoom',selected!==-1);
  const modelH = stageH * .76;
  const zoom = selected<0 ? 1 : mobile.matches ? 2 : 2.3;
  const [x,y] = points[selected] || [0,.5];
  const dx = -x * modelH * zoom;
  const dy = selected<0 ? 0 : stageH*((selected===2 ? .80 : .5)-.535) - (y-.5)*modelH*zoom;
  const figure = figures[current];
  figure.style.setProperty('--zoom',zoom);
  figure.style.setProperty('--dx',dx+'px');
  figure.style.setProperty('--dy',dy+'px');
  pins.forEach((pin,k) => {
    pin.classList.toggle('active',selected===k);
    pin.hidden = selected!==-1 && selected!==k;
    pin.style.left = (points[k][0]*modelH*zoom+dx)+'px';
    pin.style.top = ((.5+(points[k][1]-.5)*zoom)*modelH+dy)+'px';
    pin.querySelector('span').textContent = trio()[k].title;
  });
  $('.hint').textContent = selected<0 ? t('Торкніться номера, щоб обрати річ','Tap a dot to shop the piece') :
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
  if (!detail || e.target.closest('button')) return;
  if (selected!==-1) focusPiece();
  else back();
});
for (let k=0;k<3;k++) {
  const pin = node('button','pin');
  pin.append(node('b',null,k+1),node('span'));
  pin.onclick = () => focusPiece(selected===k ? -1 : k);
  $('.pins').append(pin);
  pins.push(pin);
}
async function draw() {
  const index = current;
  if (!viewer) return;
  try {
    await viewer.select(figures[index],index);
    if (current!==index) return;
    applySizes();
    viewer.turn(angle);
    if (figures[index].classList.contains('live')) {
      $('.copy p').textContent = t('Шість образів колекції SS27. Обертайте модель або торкніться її, щоб роздивитися речі.',
        'Six looks from the SS27 capsule, styled head to toe. Drag to rotate or tap to explore.');
    }
  } catch {
    // Keep the local Blender poster interactive even if GLB or WebGL fails.
    stage.classList.add('poster');
  }
}
function show(i,manual=true) {
  if (manual) stop();
  if (detail) back();
  current = (i+looks.length)%looks.length;
  angle = 0;
  expanded = selected = -1;
  const look = looks[current];
  figures.forEach((fig,j)=>{
    const offset = (j-current+8)%6-2;
    fig.dataset.pos = offset;
    fig.tabIndex = offset===0?0:-1;
    fig.setAttribute('aria-hidden',offset!==0);
    if (!offset) ticks[j].setAttribute('aria-current','true');
    else ticks[j].removeAttribute('aria-current');
  });
  $('#name').textContent = $('.caption strong').textContent = look.name;
  $('.caption span').textContent = t('Образ ','Look ')+num(current+1);
  $('.sr').textContent = look.name;
  $('#fit').textContent = look.fit;
  $('#index').textContent = num(current+1);
  camera();
  products();
  draw();
}
for (const [i,look] of looks.entries()) {
  const fig = node('button','figure');
  const img = node('img');
  img.draggable = false;
  img.alt = '';
  img.src = '/static/runway-'+(i+1)+'.webp';
  fig.append(img);
  label(fig,look.name+' · '+t('Розглянути образ','Explore look'));
  fig.onclick = e => {

    if (i!==current) show(i);
    else if (selected!==-1 || !detail) focusPiece();
    else back();
  };
  $('#cast').append(fig);
  figures.push(fig);
  const tick = node('button',null,num(i+1));
  tick.append(node('span',null,look.name));
  label(tick,num(i+1)+' '+look.name);
  tick.onclick = () => show(i);
  $('.ticks').append(tick);
  ticks.push(tick);
}
stage.addEventListener('pointerdown',e=>{
  drag = null;
  if (!e.isPrimary || e.button!==0 || e.target.closest('.controls,.pin,.close')) return;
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
  if (!detail && !drag.rotate && drag.moved && Math.abs(dx)>42) show(current-Math.sign(dx));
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
    show(current+Math.sign(change));
  }
},{passive:false});
const play = $('#play');
function stop() {
  clearInterval(autoplay);
  autoplay = null;
  play.setAttribute('aria-pressed','false');
  label(play,t('Автопоказ','Autoplay'));
}
play.onclick = () => {
  if (autoplay) return stop();
  autoplay = setInterval(()=>show(current+1,false),4500);
  play.setAttribute('aria-pressed','true');
  label(play,t('Пауза','Pause'));
};
document.addEventListener('visibilitychange',()=>{if(document.hidden) stop();});
for (const [selector,direction,text] of [['#prev',-1,t('Попередній образ','Previous look')],['#next',1,t('Наступний образ','Next look')]]) {
  label($(selector),text);
  $(selector).onclick=()=>show(current+direction);
}
document.addEventListener('keydown',e=>{
  if (dialog.open || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key==='Escape' && detail) selected!==-1 ? focusPiece() : back();
  if (e.key==='ArrowRight' || e.key==='ArrowLeft') {
    e.preventDefault();
    const dir = e.key==='ArrowRight'?1:-1;
    if (detail && viewer) viewer.turn(angle+=dir*Math.PI/8);
    else show(current+dir);
  }
});
new ResizeObserver(camera).observe(stage);
// A trip to the wardrobe or another tab can change inventory.
window.addEventListener('pageshow',event=>{ if(event.persisted) location.reload(); });
const requested = Number(new URLSearchParams(location.search).get('look'))-1;
show(returning && looks[guest.current] ? guest.current : looks[requested] ? requested : 0);
if (returning) {
  remember();
  history.replaceState(null,'',location.pathname);
  openBag();
}
import('/static/runway-3d.js?v='+version).then(module=>{
  viewer = module.viewer(version);
  if (!viewer) stage.classList.add('poster');
  draw();
}).catch(()=>stage.classList.add('poster'));
