// One ocean at a time keeps the map playable beside the media controls.
window.OrysaBoards.fleet = (root, s, move, t) => {
  const b = s.board;
  const add = (parent, tag, cls, text = '') => {
    const el = document.createElement(tag);
    if (tag === 'button') el.type = 'button';
    el.className = cls;
    el.textContent = text;
    parent.append(el);
    return el;
  };
  const fleet = add(root, 'div', 'ob-fleet');
  const tabs = add(fleet, 'div', 'fleet-switch');
  const target = add(tabs, 'button', '', t('Ціль', 'Target') + ' · ' + b.enemyLeft);
  const own = add(tabs, 'button', '', t('Мій флот', 'My fleet') + ' · ' + b.ownLeft);
  const grid = add(fleet, 'div', 'fleet-grid');
  grid.dir = 'ltr';
  grid.setAttribute('role', 'group');
  const hint = add(fleet, 'div', 'fleet-hint');
  hint.setAttribute('role', 'status');
  const coord = n => 'ABCDEF'[n % 6] + (1 + Math.floor(n / 6));
  const marks = {
    '-':t('Невідомо','Unknown'), 's':t('Корабель','Ship'), 'o':t('Промах','Miss'),
    'h':t('Влучання','Hit'), 'x':t('Потоплено','Sunk'), '.':t('Вода','Water')
  };
  const last = b.last && b.last[1];
  const fired = b.last && b.last[0] === s.me;
  const result = b.last ? coord(last) + ' · ' + marks[(fired ? b.target : b.mine)[last]] : '';
  function show(mine) {
    const shoot = !mine && b.turn && s.status === 'active';
    target.setAttribute('aria-pressed', String(!mine));
    own.setAttribute('aria-pressed', String(mine));
    grid.setAttribute('aria-label', (mine ? own : target).textContent);
    grid.replaceChildren();
    [...(mine ? b.mine : b.target)].forEach((mark, i) => {
      const cell = add(grid, 'button', 'fleet-cell');
      cell.dataset.cell = i;
      cell.dataset.mark = mark;
      if (i === last && fired !== mine) cell.classList.add('fleet-last');
      cell.setAttribute('aria-label', coord(i) + ' · ' + (mark === '-' && mine ? marks['.'] : marks[mark]));
      cell.disabled = !shoot || mark !== '-';
      if (!cell.disabled) cell.onclick = () => move({cell:i});
    });
    const status = b.winner != null
      ? b.winner === s.me ? t('Перемога!', 'You win!') : t('Флот втрачено', 'Fleet lost')
      : b.turn ? t('Твій хід', 'Your turn') : t('Хід суперника', 'Their turn');
    const note = b.turn && mine && b.winner == null ? t('Відкрий «Ціль»', 'Open Target')
      : result || (shoot ? t('Влучиш — стріляй ще!', 'Hit to fire again!') : t('Флоти готові', 'Fleets ready'));
    hint.textContent = status + ' · ' + note;
  }
  target.onclick = () => show(false);
  own.onclick = () => show(true);
  show(b.winner != null ? b.winner !== s.me : !b.turn);
};
