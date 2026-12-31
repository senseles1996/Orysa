// Only the finished PNG enters attachment review. Originals remain in memory.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user][data-cat-user]");
  const menu = document.querySelector(".message-form .attach-menu");
  const photo = menu?.querySelector(".attach-ic-photo")?.parentElement.querySelector(".attach-input");
  const owner = box?.dataset.catUser;
  if (!photo || !owner || box.dataset.hidden === "1" || !window.HTMLDialogElement || !window.DataTransfer) return;
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  const title = t("Мої стікери","My stickers");
  function add(parent,tag,cls,text="") {
    const node = document.createElement(tag);
    if (tag==="button") node.type = "button";
    node.className = cls;
    node.textContent = text;
    parent.append(node);
    return node;
  }
  const launch = add(menu.querySelector(".attach-options"),"button","attach-option sticker-option");
  add(launch,"span","attach-ic").innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M21 14V9a7 7 0 0 0-7-7h-4a8 8 0 0 0-8 8v4a7 7 0 0 0 7 7h5l7-7Zm-7 7v-3a4 4 0 0 1 4-4h3M8 9v1m6-1v1m-6 3q2 3 4 1"/></svg>';
  add(launch,"span","attach-label",title);
  launch.setAttribute("aria-haspopup","dialog");
  let close, locked = false;
  function lock() {
    locked = true;
    launch.remove();
    close?.();
  }
  box.addEventListener("chatdenied",lock);
  document.addEventListener("orysa:chat-locked",lock);
  window.addEventListener("orysa:depart",lock);
  window.addEventListener("pagehide",()=>close?.());
  const allowed = () => !locked && box.isConnected && photo.isConnected && box.dataset.catUser===owner &&
    box.dataset.hidden!=="1" && !document.body.hidden;
  launch.onclick = () => {
    if (close || !allowed()) return;
    menu.open = false;
    const dialog = add(document.body,"dialog","sticker-sheet");
    const header = add(dialog,"div","sticker-head");
    add(header,"h2","",title).id = "sticker-title";
    dialog.setAttribute("aria-labelledby","sticker-title");
    const cancel = add(header,"button","sticker-close","×");
    cancel.setAttribute("aria-label",t("Закрити","Close"));
    const body = add(dialog,"div","sticker-content");
    const status = add(dialog,"div","sticker-status");
    status.setAttribute("role","status");
    const urls = new Set();
    let db, generation=0;
    function url(blob) {
      const src = URL.createObjectURL(blob);
      urls.add(src);
      return src;
    }
    function reset() {
      generation++;
      for (const src of urls) URL.revokeObjectURL(src);
      urls.clear();
      body.replaceChildren();
      status.textContent = "";
    }
    close = () => {
      reset();
      db?.close();
      if (dialog.open) dialog.close();
      dialog.remove();
      close = null;
    };
    dialog.onclose = () => { if (dialog.isConnected) close?.(); };
    cancel.onclick = close;
    dialog.showModal();
    const active = id => id===generation && allowed() && dialog.open;
    const storageError = t("Локальне сховище недоступне. Стікер можна надіслати без збереження.",
      "Local storage unavailable. You can still send a sticker without saving.");
    function store(action,value) {
      return new Promise((resolve,reject)=>{
        const tx = db.transaction("png",action==="getAll" ? "readonly" : "readwrite");
        const items = tx.objectStore("png");
        let result;
        tx.oncomplete = () => resolve(result);
        tx.onabort = () => reject(tx.error);
        if (action==="add") {
          items.count().onsuccess = e => {
            if (e.target.result>=24) { result=false; return; }
            items.add({blob:value}).onsuccess = () => { result=true; };
          };
        } else {
          const request = action==="delete" ? items.delete(value) : items.getAll();
          request.onsuccess = () => { result=request.result; };
        }
      });
    }
    function review(blob) {
      if (!allowed() || !dialog.open) return;
      try {
        const transfer = new DataTransfer();
        transfer.items.add(new File([blob],"sticker.png",{type:"image/png"}));
        photo.files = transfer.files;
        if (!photo.files.length) throw new Error();
        photo.dispatchEvent(new Event("change",{bubbles:true}));
        if (!document.querySelector(".attachment-review[open]")) throw new Error();
        close();
      } catch {
        photo.value = "";
        status.textContent = t("Не вдалося відкрити перегляд.","Could not open attachment review.");
      }
    }
    async function library() {
      reset();
      const id = generation;
      const choose = add(body,"button","sticker-primary sticker-create",t("＋ Створити з фото","＋ Create from photo"));
      const picker = add(body,"input","sticker-source");
      picker.type="file";
      picker.hidden=true;
      picker.accept="image/png,image/jpeg,image/webp,image/heic,image/heif,.heic,.heif";
      choose.onclick = () => picker.click();
      picker.onchange = async () => {
        const file = picker.files[0];
        picker.value = "";
        if (!file || !active(id)) return;
        choose.disabled = true;
        const img = new Image();
        try {
          img.src = url(file);
          await img.decode();
          if (active(id)) edit(img);
        } catch {
          if (dialog.open) status.textContent = t("Не вдалося відкрити фото. Спробуй JPEG або PNG.",
            "Unable to open photo. Try JPEG or PNG.");
        } finally {
          img.removeAttribute("src");
          choose.disabled = false;
        }
      };
      add(body,"p","sticker-tip",t("Збережені стікери доступні лише в цьому браузері для твого акаунта.",
        "Saved stickers stay in this browser for your account only."));
      try {
        if (!db) {
          const connection = await new Promise((resolve,reject)=>{
            const request = indexedDB.open("orysa:stickers:1:"+owner,1);
            request.onupgradeneeded = () => request.result.createObjectStore("png",{keyPath:"id",autoIncrement:true});
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
          });
          if (!dialog.open) { connection.close(); return; }
          db=connection;
        }
        const rows = await store("getAll");
        if (!active(id)) return;
        const grid = add(body,"div","sticker-grid");
        for (const row of rows.reverse()) {
          const cell = add(grid,"div","sticker-cell");
          const use = add(cell,"button","sticker-use");
          const img = add(use,"img","");
          img.alt = t("Переглянути стікер ","Preview sticker ")+row.id;
          img.src = url(row.blob);
          use.onclick = () => review(row.blob);
          const del = add(cell,"button","sticker-delete",t("Видалити","Delete"));
          del.onclick = async () => {
            if (!active(id) || !confirm(t("Видалити стікер із цього пристрою?","Delete this sticker from this device?"))) return;
            try {
              await store("delete",row.id);
              if (active(id)) library();
            } catch { if (active(id)) status.textContent = storageError; }
          };
        }
      } catch { if (active(id)) status.textContent = storageError; }
    }
    function edit(img) {
      const scale = Math.min(1,480/Math.max(img.naturalWidth,img.naturalHeight));
      const w = Math.max(1,Math.round(img.naturalWidth*scale))+20;
      const h = Math.max(1,Math.round(img.naturalHeight*scale))+20;
      const source=document.createElement("canvas");
      source.width=w; source.height=h;
      const ctx=source.getContext("2d",{willReadFrequently:true});
      ctx.drawImage(img,10,10,w-20,h-20);
      const original=ctx.getImageData(0,0,w,h);
      reset();
      const id = generation;
      const tools = add(body,"div","sticker-tools");
      const remove = add(tools,"button","sticker-remove",t("Прибрати фон","Remove background"));
      const lasso = add(tools,"button","sticker-lasso",t("Обвести","Lasso"));
      const hint = add(body,"p","sticker-tip");
      const stage = add(body,"canvas","sticker-stage");
      stage.width=w; stage.height=h;
      stage.setAttribute("aria-label",t("Фото для вирізання","Photo to cut out"));
      const preview = stage.getContext("2d");
      const actions = add(body,"div","sticker-tools");
      const outline = add(actions,"button","sticker-outline",t("Обвідка","Outline"));
      const undo = add(actions,"button","sticker-undo",t("Назад","Undo"));
      const restore = add(actions,"button","sticker-reset",t("Скинути","Reset"));
      const buttons = add(body,"div","sticker-tools");
      const save = add(buttons,"button","sticker-save",t("Зберегти","Save"));
      const send = add(buttons,"button","sticker-primary sticker-review",t("Переглянути","Preview"));
      let outlined=true, tracing=false, stroke=null, previous=null, busy=false;
      function mode(draw) {
        tracing=draw;
        remove.setAttribute("aria-pressed",String(!draw));
        lasso.setAttribute("aria-pressed",String(draw));
        hint.textContent=draw ? t("Обведи пальцем те, що залишити.","Trace around what you want to keep.") :
          t("Торкнись однотонного фону. Для складних країв обери «Обвести».",
            "Tap a plain background. Use Lasso for complex edges.");
      }
      function paint() {
        preview.clearRect(0,0,w,h);
        if (outlined) {
          preview.save();
          for(let i=0;i<24;i++) preview.drawImage(source,Math.round(6*Math.sin(i*Math.PI/12)),Math.round(6*Math.cos(i*Math.PI/12)));
          preview.globalCompositeOperation="source-in";
          preview.fillStyle="#fff";
          preview.fillRect(0,0,w,h);
          preview.restore();
        }
        preview.drawImage(source,0,0);
        outline.setAttribute("aria-pressed",String(outlined));
        undo.disabled=!previous;
        status.textContent="";
      }
      remove.onclick=()=>mode(false);
      lasso.onclick=()=>mode(true);
      outline.onclick=()=>{outlined=!outlined;paint();};
      undo.onclick=()=>{if(previous)ctx.putImageData(previous,0,0);previous=null;paint();};
      restore.onclick=()=>{previous=ctx.getImageData(0,0,w,h);ctx.putImageData(original,0,0);paint();};
      function position(e) {
        const r=stage.getBoundingClientRect();
        return [Math.max(0,Math.min(w-1,Math.floor((e.clientX-r.left)*w/r.width))),
          Math.max(0,Math.min(h-1,Math.floor((e.clientY-r.top)*h/r.height)))];
      }
      stage.onpointerdown=e=>{
        if (busy || stroke || !e.isPrimary || e.button!==0) return;
        const [x,y]=position(e);
        stage.setPointerCapture(e.pointerId);
        stroke={id:e.pointerId,x,y,path:new Path2D(),steps:0};
        stroke.path.moveTo(x,y);
      };
      stage.onpointermove=e=>{
        if (!tracing || stroke?.id!==e.pointerId) return;
        const [x,y]=position(e);
        stroke.path.lineTo(x,y);
        stroke.steps++;
        preview.save();
        preview.strokeStyle="#191231";preview.lineWidth=4;preview.stroke(stroke.path);
        preview.strokeStyle="#fff";preview.lineWidth=2;preview.stroke(stroke.path);
        preview.restore();
      };
      stage.onpointercancel=()=>{stroke=null;paint();};
      stage.onpointerup=e=>{
        if (stroke?.id!==e.pointerId) return;
        const {path,x,y,steps}=stroke;
        stroke=null;
        const before=ctx.getImageData(0,0,w,h);
        if (tracing) {
          if (steps<3) { paint(); return; }
          path.closePath();
          ctx.save();ctx.globalCompositeOperation="destination-in";ctx.fill(path);ctx.restore();
        } else {
          const [endX,endY]=position(e);
          if (Math.hypot(x-endX,y-endY)>14) return;
          const pixels=ctx.getImageData(0,0,w,h);
          if(!knockout(pixels,x,y))return;
          ctx.putImageData(pixels,0,0);
        }
        if(!bounds(ctx.getImageData(0,0,w,h))) {
          ctx.putImageData(before,0,0);
          paint();
          status.textContent=t("Виділи частину фото, яку залишити.","Select part of the photo to keep.");
          return;
        }
        previous=before;
        paint();
      };
      async function finish(persist) {
        if (busy || stroke || !active(id)) return;
        const crop=bounds(preview.getImageData(0,0,w,h));
        if (!crop) return;
        busy=true;
        const output=document.createElement("canvas");
        output.width=crop.w;output.height=crop.h;
        output.getContext("2d").drawImage(stage,-crop.x,-crop.y);
        const buttons = body.querySelectorAll("button");
        buttons.forEach(b=>b.disabled=true);
        try {
          const blob=await new Promise(resolve=>output.toBlob(resolve,"image/png"));
          if(!active(id))return;
          if(!blob)throw new Error();
          if(!persist)return review(blob);
          const saved = await store("add",blob);
          if(!active(id))return;
          if(saved)library();
          else status.textContent=t("Уже є 24 стікери. Видали один, щоб додати інший.","24 stickers saved. Delete one to make space.");
        } catch { if(active(id))status.textContent=storageError; }
        finally {
          output.width=output.height=0;
          busy=false;
          buttons.forEach(b=>b.disabled=false);
          undo.disabled=!previous;
        }
      }
      save.onclick=()=>finish(true);
      send.onclick=()=>finish(false);
      mode(false);
      paint();
    }
    library();
  };

  // Remove only neighboring pixels similar to the sampled color, preserving islands.
  function knockout({data,width:w,height:h},x,y) {
    const start=y*w+x, offset=start*4;
    if(!data[offset+3])return false;
    const queue=new Uint32Array(w*h);
    let read=0, write=0;
    function visit(n) {
      const i=n*4;
      if(!data[i+3])return;
      const dist=(data[i]-data[offset])**2+(data[i+1]-data[offset+1])**2+(data[i+2]-data[offset+2])**2;
      if(dist>48*48)return;
      data[i+3]=0;
      queue[write++]=n;
    }
    visit(start);
    while(read<write) {
      const n=queue[read++];
      if(n%w)visit(n-1);
      if(n%w<w-1)visit(n+1);
      if(n>=w)visit(n-w);
      if(n<w*(h-1))visit(n+w);
    }
    return true;
  }
  function bounds({data,width:w,height:h}) {
    let left=w,top=h,right=-1,bottom=-1;
    for(let i=3,n=0;i<data.length;i+=4,n++)if(data[i]) {
      const x=n%w,y=Math.floor(n/w);
      left=Math.min(left,x);right=Math.max(right,x);
      top=Math.min(top,y);bottom=Math.max(bottom,y);
    }
    if(right>=left)return {x:left,y:top,w:right-left+1,h:bottom-top+1};
  }
})();
