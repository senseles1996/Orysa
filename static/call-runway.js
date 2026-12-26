// Optional two-party showroom. Each peer renders locally. Never transmit
// screen pixels, user identifiers, bag contents, balances or arbitrary URLs.
window.attachRunway = function (pc, caller, card) {
  // Call pages can attach a channel before app.js has initialized.
  // Keep the wire values as zero-based SS27 look numbers for older peers.
  const cast=typeof studioRunwayCast==='undefined'?{2:15,3:17,4:16,6:17}:studioRunwayCast;
  const visible=Object.keys(cast).map(n=>Number(n)-1);
  const uk = document.documentElement.lang === 'uk';
  const text = (ua,en) => uk ? ua : en;
  const toggle = document.createElement('button');
  toggle.className = 'btn btn-secondary call-runway-toggle';
  toggle.hidden = true;
  toggle.type = 'button';
  const panel = document.createElement('section');
  panel.hidden = true;
  panel.className = 'shared-runway';
  const note = document.createElement('small');
  note.setAttribute('role','status');
  const link = document.createElement('a');
  link.target = '_blank';
  link.rel = 'noopener';
  const figure = document.createElement('div');
  figure.className = 'shared-model';
  const poster = document.createElement('img');
  poster.draggable = false;
  figure.append(poster);
  const choose = document.createElement('input');
  choose.type = 'range';
  choose.min = '-180';
  choose.max = '180';
  choose.setAttribute('aria-label',text('Поворот моделі','Rotate model'));
  function arrow(direction) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'btn btn-secondary';
    button.ariaLabel = direction<0 ? text('Назад','Previous') : text('Далі','Next');
    button.textContent = direction<0 ? '←' : '→';
    button.onclick = () => {
      change(visible[(visible.indexOf(index)+direction+visible.length)%visible.length],0);
      sendView();
    };
    return button;
  }
  panel.append(note,arrow(-1),figure,arrow(1),choose,link);
  card.querySelector('.call-actions').append(toggle);
  card.querySelector('.call-actions').after(panel);
  let channel, viewer, disposed = false, joined = false, other = false;
  let index = -1, angle = 0, frame = 0;
  const version = card.dataset.version;
  async function change(next, rotation) {
    if(!visible.includes(next))return;
    const switched = next !== index;
    index = next;
    angle = rotation;
    choose.value = String(angle);
    if (switched) {
      const n = index+1, actor=cast[n], ordinal=visible.indexOf(index)+1;
      link.textContent = text('Відкрити образ 0','Open look 0')+ordinal;
      link.href = '/shop/runway?look='+n;
      poster.src = '/static/portrait-'+actor+'.webp?v='+version;
      poster.alt = 'SS27 / 0'+ordinal;
      try {
        if (!viewer) {
          const mod = await import('/static/runway-3d.js?v='+version);
          if (disposed || index!==next) return;
          viewer ||= mod.viewer(version);
        }
        await viewer?.select(figure,actor-1);
      } catch { if (index===next) figure.classList.remove('live'); }
      if (disposed || index!==next) return;
      choose.hidden = !figure.classList.contains('live');
    }
    if (!disposed) viewer?.turn(angle*Math.PI/180);
  }
  function tell(message) {
    if (channel?.readyState==='open' && channel.bufferedAmount<4096) channel.send(message);
  }
  function sendView() {
    if (joined && other) tell(index+','+angle);
  }
  choose.oninput = () => {
    change(index,Number(choose.value));
    if (!frame) frame = requestAnimationFrame(()=>{frame=0; sendView();});
  };
  function sync() {
    toggle.setAttribute('aria-expanded',joined);
    toggle.textContent = joined ? text('Закрити подіум','Close runway') :
      other ? text('Приєднатися до подіуму','Join runway') : text('Спільний подіум','Shared runway');
    panel.hidden = !joined;
    note.textContent = other ? text('Разом · синхронізовано образ і поворот','Together · sharing look and rotation') :
      text('Очікуємо другого учасника','Waiting for the other participant');
  }
  toggle.onclick = () => {
    joined = !joined;
    if (joined && index<0) change(visible[0],0);
    tell(joined?'join':'leave');
    sync();
  };
  function dispose() {
    if (disposed) return;
    disposed = true;
    cancelAnimationFrame(frame);
    toggle.remove();
    panel.remove();
    viewer?.dispose();
    if (channel) {
      channel.onmessage = channel.onclose = channel.onopen = null;
      channel.close();
    }
  }
  function bind(dc) {
    if (disposed || channel || dc.label!=='orysa-ss27') return;
    channel = dc;
    dc.onopen = () => { toggle.hidden = false; sync(); };
    if (dc.readyState==='open') dc.onopen();
    dc.onclose = dispose;
    dc.onmessage = ({data}) => {
      if (data==='join' || data==='leave') {
        other = data==='join';
        sync();
        sendView();
      } else if (joined && other && typeof data==='string' && /^[0-5],-?\d{1,3}$/.test(data)) {
        const [i,a] = data.split(',').map(Number);
        if (Math.abs(a)<=180) change(i,a);
      }
    };
  }
  try {
    if (caller) bind(pc.createDataChannel('orysa-ss27'));
    else pc.ondatachannel = event => bind(event.channel);
  } catch { dispose(); }
  return dispose;
};
