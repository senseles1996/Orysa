// Private presets and collection previews share the same local viewer.
// In collection mode the caller owns the rack, purchases and save action.
import {readAvatar,setActive} from './personal-account.js?v=3';
import {costume} from './personal-fit.js?v=1';

export function personalCloset({modal,owner,shelf,notice,renderer,saved,items=[],fitting,personIndex=0,rotation,onActor,light,walking,paused=false}) {
  const $=selector=>modal.querySelector(selector);
  const stage=$('.wc-stage'), display=$('.wc-display'), pin=$('.piece-pin');
  const rack=$('.wc-rack'), commit=$('.wc-save'), shop=$('.wc-shop');
  const t=(uk,en)=>document.documentElement.lang==='uk'?uk:en;
  const labels=t(['Оригінал','Стріт','Денім','Спорт'],['Original','Street','Denim','Sport']);
  const detail=t(['Оригінальний одяг','Вітрівка','Світлий верх','Спортивний топ'],
                 ['Original outfit','Windbreaker','Light top','Sport top']);
  // Atelier outfits use only pieces the wearer already owns. Save the
  // resolved fit, never a catalogue index that could change with inventory.
  const presets=[0,1,2,3];
  const owned=(slot,options)=>options.find(id=>items.some(([s,k,,ok])=>s===slot&&k===id&&ok===true));
  function atelier(name,topOptions,bottomOptions,shoeOptions,tones) {
    const top=owned('top',topOptions),bottoms=owned('bottoms',bottomOptions),shoes=owned('shoes',shoeOptions);
    if(!top||!bottoms||!shoes)return;
    const [top_color,bottom_color,shoe_color]=tones;
    presets.push({look:1,fit:{top,top_color,bottoms,bottom_color,shoes,shoe_color}});
    labels.push(name);
    detail.push('Andrii Atelier · '+name);
  }
  atelier(t('Графіт','Graphite'),['jacket','hoodie','tshirt'],['cargo','jeans'],['boots','sneakers'],['#30323e','#171925','#dbdce1']);
  atelier(t('Шавлія','Sage'),['shirt','sweater','tshirt'],['trousers','jeans'],['shoes','sneakers'],['#849d88','#e7d9c2','#674738']);
  atelier(t('Вишня','Cherry'),['blazer','hoodie','tshirt'],['trousers','jeans'],['platform','sneakers'],['#8d2343','#242133','#f9eadb']);
  let current=shelf.active;
  const ids=current.partner?[current.id,current.partner]:[current.id];
  const names=ids.map(id=>shelf.items.find(item=>item.id===id)?.name||'');
  const keys=ids.map((_,i)=>i?'partnerLook':'look');
  const looks=ids.map((_,i)=>costume(current,i,items));
  const match=value=>presets.findIndex(p=>JSON.stringify(p)===JSON.stringify(value));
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
  let active=0,ready=false,busy=false,disposed=false,renderJob=0,drag;
  let angle=Number.isFinite(rotation)?rotation:(current.angle||0)*Math.PI/180;
  walking??=!paused&&current.motion===1;
  // Use the fitting state before the first render and after every tab change.
  function applyMotion() {
    const mode=walking?1:(paused||current.motion===1)?2:current.motion;
    model.pose(mode,current.gesture,current.emotes);
  }
  let field=fitting?null:'top';
  const preset=()=>match(looks[active])>=0?match(looks[active]):looks[active].look;
  const controller=new AbortController();
  const listen=(event,fn)=>display.addEventListener(event,fn,{signal:controller.signal});
  const resize=new ResizeObserver(place);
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
      b.setAttribute('aria-pressed',String(match(looks[active])===i));
      b.disabled=busy;
    }
    const label=match(looks[active])>=0?detail[preset()]:t('Мій комплект','Custom outfit');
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
    if(!ready||busy||!supported[active]||value===match(looks[active]))return;
    looks[active]=match(original[active])===value?original[active]:presets[value];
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
    try {model.thumbnail(canvas,presets[next],active);}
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
    if(user)onActor?.(index);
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
  // Layout reads happen on changes, never on every step of the walk.
  let layout,camera,transition;
  function place() {
    if(!ready||disposed||!field)return;
    const target=current.partner?display.children[active]:display;
    const close=stage.classList.contains('zoom-piece');
    if(camera&&(layout.close!==close||layout.active!==active||layout.field!==field)) {
      transition={from:camera,start:performance.now(),move:layout.active!==active||layout.field!==field};
    }
    layout={close,active,field,width:display.clientWidth,height:display.clientHeight,mid:target.clientWidth/2,
      left:display.offsetLeft,top:display.offsetTop,
      x:current.partner?target.offsetLeft:0,y:current.partner?target.offsetTop:0};
    modal.style.setProperty('--pc-floor',stage.offsetTop+layout.top+layout.height+84+'px');
    display.style.transformOrigin='0 0';
    pin.style.left=pin.style.top='0';
    pin.toggleAttribute('data-shoe',field==='shoes');
    layout.shoeFloor=Math.max(layout.height*.45,Math.min(layout.height*.73,layout.height-60));
    if(field==='shoes')stage.style.setProperty('--shoe-floor',layout.top+layout.shoeFloor+'px');
    model.track(field,follow,active);
    model.detail(close,active);
  }
  // Keep one clock for rig, camera and marker. Follow the skinned point
  // throughout zoom and ease between points only when changing a selection.
  function follow(point,now) {
    const {width,height,close,left,top}=layout;
    const x=layout.x+point.x,y=layout.y+point.y;
    // Frame both shoes around the stage floor. Only the marker follows
    // the moving foot, so the camera doesn't rock with each stride.
    const shoes=field==='shoes';
    const scale=!close ? 1 : field==='bottoms' ? 2.5 :
      shoes ? Math.min(4.4,(walking&&!reduced.matches?1.8:2.85)*width/point.height) : 4.4;
    const dx=!close ? 0 : shoes ? width*.5-(layout.x+layout.mid)*scale : width*.29-x*scale;
    const dy=!close ? 0 : shoes ? layout.shoeFloor-(layout.y+point.floor)*scale : height*.5-y*scale;
    camera={x,y,scale,dx,dy};
    if(transition) {
      const t=reduced.matches?1:Math.min(1,Math.max(0,(now-transition.start)/560));
      const tail=(1-t)**3, {from,move}=transition;
      for(const key of ['scale','dx','dy'])camera[key]+=(from[key]-camera[key])*tail;
      if(move) {
        camera.x+=(from.x-x)*tail;
        camera.y+=(from.y-y)*tail;
      }
      if(t===1)transition=null;
    }
    const u=left+camera.x*camera.scale+camera.dx;
    const v=top+camera.y*camera.scale+camera.dy;
    if(close&&shoes) {
      // Keep the caption below the planted sole as the other foot lifts.
      const margin=width*.28, floor=top+(layout.y+point.floor)*camera.scale+camera.dy;
      pin.style.setProperty('--shoe-shift',Math.max(left+margin,Math.min(left+width-margin,u))-u+'px');
      pin.style.setProperty('--shoe-depth',Math.max(4,floor-v-10)+'px');
    }
    if(close)display.style.setProperty('--pc-focus',camera.y+'px');
    display.style.transform='translate('+camera.dx+'px,'+camera.dy+'px) scale('+camera.scale+')';
    // Independent translation won't shrink toward (0,0) on :active scale.
    pin.style.translate='calc('+u+'px - 50%) calc('+v+'px - 50%)';
    return !!transition;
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
      model.light(light??current.light);
      applyMotion();
      await model.select(display,...bytes,...looks);
      if(disposed)return false;
      model.turn(angle);
      ids.forEach((_,i)=>supported.push(model.canDress(i)));
      const first=fitting?.index??(ids[personIndex]?personIndex:0);
      // A compatible partner is never a substitute for the chosen model.
      if(fitting&&!supported[first])return false;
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
      const fitKey=i?'partnerFit':'fit';
      next[key]=looks[i].look??looks[i];
      if(looks[i].fit)next[fitKey]={...looks[i].fit};
      else delete next[fitKey];
    });
    busy=true;
    sync();
    let synced;
    try {
      synced=await setActive(owner,next,current);
      current=next;
      original=looks.slice();
    } catch(error) {
      if(!disposed)notice(['stale','missing'].includes(error.code)
        ?t('Вигляд змінився. Відкрийте гардероб знову.','Selection changed. Reopen the wardrobe.')
        :t('Не вдалося зберегти образ. Перевір з’єднання.','Could not save. Check your connection.'));
      return;
    } finally {busy=false;if(!disposed)sync();}
    saved(next);
    if(!disposed) {
      notice(synced?t('Образ збережено на пристроях','Outfit saved on devices'):
        t('Образ збережено в цьому браузері','Outfit saved in this browser'));
    }
  }
  return {
    ready:load(),save,zoom,preview,get busy(){return busy;},get index(){return preset();},get actor(){return active;},
    get rotation(){return angle;},
    motion(walk=current.motion===1) {
      if(!ready||!model.animated)return false;
      if(walking!==walk&&field==='shoes'&&layout?.close&&camera)
        transition={from:camera,start:performance.now(),move:false};
      walking=walk;
      applyMotion();
      return true;
    },
    // Enter fitting in place. Keep the decoded avatars and live canvases,
    // but never carry an unsaved preset or thumbnail job into the shop.
    toFitting(change) {
      if(!ready||busy||fitting||!supported[active]||looks.some((v,i)=>v!==original[i]))return false;
      cancelAnimationFrame(renderJob);
      fitting={index:active,change};
      select(active);
      return true;
    },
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
      stage.style.removeProperty('--shoe-floor');
      display.classList.remove('pc-stage');
      display.style.removeProperty('--pc-focus');
      display.style.removeProperty('transform');
      display.style.removeProperty('transform-origin');
      if(field) {
        pin.style.removeProperty('top');
        pin.style.removeProperty('left');
        pin.style.removeProperty('translate');
        pin.style.removeProperty('--shoe-shift');
        pin.style.removeProperty('--shoe-depth');
        pin.removeAttribute('data-shoe');
        zoom(false);
      }
    }
  };
}
