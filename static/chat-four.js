// Only invite IDs verified by the server become playable boards.
(() => {
  const box = document.querySelector('.direct-chat .conversation[data-poll-user]');
  if (!box) return;
  const path = '/messages/' + encodeURIComponent(box.dataset.pollUser) + '/four';
  const t = (ua,en) => document.documentElement.lang === 'uk' ? ua : en;
  const title = t('Чотири в ряд','Four in a row');
  const peer = document.querySelector('.conversation-head .author-name')?.textContent.trim() || '@'+box.dataset.pollUser;
  const add = (parent, tag, cls, label='') => {
    const el = document.createElement(tag);
    el.className = cls;
    el.textContent = label;
    if (tag === 'button') el.type = 'button';
    parent.append(el);
    return el;
  };
  const known = new Map();
  const panel = add(document.body,'dialog','four-panel');
  panel.setAttribute('aria-labelledby','four-title');
  const head = add(panel,'div','four-head');
  const identity = add(head,'div','');
  add(identity,'h2','',title).id = 'four-title';
  const status = add(identity,'strong','four-state');
  status.setAttribute('role','status');
  const dismiss = add(head,'button','four-dismiss','×');
  dismiss.setAttribute('aria-label',t('До чату','Back to chat'));
  const players = add(panel,'div','four-players');
  add(players,'span','four-me',t('Ти','You'));
  const count = add(players,'small','');
  add(players,'span','four-peer',peer);
  const board = add(panel,'div','four-board');
  board.dir = 'ltr';
  board.setAttribute('role','group');
  board.setAttribute('aria-label',title);
  const foot = add(panel,'div','four-foot');
  const hint = add(foot,'p','four-hint');
  const notice = add(foot,'div','four-notice');
  notice.setAttribute('role','alert');
  const primary = add(foot,'button','four-primary');
  const stop = add(foot,'button','four-close-game');
  let shown, latest, pending=false, confirm=false, blocked=false, generation=0, expiry;
  const deleted = new Set();
  let retry;
  const columns = Array.from({length:7},(_,i)=>{
    const button = add(board,'button','four-column');
    button.dataset.column = i;
    button.style.setProperty('--four-lane',i-3);
    for (let y=0;y<6;y++) add(button,'span','four-slot');
    button.onclick=()=>{
      if (shown?.turn && !pending && !confirm) send({action:'move',id:shown.id,revision:shown.revision,column:i});
    };
    return button;
  });

  // The board is upright, tilted towards the viewer. The DOM grid stays
  // in front for touch and keyboard controls, including for a full column.
  const canvas=add(board,'canvas','four-table');
  canvas.setAttribute('aria-hidden','true');
  let table, dropFrame;
  if(window.Orysa3D && !matchMedia('(forced-colors:active)').matches) {
    try { table=window.Orysa3D.scene(canvas,{width:7.90,elevation:25,yaw:12}); }
    catch { canvas.remove(); }
  }
  function renderBoard(pieces, last, winning, animate) {
    if(!table)return;
    cancelAnimationFrame(dropFrame);
    board.classList.add('four-depth');
    const face={rx:90,metal:.38,rough:.33};
    const brass='#f1c186', edge='#545d86', recess='#090d29';
    const fall=last==null?0:Math.floor(last/7)+1;
    const motion=animate&&last!=null&&!matchMedia('(prefers-reduced-motion:reduce)').matches;
    const start=performance.now();
    function render(now){
      try {
        table.clear();
        table.box(0,0,-.20,7.30,6.27,.38,'#343775',{round:.031,metal:.44});
        table.box(0,0,-.065,7.15,6.13,.15,'#5b61a3',{metal:.15});
        for(const side of [-1,1]){
          table.box(3.58*side,-.05,0,.16,6.23,.43,edge,{round:.06,metal:.63});
          table.box(3.58*side,0,.208,.063,5.88,.025,brass,{metal:.58});
          table.box(3.41*side,-3.06,0,.76,.19,1.17,edge,{round:.08,metal:.47});
          table.box(3.41*side,-3.065,.58,.56,.058,.04,brass,{metal:.65});
          for(const end of [-1,1])
            table.cylinder(3.58*side,2.92*end,.235,.085,.06,brass,face);
        }
        table.box(0,3.026,-.07,7.16,.13,.47,'#959ecf',{metal:.43,round:.012});
        for(let col=-3;col<=3;col++)table.box(col,3.094,-.055,.77,.015,.219,'#121632');
        table.box(0,-3.022,.033,7.09,.127,.27,'#272948',{round:.035});
        for(let i=0;i<42;++i){
          const x=i%7-3,y=2.5-Math.floor(i/7);
          table.cylinder(x,y,.033,.466,.06,winning.includes(i)?'#ffedab':'#939bd8',face);
          table.cylinder(x,y,.069,.422,.035,recess,face);
        }
        const phase=motion&&panel.open&&!document.hidden ?
          Math.min(1,(now-start)/(142*Math.sqrt(fall))) : 1;
        // At constant gravity time to impact scales with √height. After
        // the impact, recover 1/6 of the speed and 1/36 of the height.
        const elapsed=phase*4/3;
        const lift=elapsed<1 ? fall*(1-elapsed**2) :
          Math.max(0,fall*(elapsed-1)*(4/3-elapsed));
        for(const [i,disc] of pieces.entries()){
          if(!disc)continue;
          const x=i%7-3, y=2.5-Math.floor(i/7)+(i===last?lift:0);
          const violet=disc==='me', win=winning.includes(i)&&phase===1;
          const rim=win?'#fff3ab':i===last?'#ffffff':violet?'#ad91fa':'#ffba52';
          const color=violet?'#ad88ff':'#ffb344';
          table.cylinder(x,y,.148,.392,.136,rim,face);
          table.ellipsoid(x,y,.182,.357,.357,.112,color,{metal:.22,rough:.31});
          // Distinct ring and pip motifs keep both sets identifiable
          // without relying on colour.
          if(violet){
            table.cylinder(x,y,.283,.196,.017,'#e7d5ff',face);
            table.cylinder(x,y,.293,.143,.011,color,face);
          }else table.cylinder(x,y,.292,.084,.026,'#9b4929',face);
        }
        table.draw();
        if(phase<1)dropFrame=requestAnimationFrame(render);
      } catch {
        table=null;
        board.classList.remove('four-depth');
      }
    }
    render(start);
  }
  function label(s) {
    if (!s) return t('Гра на двох','Two players');
    if (s.status==='expired') return t('Час вийшов','Time’s up');
    if (s.status==='closed') return t('Гру завершено','Game closed');
    if (s.status==='complete') return s.result==='draw' ? t('Нічия','Draw') :
        s.result==='won' ? t('Твоя перемога!','You won!') : t('Перемога суперника','Opponent won');
    return s.turn ? t('Твій хід','Your turn') : t('Хід суперника','Their turn');
  }
  function layout(s) {
    const pieces=Array(42).fill('');
    const depth=Array(7).fill(0);
    let last;
    for (const [index,digit] of [...s.moves].entries()) {
      const x=Number(digit);
      last=(5-depth[x]++)*7+x;
      pieces[last]=s.first === (index%2===0) ? 'me' : 'them';
    }
    return {pieces,depth,last};
  }
  const example={first:true,moves:'0112522343343', win:[35,29,23,17]};
  function card(s) {
    const row=document.getElementById('msg-'+s.id);
    const bubble=row?.querySelector('.bubble');
    const original=bubble?.querySelector(':scope > p');
    if(!original || !box.contains(row)) return;
    let button=bubble.querySelector('.four-card');
    if(!button){
      row.classList.add('four-row');
      button=add(bubble,'button','four-card');
      original.after(button);
      const top=add(button,'span','four-top');
      add(top,'strong','',title);
      add(top,'small','');
      const mini=add(button,'span','four-mini');
      mini.setAttribute('aria-hidden','true');
      for(let n=0;n<42;n++) add(mini,'i','');
      add(button,'span','four-cta');
      button.onclick=()=>open(s.id);
    }
    if(button.dataset.revision===String(s.revision) && button.dataset.status===s.status) return;
    button.dataset.revision=s.revision;
    button.dataset.status=s.status;
    button.querySelector('small').textContent=label(s);
    button.querySelector('.four-cta').textContent=(s.status==='active' ?
      (s.turn ? t('Зіграти','Play') : t('До гри','Open game')) : t('Відкрити','View'))+'  ›';
    const {pieces}=layout(s.moves ? s : example);
    button.querySelectorAll('.four-mini i').forEach((el,i)=>{ el.dataset.disc=pieces[i]; });
  }
  function remember(s) {
    if(!s || !Number.isSafeInteger(s.id) || deleted.has(s.id) || blocked) return;
    const old=known.get(s.id);
    if(!old || old.revision<s.revision || (old.revision===s.revision && old.status==='active' && s.status!=='active')){
      s.until=Date.now()+Math.max(0,s.expires-s.now)*1000;
      known.set(s.id,s);
    }
    const state=known.get(s.id);
    card(state);
    return state;
  }
  function publish(next) {
    if(latest===next) return;
    latest=next;
    document.dispatchEvent(new CustomEvent('orysa:four-state',{detail:next||null}));
  }
  function display(s,animate=false) {
    clearTimeout(expiry);
    shown=s;
    confirm=false;
    retry=null;
    notice.textContent='';
    const active=s?.status==='active', done=s?.status==='complete';
    const mine=active && s.turn;
    const visible=active||done;
    panel.dataset.turn=mine?'mine':active?'theirs':'none';
    panel.dataset.status=s?.status||'new';
    status.textContent=label(s);
    count.textContent=visible ? t('Хід ','Move ')+Math.min(42,s.moves.length+Number(active)) : '1 × 1';
    const {pieces,depth,last}=layout(visible?s:example);
    columns.forEach((button,x)=>{
      const stack=[];
      Array.from(button.children).forEach((slot,y)=>{
        const i=y*7+x;
        const disc=pieces[i];
        slot.dataset.disc=disc;
        slot.classList.toggle('winner',!!(done && s.win.includes(i)) || (!visible && example.win.includes(i)));
        slot.classList.toggle('latest',!!(visible && i===last));
        if(animate&&i===last){
          slot.style.setProperty('--four-drop',-(y+1)*120+'%');
          slot.style.setProperty('--four-time',142*Math.sqrt(y+1)+'ms');
          slot.style.setProperty('--four-return',-(y+1)*120/36+'%');
        }
        slot.classList.toggle('falling',!!(animate && i===last));
        if(disc) stack.unshift(disc==='me'?t('твоя','yours'):t('суперника','theirs'));
      });
      button.disabled=!mine || depth[x]===6 || pending;
      button.setAttribute('aria-label',t('Стовпець ','Column ')+(x+1)+', '+
        (stack.length ? t('знизу вгору ','bottom up ')+stack.join(', ') : t('порожній','empty')));
    });
    renderBoard(pieces,visible?last:null,done?s.win:visible?[]:example.win,animate);
    primary.hidden=active;
    primary.textContent=done?t('Запросити на реванш','Invite to rematch'):t('Запросити до гри','Send game invite');
    stop.hidden=!active;
    stop.textContent=active && !s.moves ? (s.sent?t('Скасувати запрошення','Cancel invitation'):t('Відхилити','Decline')) :
      t('Завершити гру','End game');
    if (active) {
      const when=new Date(s.until).toLocaleString(t('uk-UA','en-US'),{weekday:'short',hour:'2-digit',minute:'2-digit'});
      hint.textContent=mine ? t('Торкнися стовпця, щоб опустити фішку. Збери чотири в ряд.',
        'Tap a column to drop a disc. Connect four to win.') :
        t('Можеш повернутися в чат. Хід суперника до ','Return to chat anytime. Their move is due by ')+when+'.';
      expiry=setTimeout(()=>{
        if (shown===s && panel.open && !pending) send({action:'open',id:s.id});
      },Math.max(1000,s.until-Date.now()+300));
    } else if(done) {
      hint.textContent=t('У реванші перший хід переходить до іншого гравця.',
                         'The other player goes first in a rematch.');
    } else {
      hint.textContent=t('По черзі опускайте фішки. Збери чотири по горизонталі, вертикалі чи діагоналі. Першим ходить запрошений гравець. На хід — доба.',
      'Take turns dropping discs. Line up four across, down or diagonally. Your guest starts. Each turn lasts 24 hours.');
    }
  }
  function sync() {
    if(!panel.open || pending || blocked || retry?.action==='open') return;
    const s=shown ? known.get(shown.id) : latest;
    if(s && shown!==s) display(s,!!shown && shown.moves.length<s.moves.length);
    if(!retry && shown && latest?.status==='active' && latest.id>shown.id && shown.status!=='active'){
      primary.textContent=t('До поточної гри','Go to current game');
      hint.textContent=t('Ви вже маєте нову гру. ','You have a new game. ')+label(latest)+'.';
    }
  }
  async function send(data) {
    if(pending || blocked || !panel.open) return;
    const run=++generation;
    pending=true;
    panel.setAttribute('aria-busy','true');
    columns.forEach(b=>b.disabled=true);
    primary.disabled=stop.disabled=true;
    notice.textContent='';
    retry=null;
    try {
      let r=await postJson(path,data,AbortSignal.timeout(12000));
      if(r.ok && !('four' in r) && r.replayed) r=await postJson(path,{action:'open'},AbortSignal.timeout(12000));
      if(!r.ok || !('four' in r)) throw new Error();
      if(blocked || generation!==run || !panel.open) return;
      const next=remember(r.four);
      if(next && (!latest || next.id>=latest.id)) publish(next);
      if(data.action==='invite' && next) {
        if(!box.dataset.around && !location.search) box.dispatchEvent(new CustomEvent('chatattachment',{detail:next.id}));
        else box.dispatchEvent(new Event('chatrecovered'));
      }
      pending=false;
      display(next,!!(shown && shown.id===next?.id && shown.moves.length<next.moves.length));
    } catch(err) {
      if(blocked || generation!==run || !panel.open) return;
      pending=false;
      if(err.status===409 && data.action!=='open') {
        return send({action:'open'});
      }
      if(err.status===403 || err.status===404 || err.status===423) {
        panel.close();
        return;
      }
      notice.textContent=err.rejected ? err.message : t('Не вдалося отримати відповідь.','Connection interrupted.');
      retry=data;
      primary.hidden=false;
      primary.textContent=t('Повторити','Try again');
      stop.hidden=true;
    } finally {
      if(generation===run) {
        pending=false;
        primary.disabled=stop.disabled=false;
        panel.removeAttribute('aria-busy');
        sync();
      }
    }
  }
  function open(id) {
    if(blocked || panel.open) return;
    document.activeElement?.blur();
    display(id?known.get(id):latest);
    panel.showModal();
    send(id?{action:'open',id}:{action:'open'});
  }
  primary.onclick=()=>{
    if(retry) return send(retry);
    if(confirm) return send({action:'close',id:shown.id,revision:shown.revision});
    if(shown && latest?.status==='active' && latest.id>shown.id) return send({action:'open'});
    send({action:'invite',client_message_id:newMessageId(),rematch:shown?.status==='complete'?shown.id:null});
  };
  stop.onclick=()=>{
    if(confirm) return display(shown);
    confirm=true;
    columns.forEach(b=>b.disabled=true);
    hint.textContent=t('Завершити гру для обох гравців?','End this game for both players?');
    primary.hidden=false;
    primary.textContent=t('Так, завершити','Yes, finish');
    stop.textContent=t('Повернутися до гри','Back to game');
  };
  dismiss.onclick=()=>panel.close();
  panel.onclose=()=>{
    if(panel.open) return;
    cancelAnimationFrame(dropFrame);
    clearTimeout(expiry);
    generation++;
    pending=false;
    primary.disabled=stop.disabled=false;
    panel.removeAttribute('aria-busy');
  };
  document.addEventListener('orysa:open-four',()=>open());
  box.addEventListener('chatupdate',({detail})=>{
    if(blocked) return;
    (detail.four_cards||[]).forEach(remember);
    const state=remember(detail.four);
    if(state && (!latest || state.id>=latest.id)) publish(state);
    sync();
  });
  box.addEventListener('messagechange',({detail})=>{
    if(!detail.deleted) return;
    deleted.add(detail.id);
    known.delete(detail.id);
    if(shown?.id===detail.id) panel.close();
    if(latest?.id===detail.id) publish(null);
  });
  function clear(){
    blocked=true;
    generation++;
    panel.close();
    known.clear();
    publish(null);
    panel.replaceChildren();
    box.querySelectorAll('.four-card').forEach(el=>el.remove());
  }
  box.addEventListener('chatdenied',clear);
  document.addEventListener('orysa:chat-locked',clear);
  try { JSON.parse(box.dataset.fourCards||'[]').forEach(remember); } catch {}
})();
