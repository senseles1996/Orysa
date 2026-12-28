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
  const userInput = form.querySelector('input[name="username"]');
  const dialog = document.querySelector("dialog.meet-match");
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let busy = false;
  let last = null;
  let drag = null;

  function topCard() {
    return stage.querySelector(".meet-card:not(.meet-gone)");
  }
  function syncUser() {
    const card = topCard();
    if (userInput) userInput.value = card ? card.dataset.user : "";
    const pass = form.querySelector(".meet-pass");
    const like = form.querySelector(".meet-like");
    if (pass) pass.disabled = !card;
    if (like) like.disabled = !card;
  }
  async function post(choice, username) {
    const response = await fetch("/meet", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-CSRF-Token": csrf
      },
      body: JSON.stringify({choice: choice, username: username || ""})
    });
    const data = await response.json().catch(function () { return {}; });
    if (!response.ok) throw new Error(data.error || "");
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
      if (!last) return;
      event.preventDefault();
      if (busy) return;
      busy = true;
      post("undo", "").then(function (data) {
        if (data.undone) {
          last.hidden = false;
          last.classList.remove("meet-gone", "meet-out-like", "meet-out-pass");
          last.style.transform = "";
          const empty = stage.querySelector(".meet-empty");
          if (empty) empty.remove();
          last = null;
          syncUser();
        }
      }).catch(function () {}).finally(function () { busy = false; });
      return;
    }
    if (choice !== "like" && choice !== "pass") return;
    const card = topCard();
    if (!card || busy) {
      event.preventDefault();
      return;
    }
    event.preventDefault();
    busy = true;
    card.classList.add(choice === "like" ? "meet-out-like" : "meet-out-pass");
    const wait = reduced ? 0 : 280;
    setTimeout(function () {
      post(choice, card.dataset.user).then(function (data) {
        card.classList.add("meet-gone");
        card.hidden = true;
        last = card;
        syncUser();
        if (!topCard() && !stage.querySelector(".meet-empty")) {
          stage.insertAdjacentHTML("beforeend",
            '<section class="card empty meet-empty"><p>Поки нікого нового.</p></section>');
        }
    if (data.match) showMatch(data);
    if (data.match) rememberPair(data);
      }).catch(function () {
        const note=document.querySelector('.meet-note');
        if(note) note.textContent=document.documentElement.lang==='uk' ? 'Не вдалося зберегти вибір. Оновіть сторінку.' : 'Could not save your choice. Refresh the page.';
        card.classList.remove("meet-out-like", "meet-out-pass");
      }).finally(function () { busy = false; });
    }, wait);
  });
  dialog?.querySelector(".meet-next")?.addEventListener("click", function () {
    dialog.close();
  });

  stage.addEventListener("pointerdown", function (event) {
    const card = topCard();
    if (!card || event.button > 0 || busy) return;
    drag = {card: card, x: event.clientX, y: event.clientY, dx: 0, id: event.pointerId};
    card.setPointerCapture(event.pointerId);
  });
  stage.addEventListener("pointermove", function (event) {
    if (!drag || event.pointerId !== drag.id || reduced) return;
    drag.dx = event.clientX - drag.x;
    const dy = (event.clientY - drag.y) * 0.12;
    drag.card.style.transform = "translate(" + drag.dx + "px," + dy + "px) rotate(" + (drag.dx / 18) + "deg)";
  });
  function release(event) {
    if (!drag || event.pointerId !== drag.id) return;
    const card = drag.card;
    const dx = drag.dx;
    drag = null;
    if (Math.abs(dx) < 88) {
      card.style.transform = "";
      return;
    }
    const button = form.querySelector(dx > 0 ? ".meet-like" : ".meet-pass");
    card.style.transform = "";
    if (button) button.click();
  }
  stage.addEventListener("pointerup", release);
  stage.addEventListener("pointercancel", release);
  document.addEventListener("keydown", function (event) {
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    if (event.target && /^(INPUT|TEXTAREA)$/.test(event.target.tagName)) return;
    if (event.key === "ArrowLeft") form.querySelector(".meet-pass")?.click();
    if (event.key === "ArrowRight") form.querySelector(".meet-like")?.click();
  });
  syncUser();
})();
