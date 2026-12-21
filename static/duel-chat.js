// Only server-linked message IDs are playable. A copy or forward is plain text.
(() => {
  const box = document.querySelector('.direct-chat .conversation[data-duels]');
  const menu = document.querySelector('.message-form .attach-menu');
  if (!box || !menu || !document.querySelector('.voice-form')) return;
  const path = menu.closest('form').getAttribute('action') + '/duel';
  const uk = document.documentElement.lang === 'uk';
  const t = (ua, en) => uk ? ua : en;
  const peer = document.querySelector('.conversation-head .author-name')?.textContent.trim() || '@' + box.dataset.pollUser;
  const version = new URL(document.currentScript.src).search;
  const asset = file => file + version;
  const title = t('Перлинний рикошет','Pearl Ricochet');
  const step = t('Виклик на гру','Game challenge');
  const reefs = {0:t('Лагуна','Lagoon'),1:t('Риф','Reef'),4:t('Глибини','Deep sea')};
  const icon = '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="M7 5h10q3 0 4 5l1 7q-.5 4-4 1l-3-3H9l-3 3q-4 3-4-1l1-7q1-5 4-5Z"/><path d="M5.7 10.3h4.2m-2.1-2.1v4.2m7-1h.1m2.4-2.3h.1"/></svg>';
  const add = (root,tag,cls,text='') => {
    const el = document.createElement(tag);
    el.className = cls;
    if (tag === 'button') el.type = 'button';
    el.textContent = text;
    root.append(el);
    return el;
  };
  const recent = new URLSearchParams(location.search);
  const live = !box.dataset.around && !recent.get('q') && !recent.get('before') && recent.get('saved') !== '1';
  const known = new Map();
  let playing = 0, pending = false, focused = null, generation = 0, expiresAt = 0;
  function updateArt(el) {
    el.style.setProperty('--duel-art','url("'+asset('/static/miso-journey.webp')+'")');
  }
  function label(s) {
    if (s.status === 'closed') return t('Матч скасовано','Match cancelled');
    if (s.status === 'expired') return t('Час вийшов','Time’s up');
    if (s.status === 'complete') return s.mine.score === s.other.score ? t('Нічия','Draw') :
      s.mine.score > s.other.score ? t('Твоя перемога','You won') : t('Перемога суперника','Opponent won');
    if (s.mine.done) return t('Твою спробу збережено','Your run is saved');
    if (s.mine.used) return t('Постріли','Shots')+' · '+s.mine.used+' / 6';
    if (s.other.done) return t('Суперник уже зіграв','Opponent finished');
    return t('6 кульок · 1 спроба','6 balls · 1 try');
  }
  function clock(s) {
    if (s.status !== 'active') return label(s);
    const end = new Date(s.expires*1000);
    return t('До ','Ends ')+end.toLocaleTimeString(uk?'uk-UA':'en-US',{hour:'2-digit',minute:'2-digit'})+
      ' · '+end.toLocaleDateString(uk?'uk-UA':'en-US',{day:'numeric',month:'short'});
  }
  function paintCard(s) {
    const row = document.getElementById('msg-'+s.id);
    if (!row || !box.contains(row)) return;
    const bubble = row.querySelector('.bubble');
    const original = bubble?.querySelector(':scope > p');
    if (!original) return;
    row.classList.add('duel-row');
    let card = bubble.querySelector('.duel-card');
    if (!card) {
      card = add(bubble,'button','duel-card');
      original.after(card);
      updateArt(card);
      card.onclick = () => show(s.id);
    }
    const done = s.status === 'complete', active = s.status === 'active';
    card.dataset.status = s.status;
    card.replaceChildren();
    add(card,'span','duel-kicker',done?t('Результат','Result'):step);
    add(card,'strong','',title);
    add(card,'span','duel-sub',done || active ? label(s) : clock(s));
    if (done) add(card,'b','duel-score',t('Ти ','You ')+s.mine.score+' : '+s.other.score);
    else if (active) add(card,'span','duel-time',clock(s));
    const action = done ? t('Результат і реванш','Result & rematch') : !active ?
      t('Новий виклик','New challenge') : s.mine.done ? t('Деталі','Details') :
      s.mine.used ? t('Продовжити','Continue') : t('Зіграти','Play');
    add(card,'span','duel-cta',action+'  ›');
  }
  function accept(s) {
    if (!s || !Number.isSafeInteger(s.id)) return;
    const old = known.get(s.id);
    if (old && (old.revision > s.revision || (old.revision === s.revision && old.status === 'expired'))) return;
    const summary = {id:s.id, reef:s.reef, mine:s.mine, other:s.other, status:s.status, sent:s.sent,
      expires:s.expires, revision:s.revision, until:Date.now()+1000*(s.expires-s.now)};
    known.set(s.id,summary);
    paintCard(summary);
    if (playing === s.id && ['expired','closed'].includes(s.status)) stopPlaying();
    if (panel.open && !pending && focused?.id===s.id && s.revision!==focused.revision) display(summary);
  }
  function stopPlaying(){
    const current=playing;
    playing=0;
    if(current)window.dispatchEvent(new Event('pearl:unavailable'));
  }
  const panel = add(document.body,'dialog','duel-offer');
  panel.setAttribute('aria-labelledby','duel-title');
  updateArt(panel);
  const head = add(panel,'div','duel-cover');
  const dismiss = add(head,'button','duel-dismiss','×');
  dismiss.setAttribute('aria-label',t('Закрити','Close'));
  const kicker = add(head,'span','duel-kicker',step);
  add(head,'h2','',title).id='duel-title';
  const content = add(panel,'div','duel-detail');
  const copy = add(content,'div','duel-info');
  const notice = add(content,'div','duel-notice');
  notice.setAttribute('role','status');
  const primary = add(content,'button','duel-primary');
  const cancel = add(content,'button','duel-cancel');
  const request = async body => {
    const result = await postJson(path,body,AbortSignal.timeout(12000));
    if (!result.ok) throw new Error();
    if (result.state) accept(result.state);
    return result;
  };
  function busy(on) {
    pending = on;
    panel.setAttribute('aria-busy',String(on));
    primary.disabled = cancel.disabled = dismiss.disabled = on;
    copy.querySelectorAll('.duel-replay').forEach(button=>{button.disabled=on;});
  }
  function errorText(err) {
    return err.status && err.status < 500 && err.status !== 429 ? err.message :
      t('Не вдалося з’єднатися. Спробуй ще раз.','Connection lost. Please try again.');
  }
  panel.oncancel = e => { if (pending) e.preventDefault(); };
  panel.onclose = () => { if(!panel.open){generation++; focused=null;} };
  dismiss.onclick = () => panel.close();
  function action(button,fn) {
    button.onclick = async () => {
      if (pending) return;
      notice.textContent='';
      busy(true);
      try { await fn(); }
      catch (err) { notice.textContent=errorText(err); }
      finally { busy(false); }
    };
  }
  let styles;
  function matchCSS(){
    if (!styles) styles = new Promise((resolve,reject)=>{
      const link=document.createElement('link');
      link.rel='stylesheet';
      link.href=asset('/static/pearl-match.css');
      link.onload=resolve;
      link.onerror=()=>{link.remove();styles=null;reject(new Error());};
      document.head.append(link);
    });
    return styles;
  }
  async function play(id) {
    notice.textContent=t('Готуємо поле…','Loading the reef…');
    const [{state}, {playMatch}] = await Promise.all([request({action:'open',id}),
      import(asset('/static/pearl-match.js')), matchCSS()]);
    if (!panel.open) return;
    if (state.status!=='active' || state.mine.done) return display(state);
    panel.close();
    playing=id;
    try {
      await playMatch({state,t,asset,
        save:async(shot,index)=>(await request({action:'shot',id,shot,index})).state,
        close(){
          playing=0;
          box.dispatchEvent(new Event('chatrefresh'));
        }});
    } catch (err) {
      playing=0;
      showToast(errorText(err),'error');
    }
  }
  async function replay(id,mine) {
    notice.textContent=t('Готуємо повтор…','Loading replay…');
    const [{replay:state},{playReplay}] = await Promise.all([request({action:'replay',id,mine}),
      import(asset('/static/pearl-match.js')),matchCSS()]);
    if(!state || state.id!==id || state.mine!==mine)throw new Error();
    if(!panel.open || focused?.id!==id)return;
    panel.close();
    playing=id;
    try {
      await playReplay({state,t,asset,close(){
        if(playing!==id)return;
        playing=0;
        // Return to the result, without creating a new game or sending anything.
        setTimeout(()=>{if(known.has(id)&&!playing&&!panel.open)show(id);},0);
      }});
    } catch(err) {
      playing=0;
      showToast(errorText(err),'error');
    }
  }
  function invite(previous) {
    const client_message_id = newMessageId();
    action(primary,async()=>{
      // Reuse the same key on explicit retry. The composer draft stays intact.
      notice.textContent=t('Надсилаємо…','Sending…');
      const result=await request({action:'invite',client_message_id,rematch:previous});
      if (!Number.isSafeInteger(result.id)) throw new Error();
      if (!result.created && !result.replayed && result.state) return display(result.state);
      panel.close();
      box.dispatchEvent(new CustomEvent('chatattachment',{detail:result.id}));
    });
  }
  function display(s) {
    focused=s;
    expiresAt=s?.status==='active' ? (s.until || Date.now()+1000*(s.expires-s.now)) : 0;
    copy.replaceChildren();
    notice.textContent='';
    cancel.hidden=true;
    primary.hidden=false;
    const active = s?.status==='active', complete = s?.status==='complete';
    kicker.textContent=complete?label(s):active?reefs[s.reef]:step;
    if (complete) {
      const table=add(copy,'div','duel-compare');
      for (const [name,line] of [[t('Ти','You'),s.mine],[peer,s.other]]) {
        const col=add(table,'div','');
        add(col,'strong','',name).dir='auto';
        add(col,'b','',line.score);
        add(col,'small','',t('Перлин · ','Pearls · ')+line.pearls);
        const button=add(col,'button','duel-replay',t('Повтор','Replay'));
        button.setAttribute('aria-label',t('Найкращий постріл · ','Best shot · ')+name);
        action(button,()=>replay(s.id,line===s.mine));
      }
      add(copy,'p','',t('Подивися найкращий постріл кожного або зіграйте реванш на іншому полі.',
        'Watch each player’s best shot or play a rematch on another reef.'));
      primary.textContent=t('Запросити на реванш','Invite to rematch');
      invite(s.id);
      return;
    }
    const name=add(copy,'strong','duel-peer');
    name.textContent=active?clock(s):t('Суперник · ','Opponent · ')+peer;
    if (active && s.mine.done) {
      add(copy,'b','duel-final',s.mine.score+t(' очок',' points'));
      add(copy,'p','',t('Спробу збережено. Обидва результати з’являться, коли суперник завершить гру.',
        'Run saved. Both scores will appear when your opponent finishes.'));
      primary.textContent=t('До чату','Back to chat');
      action(primary,()=>panel.close());
      return;
    }
    const strips=add(copy,'div','duel-facts');
    for(const text of [t('6 кульок','6 balls'),t('1 спроба','1 try'),t('24 години','24 hours')]) add(strips,'span','',text);
    add(copy,'p','',t('Збери більше очок на спільному полі. За серію перлин отримаєш бонус, а якщо зловиш кульку мушлею, додаси ще 30 очок.',
      'Score more points on the same reef. Chain pearls for a bonus and catch the ball in the shell for 30 more.'));
    add(copy,'p','',active?t('Наведи й відпусти. Під час польоту затисни палець і відпусти для одного поштовху.',
      'Aim and release. Hold during flight and release to nudge once.'):
      t('Грайте у зручний час. Рівень і масть не дають переваг. Гра без ставок і витрат OC.',
        'Play at your own pace. Levels and looks have no effect. No stakes or OC cost.'));
    if (!active) {
      primary.textContent=t('Надіслати виклик','Send challenge');
      invite();
      return;
    }
    primary.textContent=s.mine.used ? t('Продовжити · ','Continue · ')+s.mine.used+'/6' : t('Почати гру','Start game');
    action(primary,()=>play(s.id));
    cancel.hidden=false;
    const verb=s.sent?t('Скасувати виклик','Cancel challenge'):t('Відхилити виклик','Decline challenge');
    cancel.textContent=verb;
    action(cancel,async()=>{
      if(!await confirmSheet(verb+'?',t('Так','Yes'))) return;
      await request({action:'close',id:s.id});
      panel.close();
    });
  }
  async function show(id) {
    if (pending || playing || panel.open) return;
    menu.open=false;
    document.querySelector('.chat-tools[open]')?.close();
    document.activeElement?.blur();
    const turn=++generation;
    focused=null;
    expiresAt=0;
    copy.replaceChildren();
    notice.textContent=t('Завантаження…','Loading…');
    primary.hidden=cancel.hidden=true;
    kicker.textContent=step;
    panel.showModal();
    try {
      const result = await request(id ? {action:'open',id} : {action:'open'});
      if (generation!==turn || !panel.open) return;
      if (result.state && ['closed','expired'].includes(result.state.status)) {
        const next = await request({action:'open'});
        if (generation===turn && panel.open) display(next.state);
      } else display(result.state);
    } catch(err) {
      if (generation===turn) notice.textContent=errorText(err);
    }
  }
  if (live) {
    const option=add(menu.querySelector('.attach-options'),'button','attach-option duel-option');
    const badge=add(option,'span','attach-ic');
    badge.innerHTML=icon;
    add(option,'span','attach-label',step);
    option.onclick=()=>show();
    const tools = document.querySelector('.chat-tools');
    if (tools) {
      const entry=add(tools,'button','duel-shortcut');
      tools.querySelector('.world-strip,.chat-search')?.after(entry);
      entry.innerHTML=icon;
      add(entry,'span','',step);
      add(entry,'small','',t('Зіграти  ›','Play  ›'));
      entry.onclick=()=>show();
    }
  }
  let initial=[];
  try {initial=JSON.parse(box.dataset.duels);} catch {}
  initial.forEach(accept);
  const directMatch=/^#ricochet(?:-([1-9]\d{0,15}))?$/.exec(location.hash);
  if (live && directMatch) {
    history.replaceState(history.state,'',location.pathname+location.search);
    show(directMatch[1]?Number(directMatch[1]):undefined);
  }
  box.addEventListener('chatupdate',({detail})=>(detail?.duels||[]).forEach(accept));
  box.addEventListener('messagechange',({detail})=>{
    if(!detail?.deleted)return;
    known.delete(detail.id);
    if(detail.id===playing)stopPlaying();
    if(detail.id===focused?.id)panel.close();
  });
  box.addEventListener('chatdenied',()=>{panel.close();stopPlaying();});
  setInterval(()=>{
    if (document.hidden) return;
    for(const s of known.values()){
      if(s.status!=='active'||s.until>Date.now())continue;
      s.status='expired';
      paintCard(s);
      if(playing===s.id)stopPlaying();
    }
    if(panel.open && !pending && expiresAt && Date.now()>=expiresAt) panel.close();
  },5000);
})();
