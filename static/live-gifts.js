// Free room reactions never call the wallet or inventory APIs.
(() => {
  const stage = document.querySelector(".live-room[data-live-session]");
  if (!stage?.dataset.liveViewer || document.querySelector("main > .ai-label")) return;
  const endpoint = "/live/" + stage.dataset.liveSession + "/gifts";
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const kinds = {
    bloom:[t("Квітка", "Bloom"), "M16 14 C-2 -1 34 -1 16 14 C32 -4 38 23 19 17 C42 18 17 43 16 20 C15 43 -10 18 13 17 C-6 23 0 -4 16 14Z"],
    comet:[t("Комета", "Comet"), "M21 2 Q22 10 30 11 Q22 12 21 20 Q20 12 12 11 Q20 10 21 2Z M15 14 Q4 18 2 29 Q6 20 16 18Z M18 19 L10 29 L20 21Z"],
    heart:[t("Серце", "Heart"), "M16 28 C-8 14 7 -3 16 9 C25 -3 40 14 16 28Z"],
    wave:[t("Хвиля", "Wave"), "M2 22 Q8 24 12 14 Q17 1 29 11 Q21 8 21 16 Q23 21 30 17 Q27 26 18 26 Q10 26 2 22Z M3 17 Q8 16 9 11 Q12 6 17 5 Q12 8 11 13 Q10 19 3 17Z"]
  };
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
  function jewel(node, kind) {
    if(matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    const canvas=document.createElement("canvas"),ctx=canvas.getContext("2d");
    if(!ctx)return;
    canvas.width=canvas.height=720;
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
      const t=(now-start)/1000;
      if(t<3.9)requestAnimationFrame(frame);
      if(now-last<32)return;
      last=now;
      const a=.52*sin(t*2.4),b=kind==="bloom"?-.64:.19*cos(t*2),roll=kind==="heart"?.06*sin(3*t):kind==="comet"?.16*sin(t*2):t*.48;
      const rotate=([x,y,z])=>{
        const X=x*cos(roll)-y*sin(roll),Y=x*sin(roll)+y*cos(roll),Z=z*cos(a)-X*sin(a);
        return [X*cos(a)+z*sin(a),Y*cos(b)-Z*sin(b),Z*cos(b)+Y*sin(b)];
      };
      ctx.clearRect(0,0,720,720);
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
      canvas.dataset.frame=String(Math.round(now));
    }
    requestAnimationFrame(frame);
  }

  function start() {
    const toast = make("div", "live-applause");
    toast.setAttribute("role", "status");
    toast.setAttribute("aria-atomic", "true");
    stage.parentElement.append(toast);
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
    function tick(){
      if(!current)return;
      const n=Math.max(0,Math.ceil((until-performance.now())/1000)), [a,b]=current.scores;
      board.disabled=!!n||!current.host;
      const result=a===b?t("Нічия","Draw"):a>b?teams[0].textContent:teams[1].textContent;
      clock.textContent=n?"1:1 · "+Math.floor(n/60)+":"+String(n%60).padStart(2,"0"):
       current.round?result+(current.host?t(" · Реванш"," · Rematch"):""):t("Батл 1 на 1","Battle 1 vs 1");
      pick.hidden=!n||!current.spectator;
    }
    const ticker=setInterval(tick,300);
    function update(d){
      current=d;board.hidden=!d||(!d.round&&!d.host);fans.hidden=!d?.round;
      if(!d)return;
      until=performance.now()+d.left;tick();
      const [a,b]=d.scores;
      bar.hidden=!d.round;
      bar.style.setProperty("--ratio",(a+b?Math.max(8,Math.min(92,100*a/(a+b))):50)+"%");
      totals.forEach((v,i)=>v.textContent=d.scores[i]);
      const key=JSON.stringify(d.names);
      if(fans.dataset.key===key)return;
      fans.dataset.key=key;
      fans.replaceChildren(...d.names.map((group,i)=>{
        const row=make("div","duel-team");
        if(!group.length)row.textContent=teams[i].textContent;
        for(const [name,count,photo] of group){
          const chip=make("span","fan-chip");
          const face=make("b","fan-face",(name||"•").slice(0,2).toUpperCase());
          if(photo){
            const img=new Image();img.alt="";img.src="/profile-photo/"+photo+".jpg";
            img.onerror=()=>img.remove();face.append(img);
          }
          chip.append(face,make("small","",String(count)));
          chip.title=name||t("Глядач","Viewer"); row.append(chip);
        }
        return row;
      }));
    }
    function rubies(){
      for(let i=0;i<5;i++){
        const ruby=art("heart");ruby.classList.add("ruby-rise");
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
      const burst=art(gift.kind);burst.classList.add("duel-burst");
      toast.replaceChildren(effect,burst);jewel(burst,gift.kind);
      if(gift.kind==="heart")rubies();
      hide = setTimeout(() => {
        hide = null;
        toast.replaceChildren();
        display();
      }, 3850);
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
      clearTimeout(timer);
      request?.abort();
      request = null;
      clearTimeout(hide);
      hide = null;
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
    let busy = false, cooldown;
    function lock(value) {
      busy = value;
      for (const item of choices.children) item.disabled = value;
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
            enqueue({kind, mine:true});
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
      choices.append(button);
    }
  }
})();
