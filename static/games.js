/* Танець-повтор: збираємо рухи локально, сервер рахує збіг із
   послідовністю дня. Жодних платних спроб — грати можна скільки завгодно,
   нагорода фіксована раз на день. */
"use strict";
(() => {
  const movesInput = document.getElementById("dance-moves");
  const progress = document.getElementById("dance-progress");
  if (!movesInput) return;
  const T = document.documentElement.lang === "uk" ? { yourMoves: "Ваші рухи: " }
    : { yourMoves: "Your moves: " };
  const arrows = ["⬅️", "⬆️", "➡️", "⬇️"];
  let moves = [];
  document.querySelectorAll("[data-dance-move]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (moves.length >= 8) moves = [];
      moves.push(Number(btn.dataset.danceMove));
      movesInput.value = moves.join("");
      if (progress) {
        progress.textContent = T.yourMoves +
          moves.map((m) => arrows[m]).join(" ");
      }
      btn.classList.add("pulse");
      setTimeout(() => btn.classList.remove("pulse"), 300);
    });
  });
})();
