// The original file picker lives outside the post form. Only a verified copy can be attached.
export function editVideo(input, uk, workerUrl) {
  const t = (a,b) => uk ? a : b;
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
  const FILTERS = [
    ["none", "Без фільтра", "None", "none"],
    ["dawn", "Світанок", "Dawn", "sepia(0.35) saturate(1.25) hue-rotate(-8deg) brightness(1.05)"],
    ["plum", "Сливова ніч", "Plum night", "sepia(0.2) saturate(1.1) hue-rotate(18deg) brightness(0.96)"],
    ["warm", "Теплий", "Warm", "sepia(0.45) saturate(1.15) brightness(1.03)"],
    ["mono", "Чорно-білий", "Mono", "grayscale(1) contrast(1.08)"],
    ["soft", "М'який", "Soft", "contrast(0.94) saturate(0.9) brightness(1.06)"],
    ["vivid", "Яскравий", "Vivid", "saturate(1.45) contrast(1.08)"],
    ["fade", "Вицвілий", "Fade", "contrast(0.9) saturate(0.8) brightness(1.08)"],
    ["night", "Ніч", "Night", "brightness(0.78) saturate(1.15) hue-rotate(14deg) contrast(1.06)"]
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
    return chip;
  });
  stage.before(filters);
  video.playsInline=video.controls=true;
  make("small",t("Локально · до 1 ГБ · фрагмент до 60 с · результат до 25 МіБ","On device · up to 1 GB · 60 s clip · 25 MiB output"));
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
  const status=make("small");
  status.setAttribute("role","status");
  const cancel=button(t("Скасувати","Cancel"));
  const run=button(t("Стиснути","Compress"),true);
  const credits=make("small");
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
    for(const el of [pick,start,end,format,run, ...filterButtons]) el.disabled=false;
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
    reset(); release(); original=null; run.disabled=true;
    if(!f.size || f.size>1e9 || !/\.(mov|webm|mp4)$/i.test(f.name)){
      status.textContent=t("Обери MP4, MOV або WebM до 1 ГБ","Choose MP4, MOV or WebM up to 1 GB");return;
    }
    original=f; run.disabled=false;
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
    if(result){
      try{
        const dt=new DataTransfer();
        dt.items.add(result);
        input.files=dt.files;
        if(input.files[0]?.size!==result.size)throw Error();
        input.dispatchEvent(new CustomEvent("change",{bubbles:true,detail:{orysaVideoReady:true}}));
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
        close();
      }catch{status.textContent=t("Не вдалося прикріпити відео","Could not attach video")}
      return;
    }
    if(!original)return;
    if(!start.value || !start.checkValidity() || !end.checkValidity() ||
      (end.value && (+end.value<=+start.value || +end.value-start.value>60))){
      status.textContent=t("Перевір межі фрагмента до 60 с","Check clip range (up to 60 s)");return;
    }
    video.pause();
    const fmt=format.value;
    const fail=msg=>{stop();status.textContent=msg};
    const retry=t("Спробуй інший формат або коротший фрагмент","Try a different format or shorter clip");
    try{
      for(const el of [pick,start,end,format,run, ...filterButtons])el.disabled=true;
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
