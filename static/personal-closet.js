// Private presets and collection previews share the same local viewer.
// In collection mode the caller owns the rack, purchases and save action.
import {readAvatar,setActive} from './personal-store.js?v=4';
import {costume} from './personal-fit.js?v=1';

export function personalCloset({modal,owner,shelf,notice,renderer,saved,items=[],fitting,personIndex=0}) {
  const $=selector=>modal.querySelector(selector);
  const stage=$('.wc-stage'), display=$('.wc-display'), pin=$('.piece-pin');
  const rack=$('.wc-rack'), commit=$('.wc-save'), shop=$('.wc-shop');
  const t=(uk,en)=>document.documentElement.lang==='uk'?uk:en;
  const labels=t(['Футболка','Стріт','Денім','Спорт'],['T-shirt','Street','Denim','Sport']);
  const detail=t(['Чорна футболка','Вітрівка','Кремова футболка','Спортивний топ'],
                 ['Black tee','Windbreaker','Ivory tee','Sport top']);
  let current=shelf.active;
  const ids=current.partner?[current.id,current.partner]:[current.id];
  const names=ids.map(id=>shelf.items.find(item=>item.id===id)?.name||'');
  const keys=ids.map((_,i)=>i?'partnerLook':'look');
  const looks=ids.map((_,i)=>costume(current,i,items));
  let original=looks.slice();
  const model=(current.partner?renderer.duoViewer:renderer.viewer)({preview:true});
  const people=document.createElement('div');
  people.className='pc-people';
  people.setAttribute('role','group');
  people.setAttribute('aria-label',t('Мої 3D','My 3D'));
  const lock=document.createElement('span');
  lock.textContent=t('Лише я','Only me');
  const cards=ids.map(()=>[]);
  const supported=[];
  let active=0,ready=false,busy=false,disposed=false,renderJob=0,angle=(current.angle||0)*Math.PI/180,drag;
  let field=fitting?null:'top';
  const preset=()=>typeof looks[active]==='number'?looks[active]:looks[active].look;
  const controller=new AbortController();
  const listen=(event,fn)=>display.addEventListener(event,fn,{signal:controller.signal});
  const resize=new ResizeObserver(()=>requestAnimationFrame(place));
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  stage.dataset.mode='personal';
  modal.dataset.fittingScene=current.scene;
  display.classList.add('pc-stage');
  display.replaceChildren();
  $('.wc-photos').replaceChildren();
  $('.wc-tray').before(people);
  if(!fitting) {
    rack.dataset.mode='personal';
    $('.wc-person').hidden=true;
    $('.wc-buy')?.setAttribute('hidden','');
    pin.hidden=true;
    shop.hidden=false;
    shop.href='/shop';
    shop.setAttribute('aria-label',t('Магазин колекцій','Collection shop'));
    commit.hidden=false;
    commit.disabled=true;
    commit.textContent=t('Зачекайте…','Loading…');
    rack.replaceChildren();
  }
  for(const [i,name] of names.entries()) {
    const button=document.createElement('button');
    button.type='button';
    button.textContent=name;
    button.title=name;
    button.disabled=true;
    button.onclick=()=>select(i,true);
    people.append(button);
  }
  people.prepend(lock);
  function mark(label) {
    pin.firstElementChild.textContent=label;
    pin.setAttribute('aria-label',names[active]+' · '+label);
    pin.hidden=false;
  }
  function sync() {
    const changed=looks.some((value,i)=>value!==original[i]);
    commit.disabled=!ready||busy||!changed;
    // Never drop an unsaved preset by offering a shortcut mid-edit.
    const shortcut=$('.wc-fit');
    if(shortcut) {
      shortcut.hidden=changed||busy||!supported[active];
      shortcut.textContent=t('Приміряти одяг','Try on clothes');
      shortcut.setAttribute('aria-pressed','false');
      shortcut.disabled=false;
    }
    commit.textContent=busy?t('Зберігаю…','Saving…'):changed?t('Зберегти','Save'):t('Збережено','Saved');
    for(const [i,b] of [...rack.querySelectorAll('button')].entries()) {
      b.setAttribute('aria-pressed',String(looks[active]===i));
      b.disabled=busy;
    }
    const label=typeof looks[active]==='number'?detail[looks[active]]:t('Мій комплект','Custom outfit');
    mark(supported[active]?label:t('Власний одяг','Original outfit'));
  }
  function wear(outfits) {
    model.wear(...outfits);
    if(!reduced.matches)display.animate?.([{opacity:.68},{opacity:1}],{duration:240});
  }
  function preview(config,label,slot) {
    if(!fitting||disposed||!ready)return;
    // The caller may preview a locked garment without adding it to the shelf.
    wear(ids.map((_,i)=>costume(config,i)));
    field=slot||'top';
    mark(label);
    place();
  }
  function choose(value) {
    if(!ready||busy||!supported[active]||value===looks[active])return;
    looks[active]=value;
    wear(looks);
    sync();
  }
  // One thumbnail per frame, no secondary WebGL viewers. A change of
  // person cancels the remaining work and keeps only the finished cards.
  function paint() {
    if(disposed)return;
    const next=cards[active].findIndex(c=>!c.width);
    if(next<0)return;
    const canvas=cards[active][next];
    try {model.thumbnail(canvas,next,active);}
    catch {canvas.width=1;canvas.hidden=true;}
    renderJob=requestAnimationFrame(paint);
  }
  function select(index,user=false) {
    if(!ready||busy||disposed)return;
    if(user&&(active===index||modal.getAttribute('aria-busy')==='true'))return;
    if(fitting&&!supported[index])return;
    active=index;
    [...people.querySelectorAll('button')].forEach((b,i)=>{
      b.disabled=!!fitting&&!supported[i];
      b.setAttribute('aria-pressed',String(index===i));
    });
    if(fitting) {
      if(user)fitting.change(index);
      return;
    }
    cancelAnimationFrame(renderJob);
    rack.replaceChildren();
    shop.href=supported[index]?'/shop?slot=fit3d':'/shop';
    if(supported[index]) {
      labels.forEach((label,value)=>{
        const button=document.createElement('button');
        button.type='button';
        button.dataset.look=value;
        let canvas=cards[index][value];
        if(!canvas) {
          canvas=cards[index][value]=document.createElement('canvas');
          canvas.width=0;
          canvas.setAttribute('aria-hidden','true');
        }
        button.append(canvas,document.createTextNode(label));
        button.onclick=()=>choose(value);
        rack.append(button);
      });
      renderJob=requestAnimationFrame(paint);
    } else {
      zoom(false);
      rack.textContent=t('Для цієї моделі доступний лише її власний одяг.','This model supports its original clothing only.');
    }
    sync();
    place();
  }
  // The viewer exposes the true on-screen height via its contact shadow.
  // Keep the pin over the selected garment through resizes and duo switches.
  function place() {
    if(!ready||disposed||!field)return;
    const target=current.partner?display.children[active]:display;
    const h=parseFloat(target.style.getPropertyValue('--footprint'))/.39;
    if(!h)return;
    const x=(current.partner?target.offsetLeft:0)+target.clientWidth*.5-h*.063;
    const height=field==='shoes' ? .04 : field==='bottoms' ? .355 : .704;
    const y=target.clientHeight*.96-h*height;
    const close=stage.classList.contains('zoom-piece');
    // Frame both feet above the floor even on a tall, narrow phone.
    const scale=field==='bottoms'?2.5:field==='shoes'?Math.min(4.4,4*display.clientWidth/h):4.4;
    const dx=close?display.clientWidth*.29-x:0;
    const dy=close?display.clientHeight*(field==='shoes' ? .66 : .5)-y:0;
    modal.style.setProperty('--pc-floor',stage.offsetTop+display.offsetTop+display.clientHeight+84+'px');
    model.detail(close,active);
    display.style.transformOrigin=x+'px '+y+'px';
    display.style.setProperty('--pc-focus',y+'px');
    display.style.transform='translate('+dx+'px,'+dy+'px) scale('+(close?scale:1)+')';
    pin.style.left=display.offsetLeft+x+dx+'px';
    pin.style.top=display.offsetTop+Math.min(y+dy,display.clientHeight-24)+'px';
  }
  function zoom(open) {
    if(!field)return;
    stage.classList.toggle('zoom-piece',open);
    pin.setAttribute('aria-pressed',String(open));
    place();
  }
  listen('pointerdown',e=>{
    if(!ready||!e.isPrimary||e.button!==0)return;
    drag={x:e.clientX,angle,who:e.target.closest('.pm-actor')};
    display.setPointerCapture(e.pointerId);
  });
  listen('pointermove',e=>{
    if(!e.isPrimary||!ready)return;
    if(!drag) {
      if(e.pointerType==='mouse'&&!reduced.matches) {
        const rect=stage.getBoundingClientRect();
        model.gaze((e.clientX-rect.left)/rect.width*2-1);
      }
      return;
    }
    angle=drag.angle+(e.clientX-drag.x)*.014;
    model.turn(angle);
  });
  listen('pointerup',e=>{
    if(drag?.who&&Math.abs(e.clientX-drag.x)<7)select(Number(drag.who===display.lastElementChild),true);
    drag=null;
  });
  listen('lostpointercapture',()=>{drag=null;});
  listen('pointerleave',()=>model.gaze(0));
  listen('dblclick',()=>{angle=0;model.turn(0);});
  async function load() {
    try {
      const bytes=await Promise.all(ids.map(id=>readAvatar(owner,id)));
      if(disposed)return false;
      if(bytes.some(b=>!b))throw Error('Removed');
      model.light(current.light);
      model.pose(current.motion,current.gesture,current.emotes);
      await model.select(display,...bytes,...looks);
      if(disposed)return false;
      model.turn(angle);
      ids.forEach((_,i)=>supported.push(model.canDress(i)));
      let first=fitting?.index??(ids[personIndex]?personIndex:0);
      if(fitting&&!supported[first])first=supported.indexOf(true);
      if(first<0)return false;
      ready=true;
      resize.observe(display);
      select(first);
      return true;
    } catch {
      if(disposed||fitting)return false;
      commit.hidden=true;
      rack.textContent=t('Не вдалося відкрити модель. Перевірте «Мої 3D».','Could not open this model. Check My 3D.');
      return false;
    }
  }
  async function save() {
    if(fitting||disposed||busy||!ready||commit.disabled)return;
    const next={...current};
    keys.forEach((key,i)=>{
      if(looks[i]===original[i])return;
      next[key]=looks[i];
      delete next[i?'partnerFit':'fit'];
    });
    busy=true;
    sync();
    try {
      await setActive(owner,next,current);
      current=next;
      original=looks.slice();
    } catch(error) {
      if(!disposed)notice(['stale','missing'].includes(error.code)
        ?t('Вигляд змінився. Відкрийте гардероб знову.','Selection changed. Reopen the wardrobe.')
        :t('Не вдалося зберегти образ у браузері.','Could not save in this browser.'));
      return;
    } finally {busy=false;if(!disposed)sync();}
    saved(next);
    if(!disposed) {
      notice(t('Образ збережено в цьому браузері','Outfit saved in this browser'));
    }
  }
  return {
    ready:load(),save,zoom,preview,get busy(){return busy;},get index(){return preset();},get actor(){return active;},
    step(delta) {
      if(fitting||!supported[active])return;
      choose((preset()+delta+labels.length)%labels.length);
      rack.children[preset()]?.focus({preventScroll:true});
    },
    dispose() {
      if(disposed)return;
      disposed=true;ready=false;
      controller.abort();
      cancelAnimationFrame(renderJob);
      resize.disconnect();
      model.dispose();
      people.remove();
      if(!fitting)rack.replaceChildren();
      delete modal.dataset.fittingScene;
      modal.style.removeProperty('--pc-floor');
      display.classList.remove('pc-stage');
      display.style.removeProperty('--pc-focus');
      display.style.removeProperty('transform');
      display.style.removeProperty('transform-origin');
      if(field) {
        pin.style.removeProperty('top');
        pin.style.removeProperty('left');
        zoom(false);
      }
    }
  };
}
