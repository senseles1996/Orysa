(() => {
  const shelf = document.querySelector('#moments');
  if (!shelf || shelf.dataset.ready) return;
  shelf.dataset.ready = '1';
  const main = shelf.closest('main');
  const head = main.querySelector('.screen-head');
  const toggle = head.querySelector('.moment-stack');
  const strip = shelf.querySelector('.moments-strip');
  const uk = document.documentElement.lang === 'uk';
  const t = (a,b) => uk ? a : b;
  head.after(shelf);
  const create = strip.querySelector('.moment-create');
  create.setAttribute('aria-label', t('Додати історію', 'Add story'));
  create.querySelector('span').textContent = t('Додати', 'Add');
  let expanded = false, start, progress = 0;
  // Start the visible circles near the stack. Measure once per gesture, never
  // in touchmove, including when a horizontal swipe has scrolled the strip.
  function preparePull() {
    const box = toggle.getBoundingClientRect();
    const left = strip.getBoundingClientRect().left - strip.scrollLeft;
    const origin = box.left + box.width / 2;
    const width = strip.clientWidth;
    for (const item of strip.children) {
      const x = item.offsetLeft - strip.scrollLeft;
      if (x < -item.offsetWidth || x > width) continue;
      const distance = origin - (left + item.offsetLeft + item.offsetWidth/2);
      item.style.setProperty('--gather', Math.round(distance * .83) + 'px');
    }
  }
  function paint(p) {
    progress = Math.min(1, Math.max(0, p));
    shelf.style.setProperty('--pull',progress);
    toggle.style.setProperty('--pull',progress);
  }
  function settle(open) {
    const newlyOpened = open && !expanded;
    expanded = open;
    shelf.classList.remove('dragging');
    toggle.classList.remove('dragging');
    shelf.inert = !open;
    toggle.setAttribute('aria-expanded',String(open));
    paint(open ? 1 : 0);
    if (newlyOpened && document.documentElement.dataset.fluid !== 'off') window.chatPulse?.();
  }
  toggle.onclick = () => { preparePull(); settle(!expanded); };
  main.addEventListener('touchstart', e => {
    cancel();
    if (e.touches.length !== 1 || window.scrollY > 1 ||
        e.target.closest('dialog,input,textarea,select,.new-chat,form, .inbox-filters')) return;
    const {clientX:x,clientY:y} = e.touches[0];
    start = {x,y};
  },{passive:true});
  main.addEventListener('touchmove', e => {
    if (!start) return;
    if (e.touches.length !== 1) return cancel();
    const dx = e.touches[0].clientX-start.x;
    const dy = e.touches[0].clientY-start.y;
    if (!start.active) {
      if (Math.max(Math.abs(dx),Math.abs(dy)) < 5) return;
      if (Math.abs(dy) <= Math.abs(dx) || (expanded ? dy>0 : dy<0) || !e.cancelable) {
        start = null;
        return;
      }
      start.active = true;
      start.height = strip.offsetHeight || 98;
      preparePull();
      shelf.classList.add('dragging');
      toggle.classList.add('dragging');
    }
    if (e.cancelable) e.preventDefault();
    paint(Number(expanded)+dy/start.height);
  },{passive:false});
  function cancel() {
    if (start?.active) settle(expanded);
    start = null;
  }
  main.addEventListener('touchcancel',cancel);
  main.addEventListener('touchend',e => {
    if (start?.active) {
      // A drag starting on the stack, an author or a chat is never a tap.
      if (e.cancelable) e.preventDefault();
      settle(progress > (expanded ? .61 : .39));
    }
    start = null;
  },{passive:false});
  window.addEventListener('scroll',() => {
    if (expanded && !start && scrollY>10) settle(false);
  },{passive:true});
  shelf.onkeydown = e => {
    if (e.key==='Escape' && !e.target.closest('dialog')) { settle(false); toggle.focus(); }
  };

  // Keep the existing audience, preview and upload validation as the last step.
  const target = shelf.querySelector('input[type=file]');
  const review=target.form.querySelector('.story-review');
  if (review) {
    const version=new URL(document.currentScript.src).search;
    const cut=document.createElement('button');
    cut.type='button';
    cut.className='btn btn-secondary moment-cut';
    cut.textContent=t('Монтаж відео','Edit video');
    cut.hidden=true;
    review.querySelector('textarea').before(cut);
    target.addEventListener('change',()=>{
      cut.hidden=!review.querySelector('video');
    });
    cut.onclick=async()=>{
      cut.disabled=true;
      review.querySelector('video')?.pause();
      try {
        const {editVideo}=await import('/static/local-video.js'+version);
        if (review.open) editVideo(target,uk,'/static/local-video-worker.js'+version);
      } catch {
        review.querySelector('small').textContent=t('Монтаж тимчасово недоступний','Editor unavailable');
      } finally { cut.disabled=false; }
    };
  }
  const modal = document.createElement('dialog');
  modal.className = 'moment-studio';
  modal.setAttribute('aria-label',t('Створити історію','Create story'));
  modal.innerHTML = `
    <canvas width="720" height="1280"></canvas>
    <header>
      <button data-a="exit" aria-label="${t('Закрити','Close')}">×</button>
      <strong>${t('Історія','Story')}</strong>
      <button data-a="dual" aria-pressed="false" aria-label="${t('Дві камери','Dual camera')}">
        <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M11 3H7Q4 3 4 6V18Q4 21 7 21H15Q18 21 18 18V13"/><circle cx="17" cy="6" r="4"/></svg>
      </button>
      <button data-a="flip" aria-label="${t('Змінити камеру','Switch camera')}">⇄</button>
    </header>
    <div class="moment-shape" hidden>
      <button data-shape="0">${t('Коло','Circle')}</button>
      <button data-shape="1">${t('Квадрат','Square')}</button>
      <button data-shape="2">${t('Портрет','Portrait')}</button>
      <button data-shape="3">Aura</button>
    </div>
    <div class="moment-tools">
      <button data-a="delay" aria-pressed="false"></button>
      <button data-a="grid" aria-pressed="false" aria-label="${t('Сітка кадру','Framing grid')}">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="2" y="2" width="20" height="20" rx="4"/><path d="M9 2v20M15 2v20M2 9h20M2 15h20"/></svg>
      </button>
    </div>
    <div class="moment-grid" hidden></div>
    <button data-a="cancel-delay" hidden aria-live="polite"></button>
    <output aria-live="polite"></output>
    <div class="moment-type"><input maxlength="38" autocomplete="off" placeholder="${t('Текст на фото','Text on photo')}"><button data-a="star" aria-label="${t('Додати зірки','Add stars')}">✨</button></div>
    <nav aria-label="${t('Ефект','Effect')}">
      <button data-style="0" aria-pressed="true">${t('Оригінал','Original')}</button>
      <button data-style="1">Dusk</button><button data-style="2">Bloom</button><button data-style="3">Tide</button>
    </nav>
    <footer>
      <button data-a="gallery">${t('Галерея','Gallery')}</button>
      <button data-a="shoot" aria-label="${t('Фото або утримуйте для відео','Photo or hold for video')}"></button>
      <button data-a="mode">${t('Відео','Video')}</button>
      <button data-a="retake">${t('Назад','Back')}</button>
      <button data-a="rotate" aria-label="${t('Повернути','Rotate')}">↻</button>
      <button data-a="next">${t('Далі','Next')} →</button>
    </footer>
    <input type="file" hidden accept="${target.accept}">`;
  document.body.append(modal);
  const el = key => modal.querySelector('[data-a="'+key+'"]');
  const canvas = modal.querySelector('canvas'), ctx = canvas.getContext('2d',{alpha:false});
  const label = modal.querySelector('.moment-type input'), gallery = modal.querySelector('[type=file]');
  const shapes=modal.querySelector('.moment-shape');
  let shape=0, longTouch;
  shapes.querySelectorAll('button').forEach(b=>b.onclick=()=>{
    shape=+b.dataset.shape;
    shapes.hidden=true;
  });
  const note = modal.querySelector('output');
  const W = canvas.width, H = canvas.height;
  let front, second, still, generation=0, busy=false, frame, effect=0, angle=0;
  let zoom=1, inset, words, recorder, audio, tick, videoMode=false, hold, pressing;
  const stop = stream => stream?.getTracks().forEach(track => track.stop());
  function release(v) {
    if (!v) return;
    stop(v.srcObject);
    v.srcObject = null;
    v.remove();
  }
  const grid=modal.querySelector('.moment-grid'), counter=el('cancel-delay');
  let delay=0, countdown;
  function alignGrid() {
    if (grid.hidden) return;
    Object.assign(grid.style,{left:canvas.offsetLeft+'px',top:canvas.offsetTop+'px',
      width:canvas.offsetWidth+'px',height:canvas.offsetHeight+'px'});
  }
  if (window.ResizeObserver) new ResizeObserver(alignGrid).observe(canvas);
  window.addEventListener('resize',alignGrid);
  el('grid').onclick=()=>{
    grid.hidden=!grid.hidden;
    el('grid').setAttribute('aria-pressed',String(!grid.hidden));
    alignGrid();
  };
  function updateDelay(){
    const button=el('delay');
    button.textContent=delay ? delay+t(' с','s') : '◷';
    button.setAttribute('aria-label',t('Автоспуск','Self-timer')+' · '+(delay ? button.textContent : t('Вимкнено','Off')));
    button.setAttribute('aria-pressed',String(!!delay));
  }
  updateDelay();
  el('delay').onclick=()=>{ delay=delay===0?3:delay===3?10:0; updateDelay(); };
  function cancelDelay(){
    clearInterval(countdown);
    countdown=null;
    counter.hidden=true;
    modal.classList.remove('counting');
  }
  counter.onclick=cancelDelay;
  function capture(){
    if (countdown) return cancelDelay();
    if (!delay) return videoMode ? record(true) : photo();
    if (busy || !front || recorder) return;
    const token=generation;
    let left=delay;
    function show(){
      counter.textContent=left+' · '+t('Скасувати','Cancel');
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
        counter.animate?.([{transform:'scale(1.12)'},{transform:'scale(1)'}],{duration:260,easing:'ease-out'});
    }
    counter.hidden=false;
    modal.classList.add('counting');
    show();
    countdown=setInterval(()=>{
      if (token!==generation || document.hidden || !modal.open) return cancelDelay();
      if (--left) return show();
      cancelDelay();
      if (videoMode) record(true); else photo();
    },1000);
  }
  function resetSources() {
    cancelDelay();
    generation++;
    clearTimeout(longTouch);
    shapes.hidden=true;
    points.clear();
    busy = false;
    cancelAnimationFrame(frame);
    clearTimeout(hold);
    clearInterval(tick);
    pressing = null;
    if (recorder?.state==='recording') recorder.stop();
    stop(recorder?.stream);
    stop(audio);
    recorder = audio = null;
    release(front);
    release(second);
    front = second = null;
    modal.classList.remove('recording');
    el('dual').setAttribute('aria-pressed','false');
    el('shoot').disabled = true;
    takePhoto=false;
  }
  function close() {
    delay=0;
    updateDelay();
    grid.hidden=true;
    el('grid').setAttribute('aria-pressed','false');
    resetSources();
    still = null;
    label.value = gallery.value = '';
    ctx.clearRect(0,0,W,H);
    modal.close();
  }
  modal.oncancel = e => { e.preventDefault(); close(); };
  el('exit').onclick = close;
  window.addEventListener('pagehide', close);
  document.addEventListener('visibilitychange',() => {
    if (document.hidden && modal.open && !still) resetSources();
    if (!document.hidden && modal.open && !still && !front && !busy) openLens();
  });

  function draw(source,x,y,w,h,scale=1) {
    const sw = source.videoWidth || source.width, sh = source.videoHeight || source.height;
    if (!sw || !sh) return;
    const k = Math.max(w/sw,h/sh)*scale;
    ctx.save();
    ctx.translate(x+w/2,y+h/2);
    if (source.dataset?.side==='user') ctx.scale(-1,1);
    ctx.drawImage(source,-sw*k/2,-sh*k/2,sw*k,sh*k);
    ctx.restore();
  }
  function render() {
    ctx.fillStyle='#100e19';
    ctx.fillRect(0,0,W,H);
    if (still) {
      ctx.save();
      ctx.translate(W/2,H/2);
      ctx.rotate(angle*Math.PI/2);
      const s = angle%2 ? Math.min(H/still.width,W/still.height) : Math.min(W/still.width,H/still.height);
      ctx.scale(s,s);
      ctx.drawImage(still,-still.width/2,-still.height/2);
      ctx.restore();
    } else if (front?.readyState>=2) draw(front,0,0,W,H,zoom);
    if (second?.readyState>=2) {
      const {x,y,r} = inset;
      ctx.save();
      ctx.beginPath();
      const w=shape===2?r*.72:r;
      if (shape===1 || shape===2) ctx.roundRect(x-w,y-r,w*2,r*2,r*.28);
      else ctx.arc(x,y,r,0,Math.PI*2);
      ctx.clip();
      draw(second,x-r,y-r,2*r,2*r);
      ctx.lineWidth=9;
      ctx.strokeStyle='#f6ddff';
      if (shape===3) {
        const aura=ctx.createLinearGradient(x-r,y-r,x+r,y+r);
        aura.addColorStop(0,'#69f5fc');
        aura.addColorStop(.5,'#bd85ff');
        aura.addColorStop(1,'#ffb880');
        ctx.strokeStyle=aura;
        ctx.lineWidth=16;
        ctx.shadowColor='#c57aff';
        ctx.shadowBlur=28;
      }
      ctx.stroke();
      ctx.restore();
    }
    if (effect) {
      const g=ctx.createLinearGradient(0,0,W,H);
      g.addColorStop(0,['','#593ae04a','#ffb87042','#45ffde38'][effect]);
      g.addColorStop(1,['','#ff84993d','#f955a541','#2e55ff4d'][effect]);
      ctx.fillStyle=g;
      ctx.fillRect(0,0,W,H);
    }
    if (still && label.value.trim()) {
      ctx.save();
      ctx.font='bold 54px system-ui';
      ctx.textAlign='center';
      ctx.fillStyle='white';
      ctx.shadowColor='#160b29';
      ctx.shadowBlur=16;
      ctx.shadowOffsetY=3;
      const w=Math.min(650,ctx.measureText(label.value).width);
      const x=Math.max(w/2+12,Math.min(W-w/2-12,words.x));
      ctx.fillText(label.value,x,words.y,w);
      ctx.restore();
    }
  }
  function loop() {
    render();
    frame=requestAnimationFrame(loop);
  }
  async function acquire(side,token,strict=true) {
    const v=document.createElement('video');
    v.muted=v.playsInline=true;
    v.hidden=true;
    modal.append(v);
    try {
      const stream=await navigator.mediaDevices.getUserMedia({audio:false,video:{
        facingMode:strict?{exact:side}:side,width:{ideal:1280},height:{ideal:720},frameRate:{ideal:24}}});
      v.srcObject=stream;
      if (token!==generation) throw Error();
      await v.play();
      const track=stream.getVideoTracks()[0];
      if (token!==generation || !v.videoWidth || track.readyState!=='live') throw Error();
      v.dataset.side=track.getSettings().facingMode || side;
      track.onended=() => {
        if (second===v) drop();
        if (front===v) {
          if (second) { swap(); drop(); }
          else { resetSources(); note.value=t('Камеру вимкнено','Camera stopped'); }
        }
      };
      return v;
    } catch(err) { release(v); throw err; }
  }
  function drop() {
    shapes.hidden=true;
    clearTimeout(longTouch);
    release(second);
    second=null;
    el('dual').setAttribute('aria-pressed','false');
  }
  function swap() {
    [front,second]=[second,front];
    zoom=1;
  }
  async function change(dual) {
    if (busy || !front || still) return;
    shapes.hidden=true;
    note.value='';
    if (second) return dual ? drop() : swap();
    const token=generation, old=front.dataset.side;
    const side=old==='user'?'environment':'user';
    busy=true;
    try {
      if (!dual && !recorder) { release(front); front=null; }
      const next=await acquire(side,token);
      if (token!==generation) return release(next);
      if (dual) {
        const track=front?.srcObject?.getVideoTracks()[0];
        if (!track || track.muted || track.readyState!=='live' ||
            (track.getSettings().deviceId && track.getSettings().deviceId===next.srcObject.getVideoTracks()[0].getSettings().deviceId)) {
          release(next);
          throw Error();
        }
        second=next;
        el('dual').setAttribute('aria-pressed','true');
      } else { release(front); front=next; zoom=1; }
    } catch {
      if (token!==generation) return;
      note.value=dual?t('Дві камери недоступні','Dual camera unavailable'):t('Інша камера недоступна','Other camera unavailable');
      if (!front || front.srcObject?.getVideoTracks()[0]?.muted) {
        release(front);
        front=null;
        try { front=await acquire(old,token,false); } catch {}
      }
    } finally {
      if (token===generation) { busy=false; el('shoot').disabled=!front && !recorder; }
    }
  }
  el('dual').onclick=()=>change(true);
  el('flip').onclick=()=>change(false);
  function style(index) {
    effect=index;
    modal.querySelectorAll('[data-style]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.style===index)));
    if (still) render();
  }
  modal.querySelectorAll('[data-style]').forEach(b=>b.onclick=()=>style(+b.dataset.style));
  async function openLens() {
    resetSources();
    const token=generation;
    still=null;
    angle=0;
    zoom=1;
    inset={x:548,y:312,r:129};
    words={x:360,y:889};
    label.value='';
    modal.classList.remove('editing');
    note.value=t('Відкриваю камеру…','Opening camera…');
    render();
    try {
      front=await acquire('user',token,false);
      note.value='';
      el('shoot').disabled=false;
      loop();
    } catch {
      if (token===generation) note.value=t('Немає доступу до камери. Вибери файл із галереї.','Camera unavailable. Choose from gallery.');
    }
  }
  create.onclick=()=>{
    modal.showModal();
    style(0);
    openLens();
  };
  function edit(source) {
    resetSources();
    still=source;
    angle=0;
    modal.classList.add('editing');
    note.value='';
    render();
  }
  el('retake').onclick=openLens;
  el('rotate').onclick=()=>{angle=(angle+1)%4;render();};
  label.oninput=render;
  el('star').onclick=()=>{label.value=(label.value+' ✨').trim();render();};
  function preview(file) {
    const transfer=new DataTransfer();
    transfer.items.add(file);
    target.files=transfer.files;
    close();
    target.dispatchEvent(new Event('change',{bubbles:true}));
  }
  el('next').onclick=()=>{
    const token=generation;
    canvas.toBlob(blob=>{
      if (token===generation && blob) preview(new File([blob],'story.jpg',{type:'image/jpeg'}));
    },'image/jpeg',.94);
  };
  el('gallery').onclick=()=>{cancelDelay();gallery.click();};
  gallery.onchange=async()=>{
    const file=gallery.files?.[0];
    if (!file) return;
    gallery.value='';
    if (file.size>5*1024*1024) return preview(file);
    if (!['image/jpeg','image/png','image/webp'].includes(file.type)) return preview(file);
    const url=URL.createObjectURL(file);
    const img=new Image();
    img.src=url;
    const token=generation;
    try {
      await img.decode();
      if (token===generation) edit(img);
    } catch { note.value=t('Не вдалося відкрити фото','Cannot open photo'); }
    finally { URL.revokeObjectURL(url); }
  };

  const points=new Map();
  let drag, span;
  function point(e) {
    const rect=canvas.getBoundingClientRect();
    return {x:(e.clientX-rect.left)*W/rect.width,y:(e.clientY-rect.top)*H/rect.height};
  }
  function distance() {
    const [a,b]=points.values();
    return Math.hypot(a.x-b.x,a.y-b.y);
  }
  canvas.onpointerdown=e=>{
    const p=point(e);
    shapes.hidden=true;
    if (points.size===0) {
      if (!still && (!second || Math.hypot(p.x-inset.x,p.y-inset.y)>inset.r)) return;
      drag={...p,moved:false};
      if (!still) longTouch=setTimeout(()=>{
        if (drag.moved || !second || points.size!==1) return;
        drag.moved=true;
        shapes.hidden=false;
      },480);
    }
    canvas.setPointerCapture(e.pointerId);
    points.set(e.pointerId,p);
    if (points.size===2) { span=distance(); drag.moved=true; }
  };
  canvas.onpointermove=e=>{
    if (!points.has(e.pointerId)) return;
    const p=point(e);
    points.set(e.pointerId,p);
    if (points.size===2 && !still) {
      const d=distance();
      inset.r=Math.min(196,Math.max(72,inset.r*d/Math.max(1,span)));
      span=d;
    } else if (points.size===1) {
      if (Math.hypot(p.x-drag.x,p.y-drag.y)<10 && !drag.moved) return;
      drag.moved=true;
      if (still) { words={x:p.x,y:Math.max(185,Math.min(1040,p.y))}; render(); }
      else { inset.x+=p.x-drag.x; inset.y+=p.y-drag.y; }
    }
    Object.assign(drag,p);
    inset.x=Math.min(W-inset.r-9,Math.max(inset.r+9,inset.x));
    inset.y=Math.min(H-inset.r-12,Math.max(144+inset.r,inset.y));
  };
  canvas.oncontextmenu=e=>e.preventDefault();
  canvas.onlostpointercapture=e=>{
    clearTimeout(longTouch);
    points.delete(e.pointerId);
    if (points.size===1) Object.assign(drag,points.values().next().value);
  };
  canvas.onpointerup=e=>{
    clearTimeout(longTouch);
    if (!points.delete(e.pointerId) || !second) return;
    if (!drag.moved) swap();
    else if (!points.size && point(e).y>H-44) drop();
  };
  function photo() {
    if (busy || !front || recorder) return;
    const chosen=effect;
    effect=0;
    render();
    const copy=document.createElement('canvas');
    copy.width=W; copy.height=H;
    copy.getContext('2d').drawImage(canvas,0,0);
    effect=chosen;
    edit(copy);
  }
  async function record(lock) {
    if (recorder || busy || !front) return;
    const token=generation;
    busy=true;
    let stream;
    try {
      if (!window.MediaRecorder || !canvas.captureStream) throw Error();
      const mic=await navigator.mediaDevices.getUserMedia({audio:true});
      if (token!==generation || (!lock && !pressing)) return stop(mic);
      audio=mic;
      stream=canvas.captureStream(24);
      mic.getAudioTracks().forEach(a=>stream.addTrack(a));
      const mimeType=['video/mp4','video/webm;codecs=vp8,opus','video/webm'].find(m=>MediaRecorder.isTypeSupported(m));
      if (!mimeType) throw Error();
      const rec=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:1900000});
      const chunks=[];
      rec.ondataavailable=e=>{ if (e.data.size) chunks.push(e.data); };
      rec.onstop=()=>{
        stop(stream);
        if (generation!==token) return;
        clearInterval(tick);
        recorder=null;
        modal.classList.remove('recording');
        const mp4=mimeType.startsWith('video/mp4');
        if (chunks.length) preview(new File(chunks,mp4?'story.mp4':'story.webm',{type:mp4?'video/mp4':'video/webm'}));
        else note.value=t('Відео порожнє','Empty recording');
      };
      rec.start(500);
      recorder=rec;
      modal.classList.add('recording');
      const began=performance.now();
      tick=setInterval(()=>{
        const seconds=Math.floor((performance.now()-began)/1000);
        note.value='● 00:'+String(seconds).padStart(2,'0');
        if (seconds>=59 && rec.state==='recording') rec.stop();
      },200);
    } catch {
      stop(stream);
      stop(audio);
      note.value=t('Перевір доступ до мікрофона та підтримку запису','Check microphone access and recording support');
    } finally { if (generation===token) busy=false; }
  }
  const shoot=el('shoot');
  el('mode').onclick=()=>{
    videoMode=!videoMode;
    modal.classList.toggle('video-mode',videoMode);
    el('mode').textContent=videoMode?t('Фото','Photo'):t('Відео','Video');
  };
  shoot.oncontextmenu=e=>e.preventDefault();
  let takePhoto=false;
  shoot.onpointerdown=e=>{
    takePhoto=false;
    if (pressing || e.button!==0) return;
    if (recorder) { if (recorder.state==='recording') recorder.stop(); return; }
    if (busy) return;
    if (videoMode || countdown) return capture();
    shoot.setPointerCapture(e.pointerId);
    pressing={x:e.clientX,y:e.clientY,id:e.pointerId};
    hold=setTimeout(()=>{if (pressing) {pressing.long=true;record(false);}},320);
  };
  shoot.onpointermove=e=>{
    if (pressing?.id!==e.pointerId || !recorder) return;
    if (pressing.x-e.clientX>60) pressing.lock=true;
    if (e.clientX-pressing.x>60 && !pressing.flipped) {
      pressing.flipped=true;
      change(false);
    }
    zoom=Math.min(3,Math.max(1,1+(pressing.y-e.clientY)/170));
  };
  shoot.onpointerup=e=>{
    if (pressing?.id!==e.pointerId) return;
    clearTimeout(hold);
    takePhoto=!pressing.long;
    if (pressing.long && !pressing.lock && recorder?.state==='recording') recorder.stop();
    pressing=null;
  };
  shoot.onpointercancel=()=>{
    clearTimeout(hold);
    pressing=null;
    if (recorder?.state==='recording') recorder.stop();
  };
  shoot.onclick=e=>{
    if (takePhoto) { takePhoto=false; capture(); return; }
    if (e.detail===0) {
      if (recorder?.state==='recording') recorder.stop();
      else capture();
    }
  };
})();
