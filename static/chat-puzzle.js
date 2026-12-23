// Full-size photo puzzles. The only shared photo reference is an existing
// chat attachment. Private pictures are decoded in this document only.
(() => {
  "use strict";
  const games=window.OrysaBoards;
  if(!games)return;
  const chat=document.querySelector(".direct-chat .conversation[data-poll-user]");
  const privatePhotos=new Map(), positions=new Map();
  let confirmed=null,decoded=null;
  // Magnetic pull toward the nearest unlocked tile centre. Hit testing stays
  // on the stationary cells so this never changes the user's intended pair.
  games.snapPiece=(cell,over,dx,dy)=>{
    if(over){
      const src=cell.getBoundingClientRect(),dest=over.getBoundingClientRect();
      const x=dest.left-src.left-dx,y=dest.top-src.top-dy;
      const radius=Math.max(12,Math.min(src.width,src.height)*.49);
      const pull=Math.max(0,1-Math.hypot(x,y)/radius);
      dx+=x*pull;dy+=y*pull;
    }
    cell.style.setProperty("--dx",dx+"px");
    cell.style.setProperty("--dy",dy+"px");
  };
  function clear(){
    privatePhotos.clear();positions.clear();confirmed=decoded=null;
    document.querySelectorAll(".pz-file").forEach(n=>n.value="");
    document.querySelectorAll(".pz-thumb").forEach(n=>n.remove());
  }
  chat?.addEventListener("chatdenied",clear);
  document.addEventListener("close",event=>{
    if(event.target.matches?.(".arena-room")&&!event.target.open){
      privatePhotos.clear();
      decoded=null;
    }
  },true);
  chat?.addEventListener("messagechange",({detail})=>{
    if(!detail.deleted||!decoded||decoded.source!=="/attach/"+detail.id)return;
    if(decoded.id<0)games.arena?.close(decoded.id);
    decoded=null;
  });
  document.addEventListener("orysa:chat-locked",clear);
  window.addEventListener("orysa:depart",clear);

  function el(root,tag,cls,text=""){
    const n=document.createElement(tag);
    n.className=cls;n.textContent=text;
    if(tag==="button")n.type="button";
    root.append(n);return n;
  }
  function remember(map,key,value,max){
    map.delete(key);map.set(key,value);
    if(map.size>max)map.delete(map.keys().next().value);
  }
  function picker(root){
    const file=el(root,"input","pz-file");
    file.type="file";file.hidden=true;
    file.accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif";
    return file;
  }
  async function decode(src){
    const image=new Image();
    image.src=src;
    await image.decode();
    // One still, shared across all tiles, even for high resolution camera rolls.
    const k=Math.min(1,1800/Math.max(image.naturalWidth,image.naturalHeight));
    const copy=document.createElement("canvas");
    copy.width=Math.max(1,Math.round(image.naturalWidth*k));
    copy.height=Math.max(1,Math.round(image.naturalHeight*k));
    copy.getContext("2d").drawImage(image,0,0,copy.width,copy.height);
    return copy;
  }
  async function read(file){
    if(!file?.size||!/\.(png|jpe?g|webp|hei[cf])$/i.test(file.name))throw new Error();
    const src=URL.createObjectURL(file);
    try{return await decode(src);}
    finally{URL.revokeObjectURL(src);}
  }
  const invalid=t=>t("Не вдалося відкрити фото. Спробуй JPEG, PNG або WebP.",
                     "Could not open this photo. Try JPEG, PNG or WebP.");

  // Hand a file the user chose to the existing attachment review. It has its
  // own explicit Send/Cancel controls, receipt, compression and server limits.
  function review({hub,box,options,warning,t},file){
    const input=document.querySelector(".attach-menu .attach-ic-photo ~ input.attach-input");
    const dialog=document.querySelector("dialog.attachment-review");
    if(!input||!dialog||dialog.open)return;
    try{
      // The standard picker clears its FileList when the preview opens.
      // Give it a separate list so cancelling never clears the solo choice.
      const selection=new DataTransfer();
      selection.items.add(file.files[0]);
      input.files=selection.files;
      input.dispatchEvent(new Event("change"));
    }catch{}
    if(!dialog.open){
      warning.textContent=t("Спершу надішли фото через «+» у чаті.","Send your photo using + in chat first.");
      return;
    }
    // app.js emits this on confirmed delivery just after closing its review.
    let sent=null;
    function receipt(e){if(!dialog.open)sent=e.detail;}
    box.addEventListener("chatattachment",receipt);
    dialog.addEventListener("close",()=>{
      box.removeEventListener("chatattachment",receipt);
      if(!sent||!hub.open||!file.isConnected||!box.isConnected)return;
      confirmed={photo:sent,size:options.size,wide:options.wide};
      hub.close();
      games.restart?.("puzzle");
    },{once:true});
  }

  games.puzzleOptions=setup=>{
    const {body,options,images,photoURL,box,deleted,warning,t,existing}=setup;
    const form=el(body,"div","pz-options");
    const resume=confirmed;confirmed=null;
    const prompt=el(form,"div","pz-caption",t("Зображення","Picture"));
    const phone=el(prompt,"button","pz-phone",t("＋ Фото з телефону","＋ Device photo"));
    const file=picker(form);
    const strip=el(form,"div","ob-images");
    const choices=Object.keys(images).map(image=>({image}));
    const photos=new Set();
    if(resume?.photo)photos.add(resume.photo);
    for(const img of [...box.querySelectorAll(".mine img.chat-photo")].reverse()){
      const id=Number(img.getAttribute("src")?.match(/^\/attach\/(\d+)$/)?.[1]);
      if(id)photos.add(id);
      if(photos.size>=12)break;
    }
    for(const photo of photos)if(!deleted.has(photo))choices.push({image:"photo",photo});
    const note=el(form,"p","pair-help pz-note");
    note.setAttribute("role","status");
    let selected=null,local=null,loading=false,launch=null;
    setup.hub.addEventListener("close",()=>{
      file.value="";local=launch=null;
      phone.querySelector("canvas")?.remove();
    },{once:true});
    function choose(item,node){
      warning.textContent="";
      selected=node;
      for(const choice of strip.children)choice.setAttribute("aria-pressed",String(node===choice));
      phone.setAttribute("aria-pressed",String(node===phone));
      delete options.photo;delete options.wide;
      Object.assign(options,item);
      note.textContent=item.image==="local"?
        t("Соло — фото лише на пристрої. Для гри вдвох підтвердь надсилання, потім запроси друга.",
          "Solo keeps the photo on this device. For two, confirm sending it, then invite your friend."):
        item.image==="photo"?t("Вибрано твоє фото з цього чату.","Your photo from this chat is selected."):
        t("Вибери зразок, фото з чату чи з телефону.","Choose a sample, a chat photo or one from your device.");
    }
    for(const item of choices){
      const btn=el(strip,"button","ob-choice");
      const img=el(btn,"img","");
      img.alt=({journey:t("На заході сонця","Sunset"),loft:t("Лофт","Loft"),moon:t("Чотири образи Місо","Miso’s four looks")})[item.image] ||
        t("Фото з чату ","Chat photo ")+(strip.childElementCount-3);
      img.src=photoURL(item);
      btn.onclick=()=>choose(item,btn);
      if(resume?.photo&&item.photo===resume.photo){
        btn.click();strip.scrollLeft=btn.offsetLeft-strip.offsetLeft;
      }
    }
    if(!selected)strip.firstChild.click();
    phone.onclick=()=>file.click();
    file.onchange=async()=>{
      const chosen=file.files[0];
      if(!chosen)return;
      loading=true;phone.disabled=true;
      try{
        const picture=await read(chosen);
        if(!form.isConnected||file.files[0]!==chosen)return;
        local=picture;
        const thumb=el(phone,"canvas","pz-thumb");
        thumb.width=thumb.height=56;
        const edge=Math.min(local.width,local.height);
        thumb.getContext("2d").drawImage(local,(local.width-edge)/2,(local.height-edge)/2,edge,edge,0,0,56,56);
        phone.replaceChildren(thumb,t("Змінити фото","Change photo"));
        choose({image:"local"},phone);
      }catch{
        if(selected===phone)strip.firstChild.click();
        warning.textContent=invalid(t);
      }finally{loading=false;phone.disabled=false;}
    };
    el(form,"div","pz-caption",t("Кількість частинок","Piece count"));
    const row=el(form,"div","pz-count");
    const small=el(row,"div","ob-sizes"),large=el(row,"div","pz-sizes");
    for(const n of [3,4,30,40,50]){
      const btn=el(n<5?small:large,"button","",String(n<5?n*n:n));
      btn.dataset.size=n;
      btn.onclick=()=>{
        options.size=n;
        row.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(btn===b)));
      };
      if(n===(resume?.size||3))btn.click();
    }
    return {
      ready(solo){
        if(existing&&!solo)return true;
        if(loading){warning.textContent=t("Готуємо фото…","Preparing photo…");return false;}
        const img=selected.querySelector("img");
        const wide=selected===phone?local.width>local.height:
          img.naturalWidth?img.naturalWidth>img.naturalHeight:resume?.wide;
        if(wide&&options.size>=30)options.wide=true;
        else delete options.wide;
        if(!solo&&options.image==="local"){review(setup,file);return false;}
        launch=solo&&options.image==="local"?local:null;
        return true;
      },
      bind(id){
        if(launch)remember(privatePhotos,id,launch,2);
      }
    };
  };

  games.photoPuzzle=(root,s,move,t,photoURL)=>{
    const {tiles,scores,image,size,last}=s.board;
    const cols=s.board.cols||size,rows=s.board.rows||size,done=s.status==="complete";
    const source=image==="local"?null:photoURL(s.board);
    const count=scores[0]+scores[1], reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
    let view=positions.get(s.id);
    if(!view||view.source!==source){
      view={source,zoom:0,x:.5,y:.5,numbers:false,preview:false,pick:null};
      remember(positions,s.id,view,20);
    }
    if(view.pick!==null&&view.piece!==tiles[view.pick])view.pick=null;
    root.classList.add("pz-stage");
    const viewport=el(root,"div","pz-window");
    const surface=el(viewport,"div","pz-surface");
    const board=el(surface,"div","pz-board");
    board.style.setProperty("--cols",cols);board.style.setProperty("--rows",rows);
    board.setAttribute("role","group");
    board.setAttribute("aria-label",t("Фотопазл","Photo puzzle"));
    const controls=el(root,"div","pz-tools");
    const summary=el(controls,"div","pz-summary");
    const amount=el(summary,"strong","",Math.floor(count/tiles.length*100)+"%");
    amount.setAttribute("aria-label",t("Зібрано ","Solved ")+count+" / "+tiles.length);
    const track=el(summary,"div","pz-track");
    el(track,"i","").style.width=count/tiles.length*100+"%";
    const pan=el(summary,"button","pz-pan",t("Рухати фото","Pan image"));
    const actions=el(controls,"div","pz-actions");
    const minus=el(actions,"button","pz-zoom-out","−");
    const plus=el(actions,"button","pz-zoom-in","+");
    minus.setAttribute("aria-label",t("Зменшити","Zoom out"));
    plus.setAttribute("aria-label",t("Збільшити","Zoom in"));
    const numbers=el(actions,"button","pz-numbers","123");
    numbers.setAttribute("aria-label",t("Номери частинок","Show piece numbers"));
    const hint=el(actions,"button","pz-hint ob-hint",t("Підказка","Hint"));
    const preview=el(actions,"button","pz-preview ob-preview");
    const text=el(controls,"div","pz-text");
    text.setAttribute("role","status");
    const instructions=t("Перетягни частинку або торкнися двох.","Drag a piece or tap two to swap.");
    let busy=false,drag=null,blockClick=false,suggestion=[],picture,ratio=cols/rows,frame=0;
    let restoring=false,settled=0;
    const cells=[];
    function update(){
      if(done){view.preview=false;view.pick=null;}
      const show=view.preview;
      numbers.setAttribute("aria-pressed",String(view.numbers));
      preview.setAttribute("aria-pressed",String(show));
      preview.textContent=show?t("До гри","Play"):t("Зразок","Preview");
      hint.disabled=show||busy;
      numbers.disabled=show;
      hint.hidden=preview.hidden=numbers.hidden=done;
      plus.disabled=view.zoom>=3;
      minus.disabled=view.zoom===0;
      pan.hidden=!view.zoom||done||show;
      if(!view.zoom)view.pan=false;
      pan.setAttribute("aria-pressed",String(!!view.pan));
      board.classList.toggle("pz-panning",!!view.pan);
      board.classList.toggle("pz-numbered",view.numbers&&!show&&!done);
      board.classList.toggle("pz-show",show||done);
      board.inert=show;
      text.textContent=done?t("Фото зібрано!","Photo complete!"):
        show?t("Оригінал фото","Original picture"):
        view.pan?t("Проведи пальцем по фото. Торкнися двох частинок для обміну.",
          "Swipe to pan. Tap two pieces to swap."):
        suggestion.length?t("Торкнися другої підсвіченої частинки.","Tap the other highlighted piece."):
        view.pick!==null?t("Вибери місце для частинки №","Pick a spot for piece ")+(view.piece+1):instructions;
      for(const [i,cell] of cells.entries()){
        cell.setAttribute("aria-pressed",String(view.pick===i));
        cell.classList.toggle("pz-pair",suggestion.includes(i));
      }
    }
    function centre(x,y){
      viewport.scrollLeft=x*surface.offsetWidth-viewport.clientWidth/2;
      viewport.scrollTop=y*surface.offsetHeight-viewport.clientHeight/2;
    }
    function layout(){
      if(!root.isConnected){resize.disconnect();return;}
      root.classList.toggle("pz-wide",root.clientWidth>root.clientHeight*1.23&&root.clientWidth>460);
      const w=viewport.clientWidth-14,h=viewport.clientHeight-14;
      if(w<=0||h<=0)return;
      const width=Math.min(w,h*ratio)*(1+view.zoom*.55);
      restoring=true;
      board.style.width=Math.floor(width)+"px";
      board.style.height=Math.floor(width/ratio)+"px";
      centre(view.x,view.y);
      cancelAnimationFrame(settled);
      settled=requestAnimationFrame(()=>{restoring=false;});
    }
    const resize=new ResizeObserver(layout);
    resize.observe(root);resize.observe(viewport);
    viewport.onscroll=()=>{
      if(!restoring&&root.isConnected){
        view.x=(viewport.scrollLeft+viewport.clientWidth/2)/surface.offsetWidth;
        view.y=(viewport.scrollTop+viewport.clientHeight/2)/surface.offsetHeight;
      }
    };
    function zoom(change){
      view.zoom=Math.min(3,Math.max(0,view.zoom+change));
      if(!view.zoom){view.x=view.y=.5;}
      else if(view.pick!==null){
        view.x=(view.pick%cols+.5)/cols;
        view.y=(Math.floor(view.pick/cols)+.5)/rows;
      }
      layout();update();
    }
    plus.onclick=()=>zoom(1);
    minus.onclick=()=>zoom(-1);
    pan.onclick=()=>{cancel();view.pan=!view.pan;update();};

    // Cut one decoded source into integer pixel tiles. No per-tile fetch,
    // independent decoding, persistent browser cache or chat uploads.
    function paint(){
      if(!picture||!root.isConnected)return;
      const w=picture.width,h=picture.height;
      // Keep the original frame for normal portrait and landscape photos.
      // Only crop extreme panoramas that would leave unplayably thin tiles.
      ratio=Math.min(2.3,Math.max(.43,w/h));
      const sw=Math.min(w,h*ratio),sh=Math.min(h,w/ratio);
      const k=Math.min(1,1440/Math.max(sw,sh));
      const tw=Math.max(1,Math.round(k*sw/cols)),th=Math.max(1,Math.round(k*sh/rows));
      for(const [index,cell] of cells.entries()){
        const piece=view.preview?index:tiles[index];
        const face=cell.firstChild;
        face.width=tw;face.height=th;
        face.getContext("2d").drawImage(picture,
          (w-sw)/2+piece%cols*sw/cols,(h-sh)/2+Math.floor(piece/cols)*sh/rows,
          sw/cols,sh/rows,0,0,tw,th);
      }
      layout();
      board.hidden=false;
      board.classList.add("pz-loaded");
      update();
    }
    async function swap(a,b){
      if(busy||done||view.preview||a===b||tiles[a]===a||tiles[b]===b)return;
      busy=true;view.pick=null;suggestion=[];
      update();
      const data={a,b};
      if(tiles.length>=30)data.expect=[tiles[a],tiles[b]];
      try{await move(data);}
      finally{if(root.isConnected){busy=false;update();}}
    }
    function pick(i){
      if(done||busy||view.preview||!picture||tiles[i]===i)return;
      const a=view.pick;
      if(a!==null&&a!==i){swap(a,i);return;}
      view.pick=a===null?i:null;view.piece=tiles[i];
      suggestion=[];update();
    }
    for(const [index,piece] of tiles.entries()){
      const cell=el(board,"button","pz-cell");
      cells.push(cell);
      cell.dataset.slot=index;cell.dataset.piece=piece;
      cell.disabled=index===piece;
      cell.setAttribute("aria-label",t("Місце ","Slot ")+(index+1)+t(", частинка ",", piece ")+(piece+1));
      if(last?.includes(index)&&!reduced)cell.classList.add("pz-last");
      el(cell,"canvas","pz-face").setAttribute("aria-hidden","true");
      el(cell,"span","pz-id",String(piece+1)).setAttribute("aria-hidden","true");
      cell.onclick=e=>{
        if(blockClick&&e.detail){blockClick=false;return;}
        pick(index);
      };
      cell.onkeydown=e=>{
        const delta=({ArrowRight:1,ArrowLeft:-1,ArrowDown:cols,ArrowUp:-cols})[e.key];
        if(!delta)return;
        e.preventDefault();
        for(let i=index+delta;cells[i];i+=delta){
          if(!cells[i].disabled){cells[i].focus();break;}
        }
      };
    }
    function cancel(){
      if(!drag)return;
      cancelAnimationFrame(frame);
      drag.cell.classList.remove("pz-drag");
      drag.cell.style.removeProperty("--dx");
      drag.cell.style.removeProperty("--dy");
      drag.over?.classList.remove("pz-target");drag=null;
    }
    // Auto-pan the magnified board as a dragged piece approaches its edge.
    function position(){
      if(!root.isConnected||!drag?.moved)return;
      const {x,y,cell}=drag, box=viewport.getBoundingClientRect();
      const speed=(v,min,max)=>v<min+25?-9:v>max-25?9:0;
      const dx=speed(x,box.left,box.right),dy=speed(y,box.top,box.bottom);
      const sx=viewport.scrollLeft,sy=viewport.scrollTop;
      if(view.zoom){viewport.scrollBy(dx,dy);}
      const next=document.elementFromPoint(x,y)?.closest(".pz-cell:enabled");
      const over=next?.parentElement===board&&next!==cell?next:null;
      games.snapPiece(cell,over,x-drag.x0+viewport.scrollLeft-drag.sx,y-drag.y0+viewport.scrollTop-drag.sy);
      if(over!==drag.over){
        drag.over?.classList.remove("pz-target");
        drag.over=over;over?.classList.add("pz-target");
      }
      cancelAnimationFrame(frame);
      if(sx!==viewport.scrollLeft||sy!==viewport.scrollTop)frame=requestAnimationFrame(position);
    }
    board.onpointerdown=e=>{
      const cell=e.target.closest(".pz-cell:enabled");
      if(!cell||busy||drag||!e.isPrimary||e.button!==0||view.preview||view.pan||!picture)return;
      blockClick=false;
      drag={cell,id:e.pointerId,x0:e.clientX,y0:e.clientY,sx:viewport.scrollLeft,sy:viewport.scrollTop};
      cell.setPointerCapture(e.pointerId);
    };
    board.onpointermove=e=>{
      if(e.pointerId!==drag?.id)return;
      if(!drag.moved&&Math.hypot(e.clientX-drag.x0,e.clientY-drag.y0)<7)return;
      drag.moved=true;drag.x=e.clientX;drag.y=e.clientY;
      drag.cell.classList.add("pz-drag");position();
    };
    board.onpointerup=e=>{
      if(e.pointerId!==drag?.id)return;
      if(drag.moved){drag.x=e.clientX;drag.y=e.clientY;position();}
      const {cell,moved,over}=drag;
      cancel();
      if(!moved)return;
      blockClick=true;
      if(over)swap(+cell.dataset.slot,+over.dataset.slot);
    };
    board.onpointercancel=board.onlostpointercapture=e=>{if(drag?.id===e.pointerId)cancel();};
    preview.onclick=()=>{cancel();view.preview=!view.preview;paint();};
    numbers.onclick=()=>{view.numbers=!view.numbers;update();};
    hint.onclick=()=>{
      const start=view.pick??tiles.findIndex((v,i)=>v!==i);
      if(start<0)return;
      view.pick=start;view.piece=tiles[start];
      suggestion=[start,tiles[start]];update();
      if(view.zoom)zoom(-3);
    };
    if(last&&s.status!=="closed"&&view.revision!==s.revision&&view.revision!==undefined){
      root.sound?.(done?"goal":last.some(i=>tiles[i]===i)?"bump":"strike");
    }
    view.revision=s.revision;
    layout();update();
    function missing(){
      if(!root.isConnected)return;
      board.hidden=true;
      text.textContent=image==="local"?t("Повторно вибери фото на цьому пристрої.","Select the photo again on this device."):
        t("Не вдалося завантажити фото.","Could not load the photo.");
      const retry=el(surface,"button","pz-retry",image==="local"?t("Вибрати фото","Choose photo"):t("Повторити","Retry"));
      if(image==="local"){
        const input=picker(surface);
        retry.onclick=()=>input.click();
        input.onchange=async()=>{
          try{
            const local=await read(input.files[0]);
            if(!root.isConnected)return;
            remember(privatePhotos,s.id,local,2);
            picture=local;retry.remove();input.remove();paint();
          }catch{text.textContent=invalid(t);}
        };
      }else retry.onclick=()=>{retry.remove();load();};
    }
    async function load(){
      try{
        if(source){
          // Private attachment responses cannot rely on the HTTP cache.
          // Keep only the current board's decoded picture between moves.
          if(decoded?.id!==s.id||decoded.source!==source)
            decoded={id:s.id,source,picture:decode(source)};
          picture=await decoded.picture;
        }else picture=privatePhotos.get(s.id);
        if(!picture)return missing();
        paint();
      }catch{
        if(decoded?.id===s.id)decoded=null;
        missing();
      }
    }
    load();
  };
})();
