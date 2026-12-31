const maxSeconds = 180;
const isVideo = file => /\.(mov|mp4|webm)$/i.test(file.name) || /^video\/(mp4|webm|quicktime)$/i.test(file.type);
const needsExport = file => file.size > 25 * 1048576 || /\.mov$/i.test(file.name) || file.type === "video/quicktime";
function draftKey(){
  const profile=document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  return profile&&"orysa.oc:"+profile+":"+location.pathname+location.search;
}

// Only update the draft once the browser has accepted the file. A failed
// transfer should leave the editor open and the previous filter in place.
function attachVideo(input,file,filter=null){
  const form=input.form;
  if(!input.isConnected||!form)return false;
  try{
    const transfer=new DataTransfer();
    transfer.items.add(file);
    input.files=transfer.files;
    if(input.files[0]?.size!==file.size)return false;
    let grade=form.querySelector('input[name="video_filter"]');
    if(filter===null)grade?.remove();
    else{
      if(!grade){
        grade=document.createElement("input");
        grade.type="hidden";
        grade.name="video_filter";
        form.append(grade);
      }
      grade.value=filter;
    }
    input.dispatchEvent(new CustomEvent("change",{bubbles:true,detail:{orysaVideoReady:true,edited:true}}));
    return true;
  }catch{return false}
}

// The original file picker lives outside the post form. Only a verified copy can be attached.
export function editVideo(input, uk, workerUrl) {
  const t = (a,b) => uk ? a : b;
  const encode = !!(window.Worker && window.VideoEncoder && window.VideoDecoder);
  const timeline = !!(window.MediaRecorder && window.AudioContext && HTMLCanvasElement.prototype.captureStream);
  const dialog = document.createElement("dialog");
  dialog.className = "story-review";
  dialog.dataset.testid = "video-editor";
  const make = (tag, text="", parent=dialog) => {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.append(el);
    return el;
  };
  const button = (text,primary=false) => {
    const b=make("button",text);
    b.type="button";
    b.className="btn "+(primary?"btn-primary":"btn-secondary");
    return b;
  };
  const title=make("h2",t("Інструменти монтажу","Editing tools"));
  dialog.setAttribute("aria-label",title.textContent);
  // The default quick action comes first in both visual and keyboard order.
  // The other edit modes can still choose their own source or reuse this clip.
  const pick=button(t("Вибрати відео","Choose video"));
  const file=document.createElement("input");
  file.type="file";
  file.accept=".mp4,.mov,.webm,video/mp4,video/webm,video/quicktime";
  file.hidden=true;
  dialog.append(file);
  pick.classList.add("quick-pick");
  pick.onclick=()=>file.click();
  const stage=make("div");
  const video=document.createElement("video");
  stage.className="cut-stage";
  // The quick editor has several ways to open a nested tool. Serialize
  // those launches while the enhanced timeline module is loading, without
  // natively disabling the trigger that needs to receive focus on return.
  const toolLaunchers=[];
  let toolLoading=false;
  const canLaunch=trigger=>dialog.open && dialog.isConnected &&
    !trigger.disabled && trigger.getClientRects().length &&
    [...document.querySelectorAll("dialog[open]")].at(-1)===dialog;
  async function launchTool(trigger,prepare,open,failure){
    if(toolLoading || !canLaunch(trigger))return;
    toolLoading=true;
    const clearLoading=()=>{
      for(const b of toolLaunchers)b.removeAttribute("aria-disabled");
      trigger.removeAttribute("aria-busy");
    };
    for(const b of toolLaunchers)b.setAttribute("aria-disabled","true");
    trigger.setAttribute("aria-busy","true");
    video.pause();
    try{
      const core=prepare?await prepare():null;
      if(!canLaunch(trigger))return;
      clearLoading();
      trigger.focus({preventScroll:true});
      open(core);
    }catch{
      if(canLaunch(trigger)){
        if(failure)failure();
        else status.textContent=t("Не вдалося відкрити монтаж","Could not open editing tool");
      }
    }finally{
      clearLoading();
      toolLoading=false;
    }
  }
  if(location.pathname==="/video-editor" || input.form?.matches(".composer-form")){
    const full=button(t("Повний монтаж в OpenCut","Full OpenCut editor"));
    full.classList.add("oc-full");
    const key=draftKey();
    let last="";
    try{if(key)last=sessionStorage.getItem(key)||""}catch{}
    const resume=button(t("Продовжити монтаж","Resume editing"));
    resume.classList.add("oc-resume");
    resume.hidden=!last;
    toolLaunchers.push(full,resume);
    const launch=(trigger,id)=>launchTool(trigger,null,()=>{
      openClassic(input,id?null:result||original,id,t,close,value=>{
        last=value;resume.hidden=!key||!last;
        try{if(key)sessionStorage.setItem(key,value)}catch{}
      });
    });
    full.onclick=()=>launch(full,"");
    resume.onclick=()=>launch(resume,last);
  }
  if(timeline){
    const pro=button(t("Рух і субтитри","Motion & captions"));
    pro.classList.add("oc-pro");
    pro.onclick=()=>launchTool(pro,()=>{
      const url=new URL("./opencut-classic.js",import.meta.url);
      url.search=new URL(import.meta.url).search;
      return import(url.href);
    },core=>timelineStudio(input,result||original,t,close,core),()=>{
      pro.textContent=t("Повторити запуск OpenCut","Retry OpenCut tools");
    });
    const multi=button(t("З’єднати кліпи","Join clips"));
    multi.classList.add("oc-open");
    toolLaunchers.push(pro,multi);
    multi.onclick=()=>launchTool(multi,null,()=>timelineStudio(input,result||original,t,close));
  }
  const FILTERS = [
    ["none", "Без фільтра", "None", "none"],
    ["dawn", "Світанок", "Dawn", "url(#grade-dawn)"],
    ["plum", "Сливова ніч", "Plum night", "url(#grade-plum)"],
    ["warm", "Теплий", "Warm", "url(#grade-warm)"],
    ["mono", "Чорно-білий", "Mono", "url(#grade-mono)"],
    ["soft", "М'який", "Soft", "url(#grade-soft)"],
    ["vivid", "Яскравий", "Vivid", "url(#grade-vivid)"],
    ["fade", "Вицвілий", "Fade", "url(#grade-fade)"],
    ["night", "Ніч", "Night", "url(#grade-night)"]
  ];
  let filterId = "none";
  const filters = make("div");
  filters.className = "video-filters";
  filters.setAttribute("role", "group");
  filters.setAttribute("aria-label", t("Фільтр", "Filter"));
  const filterButtons = FILTERS.map(([id, ukLabel, enLabel, css]) => {
    const chip = button(t(ukLabel, enLabel));
    chip.className = "video-filter";
    chip.setAttribute("aria-pressed", id === "none" ? "true" : "false");
    chip.onclick = () => {
      filterId = id;
      video.style.filter = css;
      for (const other of filterButtons) other.setAttribute("aria-pressed", String(other === chip));
    };
    filters.append(chip);
    return chip;
  });
  filters.hidden=true;
  video.playsInline=video.controls=true;
  const info=make("small",t("Локально · до 1 ГБ · фрагмент до 180 с · результат до 25 МіБ","On device · up to 1 GB · 180 s clip · 25 MiB output"));
  const time=label=>{
    const el=make("input","",make("label",label));
    el.type="number"; el.min="0"; el.step="any"; el.inputMode="decimal";
    return el;
  };
  const start=time(t("Початок, с","Start, s")),end=time(t("Кінець, с","End, s"));
  start.value="0";
  end.placeholder=t("До кінця","To end");
  const format=make("select");
  format.setAttribute("aria-label",t("Формат","Format"));
  const keep=new Option(t("Оригінал без стиснення","Original without compression"),"original");
  format.add(keep);
  format.add(new Option("MP4 · H.264","mp4"));
  format.add(new Option("WebM · VP9","webm"));
  const times=make("div");
  times.className="cut-times";
  times.append(start.parentElement,end.parentElement);
  format.before(times);
  const preview=button(t("Переглянути фрагмент","Preview clip"));
  preview.classList.add("cut-preview");
  let previewing=false;
  preview.onclick=()=>{
    if(!video.paused){video.pause();return;}
    if(!result && (+start.value>=video.duration || end.value && +end.value<=+start.value)){
      status.textContent=t("Перевірте час початку й кінця","Check start and end");return;
    }
    video.currentTime=result?0:+start.value;
    previewing=true;
    video.play().catch(()=>{status.textContent=t("Не вдалося відтворити відео","Cannot play video");});
  };
  video.ontimeupdate=()=>{
    if(previewing&&!result&&end.value&&video.currentTime>=+end.value)video.pause();
  };
  video.onplay=()=>{preview.textContent=t("Пауза","Pause");};
  video.onpause=()=>{previewing=false;preview.textContent=t("Переглянути фрагмент","Preview clip");};
  const status=make("small");
  status.setAttribute("role","status");
  const cancel=button(t("Скасувати","Cancel"));
  const run=button(t("Стиснути","Compress"),true);
  const actions=make("div");
  actions.className="cut-actions";
  actions.append(cancel,run);
  const credits=make("small");
  credits.className="cut-credits";
  function layout(ready){
    filters.hidden=!ready;
    times.hidden=format.hidden=preview.hidden=!ready||!encode;
    run.hidden=!ready;
    pick.textContent=ready?t("Замінити відео","Change video"):t("Вибрати відео","Choose video");
    if(!encode){
      if(!timeline)file.accept="video/mp4,video/webm";
      const convert = ready && needsExport(original);
      info.textContent=convert ? t("Скоротіть відео до 180 с і експортуйте до 25 МіБ.","Trim to 180 s and export up to 25 MiB.") :
        t("MP4 або WebM до 25 МіБ. Доступні фільтри.","MP4 or WebM up to 25 MiB. Filters available.");
      run.textContent=convert?t("Обрізати й експортувати","Trim and export"):t("Готово · прикріпити","Done · attach");
      filters.hidden=!ready||convert;
    }
  }
  layout(false);
  const license=make("a","Mediabunny 1.66.8 · MPL 2.0",credits);
  license.href="/static/mediabunny-license.txt"; license.target="_blank"; license.rel="noopener";
  credits.append(" · ");
  const source=make("a",t("Вихідний код","Source"),credits);
  source.href="https://registry.npmjs.org/mediabunny/-/mediabunny-1.66.8.tgz";
  source.rel="noreferrer"; source.target="_blank";
  let original, result, url, worker, timer;
  const size=f=>(f.size/1048576).toFixed(2);
  function stop(){
    clearTimeout(timer);
    worker?.terminate(); worker=null;
    for(const el of [pick,start,end,format,run,preview, ...filterButtons]) el.disabled=false;
  }
  function release(){
    video.pause(); video.removeAttribute("src"); video.load(); video.remove();
    if(url) URL.revokeObjectURL(url);
    url=null;
  }
  function show(f){
    release();
    url=URL.createObjectURL(f); video.src=url; stage.append(video);
  }
  function reset(){
    if(result) show(original);
    result=null;
    updateFormat();
    status.textContent="";
  }
  function updateFormat(){
    if(!encode)return;
    // The filter is already applied by the post player. Preserve the bytes of
    // a compatible clip unless the user trims it or requests another format.
    const uncut=original && !video.error && start.value==="0" &&
      (!Number.isFinite(video.duration) || video.duration<=maxSeconds) &&
      (!end.value || +end.value===Math.floor(video.duration*1000)/1000);
    keep.disabled=!uncut||needsExport(original);
    if(keep.disabled && format.value==="original"){
      format.value=original?.type==="video/webm"?"webm":"mp4";
    }
    run.textContent=format.value==="original"?t("Готово · прикріпити","Done · attach"):t("Стиснути","Compress");
    // Wait until the browser recognizes a video track before passing through
    // an original. Conversion can still try files without native playback.
    run.disabled=format.value==="original" && !video.readyState;
  }
  function choose(f){
    if(!f)return;
    reset(); release(); original=null; run.disabled=true;layout(false);
    if(!f.size || f.size>1e9 || !isVideo(f)){
      status.textContent=t("Обери MP4, MOV або WebM до 1 ГБ","Choose MP4, MOV or WebM up to 1 GB");return;
    }
    if(!encode && !timeline && needsExport(f)){
      status.textContent=t("Виберіть MP4 або WebM до 25 МіБ","Select MP4 or WebM up to 25 MiB");return;
    }
    original=f; run.disabled=false;layout(true);
    const saved=f===input.files[0]?input.form?.querySelector('[name="video_filter"]')?.value:null;
    filterButtons[Math.max(0,FILTERS.findIndex(([id])=>id===saved))].click();
    start.value="0"; end.value="";
    format.value="original";
    updateFormat();
    status.textContent=size(f)+t(" МіБ"," MiB");
    show(f);
  }
  video.onloadedmetadata=()=>{
    if(result || worker)return;
    if(!end.value && Number.isFinite(video.duration)){
      if(video.duration>maxSeconds){
        status.textContent=t("Вибери фрагмент до 180 с. Оригінал не зміниться.","Select a clip up to 180 s. The original will not change.");
      }else end.value=Math.floor(video.duration*1000)/1000;
    }
    if(!video.videoWidth)format.value="mp4";
    updateFormat();
  };
  video.onerror=()=>{
    if(url && video.src===url){
      if(!result && !worker)updateFormat();
      status.textContent=t("Попередній перегляд недоступний. Спробуй MP4 у форматі H.264.","Preview unavailable. Try an H.264 MP4.");
    }
  };
  file.onchange=()=>{choose(file.files[0]);file.value="";};
  for(const el of [start,end,format])el.oninput=reset;
  start.onchange=()=>{if(video.readyState)video.currentTime=+start.value};
  const close=()=>dialog.close();
  cancel.onclick=close;
  dialog.onclose=()=>{
    stop();release();dialog.remove();window.removeEventListener("pagehide",close);
  };
  window.addEventListener("pagehide",close);
  run.onclick=()=>{
    if(!encode && original && needsExport(original)){
      if(timeline)launchTool(run,null,()=>timelineStudio(input,original,t,close));
      return;
    }
    if(original && (!encode || (format.value==="original" && !keep.disabled)))result=original;
    if(result){
      if(attachVideo(input,result,filterId))close();
      else status.textContent=t("Не вдалося прикріпити відео","Could not attach video");
      return;
    }
    if(!original)return;
    if((Number.isFinite(video.duration)&&+start.value>=video.duration) || !start.value || !start.checkValidity() || !end.checkValidity() ||
      (end.value && +end.value<=+start.value) || (end.value ? +end.value : video.duration)-start.value>maxSeconds){
      status.textContent=t("Перевір межі фрагмента до 180 с","Check clip range (up to 180 s)");return;
    }
    video.pause();
    const fmt=format.value;
    const fail=msg=>{stop();status.textContent=msg};
    const retry=t("Спробуй інший формат або коротший фрагмент","Try a different format or shorter clip");
    try{
      for(const el of [pick,start,end,format,run,preview, ...filterButtons])el.disabled=true;
      status.textContent=t("Підготовка…","Preparing…");
      worker=new Worker(workerUrl,{type:"module"});
      timer=setTimeout(()=>fail(retry),600000);
      worker.onmessageerror=worker.onerror=()=>fail(retry);
      worker.onmessage=({data:d})=>{
        if(d.error)return fail(uk?d.error:retry);
        if("progress" in d){status.textContent=Math.round(d.progress*100)+"%";return}
        if(!d.blob?.size || d.blob.size>25*1048576 || d.blob.type!=="video/"+fmt || !d.metrics)return fail(retry);
        stop();
        result=new File([d.blob],"orysa."+fmt,{type:d.blob.type});
        show(result);
        run.textContent=input.files.length?t("Замінити вкладення","Replace attachment"):t("Готово · прикріпити","Done · attach");
        status.textContent=size(original)+" → "+size(result)+t(" МіБ · "," MiB · ")+d.metrics.width+" × "+d.metrics.height;
      };
      worker.postMessage({file:original,fmt,start:+start.value,end:end.value?+end.value:null,rate:0});
    }catch{fail(retry)}
  };
  run.disabled=true;
  document.body.append(dialog);
  dialog.showModal();
  if(input.files[0] && isVideo(input.files[0]))choose(input.files[0]);
}

function timelineStudio(input, source, t, finish, core=null) {
  const d=document.createElement("dialog");
  d.className=core?"ory-cut oc-enhanced":"ory-cut";
  d.setAttribute("aria-label",t("Монтажна студія","Timeline studio"));
  document.body.append(d);
  const el=(tag,parent,cls="",text="")=>{
    const n=document.createElement(tag);
    n.className=cls;n.textContent=text;parent.append(n);return n;
  };
  const btn=(p,name,fn,cls="")=>{
    const b=el("button",p,cls,name);b.type="button";b.onclick=fn;return b;
  };
  const head=el("header",d);
  const back=btn(head,"‹ "+t("Назад","Back"),()=>d.close());
  el("strong",head,"",core?"ORYSA / OpenCut":"ORYSA / CUT");
  const save=btn(head,t("Експорт","Export"),()=>run(true),"oc-accent");
  const stage=el("div",d,"oc-stage");
  const canvas=el("canvas",stage);
  const ctx=canvas.getContext("2d",{alpha:false});
  const blank=btn(stage,"＋ "+t("Додати відео","Add footage"),()=>picker.click());
  const bar=el("div",d,"oc-bar");
  const play=btn(bar,"▶",()=>playing?stop():run(false));
  play.setAttribute("aria-label",t("Перегляд","Preview"));
  const time=el("output",bar);
  const undo=btn(bar,"↶",()=>{if(history.length){Object.assign(model,history.pop());render();}});
  undo.setAttribute("aria-label",t("Скасувати зміну","Undo"));
  const add=btn(bar,"＋ "+t("Кліп","Clip"),()=>picker.click());
  const picker=el("input",d);picker.type="file";picker.accept="video/*";picker.multiple=true;picker.hidden=true;
  const controls=el("div",d,"oc-controls");
  const tracks=el("div",controls,"oc-track");
  const lane=el("div",controls,"oc-captions");
  lane.hidden=true;
  const scrub=el("input",controls,"oc-scrub");scrub.type="range";scrub.step=".01";scrub.min="0";
  scrub.setAttribute("aria-label",t("Позиція","Playhead"));
  const tabs=el("nav",controls);
  const tools=el("div",controls,"oc-tools");
  const msg=el("small",controls);msg.setAttribute("role","status");
  const selected=(button,on)=>{button.classList.toggle("oc-active",on);button.setAttribute("aria-pressed",String(on));};
  const model={items:[],index:0,ratio:"9:16"};
  const history=[],assets=[];
  let tab=core?5:0,playing=false,busy=false,epoch=0,frame,rec,ac,mix,out,discard=false;
  const current=()=>model.items[model.index];
  const media=c=>assets[c.id].v;
  const length=c=>(c.end-c.start)/c.speed;
  const total=()=>model.items.reduce((n,c)=>n+length(c),0);
  const snap=()=>{history.push(JSON.parse(JSON.stringify(model)));if(history.length>40)history.shift()};
  const clock=n=>Math.floor(n/60)+":"+String(Math.floor(n%60)).padStart(2,"0")+"."+Math.floor(n*10%10);
  const colors=["none","grayscale(1)","sepia(.55) saturate(1.2)","saturate(1.6) contrast(1.12)","contrast(.88) brightness(1.12)"];
  function draw(c=current()){
    if(!c)return;
    const v=media(c),w=canvas.width,h=canvas.height;
    if(v.readyState<2)return;
    const p=Math.min(1,Math.max(0,(v.currentTime-c.start)/(c.end-c.start)));
    const motion=core&&c.motion?core.ease(p):0;
    const zoom=c.motion==="in"?1+motion*.32:c.motion==="out"?1.32-motion*.32:c.motion==="pan"?1.25:1;
    const s=Math.max(w/v.videoWidth,h/v.videoHeight)*c.zoom*zoom;
    const x=c.motion==="pan"?motion:.5;
    ctx.fillStyle="#090a0e";ctx.fillRect(0,0,w,h);
    ctx.save();ctx.filter=colors[c.filter];
    if(c.motion==="fade")ctx.globalAlpha=core.ease(Math.min(1,p*5,(1-p)*5));
    ctx.drawImage(v,(w-v.videoWidth*s)*x,(h-v.videoHeight*s)/2,v.videoWidth*s,v.videoHeight*s);
    ctx.restore();
    if(c.text){
      ctx.font="bold "+Math.round(w*.065)+"px sans-serif";ctx.textAlign="center";
      ctx.lineWidth=w*.009;ctx.strokeStyle="#000b";ctx.fillStyle="white";
      ctx.strokeText(c.text,w/2,h*c.y,w*.92);ctx.fillText(c.text,w/2,h*c.y,w*.92);
    }
    if(core&&c.cues?.length){
      const cue=c.cues.find(q=>q.start<=v.currentTime&&v.currentTime<q.end);
      if(cue){
        const font=Math.min(w*.053,h*.075);
        ctx.font="600 "+font+"px system-ui";ctx.textAlign="center";
        const lines=[];
        for(const part of cue.text.split("\n")){
          let text="";
          for(const word of part.split(/\s+/)){
            if(text&&ctx.measureText(text+" "+word).width>w*.87){lines.push(text);text="";}
            text+=(text?" ":"")+word;
          }
          if(text)lines.push(text);
        }
        const shown=lines.slice(0,4);
        const bottom=c.text&&c.y>.62?h*.27:h*.89;
        shown.forEach((line,i)=>{
          const y=Math.max(font*1.2*shown.length,bottom)-(shown.length-1-i)*font*1.22;
          const width=Math.min(w*.88,ctx.measureText(line).width)+font*.58;
          ctx.fillStyle="#050609ce";ctx.fillRect((w-width)/2,y-font,width,font*1.24);
          ctx.fillStyle="#fff";ctx.fillText(line,w/2,y,w*.88);
        });
      }
      if(lane.dataset.active!==(cue?.start.toString()||"")){
        lane.dataset.active=cue?.start.toString()||"";
        for(const chip of lane.children){
          const active=chip.dataset.start===lane.dataset.active;
          chip.classList.toggle("oc-active",active);chip.setAttribute("aria-current",String(active));
        }
      }
    }
    scrub.value=v.currentTime;
    const pos=model.items.slice(0,model.index).reduce((n,item)=>n+length(item),0)+Math.max(0,v.currentTime-c.start)/c.speed;
    time.textContent=clock(pos)+" / "+clock(total());
  }
  function seek(at){
    const c=current();if(!c)return;
    const v=media(c);
    v.currentTime=Math.max(c.start,Math.min(at,c.end));
    draw();
  }
  scrub.oninput=()=>seek(+scrub.value);
  function edit(fn){snap();fn();render();}
  function slider(name,key,min,max,step){
    const c=current(),label=el("label",tools),value=el("span",label);
    const r=el("input",label);r.type="range";r.min=min;r.max=max;r.step=step;r.value=c[key];
    const update=()=>value.textContent=name+" "+Number(c[key].toFixed(2));
    update();r.onpointerdown=snap;r.onkeydown=snap;
    r.oninput=()=>{
      c[key]=+r.value;update();
      if(key==="start"||key==="end"){scrub.min=c.start;scrub.max=c.end;seek(key==="end"?c.end-.04:c.start);}
      else draw();
    };
    r.onchange=()=>render(false);
  }
  function panel(){
    tools.replaceChildren();const c=current();if(!c)return;
    if(tab===0){
      slider(t("Від","In"),"start",0,c.end-.1,.01);
      slider(t("До","Out"),"end",c.start+.1,media(c).duration,.01);
      btn(tools,"✂ "+t("Розділити","Split"),()=>{
        const at=+scrub.value;
        if(at-c.start<.1||c.end-at<.1){msg.textContent=t("Перемістіть повзунок всередину кліпу","Move playhead inside clip");return}
        edit(()=>{model.items.splice(++model.index,0,{...c,start:at});c.end=at;});
      });
      for(const delta of [-1,1]){
        const i=model.index+delta;
        btn(tools,delta<0?"←":"→",()=>edit(()=>{model.items.splice(model.index,1);model.items.splice(i,0,c);model.index=i;})).disabled=!model.items[i];
      }
      btn(tools,t("Прибрати","Remove"),()=>edit(()=>{model.items.splice(model.index,1);model.index=Math.max(0,model.index-1);}));
    }else if(tab===1){
      const field=el("input",tools);field.placeholder=t("Текст на відео","Text on clip");field.maxLength=60;field.value=c.text;
      field.onfocus=snap;field.oninput=()=>{c.text=field.value;draw();undo.disabled=false;};
      slider(t("Висота","Position"),"y",.1,.92,.01);
    }else if(tab===2){
      [t("Оригінал","Original"),"Noir","Honey","Pop","Mist"].forEach((name,i)=>{
        btn(tools,name,()=>edit(()=>c.filter=i),c.filter===i?"oc-active":"").disabled=i>0&&!("filter" in ctx);
      });
    }else if(tab===3){
      slider(t("Гучність","Volume"),"volume",0,1,.05);
      slider(t("Швидкість","Speed"),"speed",.5,2,.05);
    }else if(core&&tab===5){
      for(const [id,label] of [["",t("Без руху","Still")],["in",t("Наближення","Push in")],
        ["out",t("Віддалення","Pull out")],["pan",t("Панорама","Pan")],["fade",t("Затемнення","Fade")]]){
        const b=btn(tools,label,()=>{snap();c.motion=id;render(false);seek((c.start+c.end)/2);},(c.motion||"")===id?"oc-active":"");
        b.dataset.motion=id;
      }
    }else if(core&&tab===6){
      const file=el("input",tools);file.type="file";file.hidden=true;file.accept=".srt,.ass";file.dataset.captions="1";
      btn(tools,t("Імпорт SRT / ASS","Import SRT / ASS"),()=>file.click(),"oc-accent");
      file.onchange=async()=>{
        const f=file.files[0];if(!f)return;
        try{
          if(f.size>524288)throw Error();
          const cues=core.captions(await f.text(),/\.ass$/i.test(f.name));
          if(!d.open||current()!==c||playing||busy)return;
          if(!cues.length||cues.length>2000||!cues.some(q=>q.start<c.end&&q.end>c.start))throw Error();
          edit(()=>{c.cues=cues;});
          seek(Math.max(c.start,cues.find(q=>q.start<c.end&&q.end>c.start).start));
        }catch{msg.textContent=t("Перевірте час, формат і розмір (до 512 КБ)","Check timing, format and size (512 KB max)");}
        file.value="";
      };
      if(c.cues?.length)btn(tools,t("Прибрати","Clear"),()=>edit(()=>delete c.cues));
      el("small",tools,"",t("Час від початку вихідного кліпу. Текст збережеться у відео.","Timed from source clip start. Captions are burned into the export."));
    }else{
      ["9:16","1:1","16:9",t("Оригінал","Original")].forEach(r=>btn(tools,r,()=>edit(()=>model.ratio=r),model.ratio===r?"oc-active":""));
      slider(t("Масштаб","Zoom"),"zoom",1,2,.01);
    }
  }
  const labels=[t("Монтаж","Cut"),t("Текст","Text"),t("Фільтри","Filters"),t("Звук і темп","Audio & speed"),t("Кадр","Frame"),t("Рух","Motion"),t("Субтитри","Captions")];
  for(const i of (core?[5,6,0,1,2,3,4]:[0,1,2,3,4])){
    const b=btn(tabs,labels[i],()=>{tab=i;render(false);b.scrollIntoView({inline:"nearest",block:"nearest"})});
    b.dataset.tool=i;
  }
  function captionLane(c){
    lane.replaceChildren();lane.dataset.active="";
    const visible=c?.cues?.filter(q=>q.start<c.end&&q.end>c.start)||[];
    lane.hidden=!visible.length;
    for(const q of visible){
      const chip=btn(lane,q.text.slice(0,42),()=>{if(!playing&&!busy)seek(Math.max(q.start,c.start))});
      chip.dataset.start=q.start;chip.setAttribute("aria-current","false");
    }
  }
  function render(reset=true){
    const c=current();blank.hidden=!!c;canvas.hidden=!c;
    save.disabled=play.disabled=scrub.disabled=!c;undo.disabled=!history.length;
    tracks.replaceChildren();
    model.items.forEach((item,i)=>{
      const b=btn(tracks,(i+1)+" · "+length(item).toFixed(1)+"s",()=>{model.index=i;render()});
      selected(b,i===model.index);
      b.style.flexGrow=length(item);
      if(assets[item.id].thumb)b.prepend(assets[item.id].thumb.cloneNode());
    });
    [...tabs.children].forEach(b=>selected(b,tab===+b.dataset.tool));
    captionLane(c);
    panel();
    if(!c){time.textContent="0:00";return;}
    const first=media(model.items[0]);
    const ratio=({"9:16":9/16,"16:9":16/9,"1:1":1})[model.ratio]||first.videoWidth/first.videoHeight;
    canvas.width=2*Math.max(1,Math.round(640*Math.min(1,ratio)));
    canvas.height=2*Math.max(1,Math.round(640*Math.min(1,1/ratio)));
    scrub.min=c.start;scrub.max=c.end;
    if(reset)seek(c.start);else draw();
    save.disabled=total()>maxSeconds;
    msg.textContent=total()>maxSeconds?t("Скоротіть монтаж до 180 с","Trim project to 180s"):canvas.width+" × "+canvas.height+"  ·  "+t("На пристрої","On device");
  }
  async function load(files){
    if(busy||playing)return;
    busy=true;bar.inert=tabs.inert=tools.inert=tracks.inert=true;save.disabled=blank.disabled=true;
    let failed=false;
    for(const file of files){
      if(!d.open)break;
      const v=document.createElement("video");v.playsInline=true;v.preload="auto";
      const url=URL.createObjectURL(file);
      const asset={v,url};assets.push(asset);
      try{
        await new Promise((resolve,reject)=>{
          const timer=setTimeout(reject,12000);
          v.onloadeddata=()=>{clearTimeout(timer);resolve()};v.onerror=()=>{clearTimeout(timer);reject()};v.src=url;
        });
        if(!Number.isFinite(v.duration)){
          await new Promise((resolve,reject)=>{
            const timer=setTimeout(reject,5000);
            v.ondurationchange=()=>{if(Number.isFinite(v.duration)){clearTimeout(timer);resolve()}};
            v.currentTime=1e7;
          });
        }
        if(!d.open||v.duration<.11||!v.videoWidth)throw Error();
        const thumb=document.createElement("canvas");thumb.width=80;thumb.height=60;
        thumb.getContext("2d").drawImage(v,0,0,80,60);
        asset.thumb=new Image();asset.thumb.src=thumb.toDataURL();asset.thumb.alt="";
        v.onseeked=()=>{if(current()&&media(current())===v)draw()};
        snap();model.index=model.items.length;
        model.items.push({id:assets.length-1,start:0,end:v.duration,speed:1,volume:1,text:"",y:.8,filter:0,zoom:1});
      }catch{failed=true;URL.revokeObjectURL(url)}
    }
    busy=false;bar.inert=tabs.inert=tools.inert=tracks.inert=false;blank.disabled=false;
    render();if(failed)msg.textContent=t("Не вдалося прочитати кліп. Спробуйте MP4.","Cannot read clip. Try MP4.");
  }
  picker.onchange=()=>{load([...picker.files]);picker.value=""};

  function stop(cancel=true){
    epoch++;playing=false;cancelAnimationFrame(frame);assets.forEach(a=>a.v.pause());
    discard=cancel;
    if(rec&&rec.state!=="inactive")rec.stop();
    if(!rec)unlock();
  }
  function unlock(){
    out?.getTracks().forEach(track=>track.stop());out=null;rec=null;
    tabs.inert=tracks.inert=tools.inert=false;add.disabled=false;
    play.textContent="▶";render();
  }
  async function run(exporting){
    if(busy||playing||rec||!current())return;
    if(exporting&&total()>maxSeconds)return;
    const token=++epoch;playing=true;discard=false;
    save.disabled=undo.disabled=add.disabled=scrub.disabled=true;
    tabs.inert=tracks.inert=tools.inert=true;play.textContent="■";
    try{
      ac??=new AudioContext();await ac.resume();
      if(epoch!==token)return;
      mix??=ac.createMediaStreamDestination();
      for(const c of model.items){
        const a=assets[c.id];
        if(!a.gain){
          a.gain=ac.createGain();ac.createMediaElementSource(a.v).connect(a.gain);
          a.gain.connect(mix);a.gain.connect(ac.destination);
        }
      }
      if(exporting){
        const mimeType=["video/mp4;codecs=avc1.42E01E,mp4a.40.2","video/webm;codecs=vp8,opus","video/mp4","video/webm"].find(x=>MediaRecorder.isTypeSupported(x));
        if(!mimeType)throw Error();
        out=canvas.captureStream(30);
        out.addTrack(mix.stream.getAudioTracks()[0].clone());
        const bitrate=Math.min(2600000,Math.floor(22*1048576*8/total())-160000);
        rec=new MediaRecorder(out,{mimeType,videoBitsPerSecond:bitrate,audioBitsPerSecond:128000});
        const chunks=[];
        rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
        rec.onerror=()=>stop();
        rec.onstop=()=>{
          const type=mimeType.split(";")[0];
          const f=new File(chunks,"orysa-cut."+type.split("/")[1],{type});
          if(!d.open)return;
          unlock();
          if(discard||!f.size||f.size>25*1048576){msg.textContent=t("Експорт перервано або файл завеликий","Export interrupted or file too large");return}
          if(!attachVideo(input,f)){
            msg.textContent=t("Не вдалося прикріпити відео","Could not attach video");return;
          }
          d.close();finish();
        };
      }
      for(let i=0;i<model.items.length;i++){
        if(token!==epoch)return;
        model.index=i;
        const c=current(),v=media(c);
        captionLane(c);
        assets[c.id].gain.gain.value=c.volume;
        v.playbackRate=c.speed;scrub.min=c.start;scrub.max=c.end;
        [...tracks.children].forEach((b,j)=>selected(b,i===j));
        tracks.children[i].scrollIntoView({block:"nearest",inline:"nearest"});
        v.currentTime=c.start;
        if(v.seeking)await new Promise(resolve=>v.addEventListener("seeked",resolve,{once:true}));
        if(token!==epoch)return;
        draw();if(exporting&&i===0)rec.start();
        await v.play();
        if(token!==epoch){v.pause();return}
        msg.textContent=exporting?t("Експорт · не згортайте застосунок","Exporting · keep app open"):t("Перегляд","Preview");
        await new Promise((resolve,reject)=>{
          const tick=()=>{
            if(token!==epoch)return resolve();
            if(v.error)return reject();
            draw();if(v.ended||v.currentTime>=c.end){v.pause();resolve();return}
            frame=requestAnimationFrame(tick);
          };tick();
        });
      }
      if(token===epoch)stop(false);
    }catch{
      if(token!==epoch)return;
      if(rec?.state==="inactive")rec=null;
      stop();msg.textContent=t("Спробуйте швидкий монтаж або інший формат","Try quick editing or another format");
    }
  }
  const hide=()=>{if(document.hidden&&playing)stop()};
  document.addEventListener("visibilitychange",hide);
  const leave=()=>d.close();
  window.addEventListener("pagehide",leave);
  d.onclose=()=>{
    stop();document.removeEventListener("visibilitychange",hide);window.removeEventListener("pagehide",leave);
    ac?.close();assets.forEach(({v,url})=>{v.removeAttribute("src");v.load();URL.revokeObjectURL(url)});
    d.remove();
  };
  d.showModal();render();if(source)load([source]);
}

export function startClassic(input,uk,finish,draft=null,refresh=()=>{}){
  const key=draftKey();
  openClassic(input,draft?null:input.files[0],draft,(a,b)=>uk?a:b,finish,id=>{
    try{if(key)sessionStorage.setItem(key,id)}catch{}
    refresh();
  });
}
function openClassic(input,source,id,t,finish,remember){
  const panel=document.createElement("dialog");
  panel.className="classic-host";
  panel.setAttribute("aria-label","OpenCut Classic");
  const frame=document.createElement("iframe");
  frame.title="OpenCut Classic";
  const status=document.createElement("div");
  status.setAttribute("role","status");
  const hint=document.createElement("span");
  hint.textContent=t("Відкриваємо OpenCut…","Loading OpenCut…");
  const exit=document.createElement("button");
  exit.type="button";exit.textContent=t("Закрити","Close");
  status.append(hint,exit);panel.append(status,frame);
  document.body.append(panel);
  const leave=()=>panel.close();
  exit.onclick=leave;
  const timeout=setTimeout(()=>{hint.textContent=t("Якщо редактор не відкриється, поверніться до мобільного монтажу.","If unavailable, return to the mobile editor.")},18000);
  const receive=e=>{
    if(e.origin!==location.origin||e.source!==frame.contentWindow||!panel.open)return;
    const data=e.data;
    if(data?.type==="oc-ready"){
      clearTimeout(timeout);
      if(/^[a-zA-Z0-9_-]{6,80}$/.test(data.id))remember(data.id);
      status.hidden=true;
      if(source)frame.contentWindow.postMessage({type:"oc-file",file:source},location.origin);
      source=null;
    }else if(data?.type==="oc-close")leave();
    else if(data?.type==="oc-large"){
      status.hidden=false;
      hint.textContent=t("Понад 25 МБ. Зменште якість або тривалість.","Over 25 MB. Lower quality or shorten the video.");
    }else if(data?.type==="oc-export"){
      const file=data.file;
      const type=file instanceof File && file.type.split(";")[0].trim();
      if(!["video/mp4","video/webm"].includes(type)||!file.size||file.size>25*1048576){
        status.hidden=false;
        hint.textContent=t("Експортуйте непорожнє відео MP4 або WebM до 25 МіБ.","Export a nonempty MP4 or WebM up to 25 MiB.");
        return;
      }
      const output=file.type===type ? file : new File([file],file.name,{type});
      if(!attachVideo(input,output)){
        status.hidden=false;
        hint.textContent=t("Не вдалося прикріпити відео. Повторіть експорт.","Could not attach the video. Try exporting again.");
        return;
      }
      leave();finish();
    }
  };
  window.addEventListener("message",receive);
  window.addEventListener("pagehide",leave);
  panel.onclose=()=>{
    clearTimeout(timeout);
    window.removeEventListener("message",receive);
    window.removeEventListener("pagehide",leave);
    panel.remove();
  };
  panel.showModal();
  frame.src="/opencut/"+(id?"#"+encodeURIComponent(id):"");
}
