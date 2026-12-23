// Progressive enhancements for the daily games. The server is the only
// authority for scores and rewards, including after a repeated submission.
(() => {
  "use strict";
  const form=document.getElementById("dance-form");
  if(!form)return;
  const T = document.documentElement.lang === "uk" ? {
    directions: ["Ліворуч", "Угору", "Праворуч", "Униз"],
    undo: "Назад", reset: "Скинути", preview: "Показати", saving: "Зберігаю…"
  } : {
    directions: ["Left", "Up", "Right", "Down"],
    undo: "Undo", reset: "Reset", preview: "Preview", saving: "Saving…"
  };
  const reduced=matchMedia("(prefers-reduced-motion: reduce)");
  const moves=form.querySelector("#dance-moves"), progress=form.querySelector("#dance-progress");
  const submit=form.querySelector('[type="submit"]'), pad=form.querySelector(".dance-pad");
  const keys=[...pad.querySelectorAll("[data-dance-move]")];
  const arrows=["←","↑","→","↓"], names=T.directions;
  const beats=8,sequence=[];
  pad.style.cssText="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px";
  const edit=document.createElement("div");
  edit.style.cssText="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px";
  function control(label,action){
    const btn=document.createElement("button");
    btn.type="button";btn.className="btn btn-secondary";
    btn.textContent=label;btn.style.cssText="min-width:0;min-height:44px;padding:4px;font-size:13px";
    btn.addEventListener("click",action);edit.append(btn);return btn;
  }
  progress.style.cssText="letter-spacing:.05em;font-variant-numeric:tabular-nums;margin:4px 0";
  progress.after(edit);
  const undo=control(T.undo,()=>{sequence.pop();render();});
  const clear=control(T.reset,()=>{sequence.length=0;render();});
  let timer,beat=-1;
  function pulse(key){
    if(!reduced.matches)key.animate?.([{transform:"scale(.91)"},{transform:"scale(1)"}],{duration:175});
  }
  function stop(){
    clearTimeout(timer);beat=-1;
    for(const k of keys){k.classList.remove("btn-primary");k.classList.add("btn-secondary");}
  }
  function play(){
    if(document.hidden||++beat>=sequence.length){render();return;}
    const key=keys[sequence[beat]];
    for(const k of keys){
      k.classList.toggle("btn-primary",k===key);
      k.classList.toggle("btn-secondary",k!==key);
    }
    pulse(key);
    progress.textContent=(beat+1)+" / "+sequence.length+" · "+names[sequence[beat]];
    timer=setTimeout(play,490);
  }
  const replay=control(T.preview,()=>{stop();play();});
  function render(){
    stop();
    moves.value=sequence.join("");
    progress.textContent=sequence.length+" / "+beats+"   "+sequence.map(i=>arrows[i]).join(" ");
    undo.disabled=clear.disabled=replay.disabled=!sequence.length;
    submit.disabled=sequence.length!==beats;
    for(const k of keys)k.setAttribute("aria-disabled",String(sequence.length===beats));
  }
  keys.forEach((key,i)=>{
    key.textContent=arrows[i];key.setAttribute("aria-label",names[i]);
    key.style.cssText="min-width:0;min-height:52px;font-size:24px;touch-action:manipulation;padding:0";
    key.onclick=()=>{
      // A ninth tap must never erase a prepared eight-step turn.
      if(sequence.length>=beats)return;
      sequence.push(i);render();pulse(key);
    };
  });
  form.addEventListener("submit",e=>{if(sequence.length!==beats)e.preventDefault();stop();});
  document.addEventListener("visibilitychange",()=>{if(document.hidden&&beat>=0)render();});
  render();
  const quiz=document.querySelector('form[action="/games/quiz"]');
  if(quiz){
    const choices=[...quiz.querySelectorAll("label")];
    const update=()=>{
      for(const row of choices){
        const checked=row.querySelector("input").checked;
        row.style.outline=checked?"2px solid var(--primary)":"";
      }
      quiz.querySelector('[type="submit"]').disabled=!quiz.querySelector("input:checked");
    };
    choices.forEach(r=>r.style.cssText="min-height:48px;border-radius:14px;padding:8px 12px;cursor:pointer;align-items:center;touch-action:manipulation");
    quiz.addEventListener("change",update);window.addEventListener("pageshow",update);update();
  }
  for(const vote of document.querySelectorAll('.game-card form[action^="/games/vote/"]')){
    const button=vote.querySelector("button");
    const name=vote.closest(".game-card").querySelector("strong")?.textContent;
    if(name)button.setAttribute("aria-label",button.textContent+" · "+name);
    vote.addEventListener("submit",()=>{button.disabled=true;button.textContent=T.saving;});
    const original=button.textContent;
    window.addEventListener("pageshow",()=>{button.disabled=false;button.textContent=original;});
  }
})();
