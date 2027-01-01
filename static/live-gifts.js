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
  // Availability can change after a viewer has joined. Always recognise incoming films.
  {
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
  // Each miniature owns its paint server, including when two sheets coexist.
  function filmArt(kind) {
    const node=(tag,attrs,parent)=>{
      const part=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const [key,value] of Object.entries(attrs))part.setAttribute(key,value);
      parent?.append(part);
      return part;
    };
    const svg=node("svg",{viewBox:"0 0 64 64",width:48,height:48,"aria-hidden":"true",focusable:"false",class:"film-art"});
    const id="orysa-film-"+crypto.getRandomValues(new Uint32Array(2)).join("-");
    const gem=(light,body,shadow)=>{
      const ramp=node("linearGradient",{id,x1:"25%",y1:"0%",x2:"69%",y2:"100%"},node("defs",{},svg));
      [light,body,shadow].forEach((color,i)=>node("stop",{offset:i/2,"stop-color":color},ramp));
      return "url(#"+id+")";
    };
    const path=(fill,d,pair=false)=>{
      node("path",{fill,d},svg);
      if(pair)node("path",{fill,d,transform:"translate(64 0) scale(-1 1)"},svg);
    };
    const white="#fffdf1",ink="#151128";
    const star=(x,y,color=white)=>node("path",{fill:color,transform:"translate("+x+" "+y+")",d:"M0-5 1.4-1.3 5 0 1.4 1.3 0 5-1.4 1.3-5 0-1.4-1.3Z"},svg);
    if(kind==="firebird"){
      path(gem("#fffaa1","#ff7936","#de135f"),"M33 38 21 58 24 44 15 49 23 36 7 34 17 30 3 21 14 22 2 5 25 19 33 31Z",true);
      path("#ffcd34","M3 6 24 23 30 34 16 25Z M9 33 25 33 18 36Z",true);
      path("#ff4552","M4 21 26 30 14 28Z M15 49 26 34 29 37Z",true);
      path("#ffdd4f","M24 29 32 19 28 8 35 13 43 14 35 19 40 29 32 62Z");
      path(white,"M28 8 37 15 33 17Z M27 28 32 31 37 28 32 44Z");
      path("#ff7538","M32 44 38 33 32 62Z");
      star(46,6);
    }else if(kind==="stag"){
      path("#ffca70","M28 34 21 25 9 22 2 12 12 19 10 5 16 20 22 21 19 3 25 13 25 22 32 30Z",true);
      path(white,"M3 13 16 21 10 21Z M20 4 25 14 23 15Z",true);
      path(gem("#fffbb9","#f9a346","#a44a38"),"M32 24 43 30 61 26 53 37 45 38 39 56 32 62 25 56 19 38 11 37 3 26 21 30Z");
      path("#87322d","M8 29 22 33 18 36Z M20 37 28 39 27 45Z",true);
      path(ink,"M20 37 27 39 26 42 23 41Z M27 53 32 54 37 53 32 59Z");
      path(ink,"M44 37 37 39 38 42 41 41Z");
      path(white,"M27 30 32 26 37 30 32 48Z");
      star(32,16,"#ffea8a");
    }else if(kind==="whale"){
      path(gem("#88fbff","#349bf9","#5442dc"),"M2 31Q5 18 22 19C39 19 42 36 51 32Q45 20 49 15L55 23Q58 16 63 15L59 30Q54 48 31 50Q5 51 2 31Z");
      path("#b0eeff","M3 34Q19 44 43 37L58 32Q46 55 17 48Z");
      path("#6374e6","M3 34 16 40 29 38 20 48Z M42 37 54 31 50 23Z");
      path("#54dfff","M5 26 19 20 33 24 15 25Z M24 37 41 42 46 57 34 53Z");
      path("#3361b6","M24 37 36 47 46 57 35 54Z");
      path(ink,"M13 30 17 29 19 32 16 35 13 34Z");
      path(white,"M15 30H17V32H15Z M20 17Q16 5 8 9Q16 1 20 17 M22 17Q24 1 33 7Q26 7 22 17");
      star(39,13);
    }else if(kind==="orca"){
      path(gem("#9affed","#16daca","#3166db"),"M2 39Q17 56 40 44L57 32 51 45 62 41Q37 70 8 52L17 51Z");
      path("#b4faff","M4 41 21 51 11 50Z M26 52 46 47 39 52Z");
      path("#182245","M5 33Q9 19 30 17L39 4 39 19Q51 22 54 34L63 29 60 38 52 40 48 46 44 40Q36 33 32 36L35 47 23 40Q10 41 5 33Z");
      path(white,"M5 33 16 35 27 30 37 32 44 28 51 36 38 34 30 36 23 40Q11 41 5 33 M15 27Q23 20 28 23Q22 30 15 27");
      path("#97fff6","M6 29Q12 19 30 17L38 6 32 20 19 22Z M46 23 55 34 61 31 54 37Z");
      path("#13203b","M22 35 30 33 35 47 27 42Z");
      star(9,16);
    }else if(kind==="dragon"){
      path(gem("#ffb189","#ff3350","#8a0d54"),"M8 60 16 45 4 49 14 34 2 36 15 23 5 14 23 16 26 3 36 17 46 15 42 23 60 34 54 42 39 38 28 41 42 44 53 45 45 51 29 48 23 59Z");
      path("#ffce67","M16 21 3 5 32 20Z M25 14 28 2 33 16Z M13 32 3 35 16 24Z M17 44 6 48 18 35Z");
      path("#b00c49","M16 21 31 20 25 25Z M23 35 34 37 18 47 12 60Z M37 30 42 24 58 35Z");
      path(ink,"M25 23 39 25 34 31Z M50 33 56 35 53 37Z");
      path(white,"M29 25 37 26 34 28Z M44 39 49 40 46 44Z");
      path("#ff8e28","M52 45 60 50 62 60 55 55 48 54Z");
      star(54,14,"#ffe589");
    }else if(["wolf","lion","irbis","panther"].includes(kind)){
      const wolf=kind==="wolf",lion=kind==="lion",snow=kind==="irbis";
      if(lion){
        path(gem("#ffef8f","#ff962a","#bc3315"),"M32 1 47 8 57 7 55 16 63 28 57 44 59 51 47 51 32 63 17 51 5 51 7 44 1 28 9 16 7 7 17 8Z");
        path("#ba4122","M3 28 18 16 11 37 18 51Z M19 42 32 61 22 56Z",true);
        path("#ffda56","M7 10 23 12 15 19Z M2 28 10 18 9 30Z",true);
      }
      const fur=wolf?gem("#d5ffff","#53cbff","#4341b3"):lion?"#ffbf43":snow?gem("#fffaff","#c3c5ff","#7d6bcd"):gem("#cf96ff","#5336a1","#120e38");
      path(fur,wolf?"M32 14 43 16 59 3 55 31 61 41 46 50 32 61 18 50 3 41 9 31 5 3 21 16Z":lion?"M32 9 41 15 51 15 48 28 51 37 40 51 32 55 24 51 13 37 16 28 13 15 23 15Z":"M32 12 44 15Q62 1 58 25L54 30 58 39 43 51 39 57 25 57 21 51 6 39 10 30 6 25Q2 1 20 15Z");
      const dark=wolf?"#23519e":lion?"#b14c12":snow?"#46426b":"#201447";
      path(dark,wolf?"M9 10 20 19 13 24Z M8 40 22 29 15 45Z":lion?"M16 17 22 18 18 24Z M16 29 23 36 19 43Z":"M10 14 19 19 12 25Z M8 39 18 31 15 42Z",true);
      path(wolf?"#ecffff":lion?"#ffe288":snow?"#fff":"#8463dd","M15 28 23 18 29 37 21 33Z M32 15 26 18 32 36Z",true);
      if(snow)path(dark,"M25 16 29 17 28 22 24 20Z M17 23 20 21 21 25 18 26Z M12 35 16 35 15 39 12 38Z M17 42 20 41 21 45 18 45Z",true);
      path(ink,"M15 27 27 31 28 36 21 35Z",true);
      path(wolf?"#9affff":lion?"#fff9c3":snow?"#7cfaff":"#70ffcf","M19 30 26 32 26 34 22 33Z",true);
      path(wolf||lion||snow?white:"#514383","M30 34 20 44 26 51 32 54 38 51 44 44 34 34Z");
      path(lion?"#612522":ink,"M25 40 32 39 39 40 33 46 38 49 32 48 26 49 31 46Z");
      path(snow?"#ff98b8":"#a69bef","M28 41 36 41 32 43Z");
      if(!lion)star(47,6,wolf?"#bffcff":"#ffe9fd");
    }
    return svg;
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
  function effects(button, update){
    let ac,master,meter,blocked=false,unlocked=false;
    let wanted=true;
    const key="orysa:gift-sound:"+stage.dataset.liveViewer;
    try{wanted=localStorage.getItem(key)!=="off";}catch{}
    function paint(){
      const on=wanted&&!blocked;
      button.textContent=on?t("Звук ✓","Sound ✓"):wanted?t("Увімкнути звук","Enable sound"):t("Без звуку","Sound off");
      button.setAttribute("aria-pressed",String(on));
    }
    function prime(){
      if(!wanted||document.hidden)return;
      try{
        const AC=window.AudioContext||window.webkitAudioContext;
        if(!ac&&AC){
          ac=new AC();master=ac.createGain();master.gain.value=0;
          meter=ac.createAnalyser();meter.fftSize=512;
          master.connect(meter);meter.connect(ac.destination);
        }
        if(ac){
          master.gain.value=.23;
          ac.resume().then(()=>{
            if(!wanted || document.hidden) return suspend();
            unlocked=ac.state==="running";
            blocked=!unlocked;
            paint();
          }).catch(()=>{if(wanted&&!document.hidden){blocked=true;paint();}});
        }
      }catch{}
    }
    function gesture(event){
      if(!event.isTrusted||button.contains(event.target)||!wanted)return;
      prime();
      if(blocked){blocked=false;paint();update(true);}
    }
    // The first room interaction unlocks queued gift audio. Explicit silence
    // survives the next room on this account.
    document.addEventListener("click",gesture,true);
    button.onclick=()=>{
      if(wanted&&blocked){blocked=false;prime();}
      else{
        wanted=!wanted;
        blocked=false;
        if(wanted)prime();
        else if(master)master.gain.value=0;
        try{localStorage.setItem(key,wanted?"on":"off");}catch{}
      }
      paint();
      update(wanted);
    };
    function suspend(){if(master)master.gain.value=0;ac?.suspend().catch(()=>{});}
    document.addEventListener("visibilitychange",()=>{
      if(document.hidden)suspend();else if(wanted&&unlocked)prime();
    });
    window.addEventListener("pagehide",suspend);
    window.addEventListener("pageshow",event=>{
      if(event.persisted && wanted && unlocked && !document.hidden) prime();
    });
    paint();
    const play=kind=>{
      if(!wanted||!ac||!master.gain.value||ac.state!=="running")return;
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
    play.wanted=()=>wanted;
    play.prime=prime;
    play.blocked=()=>{if(wanted){blocked=true;paint();}};
    return play;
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
      if(!node.isConnected||document.hidden)return;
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
    const playFx=effects(sound,enabled=>{
      const player=film;
      if(!player)return;
      player.muted=!enabled;
      if(enabled)player.play().catch(()=>{if(film===player){player.muted=true;player.play().catch(()=>{});playFx.blocked();}});
    });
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
    let ticker;
    function update(d){
      winner(d);
      current=d;board.hidden=!d||(!d.round&&!d.host);fans.hidden=!d?.round;
      clearInterval(ticker);
      if(!d){pick.hidden=true;return}
      until=performance.now()+d.left;tick();
      if (d.left > 0) ticker=setInterval(()=>{
        tick();
        if (performance.now()>=until) clearInterval(ticker);
      },300);
      const [a,b]=d.scores;
      bar.hidden=!d.round;
      bar.style.setProperty("--ratio",(a+b?Math.max(8,Math.min(92,100*a/(a+b))):50)+"%");
      totals.forEach((v,i)=>{
        if(v.textContent===String(d.scores[i]))return;
        if(v.textContent)window.orysaMotion?.cue(v,[{scale:'1'},{scale:'1.18',offset:.38},{scale:'1'}],"celebration");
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
    let highest = 0, since = 0, hide, timer, request, gone = false, closed = false;
    const pendingPosts = new Set();
    const interrupted = new Map();
    let playingGift = null, replayUntil = 0, revalidate = false;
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
      const resolution=Math.min(800,Math.max(400,Math.ceil(innerWidth*1.35)));
      canvas.width=canvas.height=resolution;
      layer.append(canvas);
      const c=canvas.getContext("2d");
      if(!c)return ()=>{};
      c.setTransform(resolution/800,0,0,resolution/800,0,0);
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
      // Schedule extra particles only when a decoded frame changes. Smaller
      // backing raster on mobile saves GPU uploads while preserving the scene.
      let frame, timer;
      const loop=()=>{
        if(!player.isConnected)return;
        draw();
        if(player.requestVideoFrameCallback)frame=player.requestVideoFrameCallback(loop);
        else timer=setTimeout(loop,40);
      };
      timer=setTimeout(loop,40);
      player.addEventListener("seeked",draw);
      draw();
      return ()=>{clearTimeout(timer);if(frame!==undefined)player.cancelVideoFrameCallback?.(frame);player.removeEventListener("seeked",draw);canvas.remove()};
    }
    let film,clearCues;
    function stopFilm(){
      if(!film)return;
      clearCues?.();clearCues=null;
      film.onended=film.onerror=film.ontimeupdate=film.onplaying=film.onpause=film.onloadedmetadata=null;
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
      playingGift=null;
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
      // A film can take longer to buffer than its running time. Only expire
      // stalled playback. A retry replaces the element so stale events from
      // a failed network request cannot complete the next gift.
      let lastTime = gift.position || 0, fallbackPlayed=false;
      function arm() {
        clearTimeout(hide);
        hide=setTimeout(recover,25000);
      }
      function recover(){
        if(film!==player)return;
        clearTimeout(hide);
        stopFilm();
        if(!gift.retried){
          gift.retried=true;
          gift.position=lastTime;
          hide=setTimeout(()=>{
            hide=null;
            if(active() && playingGift===gift) display(gift);
          },650);
          return;
        }
        toast.replaceChildren(effect);
        effect.classList.add("story-still");
        hide=setTimeout(finishEffect,2400);
      }
      player.onloadedmetadata=()=>{
        if(gift.position && gift.position<player.duration)player.currentTime=gift.position;
      };
      player.ontimeupdate=()=>{
        if(film!==player || !Number.isFinite(player.duration)||!player.duration)return;
        if(player.currentTime>lastTime){
          lastTime=gift.position=player.currentTime;
          arm();
        }
        if(!fallbackPlayed && player.currentTime>=1.5 && playFx.wanted() && !player.muted &&
           (player.audioTracks?.length===0 || player.webkitAudioDecodedByteCount===0)){
          fallbackPlayed=true;
          playFx(({dragon:"comet",firebird:"comet",wolf:"wave",orca:"wave",whale:"wave",irbis:"bloom",panther:"comet",lion:"heart",stag:"bloom"})[kind]||"bloom");
        }
        time.textContent=String(Math.min(Math.round(player.duration),Math.ceil(player.duration-player.currentTime)));
        effect.style.setProperty("--elapsed",(100*player.currentTime/player.duration)+"%");
      };
      player.onplaying=()=>player.classList.add("on-air");
      // If autoplay with sound is refused, preserve the live video and
      // continue this gift silently. Never force an unmute after play().
      function mutedPlay(){
        if(film!==player || player.ended || !active())return;
        player.muted=true;
        player.play().catch(recover);
      }
      player.onpause=()=>{
        if(film===player&&!player.muted&&!player.ended&&active()){
          playFx.blocked();
          mutedPlay();
        }
      };
      toast.replaceChildren(player,effect,sparks,skip);
      player.onended=finishEffect;
      player.onerror=recover;
      player.preload="auto";
      player.muted=!playFx.wanted();
      player.src=filmURL(kind);
      arm();
      player.play().catch(e=>{
        if(e.name==="NotAllowedError" && !player.muted){playFx.blocked();mutedPlay();}
        else recover();
      });
    }
    function display(retry) {
      if (!active() || revalidate || hide || (!retry && !batch.length)) return;
      const gift = playingGift = retry || batch.shift();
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
      if (closed || !Object.hasOwn(kinds, gift.kind)) return;
      if(cinema[gift.kind] || gift.mine){
        // Free reactions must never evict a film, even during a burst.
        const at=batch.findIndex(item=>!cinema[item.kind]);
        batch.splice(at<0?batch.length:at,0,gift);
      }else if(active()){
        batch.push(gift);
      }
      if(batch.length>4)batch.pop();
      display();
    }
    function schedule(delay) {
      clearTimeout(timer);
      if (active() && !request) timer = setTimeout(poll, delay);
    }
    async function poll() {
      if (!active() || request) return;
      const controller = request = new AbortController();
      let drain = false;
      const limit = setTimeout(() => controller.abort(), 6000);
      try {
        const response = await fetch(endpoint + "?after=" + highest + (since ? "&since_ms="+since : ""), {
          cache:"no-store", signal:controller.signal, redirect:"error", headers:{Accept:"application/json"}
        });
        if (request !== controller || !active()) return;
        if ([401, 403, 404].includes(response.status)) return finish();
        if (!response.ok) throw Error();
        const data = await response.json();
        if (request !== controller || !active()) return;
        if (data.viewer !== stage.dataset.liveViewer) return finish();
        backoff = 0;
        if(!since && Number.isSafeInteger(data.server_ms))since=data.server_ms;
        revalidate=false;
        drain=data.events.length===6;
        update(data.battle);
        for(const card of document.querySelectorAll(".live-free-gift[data-story]")){
          const available=card.dataset.story==="firebird"
            ? data.firebird ?? (stage.dataset.firebird==="1")
            : data.films?.includes(card.dataset.story)===true;
          if (card.hidden === available) card.hidden = !available;
          if (!available && card.getAttribute("aria-pressed")==="true")
            card.closest("dialog").dispatchEvent(new Event("orysa:reset-free"));
        }
        greet(data.entrances);
        if(data.ruby>lastRuby){lastRuby=data.ruby;rubies()}
        for (const gift of data.events) {
          if (gift.id <= highest) continue;
          highest = gift.id;
          if (interrupted.has(gift.id)) {
            gift.position=interrupted.get(gift.id);
            interrupted.delete(gift.id);
          } else if (gift.id<=replayUntil || pendingPosts.has(gift.id))continue;
          enqueue(gift);
        }
        if(!drain || highest>=replayUntil){
          replayUntil=0;
          interrupted.clear();
        }
        for(const id of pendingPosts)if(id<=highest)pendingPosts.delete(id);
        display();
      } catch {
        if (request === controller) backoff = Math.min(30000, (backoff || cadence) * 2);
      } finally {
        clearTimeout(limit);
        if (request === controller) { request = null; schedule(backoff || (drain ? 100 : cadence)); }
      }
    }
    function pause() {
      clearInterval(ticker);
      arrivals.replaceChildren();clearTimeout(arrivalTimer);
      clearTimeout(timer);
      request?.abort();
      request = null;
      clearTimeout(hide);
      hide = null;
      // Ask the server to re-authorize interrupted films (viewer, room,
      // blocks and private names) instead of playing cached sender data.
      revalidate=true;
      if(!closed){
        for(const gift of [playingGift,...batch]){
          if(!gift || !cinema[gift.kind] || !gift.id)continue;
          replayUntil=Math.max(replayUntil,highest);
          interrupted.set(gift.id,gift.position||0);
          highest=Math.min(highest,gift.id-1);
        }
      }else{
        pendingPosts.clear();
        interrupted.clear();
      }
      playingGift=null;
      stopFilm();
      batch.length = 0;
      toast.replaceChildren();
    }
    function finish() {
      closed = true;clearInterval(ticker);update(null);
      pause();
      const section = document.querySelector(".live-free-gifts");
      if(section){
        section.closest("dialog")?.dispatchEvent(new Event("orysa:reset-free"));
        document.querySelector(".gift-shelf .live-free-list")?.remove();
        section.textContent=t("Ефір більше недоступний.","This live is no longer available.");
      }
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
    const shelf=dialog.querySelector(".gift-shelf");
    if (!shelf) return;
    const tray=make("section","live-free-gifts");
    const choices=make("div","live-free-list");
    shelf.prepend(choices);
    const status=make("div","live-free-status");
    status.setAttribute("role","status");
    const footer=make("div","free-review");
    const title=make("strong","free-choice-name");
    const walletButton=action("wallet-open",t("Гаманець","Wallet"),openWallet);
    const header=dialog.querySelector(".sheet-head");
    header.lastElementChild.before(walletButton);
    const preview=action("film-preview",t("Перегляд","Preview"),()=>{
      if (!chosen || !cinema[chosen.dataset.kind]) return;
      const kind=chosen.dataset.kind;
      const box=panel(kinds[kind][0],"story-dialog");
      const player=make("video","story-sample");
      player.controls=true;
      player.playsInline=true;
      player.muted=!playFx.wanted();
      playFx.prime();
      box.append(player);
      box.onclose=()=>{player.pause();player.removeAttribute("src");player.load();box.remove()};
      box.showModal();
      player.src=filmURL(kind);
      player.play().catch(()=>{player.muted=true;player.play().catch(()=>{});});
    });
    const sendGift=action("free-submit",t("Надіслати","Send"),sendChoice);
    footer.append(title,preview,sendGift);
    footer.hidden=true;
    tray.append(footer,status);
    dialog.append(tray);
    shelf.before(pick);
    let chosen=null, sending=false, lockedUntil=0, filmUntil=0, cooldown;
    function reset(){
      if (chosen) chosen.setAttribute("aria-pressed","false");
      chosen=null;
      footer.hidden=true;
      clearTimeout(cooldown);
      status.textContent="";
    }
    dialog.addEventListener("orysa:reset-free",reset);
    dialog.addEventListener("close",()=>{reset();teams[0].click()});
    function refresh(){
      clearTimeout(cooldown);
      if (!chosen) return;
      const until=cinema[chosen.dataset.kind]?Math.max(filmUntil,lockedUntil):lockedUntil;
      const seconds=Math.ceil((until-Date.now())/1000);
      sendGift.disabled=sending || seconds>0;
      sendGift.textContent=sending?t("Надсилаємо…","Sending…"):seconds>0
        ?t("Через "+seconds+" с","In "+seconds+" s"):t("Надіслати","Send");
      if(seconds>0 && !sending) cooldown=setTimeout(refresh,Math.min(1000,until-Date.now()+5));
    }
    async function sendChoice(){
      if (!chosen || chosen.hidden || sending || closed || !dialog.open ||
          dialog.dataset.paidSending || dialog.dataset.catalog==="wardrobe" || sendGift.disabled) return;
      const kind=chosen.dataset.kind;
      const isFilm=!!cinema[kind];
      sending=true;
      dialog.dataset.freeSending="1";
      refresh();
      const controller=new AbortController();
      const deadline=setTimeout(()=>controller.abort(),8500);
      try {
        const nonce=crypto.randomUUID();
        const result=await postJson(endpoint,{kind,nonce,side,round:current?.round},controller.signal);
        if (closed) return;
        if (!result.ok) throw Error();
        lockedUntil=Date.now()+4000;
        if(isFilm) filmUntil=Date.now()+30000;
        if(dialog.open)dialog.close();
        if(active() && !revalidate && result.id>highest && !pendingPosts.has(result.id)){
          pendingPosts.add(result.id);
          enqueue({id:result.id,kind,mine:true,name:result.name,level:result.level});
        }
      }catch(err){
        if ([401,404].includes(err.status)) return finish();
        if (err.status===429) {
          const until=Date.now()+1000*Math.min(60,Math.max(1,Number(err.retryAfter)||4));
          if(isFilm)filmUntil=until;
          else lockedUntil=until;
        } else if (dialog.open) {
          status.textContent=t("Не вдалося надіслати. Спробуй ще раз.","Could not send. Please try again.");
        }
      }finally{
        clearTimeout(deadline);
        sending=false;
        delete dialog.dataset.freeSending;
        refresh();
      }
    }
    for(const kind of Object.keys(kinds)){
      const label=kinds[kind][0], duration=cinema[kind];
      const tile=action("live-free-gift","",()=>{
        if(sending || closed || tile.hidden || dialog.dataset.paidSending)return;
        dialog.dispatchEvent(new Event("orysa:free-selected"));
        reset();
        chosen=tile;
        tile.setAttribute("aria-pressed","true");
        title.textContent=label+(duration?" · "+duration+t(" с"," s"):"");
        preview.hidden=!duration;
        footer.hidden=false;
        refresh();
        tile.scrollIntoView({block:"nearest"});
      });
      tile.dataset.kind=kind;
      tile.setAttribute("aria-pressed","false");
      tile.setAttribute("aria-label",label+t(" · Безкоштовно"," · Free"));
      if(duration){
        tile.dataset.story=kind;
        tile.hidden=kind!=="firebird"||stage.dataset.firebird!=="1";
        tile.append(filmArt(kind));
      }else tile.append(art(kind));
      tile.append(make("span","gift-label",label),make("small","",t("Безкоштовно","Free")));
      choices.append(tile);
    }
  }
})();
