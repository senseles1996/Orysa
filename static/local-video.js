// The original file picker lives outside the post form. Only a verified copy can be attached.
export function editVideo(input, uk, workerUrl) {
  const t = (a,b) => uk ? a : b;
  const encode = !!(window.Worker && window.VideoEncoder && window.VideoDecoder);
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
  const title=make("h2",t("Монтаж","Edit video"));
  dialog.setAttribute("aria-label",title.textContent);
  const pick=button(t("Вибрати відео","Select video"));
  const file=document.createElement("input");
  file.type="file";
  file.accept=".mp4,.mov,.webm,video/mp4,video/webm,video/quicktime";
  file.hidden=true;
  dialog.append(file);
  pick.onclick=()=>file.click();
  const stage=make("div");
  const video=document.createElement("video");
  stage.className="cut-stage";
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
  const info=make("small",t("Локально · до 1 ГБ · фрагмент до 60 с · результат до 25 МіБ","On device · up to 1 GB · 60 s clip · 25 MiB output"));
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
    pick.textContent=ready?t("Замінити відео","Change video"):t("Вибрати відео","Select video");
    if(!encode){
      file.accept="video/mp4,video/webm";
      info.textContent=t("MP4 або WebM до 25 МіБ. Доступні фільтри без обрізання та стиснення.","MP4 or WebM up to 25 MiB. Filters only. Trimming and compression unavailable.");
      run.textContent=t("Додати до допису","Attach to post");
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
    run.textContent=t("Стиснути","Compress");
    status.textContent="";
  }
  function choose(f){
    if(!f)return;
    reset(); release(); original=null; run.disabled=true;layout(false);
    if(!f.size || f.size>1e9 || !/\.(mov|webm|mp4)$/i.test(f.name)){
      status.textContent=t("Обери MP4, MOV або WebM до 1 ГБ","Choose MP4, MOV or WebM up to 1 GB");return;
    }
    if(!encode && (f.size>25*1048576 || /\.mov$/i.test(f.name))){
      status.textContent=t("Виберіть MP4 або WebM до 25 МіБ","Select MP4 or WebM up to 25 MiB");return;
    }
    original=f; run.disabled=false;layout(true);
    const saved=f===input.files[0]?input.form?.querySelector('[name="video_filter"]')?.value:null;
    filterButtons[Math.max(0,FILTERS.findIndex(([id])=>id===saved))].click();
    start.value="0"; end.value="";
    status.textContent=size(f)+t(" МіБ"," MiB");
    show(f);
  }
  video.onloadedmetadata=()=>{
    if(!result && !end.value && Number.isFinite(video.duration))
      end.value=Math.floor(Math.min(60,video.duration)*1000)/1000;
  };
  file.onchange=()=>choose(file.files[0]);
  for(const el of [start,end,format])el.oninput=reset;
  start.onchange=()=>{if(video.readyState)video.currentTime=+start.value};
  const close=()=>dialog.close();
  cancel.onclick=close;
  dialog.onclose=()=>{
    stop();release();dialog.remove();window.removeEventListener("pagehide",close);
  };
  window.addEventListener("pagehide",close);
  run.onclick=()=>{
    if(!encode&&original)result=original;
    if(result){
      try{
        const dt=new DataTransfer();
        dt.items.add(result);
        input.files=dt.files;
        if(input.files[0]?.size!==result.size)throw Error();

        const form = input.form;
        if (form) {
          let hidden = form.querySelector('input[name="video_filter"]');
          if (!hidden) {
            hidden = document.createElement("input");
            hidden.type = "hidden";
            hidden.name = "video_filter";
            form.append(hidden);
          }
          hidden.value = filterId;
        }
        input.dispatchEvent(new CustomEvent("change",{bubbles:true,detail:{orysaVideoReady:true,edited:true}}));
        close();
      }catch{status.textContent=t("Не вдалося прикріпити відео","Could not attach video")}
      return;
    }
    if(!original)return;
    if((Number.isFinite(video.duration)&&+start.value>=video.duration) || !start.value || !start.checkValidity() || !end.checkValidity() ||
      (end.value && (+end.value<=+start.value || +end.value-start.value>60))){
      status.textContent=t("Перевір межі фрагмента до 60 с","Check clip range (up to 60 s)");return;
    }
    video.pause();
    const fmt=format.value;
    const fail=msg=>{stop();status.textContent=msg};
    const retry=t("Спробуй інший формат або коротший фрагмент","Try a different format or shorter clip");
    try{
      for(const el of [pick,start,end,format,run,preview, ...filterButtons])el.disabled=true;
      status.textContent=t("Підготовка…","Preparing…");
      worker=new Worker(workerUrl,{type:"module"});
      timer=setTimeout(()=>fail(retry),300000);
      worker.onerror=()=>fail(retry);
      worker.onmessage=({data:d})=>{
        if(d.error)return fail(uk?d.error:retry);
        if("progress" in d){status.textContent=Math.round(d.progress*100)+"%";return}
        stop();
        result=new File([d.blob],"orysa."+fmt,{type:d.blob.type});
        show(result);
        run.textContent=input.files.length?t("Замінити вкладення","Replace attachment"):t("Додати до допису","Attach to post");
        status.textContent=size(original)+" → "+size(result)+t(" МіБ · "," MiB · ")+d.metrics.width+" × "+d.metrics.height;
      };
      worker.postMessage({file:original,fmt,start:+start.value,end:end.value?+end.value:null,rate:0});
    }catch{fail(retry)}
  };
  run.disabled=true;
  document.body.append(dialog);
  dialog.showModal();
  if(input.files[0] && /\.(mov|mp4|webm)$/i.test(input.files[0].name))choose(input.files[0]);
}
