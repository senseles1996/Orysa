/* Keep the live inbox's buttons, status announcements and filtering intact.
   Never copy message text into search URLs or another account's storage. */
(() => {
  const main = document.querySelector("main.chat-inbox");
  if (!main) return;
  const head = main.querySelector(".screen-head");
  const invite = main.querySelector(".invite-friend");
  const search = main.querySelector(".chat-search");
  const field = search?.querySelector('input[type="search"]');
  const compose = head?.querySelector(".chat-start");
  if (!compose || !field || !invite) return;
  const uk = document.documentElement.lang === "uk";
  const label = document.querySelector('.bottom-nav a[href="/messages"] > span:not(.bn-icon)');
  if (label?.textContent.trim()) head.querySelector("h1").textContent = label.textContent.trim();
  // Reuse the actual invite trigger, including its dialog and return focus.
  invite.title = invite.getAttribute("aria-label");
  invite.innerHTML = '<svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="9" cy="8" r="3.7"/><path d="M2 20c0-8.6 14-8.6 14 0M19 8v6m-3-3h6"/></svg>';
  compose.title = compose.getAttribute("aria-label");
  compose.innerHTML = '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 4H6a3 3 0 0 0-3 3v11a3 3 0 0 0 3 3h11a3 3 0 0 0 3-3v-7M9 15l1-4 9-9 3 3-9 9z"/></svg>';
  head.insertBefore(invite, compose);

  const filters = main.querySelector(".inbox-filters");
  filters?.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const buttons = Array.from(filters.querySelectorAll("button"));
    const index = buttons.indexOf(event.target);
    if (index < 0) return;
    const step = document.documentElement.dir === "rtl" ? -1 : 1;
    const target = {ArrowRight:index + step, ArrowLeft:index - step,
      Home:0, End:buttons.length - 1}[event.key];
    if (!Number.isInteger(target)) return;
    event.preventDefault();
    buttons[(target + buttons.length) % buttons.length].focus();
  });

  const empty = main.querySelector(".empty-state");
  if (empty && !main.querySelector(".inbox-groups, a.dialog:not([href='/messages/orysa_assistant'])")) {
    // On first use move the original trigger into the empty state. This
    // keeps one action for starting a chat and one return-focus target.
    const title = empty.querySelector("p");
    const hint = empty.querySelector(".muted");
    const directory = empty.querySelector("a");
    if (title && hint && directory && !field.value) {
      main.classList.add("inbox-first");
      title.textContent = uk ? "Перший чат" : "Your first chat";
      hint.textContent = uk ? "Знайдіть людину за ім’ям або створіть групу." :
        "Look up a name or create a group.";
      compose.classList.remove("btn-icon");
      compose.textContent = uk ? "Почати розмову" : "Start a chat";
      compose.setAttribute("aria-label", compose.textContent);
      compose.title = compose.textContent;
      directory.className = "inbox-directory";
      directory.textContent = uk ? "Переглянути людей" : "Browse people";
      directory.before(compose);
    }
  }
})();
