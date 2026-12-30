// Гостьовий візит до чужого Місо (Етап 5): спрощена кімната гостя.
// Усі правила — доступ, ліміт однієї дії на день, м'який ефект — вирішує
// сервер (/world/visit); цей файл лише натискає кнопки й показує відповідь.
(() => {
  const card = document.querySelector(".miso-visit");
  if (!card) return;
  const owner = card.dataset.owner;
  const msg = card.querySelector(".miso-visit-msg");
  const uk = document.documentElement.lang !== "en";
  const texts = {
    pet: uk ? "Місо муркоче — йому приємно!" : "Miso purrs — that felt nice!",
    feed: uk ? "Місо смачно перекусив і облизався." : "Miso enjoyed the treat.",
    replay: uk ? "Ти вже заходив сьогодні. Приходь завтра!"
               : "You already visited today. Come back tomorrow!",
    denied: uk ? "Ця дія зараз недоступна." : "This action is unavailable now.",
    error: uk ? "Щось пішло не так. Спробуй ще раз." : "Something went wrong. Try again.",
  };
  let busy = false;
  card.querySelectorAll("[data-visit-action]").forEach((button) => {
    button.addEventListener("click", async () => {
      if (busy) return;
      busy = true;
      const action = button.dataset.visitAction;
      try {
        const data = await postJson("/world/visit", {owner, action});
        const visit = data.visit || {};
        if (visit.ok) {
          if (msg) msg.textContent = texts[action] || "";
          card.querySelectorAll("[data-visit-action]").forEach((b) => { b.disabled = true; });
        } else if (visit.replay) {
          if (msg) msg.textContent = texts.replay;
          card.querySelectorAll("[data-visit-action]").forEach((b) => { b.disabled = true; });
        } else {
          if (msg) msg.textContent = texts.denied;
        }
      } catch (e) {
        if (msg) msg.textContent = texts.error;
      } finally {
        busy = false;
      }
    });
  });
})();
