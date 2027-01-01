(() => {
  const token = document.querySelector('meta[name="csrf-token"]')?.content;
  if (!token || window.top !== window || document.querySelector('#orysa-dev')) return;
  const host = document.createElement('div');
  host.id = 'orysa-dev';
  document.body.append(host);
  const root = host.attachShadow({mode:'closed'});
  root.innerHTML = `<link rel="stylesheet" href="/static/owner-console.css">
  <button id="open" aria-label="Режим розробника">Dev</button>
  <dialog aria-label="Orysa Developer"><header><strong>Orysa Developer</strong>
  <button id="close" aria-label="Закрити">×</button></header>
  <section><button id="here">Цей екран</button><button id="audit">Перевірити 5 екранів</button></section>
  <pre></pre><div role="log"></div>
  <form><textarea required maxlength="1600" placeholder="Запитай про Orysa" aria-label="Повідомлення"></textarea>
  <small>До OpenAI надійдуть текст і показані виміри. Чат очищається при переході.</small>
  <button>Надіслати</button></form></dialog>`;
  const $ = selector => root.querySelector(selector);
  const panel = $('dialog'), report = $('pre'), log = $('[role=log]');
  const pages = ['/', '/messages', '/watch', '/live', '/settings'];
  const key = 'orysa.dev.audit.v1';
  const history = [];
  let errors = 0, timer;
  window.addEventListener('error', () => errors++);
  window.addEventListener('unhandledrejection', () => errors++);
  function measure() {
    const path = pages.includes(location.pathname) ? location.pathname : 'Інший екран';
    const overflow = Math.max(0, document.documentElement.scrollWidth - innerWidth);
    const broken = [...document.images].filter(i => i.currentSrc && i.complete && !i.naturalWidth).length;
    return path + ' · ' + innerWidth + '×' + innerHeight + ' · вихід за межі ' + overflow +
      'px · помилки JS ' + errors + ' · биті фото ' + broken;
  }
  $('#open').onclick = () => panel.showModal();
  $('#close').onclick = () => panel.close();
  $('#here').onclick = () => { report.textContent = measure(); };
  function stop() {
    clearTimeout(timer);
    sessionStorage.removeItem(key);
    $('#audit').textContent = 'Перевірити 5 екранів';
  }
  panel.onclose = stop;
  $('#audit').onclick = () => {
    if (sessionStorage.getItem(key)) return stop();
    if (!confirm('Перейти через стрічку, чати, відео, ефіри й налаштування? Незбережені зміни та поточний чат можуть зникнути.')) return;
    sessionStorage.setItem(key, JSON.stringify({rows:[], until:Date.now()+90000}));
    location.assign(pages[0]);
  };
  function add(text) {
    const p = document.createElement('p');
    p.textContent = text;
    log.append(p);
    log.scrollTop = log.scrollHeight;
    return p;
  }
  $('form').onsubmit = async event => {
    event.preventDefault();
    const field = $('textarea'), send = $('form button'), text = field.value.trim();
    if (!text || send.disabled) return;
    send.disabled = true;
    const message = {role:'user',content:[text,report.textContent].join('\n').trim()};
    add(text);
    field.value = '';
    const answer = add('Думаю…');
    try {
      const response = await fetch('/developer/chat', {method:'POST',
        headers:{'Content-Type':'application/json','X-CSRF-Token':token,Accept:'application/json'},
        body:JSON.stringify({messages:[...history.slice(-4),message]})});
      const data = await response.json();
      if (!response.ok || !data.reply) {
        answer.textContent = data.error || 'Запит відхилено';
        if (!field.value) field.value = text;
        return;
      }
      answer.textContent = data.reply;
      history.push(message,{role:'assistant',content:data.reply.slice(0,2200)});
    } catch {
      answer.textContent = 'Зв’язок перервано';
      if (!field.value) field.value = text;
    } finally {
      send.disabled = false;
      log.scrollTop = log.scrollHeight;
    }
  };
  const run = JSON.parse(sessionStorage.getItem(key) || 'null');
  if (!run) return;
  if (run.until < Date.now() || pages[run.rows.length] !== location.pathname) return stop();
  panel.showModal();
  $('#audit').textContent = 'Зупинити';
  report.textContent = run.rows.join('\n');
  timer = setTimeout(() => {
    run.rows.push(measure());
    report.textContent = run.rows.join('\n');
    if (run.rows.length === pages.length) return stop();
    sessionStorage.setItem(key, JSON.stringify(run));
    location.assign(pages[run.rows.length]);
  }, 2200);
})();
