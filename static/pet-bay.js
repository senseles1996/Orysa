// Pearl Bay. The board stays in tile coordinates through rotation, a pause or a resize.
const N=6,TAU=2*Math.PI;
const per=(i)=>i%N,row=(i)=>Math.floor(i/N);
const colors=['#ff9070','#60eac5','#ffdc63','#bd9eff','#6accff'];
const dark=['#ae2852','#057e87','#df641e','#7435ac','#1a58bf'];
const mix=(a,b,t)=>a+(b-a)*t;
const around=(a,b)=>a!==b&&Math.abs(per(a)-per(b))<=1&&Math.abs(row(a)-row(b))<=1;
const cells=Array.from({length:N*N},(_,i)=>i);
const neighbors=cells.map(i=>cells.filter(j=>around(i,j)));
function oval(c,x,y,rx,ry,fill,angle=0){
  c.beginPath();c.ellipse(x,y,rx,ry,angle,0,TAU);c.fillStyle=fill;c.fill();
}
function line(c,color,width,...p){
  c.strokeStyle=color;c.lineWidth=width;c.beginPath();
  c.moveTo(p[0],p[1]);for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);c.stroke();
}
function grad(c,y,h,...colors){
  const g=c.createLinearGradient(0,y,0,y+h);
  colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;
}
function glow(c,x,y,size,color){
  const g=c.createRadialGradient(x,y,0,x,y,size);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  oval(c,x,y,size,size,g);
}
function box(c,x,y,w,h,r,fill){
  c.beginPath();c.roundRect(x,y,w,h,r);c.fillStyle=fill;c.fill();
}
function pearl(c,x,y,r){
  const g=c.createRadialGradient(x-r*.35,y-r*.48,0,x,y,r);
  ['#fff','#fffdd9','#ffe2cc','#d69ac6','#9065a4','#ffeab6'].forEach((v,i)=>g.addColorStop(i/5,v));
  oval(c,x,y,r,r,g);oval(c,x-r*.27,y-r*.38,r*.24,r*.2,'#fff');
}
// Draw the enamel pieces once per game. Different silhouettes are also legible without color.
function charm(id){
  const tile=document.createElement('canvas');tile.width=tile.height=144;
  const c=tile.getContext('2d');c.translate(72,70);c.lineJoin=c.lineCap='round';
  const shade=dark[id],fill=grad(c,-51,102,'#fff7ca',colors[id],shade),bright='#ffffcbc9';
  function shape(){
    c.beginPath();
    if(id===0){
      for(let i=0;i<10;i++){
        const a=i*Math.PI/5-Math.PI/2,b=a+Math.PI/10,r=i%2?30:68;
        c.quadraticCurveTo(Math.cos(a)*r,Math.sin(a)*r,Math.cos(b)*43,Math.sin(b)*43);
      }
    }else if(id===1){
      c.moveTo(-14,48);
      c.bezierCurveTo(-80,-7,-53,-49,-21,-40);c.quadraticCurveTo(0,-64,21,-40);
      c.bezierCurveTo(53,-49,80,-7,14,48);
    }else if(id===2){
      c.moveTo(-50,0);c.bezierCurveTo(-43,-39,25,-43,32,-13);
      c.lineTo(55,-31);c.lineTo(48,0);c.lineTo(55,31);c.lineTo(30,13);
      c.bezierCurveTo(12,50,-44,32,-50,0);
    }else if(id===3){
      c.moveTo(-45,12);c.bezierCurveTo(-54,-63,54,-63,45,12);
      for(let i=45;i>-45;i-=30)c.quadraticCurveTo(i-15,30,i-30,12);
    }else{
      c.moveTo(0,-53);c.bezierCurveTo(-10,-34,-48,-5,-40,20);
      c.bezierCurveTo(-30,61,30,61,40,20);c.bezierCurveTo(48,-5,10,-34,0,-53);
    }
    c.closePath();
  }
  if(id===3)for(let i=-1;i<=1;i++)line(c,'#c39bfa',10,i*23,9,i*22-6,34,i*24,48);
  c.save();c.translate(0,7);shape();c.strokeStyle='#07153484';c.lineWidth=9;c.stroke();c.fillStyle=shade;c.fill();c.restore();
  shape();c.fillStyle=fill;c.fill();c.lineWidth=4;c.strokeStyle=colors[id];c.stroke();
  if(id===0){
    oval(c,0,0,11,11,bright);
    for(let i=0;i<5;i++){oval(c,0,-29,4,8,bright);c.rotate(TAU/5);}
  }else if(id===1){
    for(let i=-2;i<=2;i++)line(c,bright,5,i*4,33,i*17,-32+4*i*i);
  }else if(id===2){
    oval(c,-22,-5,6,7,'#692952');oval(c,-24,-7,2,2,'white');
    line(c,'#ffec9f',5,5,-17,14,-3,5,17);
  }else if(id===3){
    for(const x of [-16,16])oval(c,x,0,5,7,'#382251');
    oval(c,-12,-25,13,6,bright,-.46);
  }else oval(c,-14,3,7,16,bright,.44);
  return tile;
}

export function create(world){
  const {t,sky,ctx:c,reduced}=world;
  const tiles=colors.map((_,i)=>charm(i));
  let w,h,side,pitch,bx,by,wide,time,field,depth=0,moves,remaining,total,points,life,streak;
  let dry,chain,closed,hold,hint,idle,fall,next,cursor,keyboard,rescue,effect,petJump;
  const zones=[t('Лагуна','Lagoon'),t('Кораловий риф','Coral reef'),t('Затонулий храм','Sunken temple')];
  const stage=()=>zones[depth%3]+' · '+(depth+1);
  const x=i=>bx+(per(i)+.5)*pitch,y=i=>by+(row(i)+.5)*pitch;
  function backdrop(){
    const c=sky;
    c.fillStyle=grad(c,0,h,'#072247',['#11a4b3','#586bbf','#087799'][depth%3],'#155083','#071539');
    c.fillRect(0,0,w,h);
    glow(c,w*.42,0,h*.67,'#7fffffb8');
    for(let i=0;i<13;i++){
      c.beginPath();c.moveTo(w*(i/10-.1),0);c.lineTo(w*(i/10-.06),0);
      c.lineTo(w*(i/7-.52),h);c.fillStyle='#c3ffff0b';c.fill();
    }
    for(let i=0;i<42;i++){
      const u=w*((.373*i)%1),v=h*((.618*i)%1);
      oval(c,u,v,1.5,1.5,'#afffffb8');
      if(i%4===0)glow(c,u,v,9,'#a7fff78a');
    }
    c.lineCap='round';
    for(const k of [-1,1]){
      c.save();c.translate(k===1?w:0,h);c.scale(-k,1);
      const r=Math.min(w,h)/390;c.scale(r,r);
      for(let i=0;i<8;i++){
        const a=15+i*24,b=-100-46*Math.sin(i*5);
        line(c,'#0c3d61',13,a,-5,a+12,b);line(c,'#144669',6,a+1,b,a+24,b);
      }
      for(let i=0;i<14;i++){
        const u=(i*49)%160,hh=92+56*Math.sin(9*i),col=i%3?'#12476b':'#117880';
        oval(c,u,-hh/2,11,hh*.64,col,Math.sin(i)*.45);
      }
      for(let i=0;i<7;i++){
        const u=10+i*17,v=-51-(6-i)*15-14*Math.sin(i*7);
        const col=i%2?'#b05384':'#fc917e';
        line(c,col,6,u,-12,u-6,v+38,u+6,v);line(c,col,5,u-3,v+35,u-18,v+20,u-21,v+7);
        line(c,col,4,u,v+22,u+17,v+12,u+17,v-1);
      }
      for(let i=0;i<13;i++)oval(c,i*18,-16,31,22+15*Math.sin(i*4),'#071e44');
      c.restore();
    }
  }
  function layout(width,height){
    w=width;h=height;wide=w>h*1.06;
    side=wide?Math.min(w*.53,h-112,502):Math.min(w-32,h*.565,h*.917-world.size*.68-149,504);
    side=Math.max(132,side);
    pitch=side/N;bx=(wide?w*.36:w*.5)-side/2;
    by=wide?79:Math.max(111,Math.min(h*.917-world.size*.68-37-side,(h-side-world.size*.61)*.55));
    backdrop();
  }
  function report(){
    world.status(points,life,t('Ходів ','Moves ')+moves,1-remaining/Math.min(7,depth+3),streak);
  }
  function piece(){return {id:Math.floor(Math.random()*(depth>=3?5:4)),pearl:false,drop:0};}
  function suggest(){
    const starts=cells.slice().sort((a,b)=>Number(field[b].pearl)-Number(field[a].pearl));
    for(const a of starts)for(const b of neighbors[a]){
      if(field[a].id!==field[b].id)continue;
      for(const d of neighbors[b])if(d!==a&&field[d].id===field[a].id)return [a,b,d];
    }
    // Keep the board solvable without touching the pearls or spending a turn.
    const a=starts[0],b=neighbors[a][0],d=neighbors[b].find(i=>i!==a);
    field[b].id=field[d].id=field[a].id;
    return [a,b,d];
  }
  function dive(){
    dry=0;remaining=Math.min(7,depth+3);
    moves=Math.max(8,11-Math.floor(depth/2));
    field=cells.map(piece);
    // Each pearl starts in a chain. Subsequent gravity can split those chains.
    const spots=[7,27,16,25,3,20,34];
    for(let j=0;j<remaining;j++){
      const i=spots[j],group=j===0?[6,7,8]:neighbors[i].filter(k=>!spots.includes(k)).slice(-2);
      field[i].pearl=true;
      for(const k of group)field[k].id=field[i].id;
    }
    field[6].id=field[8].id=field[7].id;
    hint=[6,7,8];cursor=6;idle=depth?0:4;next=false;report();backdrop();
  }
  function reset(){
    time=depth=points=total=streak=fall=petJump=0;
    life=3;rescue=world.rank>=7;effect=[];chain=[];hold=keyboard=closed=false;
    dive();
  }
  function cancel(){chain=[];hold=closed=false;}
  function extend(i){
    if(i<0||closed)return;
    idle=0;
    if(!chain.length){chain.push(i);return;}
    const last=chain.at(-1);
    if(!around(i,last)||field[last].id!==field[i].id)return;
    if(chain.at(-2)===i){chain.pop();return;}
    if(chain[0]===i&&chain.length>=4){closed=true;return;}
    if(!chain.includes(i))chain.push(i);
  }
  function score(){
    if(chain.length<3){cancel();return;}
    const cleared=new Set(chain);
    if(closed){
      cells.forEach(i=>{if(field[i].id===field[chain[0]].id)cleared.add(i);});
    }else if(chain.length>=6)neighbors[chain.at(-1)].forEach(i=>cleared.add(i));
    const freed=[...cleared].filter(i=>field[i].pearl).length;
    total+=freed;remaining-=freed;moves--;
    streak=freed?streak+1:0;
    points+=cleared.size*10+freed*20+(closed?100:0)+Math.max(0,streak-1)*10;
    if(freed){petJump=.48;world.collect(total,5);}
    effect=[...cleared].map(i=>({i,pearl:field[i].pearl,color:colors[field[i].id]}));
    if(closed)world.announce(t('Контур! Увесь колір зібрано','Loop! Color cleared'),1.7);
    else if(chain.length>=6)world.announce(t('Хвиля! Сусідні фігурки зібрано','Wave! Neighbors cleared'),1.6);
    else if(freed)world.announce(t('Перлини +','Pearls +')+freed,1.2);
    for(let col=0;col<N;col++){
      let dest=col+N*(N-1);
      for(let i=dest;i>=0;i-=N)if(!cleared.has(i)){
        field[dest]=field[i];field[dest].drop=(dest-i)/N;dest-=N;
      }
      const distance=row(dest)+1;
      for(;dest>=0;dest-=N){field[dest]=piece();field[dest].drop=distance;}
    }
    cancel();idle=0;fall=reduced?.1:.42;
    if(!remaining){
      next=true;points+=moves*10;world.announce(t('Глибше! Бонус +','Dive deeper! Bonus +')+moves*10,1.7);
    }else{
      dry=freed?0:dry+1;
      if(dry===3){
        // A pet assist creates a path but leaves the move to the player.
        const a=field.findIndex(g=>g.pearl),b=neighbors[a][0],d=neighbors[b].find(i=>i!==a);
        field[d].id=field[b].id=field[a].id;
        hint=[a,b,d];idle=4;dry=0;petJump=.48;
        world.announce(t('Улюбленець знайшов перлину!','Your pet found a pearl!'),2);
      }else hint=suggest();
      if(!moves){
        if(rescue){rescue=false;world.announce(t('Страховка · +5 ходів','Rescue · +5 moves'));}
        else{life--;world.announce(t('Ще 5 ходів · −1 ♥','5 more moves · −1 ♥'));}
        if(life)moves=5;
      }
    }
    report();world.save();
  }
  function step(dt){
    time+=dt;idle+=dt;petJump=Math.max(0,petJump-dt);
    if(fall>0){
      fall=Math.max(0,fall-dt);
      if(!fall&&next){depth++;dive();}
    }
  }
  function paint(){
    c.clearRect(0,0,w,h);c.lineJoin=c.lineCap='round';
    for(let i=0;i<26;i++){
      const u=w*((i*.618)%1)+Math.sin(i+time*.72)*5,v=h-((h*i*.371+(reduced?0:time*(10+i%6*3)))%h);
      c.strokeStyle='#b7fffe52';c.lineWidth=1;oval(c,u,v,2+i%5,2+i%5,'#bffff611');c.stroke();
    }
    const run=world.mode==='run';
    if(run){
      box(c,bx-6,by-6,side+12,side+12,pitch*.36,'#042443bd');
      c.strokeStyle='#94fff584';c.lineWidth=1.4;c.stroke();
      c.save();c.beginPath();c.rect(bx-1,by-1,side+2,side+2);c.clip();
      const scale=fall/(reduced?.1:.42),suggestion=!fall&&!chain.length&&idle>3.4;
      for(const i of cells){
        const px=x(i),py=y(i),q=pitch;
        box(c,px-q*.47,py-q*.47,q*.94,q*.94,.21*q,chain.includes(i)?'#8fffea66':'#8bd7f312');
      }
      const path=suggestion?hint:chain;
      if(path.length>1){
        const xy=(closed?[...path,path[0]]:path).flatMap(i=>[x(i),y(i)]);
        line(c,suggestion?'#fffbc966':'#65f9f4',pitch*.18,...xy);
        line(c,'#fffbe6',pitch*.06,...xy);
      }
      for(const i of cells){
        const gem=field[i],px=x(i),py=y(i)-(reduced?0:pitch*gem.drop*scale*scale);
        const selected=chain.includes(i)||closed&&gem.id===field[chain[0]].id;
        const size=pitch*(selected?1.04:.93);
        if(selected)glow(c,px,py,pitch*.6,'#edffffb5');
        c.drawImage(tiles[gem.id],px-size/2,py-size/2,size,size);
        if(gem.pearl){
          oval(c,px,py,pitch*.43,pitch*.43,'#fff19312');
          c.lineWidth=pitch*.034;c.strokeStyle='#ffe994';c.stroke();
          pearl(c,px+pitch*.274,py+pitch*.25,pitch*.167);
        }
        if((suggestion&&hint.includes(i))||(keyboard&&cursor===i)){
          box(c,x(i)-pitch*.45,y(i)-pitch*.45,pitch*.9,pitch*.9,.18*pitch,'#fffcd50a');
          c.strokeStyle=keyboard&&cursor===i?'#fff':'#fff4a7';c.lineWidth=2;c.stroke();
        }
      }
      if(fall&&!reduced)for(const e of effect){
        const u=x(e.i),v=y(e.i);
        c.globalAlpha=scale;
        for(let j=0;j<7;j++){
          const d=pitch*(1-scale)*.83,a=j*TAU/7;
          oval(c,u+Math.cos(a)*d,v+Math.sin(a)*d,2.8,2.8,e.color);
        }
        if(e.pearl)pearl(c,u,v-pitch*(1-scale),pitch*.25);
      }
      c.globalAlpha=1;c.restore();
    }
    const px=wide?w*.811:w*.5,foot=h*(wide?.815:.917),r=world.size*.43;
    if(run){
      c.fillStyle='#ddffff';c.font='650 '+Math.min(15,w*.038)+'px system-ui';c.textAlign='center';
      const lineY=wide?h*.29:by+side+23;
      c.fillText(stage()+'   ·   '+t('Лишилося ','Left ')+remaining,px,lineY);
    }
    oval(c,px,foot+4,r,r*.125,'#042342bd');
    const jump=run&&!reduced?Math.sin(petJump/.48*Math.PI):0;
    world.place(px,foot-jump*r*.11,0,jump,0,0,chain.length?(per(chain.at(-1))-2.5)/3:-1);
  }
  function cell(p){
    const col=Math.floor((p.x*w-bx)/pitch),line=Math.floor((p.y*h-by)/pitch);
    return col>=0&&col<N&&line>=0&&line<N?line*N+col:-1;
  }
  function move(p){
    if(!hold||fall)return;
    const i=cell(p);
    if(i<0||Math.hypot(x(i)-p.x*w,y(i)-p.y*h)>pitch*.48)return;
    // A fast swipe can cross more than one center between pointer events.
    const a=chain.at(-1);
    if(a!==undefined){
      const dx=per(i)-per(a),dy=row(i)-row(a),n=Math.max(Math.abs(dx),Math.abs(dy));
      if(n>1&&(!dx||!dy||Math.abs(dx)===Math.abs(dy))){
        for(let j=1;j<n;j++)extend(a+(dx+dy*N)*j/n);
      }
    }
    extend(i);
  }
  return {
    id:'bay',title:t('Перлинна бухта','Pearl Bay'),kicker:t('ПІД ВОДОЮ','UNDERWATER'),
    controls:t('Веди по однакових фігурках. Клавіатура — Enter, стрілки, Enter.','Drag across matching pieces. Keyboard — Enter, arrows, Enter.'),
    instructions:t('З’єднуй пальцем від трьох однакових фігурок, навіть навскіс. Звільни перлини в золотих колах, поки є ходи. Замкни ланцюжок із чотирьох або більше фігурок, щоб зібрати весь колір.',
      'Drag across 3 or more matching pieces, even diagonally. Free the circled pearls before you run out of moves. Close a loop of 4 or more to clear that color.'),
    tip:t('Ланцюжок із 6 фігурок створює хвилю','Connect 6 pieces to make a wave'),
    layout,reset,paint,step,stage,cancel,
    summary:()=>t('Перлин · ','Pearls · ')+total,
    start(resume){if(!resume)world.announce(t('Проведи по трьох підсвічених фігурках','Trace the three highlighted pieces'),4);},
    down(p){if(!fall){keyboard=false;hold=true;extend(cell(p));}},
    move,up(p){if(hold){move(p);score();}},
    keyDown(e){
      if(fall||e.repeat)return;
      keyboard=true;
      if(e.key==='Enter'||e.key===' '){if(chain.length)score();else extend(cursor);return;}
      const dx=Number(e.key==='ArrowRight')-Number(e.key==='ArrowLeft');
      const dy=Number(e.key==='ArrowDown')-Number(e.key==='ArrowUp');
      const i=cursor+dx+N*dy;
      if(i>=0&&i<N*N&&around(cursor,i)){cursor=i;if(chain.length)extend(i);}
    },keyUp(){}
  };
}
