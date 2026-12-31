// Catalog and presentation shared by private playback and the live chat bar.
// The device's own Now Playing surface decides how it displays the artwork.
(() => {
  "use strict";
  const stations=JSON.parse(document.querySelector('meta[name="orysa-stations"]').content);
  const keys=Object.keys(stations);
  const isLive=id=>Object.hasOwn(stations,id);
  const step=(id,direction)=>{
    const shared=keys.filter(k=>!stations[k].personal);
    return shared[(shared.indexOf(id)+direction+shared.length)%shared.length];
  };
  const colors={
    dusk:{color:"#ffae71",accent:"#ff8bc3"},
    bloom:{color:"#ff8dbf",accent:"#ffc178"},
    tide:{color:"#51e1d0",accent:"#6bb6ff"}
  };
  function tint(node,id){
    const theme=stations[id]||colors[id]||stations.midnight;
    node.style.setProperty("--radio-color",theme.color);
    node.style.setProperty("--radio-accent",theme.accent);
  }
  function credit(node,id){
    node.replaceChildren();
    const entry=stations[id];
    node.hidden=!entry?.credit;
    if(node.hidden)return;
    const author=document.createElement("a");
    author.href=entry.site;
    author.textContent=entry.credit+" – "+entry.name;
    const license=document.createElement("a");
    license.href="https://creativecommons.org/licenses/by/"+entry.license+"/";
    license.textContent="CC BY "+entry.license;
    for(const link of [author,license]){
      link.rel="noopener noreferrer";link.target="_blank";
    }
    node.append(author," · ",license);
  }
  function swipe(node,move){
    let start=null, blockUntil=0;
    node.addEventListener("pointerdown",e=>{
      blockUntil=0;
      if(!e.isPrimary||e.button!==0){start=null;return;}
      start={x:e.clientX,y:e.clientY,id:e.pointerId};
    });
    node.addEventListener("dragstart",e=>e.preventDefault());
    node.addEventListener("pointercancel",()=>{start=null;});
    node.addEventListener("pointerup",e=>{
      if(!start||e.pointerId!==start.id)return;
      const x=e.clientX-start.x,y=e.clientY-start.y;
      start=null;
      if(Math.abs(x)<36||Math.abs(x)<Math.abs(y)*1.5)return;
      blockUntil=performance.now()+350;
      move(x<0?1:-1);
    });
    node.addEventListener("click",e=>{
      if(e.detail&&performance.now()<blockUntil){
        e.preventDefault();
        e.stopImmediatePropagation();
      }
      blockUntil=0;
    },true);
  }
  // A small in-memory cover for the system player. Never request artwork
  // from an arbitrary URL supplied by a station.
  function artwork(id){
    const canvas=document.createElement("canvas");
    canvas.height=canvas.width=256;
    const ctx=canvas.getContext("2d");
    if(!ctx)return [];
    const {color,accent}=stations[id];
    const bg=ctx.createLinearGradient(0,0,230,250);
    bg.addColorStop(0,accent);bg.addColorStop(.56,color);bg.addColorStop(1,"#19132f");
    ctx.fillStyle=bg;ctx.fillRect(0,0,256,256);
    ctx.strokeStyle="#ffffff70";ctx.lineWidth=1.5;
    const variant=Math.max(0,keys.indexOf(id));
    for(let i=0;i<11;i++){
      ctx.beginPath();ctx.arc(128+94*Math.cos(variant*2.4),128+94*Math.sin(variant*2.4),24+i*15,0,Math.PI*2);ctx.stroke();
    }
    ctx.lineWidth=13;ctx.lineCap="round";ctx.strokeStyle="#100d1e";
        const patterns=[[16,34,57,73,57,34,16],[60,30,14,30,60,30,14],[12,22,32,42,52,62,72],[25,58,25,12,25,58,25],
      [14,70,18,50,18,70,14],[65,53,42,30,20,14,8],[12,24,68,68,68,24,12],[28,47,65,14,65,47,28]];
    ctx.lineWidth=17;
    patterns[variant%patterns.length].forEach((h,i)=>{
      ctx.beginPath();ctx.moveTo(56+i*24,128-h);ctx.lineTo(56+i*24,128+h);ctx.stroke();
    });
    return [{src:canvas.toDataURL("image/png"),sizes:"256x256",type:"image/png"}];
  }
  const sky=document.createElement("div");
  sky.className="radio-sky";
  sky.setAttribute("aria-hidden","true");
  sky.hidden=true;
  sky.append(document.createElement("i"));
  document.body.append(sky);
  // Two light ribbons share a single audio envelope. Keep the last frame's
  // palette on a rapid retune, including while the next stream buffers.
  const ribbon=document.createElement("canvas");
  sky.append(ribbon);
  const ink=ribbon.getContext("2d");
  const still=matchMedia("(prefers-reduced-motion: reduce)");
  let frameId=0,phase=0,prev=0,pulse=0,from=[],to=[],shown=[],start=0,velocity=1;
  const rgb=hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
  const lightStyles=new Set(["silk","aurora","infinity","spectrum","wings"]);
  const styles=["classic","thread","dots",...lightStyles];
  const styleKey="orysa:eq:"+document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  let style="classic";
  try{
    const value=localStorage.getItem(styleKey);
    if(styles.includes(value))style=value;
    else if(value==="bars")localStorage.setItem(styleKey,style);
  }catch{}
  sky.dataset.eq=style;
  function equalizer(value){
    if(styles.includes(value)&&style!==value){
      style=sky.dataset.eq=value;
      try{localStorage.setItem(styleKey,value);}catch{}
      if(!sky.hidden&&!frameId&&to.length)frameId=requestAnimationFrame(paintWave);
    }
    return style;
  }
  // Fit the artwork below the system icons. With no exposed safe area the
  // entire drawing fits inside the same 12px overlay as the compact modes.
  const levels=new Float32Array(72);
  let hasSpectrum=false;
  function drawLight(w,inset,beat,d){
    const island=inset>=46&&w>=350;
    const center=w/2, height=island?11:5;
    const cy=island?inset-2:inset+6;
    const t=phase*1.65;
    const breath=still.matches?0:Math.sin(t);
    ink.save();
    ink.translate(center,cy);
    // Bend the ribbons down before they reach the clock and battery.
    const tuck=x=>{
      if(!island)return 0;
      const u=Math.min(1,Math.max(0,(Math.abs(x)-center+119)/39));
      return u*u*(3-2*u);
    };
    ink.lineJoin="round";
    ink.lineCap="round";
    const gradient=(radius,colors)=>{
      const g=ink.createLinearGradient(-radius,0,radius,0);
      colors.forEach((c,i)=>g.addColorStop(i/(colors.length-1),c));
      return g;
    };
    if(style==="silk"){
      const g=gradient(center,["#ad64ff00","#c091ff","#f4deff","#74caff","#368bff00"]);
      ink.strokeStyle=ink.fillStyle=g;
      ink.shadowColor="#9a83ff";ink.shadowBlur=3*d;
      for(let j=0;j<3;j++){
        ink.beginPath();
        for(let edge=0;edge<2;edge++){
          for(let i=0;i<=100;i++){
            const u=(edge?100-i:i)/50-1;
            const a=u*5.8+t*(j===1?-1:1)+j*1.85;
            const y=Math.sin(a)*(.44+.26*beat+.1*breath)+.15*Math.sin(a*2+t);
            const bend=tuck(u*center);
            ink.lineTo(u*center,5*bend+height*(1-.62*bend)*(y+edge*.34*Math.cos(4*u+j+t)));
          }
        }
        ink.closePath();ink.globalAlpha=.23;ink.fill();
        ink.lineWidth=.65;ink.globalAlpha=.84;ink.stroke();
      }
    }else if(style==="aurora"){
      // Soft bands have transparent edges and drift at different speeds.
      ink.globalCompositeOperation="lighter";
      for(let layer=0;layer<2;layer++){
        const glow=ink.createLinearGradient(0,-height,0,height);
        const tone=layer?"148,80,255":"18,224,225";
        for(const [u,a] of [[0,0],[.38,.15],[.68,.9],[.84,.22],[1,0]])
          glow.addColorStop(u,"rgba("+tone+","+a+")");
        ink.fillStyle=glow;
        for(let x=-center;x<center;x++){
          const u=x/center;
          const fold=Math.sin(u*7+t+layer*2)+.34*Math.cos(u*21-t);
          const a=.64+.26*Math.sin(u*13+layer+t)+.08*Math.sin(x*.73+t);
          const edge=1-Math.abs(u)**3;
          ink.globalAlpha=Math.min(1,a*(.83+.25*beat+.12*breath)*edge*(1+(layer?u:-u)));
          const bend=tuck(x);
          const offset=height*(.38*fold-.33)*(1-.8*bend)+4*bend;
          ink.translate(x,offset);
          ink.fillRect(0,-height,1,2*height);
          ink.translate(-x,-offset);
        }
      }
    }else if(style==="wings"){
      // Stagger the tips so the feather fan follows the shoulder.
      const reach=island?Math.min(65,w/2-127):Math.min(79,w*.23);
      for(const sign of [-1,1]){
        ink.save();
        ink.translate(sign*(island?64:5),island?-7:0);
        ink.scale(sign,1);
        const g=ink.createLinearGradient(0,0,reach,0);
        g.addColorStop(0,"#fff4ff");g.addColorStop(.4,"#daacff");g.addColorStop(1,"#b08aff88");
        ink.strokeStyle=ink.fillStyle=g;
        ink.shadowColor="#a659ff";ink.shadowBlur=2.6*d;
        for(let i=0;i<8;i++){
          const f=i/7, sway=Math.sin(t-.14*i);
          const x=reach*(1-.63*f)*(.88+.055*sway+.065*beat);
          const y=height*((f-.55)*(1.58+.42*beat)-.48*sway-.38*beat);
          const shoulder=height*(.28+.15*sway-.11*beat);
          const arch=y*.85-height*(.6+.22*sway);
          ink.beginPath();
          ink.moveTo(0,shoulder);
          ink.bezierCurveTo(x*.25,arch,x*.75,y+height*(.87+.27*sway),x,y);
          ink.bezierCurveTo(x*.7,y+height*.45,x*.25,arch-height*.24,0,shoulder);
          ink.globalAlpha=.20+.14*Math.sin(t*2-i*.6);
          ink.fill();
          ink.globalAlpha=.93-.38*f;ink.lineWidth=island?.62:.43;ink.stroke();
        }
        ink.restore();
      }
    }else if(style==="infinity"){
      const half=island?Math.min(29,w*.075):19;
      for(const sign of [-1,1]){
        ink.save();
        ink.translate(sign*(island?68+half:half+6),island?-height*.6:0);
        ink.strokeStyle=gradient(half,["#ff85ae","#ffe0a2","#ff7c9e"]);
        ink.shadowColor="#ff779e";ink.shadowBlur=3*d;
        for(let j=0;j<2;j++){
          ink.beginPath();
          for(let i=0;i<=88;i++){
            const a=i*Math.PI/44;
            ink.lineTo(half*(.95+.05*breath)*Math.sin(a),height*(.67+.2*beat+.1*breath)*Math.sin(2*a+j*.36)+height*.12*Math.sin(a+t+j));
          }
          ink.lineWidth=j?.65:1.25;ink.globalAlpha=j?.53:1;ink.stroke();
        }
        ink.restore();
      }
    }else{
      const span=Math.min(center-12,195);
      ink.fillStyle=gradient(span,["#8045ff00","#b63fff","#ff5a89","#ffce5e","#ff5a89","#b63fff","#8045ff00"]);
      ink.shadowBlur=2*d;ink.shadowColor="#dd489c";
      ink.beginPath();
      for(const sign of [1,-1]){
        for(let i=0;i<=288;i++){
          const u=sign*(i/144-1);
          const space=island?Math.min(.65,64/span):0;
          const k=Math.floor(Math.min(71,Math.max(0,Math.abs(u)-space)*72/(1-space)));
          const audio=hasSpectrum&&!still.matches?levels[k]:.42+.23*Math.sin(15*u+t)+.16*Math.cos(43*u-t);
          const peak=(.57+.43*Math.sin(389*u+t))*(1-u*u);
          ink.lineTo(u*span,3*tuck(u*span)+sign*(.45+height*peak*Math.min(.9,audio+.12+beat*.14+.08*breath)));
        }
      }
      ink.closePath();ink.fill();
    }
    ink.restore();
  }
  function paintWave(now){
    frameId=0;
    if(sky.hidden||document.hidden||!ink)return;
    if(!still.matches)frameId=requestAnimationFrame(paintWave);
    if(!still.matches&&now-prev<31)return;
    const dt=Math.min(65,now-prev);
    prev=now;
    const w=ribbon.clientWidth,h=ribbon.clientHeight;
    if(!w||!h)return;
    const d=Math.min(2,window.devicePixelRatio||1);
    if(ribbon.width!==Math.round(w*d)||ribbon.height!==Math.round(h*d)){
      ribbon.width=Math.round(w*d);ribbon.height=Math.round(h*d);
    }
    ink.setTransform(d,0,0,d,0,0);
    ink.clearRect(0,0,w,h);
    const k=still.matches?1:Math.min(1,Math.max(0,(now-start)/1450));
    const ease=k*k*(3-2*k);
    shown=to.map((c,i)=>c.map((v,j)=>Math.round(from[i][j]+(v-from[i][j])*ease)));
    const color=(i,a)=>"rgba("+shown[i].join(",")+","+a+")";
    const b=still.matches?0:pulse;
    if(!still.matches)phase+=dt*(.00125*velocity+.003*b);
    const y=Math.max(22,h-44);
    if(lightStyles.has(style)){
      drawLight(w,Math.max(0,h-44),b,d);
      return;
    }
    if(style!=="classic"){
      // Paint only in the top 12px of content, without reserving layout space.
      const cy=h-38, amp=2.4+1.8*Math.min(1,b);
      ink.save();
      for(const side of [-1,1]){
        const n=style==="thread"?45:9, width=Math.min(56,w*.18);
        ink.beginPath();
        for(let i=0;i<n;i++){
          const u=i/(n-1),x=w/2+side*(8+width*u);
          const v=Math.sin(phase*3+u*7+side*.5)*(1-.58*u);
          if(style==="thread")ink.lineTo(x,cy+v*amp);
          else{
            ink.moveTo(x+1.5,cy+v*amp);
            ink.arc(x,cy+v*amp,1.4-.48*u,0,Math.PI*2);
          }
        }
        ink.fillStyle=ink.strokeStyle=color(side<0?0:2,.94);
        ink.lineCap="round";ink.lineWidth=1.6;
        if(style==="dots")ink.fill();else ink.stroke();
      }
      ink.restore();
      return;
    }
    for(let i=0;i<3;i++){
      const x=w*([.19,.59,.83][i]+.095*Math.sin(phase*.61+i*2));
      ink.save();ink.translate(x,y-14+10*Math.sin(phase*.74+i));ink.scale(w*.37,54+b*17);
      const halo=ink.createRadialGradient(0,0,0,0,0,1);
      halo.addColorStop(0,color(i,.58+b*.25));halo.addColorStop(.47,color(i,.25+b*.15));halo.addColorStop(1,color(i,0));
      ink.fillStyle=halo;ink.fillRect(-1,-1,2,2);ink.restore();
    }
    const line=ink.createLinearGradient(0,0,w,0);
    line.addColorStop(0,color(0,.5));line.addColorStop(.27,color(0,1));line.addColorStop(.56,color(1,1));line.addColorStop(.82,color(2,1));line.addColorStop(1,color(2,.65));
    for(let n=0;n<2;n++){
      ink.beginPath();
      for(let x=0;x<=w+3;x+=3){
        const u=x/w, a=u*10+(n?-1:1)*phase+n*1.9;
        const crest=(n?7:11)+b*(n?9:14);
        ink.lineTo(x,y+crest*(Math.sin(a)*.78+.31*Math.sin(a*1.69+phase*.4)));
      }
      ink.strokeStyle=line;ink.globalAlpha=n?.57:.97;
      ink.shadowColor=color(n,1);ink.shadowBlur=(7+9*b)*d;
      ink.lineWidth=(n?.8:1.25)+b*.75;ink.stroke();
    }
    ink.shadowBlur=0;ink.globalAlpha=1;
  }
  function tuneWave(index,theme,trackTheme){
    cancelAnimationFrame(frameId);
    if(!ink||!theme){pulse=0;return;}
    sky.classList.add("wave-live");
    velocity=.85+.075*index;
    const left=rgb(theme.color),right=rgb(theme.accent),track=rgb(trackTheme.color);
    const mid=left.map((v,i)=>Math.round(.35*v+.35*right[i]+.16*track[i]+.14*255));
    to=[left,mid,right];
    from=shown.length?shown:to;
    start=performance.now();
    frameId=requestAnimationFrame(paintWave);
  }
  function repaint(){
    if(!sky.hidden&&!frameId&&to.length)frameId=requestAnimationFrame(paintWave);
  }
  still.addEventListener?.("change",repaint);
  window.addEventListener("resize",repaint);
  let current="",cover=[],lastTitle="",owns=false;
  // Deterministic local colour, never send the song name to the native bridge.
  function hueColor(hue) {
    const channel=n=>{
      const k=(n+hue/30)%12;
      const value=.69-.27*Math.max(-1,Math.min(k-3,9-k,1));
      return Math.round(value*255).toString(16).padStart(2,"0");
    };
    return "#"+channel(0)+channel(8)+channel(4);
  }
  function songColors(id,track){
    const base=stations[id]||colors[id]||stations.midnight;
    if(!track)return base;
    let hash=0;
    for(const ch of track.trim().normalize().toLowerCase())
      hash=(Math.imul(hash,31)+ch.codePointAt(0))>>>0;
    const hue=(Math.imul(hash,2654435761)>>>0)%360;
    return {color:hueColor(hue),accent:hueColor(hue+48+(hash%60))};
  }
  // Older home-screen installations can reserve an opaque status strip.
  // Offer a matching solid statusMeta where the OS accepts theme-color.
  let statusMeta;
  function syncStatus(theme){
    const style=document.documentElement.style;
    if(!theme){
      statusMeta?.remove();
      style.removeProperty("--air-left");
      style.removeProperty("--air-right");
      return;
    }
    style.setProperty("--air-left",theme.color);
    style.setProperty("--air-right",theme.accent);
    if(!(navigator.standalone||matchMedia("(display-mode: standalone)").matches))return;
    if(!/^#[0-9a-f]{6}$/i.test(theme.color)||!/^#[0-9a-f]{6}$/i.test(theme.accent))return;
    const channels=[1,3,5].map(i=>Math.round((parseInt(theme.color.slice(i,i+2),16)+parseInt(theme.accent.slice(i,i+2),16))*.23));
    statusMeta??=document.createElement("meta");
    statusMeta.name="theme-color";
    statusMeta.dataset.radioTint="";
    statusMeta.content="#"+channels.map(c=>c.toString(16).padStart(2,"0")).join("");
    if(!statusMeta.isConnected)document.head.insertBefore(statusMeta,document.head.querySelector('meta[name="theme-color"]'));
  }
  let lastGlow="";
  // Read a parallel tap, leaving the audible path and its gain untouched.
  function followBass(ctx,source){
    const motion=matchMedia("(prefers-reduced-motion: reduce)");
    let analyser,frame=0,previous=0,level=0,average=0,target;
    function reset(){
      target?.style.removeProperty("--beat");
      target=null;
      level=0;average=0;pulse=0;hasSpectrum=false;levels.fill(0);
    }
    function sample(now){
      frame=0;
      if(document.hidden || motion.matches || ctx.state!=="running"){reset();return;}
      frame=requestAnimationFrame(sample);
      if(now-previous<32)return;
      previous=now;
      const sky=document.querySelector(".radio-sky:not([hidden])");
      if(target!==sky){reset();target=sky;}
      if(!target)return;
      if(style==="spectrum"){
        analyser.getByteFrequencyData(full);
        hasSpectrum=true;
        for(let i=0;i<levels.length;i++){
          let peak=0;
          for(let k=edges[i];k<edges[i+1];k++)peak=Math.max(peak,full[k]);
          levels[i]=Math.max(peak/255,levels[i]*.81);
        }
      }else hasSpectrum=false;
      if(!hasSpectrum)analyser.getByteFrequencyData(bins);
      const bassBins=hasSpectrum?full:bins;
      let power=0;
      for(let i=low;i<=high;i++)power+=bassBins[i]**2;
      const bass=Math.sqrt(power/(high-low+1))/255;
      average+=(bass-average)*(bass>average?.075:.032);
      const onset=Math.max(0,bass-average-.025);
      const intensity=Math.min(1,Math.max(0,bass-.20)*.34+onset*4.8);
      level+=(intensity-level)*(intensity>level ? .78 : .19);
      pulse=level;
      target.style.setProperty("--beat",level.toFixed(3));
    }
    let low,high,bins,full,edges;
    try{
      analyser=ctx.createAnalyser();
      analyser.fftSize=ctx.sampleRate>60000?4096:2048;
      analyser.smoothingTimeConstant=.12;
      analyser.minDecibels=-85;
      analyser.maxDecibels=-10;
      const hz=ctx.sampleRate/analyser.fftSize;
      low=Math.max(1,Math.ceil(32/hz));
      high=Math.max(low,Math.floor(155/hz));
      bins=new Uint8Array(high+1);
      full=new Uint8Array(analyser.frequencyBinCount);
      const end=Math.min(full.length,Math.floor(15000/hz));
      edges=Array.from({length:levels.length+1},(_,i)=>Math.floor(end*(i/levels.length)**1.5));
      source.connect(analyser);
    }catch{return ()=>{};}
    function refresh(){
      if(document.hidden||motion.matches||ctx.state!=="running"){
        cancelAnimationFrame(frame);frame=0;reset();
      }else if(!frame)frame=requestAnimationFrame(sample);
    }
    document.addEventListener("visibilitychange",refresh);
    motion.addEventListener?.("change",refresh);
    ctx.addEventListener("statechange",refresh);
    refresh();
    return ()=>{
      document.removeEventListener("visibilitychange",refresh);
      motion.removeEventListener?.("change",refresh);
      ctx.removeEventListener("statechange",refresh);
      cancelAnimationFrame(frame);
      reset();
      try{source.disconnect(analyser);}catch{}
    };
  }
  function visualize(id,playing,track="",pending=false){
    if(pending&&id&&!sky.hidden&&!document.hidden){pulse=0;return;}
    const show=playing && id && !document.hidden;
    sky.hidden=!show;
    const trackTheme=show?songColors(id,track):null;
    const theme=trackTheme;
    const key=theme?id+theme.color+theme.accent+trackTheme.color:"";
    if(lastGlow!==key||theme&&!document.documentElement.style.getPropertyValue("--air-left"))syncStatus(theme);
    if(lastGlow===key)return;
    lastGlow=key;
    tuneWave(Math.max(0,keys.indexOf(id)),theme,trackTheme);
    if(theme){
      const n=Math.max(0,keys.indexOf(id));
      sky.style.setProperty("--air-x",(22+(n*17)%58)+"%");
      sky.style.setProperty("--air-cycle",(4.4+n*.43)+"s");
      sky.style.setProperty("--air-base",stations[id]?.color||theme.color);
      sky.style.setProperty("--air-edge",stations[id]?.accent||theme.accent);
      sky.style.setProperty("--radio-color",theme.color);
      sky.style.setProperty("--radio-accent",theme.accent);
    }
    try{
      window.webkit?.messageHandlers?.orysaRadio?.postMessage(theme?.color||"");
    }catch{} // Native glow is optional.
  }
  function media(id,track,controls){
    if(!("mediaSession" in navigator))return;
    const session=navigator.mediaSession;
    if(!isLive(id)){
      if(!owns)return;
      owns=false;current=lastTitle="";cover=[];
      for(const action of ["play","pause","nexttrack","previoustrack"]){
        try{session.setActionHandler(action,null);}catch{}
      }
      try{session.metadata=null;session.playbackState="none";}catch{}
      return;
    }
    owns=true;
    try{session.playbackState="playing";}catch{}
    const title=track||stations[id].name;
    if(id!==current||title!==lastTitle){
      try{
        if(id!==current)cover=artwork(id);
        session.metadata=new MediaMetadata({title,artist:track?stations[id].name:"Orysa",
          album:"Orysa Radio",artwork:cover});
      }catch{} // Audio still works on older WebKit versions.
      lastTitle=title;
      current=id;
    }
    for(const [action,fn] of Object.entries(controls)){
      try{session.setActionHandler(action,fn);}catch{}
    }
  }
  window.OrysaStations=Object.freeze({stations,keys,isLive,step,tint,credit,swipe,visualize,media,followBass,equalizer});
})();
