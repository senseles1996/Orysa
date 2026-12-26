// Orthographic 6 × 6 sea, seen from 60°. Only group hull cells the server
// has actually disclosed on this side of the board. A hit on a hidden ship
// stays a single buoy, never a guess at the ship's size or direction.
function renderFleetSea(sea, cells, mine, impact, phase) {
  sea.clear();
  const box=(...args)=>sea.box(...args);
  const brass='#e0ba74', steel='#5c859f', navy='#10293e', foam='#a2efee';
  const water=['#08618a','#125982','#0a527b','#0a5076','#114969','#104263'];
  const active=phase<1 && Number.isInteger(impact);
  const sinking=active && cells[impact]==='x';
  const cx=active?impact%6-2.5:0, cz=active?Math.floor(impact/6)-2.5:0;
  const smooth=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
  // The sea settles into the same pose as a still frame. A hit cannot
  // displace any touch target or change the projection of the board.
  const swell=active?Math.sin(Math.PI*phase):0;
  const wave=(x,z)=>swell*Math.sin(6.4*Math.hypot(x-cx,z-cz)-phase*12);
  box(0,-.21,0,6.36,.31,6.36,navy,{round:.10,metal:.54});
  box(0,-.09,0,6.21,.10,6.21,steel,{round:.04,metal:.65});
  box(0,-.06,0,6.09,.08,6.09,'#58b7c6');
  for(let i=0;i<36;++i){
    const x=i%6-2.5, z=Math.floor(i/6)-2.5, mark=cells[i];
    box(x,-.031,z,.97,.064,.97,mark==='.'?'#0b2b4c':water[Math.floor(i/6)],{rough:.4});
    if(mark==='-'){
      if(!mine) box(x,.012,z,.067,.018,.073,'#67bacd');
      if((i*7)%5<2){
        // Short bands of reflected sunlight break the tiled horizon.
        const light=wave(x,z);
        box(x-.23,.010,z-.31+.037*light,.20+.08*light,.012,.027,light>.45?'#77d9e4':'#378ca6',{ry:8});
        box(x-.10,.010,z-.25+.025*light,.097,.012,.025,'#3c97b0',{ry:8});
      }
    }
    if(mark==='o'){
      sea.cylinder(x,.022,z,.226,.037,'#71c8de');
      sea.cylinder(x,.042,z,.175,.014,'#206b94');
      sea.sphere(x,.062,z,.098,'#e0f9ff');
    }
  }
  for(let i=-2;i<=2;i++){
    box(0,.006,i,6,.009,.024,'#4e99ae');
    box(i,.006,0,.024,.009,6,'#4e99ae');
  }
  for(const sign of [-1,1]){
    box(sign*3.086,-.017,0,.074,.063,6.19,steel,{metal:.65});
    box(0,-.017,sign*3.086,6.19,.063,.074,steel,{metal:.65});
    for(const edge of [-1,1])sea.cylinder(sign*3.085,.03,edge*3.085,.08,.064,brass,{metal:.72});
  }

  // Build each destroyer in local bow-to-stern coordinates. Neighbouring
  // ships never touch, so an uninterrupted run is exactly one exposed hull.
  function ship(first,stride,n,sunk){
    const x=first%6-2.5, z=Math.floor(first/6)-2.5, vertical=stride===6;
    const length=n-.17, width=n===1?.44:.60;
    const mid=(n-1)*.5, mx=x+(vertical?0:mid), mz=z+(vertical?mid:0);
    // Pitch around the beam, close to the damaged end. Only the just-sunk
    // vessel dives. Old wrecks remain still even if another hull is struck.
    const slot=(impact-first)/stride;
    const diving=sinking && sunk && Number.isInteger(slot) && slot>=0 && slot<n;
    const depth=diving?smooth((phase-.07)/.83):0;
    const pitch=diving?(slot<mid?-1:1)*Math.sin(Math.PI*depth)*.65/n:0;
    const c=Math.cos(pitch), s=Math.sin(pitch), degrees=pitch*180/Math.PI;
    const heave=sunk?-.66*depth:.024*wave(mx,mz);
    function part(along,y,side,w,h,d,color,opts){
      const a=along*c+y*s;
      const facing=diving?{...opts,...(vertical?{rx:degrees}:{rz:-degrees})}:opts;
      box(mx+(vertical?side:a),heave+y*c-along*s,mz+(vertical?a:side),
        vertical?d:w,h,vertical?w:d,color,facing);
    }
    if(sunk){
      // Underwater silhouette stays on the surface layer. The depth buffer
      // clips the falling vessel against it, leaving the known wreck marked.
      box(mx,.015,mz,vertical?width:length,.021,vertical?length:width,'#213d53',{round:.012});
      if(!diving||depth>=1)return;
    }
    const hull=sunk?'#643845':'#345878', deck=sunk?'#ac5960':'#adc9d1';
    if(!sunk)part(.07,.041,.07,length,.075,width+.10,'#0d435f',{round:.07});
    part(0,.107,0,length,.18,width,hull,{round:.075,metal:.5});
    part(0,.198,0,length-.061,.067,width-.055,deck,{round:.03});
    part(-length*.12,.266,0,n===1?.28:.51,.144,width*.67,sunk?'#723746':steel,{round:.025});
    part(-length*.12,.347,0,n===1?.24:.44,.058,width*.62,'#f1f6ec');
    part(-length*.12,.308,width*.34,n===1?.19:.36,.047,.015,navy);
    part(length*.32,.252,0,.124,.052,width*.7,brass,{metal:.42});
    if(n>1){
      part(-length*.12,.459,0,.037,.207,.037,'#2e465a');
      part(-length*.12,.568,0,.214,.044,.055,'#ffe2a3');
      part(length*.20,.26,0,.29,.093,.28,'#6e8495',{round:.04});
      part(length*.30,.31,0,.34,.041,.053,navy);
      part(-length*.337,.26,0,.08,.064,.345,'#f49c64');
      part(-length*.40,.25,0,.08,.061,.345,'#fcdb94');
    }
    for(const sign of [-1,1]){
      const offset=sign*(width*.5+.064+.035*swell);
      const run=diving?length*(.52+.35*swell):length*.54;
      const a=diving?0:-length*.30;
      box(mx+(vertical?offset:a),.032,mz+(vertical?a:offset),
        vertical ? .034 : run,.024,vertical ? run : .034,foam);
    }
  }
  const visible=i=>cells[i]==='x'||(mine&&(cells[i]==='s'||cells[i]==='h'));
  for(let i=0;i<36;++i){
    if(!visible(i)||(i%6&&visible(i-1))||visible(i-6))continue;
    const stride=i%6<5 && visible(i+1) ? 1 : 6;
    let n=1;
    while((stride===6||i%6+n<6)&&visible(i+stride*n))++n;
    ship(i,stride,n,cells[i]==='x');
  }
  for(let i=0;i<36;++i){
    const x=i%6-2.5,z=Math.floor(i/6)-2.5;
    if(cells[i]==='x'){
      for(const ry of [-45,45])box(x,.077,z+.032,.62,.061,.105,'#ffc197',{ry});
    }else if(cells[i]==='h'){
      sea.cylinder(x,.333,z,.246,.095,'#a23827');
      sea.sphere(x,.437,z,.181,'#ff9634');
      sea.sphere(x-.04,.56,z,.107,'#ffffa5');
    }
  }
  if(active){
    const miss=cells[impact]==='o';
    // Two travelling fronts with a gap between them. The first wave
    // dissipates at the boundary. A sinking hull displaces more water.
    for(const delay of [0,.21]){
      const t=(phase-delay)/(1-delay);
      if(t<0||t>.96)continue;
      const radius=.13+(sinking?1.38:1.02)*t*(delay ? .74 : 1);
      for(let i=0;i<20;i++){
        const a=i*Math.PI/10, r=radius*(1+.046*Math.cos(5*a+phase*4));
        const x=cx+Math.cos(a)*r, z=cz+Math.sin(a)*r;
        if(Math.abs(x)>2.98||Math.abs(z)>2.98)continue;
        box(x,.029,z,.30*r,.015,.064*(1-t),delay?'#52bacd':foam,{ry:90-a*180/Math.PI});
      }
    }
    // Ballistic droplets with a common gravity and varied launch speed.
    // Outgoing fragments become water-coloured spray on the way down.
    const time=phase*(sinking?1.22:.72);
    for(let i=0;i<13;i++){
      const t=time-.023*(i%4), a=i*2.4;
      const h=(miss ? .04 : .28)+(2.1+.31*(i%5))*t-5.6*t*t;
      if(t<0||h<=.025)continue;
      const radius=.055+t*(.83+.25*(i%4));
      const x=cx+Math.cos(a)*radius, z=cz+Math.sin(a)*radius;
      if(Math.abs(x)>3||Math.abs(z)>3)continue;
      const size=.048+.008*(i%3);
      sea.ellipsoid(x,h,z,size,size*(1.1+Math.abs(.32-t)*2.4),size,
        !miss&&t<.24?(i%2?'#ffab45':'#ffebad'):'#d0faff');
    }
  }
  return sea.draw();
}

// One ocean at a time keeps the map playable beside the media controls.
window.OrysaBoards.fleet = (root, s, move, t) => {
  const b = s.board;
  const add = (parent, tag, cls, text = '') => {
    const el = document.createElement(tag);
    if (tag === 'button') el.type = 'button';
    el.className = cls;
    el.textContent = text;
    parent.append(el);
    return el;
  };
  const fleet = add(root, 'div', 'ob-fleet');
  const tabs = add(fleet, 'div', 'fleet-switch');
  const target = add(tabs, 'button', '', t('Ціль', 'Target') + ' · ' + b.enemyLeft);
  const own = add(tabs, 'button', '', t('Мій флот', 'My fleet') + ' · ' + b.ownLeft);
  const precise = add(tabs,'button','fleet-precision',t('Приціл','Aim'));
  window.OrysaBoards.tapButtons?.(tabs);
  let aiming=false,locked=null;
  const area = add(fleet, 'div', 'fleet-area');
  const grid = add(area, 'div', 'fleet-grid');
  let sea, burst;
  if (window.Orysa3D && !matchMedia('(forced-colors:active)').matches) {
    const canvas = add(area, 'canvas', 'fleet-sea');
    canvas.setAttribute('aria-hidden','true');
    try { sea=window.Orysa3D.scene(canvas,{width:6.72,elevation:60,yaw:0}); }
    catch { canvas.remove(); }
    if(sea){
      for(let i=0;i<6;++i){
        const col=add(area,'span','fleet-col','ABCDEF'[i]);
        const row=add(area,'span','fleet-axis',String(i+1));
        col.setAttribute('aria-hidden','true');
        row.setAttribute('aria-hidden','true');
        col.style.left=(50+100*(i-2.5)/6.72)+'%';
        row.style.top=(50+100*(i-2.5)*Math.sin(Math.PI/3)/6)+'%';
      }
    }
  }
  grid.dir = 'ltr';
  grid.setAttribute('role', 'group');
  const hint = add(fleet, 'div', 'fleet-hint');
  hint.setAttribute('role', 'status');
  const coord = n => 'ABCDEF'[n % 6] + (1 + Math.floor(n / 6));
  const marks = {
    '-':t('Невідомо','Unknown'), 's':t('Корабель','Ship'), 'o':t('Промах','Miss'),
    'h':t('Влучання','Hit'), 'x':t('Потоплено','Sunk'), '.':t('Вода','Water')
  };
  const last = b.last && b.last[1];
  const fired = b.last && b.last[0] === s.me;
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  // One public representation for geometry, enabled targets and screen
  // readers. Never treat an own-board ship marker as disclosed on Target.
  const targetCells=Array.from(b.target, mark=>mark==='s'?'-':mark);
  const result = b.last ? coord(last) + ' · ' + marks[(fired ? targetCells : b.mine)[last]] : '';
  const reticle = add(area,'span','fleet-aim');
  reticle.hidden=true;
  reticle.setAttribute('aria-hidden','true');
  const disarm=window.OrysaBoards.touchTrack(grid,'.fleet-cell',()=>{
    let selected;
    const clear=()=>{
      selected=null;
      reticle.hidden=true;
      for(const part of grid.children)part.classList.remove('fleet-line','fleet-lock');
    };
    return {clear,preview({over}){
      if(selected===over)return selected;
      clear();
      if(!over||over.disabled)return;
      selected=over;
      const index=Number(over.dataset.cell);
      for(let j=0;j<6;j++){
        grid.children[6*j+index%6].classList.add('fleet-line');
        grid.children[6*Math.floor(index/6)+j].classList.add('fleet-line');
      }
      over.classList.add('fleet-lock');
      reticle.textContent=coord(index);
      reticle.hidden=false;
      reticle.classList.toggle('fleet-right',index%6<3);
      return selected;
    }};
  });
  function show(mine,opening=false,returnToFleet=false) {
    disarm();
    const shoot = !mine && b.turn && s.status === 'active';
    locked=null;
    precise.hidden=!shoot;
    precise.setAttribute('aria-pressed',String(aiming));
    precise.textContent=aiming?t('Скасувати','Cancel'):t('Приціл','Aim');
    target.setAttribute('aria-pressed', String(!mine));
    own.setAttribute('aria-pressed', String(mine));
    grid.setAttribute('aria-label', (mine ? own : target).textContent);
    grid.replaceChildren();
    const cells=mine ? b.mine : targetCells;
    Array.from(cells).forEach((mark, i) => {
      const cell = add(grid, 'button', 'fleet-cell');
      cell.dataset.cell = i;
      cell.dataset.mark = mark;
      if (i === last && fired !== mine) cell.classList.add('fleet-last');
      cell.setAttribute('aria-label', coord(i) + ' · ' + (mark === '-' && mine ? marks['.'] : marks[mark]));
      cell.disabled = !shoot || mark !== '-';
      if(aiming&&!cell.disabled)cell.setAttribute('aria-pressed','false');
      if (!cell.disabled) cell.onclick = () => {
        if(!aiming)return move({cell:i});
        const same=locked===i;
        locked=same?null:i;
        // Keep the bearing visible after the temporary swipe reticle clears.
        Array.from(grid.children).forEach((part,j)=>{
          part.classList.toggle('fleet-bearing',!same&&(j%6===i%6||Math.floor(j/6)===Math.floor(i/6)));
          part.classList.toggle('fleet-locked',j===locked);
          if(!part.disabled)part.setAttribute('aria-pressed',String(j===locked));
        });
        precise.textContent=same?t('Скасувати','Cancel'):t('Вогонь ','Fire ')+coord(i);
        hint.textContent=same?t('Обери ціль','Pick a target'):
          coord(i)+t(' · Зміни ціль або підтвердь постріл',' · Change target or confirm shot');
      };
    });
    const status = b.winner != null
      ? b.winner === s.me ? t('Перемога!', 'You win!') : t('Флот втрачено', 'Fleet lost')
      : b.turn ? t('Твій хід', 'Your turn') : t('Хід суперника', 'Their turn');
    const note = b.turn && mine && b.winner == null ? t('Відкрий «Ціль»', 'Open Target')
      : result || (shoot ? t('Торкнися клітинки', 'Tap a cell to fire') : t('Флоти готові', 'Fleets ready'));
    hint.textContent = aiming&&shoot?t('Обери ціль. Повторний дотик знімає приціл.','Pick a target. Tap again to deselect.'):status + ' · ' + note;
    if(sea) {
      area.classList.add('fleet-depth');
      cancelAnimationFrame(burst);
      const animate=opening && b.last && fired!==mine;
      const start=performance.now();
      const duration=cells[last]==='x'?1220:720;
      let previous=-Infinity;
      function render(now){
        if(!area.isConnected && previous!==-Infinity)return;
        const phase=animate&&area.isConnected&&!document.hidden&&!reduced.matches&&area.clientWidth
          ? Math.min(1,Math.max(0,(now-start)/duration)) : 1;
        // This is a software rasterizer. Limit the burst to 30 frames/s,
        // restore native detail when settled, and never idle on a timer.
        if(phase<1 && now-previous<32){
          burst=requestAnimationFrame(render);
          return;
        }
        previous=now;
        try {
          sea.camera({density:phase<1?1.25:2});
          const visible=renderFleetSea(sea,cells,mine,last,phase);
          if(phase<1 && visible){
            burst=requestAnimationFrame(render);
            return;
          }
        } catch { area.classList.remove('fleet-depth'); sea=null; }
        if(returnToFleet)show(true);
      }
      render(start);
    }
  }
  precise.onclick=()=>{
    if(locked!==null){
      const cell=locked;
      locked=null;
      return move({cell});
    }
    aiming=!aiming;
    show(false);
  };
  target.onclick = () => show(false);
  own.onclick = () => show(true);
  // A miss passes the turn, so immediately showing the next board hid the
  // splash on both devices. Only the shooter watches this brief transition.
  // The incoming player can fire immediately. Manual tab changes cancel it.
  const showMiss=!!(sea && fired && !b.turn && b.winner==null && targetCells[last]==='o'
    && !reduced.matches && !document.hidden);
  const mine=b.winner != null ? b.winner !== s.me : !b.turn;
  show(mine&&!showMiss,true,showMiss);
};
