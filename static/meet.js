/* Картка знайомства: жест, кнопки, взаємність. Без жестів лишається звичайна форма. */
(function () {
  "use strict";
  const form = document.querySelector(".meet-actions form");
  const stage = document.querySelector(".meet-stage");
  function together(link) {
    if (!link || link.parentElement.querySelector(".meet-together")) return;
    const invite = document.createElement("a");
    invite.className = "meet-together";
    invite.href = link.pathname + "#choose-together";
    invite.textContent = document.documentElement.lang==="uk" ? "Ігри й музика" : "Games & music";
    link.after(invite);
  }
  document.querySelectorAll('.meet-pair a[href^="/messages/"]').forEach(together);
  if (!form || !stage) return;
  stage.querySelectorAll(".meet-frame img").forEach(image => {
    if (image.complete && !image.naturalWidth) image.remove();
    else image.addEventListener("error", () => image.remove(), {once:true});
  });
  const userInput = form.querySelector('input[name="username"]');
  const dialog = document.querySelector("dialog.meet-match");
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let busy = false;
  let last = null;
  let drag = null;

  const note = document.querySelector(".meet-note");
  const initial = note?.textContent || "";
  function showError() {
    if (note) note.textContent = document.documentElement.lang === "uk"
      ? "Не вдалося оновити вибір. Перезавантажте сторінку."
      : "Could not update your choice. Refresh the page.";
  }
  function setBusy(value) {
    busy = value;
    form.setAttribute("aria-busy", String(value));
    if (value && note) note.textContent = initial;
    syncUser();
  }

  function topCard() {
    return stage.querySelector(".meet-card:not(.meet-gone)");
  }
  function syncUser() {
    const card = topCard();
    const empty = stage.querySelector(".meet-empty");
    if (!card && empty && !empty.querySelector("button")) {
      const uk = document.documentElement.lang === "uk";
      const change = document.createElement("button");
      change.type = "button";
      change.className = "btn btn-primary";
      change.textContent = uk ? "Змінити мету знайомств" : "Change dating preferences";
      change.onclick = () => {
        const panel = document.querySelector(".intent-panel");
        panel.open = true;
        panel.querySelector("input:checked")?.focus();
        panel.scrollIntoView({block:"nearest"});
      };
      const invite = document.createElement("a");
      invite.href = "/referrals";
      invite.className = "btn btn-secondary";
      invite.textContent = uk ? "Запросити друзів" : "Invite friends";
      empty.querySelector("p").textContent = uk ? "Поки немає нових анкет" : "No new profiles right now";
      empty.append(change, invite);
    }
    form.parentElement.classList.toggle("no-cards", !card);
    form.parentElement.classList.toggle("no-undo", !last);
    if (userInput) userInput.value = card ? card.dataset.user : "";
    const pass = form.querySelector(".meet-pass");
    const like = form.querySelector(".meet-like");
    if (pass) pass.disabled = busy || !card;
    if (like) like.disabled = busy || !card;
    form.querySelector(".meet-undo").disabled = busy || !last;
  }
  async function post(choice, username) {
    const response = await fetch("/meet", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-CSRF-Token": csrf
      },
      body: JSON.stringify({choice, username, expected: choice === "undo" ? last?.dataset.user : undefined})
    });
    const data = await response.json().catch(function () { return {}; });
    if (!response.ok || !data.ok) throw new Error(data.error || "");
    return data;
  }
  function rememberPair(data) {
    const name = data.username || "";
    if (!name || document.querySelector('.meet-pair[data-user="' + CSS.escape(name) + '"]')) return;
    let list = document.querySelector(".meet-pairs ul");
    if (!list) {
      const section = document.createElement("section");
      section.className = "meet-pairs";
      section.innerHTML = "<h2>Пари</h2><ul></ul>";
      stage.before(section);
      list = section.querySelector("ul");
    }
    const item = document.createElement("li");
    item.className = "meet-pair";
    item.dataset.user = name;
    const profile = document.createElement("a");
    profile.className = "meet-pair-name";
    profile.href = "/profile/" + encodeURIComponent(name);
    profile.textContent = data.name || name;
    const write = document.createElement("a");
    write.href = "/messages/" + encodeURIComponent(name);
    write.textContent = "Написати";
    item.append(profile, write);
    together(write);
    const remove = document.createElement("form");
    remove.method = "post";
    remove.action = "/meet";
    for (const [key, value] of Object.entries({csrf_token: csrf, choice: "unmatch", username: name})) {
      const field = document.createElement("input");
      field.type = "hidden";
      field.name = key;
      field.value = value;
      remove.append(field);
    }
    const button = document.createElement("button");
    button.type = "submit";
    button.textContent = document.documentElement.lang === "uk" ? "Прибрати пару" : "Remove match";
    remove.append(button);
    item.append(remove);
    list.prepend(item);
  }
  function showMatch(data) {
    if (!dialog) return;
    const name = dialog.querySelector(".meet-match-name");
    if (name) name.textContent = data.name || "";
    const link = dialog.querySelector("a");
    if (link) link.href = "/messages/" + encodeURIComponent(data.username || "");
    dialog.querySelector(".meet-together")?.remove();
    together(link);
    dialog.showModal();
  }

  form.addEventListener("submit", function (event) {
    const choice = event.submitter && event.submitter.value;
    if (choice === "undo") {
      event.preventDefault();
      if (!last || busy) return;
      setBusy(true);
      post("undo", "").then(function (data) {
        if (!data.undone) return showError();
        const pair = document.querySelector('.meet-pair[data-user="' + CSS.escape(last.dataset.user) + '"]');
        if (pair) {
          const section = pair.closest(".meet-pairs");
          pair.remove();
          if (section && !section.querySelector(".meet-pair")) section.remove();
        }
        last.hidden = false;
        last.classList.remove("meet-gone", "meet-out-like", "meet-out-pass");
        last.style.transform = "";
        const empty = stage.querySelector(".meet-empty");
        if (empty) empty.remove();
        last = null;
        syncUser();
      }).catch(showError).finally(function () { setBusy(false); });
      return;
    }
    if (choice !== "like" && choice !== "pass") return;
    const card = topCard();
    if (!card || busy) {
      event.preventDefault();
      return;
    }
    event.preventDefault();
    setBusy(true);
    card.classList.add(choice === "like" ? "meet-out-like" : "meet-out-pass");
    const wait = reduced ? 0 : 280;
    // Run the request during the transition, without a fixed delay before sending.
    Promise.all([post(choice, card.dataset.user), new Promise(resolve => setTimeout(resolve, wait))])
      .then(function ([data]) {
        card.classList.add("meet-gone");
        card.hidden = true;
        last = card;
        if (!topCard() && !stage.querySelector(".meet-empty")) {
          stage.insertAdjacentHTML("beforeend",
            '<section class="card empty meet-empty"><p>Поки нікого нового.</p></section>');
        }
        if (data.match) {
          rememberPair(data);
          showMatch(data);
        }
      }).catch(function () {
        showError();
        card.classList.remove("meet-out-like", "meet-out-pass");
      }).finally(function () { setBusy(false); });
  });
  dialog?.querySelector(".meet-next")?.addEventListener("click", function () {
    dialog.close();
  });

  stage.addEventListener("pointerdown", function (event) {
    const card = topCard();
    if (!card || !event.isPrimary || event.button > 0 || busy) return;
    drag = {card: card, x: event.clientX, y: event.clientY, dx: 0, id: event.pointerId};
    card.setPointerCapture(event.pointerId);
  });
  stage.addEventListener("pointermove", function (event) {
    if (!drag || event.pointerId !== drag.id) return;
    drag.dx = event.clientX - drag.x;
    if (reduced) return;
    const dy = (event.clientY - drag.y) * 0.12;
    drag.card.style.transform = "translate(" + drag.dx + "px," + dy + "px) rotate(" + (drag.dx / 18) + "deg)";
  });
  function release(event) {
    if (!drag || event.pointerId !== drag.id) return;
    const card = drag.card;
    const dx = drag.dx;
    const eventStartY = drag.y;
    drag = null;
    if (event.type !== "pointerup" || Math.abs(dx) < 88 || Math.abs(dx) < Math.abs(event.clientY - eventStartY)) {
      card.style.transform = "";
      return;
    }
    const button = form.querySelector(dx > 0 ? ".meet-like" : ".meet-pass");
    card.style.transform = "";
    if (button) button.click();
  }
  stage.addEventListener("pointerup", release);
  stage.addEventListener("pointercancel", release);
  stage.addEventListener("lostpointercapture", release);
  document.addEventListener("keydown", function (event) {
    if (dialog?.open || event.repeat || event.defaultPrevented || event.target?.isContentEditable) return;
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    if (event.target && /^(INPUT|TEXTAREA|SELECT|SUMMARY)$/.test(event.target.tagName)) return;
    if (event.key === "ArrowLeft") form.querySelector(".meet-pass")?.click();
    if (event.key === "ArrowRight") form.querySelector(".meet-like")?.click();
  });
  syncUser();
})();
