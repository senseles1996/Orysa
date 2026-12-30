// Free room reactions never call the wallet or inventory APIs.
(() => {
  const stage = document.querySelector(".live-room[data-live-session]");
  if (!stage?.dataset.liveViewer || document.querySelector("main > .ai-label")) return;
  const endpoint = "/live/" + stage.dataset.liveSession + "/gifts";
  const sceneURL = "/live/" + stage.dataset.liveSession + "/firebird";
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const kinds = {
    bloom:[t("Квітка", "Bloom"), "M16 14 C-2 -1 34 -1 16 14 C32 -4 38 23 19 17 C42 18 17 43 16 20 C15 43 -10 18 13 17 C-6 23 0 -4 16 14Z"],
    comet:[t("Комета", "Comet"), "M21 2 Q22 10 30 11 Q22 12 21 20 Q20 12 12 11 Q20 10 21 2Z M15 14 Q4 18 2 29 Q6 20 16 18Z M18 19 L10 29 L20 21Z"],
    heart:[t("Серце", "Heart"), "M16 28 C-8 14 7 -3 16 9 C25 -3 40 14 16 28Z"],
    wave:[t("Хвиля", "Wave"), "M2 22 Q8 24 12 14 Q17 1 29 11 Q21 8 21 16 Q23 21 30 17 Q27 26 18 26 Q10 26 2 22Z M3 17 Q8 16 9 11 Q12 6 17 5 Q12 8 11 13 Q10 19 3 17Z"]
  };
  if(stage.dataset.firebird==="1"){
    kinds.firebird=[t("Жар-птиця","Firebird"),"M16 7 19 14 31 3 28 14 21 21 24 26 17 23 16 31 15 23 8 26 11 21 4 14 1 3 13 14Z"];
  }
  const cinema={firebird:15,wolf:10,dragon:11,panther:9,whale:12,lion:9,orca:15,irbis:15,stag:15};
  const filmURL=kind=>sceneURL+"?film="+kind;
  kinds.wolf=[t("Крижаний вартовий","Ice Guardian"),"M2 3L11 9H21L30 3L27 19L16 30L5 19Z M7 13L13 17L12 20Z M25 13L19 17L20 20Z"];
  kinds.lion=[t("Золотий лев","Golden Lion"),"M16 0L29 6L32 19L24 28L16 32L8 28L0 19L3 6Z M8 9L10 21L16 26L22 21L24 9L16 14Z"];
  kinds.whale=[t("Небесний кит","Sky Whale"),"M1 6Q10 4 16 14Q22 4 31 6Q30 17 20 19L23 27Q16 31 9 27L12 19Q2 17 1 6Z"];
  kinds.panther=[t("Чорна пантера","Black Panther"),"M1 3L10 7L16 5L22 7L31 3L28 20L16 30L4 20Z M6 12L14 15L13 18L9 17Z M26 12L18 15L19 18L23 17Z"];
  kinds.dragon=[t("Рубіновий дракон","Ruby Dragon"),"M1 5L11 13L16 2L21 13L31 5L26 24L16 31L6 24Z"];
  kinds.stag=[t("Золотий світанок","Golden Dawn"),"M16 29L8 18L2 14L10 15L4 9L3 2L8 10L11 3L11 12L16 16L21 12L21 3L24 10L29 2L28 9L22 15L30 14L24 18Z"];
  kinds.irbis=[t("Сніговий барс","Snow Leopard"),"M4 3L12 8H20L28 3L27 19L16 30L5 19Z M8 14L14 17L10 18Z M24 14L22 18L18 17Z"];
  kinds.orca=[t("Косатка сяйва","Aurora Orca"),"M1 26Q8 14 13 12L12 4L19 10Q30 6 31 14Q28 20 20 20L13 27L15 21Q8 21 1 26Z"];
  function make(tag, cls, text) {
    const node = document.createElement(tag);
    node.className = cls;
    if (text) node.textContent = text;
    return node;
  }
  function art(kind) {
    const node = make("span", "live-charm");
    node.dataset.kind = kind;
    node.setAttribute("aria-hidden", "true");
    node.innerHTML = '<svg viewBox="0 0 32 32" fill="currentColor"><path d="' + kinds[kind][1] +
      '"/></svg>';
    if(kind==="heart")node.innerHTML='<svg viewBox="0 0 40 38"><path fill="#a00436" d="M1 14 5 5 14 2 20 6 26 2 35 5 39 14 35 23 20 36 5 23Z"/><path fill="#ff3965" d="M1 14 5 5 14 2 20 6 26 2 35 5 39 14 30 18 10 18Z"/><path fill="#ff9dac" d="M5 5 14 2 10 18 4 13ZM20 6 26 2 35 5 29 8Z"/><path fill="#ec003f" d="M10 18 20 6 30 18 20 36Z"/><path fill="#ff6082" d="M10 18 5 23 20 36Z"/><path fill="#fff" d="M6 10 8 7 13 5 10 9Z"/></svg>';
    return node;
  }

  // live-room.js is loaded on demand. Wait for the room controls on both
  // cached and cold navigation before attaching to the existing gift sheet.
  if (document.body.classList.contains("broadcast")) start();
  else {
    const ready = new MutationObserver(() => {
      if (!document.body.classList.contains("broadcast")) return;
      ready.disconnect();
      start();
    });
    ready.observe(document.body, {attributes:true, attributeFilter:["class"]});
  }

  // Perspective-projected, depth-sorted triangular gems. No graphics dependency.
  // Four short stories, rendered in the same projection as the faceted core.
  function setScene(ctx,kind,t){
    const hue={heart:347,bloom:282,comet:37,wave:191}[kind],pi=Math.PI;
    const {sin,cos,pow}=Math;
    function glow(x,y,r,alpha,h=hue){
      const g=ctx.createRadialGradient(x,y,0,x,y,r);
      g.addColorStop(0,"hsla("+h+",100%,85%,"+alpha+")");
      g.addColorStop(1,"hsla("+h+",95%,55%,0)");
      ctx.fillStyle=g;ctx.fillRect(x-r,y-r,r*2,r*2);
    }
    const inT=Math.min(1,t/1.6),out=Math.max(0,(t-4.25)/1.75);
    glow(360,360,360,.36);
    ctx.save();ctx.globalCompositeOperation="lighter";
    for(let i=0;i<64;i++){
      const a=i*2.4+t*.33,d=70+260*((i*.614+t*.07)%1);
      glow(360+d*cos(a),360+d*sin(a),3+6*(1+sin(i+t*3)),.6);
    }
    if(kind==="heart"){
      // Two sparks spiral into one and leave expanding pulse rings.
      for(const sign of [-1,1])for(let i=0;i<25;i++){
        const u=Math.max(0,Math.min(1,(t-i*.021)/1.7)),d=sign*(1-u)*300;
        glow(360+d*cos(u*5),360+d*sin(u*5),36-i,1-i/25,sign<0?340:20);
      }
      for(let i=0;i<3;i++){
        const k=(t-1.55-i*.92)/2;
        if(k>0&&k<1){ctx.strokeStyle="rgba(255,116,169,"+(1-k)+")";ctx.lineWidth=4;ctx.beginPath();ctx.arc(360,360,60+290*k,0,2*pi);ctx.stroke()}
      }
    }else if(kind==="bloom"){
      for(let j=0;j<5;j++){
        const r=((t*.4+j*.2)%1);
        ctx.strokeStyle="rgba(189,139,255,"+(1-r)+")";ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(360,560,320*r,56*r,0,0,pi*2);ctx.stroke();
      }
      for(let j=0;j<17;j++){const u=(j*.369+t*.22)%1;glow(360+sin(j*27+u*2)*u*305,540-460*u,18,1-u,44)}
    }else if(kind==="comet"){
      for(let j=0;j<3;j++)for(let i=0;i<34;i++){
        const a=t*2+j*2.094-i*.027;glow(360+302*cos(a),360+184*sin(a)-132*cos(a),22-i*.52,1-i/34,35+j*12)
      }
    }else{
      for(let j=0;j<5;j++)for(let i=0;i<50;i++){
        const a=t*1.7+j*1.257-i*.036,d=315-i*3;
        glow(360+d*cos(a),360+d*sin(a),16-i*.23,.84-i*.014,182+i*.64)
      }
    }
    if(out>0)for(let j=0;j<66;j++){
      const a=j*2.4,r=out*(235+110*sin(j*613));
      glow(360+r*cos(a),360+r*sin(a),14,1-out);
    }
    ctx.restore();
    const grow=kind==="heart"?Math.min(1,Math.max(0,(t-1.16)*1.5)):inT;
    const size=(.03+.83*(1-pow(1-grow,3)))*(1-out*.88);
    ctx.translate(360+(kind==="comet"?-340*(1-inT)**2:0),360+(kind==="bloom"?180*(1-inT)**2:0));
    const pulse=kind==="heart"?1+.075*Math.pow(Math.max(0,sin(t*7)),6):1;
    ctx.scale(size*pulse,size*(kind==="bloom"?.25+.75*inT:pulse));
    ctx.translate(-360,-360);
  }
  function effects(button){
    let ac,master,meter;
    function paint(){
      const on=ac?.state==="running"&&master?.gain.value>0;
      button.textContent=on?t("Звук ✓","Sound ✓"):t("Звук","Sound");
      button.setAttribute("aria-pressed",String(!!on));
    }
    paint();
    button.onclick=async()=>{
      try{
        if(!ac){
          ac=new AudioContext();master=ac.createGain();master.gain.value=0;
          meter=ac.createAnalyser();meter.fftSize=512;
          master.connect(meter);meter.connect(ac.destination);
        }
        await ac.resume();master.gain.value=master.gain.value?0:.23;paint();
      }catch{button.textContent=t("Без звуку","Muted")}
    };
    document.addEventListener("visibilitychange",()=>{if(document.hidden&&master){master.gain.value=0;paint()}});
    window.addEventListener("pagehide",()=>{if(master)master.gain.value=0;paint()});
    return kind=>{
      if(!ac||!master.gain.value||ac.state!=="running")return;
      const base=ac.currentTime;
      function hit(delay,duration,hz,end,vol,noise=false){
        const at=base+delay,amp=ac.createGain();let src;
        if(noise){
          const buf=ac.createBuffer(1,Math.ceil(ac.sampleRate*duration),ac.sampleRate);
          const data=buf.getChannelData(0);for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
          src=ac.createBufferSource();src.buffer=buf;
          const f=ac.createBiquadFilter();f.type="bandpass";f.frequency.setValueAtTime(hz,at);f.frequency.exponentialRampToValueAtTime(end,at+duration);
          src.connect(f);f.connect(amp);
        }else{
          src=ac.createOscillator();src.frequency.setValueAtTime(hz,at);src.frequency.exponentialRampToValueAtTime(end,at+duration);src.connect(amp);
        }
        amp.gain.setValueAtTime(.0001,at);amp.gain.exponentialRampToValueAtTime(vol,at+(noise?.31:.035)*duration);
        amp.gain.exponentialRampToValueAtTime(.0001,at+duration);amp.connect(master);src.start(at);src.stop(at+duration);
      }
      hit(0,1.8,180,kind==="wave"?950:3200,.65,true);
      if(kind==="heart")for(const d of [1.55,2.47,3.39]){hit(d,.42,144,42,.86);hit(d+.18,.22,108,38,.46)}
      if(kind==="comet"){hit(1.1,2.6,6100,90,.92,true);hit(1.52,1.1,182,26,.84)}
      if(kind==="bloom")for(let i=0;i<9;i++)hit(.6+i*.35,.38,420+Math.random()*360,1680,.21);
      if(kind==="wave")for(let i=0;i<3;i++)hit(.58+i*1.05,1.9,2100,155,.9,true);
      hit(4.18,1.52,4100,460,.48,true);
      const samples=new Float32Array(meter.fftSize);
      setTimeout(()=>{meter.getFloatTimeDomainData(samples);button.dataset.peak=String(Math.max(...samples.map(Math.abs)))},530)
    };
  }

  function jewel(node, kind, thumbnail=false) {
    if(!thumbnail && matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    const canvas=document.createElement("canvas"),ctx=canvas.getContext("2d");
    if(!ctx)return;
    canvas.width=canvas.height=thumbnail?180:720;
    if(thumbnail)ctx.scale(.25,.25);
    const {sin,cos,PI,hypot}=Math, tau=2*PI, faces=[];
    const tri=(a,b,c,h)=>faces.push([a,b,c,h]);
    function surface(n,m,point,h){
      for(let i=0;i<n;i++)for(let j=0;j<m;j++){
        const a=point(i/n,j/m),b=point((i+1)/n,j/m),c=point((i+1)/n,(j+1)/m),d=point(i/n,(j+1)/m);
        tri(a,b,c,h+5*sin(i+j));tri(a,c,d,h+7*cos(i-j));
      }
    }
    if(kind==="heart"){
      surface(24,8,(u,v)=>{
        const a=u*tau,r=sin(v*PI),y=13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a);
        return [r*sin(a)**3,-r*(y+2)/16,.48*cos(v*PI)];
      },346);
    }else if(kind==="bloom"){
      for(let k=0;k<3;k++)for(let i=0;i<8;i++){
        const a=i*tau/8+k*.39;
        surface(6,5,(u,v)=>{
          const r=.07+v*(.94-k*.255),w=sin(PI*v)*(.22-k*.034)*cos(tau*u);
          return [r*cos(a)-w*sin(a),r*sin(a)+w*cos(a),.12*sin(tau*u)*sin(PI*v)+.18*k+.29*v*v];
        },262+k*22);
      }
    }else if(kind==="comet"){
      surface(14,9,(u,v)=>[.57*sin(v*PI)*cos(tau*u),.57*cos(v*PI),.57*sin(v*PI)*sin(tau*u)],33);
      for(let i=0;i<2;i++)surface(36,5,(u,v)=>{
        const r=.88+.15*i+.034*cos(v*tau),x=r*cos(u*tau),y=r*sin(u*tau)*.32+.045*sin(v*tau);
        return [x*.87+y*.5,y*.87-x*.5,r*sin(u*tau)*.91];
      },47);
    }else{
      for(let k=0;k<3;k++)surface(25,7,(u,v)=>{
        const a=2.09*k+u*3.95,r=.19+.84*u+.19*cos(tau*v)*sin(PI*u);
        return [r*cos(a),r*sin(a),.24*sin(tau*v)*sin(PI*u)+.25*cos(a*2)];
      },178+k*13);
    }
    node.replaceChildren(canvas);
    const start=performance.now();
    let last=-100;
    function frame(now){
      if(!node.isConnected)return;
      const t=thumbnail?2.8:Math.max(0,now-start)/1000;
      if(!thumbnail && t<6)requestAnimationFrame(frame);
      if(now-last<32)return;
      last=now;
      const a=.52*sin(t*2.4),b=kind==="bloom"?-.64:.19*cos(t*2),roll=kind==="heart"?.06*sin(3*t):kind==="comet"?.16*sin(t*2):t*.48;
      const rotate=([x,y,z])=>{
        const X=x*cos(roll)-y*sin(roll),Y=x*sin(roll)+y*cos(roll),Z=z*cos(a)-X*sin(a);
        return [X*cos(a)+z*sin(a),Y*cos(b)-Z*sin(b),Z*cos(b)+Y*sin(b)];
      };
      ctx.clearRect(0,0,720,720);ctx.save();setScene(ctx,kind,t);
      const list=faces.map(([p,q,r,h])=>{
        const A=rotate(p),B=rotate(q),C=rotate(r);
        return [A,B,C,h,A[2]+B[2]+C[2]];
      }).sort((a,b)=>a[4]-b[4]);
      for(const [p,q,r,h] of list){
        const x=q[0]-p[0],y=q[1]-p[1],z=q[2]-p[2],u=r[0]-p[0],v=r[1]-p[1],w=r[2]-p[2];
        const nx=y*w-z*v,ny=z*u-x*w,nz=x*v-y*u,l=hypot(nx,ny,nz);
        if(l<.00001)continue;
        const light=Math.abs((-.44*nx-.66*ny+.61*nz)/l);
        const spec=Math.abs((-.24*nx-.35*ny+.905*nz)/l)**22;
        ctx.fillStyle="hsl("+h+" 93% "+Math.min(99,19+light*46+spec*54)+"%)";
        ctx.strokeStyle=ctx.fillStyle;ctx.lineWidth=1.1;ctx.beginPath();
        for(const [X,Y,Z] of [p,q,r]){const s=274/(1-Z*.22);ctx.lineTo(360+s*X,360+s*Y)}
        ctx.closePath();ctx.fill();ctx.stroke();
      }
      for(let i=0;i<24;i++){
        const a=i*2.4+t*.54,r=255+68*sin(i*4+t),x=360+cos(a)*r,y=360+sin(a)*r,s=1+10*Math.max(0,sin(i+t*4))**8;
        ctx.fillStyle="white";ctx.beginPath();
        for(let j=0;j<8;j++){const l=j%2?s*.2:s;ctx.lineTo(x+l*cos(j*PI/4),y+l*sin(j*PI/4))}
        ctx.fill();
      }
      ctx.restore();canvas.dataset.frame=String(Math.round(now));
    }
    requestAnimationFrame(frame);
  }

  function start() {
    const toast = make("div", "live-applause");
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-atomic", "true");
    stage.parentElement.append(toast);
    const rail=make("div","honor-rail"), trophy=make("button","honor-open",t("Зал слави","Hall of fame")), sound=make("button","honor-sound");
    const playFx=effects(sound);
    rail.append(trophy,sound);stage.parentElement.append(rail);
    const hall=make("dialog","broadcast-sheet honor-dialog"), close=make("button","honor-close","×"), top=make("div","sheet-head"), ranks=make("div","honor-ranks");
    close.setAttribute("aria-label",t("Закрити","Close"));close.onclick=()=>hall.close();
    top.append(make("h2","",t("Зал слави","Hall of fame")),close);
    hall.append(top,ranks);document.body.append(hall);
    let thresholds=[];
    const level=spent=>thresholds.filter(min=>spent>=min).length;
    const meter=(spent,next)=>fmt(spent)+(next?" / "+fmt(next):"")+t(" монет"," coins");
    const fmt = n => n.toLocaleString(uk ? "uk-UA" : "en-US");
    function action(cls, label, run) {
      const button = make("button", cls, label);
      button.type = "button";
      button.onclick = run;
      return button;
    }
    function panel(name, cls) {
      const box = make("dialog","broadcast-sheet honor-dialog "+cls);
      const head = make("div","sheet-head");
      const exit = action("honor-close","×",()=>box.close());
      exit.setAttribute("aria-label",t("Закрити","Close"));
      head.append(make("h2","",name),exit);
      box.setAttribute("aria-label",name);
      box.append(head);
      document.body.append(box);
      return box;
    }
    const arrivals=make("div","live-arrival");
    arrivals.setAttribute("role","status");
    stage.parentElement.append(arrivals);
    function regalia(id){
      const frame=make("span","regalia");
      frame.setAttribute("aria-hidden","true");
      const metal="url(#metal-"+id+")";
      frame.innerHTML=`<svg viewBox="0 0 160 100" fill="${metal}" xmlns="http://www.w3.org/2000/svg">
      <defs><linearGradient id="metal-${id}" x2="1" y2=".3"><stop stop-color="#783100"/><stop offset=".15" stop-color="#ffcc54"/><stop offset=".3" stop-color="#fffac6"/><stop offset=".5" stop-color="#ba5900"/><stop offset=".68" stop-color="#ffda61"/><stop offset=".85" stop-color="#fff4a8"/><stop offset="1" stop-color="#a64900"/></linearGradient></defs>
      <path stroke="#ffe397" d="M21 43L46 22L64 42L80 10L96 42L114 22L139 43L132 80Q80 91 28 80Z"/>
      <path fill="#651530" d="M22 43Q80 5 138 43L127 70H33Z"/>
      <path stroke="#ffedab" stroke-width="2" d="M9 28Q48 80 80 10Q112 80 151 28L133 79Q80 92 27 79Z"/>
      <path d="M24 76Q80 88 136 76L133 88Q80 100 27 88Z" stroke="#fff5b7" stroke-width="2"/>
      <path fill="#ff4379" stroke="#fff7ba" stroke-width="3" d="M80 31L96 54L80 76L64 54Z"/><path fill="#980020" d="M80 35V72L93 54Z"/><path fill="#fff9" d="M80 35L67 54L78 48Z"/>
      ${[[9,28],[46,22],[80,10],[114,22],[151,28],[40,62],[120,62]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="6" stroke="#fff4ad"/><circle cx="${x-2}" cy="${y-2}" r="2" fill="white"/>`).join("")}
      </svg>`;
      return frame;
    }
    function glitter(parent){
      const field=make("div","vip-stars");
      field.setAttribute("aria-hidden","true");
      for(let i=0;i<26;i++){
        const spark=make("i","");
        spark.style.cssText="left:"+(i*37%100)+"%;top:"+(i*61%100)+"%;animation-delay:"+(-i*.29)+"s;width:"+(3+i%4*2)+"px";
        field.append(spark);
      }
      parent.append(field);
    }
    let latestArrival=0, arrivalTimer;
    function greet(entries){
      const person=entries?.[0];
      if(!person || person.id<=latestArrival)return;
      latestArrival=person.id;
      if(film || document.hidden)return;
      const band=rankBand(person.level);
      const card=make("div","entrance-card");
      card.dataset.tier=band<2?"silver":band<4?"aqua":band<6?"gold":band<8?"diamond":"legend";
      const face=make("b","fan-face",person.name.slice(0,2));
      if(person.photo){
        const img=new Image();
        img.alt="";
        img.src="/profile-photo/"+person.photo+".jpg";
        img.onerror=()=>img.remove();
        face.append(img);
      }
      const details=make("div","");
      details.append(make("strong","",person.name),make("small","",rankNames[band]+t(" · в ефірі"," · joined")));
      card.append(face,details,make("b","entry-level","✦ "+person.level));
      clearTimeout(arrivalTimer);
      if(person.level>=31){
        const vip=make("div","vip-scene");
        vip.dataset.tier=card.dataset.tier;
        const ribbon=make("div","vip-ribbon","VIP  ·  "+rankNames[band].toUpperCase());
        details.lastChild.textContent=t("В ефірі","Joined");
        vip.append(ribbon,card,regalia("vip"));
        glitter(vip);
        arrivals.replaceChildren(vip);
      }else arrivals.replaceChildren(card);
      arrivalTimer=setTimeout(()=>arrivals.replaceChildren(),person.level>=31?5500:3900);
    }
    const levels = panel(t("Рівні дарувальників","Gifter levels"),"rank-sheet");
    const rankNames=["Silver","Sapphire","Emerald","Amethyst","Gold","Ruby","Diamond","Royal","Cosmic","Legend","Infinity"];
    const rankBand=n=>n===50?10:Math.max(0,Math.floor((n-1)/5));
    function showLevel(total) {
      const lvl=level(total), next=thresholds[lvl];
      const badge=make("section","rank-jewel",lvl?String(lvl):"✦");
      levels.dataset.band=String(rankBand(lvl));
      const scale=make("details","rank-scale");
      scale.append(make("summary","",t("Усі 50 рівнів","All 50 levels")));
      thresholds.forEach((amount,i)=>{
        const row=make("div",i+1===lvl?"earned":"");
        row.append(make("span","",String(i+1)+" · "+rankNames[rankBand(i+1)]),make("b","",fmt(amount)+" ◈"));
        scale.append(row);
      });
      const progress=make("progress","");
      progress.max=next||thresholds.at(-1); progress.value=total;
      progress.setAttribute("aria-label",t("Витрачено монет","Coins spent"));
      const track=make("div","rank-track");
      const first=Math.min(thresholds.length-4,Math.max(1,lvl-2));
      for(let n=first;n<first+5;n++){
        const item=make("b",n===lvl?"current":"",String(n));
        item.title=fmt(thresholds[n-1])+t(" монет"," coins");
        track.append(item);
      }
      levels.replaceChildren(levels.firstChild,badge,
        make("h3","",lvl?rankNames[rankBand(lvl)]+" · "+t("Рівень ","Level ")+lvl:t("Перший рівень","First level")),progress,
        make("p","",meter(total,next)),track,
        make("p","",next?t("Монет до наступного рівня · ","Coins to next level · ")+fmt(next-total):t("Найвищий рівень","Maximum level")),
        make("small","",t("Враховуємо лише монети, списані за подарунки. Безкоштовні реакції та ×2 не впливають на рівень.","Only coins spent on gifts count. Free reactions and multipliers do not affect levels.")),scale);
      levels.showModal();
    }
    const wallet=panel(t("Гаманець","Wallet"),"wallet-sheet");
    const walletBody=make("div","wallet-body");
    wallet.append(walletBody);
    const walletReasons = {
      mission:t("Місія","Mission"), season:t("Сезон","Season"),
      post:t("Допис","Post"), comment:t("Коментар","Comment"), game:t("Гра","Game"),
      post_delete:t("Видалення допису","Post removed"), comment_delete:t("Видалення коментаря","Comment removed"),
      world_feed:t("Годування улюбленця","Feeding your pet"), world_play:t("Гра з улюбленцем","Playing with your pet"),
      world_spin:t("Щоденне колесо","Daily spin"), shop:t("Покупка в магазині","Shop purchase"),
      gift:t("Надісланий подарунок","Gift sent"), gift_income:t("Отриманий подарунок","Gift received"),
      orysa_plus:"Orysa+", season_pass:t("Сезонний пропуск","Season pass")
    };
    function recentTransactions(transactions){
      const history=make("details","wallet-history");
      history.append(make("summary","",t("Останні операції","Recent transactions")));
      if(!transactions.length)history.append(make("p","",t("Операцій ще немає","No transactions yet")));
      const dates=new Intl.DateTimeFormat(uk?"uk-UA":"en-US",{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"});
      for(const tx of transactions){
        const row=make("div","wallet-row");
        const fallback=tx.amount>0?t("Нарахування","Credit"):t("Списання","Debit");
        const label=make("span","",Object.hasOwn(walletReasons,tx.reason)?walletReasons[tx.reason]:fallback);
        const date=new Date(tx.created_at);
        if(Number.isFinite(date.getTime())){
          const time=make("time","",dates.format(date));
          time.dateTime=date.toISOString();
          label.append(time);
        }
        row.append(label,make("b",tx.amount>0?"wallet-credit":"",(tx.amount>0?"+":"")+fmt(tx.amount)+" OC"));
        history.append(row);
      }
      return history;
    }
    let walletRequest;
    wallet.onclose=()=>{walletRequest?.abort();walletBody.replaceChildren()};
    async function openWallet(){
      const status=make("p","",t("Завантажуємо баланс…","Loading balance…"));
      status.setAttribute("role","status");
      walletBody.replaceChildren(status);
      if(!wallet.open)wallet.showModal();
      const request=walletRequest=new AbortController();
      const deadline=setTimeout(()=>request.abort(),8000);
      try{
        const response=await fetch("/api/v1/me/wallet?limit=10",{signal:request.signal,cache:"no-store",redirect:"error",headers:{Accept:"application/json"}});
        if(!response.ok)throw Error();
        const {data}=await response.json();
        if(!wallet.open||walletRequest!==request)return;
        const balance=make("section","wallet-card");
        balance.append(make("small","",t("Мій баланс","My balance")),make("strong","",fmt(data.balance)+" OC"),
          make("small","",t("Тестові монети · Поповнення недоступне","Test coins · Top-ups unavailable")));
        const earn=make("section","wallet-earn");
        earn.append(make("h3","",t("Як заробити OC","How to earn OC")),
          make("p","",t("Виконуй місії або годуй улюбленця та грай з ним у «Моєму світі». Монети доступні з 18 років.",
            "Complete missions or feed and play with your pet in My World. Coins are available to adults aged 18+.")));
        walletBody.replaceChildren(balance,earn,recentTransactions(data.transactions));
      }catch{
        if(wallet.open&&walletRequest===request){
          status.textContent=t("Не вдалося завантажити баланс.","Couldn’t load your balance.");
          walletBody.append(action("wallet-retry",t("Повторити","Retry"),openWallet));
        }
      }finally{clearTimeout(deadline)}
    }
    trophy.onclick=async()=>{
      ranks.textContent="…";hall.showModal();
      try{
        const res=await fetch(endpoint+"?hall=1",{cache:"no-store",headers:{Accept:"application/json"}});
        if(!res.ok)throw Error();
        const data=await res.json();
        if(data.viewer!==stage.dataset.liveViewer)throw Error();
        thresholds=data.thresholds;
        const lvl=level(data.total),next=thresholds[lvl];
        const self=action("honor-self","",()=>showLevel(data.total));
        self.append(make("strong","",t("Мій рівень · ","My level · ")+lvl),make("div","",meter(data.total,next)));
        const progress=make("progress","");progress.max=next||thresholds.at(-1);progress.value=data.total;self.append(progress);
        const modes=make("div","honor-modes");
        ranks.replaceChildren(self,modes);
        const panels=[];
        const select=key=>panels.forEach(([id,button,section])=>{
          section.hidden=id!==key;
          button.setAttribute("aria-pressed",String(id===key));
        });
        for(const key of ["spent","wins"]){
          const win=key==="wins";
          const section=make("section","honor-list");
          const mode=action("",win?t("Перемоги","Wins"):t("Дарувальники","Gift leaders"),()=>select(key));
          panels.push([key,mode,section]);
          modes.append(mode);
          section.append(make("small","",t("За весь час","All time")));
          ranks.append(section);
          if(!data.hall[key].length)section.append(make("p","",win?t("Ще немає переможців","No winners yet"):t("Ще немає подарунків","No gifts yet")));
          const podium=make("div","gold-podium");
          if(!win && data.hall[key].length)section.append(podium);
          data.hall[key].forEach((u,i)=>{
            const row=make("div","honor-row"),face=make("b","fan-face",u.name.slice(0,2));
            if(u.photo){const img=new Image();img.alt="";img.src="/profile-photo/"+u.photo+".jpg";img.onerror=()=>img.remove();face.append(img)}
            const info=make("div","");info.append(make("strong","",u.name),make("small","",win?t("Серія ","Streak ")+u.streak+t(" · Рекорд "," · Best ")+u.best:t("Дарувальник","Gifter")));
            row.append(make("span","",String(i+1)),face,info,make("b","",win?String(u.wins):"✦ "+u.level));if(!win && i<3){
              row.dataset.place=String(i+1);
              row.classList.add("medalist");
              row.querySelector("small").remove();
              podium.append(row);
            }else section.append(row);
          })
        }
        select("spent");
      }catch{ranks.textContent=t("Не вдалося завантажити","Could not load")}
    };
    const board=make("button","duel-board duel-clock"), clock=make("span","round-time"), bar=make("div","duel-bar"), fans=make("div","duel-fans"), pick=make("div","duel-pick");
    board.hidden=fans.hidden=pick.hidden=true;
    const totals=[0,1].map(()=>make("b",""));
    bar.append(...totals);board.append(bar,clock);stage.parentElement.append(board);
    board.style.setProperty("--pane-top","calc(104px + env(safe-area-inset-top))");
    board.style.height="28px";
    board.style.zIndex="10";
    board.type="button";
    board.style.cssText="position:absolute;inset:calc(68px + env(safe-area-inset-top)) 8px auto;transform:none;width:calc(100% - 16px);height:36px;padding:0;border:0;z-index:20;pointer-events:auto!important;touch-action:manipulation;background:transparent";
    clock.style.cssText="position:absolute;top:0;left:50%;transform:translateX(-50%);white-space:nowrap;color:white;border:1px solid #bfa8ee66;border-radius:24px;padding:8px 14px;background:#241936;pointer-events:none";
    bar.style.pointerEvents="none";
    stage.append(fans);
    let current, until=0,side=0;
    const teams=[t("Ведучий","Host"),t("Гість","Guest")].map((label,i)=>{
      const b=make("button","",label);b.type="button";pick.append(b);
      b.onclick=()=>{side=i;teams.forEach((x,j)=>x.setAttribute("aria-pressed",String(i===j)))};
      return b;
    });
    teams[0].click();
    board.onclick=async()=>{
      if(!current?.host||board.disabled)return;
      board.disabled=true;
      try{await postJson(endpoint,{kind:"battle"},new AbortController().signal);schedule(0)}
      catch{clock.textContent=t("Повторити","Retry");board.disabled=false}
    };
    const victory=make("div","victory-scene");
    victory.hidden=true;
    victory.setAttribute("role","status");
    stage.append(victory);
    function winner(d){
      const side=!d?.round||d.left>0||d.scores[0]===d.scores[1]?null:d.scores[0]>d.scores[1]?0:1;
      if(side===null){victory.hidden=true;victory.replaceChildren();delete victory.dataset.result;return}
      const result=d.round+"-"+side;
      if(victory.dataset.result===result)return;
      victory.dataset.result=result;
      victory.dataset.side=String(side);
      victory.hidden=false;
      victory.replaceChildren(regalia("winner"),make("strong","",t("ПЕРЕМОГА","WINNER")));
      glitter(victory);
    }
    function tick(){
      if(!current)return;
      const n=Math.max(0,Math.ceil((until-performance.now())/1000)), [a,b]=current.scores;
      board.disabled=!!n||!current.host;
      const result=a===b?t("Нічия","Draw"):a>b?teams[0].textContent:teams[1].textContent;
      board.classList.toggle("bonus",n>0&&n<=20);
      clock.textContent=n?(n<=20?"×2 · ":"1:1 · ")+Math.floor(n/60)+":"+String(n%60).padStart(2,"0"):
       current.round?result+(current.host?t(" · Реванш"," · Rematch"):""):t("Батл 1 на 1","Battle 1 vs 1");
      pick.hidden=!n||!current.spectator;
      pick.dataset.bonus=n>0&&n<=20?"yes":"no";
    }
    // Preserve the latest message when opening the second video shrinks chat.
    const chat=document.querySelector("#broadcast-chat");
    if(chat){
      let previous=chat.clientHeight;
      const resize=new ResizeObserver(()=>{
        const height=chat.clientHeight;
        if(!height)return;
        if(previous>height && chat.scrollHeight-chat.scrollTop-previous<12)
          chat.scrollTop=chat.scrollHeight;
        previous=height;
      });
      resize.observe(chat);
    }
    const ticker=setInterval(tick,300);
    function update(d){
      winner(d);
      current=d;board.hidden=!d||(!d.round&&!d.host);fans.hidden=!d?.round;
      if(!d)return;
      until=performance.now()+d.left;tick();
      const [a,b]=d.scores;
      bar.hidden=!d.round;
      bar.style.setProperty("--ratio",(a+b?Math.max(8,Math.min(92,100*a/(a+b))):50)+"%");
      totals.forEach((v,i)=>{
        if(v.textContent===String(d.scores[i]))return;
        if(v.textContent && !matchMedia("(prefers-reduced-motion: reduce)").matches)
          v.animate([{transform:"scale(1)"},{transform:"scale(1.35)"},{transform:"scale(1)"}],{duration:360});
        v.textContent=d.scores[i];
      });
      const key=JSON.stringify([d.names,d.streaks]);
      if(fans.dataset.key===key)return;
      fans.dataset.key=key;
      fans.replaceChildren(...d.names.map((group,i)=>{
        const row=make("div","duel-team");
        if(!group.length)row.textContent=teams[i].textContent;
        if(d.streaks?.[i])row.prepend(make("b","honor-streak","⚡"+d.streaks[i]));
        for(const [place,[name,count,photo]] of group.entries()){
          const chip=make("span","fan-chip");
          const face=make("b","fan-face",(name||"•").slice(0,2).toUpperCase());
          if(photo){
            const img=new Image();img.alt="";img.src="/profile-photo/"+photo+".jpg";
            img.onerror=()=>img.remove();face.append(img);
          }
          chip.append(face,make("small","",String(place+1)));
          chip.setAttribute("aria-label",String(place+1)+" · "+name+" · "+count);
          chip.title=(name||t("Глядач","Viewer"))+" · "+count; row.append(chip);
        }
        return row;
      }));
    }
    function rubies(){
      for(let i=0;i<5;i++){
        const ruby=art("heart");ruby.classList.add("ruby-rise","pulse-live");
        ruby.style.setProperty("--i",i);stage.parentElement.append(ruby);
        setTimeout(()=>ruby.remove(),4400);
      }
    }
    const like=make("button","ruby-tap");
    like.type="button";like.setAttribute("aria-label",t("Прихильність","Like"));like.append(art("heart"));
    let lastTap=-1500,lastRuby=0;
    like.onclick=()=>{if(performance.now()-lastTap>1250){lastTap=performance.now();rubies();postJson(endpoint,{kind:"ruby"},new AbortController().signal).catch(()=>{})}};stage.parentElement.append(like);
    let highest = 0, received = 0, hide, timer, request, gone = false, closed = false;
    let backoff = 0;
    const cadence = navigator.connection?.saveData ? 4800 : 2200;
    const active = () => !closed && !gone && !document.hidden && navigator.onLine !== false;
    const batch = [];
    // All cues use media time so buffering and seeking cannot shift the finale.
    function choreography(kind,player,layer){
      const ice=kind==="wolf";
      const storyBeats={
        orca:[[0,"depths"],[.25,"ascent"],[.5,"breach"],[.77,"aurora"]],
        irbis:[[0,"frost"],[.25,"storm"],[.5,"leap"],[.77,"starlight"]],
        stag:[[0,"buds"],[.25,"lake"],[.5,"dawn"],[.77,"leaves"]],
        dragon:[[0,"embers"],[.35,"ignition"],[.77,"ruby"]],
        panther:[[0,"rain"],[.39,"leap"],[.67,"neon"]],
        whale:[[0,"depths"],[.36,"breach"],[.7,"starlight"]],
        lion:[[0,"eclipse"],[.44,"roar"],[.72,"dawn"]]
      };
      const cues=storyBeats[kind]|| (ice?[[0,"lake"],[1.65,"shatter"],[3.35,"run"],[5.05,"portal"],[7.72,"aurora"]]:
        kind==="firebird"?[[0,"ice"],[3,"flight"],[5.9,"storm"],[8.5,"ignition"],[11,"dawn"]]:[[0,"flight"]]);
      const canvas=make("canvas","cinema-fx");
      canvas.setAttribute("aria-hidden","true");
      canvas.width=800;canvas.height=800;
      layer.append(canvas);
      const c=canvas.getContext("2d");
      if(!c)return ()=>{};
      const tau=2*Math.PI;
      const seed=i=>{const n=Math.sin(i*12.9898+78.233)*43758.5453;return n-Math.floor(n)};
      const particles=Array.from({length:60},(_,i)=>[seed(i*4)*800,seed(i*4+1)*800,seed(i*4+2),seed(i*4+3)*tau]);
      let previous=-1;
      function draw(){
        const t=player.currentTime;
        if(previous===t)return;
        previous=t;
        if(Number.isFinite(player.duration)){
          toast.style.setProperty("--veil",String(Math.min(1,Math.max(0,(player.duration-t)/.78))));
        }
        const scale=storyBeats[kind]?(player.duration||cinema[kind]):1;
        const [at,phase]=cues.filter(([time])=>time*scale<=t).pop()||cues[0];
        layer.dataset.cue=phase;
        const age=Math.max(0,t-at*scale);
        const cold=ice||kind==="orca"||kind==="irbis"||kind==="whale"||kind==="panther"||phase==="ice"||phase==="storm";
        const color=({orca:"84,255,237",irbis:"210,201,255",stag:"255,204,91",dragon:"255,63,87",lion:"255,203,82",whale:"79,213,255",panther:"188,107,255"})[kind]|| (cold?"112,241,255":"255,154,45");
        c.clearRect(0,0,800,800);
        c.globalCompositeOperation="lighter";
        if(["aurora","dawn","portal","ignition","ruby","neon","starlight","roar"].includes(phase)){
          for(let i=0;i<2;i++){
            const a=i?800:0,b=370+160*Math.sin(t*2+i);
            const g=c.createRadialGradient(a,b,0,a,b,285);
            g.addColorStop(0,"rgba("+color+",.46)");g.addColorStop(1,"rgba("+color+",0)");
            c.globalAlpha=Math.min(1,age*2);
            c.fillStyle=g;c.fillRect(a-285,b-285,570,570);
          }
        }
        if(kind==="orca"||kind==="irbis"||kind==="stag"){
          c.save();
          for(let i=1;i<=78;i++){
            const depth=.3+seed(i)*.8, wind=seed(i+23), offset=seed(i+74);
            const u=(t*depth*.19+offset)%1;
            let x=wind*900-50, y=800*u;
            if(kind==="orca"){
              const flight=(age*.53+offset*.5)%1;
              if(phase==="breach"||phase==="aurora"){
                x=400+(wind-.5)*(300+flight*910);
                y=675-4*flight*(1-flight)*445*depth;
              }else{ y=800-y; x+=24*Math.sin(t*1.5+i) }
            }else if(kind==="irbis"){
              x=(x+900+u*(phase==="leap"?450:170))%900-50;
            }else{
              if(phase!=="leaves")y=800-y;
              x+=50*Math.sin(i+t*depth);
            }
            c.globalAlpha=.58*Math.min(1,y/110,(800-y)/100)*(.65+.34*Math.cos(4*t+i));
            c.fillStyle="rgb("+color+")";
            c.beginPath();c.ellipse(x,y,depth*2,depth*(phase==="leaves"?8:kind==="irbis"?5:3),
              kind==="irbis"?-.65:t+i,0,tau);c.fill();
          }
          c.restore();
        }
        const impact=["shatter","ignition","storm","portal","breach","roar"].includes(phase)&&age<1.55;
        for(const [x,y,z,angle] of particles){
          const speed=40+95*z, r=1+z*3;
          const px=x+Math.sin(angle+t)*23,py=(y+(cold?1:-1)*t*speed+4000)%800;
          c.globalAlpha=(.38+.26*Math.sin(t*4+angle))*Math.min(1,py/100,(800-py)/100);
          c.fillStyle="rgb("+color+")";
          c.beginPath();c.arc(px,py,r*.64,0,tau);c.fill();
          if(impact){
            const f=age/1.55,dist=90+(1-(1-f)**(1.4+x/300))*(190+255*y/800);
            c.save();c.translate(400+dist*Math.cos(angle),420+dist*Math.sin(angle)+f*f*135);
            c.rotate(angle+age*(1+z));c.globalAlpha=Math.sin(Math.PI*f)*.85;
            c.fillStyle=cold?"#96e6ff":"#ffab45";
            c.beginPath();c.moveTo(-r*4,0);c.lineTo(r,-r);c.lineTo(r*3,r);c.lineTo(0,r*1.8);c.closePath();c.fill();
            c.fillStyle="#fff";c.beginPath();c.moveTo(-r*4,0);c.lineTo(r,-r);c.lineTo(0,r*.35);c.fill();c.restore();
          }
        }
      }
      const frame=setInterval(draw,40);
      player.addEventListener("seeked",draw);
      draw();
      return ()=>{clearInterval(frame);player.removeEventListener("seeked",draw);canvas.remove()};
    }
    let film,clearCues;
    function stopFilm(){
      if(!film)return;
      clearCues?.();clearCues=null;
      film.onended=film.onerror=film.ontimeupdate=film.onplaying=null;
      film.pause();
      film.removeAttribute("src");
      film.load();
      delete toast.dataset.story;
      toast.style.removeProperty("--veil");
      film=null;
    }
    function finishEffect(){
      clearTimeout(hide);
      hide=null;
      stopFilm();
      toast.replaceChildren();
      display();
    }
    function playStory(effect,kind,gift){
      const duration=cinema[kind];
      toast.dataset.story=kind;
      arrivals.replaceChildren();
      const player=film=make("video","firebird-film");
      player.muted=true;
      player.playsInline=true;
      player.disablePictureInPicture=true;
      player.setAttribute("aria-hidden","true");
      const skip=action("story-skip","",finishEffect);
      skip.setAttribute("aria-label",t("Пропустити подарунок","Skip gift"));
      const time=make("span","story-seconds",String(duration));
      skip.append(time,make("span","","×"));
      const sparks=make("div","story-sparks");
      sparks.setAttribute("aria-hidden","true");
      clearCues=choreography(kind,player,sparks);
      const sender=effect.querySelector("strong");
      sender.textContent=gift.name || (gift.mine?t("Ви","You"):t("Глядач","Viewer"));
      const level=gift.level || 0;
      const vip=level>=31;
      effect.dataset.tier=level>=46?"legend":level>=41?"diamond":vip?"gold":"regular";
      const byline=make("div","cinema-byline");
      sender.replaceWith(byline);
      byline.append(sender);
      if(level)byline.append(make("b","cinema-rank",(vip?"VIP  ":t("Рів. ","Lv. "))+level));
      if(vip){
        const crest=make("div","cinema-crest");
        crest.setAttribute("aria-hidden","true");
        crest.append(make("i","cinema-crown"));
        effect.firstElementChild.replaceWith(crest);
      }
      player.addEventListener("playing",()=>player.classList.add("on-air"),{once:true});
      player.ontimeupdate=()=>{
        if(!Number.isFinite(player.duration)||!player.duration)return;
        time.textContent=String(Math.min(Math.round(player.duration),Math.ceil(player.duration-player.currentTime)));
        effect.style.setProperty("--elapsed",(100*player.currentTime/player.duration)+"%");
      };
      player.onplaying=()=>{
        if(player!==film)return;
        clearTimeout(hide);
        hide=setTimeout(finishEffect,Math.max(0,(player.duration||duration)-player.currentTime)*1000+5000);
      };
      toast.replaceChildren(player,effect,sparks,skip);
      player.onended=finishEffect;
      player.onerror=()=>{
        if(film!==player)return;
        stopFilm();
        skip.remove();sparks.remove();
        effect.classList.add("story-still");
        clearTimeout(hide);
        hide=setTimeout(finishEffect,2400);
      };
      player.src=filmURL(kind);
      hide=setTimeout(finishEffect,19000);
      player.play().then(()=>{
        if(film===player)player.muted=sound.getAttribute("aria-pressed")!=="true";
      }).catch(()=>{if(film===player)player.onerror()});
    }
    new MutationObserver(()=>{
      if(film)film.muted=sound.getAttribute("aria-pressed")!=="true";
    }).observe(sound,{attributes:true,attributeFilter:["aria-pressed"]});
    function display() {
      if (!active() || !batch.length) return;
      const gift = batch.shift();
      const label = gift.mine ? t("Ви", "You") : gift.name || t("Глядач", "Viewer");
      const effect = make("div", "live-applause-pill");
      const symbol = art(gift.kind);
      for (let i=0; i<6; i++) symbol.append(document.createElement("i"));
      const name = make("strong", "", label);
      name.dir = "auto";
      effect.append(symbol, name, make("span", "", kinds[gift.kind][0]));
      if(cinema[gift.kind]){
        if(!matchMedia("(prefers-reduced-motion: reduce)").matches)return playStory(effect,gift.kind,gift);
        toast.replaceChildren(effect);
        hide=setTimeout(finishEffect,2400);
        return;
      }
      const burst=art(gift.kind);burst.classList.add("duel-burst");
      toast.replaceChildren(effect,burst);jewel(burst,gift.kind);playFx(gift.kind);
      if(gift.kind==="heart")rubies();
      hide=setTimeout(finishEffect,6100);
    }
    function enqueue(gift) {
      if (!active() || !Object.hasOwn(kinds, gift.kind)) return;
      if (gift.mine) batch.unshift(gift);
      else batch.push(gift);
      if (batch.length > 3) batch.splice(1, 1);
      if (!hide) display();
    }
    function schedule(delay) {
      clearTimeout(timer);
      if (active() && !request) timer = setTimeout(poll, delay);
    }
    async function poll() {
      if (!active() || request) return;
      const controller = request = new AbortController();
      const limit = setTimeout(() => controller.abort(), 6000);
      try {
        const response = await fetch(endpoint + "?after=" + highest, {
          cache:"no-store", signal:controller.signal, redirect:"error", headers:{Accept:"application/json"}
        });
        if (request !== controller || !active()) return;
        if ([401, 403, 404].includes(response.status)) return finish();
        if (!response.ok) throw Error();
        const data = await response.json();
        if (request !== controller || !active()) return;
        if (data.viewer !== stage.dataset.liveViewer) return finish();
        backoff = 0;
        update(data.battle);
        for(const card of document.querySelectorAll(".story-feature[data-story]:not([data-story=firebird])")){
          const available=data.films?.includes(card.dataset.story)===true;
          if(card.hidden===available)card.hidden=!available;
        }
        greet(data.entrances);
        if(data.ruby>lastRuby){lastRuby=data.ruby;rubies()}
        for (const gift of data.events) {
          if (gift.id <= highest) continue;
          highest = gift.id;
          if (gift.mine && gift.id <= received) continue;
          if (gift.mine) received = gift.id;
          enqueue(gift);
        }
      } catch {
        if (request === controller) backoff = Math.min(30000, (backoff || cadence) * 2);
      } finally {
        clearTimeout(limit);
        if (request === controller) { request = null; schedule(backoff || cadence); }
      }
    }
    function pause() {
      arrivals.replaceChildren();clearTimeout(arrivalTimer);
      clearTimeout(timer);
      request?.abort();
      request = null;
      clearTimeout(hide);
      hide = null;
      stopFilm();
      batch.length = 0;
      toast.replaceChildren();
    }
    function finish() {
      closed = true;clearInterval(ticker);update(null);
      pause();
      const section = document.querySelector(".live-free-gifts");
      if (section) section.textContent = t("Ефір більше недоступний.", "This live is no longer available.");
    }
    document.addEventListener("visibilitychange", () => document.hidden ? pause() : schedule(0));
    window.addEventListener("offline", pause);
    window.addEventListener("online", () => schedule(0));
    window.addEventListener("pagehide", () => { gone = true; pause(); });
    window.addEventListener("pageshow", e => { gone = false; if (e.persisted) schedule(0); });
    schedule(0);
    if(!document.hidden)postJson(endpoint,{kind:"enter"},new AbortController().signal).catch(()=>{});

    const tabs = document.querySelector(".broadcast-sheet .gift-tabs");
    if (!tabs) return; // Host receives animations without a send control.
    const dialog = tabs.closest("dialog");
    const tray = make("section", "live-free-gifts");
    const title = make("div","live-free-label");
    title.append(make("strong","",t("Безкоштовно", "Free")),
                 make("span","",t("Видно всім в ефірі", "Visible to the room")));
    const choices = make("div", "live-free-list");
    const status = make("div","live-free-status");
    status.setAttribute("role", "status");
    tray.append(title,pick, choices, status);
    tabs.before(tray);
    const walletButton=action("wallet-open",t("Гаманець","Wallet"),openWallet);
    title.lastChild.replaceWith(walletButton);
    const target=make("small","catalog-target",t("Каталог · лише для ведучого","Catalog · host only"));
    tabs.before(target);
    dialog.addEventListener("close",()=>teams[0].click());
    // Render a single frame per icon on first open, with no idle animation.
    const icons=new MutationObserver(()=>{
      if(!dialog.open)return;
      icons.disconnect();
      for(const node of choices.querySelectorAll(".live-charm"))jewel(node,node.dataset.kind,true);
    });
    icons.observe(dialog,{attributes:true,attributeFilter:["open"]});
    let busy = false, cooldown;
    function lock(value) {
      busy = value;
      for (const item of tray.querySelectorAll(".live-free-gift")) item.disabled = value;
    }
    for (const kind of Object.keys(kinds)) {
      const button = make("button", "live-free-gift");
      button.type = "button";
      button.dataset.kind = kind;
      const label = kinds[kind][0];
      button.setAttribute("aria-label", t("Надіслати безкоштовно · ", "Send for free · ") + label);
      button.append(art(kind), make("span","",label));
      button.onclick = async () => {
        if (busy || closed || !dialog.open || dialog.querySelector(".gift-review:not([hidden])")) return;
        lock(true);
        status.textContent = t("Надсилаємо…", "Sending…");
        let wait = 0;
        const controller = new AbortController();
        const deadline = setTimeout(() => controller.abort(), 8500);
        try {
          const nonce = crypto.randomUUID();
          const result = await postJson(endpoint, {kind, nonce, side, round:current?.round}, controller.signal);
          if (closed) return;
          if (!result.ok) throw Error();
          if (dialog.open && !dialog.querySelector(".gift-review:not([hidden])")) dialog.close();
          if (result.id > received) {
            received = result.id;
            enqueue({kind, mine:true, name:result.name, level:result.level});
          }
          wait = 4000;
          status.textContent = t("Подарунок надіслано", "Gift sent");
        } catch (err) {
          if ([401, 404].includes(err.status)) return finish();
          if (err.status === 429) wait = 4000;
          status.textContent = wait ? t("Зачекай перед наступним подарунком.", "Please wait before sending again.") :
            t("Не вдалося надіслати. Спробуй ще раз.", "Could not send. Please try again.");
        } finally {
          clearTimeout(deadline);
          clearTimeout(cooldown);
          if (wait) cooldown = setTimeout(() => { lock(false); status.textContent = ""; }, wait);
          else lock(false);
        }
      };
      if(cinema[kind]){
        button.replaceChildren(make("span","",t("Надіслати","Send")));
        const preview=action("story-preview",t("Перегляд","Preview"),()=>{
          const box=panel(label,"story-dialog");
          const player=make("video","story-sample");
          player.src=filmURL(kind);
          player.controls=true;
          player.playsInline=true;
          player.muted=true;
          box.append(player);
          box.onclose=()=>{player.pause();player.removeAttribute("src");player.load();box.remove()};
          box.showModal();
          player.play().catch(()=>{});
        });
        const feature=make("div","story-feature");
        feature.dataset.story=kind;
        feature.hidden=kind!=="firebird";
        const headline=make("div","story-heading");
        headline.append(make("small","",t("КІНОПОДАРУНОК  ·  "+cinema[kind]+" С","CINEMA GIFT  ·  "+cinema[kind]+" S")),make("strong","",label));
        feature.append(headline,preview,button);
        // Only decode a cover when the viewer opens gifts. Keep it in memory.
        let source;
        function releaseCover(){
          if(!source)return;
          source.onloadedmetadata=source.onseeked=source.onerror=null;
          source.removeAttribute("src");source.load();source=null;
        }
        const coverWatcher=new IntersectionObserver(([entry])=>{
          if(!entry.isIntersecting)return releaseCover();
          if(feature.hidden||!dialog.open||closed)return releaseCover();
          if(source||navigator.connection?.saveData)return;
          const clip=source=make("video","");
          clip.muted=true;clip.playsInline=true;clip.preload="auto";
          clip.onerror=releaseCover;
          clip.onloadedmetadata=()=>{
            if(Number.isFinite(clip.duration))headline.firstChild.textContent=t("КІНОПОДАРУНОК  ·  "+Math.round(clip.duration)+" С","CINEMA GIFT  ·  "+Math.round(clip.duration)+" S");
            const pos=({orca:.62,irbis:.62,stag:.62,dragon:.90,panther:.80,whale:.40,lion:.62})[kind]||.65;
            clip.currentTime=Math.min(9.5,clip.duration*pos)};
          clip.onseeked=()=>{
            if(!clip.videoWidth||!clip.videoHeight)return releaseCover();
            const canvas=make("canvas","story-cover");
            canvas.width=clip.videoWidth;canvas.height=clip.videoHeight;
            canvas.setAttribute("aria-hidden","true");
            canvas.getContext("2d").drawImage(clip,0,0);
            feature.prepend(canvas);coverWatcher.disconnect();releaseCover();
          };
          clip.src=filmURL(kind);
        },{root:dialog,rootMargin:"60px"});
        coverWatcher.observe(feature);
        dialog.addEventListener("close",releaseCover);
        choices.after(feature);
      }else choices.append(button);
    }
  }
})();
