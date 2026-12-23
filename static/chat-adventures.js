// The peer's choice stays on the server until both players have committed.
(() => {
  'use strict';
  function add(parent, tag, cls, text='') {
    const el = document.createElement(tag);
    el.className = cls;
    el.textContent = text;
    if (tag === 'button') el.type = 'button';
    parent.append(el);
    return el;
  }
  // The chat replaces the board on every revision, including a sealed peer pick.
  // Keep only transient presentation state for the lifetime of the message node.
  const displays = new WeakMap();
  function choices(parent, s, move, labels, hints, kind) {
    const options = add(parent, 'div', 'adv-options '+kind);
    labels.forEach((label, pick) => {
      const button = add(options, 'button', '', label);
      button.dataset.slot = String(pick);
      if (hints.length) add(button, 'span', '', hints[pick]);
      if (s.board.pick === pick) button.className = 'adv-chosen';
      button.disabled = s.status !== 'active' || s.board.pick !== null;
      button.onclick = () => move({pick});
    });
    window.OrysaBoards.tapButtons?.(options);
    return options;
  }
  function icon(parent, name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox','0 0 24 24');
    svg.setAttribute('aria-hidden','true');
    const path = document.createElementNS(ns, 'path');
    path.setAttribute('d', {
      glass:'M16 16l5 5 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0 M7 10q.5-2.5 3-3',
      umbrella:'M3 11a9 8 0 1 1 18 0Q18 8 15 11Q12 8 9 11Q6 8 3 11 M12 1v2 M12 10v8a2.5 2.5 0 0 1-5 0',
      heart:'M12 21 4 13C-4 5 7-1 12 6 17-1 28 5 20 13Z',
      straight:'M5 18l5-6-5-6 M13 18l5-6-5-6',
      bend:'M5 19v-9a7 7 0 0 1 14 0v5 M15 12l4 4 4-4',
      tunnel:'M3 19v-7a9 9 0 0 1 18 0v7 M7 19v-7a5 5 0 0 1 10 0v7 M12 16v3'
    }[name]);
    svg.append(path);
    parent.prepend(svg);
  }

  function stage(parent, name, camera) {
    if (!window.Orysa3D) return;
    const canvas = add(parent, 'canvas', 'adv-scene '+name);
    canvas.setAttribute('aria-hidden','true');
    const world = window.Orysa3D.scene(canvas, camera);
    if (!world) { canvas.remove(); return; }
    return world;
  }

  // Local axes for both coupés. The car's nose points along +X.
  function coupe(w, x, z, yaw, paint, trim, power, drift, distance) {
    const a = yaw*Math.PI/180, c = Math.cos(a), s = Math.sin(a);
    const base = (u,y,v) => [x+u*c+v*s,y-.36,z+v*c-u*s];
    // Transfer load rearward under power. The axles stay on the road.
    const pitch=.035*power-.021*drift;
    const sprung=(u,y,v)=>base(u,y+pitch*u,v);
    const box = (u,y,v,l,h,d,color,opt={}) =>
      w.box(...sprung(u,y,v),l,h,d,color,{ry:yaw,...opt,rz:(opt.rz||0)+pitch*180/Math.PI});
    const black='#0b1322', glass='#19334e', alloy='#c6ddea';
    const curve = (u,y,v,l,h,d,color,opt={}) =>
      w.ellipsoid(...sprung(u,y,v),l,h,d,color,{ry:yaw,metal:.43,rough:.24,...opt,rz:(opt.rz||0)+pitch*180/Math.PI});
    const coat={metal:.42,rough:.21,round:.044};
    w.box(...base(0,.018,0),3.28,.027,1.48,'#111625',{ry:yaw});
    box(0,.23,0,3.46,.15,1.52,black);
    box(0,.44,0,3.49,.37,1.51,paint,coat);
    curve(.11,.49,0,1.68,.21,.79,paint);
    box(1.08,.62,0,1.29,.16,1.44,paint,{...coat,rz:-7});
    box(1.30,.681,0,.65,.025,.16,trim,{rz:-7});
    box(-1.27,.65,0,.88,.21,1.47,paint,coat);
    curve(-.16,.62,0,1.23,.43,.69,glass,{metal:.65});
    box(-.21,.76,0,1.30,.42,1.26,glass,coat);
    box(.54,.805,0,.82,.105,1.25,glass,{rz:-31,metal:.52});
    box(-1,.82,0,.66,.10,1.25,glass,{rz:31,metal:.52});
    const roadster=trim==='#d2fffb';
    curve(-.27,.999,0,.66,.083,.62,roadster?glass:paint);
    box(-.25,1.023,0,1.06,.078,1.11,roadster?glass:paint,{...coat,round:.015});
    if(!roadster)box(-.25,1.082,0,.92,.022,.13,trim);
    box(1.75,.33,0,.09,.16,.85,black);
    box(-1.52,.915,0,.29,.075,1.63,black,{rz:9});
    for(const side of [-1,1]){
      box(-1.53,.80,side*.50,.1,.24,.07,black);
      box(-.46,.80,side*.64,.06,.38,.04,paint,{rz:8});
      box(.342,.74,side*.79,.23,.10,.18,paint);
      for(const axle of [-1.07,1.09])curve(axle,.49,side*.61,.633,.197,.206,paint);
      curve(1.562,.601,side*.51,.17,.052,.14,'#f1ffff',{rz:-12});
      box(1.702,.535,side*.50,.137,.11,.36,'#efffff',{rz:-15});
      box(-.07,.58,side*.764,.29,.038,.031,alloy);
      if(roadster)box(-.26,1.041,side*.526,1.02,.037,.051,paint);
      box(1.264,.684,side*.35,.28,.03,.115,black,{rz:-7});
      box(-1.739,.55,side*.50,.06,.11,.39,drift>.3?'#ffab83':'#ff3636');
      box(-.04,.30,side*.76,1.45,.073,.035,trim);
      for (const axle of [-1.07,1.09]){
        const wheel = (v,r,h,color,metal) =>
          w.cylinder(...base(axle,.326,v*side),r,h,color,{rx:90,ry:yaw,metal});
        wheel(.71,.325,.245,'#080b14',.1);
        wheel(.837,.218,.023,alloy,.76);
        wheel(.856,.145,.023,black,.45);
        // Spin derives from distance along the lane, independent of frame rate.
        const spin=-distance/.325*180/Math.PI;
        for(const spoke of [0,90]){
          w.box(...base(axle,.326,.872*side),.356,.034,.014,alloy,{ry:yaw,rz:spin+spoke,metal:.7});
        }
        wheel(.886,.067,.018,trim,.56);
      }
      if(power>.1){
        box(-1.76-power*.52,.302,side*.48,power*1.05,.095,.13,'#64ceff');
        box(-1.76-power*.29,.311,side*.48,power*.62,.11,.084,'#fffbcc');
      }
      if(drift>.05){
        // Rubber marks trail the actual rear wheel, not the car centre.
        const [px,,pz]=base(-1.07,0,side*.71);
        w.box(px-1.08*drift,-.351,pz,2.16*drift,.013,.115,'#101323');
      }
    }
  }

  function speedway(w, section, travel, finish) {
    const accent = ['#79e9ff','#ff7f49','#ac91ff'][section];
    w.box(0,-.46,0,16,.20,8,section===2?'#1a1f34':'#31364b');
    const offset=travel%1;
    for(let i=-7;i<=7;i++)w.box((i-offset)*1.18,-.345,0,.71,.025,.052,'#bfd0de');
    for(const side of [-1,1]){
      w.box(0,-.338,side*2.48,16,.035,.062,'#d2e6f7');
      w.box(0,-.23,side*2.97,16,.26,.51,section===1?'#ba323d':'#3d516a');
      w.box(0,-.074,side*2.99,16,.044,.13,accent);
      for(let i=-6;i<=6;i++){
        const u=(i-offset)*1.18;
        w.box(u,-.093,side*2.72,.58,.055,.26,section===1?'#ffeed5':accent);
        if(side>0)continue;
        if(section===2){
          w.box(u,.25,-3.28,.94,1.35,.26,'#464266');
          w.box(u,.24,-3.11,.10,.92,.08,'#b9f5ff');
        }else if(section===1){
          for(const flip of [-1,1])
            w.box(u,.29+flip*.116,-2.92,.44,.114,.085,'#ffbe4d',{rz:-flip*34});
        }else{
          const h=.49+.32*((i+6+Math.floor(travel))%3);
          w.box(u,h/2-.35,-3.63,1.1,h,.55,'#346682');
          w.box(u,h-.5,-3.32,.76,.09,.04,'#94e6ff');
        }
      }
    }
    if(finish!==null){
      const line=finish+(3-travel)*1.18;
      for(let i=0;i<16;i++)for(let col=0;col<2;col++)
        w.box(line+.30*col,-.325,(i-7.5)*.30,.30,.03,.3,(i+col)%2?'#0d0f1b':'#fffded');
    }
  }

  function raceView(card, b, me, advance) {
    const w=stage(card,'adv-track',{width:11.3,elevation:49,yaw:0});
    if(!w)return;
    const canvas=card.querySelector('.adv-track');
    const end=b.track.length;
    const lead=b.scores[me]-b.scores[1-me];
    const gain=(b.last?.gain[me]||0)-(b.last?.gain[1-me]||0);
    // The moving camera keeps both competitors in frame. Only server-confirmed
    // scores and *revealed* manoeuvres affect the motion.
    function paint(f,steer=0,throttle=0){
      w.clear();
      const paused=f===1&&!steer&&!throttle;
      const eased=f*f*(3-2*f), flash=f===1?0:Math.sin(Math.PI*f);
      const sector=b.track[f<1?b.lap-1:Math.min(b.lap,end-1)];
      // Rest square to the line so perspective can't turn a tie into a lead.
      w.camera({density:paused?2:1,shadows:paused,yaw:(sector===1?7:3)*flash});
      speedway(w,sector,eased*3,b.lap===end?3.17:null);
      for(const i of [0,1]){
        const lane=i?1:-1, player=i?1-me:me;
        const position=(lap,diff)=>lap===end ?
          (lane*diff>0 ? 1.02-2.4*Math.tanh(lane*diff/4) : 2.28) :
          -1.56+lap*.56-lane*1.69*Math.tanh(diff/4);
        const x=position(b.lap-1,lead-gain)*(1-eased)+position(b.lap,lead)*eased;
        const action=b.last?.picks[player];
        const local=i?0:1-flash;
        const drift=(action===1?flash:0)+local*Math.max(0,-steer);
        const pass=(action===2?flash:0)+local*Math.max(0,steer);
        const boost=(action===0?flash:0)+local*throttle;
        // A drift swings the tail out, a pass cuts inside and straightens.
        const counter=Math.cos(Math.PI*f);
        const yaw=lane*((action===1?15:action===2?6:0)*flash*counter*2+
          local*(steer<0?-14*steer:4*steer));
        const z=lane*(1.30+.075*drift-.235*pass);
        const surge=.56*boost+pass*(.38-.29*counter)-.15*drift;
        const distance=(b.lap-1+eased)*3*1.18+x+surge;
        coupe(w,x+surge,z,yaw,i?'#e82d51':'#10b9ad',i?'#fff0b8':'#d2fffb',boost,drift,distance);
      }
      w.draw();
    }
    const rect=canvas.getBoundingClientRect();
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)return paint(1);
    const started=performance.now(),animate=advance&&rect.width&&rect.bottom>0&&rect.top<innerHeight;
    let last=started-50,raf=0,settled=false;
    // The local car settles toward the finger with damped steering. This
    // preview never moves the score marker or reveals a sealed rival pick.
    const wheel={value:0,v:0,target:0},gas={value:0,v:0,target:0};
    function settle(axis,dt){
      const offset=axis.value-axis.target,c=axis.v+30*offset,decay=Math.exp(-30*dt);
      axis.value=axis.target+(offset+c*dt)*decay;
      axis.v=(axis.v-c*dt*30)*decay;
      if(Math.abs(axis.value-axis.target)<.01&&Math.abs(axis.v)<.25){
        axis.value=axis.target;axis.v=0;
      }
    }
    function frame(now){
      raf=0;
      if(!canvas.isConnected)return;
      const f=animate?Math.min(1,Math.max(0,(now-started)/750)):1;
      if(document.hidden||!canvas.getClientRects().length)return paint(1);
      if(now-last>30||(f===1&&!settled)){
        const dt=Math.min(.05,Math.max(0,(now-last)/1000));
        settle(wheel,dt);settle(gas,dt);
        paint(f,wheel.value,gas.value);last=now;settled=f===1;
      }
      if(f<1||wheel.value!==wheel.target||gas.value!==gas.target)raf=requestAnimationFrame(frame);
    }
    frame(started);
    return (steer,power)=>{
      wheel.target=steer;
      gas.target=power;
      if(!raf)raf=requestAnimationFrame(frame);
    };
  }

  window.OrysaBoards.race = (root, s, move, t) => {
    const b = s.board, me = s.me, other = 1-me, done = s.status === 'complete';
    const card = add(root, 'div', 'ob-adventure adv-race');
    const moves = [t('Газ','Gas'), t('Дрифт','Drift'), t('Обгін','Pass')];
    const roads = [t('Пряма','Straight'), t('Віраж','Hairpin'), t('Тунель','Tunnel')];
    const lead = b.scores[me] - b.scores[other];
    const result = !lead ? t('Нічия!','Dead heat!') :
      lead > 0 ? t('Твоя перемога!','You win!') : t('Суперник попереду','Rival wins');
    const road = b.track[b.lap];
    const row = root.closest('.ob-row,.arena-room') || root;
    const previous=displays.get(row);
    const advance = b.last && previous?.id===s.id && previous?.lap===b.lap-1;
    displays.set(row, {id:s.id,lap:b.lap});
    const head = add(card, 'div', 'adv-head', done ? result : roads[road]+' · '+moves[road]+' +1');
    add(head, 'span', '', Math.min(b.lap+1, b.track.length)+' / '+b.track.length);
    const route = add(card, 'div', 'adv-route');
    b.track.forEach((section, i) => {
      const part = add(route, 'span', i < b.lap ? 'adv-past' : i === b.lap ? 'adv-now' : '');
      const description = (i+1)+' · '+roads[section]+' · '+moves[section]+' +1';
      part.setAttribute('role','img');
      part.setAttribute('aria-label',description);
      if (i === b.lap) part.setAttribute('aria-current','step');
      part.title = description;
      icon(part, ['straight','bend','tunnel'][section]);
    });
    const drive=raceView(card,b,me,advance);
    const scores = add(card, 'div', 'adv-road');
    scores.setAttribute('aria-live','polite');
    const limit = b.track.length*5;
    for (const player of [me, other]) {
      const lane = add(scores, 'div', 'adv-lane');
      const label = add(lane, 'div', 'adv-driver', player === me ? t('Ти','You') :
        s.solo ? t('Бот','Bot') : t('Друг','Rival'));
      if (b.last) add(label,'small','',moves[b.last.picks[player]]+' +'+b.last.gain[player]);
      const car = add(add(lane,'div','adv-asphalt'), 'div', 'adv-car');
      add(car,'span','adv-lights');
      car.style.left = 100*b.scores[player]/limit+'%';
      if (advance) {
        const previous = b.scores[player] - b.last.gain[player];
        car.style.setProperty('--from', 100*previous/(b.track.length*5)+'%');
        car.classList.add('adv-boost');
      }
      const points=add(lane, 'strong', '', String(b.scores[player]));
      if(advance)points.classList.add('adv-earned');
      if(lead && player===(lead>0?me:other) && card.querySelector('.adv-track')){
        const gap=add(points,'small','', ' ↑'+Math.abs(lead));
        gap.style.fontSize='11px';
        gap.setAttribute('aria-label',t('Відрив ','Lead ')+Math.abs(lead));
      }
    }
    const summary=b.last?moves[b.last.picks[me]]+' · '+t('сектор +2','sector +2')+
      (b.last.gain[me]>=4?t(' · маневр +2',' · counter +2'):'')+
      (b.last.picks[me]===b.track[b.lap-1]?t(' · траса +1',' · track +1'):'')+' = '+b.last.gain[me]:'';
    if (done) {
      if(summary)add(card,'div','adv-note',summary);
      return;
    }
    const options = choices(card, s, move, moves, [t('б’є обгін','beats pass'), t('б’є газ','beats gas'),
      t('б’є дрифт','beats drift')], 'adv-trio');
    options.children[road].classList.add('adv-bonus');
    const circuit=card.querySelector('.adv-track')||scores;
    const next = b.track[b.lap+1];
    if (next !== undefined) {
      add(card,'div','adv-next',t('Далі · ','Next · ')+roads[next]+' · '+moves[next]+' +1');
    }
    const guide=b.pick !== null ? t('Хід приховано до вибору друга.', 'Your move stays hidden until your friend picks.') :
      summary||t('Торкнися маневру. +2 за сектор, +2 за вдалий маневр.', 'Tap a move. +2 per sector, +2 for beating their move.');
    const note=add(card,'div','adv-note',guide);
    note.setAttribute('role','status');
    if(b.pick===null){
      circuit.classList.add('adv-drive');
      const direction=[t('праворуч','right'),t('вниз','down'),t('вгору','up')];
      direction.forEach((text,i)=>add(options.children[i],'small','adv-stroke',text));
      window.OrysaBoards.touchTrack(card,'.adv-drive',()=>{
        let target;
        const scale=Math.max(44,circuit.clientWidth*.21);
        function clear(){
          target?.classList.remove('adv-pick');
          note.textContent=guide;
          drive?.(0,0);
        }
        return {clear,preview({dx,dy}){
          const pick=Math.abs(dy)>Math.abs(dx)?(dy<0?2:1):dx>0?0:-1;
          const distance=Math.hypot(dx,dy);
          const chosen=distance>21&&pick>=0?options.children[pick]:null;
          if(target!==chosen){
            target?.classList.remove('adv-pick');
            target=chosen;
            target?.classList.add('adv-pick');
            const base=pick===road?3:2;
            note.textContent=target ? moves[pick]+' · +'+base+t(' або +',' or +')+
              (base+2)+t(' проти «',' against “')+moves[(pick+2)%3]+t('».','”.') : guide;
          }
          const strength=target?Math.min(1,distance/scale):0;
          drive?.(pick===1?-strength:pick===2?strength:0,pick===0?strength:0);
          return target;
        }};
      });
    }
  };

  const brass='#efb557', silver='#b0cadb', steel={metal:.68,rough:.22};
  function dossier(w,x,person,side,raised) {
    const ink='#433351', tag=side?'#ffd342':'#339cff';
    const y=raised ? .25 : -.14;
    const jacket=['#923957','#356490','#326665','#704977','#A55239','#354268'][person];
    w.box(x,y-.13,0,2.39,.17,3.24,'#ba6f3e',{ry:-4,round:.012});
    w.box(x,y,0,2.19,.10,2.93,'#ffedc3',{round:.01});
    w.box(x,y+.061,-.30,1.77,.04,1.77,'#9dabb4');
    w.cylinder(x,y+.15,-.53,.37,.14,ink);
    w.box(x,y+.15,.22,1.29,.18,.62,jacket,{round:.055});
    w.box(x,y+.12,.24,.16,.17,.49,'#faf4ef');
    for(let i=0;i<2;i++)w.box(x-.23,y+.07,.84+i*.21,1.35-.31*i,.046,.078,ink);
    w.box(x+.83,y+.10,1.09,.36,.09,.55,tag);
    w.sphere(x-.83,y+.18,-1.23,.15,raised?'#8efadc':'#b02840');
    if(raised){
      w.cylinder(x,y+.45,-.44,.63,.14,brass,steel);
      w.cylinder(x,y+.55,-.44,.53,.075,'#5eabbc',steel);
      w.cylinder(x,y+.61,-.44,.37,.055,ink);
      w.box(x+.65,y+.45,.27,1.10,.17,.21,ink,{ry:-50,round:.065});
    }
  }
  function city(w,x,site,side,floor,lit){
    const height=1.34+floor*.25;
    const tone=['#8e5874','#50658f','#475577','#5e4978','#456973','#72657d'][site];
    w.box(x,-1.62+height/2,0,1.97,height,1.76,tone,{round:.07});
    w.box(x,height-1.60,0,2.06,.11,1.85,'#a6afc2');
    w.box(x+(side ? .44 : -.44),height-1.40,-.22,.65,.32,.72,'#58657b');
    for(let i=1;i<=floor;i++)for(const wing of [0,1]){
      const here=wing===side && floor===i;
      w.box(x+wing*.87-.43,-.94+i*.25,.90,.69,.14,.085,
        here ? (lit?'#8cfff3':'#ffe28a') : '#202e4c');
    }
    w.box(x,-1.26,.91,.57,.68,.09,'#16233b');
    w.box(x,-.87,1.17,.90,.10,.61,lit?'#8cfff3':brass);
  }
  function locker(w,x,digits,lit){
    const gold=lit?'#ffcf64':'#a58a67';
    w.box(x,0,0,2.46,2.63,2.03,'#465472',{round:.18,metal:.46});
    w.box(x,0,1.02,2.16,2.33,.14,'#131424',{round:.013});
    w.box(x,0,1.10,2.03,2.15,.12,'#39425c',{round:.01});
    for(const h of [-.73,.73])w.cylinder(x-.98,h,1.16,.108,.47,gold,steel);
    w.cylinder(x,.02,1.22,.69,.13,gold,{...steel,rx:90});
    w.cylinder(x,.02,1.32,.57,.12,'#101d33',{rx:90});
    for(let j=0;j<3;j++){
      const a=digits[j]*36*Math.PI/180;
      w.box(x+.31*Math.sin(a),.02+.31*Math.cos(a),1.415,.087,.36,.09,silver,{rz:-digits[j]*36});
      w.box(x+(j-1)*.30,.88,1.17,.18,.09,.05,lit?'#83ffe3':'#b16958');
    }
    w.cylinder(x,.02,1.49,.18,.21,gold,{...steel,rx:90});
  }

  function recovered(w,item){
    w.box(0,-.74,0,6.66,.68,3.71,'#201526',{round:.20});
    w.box(0,-.38,0,6.52,.10,3.59,brass,steel);
    w.box(0,-.26,0,6.31,.16,3.39,'#682040',{round:.06});
    if(item===0){
      w.cylinder(-1.52,.08,0,1.01,.34,brass,steel);
      w.cylinder(-1.52,.26,0,.58,.07,'#591532');
      w.box(.92,.08,0,3.81,.31,.37,brass,steel);
      for(const i of [1.68,2.42])w.box(i,.08,.45,.39,.34,.69,brass,steel);
    }else if(item===1){
      for(const side of [-1,1]){
        w.box(side*1.02,.13,0,2.86,.50,1.51,silver,{...steel,round:.25,ry:side*14});
        w.box(side*1.17,.39,.09,1.39,.20,.64,'#251936',{ry:side*12,round:.08});
      }
      w.box(0,.48,.52,.57,.44,1.02,silver,{...steel,round:.18});
    }else{
      w.cylinder(0,0,0,1.43,.26,brass,steel);
      w.box(0,.39,0,1.97,.82,1.97,'#e12a5c',{ry:45,metal:.32,round:.24});
      w.box(0,.85,0,1.22,.33,1.22,'#ff6286',{round:.14});
    }
  }

  // The four stations follow the exact public order on the player’s sheet.
  // Inspecting one is local. Only the four regular answer buttons send a pick.
  function evidence(card,b,t,label,report) {
    const step=b.trail.length;
    const w=stage(card,'adv-desk',{width:11.68,elevation:[63,20,23,53][step],yaw:[2,-9,10,11][step]});
    if(!w)return;
    const strip=add(card,'div','adv-evidence');
    const canvas=card.querySelector('.adv-desk');
    strip.append(canvas);
    const badges=[];
    let selected=null,hover=null;
    function paint(focus=null){
      w.clear();
      if(step===3)recovered(w,b.case);
      else{
        const y=step===0 ? -.48 : -1.71;
        w.box(0,y,0,13,.12,10,['#734641','#17233e','#242338'][step]);
        for(let i=0;i<4;i++){
          const row=b.rows[i], x=(i-1.5)*2.88;
          const active=i===(focus??hover??selected)||b.pick===i||b.answer===i;
          const matched=card.querySelector('.adv-match[data-slot="'+i+'"]');
          badges[i].classList.toggle('adv-lit',!!matched||active);
          badges[i].setAttribute('aria-pressed',String(selected===i));
          w.box(x,y+.085,0,2.66,.08,3.56,active?'#68e7dd':matched?'#ffb963':'#2f2a3a');
          if(step===0)dossier(w,x,row[0],row[1],active);
          if(step===1)city(w,x,...row,active||matched);
          if(step===2)locker(w,x,row,active||matched);
          if(active||matched){
            // Framing follows the object in scene space, including on resize.
            const ink=active?'#87ffed':'#ffc764';
            for(const side of [-1,1]){
              w.box(x+side*1.09,y+.17,1.69,.49,.085,.105,ink);
              w.box(x+side*1.28,y+.17,1.46,.11,.085,.49,ink);
            }
          }
        }
      }
      w.draw();
    }
    if(step===3){paint();return;}
    b.rows.forEach((row,i)=>{
      const name=label(row,step);
      const badge=add(strip,'button','adv-object');
      add(badge,'span','',name);
      badge.setAttribute('aria-label',t('Роздивитися · ','Inspect · ')+name);
      badge.onclick=()=>{selected=selected===i?null:i;paint();report(selected);};
      badges.push(badge);
    });
    function preview(i){
      if(i!==hover){hover=i;paint();}
    }
    window.OrysaBoards.touchTrack(strip,'.adv-object',()=>({
      preview({over,drag}){
        if(drag)preview(over?badges.indexOf(over):null);
        return over;
      },
      clear(){preview(null);}
    }));
    return focus=>{
      // Toggling comparison clears the local inspection. A cancelled swipe
      // (explicit null focus) restores the item selected by the previous tap.
      if(focus===undefined)selected=null;
      paint(focus);
    };
  }

  window.OrysaBoards.detective = (root, s, move, t) => {
    const b = s.board, step = b.trail.length;
    const card = add(root, 'div', 'ob-adventure adv-case');
    const items = [t('Ключ від маяка','Lighthouse key'), t('Срібна маска','Silver mask'),
      t('Рубін Місо','Miso’s ruby')];
    const names = t(['Лада','Тарас','Юра','Іра','Софія','Макс'], ['Lada','Taras','Yuri','Ira','Sofia','Max']);
    const sites = t(['Театр','Галерея','Банк','Арена','Музей','Вокзал'],
      ['Theatre','Gallery','Bank','Arena','Museum','Station']);
    const label = (row, stage) => stage === 0 ? names[row[0]] : stage === 1 ? sites[row[0]] : row.join('');
    const head = add(card, 'div', 'adv-head', items[b.case]);
    const lives = add(head, 'span', 'adv-lives');
    lives.setAttribute('role','img');
    lives.setAttribute('aria-label',t('Спроби · ','Lives · ')+b.lives);
    for (let i=0; i<3; i++) icon(add(lives,'span',i < b.lives ? 'adv-full' : ''),'heart');
    if (step) add(card, 'div', 'adv-trail', b.trail.map(label).join('  →  '));
    let report=()=>{};
    const inspect=evidence(card,b,t,label,i=>report(i));
    if (!b.lives || step === 3) {
      inspect?.();
      add(card, 'div', 'adv-clue', step === 3 ? t('Справу розкрито! Пакунок у вас.', 'Case solved! Package recovered.') :
        t('Слід втрачено. Відповідь — ', 'Trail lost. The answer was ')+label(b.rows[b.answer],step)+'.');
      return;
    }
    const question = [t('Хто ніс пакунок?', 'Who carried the parcel?'), t('Де його сховали?', 'Where was it hidden?'),
      t('Який код комірки?', 'What is the locker code?')][step];
    add(card, 'div', 'adv-question', (step+1)+'/3 · '+question);
    const [kind, flag] = b.clue;
    const clues = [
      [[t('Синя парасоля','Blue umbrella'), t('Жовта парасоля','Yellow umbrella')],
       [t('Парний номер','Even badge number'), t('Непарний номер','Odd badge number')]],
      [[t('Ліве крило','Left wing'), t('Праве крило','Right wing')],
       [t('Не вище 4-го поверху','Floor 4 or lower'), t('Вище 4-го поверху','Above floor 4')]],
      [[t('Перша цифра менша за останню','First digit smaller than last'),
        t('Перша цифра більша за останню','First digit larger than last')],
       [t('Середня цифра парна','Middle digit is even'), t('Середня цифра непарна','Middle digit is odd')]]
    ];
    const clue = add(card, 'button', 'adv-clue', clues[step][kind][flag] + (b.extra?' · '+clues[step][b.extra[0]][b.extra[1]]:''));
    icon(clue,'glass');
    const toggle = add(clue,'span','');
    if (b.last) add(card, 'div', 'adv-note', b.last.picks[0] === b.last.picks[1] ?
      t('Хибний слід. Спробуйте ще раз.', 'False lead. Try again.') :
      t('Ваші версії різні. Узгодьте відповідь.', 'Different picks. Agree on an answer.'));
    const hints = step === 2 ? [] : b.rows.map(([,side,number]) => step === 0 ?
      (side ? t('Жовта','Yellow') : t('Синя','Blue'))+' · №'+number :
      (side ? t('Праве','Right') : t('Ліве','Left'))+' · '+t(number+' пов.','Fl. '+number));
    const options = choices(card, s, move, b.rows.map(row => label(row,step)), hints, 'adv-pairs');
    if (step === 0) b.rows.forEach(([,side], i) => {
      const hint = options.children[i].querySelector('span');
      hint.className = side ? 'adv-gold' : 'adv-blue';
      icon(hint,'umbrella');
    });
    if (step === 2) options.classList.add('adv-codes');
    const tip = add(card, 'div', 'adv-note');
    tip.setAttribute('role','status');
    const row = root.closest('.ob-row,.arena-room') || root;
    const previous = displays.get(row);
    const traits=b.rows.map(([a,middle,c]) =>
      [[middle,c%2],[middle,Number(c>4)],[Number(a>c),middle%2]][step]);
    const gesture=inspect?t('Торкнися предмета для перевірки.', 'Tap the scene to inspect.'):
      t('Торкнися підказки.', 'Tap the clue.');
    // Mirror only this player's visible clue. Both possible answers stay in play.
    function compare(on) {
      displays.set(row,{id:s.id,step,on});
      clue.setAttribute('aria-pressed', String(on));
      toggle.textContent = on ? t('Сховати','Hide') : t('Зіставити','Compare');
      traits.forEach((bits, i) => {
        const option = options.children[i];
        option.classList.remove('adv-inspected');
        const match = on && bits[kind] === flag;
        option.classList.toggle('adv-match',match);
        if (match) option.setAttribute('aria-label',label(b.rows[i],step)+' '+(hints[i] || '')+t(' · збігається',' · matches'));
        else option.removeAttribute('aria-label');
      });
      inspect?.();
      tip.textContent = s.board.pick !== null ? t('Чекаємо на вибір друга.', 'Waiting for your friend.') :
        s.solo ? (on ? t('Виділено збіги за першою підказкою. Перевір другу.', 'First clue matches highlighted. Check the second.') :
          gesture+' '+t('Знайди збіг за обома підказками.', 'Match both clues.')) :
        on ? t('Два збіги. Звірте їх із доказом друга.', 'Two matches. Which fits your friend’s clue too?') :
        gesture+' '+t('Обміняйтеся доказами й оберіть однакову відповідь.', 'Share clues and choose the same answer.');
    }
    compare(previous?.id===s.id && previous?.step === step && previous.on);
    clue.onclick = () => compare(clue.getAttribute('aria-pressed') !== 'true');
    if(s.board.pick===null){
      function explain(index){
        // Only evaluate the clues actually shown on this sheet.
        const visible=b.extra?[b.clue,b.extra]:[b.clue];
        const matches=visible.filter(([k,v])=>traits[index][k]===v).length;
        const feedback=b.extra ? t('Збіги ','Matches ')+matches+'/2'+(matches===2?' ✓':'') :
          matches ? t('Твоя підказка ✓','Your clue ✓') : t('Твоя підказка ✕','Your clue ✕');
        return label(b.rows[index],step)+' · '+feedback;
      }
      report=index=>{
        Array.from(options.children).forEach((button,i)=>button.classList.toggle('adv-inspected',i===index));
        if(index===null)compare(clue.getAttribute('aria-pressed')==='true');
        else tip.textContent=explain(index)+t(' · Обери відповідь унизу.',' · Choose below.');
      };
      clue.classList.add('adv-lens');
      clue.title=gesture;
      window.OrysaBoards.touchTrack(card,'.adv-clue,.adv-pairs button',source=>{
        if(source!==clue)return;
        const origin=card.getBoundingClientRect();
        const lens=add(card,'span','adv-glass');
        icon(lens,'glass');
        lens.hidden=true;
        const original=tip.textContent;
        let target=null;
        function focus(next){
          if(next===target)return;
          target?.classList.remove('adv-pick');
          target=next;
          target?.classList.add('adv-pick');
          const index=target?Number(target.dataset.slot):null;
          inspect?.(index);
          if(!target){tip.textContent=original;return;}
          tip.textContent=explain(index)+t(' · Відпусти для вибору.', ' · Release to choose.');
        }
        return {
          preview({x,y,drag,over}){
            if(!drag)return over===clue?clue:null;
            lens.hidden=false;
            lens.style.transform='translate('+(x-origin.left-18)+'px,'+(y-origin.top-46)+'px)';
            focus(over!==clue&&options.contains(over)?over:null);
            return target;
          },
          clear(){
            focus(null);
            lens.remove();
          }
        };
      });
    }
  };
})();
