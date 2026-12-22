// All playable cards and public table data come from the viewer's own snapshot.
(() => {
  "use strict";
  const suits = {C:"♣", D:"♦", H:"♥", S:"♠"};
  const label = c => (c[0] === "T" ? "10" : c[0]) + suits[c[1]];
  function add(parent, tag, cls, value = "") {
    const item = document.createElement(tag);
    item.className = cls;
    item.textContent = value;
    if (tag === "button") item.type = "button";
    parent.append(item);
    return item;
  }

  function cards(root, s, move, t) {
    const b = s.board, durak = s.game === "durak";
    const done = s.status === "complete", mine = b.turn === s.me;
    const shell = add(root, "div", "ob-cards");
    const trump = b.up ? label(b.up) : suits[b.trump];
    const stats = add(shell, "div", "oc-stats");
    add(stats, "span", "oc-trump", t("Козир ", "Trump ") + trump);
    if (durak) {
      add(stats, "span", "", t("Колода ", "Deck ") + b.stock);
      add(stats, "span", "", t("Суперник ", "Opponent ") + b.count);
    } else {
      add(stats, "span", "", t("Ти ", "You ") + b.score[s.me]);
      add(stats, "span", "", t("Суперник ", "Opponent ") + b.score[1-s.me]);
    }
    const felt = add(shell, "div", "oc-felt");
    felt.dir = "ltr";
    function card(parent, c, button = false) {
      const item = add(parent, button ? "button" : "span", "oc-card");
      item.classList.toggle("oc-red", "HD".includes(c[1]));
      add(item, "span", "", c[0] === "T" ? "10" : c[0]);
      add(item, "span", "oc-suit", suits[c[1]]);
      if (button) {
        item.setAttribute("aria-label", label(c));
        item.disabled = !b.legal.includes(c);
        item.classList.toggle("oc-unavailable", mine && item.disabled);
        item.onclick = () => move({play:c});
      }
    }
    if (durak) {
      for (let i = 0; i < b.table.length; ++i) {
        const pair = add(felt, "div", "oc-pair");
        card(pair, b.table[i]);
        if (i < b.covered * 2) card(pair, b.table[++i]);
      }
      if (!b.table.length) add(felt, "span", "oc-empty", done ? "✓" :
        (b.attacker === s.me ? t("Твоя атака", "You lead") : t("Твій захист", "You defend")));
    } else {
      if (b.last.length) {
        const last = add(felt, "div", "oc-last");
        add(last, "span", "", t("Взятка", "Last trick"));
        add(last, "span", "", b.last.map(label).join("  ") + "  +" + b.points);
      }
      if (b.table.length) card(felt, b.table[0]);
      else add(felt, "span", "oc-empty", done ? "✓" : t("Хід ", "Trick ") + (10-b.hand.length) + "/9");
    }

    let prompt;
    if (done) prompt = b.winner === null ? t("Нічия", "Draw") :
      b.winner === s.me ? t("Твоя перемога!", "You won!") : t("Перемога суперника", "Opponent won");
    else if (!mine) prompt = t("Хід суперника", "Their turn");
    else if (!durak) prompt = b.table.length ? t("Відповідай на хід", "Follow the lead") : t("Зроби хід", "Lead a card");
    else if (b.attacker !== s.me) prompt = b.legal.length === 1 ?
      t("Немає чим бити", "No cover") : t("Відбий або забери", "Cover or take");
    else if (b.taking) prompt = t("Суперник бере", "They take");
    else if (b.table.length) prompt = b.legal.length === 1 ?
      t("Усі карти відбито", "All covered") : t("Можеш підкинути", "Throw in?");
    else prompt = t("Вибери карту", "Choose a card");
    const actions = add(shell, "div", "oc-actions");
    add(actions, "span", "", prompt).setAttribute("role", "status");
    if (done) return;
    if (b.legal.includes("take")) {
      add(actions, "button", "oc-option", t("Беру", "Take")).onclick = () => move({play:"take"});
    }
    if (b.legal.includes("pass")) {
      const text = b.taking ? t("Готово", "Done") : t("Бито", "Pass");
      add(actions, "button", "oc-option", text).onclick = () => move({play:"pass"});
    }
    const hand = add(shell, "div", durak ? "oc-hand" : "oc-hand oc-deberts");
    hand.dir = "ltr";
    for (const c of b.hand) card(hand, c, true);

    const about = add(shell, "button", "oc-about", durak ?
      t("Як грати в підкидного?", "Throw-in rules") :
      t("Короткий деберц · правила", "Short Deberts · rules"));
    const help = durak ?
      t("Бий старшою картою тієї ж масті або козирем. Підкидай карти того ж рангу, що на столі. До 6 атак за раунд. Позбудься всіх карт першим.",
        "Cover with a higher card of the same suit or a trump. Throw in ranks on the table, up to six attacks per round. Empty your hand first.") :
      t("Одна роздача без торгу й комбінацій. Ходи в масть. Якщо її немає, грай козирем. Козир перебивай за можливості. Козирні J і 9 дають 20 і 14. A, 10, K, Q і звичайний J дають 11, 10, 4, 3 та 2. Остання взятка дає ще 10. Виграє найвищий рахунок.",
        "One deal without bidding or melds. Follow suit, else trump. Overtrump if possible. Trump J and 9 score 20 and 14. A, 10, K, Q and plain J score 11, 10, 4, 3 and 2. Last trick adds 10. High score wins.");
    const rules = add(shell, "div", "oc-help", help);
    rules.hidden = true;
    about.setAttribute("aria-expanded", "false");
    about.onclick = () => {
      rules.hidden = !rules.hidden;
      about.setAttribute("aria-expanded", String(!rules.hidden));
    };
  }

  window.OrysaBoards.durak = window.OrysaBoards.deberts = cards;
})();
