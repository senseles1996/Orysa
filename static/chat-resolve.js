// Decisions share the chat board's invite, polling, visibility and replay rules.
(() => {
  "use strict";
  const games = window.OrysaBoards;
  if (!games || !document.querySelector(".direct-chat .conversation[data-poll-user]")) return;
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  const labels = {
    coin: [t("Монетка","Coin toss"), t("Обери сторону. Коли друг підтвердить іншу, монетка підкинеться.","Pick a side. The coin flips when your friend accepts the other side.")],
    matches: [t("Сірники","Draw matches"), t("Витягніть по сірнику. Перемагає той, у кого довший.","Draw one each. The longer match wins.")],
    rps: [t("Камінь, ножиці, папір","Rock, paper, scissors"), t("Обидва жести відкриються тільки після двох ходів.","Both hands stay hidden until you both choose.")]
  };
  const choices = {
    coin: [t("Орел","Heads"), t("Решка","Tails")],
    matches: [t("Лівий","Left"), t("Правий","Right")],
    rps: [t("Камінь","Rock"), t("Папір","Paper"), t("Ножиці","Scissors")]
  };
  const hands = ["✊","✋","✌️"];
  let dialog;
  function clear() {
    if (dialog?.open) dialog.close();
    dialog?.remove();
    dialog = null;
  }
  function open({bindInvite,box,el}) {
    if (dialog?.open) return;
    const hub = dialog = el(document.body,"dialog","resolve-sheet");
    hub.setAttribute("aria-labelledby","resolve-title");
    hub.addEventListener("close",()=>{hub.remove();if(dialog===hub)dialog=null;},{once:true});
    const header = el(hub,"header","");
    el(header,"h2","",t("Вирішити спір","Settle a dispute")).id = "resolve-title";
    const close = el(header,"button","resolve-close","×");
    close.setAttribute("aria-label",t("Закрити","Close"));
    close.onclick = ()=>hub.close();
    const filter = new URLSearchParams(location.search);
    if (box.dataset.around || filter.get("q") || filter.get("before") || filter.get("saved")==="1") {
      el(hub,"a","pair-external",t("Відкрити поточну розмову","Open current chat")).href =
        "/messages/" + encodeURIComponent(box.dataset.pollUser);
    } else {
      const warning = document.createElement("div");
      warning.setAttribute("role","status");
      el(hub,"p","",t("Обери, яке запрошення надіслати в чат.","Choose an invitation to send in this chat."));
      for (const [game,[title,rule]] of Object.entries(labels)) {
        const submit = el(hub,"button","resolve-mode");
        submit.dataset.resolve = game;
        const art = el(submit,"span","resolve-art",game==="coin" ? "🪙" : game==="rps" ? "✌️" : "");
        art.setAttribute("aria-hidden","true");
        if (game==="matches") {
          el(art,"i","resolve-match");
          el(art,"i","resolve-match");
        }
        const text = el(submit,"span","");
        el(text,"strong","",title);
        el(text,"small","",rule);
        bindInvite({hub,submit,warning,game,title});
      }
      hub.append(warning);
    }
    hub.showModal();
  }
  games.resolve = {labels,open,clear};
  for (const game of Object.keys(labels)) {
    games[game] = (root, s, move) => {
      const b = s.board, done = !!b.done;
      const rule = document.createElement("div");
      rule.className = "resolve-rule";
      rule.textContent = labels[game][1];
      if (!done && b.pick===null && b.taken!=null)
        rule.textContent = game==="matches" ? t("Візьми вільний сірник. Довший виграє.","Take the free match. Longer wins.") :
          t("Підтвердь вільну сторону, щоб підкинути монетку.","Accept the free side to flip the coin.");
      const grid = document.createElement("div");
      grid.className = "resolve-choices";
      root.append(rule,grid);
      if (done) {
        grid.classList.add("resolve-revealed");
        grid.setAttribute("role","status");
        rule.textContent = game==="coin" ? t("Випало · ","Landed on · ")+choices.coin[b.face] :
          game==="matches" ? t("Довший сірник виграє","Longer match wins") : t("Ваші жести","Hands revealed");
      }
      const picks = done ? b.picks : choices[game].map((_,i)=>i);
      picks.forEach((pick,i)=>{
        const button = document.createElement(done ? "div" : "button");
        button.className = "resolve-pick";
        if (!done) {
          button.type = "button";
          button.dataset.slot = "pick-"+i;
          button.disabled = b.pick!==null || b.taken===i;
          if (b.pick===i) button.classList.add("resolve-selected");
          button.onclick = ()=>move({pick});
        } else if (b.winner===i) button.classList.add("resolve-selected");
        const art = document.createElement("span");
        art.className = "resolve-art";
        art.setAttribute("aria-hidden","true");
        const caption = document.createElement("span");
        caption.textContent = choices[game][pick];
        if (game==="matches") {
          const match = document.createElement("i");
          match.className = "resolve-match";
          if (done) {
            if (pick!==b.long) match.classList.add("resolve-short");
            caption.textContent = pick===b.long ? t("Довгий","Long") : t("Короткий","Short");
          } else art.classList.add("resolve-hidden");
          art.append(match);
        } else if (game==="rps") art.textContent = hands[pick];
        else {
          art.classList.add("resolve-coin");
          art.textContent = pick===0 ? "☀" : "☾";
        }
        button.append(art,caption);
        const owner = done ? (i===s.me ? 0 : 1) : b.pick===i ? 0 : b.taken===i ? 1 : null;
        if (owner!==null) {
          const who = document.createElement("strong");
          who.textContent = owner===0 ? t("Ти","You") : t("Друг","Friend");
          button.append(who);
        }
        grid.append(button);
      });
    };
  }
})();
