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
  function choices(parent, s, move, t, labels, hints, kind) {
    const options = add(parent, 'div', 'adv-options '+kind);
    labels.forEach((label, pick) => {
      const button = add(options, 'button', '', label);
      if (hints.length) add(button, 'span', '', hints[pick]);
      if (s.board.pick === pick) button.className = 'adv-chosen';
      button.disabled = s.status !== 'active' || s.board.pick !== null;
      button.onclick = () => move({pick});
    });
    if (s.board.pick !== null)
      add(parent, 'div', 'adv-note', t('Хід прийнято. Чекаємо на друга.', 'Locked in. Waiting for your friend.'));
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
    const head = add(card, 'div', 'adv-head', done ? result : roads[road]+' · '+moves[road]+' +1');
    add(head, 'span', '', Math.min(b.lap+1, b.track.length)+' / '+b.track.length);
    const scores = add(card, 'div', 'adv-road');
    const limit = done ? Math.max(...b.scores) : b.track.length*5;
    for (const player of [me, other]) {
      const lane = add(scores, 'div', 'adv-lane');
      const name = player === me ? t('Ти','You') : t('Друг','Rival');
      add(lane, 'span', '', name);
      const car = add(add(lane,'div','adv-asphalt'), 'div', 'adv-car');
      car.style.left = 100*b.scores[player]/limit+'%';
      if (b.last && b.pick === null) {
        car.style.setProperty('--jump', -100*b.last.gain[player]/limit+'%');
        car.classList.add('adv-boost');
      }
      add(lane, 'span', '', String(b.scores[player]));
    }
    const score = i => moves[b.last.picks[i]]+' +'+b.last.gain[i];
    add(card, 'div', 'adv-note', b.last ? score(me)+'  /  '+score(other) :
      t('Обирайте таємно. Набери більше очок.', 'Choose secretly. Score the most points.'));
    if (done) return;
    choices(card, s, move, t, moves, [t('б’є обгін','beats pass'), t('б’є газ','beats gas'),
      t('б’є дрифт','beats drift')], 'adv-trio');
    if (b.pick === null) add(card, 'div', 'adv-note',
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
    add(head, 'span', '', t('Спроби · ','Lives · ')+b.lives);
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
    add(card, 'div', 'adv-clue', t('Твій доказ · ','Your clue · ')+clues[step][kind][flag]);
    if (b.last) add(card, 'div', 'adv-note', b.last.picks[0] === b.last.picks[1] ?
      t('Хибний слід. Спробуйте ще раз.', 'False lead. Try again.') :
      t('Ваші версії різні. Узгодьте відповідь.', 'Different picks. Agree on an answer.'));
    const hints = step === 2 ? [] : b.rows.map(([,side,number]) => step === 0 ?
      (side ? t('Жовта','Yellow') : t('Синя','Blue'))+' · №'+number :
      (side ? t('Праве','Right') : t('Ліве','Left'))+' · '+t(number+' пов.','Fl. '+number));
    choices(card, s, move, t, b.rows.map(row => label(row,step)), hints, 'adv-pairs');
    if (b.pick === null) add(card, 'div', 'adv-note',
      t('Обміняйтеся доказами в чаті. Обоє оберіть ту саму відповідь.', 'Share clues in chat. Both choose the same answer.'));
  };
})();
