// Orthographic 6 × 6 sea, seen from 60°. Only group hull cells the server
// has actually disclosed on this side of the board. A hit on a hidden ship
// stays a single buoy, never a guess at the ship's size or direction.
function renderFleetSea(sea, cells, mine, impact, phase) {
  sea.clear();
  const box=(...args)=>sea.box(...args);
  const brass='#e0ba74', steel='#5c859f', navy='#10293e', foam='#a2efee';
  const water=['#08618a','#125982','#0a527b','#0a5076','#114969','#104263'];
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
        box(x-.23,.010,z-.31,.20,.012,.027,'#378ca6',{ry:8});
        box(x-.10,.010,z-.25,.097,.012,.025,'#3c97b0',{ry:8});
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
    function part(along,y,side,w,h,d,color,opts){
      const a=along+(n-1)*.5;
      box(x+(vertical?side:a),y,z+(vertical?a:side),vertical?d:w,h,vertical?w:d,color,opts);
    }
    const hull=sunk?'#643845':'#345878', deck=sunk?'#ac5960':'#adc9d1';
    part(.07,.041,.07,length,.075,width+.10,'#0d435f',{round:.07});
    part(0,.107,0,length,.18,width,hull,{round:.075,metal:.5});
    part(0,.198,0,length-.061,.067,width-.055,deck,{round:.03});
    part(-length*.12,.266,0,n===1?.28:.51,.144,width*.67,sunk?'#723746':steel,{round:.025});
    if(sunk)return;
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
    for(const sign of [-1,1])
      part(-length*.30,.025,sign*(width*.5+.064),length*.54,.024,.034,foam);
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
      for(const ry of [-45,45])box(x,.422,z+.105,.62,.075,.117,'#ffe2c2',{ry});
    }else if(cells[i]==='h'){
      sea.cylinder(x,.333,z,.246,.095,'#a23827');
      sea.sphere(x,.437,z,.181,'#ff9634');
      sea.sphere(x-.04,.56,z,.107,'#ffffa5');
    }
  }
  if(phase<1){
    const miss=cells[impact]==='o', cx=impact%6-2.5, cz=Math.floor(impact/6)-2.5;
    // Two crests travel through the water as spray arcs up and falls back.
    // Stagger the flight times so the tallest droplets land last.
    for(let i=0;i<14;i++){
      const angle=i*2*Math.PI/14;
      const dx=Math.cos(angle),dz=Math.sin(angle);
      const r=.14+phase*.71;
      if(Math.abs(cx+dx*r)<3&&Math.abs(cz+dz*r)<3)
        box(cx+dx*r,.02,cz+dz*r,r*.32,.022,(1-phase)*.065,foam,{ry:90-angle*180/Math.PI});
      const duration=.68+.08*(i%5), time=phase/duration;
      if(time>=1)continue;
      const radius=.08+phase*(.44+.13*(i%3));
      const h=(miss ? .03 : .35)+4.8*duration*duration*time*(1-time);
      sea.sphere(cx+dx*radius,h,cz+dz*radius,(.069+.013*(i%3))*(1-time),miss?'#d0faff':i%2?'#ffb536':'#ffe7ae');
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
  const result = b.last ? coord(last) + ' · ' + marks[(fired ? b.target : b.mine)[last]] : '';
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
  function show(mine,opening=false) {
    disarm();
    const shoot = !mine && b.turn && s.status === 'active';
    target.setAttribute('aria-pressed', String(!mine));
    own.setAttribute('aria-pressed', String(mine));
    grid.setAttribute('aria-label', (mine ? own : target).textContent);
    grid.replaceChildren();
    const cells=mine ? b.mine : b.target;
    if(sea) {
      area.classList.add('fleet-depth');
      cancelAnimationFrame(burst);
      const animate=opening && b.last && fired!==mine && !matchMedia('(prefers-reduced-motion:reduce)').matches;
      const start=performance.now();
      function render(now){
        if(!area.isConnected)return;
        const phase=animate&&!document.hidden&&area.clientWidth ? Math.min(1,Math.max(0,(now-start)/500)) : 1;
        try {
          const visible=renderFleetSea(sea,cells,mine,last,phase);
          if(phase<1 && visible)burst=requestAnimationFrame(render);
        } catch { area.classList.remove('fleet-depth'); sea=null; }
      }
      render(start);
    }
    [...cells].forEach((mark, i) => {
      const cell = add(grid, 'button', 'fleet-cell');
      cell.dataset.cell = i;
      cell.dataset.mark = mark;
      if (i === last && fired !== mine) cell.classList.add('fleet-last');
      cell.setAttribute('aria-label', coord(i) + ' · ' + (mark === '-' && mine ? marks['.'] : marks[mark]));
      cell.disabled = !shoot || mark !== '-';
      if (!cell.disabled) cell.onclick = () => move({cell:i});
    });
    const status = b.winner != null
      ? b.winner === s.me ? t('Перемога!', 'You win!') : t('Флот втрачено', 'Fleet lost')
      : b.turn ? t('Твій хід', 'Your turn') : t('Хід суперника', 'Their turn');
    const note = b.turn && mine && b.winner == null ? t('Відкрий «Ціль»', 'Open Target')
      : result || (shoot ? t('Наведи пальцем і відпусти', 'Slide to aim, release to fire') : t('Флоти готові', 'Fleets ready'));
    hint.textContent = status + ' · ' + note;
  }
  target.onclick = () => show(false);
  own.onclick = () => show(true);
  show(b.winner != null ? b.winner !== s.me : !b.turn,true);
};
