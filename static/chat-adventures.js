// The peer's choice stays on the server until both players have committed.
(() => {
  'use strict';
  function add(parent, tag, cls, text='') {
    const el = document.createElement(tag);
    el.className = cls;
    el.textContent = text;
    if (tag === 'button') el.type = 'button';
    parent.append(el);
    return el;
  }
  // The chat replaces the board on every revision, including a sealed peer pick.
  // Keep only transient presentation state for the lifetime of the message node.
  const displays = new WeakMap();
  function choices(parent, s, move, labels, hints, kind) {
    const options = add(parent, 'div', 'adv-options '+kind);
    labels.forEach((label, pick) => {
      const button = add(options, 'button', '', label);
      button.dataset.slot = String(pick);
      if (hints.length) add(button, 'span', '', hints[pick]);
      if (s.board.pick === pick) button.className = 'adv-chosen';
      button.disabled = s.status !== 'active' || s.board.pick !== null;
      button.onclick = () => move({pick});
    });
    return options;
  }
  function icon(parent, name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox','0 0 24 24');
    svg.setAttribute('aria-hidden','true');
    const path = document.createElementNS(ns, 'path');
    path.setAttribute('d', {
      glass:'M16 16l5 5 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0 M7 10q.5-2.5 3-3',
      umbrella:'M3 11a9 8 0 1 1 18 0Q18 8 15 11Q12 8 9 11Q6 8 3 11 M12 1v2 M12 10v8a2.5 2.5 0 0 1-5 0',
      heart:'M12 21 4 13C-4 5 7-1 12 6 17-1 28 5 20 13Z',
      straight:'M5 18l5-6-5-6 M13 18l5-6-5-6',
      bend:'M5 19v-9a7 7 0 0 1 14 0v5 M15 12l4 4 4-4',
      tunnel:'M3 19v-7a9 9 0 0 1 18 0v7 M7 19v-7a5 5 0 0 1 10 0v7 M12 16v3'
    }[name]);
    svg.append(path);
    parent.prepend(svg);
  }

  window.OrysaBoards.race = (root, s, move, t) => {
    const b = s.board, me = s.me, other = 1-me, done = s.status === 'complete';
    const card = add(root, 'div', 'ob-adventure adv-race');
    const moves = [t('Газ','Gas'), t('Дрифт','Drift'), t('Обгін','Pass')];
    const roads = [t('Пряма','Straight'), t('Віраж','Hairpin'), t('Тунель','Tunnel')];
    const lead = b.scores[me] - b.scores[other];
    const result = !lead ? t('Нічия!','Dead heat!') :
      lead > 0 ? t('Твоя перемога!','You win!') : t('Суперник попереду','Rival wins');
    const road = b.track[b.lap];
    const row = root.closest('.ob-row') || root;
    const advance = b.last && displays.get(row)?.lap === b.lap - 1;
    displays.set(row, {lap:b.lap});
    const head = add(card, 'div', 'adv-head', done ? result : roads[road]+' · '+moves[road]+' +1');
    add(head, 'span', '', Math.min(b.lap+1, b.track.length)+' / '+b.track.length);
    const route = add(card, 'div', 'adv-route');
    b.track.forEach((section, i) => {
      const part = add(route, 'span', i < b.lap ? 'adv-past' : i === b.lap ? 'adv-now' : '');
      const description = (i+1)+' · '+roads[section]+' · '+moves[section]+' +1';
      part.setAttribute('role','img');
      part.setAttribute('aria-label',description);
      if (i === b.lap) part.setAttribute('aria-current','step');
      part.title = description;
      icon(part, ['straight','bend','tunnel'][section]);
    });
    const scores = add(card, 'div', 'adv-road');
    scores.setAttribute('aria-live','polite');
    const limit = done ? Math.max(...b.scores) : b.track.length*5;
    for (const player of [me, other]) {
      const lane = add(scores, 'div', 'adv-lane');
      const label = add(lane, 'div', 'adv-driver', player === me ? t('Ти','You') : t('Друг','Rival'));
      if (b.last) add(label,'small','',moves[b.last.picks[player]]+' +'+b.last.gain[player]);
      const car = add(add(lane,'div','adv-asphalt'), 'div', 'adv-car');
      add(car,'span','adv-lights');
      car.style.left = 100*b.scores[player]/limit+'%';
      if (advance) {
        const previous = b.scores[player] - b.last.gain[player];
        car.style.setProperty('--from', 100*previous/(b.track.length*5)+'%');
        car.classList.add('adv-boost');
      }
      add(lane, 'strong', '', String(b.scores[player]));
    }
    if (done) return;
    const options = choices(card, s, move, moves, [t('б’є обгін','beats pass'), t('б’є газ','beats gas'),
      t('б’є дрифт','beats drift')], 'adv-trio');
    options.children[road].classList.add('adv-bonus');
    const next = b.track[b.lap+1];
    if (next !== undefined) {
      add(card,'div','adv-next',t('Далі · ','Next · ')+roads[next]+' · '+moves[next]+' +1');
    }
    add(card, 'div', 'adv-note', b.pick !== null ? t('Хід приховано до вибору друга.', 'Your move stays hidden until your friend picks.') :
      t('+2 за сектор, ще +2 за вдалий маневр.', '+2 per sector, +2 for beating their move.'));
  };

  window.OrysaBoards.detective = (root, s, move, t) => {
    const b = s.board, step = b.trail.length;
    const card = add(root, 'div', 'ob-adventure adv-case');
    const items = [t('Ключ від маяка','Lighthouse key'), t('Срібна маска','Silver mask'),
      t('Рубін Місо','Miso’s ruby')];
    const names = t(['Лада','Тарас','Юра','Іра','Софія','Макс'], ['Lada','Taras','Yuri','Ira','Sofia','Max']);
    const sites = t(['Театр','Галерея','Банк','Арена','Музей','Вокзал'],
      ['Theatre','Gallery','Bank','Arena','Museum','Station']);
    const label = (row, stage) => stage === 0 ? names[row[0]] : stage === 1 ? sites[row[0]] : row.join('');
    const head = add(card, 'div', 'adv-head', items[b.case]);
    const lives = add(head, 'span', 'adv-lives');
    lives.setAttribute('role','img');
    lives.setAttribute('aria-label',t('Спроби · ','Lives · ')+b.lives);
    for (let i=0; i<3; i++) icon(add(lives,'span',i < b.lives ? 'adv-full' : ''),'heart');
    if (step) add(card, 'div', 'adv-trail', b.trail.map(label).join('  →  '));
    if (!b.lives || step === 3) {
      add(card, 'div', 'adv-clue', step === 3 ? t('Справу розкрито! Пакунок у вас.', 'Case solved! Package recovered.') :
        t('Слід втрачено. Відповідь — ', 'Trail lost. The answer was ')+label(b.rows[b.answer],step)+'.');
      return;
    }
    const question = [t('Хто ніс пакунок?', 'Who carried the parcel?'), t('Де його сховали?', 'Where was it hidden?'),
      t('Який код комірки?', 'What is the locker code?')][step];
    add(card, 'div', 'adv-question', (step+1)+'/3 · '+question);
    const [kind, flag] = b.clue;
    const clues = [
      [[t('Синя парасоля','Blue umbrella'), t('Жовта парасоля','Yellow umbrella')],
       [t('Парний номер','Even badge number'), t('Непарний номер','Odd badge number')]],
      [[t('Ліве крило','Left wing'), t('Праве крило','Right wing')],
       [t('Не вище 4-го поверху','Floor 4 or lower'), t('Вище 4-го поверху','Above floor 4')]],
      [[t('Перша цифра менша за останню','First digit smaller than last'),
        t('Перша цифра більша за останню','First digit larger than last')],
       [t('Середня цифра парна','Middle digit is even'), t('Середня цифра непарна','Middle digit is odd')]]
    ];
    const clue = add(card, 'button', 'adv-clue', clues[step][kind][flag]);
    icon(clue,'glass');
    const toggle = add(clue,'span','');
    if (b.last) add(card, 'div', 'adv-note', b.last.picks[0] === b.last.picks[1] ?
      t('Хибний слід. Спробуйте ще раз.', 'False lead. Try again.') :
      t('Ваші версії різні. Узгодьте відповідь.', 'Different picks. Agree on an answer.'));
    const hints = step === 2 ? [] : b.rows.map(([,side,number]) => step === 0 ?
      (side ? t('Жовта','Yellow') : t('Синя','Blue'))+' · №'+number :
      (side ? t('Праве','Right') : t('Ліве','Left'))+' · '+t(number+' пов.','Fl. '+number));
    const options = choices(card, s, move, b.rows.map(row => label(row,step)), hints, 'adv-pairs');
    if (step === 0) b.rows.forEach(([,side], i) => {
      const hint = options.children[i].querySelector('span');
      hint.className = side ? 'adv-gold' : 'adv-blue';
      icon(hint,'umbrella');
    });
    if (step === 2) options.classList.add('adv-codes');
    const tip = add(card, 'div', 'adv-note');
    tip.setAttribute('role','status');
    const row = root.closest('.ob-row') || root;
    const previous = displays.get(row);
    // Mirror only this player's visible clue. Both possible answers stay in play.
    function compare(on) {
      displays.set(row,{step,on});
      clue.setAttribute('aria-pressed', String(on));
      toggle.textContent = on ? t('Сховати','Hide') : t('Зіставити','Compare');
      b.rows.forEach(([a,middle,c], i) => {
        const bit = [[middle,c%2],[middle,Number(c>4)],[Number(a>c),middle%2]][step][kind];
        const option = options.children[i];
        const match = on && bit === flag;
        option.classList.toggle('adv-match',match);
        if (match) option.setAttribute('aria-label',label(b.rows[i],step)+' '+(hints[i] || '')+t(' · збігається',' · matches'));
        else option.removeAttribute('aria-label');
      });
      tip.textContent = s.board.pick !== null ? t('Чекаємо на вибір друга.', 'Waiting for your friend.') :
        on ? t('Два збіги. Звірте їх із доказом друга.', 'Two matches. Which fits your friend’s clue too?') :
        t('Обміняйтеся доказами й оберіть однакову відповідь.', 'Share clues and choose the same answer.');
    }
    compare(previous?.step === step && previous.on);
    clue.onclick = () => compare(clue.getAttribute('aria-pressed') !== 'true');
  };
})();
