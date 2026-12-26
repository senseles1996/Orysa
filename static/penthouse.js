// A small software renderer for turned furniture. Dimensions in metres.
// Rasterize the front and back of each ring into an orthographic depth
// buffer once per finish. Moving furniture only changes floor projection.
// This leaves the phone's WebGL context and animation loop to the avatar.
const clamp=(v,lo=0,hi=1)=>Math.min(hi,Math.max(lo,v));
const finishes=[[234,212,181],[146,72,46],[66,81,71]];
const brass=[187,134,74], bronze=[74,48,34];
const shapes=[
  {width:.84, height:.50, profile:[
    // Foot, leather welt, seat and domed top. Radius, elevation, surface.
    [.32,0],[.325,.04,'dark'],[.333,.044,'gold'],[.333,.055,'gold'],
    [.378,.071],[.396,.09],[.4,.135],[.401,.316],[.394,.336],
    [.383,.342,'dark'],[.396,.348],[.403,.355],[.405,.363],
    [.4,.386],[.381,.411],[.35,.43],[.29,.443],[.18,.449],[0,.452]
  ]},
  {width:.72, height:.55, profile:[
    [.19,0],[.19,.021,'gold'],[.181,.028,'dark'],[.179,.42,'reed'],
    [.193,.44,'dark'],[.3,.444,'gold'],[.34,.458,'stone'],
    [.34,.505,'stone'],[.334,.511,'stone'],[0,.511,'stone']
  ]},
  {width:.44, height:1.44, profile:[
    [.18,0],[.18,.03,'dark'],[.165,.04,'gold'],[.087,.07,'gold'],
    [.078,.44,'stone'],[.061,.45,'gold'],[.016,.46,'dark'],
    [.016,1.025,'gold'],[.07,1.06,'gold'],[.07,1.08,'dark'],
    ...Array.from({length:46},(_,i)=>{
      const angle=-1.18+i*2.75/45;
      return [.18*Math.cos(angle),1.247+.18*Math.sin(angle),'opal'];
    })
  ]},
  // Three turned ceramic vessels. Profiles share the room lighting and
  // projection with the furniture. Each shape has a recessed opening.
  {width:.54,height:.76,profile:[
    [.15,0],[.17,.025,'gold'],[.18,.12,'stone'],[.239,.34,'stone'],
    [.244,.46,'stone'],[.227,.53,'stone'],[.192,.58,'stone'],
    [.105,.63,'stone'],[.09,.69,'stone'],[.09,.725,'gold'],[.073,.725,'gold'],[0,.7,'dark']
  ]},
  {width:.62,height:.76,profile:[
    [.14,0],[.153,.04,'dark'],[.248,.12],[.296,.235],[.298,.29],
    [.27,.36],[.211,.42],[.1,.455],[.075,.49],[.075,.58],
    [.084,.59,'gold'],[.084,.605,'gold'],[.063,.605,'gold'],[0,.59,'dark']
  ]},
  {width:.48,height:.76,profile:[
    [.13,0],[.155,.03,'gold'],[.17,.16],[.211,.38],[.21,.44],[.197,.48],
    [.15,.52],[.091,.54],[.09,.56,'gold'],[.115,.58],
    [.135,.64],[.13,.67],[.105,.705],[.095,.72,'gold'],[.082,.72,'gold'],[0,.705,'dark']
  ]}
];

// A cut-glass orb on a fluted plinth, a gilt lotus, and an armillary sphere.
// Render once at the same floor origin used by the other room pieces.
function ornament(canvas,key){
  canvas.width=256;canvas.height=330;
  canvas.parentElement.style.setProperty('--base','8%');
  const c=canvas.getContext('2d');
  const gradient=(x,w,stops)=>{
    const g=c.createLinearGradient(x,0,x+w,0);
    stops.forEach((s,i)=>g.addColorStop(i/(stops.length-1),s));return g;
  };
  const gold=gradient(12,232,['#5f301c','#dfa254','#fff4b3','#986038','#efb958','#67371a']);
  const enamel=gradient(47,162,['#16142c','#334164','#0c1625','#222a48','#151636']);
  function ring(rx,ry,tilt=0,stroke=gold,width=6){
    c.beginPath();c.ellipse(128,127,rx,ry,tilt,0,2*Math.PI);
    c.strokeStyle=stroke;c.lineWidth=width;c.stroke();
  }
  function oval(x,y,w,h,fill,tilt=0){
    c.beginPath();c.ellipse(x,y,w,h,tilt,0,2*Math.PI);c.fillStyle=fill;c.fill();
  }
  function stand(x,y,w,h,color){
    c.fillStyle=color;c.fillRect(128-w,y,w*2,h);
    oval(x,y+h,w,w*.16,color);oval(x,y,w,w*.16,color);
  }
  stand(128,276,86,13,gold);stand(128,248,77,29,enamel);
  stand(128,249,75,2,gold);
  stand(128,236,53,12,gold);stand(128,182,14,54,gold);
  const solar=key==='solar',moon=key==='moon';
  if(solar){
    for(let j=0;j<2;j++)for(let i=-3;i<=3;i++){
      const a=i*.37+j*.1;
      c.save();c.translate(128,197+j*10);c.rotate(a);
      const petal=gradient(-31,62,j?['#9a2c4e','#fc9370','#e56062']:['#ea8046','#fff8a2','#c55028']);
      c.beginPath();c.moveTo(0,0);c.bezierCurveTo(-37,-52,-29,-107,0,-143+j*39);
      c.bezierCurveTo(29,-107,37,-52,0,0);
      c.fillStyle=petal;c.fill();c.lineWidth=3;c.strokeStyle='#ffde85';c.stroke();c.restore();
    }
    oval(128,200,40,10,gold);return;
  }
  ring(110,110,0,gold,8);
  if(moon){ring(70,105,.68);ring(44,109,-.75);}
  const r=moon?52:84;
  const orb=c.createRadialGradient(102,88,4,128,127,r);
  (moon?['#fffcee','#ffdea9','#b693df','#5d5198','#ffd69a']:['#f0ffff','#62f1e6','#047f9a','#073050','#50cec6'])
    .forEach((s,i)=>orb.addColorStop(i/4,s));
  oval(128,127,r,r,orb);oval(102,92,22,9,'#ffffff94',-.62);
  ring(116,33,-.38,gold,5);
  oval(221,75,13,13,gold);oval(217,71,4,4,'#fff5d2');
}

export function paintDecor(canvas,key) {
  if(['tide','solar','moon'].includes(key))return ornament(canvas,key);
  const i=['alba','siena','jade'].indexOf(key);
  if(i>=0)paint(canvas,i+3,i,false);
}

function paint(canvas,id,finish,lit) {
  const {width,height,profile}=shapes[id];
  const px=360, pitch=.235, upright=Math.sqrt(1-pitch*pitch);
  const w=canvas.width=Math.ceil(width*px), h=canvas.height=Math.ceil((height+.15)*px);
  const ctx=canvas.getContext('2d'), image=ctx.createImageData(w,h);
  const buffer=new Float32Array(w*h).fill(-Infinity);
  const foot=h- Math.ceil(.12*px);
  canvas.parentElement.style.setProperty('--base',100*(h-foot)/h+'%');
  for(let i=1;i<profile.length;i++) {
    const [r0,y0]=profile[i-1], [r1,y1,surface]=profile[i];
    const dy=y1-y0, dr=r1-r0, length=Math.hypot(dy,dr);
    const up=-dr/length, out=dy/length;
    const rgb=surface==='gold'?brass:surface==='dark'||surface==='reed'?bronze:
      surface==='opal'?(lit?[255,227,181]:[226,214,192]):finishes[finish];
    // Intersect each column with the two edge circles. Adjacent spans
    // meet exactly at the silhouette, including the top of a flat slab.
    const radius=Math.max(r0,r1)*px;
    for(let u=Math.ceil(w/2-radius-.5);u<w/2+radius;u++) {
      const x=u+.5-w/2;
      if(Math.abs(x)>radius)continue;
      const z0=Math.sqrt(Math.max(0,(r0*px)**2-x*x));
      const z1=Math.sqrt(Math.max(0,(r1*px)**2-x*x));
      const low=dr>0?clamp((Math.abs(x)/px-r0)/dr):0;
      const high=dr<0?clamp((Math.abs(x)/px-r0)/dr):1;
      const bottom=px*(y0+dy*low), top=px*(y0+dy*high);
      for(let side=1;side>=-1;side-=2) {
        const first=foot-bottom*upright+side*z0*pitch;
        const last=foot-top*upright+side*z1*pitch;
        if(side*(first-last)<=0)continue;
        for(let v=Math.ceil(Math.min(first,last));v<=Math.floor(Math.max(first,last));v++) {
          const t=(v-first)/(last-first||1);
          const y=bottom+(top-bottom)*t, z=z0+(z1-z0)*t;
          const inv=1/(Math.sqrt(x*x+z*z)||1);
          const nx=x*inv, nz=side*z*inv, depth=side*z*upright+y*pitch;
          const offset=v*w+u;
          if(buffer[offset]>depth)continue;
          buffer[offset]=depth;
          // Broad warm window on the left, bounce off the floor, right rim.
          const key=clamp((-.82*nx+.28*nz)*out+.66*up);
          const rim=Math.pow(clamp(nx*.93+nz*.31),12);
          const spec=Math.pow(clamp((-.55*nx+.83*nz)*out+.25*up),20);
          const grain=(Math.imul((u+v*761)^Math.imul(u,v),2654435761)>>>24)/255-.5;
          let diffuse=.56+key*.58+.14*up+.26*rim;
          let shine=8*spec;
          if(surface==='gold'||surface==='dark') {
            diffuse=.24+.65*key+.28*Math.sin(nx*13)+.54*rim;
            shine=128*spec+74*Math.pow(clamp(nx*.77+nz*.64),64);
          } else if(surface==='reed') {
            diffuse*=.98+.34*Math.cos(64*Math.atan2(nx,nz));
          } else if(surface==='stone') {
            const vein=Math.sin(.018*u+.054*v+.63*Math.sin(.082*u+.022*v)+.36*Math.sin(.046*v+.03*u)+.13*grain);
            diffuse+=.085*grain-.155*Math.pow(Math.abs(vein),48);
          } else if(surface==='opal') {
            diffuse=lit?1.16+.11*up+.11*key:.66+.31*key+.1*up;
            shine=lit?20:43*spec;
          } else {
            diffuse+=grain*.16+.12*Math.pow(1-Math.abs(nz),3);
          }
          diffuse*=.68+.32*clamp(y/38);
          for(let channel=0;channel<3;channel++) {
            image.data[4*offset+channel]=rgb[channel]*diffuse*(1-channel*.033)+shine;
          }
          image.data[4*offset+3]=255;
        }
      }
    }
  }
  ctx.putImageData(image,0,0);
}

const initial=()=>[
  {x:.205,z:.54,finish:1,show:true},
  {x:.782,z:.55,finish:0,show:true},
  {x:.871,z:.06,finish:0,show:true}
];
function valid(items) {
  return Array.isArray(items)&&items.length===3&&items.every(item=>item&&
    Number.isFinite(item.x)&&clamp(item.x)===item.x&&Number.isFinite(item.z)&&
    clamp(item.z)===item.z&&[0,1,2].includes(item.finish)&&typeof item.show==='boolean');
}

export function install(root,hero,stage,t) {
  const names=[t('Пуф','Ottoman'),t('Столик','Table'),t('Торшер','Floor lamp')];
  const colors=[t('Пісок','Sand'),t('Теракота','Terracotta'),t('Олива','Olive')];
  const storage='orysa:penthouse:1:'+(root.dataset.scan||location.pathname);
  let saved=initial(),lamp=true,selected=0,items,lit,drag;
  try {
    const data=JSON.parse(localStorage.getItem(storage));
    if(valid(data?.items)&&typeof data.lamp==='boolean') {
      saved=data.items;
      lamp=data.lamp;
    }
  } catch {}
  function element(tag,cls,parent,text) {
    const node=document.createElement(tag);
    node.className=cls;
    if(tag==='button')node.type='button';
    if(text)node.textContent=text;
    parent.append(node);
    return node;
  }
  const title=t('Інтер’єр','Interior');
  const enter=element('button','ph-enter',hero,title);
  enter.setAttribute('aria-haspopup','dialog');
  enter.hidden=true;
  const dialog=element('dialog','ph-editor',document.body);
  dialog.setAttribute('aria-label',title);
  const field=element('div','ph-field room-art',dialog);
  field.dataset.scene='penthouse';
  const header=element('header','ph-head',dialog);
  const cancel=element('button','ph-cancel',header,'×');
  cancel.setAttribute('aria-label',t('Скасувати','Cancel'));
  element('strong','',header,t('Пентхаус','Penthouse'));
  const save=element('button','ph-save',header,t('Зберегти','Save'));
  const panel=element('section','ph-panel',dialog);
  const hint=element('div','ph-hint',panel);
  hint.setAttribute('role','status');
  const tabs=element('div','ph-tabs',panel);
  const choices=names.map((name,id)=>{
    const b=element('button','',tabs,name);
    b.onclick=()=>{selected=id;sync();};
    return b;
  });
  const tools=element('div','ph-tools',panel);
  const swatches=colors.map((name,index)=>{
    const b=element('button','ph-swatch',tools);
    b.style.setProperty('--finish','rgb('+finishes[index].join(',')+')');
    b.setAttribute('aria-label',name);
    function applyFinish() {
      if(b.disabled||items[selected].finish===index)return;
      items[selected].finish=index;
      sync();
    }
    // Chromium can suppress the first synthetic click after a touch drag.
    // Commit only a release over this swatch. A following click is idempotent.
    b.onpointerup=e=>{
      if(e.isPrimary&&e.pointerType==='touch'&&b.contains(document.elementFromPoint(e.clientX,e.clientY)))applyFinish();
    };
    b.onclick=applyFinish;
    return b;
  });
  const toggle=element('button','ph-toggle',tools);
  toggle.innerHTML='<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M9 17c0-4-4-4-4-9a7 7 0 0 1 14 0c0 5-4 5-4 9zm1 3h4m-3 2h2"/></svg>';
  const visibility=element('button','ph-visibility',tools);
  const reset=element('button','ph-reset',tools,'↺');
  reset.setAttribute('aria-label',t('Початкове розташування','Reset layout'));
  const help=element('small','',panel,t('Зберігається на цьому пристрої','Saved on this device'));
  const floor=element('div','ph-floor',field);
  const pieces=names.map((name,id)=>{
    const b=element('button','ph-piece',floor);
    b.setAttribute('aria-label',name);
    b.dataset.object=id;
    const canvas=element('canvas','',b);
    b.onpointerdown=e=>{
      if(!dialog.open||!e.isPrimary||e.button!==0||drag)return;
      b.setPointerCapture(e.pointerId);
      // At an edge, start at the visible centre after clipping or a resize.
      const rect=b.getBoundingClientRect();
      drag={id:e.pointerId,x:e.clientX,y:e.clientY,start:{
        x:(rect.left+rect.width/2-floor.getBoundingClientRect().left)/floor.clientWidth,
        z:items[id].z
      }};
      selected=id;
      sync();
    };
    b.onpointermove=e=>{
      if(!drag||e.pointerId!==drag.id||!dialog.open)return;
      move(id,drag.start.x+(e.clientX-drag.x)/floor.clientWidth,
        drag.start.z+(e.clientY-drag.y)/floor.clientHeight);
    };
    b.onpointercancel=b.onpointerup=b.onlostpointercapture=e=>{
      if(drag?.id!==e.pointerId)return;
      drag=null;
      if(b.hasPointerCapture(e.pointerId))b.releasePointerCapture(e.pointerId);
    };
    b.onkeydown=e=>{
      if(!dialog.open||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
      e.preventDefault();
      selected=id;
      const {x,z}=items[id];
      move(id,x+.025*((e.key==='ArrowRight')-(e.key==='ArrowLeft')),
        z+.06*((e.key==='ArrowDown')-(e.key==='ArrowUp')));
      sync();
    };
    b.onclick=()=>{selected=id;sync();};
    return {b,canvas};
  });

  function scale(id,z) {
    return Math.min(floor.clientWidth*.325,(field.clientHeight||hero.clientHeight)*.276)*(1+.50*z)*shapes[id].width;
  }
  function free(id,x,z) {
    return !items.some((p,k)=>k!==id&&p.show&&Math.hypot((p.x-x)*floor.clientWidth,
      (p.z-z)*floor.clientHeight*2.6)<.45*(scale(id,z)+scale(k,p.z)));
  }
  function move(id,x,z) {
    const item=items[id];
    z=clamp(z);
    const margin=(scale(id,z)/2+4)/floor.clientWidth;
    x=clamp(x,margin,1-margin);
    // Keep centres apart in the projected floor plane. There is always
    // room to drag around another piece via the front or the back.
    if(!free(id,x,z))return;
    item.x=x;
    item.z=z;
    layout();
  }
  function layout() {
    if(!items||!floor.clientWidth)return;
    items.forEach(({x,z},id)=>{
      const {b}=pieces[id];
      const width=scale(id,z);
      const edge=width/2+4;
      b.style.width=width+'px';
      b.style.left=clamp(x*floor.clientWidth,edge,floor.clientWidth-edge)+'px';
      b.style.top=100*z+'%';
      b.style.zIndex=1+Math.round(z*100);
    });
  }
  function sync() {
    pieces.forEach(({b,canvas},id)=>{
      const item=items[id], active=id===selected;
      choices[id].setAttribute('aria-pressed',String(active));
      choices[id].classList.toggle('ph-absent',!item.show);
      b.hidden=!item.show;
      b.setAttribute('aria-pressed',String(active));
      b.classList.toggle('ph-lit',id===2&&lit);
      const key=item.finish+':'+(id===2&&lit);
      if(item.show&&canvas.dataset.finish!==key) {
        paint(canvas,id,item.finish,lit);
        canvas.dataset.finish=key;
      }
    });
    const item=items[selected];
    hint.textContent=item.show?t('Перетягни предмет по підлозі','Drag an object on the floor'):t('Предмет приховано','Object hidden');
    swatches.forEach((b,index)=>{
      b.setAttribute('aria-pressed',String(index===item.finish));
      b.disabled=!item.show;
    });
    toggle.hidden=selected!==2;
    toggle.disabled=!item.show;
    toggle.setAttribute('aria-pressed',String(lit));
    toggle.setAttribute("aria-label",lit?t("Вимкнути торшер","Turn lamp off"):t("Увімкнути торшер","Turn lamp on"));
    visibility.textContent=item.show?t('Сховати','Hide'):t('Додати','Add');
    layout();
  }
  toggle.onclick=()=>{lit=!lit;sync();};
  visibility.onclick=()=>{
    const item=items[selected];
    item.show=!item.show;
    if(item.show) {
      // Another piece may now occupy the old position.
      let best=Infinity, position;
      const check=(x,z)=>{
        const margin=(scale(selected,z)/2+4)/floor.clientWidth;
        x=clamp(x,margin,1-margin);
        const distance=(x-item.x)**2+(z-item.z)**2;
        if(distance<best&&free(selected,x,z)){best=distance;position={x,z};}
      };
      check(item.x,item.z);
      if(best>0)for(let i=0;i<=20;i++)for(let j=0;j<=10;j++)check(i/20,j/10);
      if(position)Object.assign(item,position);
    }
    sync();
  };
  reset.onclick=()=>{items=initial();lit=true;sync();};
  const editing=()=>location.hash==='#world-room'&&!root.hidden&&
    (stage.dataset.preview||stage.dataset.scene)==='penthouse'&&
    new URLSearchParams(location.search).get('room')!=='aura';
  function update() {
    const visible=editing();
    enter.hidden=!visible;
    if(!visible&&dialog.open)dialog.close();
    if(dialog.open)return;
    const actor=hero.querySelector('.pm-set:not([hidden])');
    if(!visible||(actor&&actor.dataset.frame!=='0')){floor.remove();return;}
    const parent=actor||stage;
    if(floor.parentElement!==parent) {
      parent.insertBefore(floor,parent.querySelector(':scope > .pm-plane, :scope > .loft-identity'));
      floor.inert=true;
      items=saved;lit=lamp;
      sync();
    }
  }
  let trial;
  const ownsRoom=()=>JSON.parse(root.dataset.collection).items.some(
    ([field,key,,owned])=>field==='scene'&&key==='penthouse'&&owned);
  enter.onclick=()=>{
    const access=ownsRoom();
    const {canPurchase,prices}=JSON.parse(root.dataset.collection);
    save.textContent=access?t('Зберегти','Save'):canPurchase?prices.penthouse+' OC →':t('Закрити','Close');
    help.textContent=access?t('Зберігається на цьому пристрої','Saved on this device'):
      t('Примірка · зберігати можна у власній кімнаті','Preview · own this room to save');
    selected=0;
    items=trial?.items||saved.map(p=>({...p}));
    lit=trial?.lit??lamp;
    trial=null;
    field.append(floor);
    floor.inert=false;
    dialog.showModal();
    sync();
  };
  cancel.onclick=()=>dialog.close();
  save.onclick=()=>{
    if(!ownsRoom()) {
      trial={items,lit};
      dialog.close();
      if(JSON.parse(root.dataset.collection).canPurchase)root.openLoftPanel('#piece=penthouse');
      return;
    }
    try {localStorage.setItem(storage,JSON.stringify({items,lamp:lit}));}
    catch {
      help.textContent=t('Сховище недоступне. Зміни не збережено.','Storage unavailable. Changes were not saved.');
      return;
    }
    saved=items;lamp=lit;
    dialog.close();
  };
  dialog.onclose=()=>{drag=null;update();};
  new ResizeObserver(layout).observe(floor);
  new MutationObserver(update).observe(hero,{subtree:true,childList:true,attributes:true,
    attributeFilter:['data-frame','data-scene','data-preview']});
  window.addEventListener('hashchange',update);
  window.addEventListener('pageshow',update);
  update();
}
