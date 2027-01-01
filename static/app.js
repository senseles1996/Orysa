"use strict";
// A new page can run this script again while the radio keeps its document.
// Keep the page's state private and expose the shared API at the end.
(() => {
const pageReferrer = window.OrysaNavigation?.referrer ?? document.referrer;
const pageMain = document.querySelector("main");

/* Orysa: інтерактивність стрічки + власний WebGL-рендер 3D-аватара.
   Без зовнішніх бібліотек: модель збирається з примітивів (сфери, циліндри,
   коробки, тори). Пізніше цей шар можна замінити на glTF-моделі. */

/* Інтерфейсні рядки JS: uk — українська, інші мови — чесний en fallback
   (як у calls.js; повні переклади 40 мов — вичитка носіями). */
const T = (document.documentElement &&
  document.documentElement.lang === "uk") ? {
  removeFile: "Прибрати", emptyFile: "Файл порожній. Виберіть інший.",
  largeVideo: "Виберіть відео до 25 МБ.", largeImage: "Виберіть зображення до 5 МБ.",
  videoPreview: "Перегляд відео", photoPreview: "Перегляд фото",
  previewUnavailable: "Браузер не може показати цей файл. Перевірте формат перед публікацією.",
  lookDetails: "Речі та дії", lookSearch: "Назва, автор, річ або колір верху",
  lookEmpty: "Збігів серед завантажених образів немає", lookMatches: "Знайдено образів • ",
  framing: "План камери", cameraViews: ["На повний зріст", "Верхній одяг", "Обличчя", "Взуття"],
  requestError: "Помилка запиту",
  unsavePost: "Прибрати із збереженого", savePost: "Зберегти допис",
  following: "Ви підписані", follow: "Підписатися",
  cancelFollowRequest: "Скасувати запит",
  joinGroup: "Долучитися", leaveGroup: "Покинути спільноту", joinRequested: "Запит надіслано ✓",
  chatActions: "Дії з повідомленням", chatReply: "Відповісти", chatOriginal: "Перейти до повідомлення", chatTyping: "Друкує…", newMessages: "Нові повідомлення",
  voiceNote: "Голосове повідомлення", chatUnconfirmed: "Надсилання не підтверджено. Перевірте чат.",
  chatPreviousUnconfirmed: "Доставку попереднього повідомлення не підтверджено. Перевірте чат.",
  chatRefresh: "Оновити повідомлення", chatRefreshFailed: "Не вдалося оновити чат. Спробуйте ще раз.",
  chatResend: "Повідомлення могло дійти. Надіслати ще раз?",
  baseItem: "Базова річ", filterLooks: "Категорії гардероба", allItems: "Усі",
  secondsUnit: "с",
  prepareItem: "Підготувати фото",
  studioOpen: "Моя 3D-річ", studioChoose: "Вибрати GLB", studioReplace: "Інший GLB",
  studioNote: "Відкрийте GLB зі студії Orysa до 8 МіБ. Файл залишається на пристрої.",
  studioInvalid: "Потрібен GLB зі студії Orysa до 8 МіБ. Перевірте файл.",
  studioLocal: "Лише на цьому пристрої",
  studioLoading: "Відкриваємо модель…",
  itemStudio: "Як створити 3D на комп’ютері",
  itemOriginal: "Каталог", itemInput: "Зображення", itemRebuilt: "3D з одного зображення", fitSample: "Куртка TripoSR",
  inspectItem: "Оглянути в 3D", itemFailed: "3D недоступне", itemRetry: "Повторити",
  heroLoading: "Завантажуємо 3D…", heroRetry: "Повторити 3D",
  posterNote: "Ваш образ уже тут — 3D завантажується",
  lockedItem: "Ця річ доступна в нагородних ящиках.",
  unsaved: "Є незбережені зміни.",
  posterSaved: "Постер образу збережено 📸",
  noVideoRecord: "Цей браузер не вміє записувати відео — спробуйте постер образу.",
  noVideoSupport: "Цей браузер не підтримує запис відео — спробуйте постер образу.",
  recordingLook: "Записуємо відео образу… 🎬",
  lookReady: "Відео образу готове 🎬 Перегляньте й опублікуйте, якщо подобається.",
  lookBody: "Мій образ ✨ #образ",
  lookAlt: "Відео образу: 3D-аватар обертається",
  lookPublished: "Відео образу опубліковано ✓",
  lookPublishFailed: "Не вдалося опублікувати — відео можна завантажити файлом.",
  avatarSaved: "Аватар збережено ✓",
  saveFailed: "Не вдалося зберегти: ",
  crateOpened: "Ви відкрили: ", crateWear: "Приміряти",
  timeReminder: (m) => `Ви вже ${m} хв в Orysa. Може, перерва? Світ зачекає 🙂`,
  close: "Закрити", cancel: "Скасувати", confirm: "Підтвердити",
  pushOff: "Вимкнути push", pushOn: "Увімкнути push",
  pushNotConfigured: "push не налаштовано на сервері",
  voiceStart: "Записати", voiceRecorded: "Запис готовий",
  voiceStop: "Зупинити запис",
  voiceNoMic: "🎙 Немає доступу до мікрофона",
  cameraTracked: "Камера працює локально, обличчя відстежується на пристрої.",
  cameraManual: "Камера працює локально. Налаштуйте розмір і висоту вручну.",
  cameraFailed: "Камера недоступна. Спробуйте ще раз або виберіть фото.",
  cameraDenied: "Дозвольте камеру або виберіть фото.",
  cameraPending: "Очікуємо на камеру…",
  fitCloth: "Приміряти", fitDress: "Сукня", fitAngle: "Поворот речі", fitMarket: "Маркетплейс", fitCamera: "Камера", fitPhoto: "Фото", fitAdjust: "Налаштувати", fitBack: "Примірка",
  fitPrivate: "Фото й відео залишаються на пристрої.", fitItems: "Речі", fitMode: "Об’ємна примірка", fitFallback: "3D недоступне. Примірка працює у 2D.",
  fitLoading: "Завантажуємо 3D…", fitHint: "Перетягніть річ. Змініть розмір двома пальцями або повзунком.",
  fitReset: "Скинути позицію", fitClear: "Прибрати фото", fitX: "По горизонталі",
  fitFailed: "Не вдалося відкрити фото. Виберіть інше.",
  cameraOff: "Камеру вимкнено.",
  photoLocal: "Фото відкрито лише на цьому пристрої. Налаштуйте річ і збережіть результат.",
  incomingCall: "Вхідний дзвінок",
  callTypes: {audio:"Голосовий дзвінок", video:"Відеодзвінок", avatar:"Дзвінок з аватаром"},
  openIncoming: "Відкрити виклик", declineCall: "Відхилити",
  declineError: "Не вдалося відхилити. Спробуйте ще раз.",
} : {
  removeFile: "Remove", emptyFile: "The file is empty. Choose another one.",
  largeVideo: "Choose a video up to 25 MB.", largeImage: "Choose an image up to 5 MB.",
  videoPreview: "Video preview", photoPreview: "Photo preview",
  previewUnavailable: "Your browser cannot preview this file. Check its format before posting.",
  lookDetails: "Items and actions", lookSearch: "Name, creator, item or top colour",
  lookEmpty: "No matches in loaded looks", lookMatches: "Matching looks • ",
  framing: "Camera framing", cameraViews: ["Full body", "Upper body", "Face", "Shoes"],
  requestError: "Request error",
  unsavePost: "Remove from saved", savePost: "Save post",
  following: "Following", follow: "Follow",
  cancelFollowRequest: "Cancel request",
  joinGroup: "Join", leaveGroup: "Leave community", joinRequested: "Request sent ✓",
  chatActions: "Message actions", chatReply: "Reply", chatOriginal: "Go to original message", chatTyping: "Typing…", newMessages: "New messages",
  voiceNote: "Voice message", chatUnconfirmed: "Delivery unconfirmed. Check the chat.",
  chatPreviousUnconfirmed: "Delivery of your previous message is unconfirmed. Check the chat.",
  chatRefresh: "Refresh messages", chatRefreshFailed: "Could not refresh chat. Try again.",
  chatResend: "This message may have arrived already. Send it again?",
  baseItem: "Base item", filterLooks: "Wardrobe categories", allItems: "All",
  secondsUnit: "s",
  prepareItem: "Prepare photo",
  studioOpen: "My 3D item", studioChoose: "Choose GLB", studioReplace: "Another GLB",
  studioNote: "Open a GLB from Orysa Studio up to 8 MiB. The file stays on this device.",
  studioInvalid: "Choose a valid Orysa Studio GLB up to 8 MiB.",
  studioLocal: "Only on this device",
  studioLoading: "Opening model…",
  itemStudio: "Create 3D on your computer",
  itemOriginal: "Catalog", itemInput: "Image", itemRebuilt: "3D from one image", fitSample: "TripoSR jacket",
  inspectItem: "View in 3D", itemFailed: "3D unavailable", itemRetry: "Retry",
  heroLoading: "Loading 3D…", heroRetry: "Retry 3D",
  posterNote: "Your look is already here — 3D is loading",
  lockedItem: "Unlock this item in reward crates.",
  unsaved: "You have unsaved changes.",
  posterSaved: "Look poster saved 📸",
  noVideoRecord: "This browser cannot record video — try the look poster.",
  noVideoSupport: "This browser does not support video recording — try the look poster.",
  recordingLook: "Recording your look video… 🎬",
  lookReady: "Look video is ready 🎬 Preview and publish if you like it.",
  lookBody: "My look ✨ #look",
  lookAlt: "Look video: the 3D avatar rotates",
  lookPublished: "Look video published ✓",
  lookPublishFailed: "Could not publish — you can download the video file.",
  avatarSaved: "Avatar saved ✓",
  saveFailed: "Could not save: ",
  crateOpened: "You opened: ", crateWear: "Try on",
  timeReminder: (m) => `You have been in Orysa for ${m} min. Maybe a break? The world will wait 🙂`,
  close: "Close", cancel: "Cancel", confirm: "Confirm",
  pushOff: "Turn off push", pushOn: "Turn on push",
  pushNotConfigured: "push is not configured on the server",
  voiceStart: "Record", voiceRecorded: "Recording ready",
  voiceStop: "Stop recording",
  voiceNoMic: "🎙 No microphone access",
  cameraTracked: "The camera works locally; your face is tracked on the device.",
  cameraManual: "The camera works locally. Adjust size and height manually.",
  cameraFailed: "Camera unavailable. Try again or choose a photo.",
  cameraDenied: "Allow camera access in your browser or choose a photo.",
  cameraPending: "Waiting for camera…",
  fitCloth: "Try on", fitDress: "Dress", fitAngle: "Item rotation", fitMarket: "Marketplace", fitCamera: "Camera", fitPhoto: "Photo", fitAdjust: "Adjust", fitBack: "Fitting",
  fitPrivate: "Photos and video stay on this device.", fitItems: "Items", fitMode: "3D fitting", fitFallback: "3D unavailable. Using 2D fitting.",
  fitLoading: "Loading 3D…", fitHint: "Drag the item. Resize with two fingers or the slider.",
  fitReset: "Reset position", fitClear: "Remove photo", fitX: "Horizontal position",
  fitFailed: "Could not open this photo. Choose another.",
  cameraOff: "Camera is off.",
  photoLocal: "The photo is open only on this device. Adjust the item and save the result.",
  incomingCall: "Incoming call",
  callTypes: {audio:"Voice call", video:"Video call", avatar:"Avatar call"},
  openIncoming: "Open call", declineCall: "Decline",
  declineError: "Couldn't decline the call. Try again.",
};

/* Тост замість нативного alert: скло/тема/мова застосунку, не блокує потік. */
function showToast(message, kind, action) {
  document.querySelectorAll(".app-toast").forEach((n) => n.remove());
  const toast = document.createElement("div");
  toast.className = "time-toast app-toast" + (kind === "error" ? " toast-error" : "");
  toast.setAttribute("role", kind === "error" ? "alert" : "status");
  const text = document.createElement("span");
  text.textContent = message || T.requestError;
  const close = document.createElement("button");
  close.type = "button";
  close.setAttribute("aria-label", T.close);
  close.textContent = "\u00d7";
  close.addEventListener("click", () => toast.remove());
  if (action) toast.classList.add("chat-moved");
  toast.append(text);
  if (action) toast.append(action);
  toast.append(close);
  document.body.appendChild(toast);
  setTimeout(() => toast.remove(), action ? 7000 : 4500);
}

/* Динамічні значення оформлення без inline style (CSP style-src 'self'
   їх блокує): сервер віддає data-*, тут застосовуємо через CSSOM. */
document.querySelectorAll("[data-hue]").forEach((el) => {
  el.style.setProperty("--hue", el.dataset.hue);
});
document.querySelectorAll("[data-pct]").forEach((el) => {
  el.style.width = `${Math.max(0, Math.min(100, Number(el.dataset.pct) || 0))}%`;
});
document.querySelectorAll("[data-depth]").forEach((el) => {
  el.style.marginInlineStart = `${(Number(el.dataset.depth) || 0) * 1.5}rem`;
});
document.querySelectorAll("[data-swatch]").forEach((el) => {
  el.style.setProperty("--swatch", el.dataset.swatch);
});

const csrfToken = () => {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute("content") : "";
};

function isWriteRefusal(response, data) {
  return [400, 401, 403, 404, 413, 422, 429].includes(response.status) &&
    data?.ok === false && typeof data.error === "string" && !!data.error.trim();
}

function chatExcerpt(node) {
  return (node?.dataset.rawBody ?? node?.textContent ?? "")
    .replace(/\|\|[\s\S]+?\|\|/g, "•••")
    .replace(/(\*\*|__|\+\+|~~|\x60|>>)([\s\S]+?)\1/g, "$2");
}

function chatPulse() {
  window.orysaHaptic?.("message");
}

function newMessageId() {
  // getRandomValues also works on non-HTTPS development origins.
  return Array.from(crypto.getRandomValues(new Uint8Array(16)),
    byte => byte.toString(16).padStart(2, "0")).join("");
}

// Lost acknowledgements are checked by sender, conversation and receipt.
// Never replay a write or guess from the text, filename or arrival time.
function watchChatReceipt(path, kind, id, status, onResult) {
  if (!/^\/messages\/[a-zA-Z0-9_]{3,30}$/.test(path) || !id) return;
  const events = new AbortController();
  let request, timer, misses = 0, failures = 0;
  function stop() {
    events.abort();
    request?.abort();
    clearTimeout(timer);
    status.removeAttribute("data-checking");
  }
  async function check(event) {
    if (request || events.signal.aborted || document.hidden) return;
    if (!navigator.onLine && event?.type !== "orysa:reachable") return;
    clearTimeout(timer);
    status.toggleAttribute("data-checking", true);
    request = new AbortController();
    const timeout = setTimeout(() => request.abort(), 6000);
    let result;
    try {
      result = await postJson(path + "/receipt", {kind, client_message_id:id}, request.signal);
    } catch (error) {
      // Wait for a recovery signal, but bound requests if only this route is down.
      if (error.rejected || ++failures >= 3) stop();
      return;
    } finally {
      clearTimeout(timeout);
      request = null;
      if (!events.signal.aborted) status.removeAttribute("data-checking");
    }
    if (events.signal.aborted) return;
    if (result?.ok !== true) return stop();
    if (result.state === "unknown") {
      // The server may still be receiving the original request.
      if (++misses < 3) timer = setTimeout(check, misses * 2200);
      else stop();
      return;
    }
    if (!(["removed","failed"].includes(result.state) ||
      (["sent","scheduled"].includes(result.state) && Number.isSafeInteger(result.id) && result.id > 0))) return stop();
    stop();
    onResult(result);
  }
  for (const type of ["online","pageshow","orysa:reachable"]) {
    window.addEventListener(type, check, {signal:events.signal});
  }
  document.addEventListener("visibilitychange", check, {signal:events.signal});
  window.addEventListener("pagehide", event => {
    if (!event.persisted) stop();
  }, {signal:events.signal});
  check();
  return stop;
}

function showChatReceipt(box, state) {
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  if (state === "scheduled") showToast(t("Повідомлення заплановано", "Message scheduled"));
  else if (state === "failed") showToast(t("Не вдалося надіслати за розкладом", "Scheduled send failed"), "error");
  else if (state === "removed") showToast(t("Повідомлення вже видалено або скасовано", "Message already deleted or cancelled"));
  else showToast(t("Надсилання підтверджено", "Message sent"));
  box?.dispatchEvent(new Event("chatrecovered"));
}

// A poll can observe the new lock before the originating hide request
// receives its acknowledgement. In either order the content must vanish.
let hidingOpenChat = false;
let leavingThread = false;
function returnToInbox(hidden) {
  // The same deletion can arrive through the poll and the POST response.
  if (leavingThread) return;
  leavingThread = true;
  location.replace(hidden ? "/messages?hidden=1" : "/messages");
}
function lockConversation() {
  if (pageMain && !pageMain.isConnected) return;
  if (!document.querySelector("main.chat-inbox,.conversation,.chat-gallery")) return;
  document.querySelector(".conversation")?.dispatchEvent(new Event("chatdenied"));
  if (document.querySelector('meta[name="orysa-chat-until"]')) {
    document.dispatchEvent(new Event("orysa:chat-locked"));
  } else {
    // A conversation open in this tab was hidden on another device.
    document.body.hidden = true;
    for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
    // Let the acknowledged hide navigate to the inbox, not back to this
    // thread's password gate. Other sessions still take the normal lock path.
    if (!hidingOpenChat && !leavingThread) location.reload();
  }
}

async function postJson(url, body, signal) {
  const response = await fetch(url, {
    signal, method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Accept": "application/json",
      "X-Requested-With": "fetch",
      "X-CSRF-Token": csrfToken(),
    },
    body: JSON.stringify(body || {}),
  });
  let data = {};
  try { data = await response.json(); } catch (e) { /* порожня відповідь */ }
  if (!response.ok) {
    if (response.status === 423 && data?.locked) lockConversation();
    const error = new Error(data?.error || T.requestError);
    // Only a structured refusal is evidence that a write was rejected.
    // A proxy timeout, network failure or 5xx may follow a committed write.
    error.status = response.status;
    if (response.status === 429) error.retryAfter = Number(response.headers.get("Retry-After") || data?.retryAfter);
    error.rejected = isWriteRefusal(response, data);
    throw error;
  }
  return data;
}

/* Захист від подвійного дотику: другий клік під час запиту не
   перемикає стан назад і не плодить паралельні запити. aria-disabled
   замість disabled — фокус клавіатури не губиться. */
async function guarded(button, fn) {
  if (button.dataset.busy) return;
  button.dataset.busy = "1";
  button.setAttribute("aria-disabled", "true");
  try { await fn(); } finally {
    delete button.dataset.busy;
    button.removeAttribute("aria-disabled");
  }
}



/* Вступ/вихід зі спільноти без перезавантаження. */
(document.addEventListener ? document.addEventListener.bind(document) : () => {})("submit", (event) => {
  const form = event.target.closest('form[action^="/groups/"]');
  if (!form || !window.fetch) return;
  const action = form.getAttribute("action") || "";
  if (!/\/(join|leave)$/.test(action) || form.dataset.busy) return;
  event.preventDefault();
  form.dataset.busy = "1";
  const button = form.querySelector('button[type="submit"]');
  if (button) button.setAttribute("aria-disabled", "true");
  postJson(action)
    .then((data) => {
      if (!button) return;
      button.classList.remove("pop"); void button.offsetWidth;
      button.classList.add("pop");
      if (data.requested) {
        button.textContent = T.joinRequested;
        button.disabled = true;
      } else if (data.member) {
        form.setAttribute("action", action.replace(/\/join$/, "/leave"));
        button.textContent = T.leaveGroup;
        button.className = "btn btn-secondary";
      } else {
        form.setAttribute("action", action.replace(/\/leave$/, "/join"));
        button.textContent = T.joinGroup;
        button.className = "btn btn-primary";
      }
    })
    .catch((e) => showToast(e.message, "error"))
    .finally(() => {
      delete form.dataset.busy;
      if (button && !button.disabled) button.removeAttribute("aria-disabled");
    });
});

/* Коментарі без перезавантаження: жива поява, текст лише textContent. */
(document.addEventListener ? document.addEventListener.bind(document) : () => {})("submit", (event) => {
  const form = event.target.closest(".comment-form");
  if (!form || event.defaultPrevented || form.action?.includes("/live/") || form.classList?.contains("message-form") || form.classList?.contains("voice-form") || !window.fetch) return;
  const input = form.querySelector('input[name="body"]');
  // Group membership forms use comment-form styling but submit a username.
  if (!input) return;
  event.preventDefault();
  const button = form.querySelector('button[type="submit"]');
  const submitted = input.value;
  const body = submitted.trim();
  if (!body || form.dataset.busy) return;
  form.dataset.busy = "1";
  if (button) button.setAttribute("aria-disabled", "true");
  const parent = form.querySelector('input[name="parent_id"]');
  postJson(form.getAttribute("action"),
           { body, parent_id: parent ? parent.value : "" })
    .then((data) => {
      // A slow response must not erase a second comment already being typed.
      if (input.value === submitted) input.value = "";
      const card = form.closest(".post, .card") || document;
      const count = card.querySelector(":scope > .post-actions [data-comment-count]");
      if (count && Number.isInteger(data.comment_count)) count.textContent = data.comment_count;
      let list = card.querySelector(".comments");
      if (!list) {
        list = document.createElement("div");
        list.className = "comments";
        form.before(list);
      }
      const empty = list.querySelector(":scope > .muted");
      if (empty) empty.remove();
      const node = document.createElement("div");
      node.className = "comment comment-new";
      if (data.parent_id) node.dataset.depth = "1";
      const wrap = document.createElement("div");
      wrap.className = "comment-body";
      const author = document.createElement("a");
      author.className = "author-name";
      author.href = "/profile/" + encodeURIComponent(data.username || "");
      author.textContent = data.display_name || data.username || "";
      const meta = document.createElement("span");
      meta.className = "muted";
      meta.textContent = " @" + (data.username || "");
      const text = document.createElement("p");
      text.dir = "auto";
      text.textContent = data.body || body;
      wrap.append(author, meta, text);
      node.appendChild(wrap);
      const thread = form.closest(".thread-card");
      const origin = parent && form.closest(".comment");
      if (Number.isSafeInteger(data.id) && data.id > 0) {
        const videoReply = document.createElement("a");
        videoReply.className = "video-answer";
        videoReply.href = "/video-editor?reply=" + data.id;
        videoReply.textContent = document.documentElement.lang === "uk" ? "▷ Відеовідповідь" : "▷ Video reply";
        wrap.append(videoReply, " ");
        if (thread) {
          node.id = "comment-" + data.id;
          const details = document.createElement("details");
          details.className = "reply-box";
          const summary = document.createElement("summary");
          summary.textContent = document.documentElement.lang === "uk" ? "Відповісти" : "Reply";
          const nested = thread.querySelector("form.thread-entry").cloneNode(true);
          nested.classList.remove("thread-entry");
          delete nested.dataset.busy;
          delete nested.dataset.submitting;
          const target = document.createElement("input");
          target.type = "hidden";
          target.name = "parent_id";
          target.value = data.id;
          nested.append(target);
          const field = nested.elements.body;
          field.value = "";
          field.placeholder = summary.textContent;
          field.setAttribute("aria-label", summary.textContent + " · @" + data.username);
          const submit = nested.querySelector("button");
          submit.disabled = false;
          submit.removeAttribute("aria-disabled");
          submit.removeAttribute("aria-busy");
          details.append(summary, nested);
          wrap.append(details);
        } else {
          const link = document.createElement("a");
          link.className = "muted";
          link.href = form.action + "#comment-" + data.id;
          link.textContent = document.documentElement.lang === "uk" ? "↩ Відповісти" : "↩ Reply";
          wrap.append(link);
        }
      }
      if (origin && thread) {
        let tail = origin;
        while (tail.nextElementSibling?.dataset.depth === "1") tail = tail.nextElementSibling;
        tail.after(node);
      } else list.appendChild(node);
      if (thread) thread.dispatchEvent(new CustomEvent("thread-sent", {detail:{count:data.comment_count,submitted,parent:parent?.value}}));
      if (node.isConnected) node.scrollIntoView({block: "nearest", behavior:
        window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
    })
    .catch((e) => showToast(e.message, "error"))
    .finally(() => {
      delete form.dataset.busy;
      if (button) button.removeAttribute("aria-disabled");
      if (input.isConnected && (form.contains(document.activeElement) || document.activeElement === document.body && !document.querySelector("dialog[open]"))) input.focus({preventScroll:true});
    });
});

/* ---------- Лайки, підписки, підтвердження, лічильник символів ---------- */

(document.addEventListener ? document.addEventListener.bind(document) : () => {})("click", (event) => {
  const button = event.target.closest("[data-like]");
  if (button) setPostLike(button);
});

function setPostLike(button, activeOnly = false, feedback) {
  guarded(button, async () => {
    try {
      const data = await postJson(`/posts/${button.dataset.like}/like`, activeOnly ? {active:true} : {});
      button.classList.toggle("liked", data.liked);
      button.setAttribute("aria-pressed", data.liked ? "true" : "false");
      if (data.liked && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        button.classList.remove("pop");
        void button.offsetWidth; // перезапуск анімації
        button.classList.add("pop");
        const burst = document.createElement("span");
        burst.className = "heart-burst";
        burst.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 20.5C7 16.5 3.5 13.2 3.5 9.6 3.5 6.9 5.6 5 8 5c1.7 0 3.2.9 4 2.2C12.8 5.9 14.3 5 16 5c2.4 0 4.5 1.9 4.5 4.6 0 3.6-3.5 6.9-8.5 10.9Z"/></svg>';
        burst.setAttribute("aria-hidden", "true");
        button.appendChild(burst);
        setTimeout(() => burst.remove(), 850);
      }
      button.querySelector("[data-like-count]").textContent = data.like_count;
      if (data.liked) feedback?.();
    } catch (e) { showToast(e.message, "error"); }
  });
}

function quickLike(button, x, y) {
  if (!button) return;
  const heart = () => {
    if (!button.isConnected || document.hidden || document.querySelector("dialog[open]")) return;
    const mark = document.createElement("span");
    mark.className = "fluid-photo-like";
    mark.setAttribute("aria-hidden", "true");
    mark.textContent = "♥";
    mark.style.left = x + "px";
    mark.style.top = y + "px";
    document.body.append(mark);
    setTimeout(() => mark.remove(), 670);
  };
  if (button.getAttribute("aria-pressed") === "true") heart();
  else setPostLike(button, true, heart);
}

// Touch browsers need not emit dblclick. Track actual taps, ignoring scroll,
// pinch, long presses and controls. Keep mouse double-click support.
function watchTapPair(root, targetFor, action) {
  let down, first, lastTouch = -Infinity;
  root.addEventListener("pointerdown", e => {
    down = null;
    if (!e.isPrimary || e.button || e.pointerType === "mouse") { first = null; return; }
    const target = targetFor(e);
    if (!target) { first = null; return; }
    down = {target, id:e.pointerId, x:e.clientX, y:e.clientY, time:performance.now()};
  },true);
  root.addEventListener("pointercancel", () => { first = down = null; },true);
  root.addEventListener("pointerup", e => {
    const start = down;
    down = null;
    if (!start || start.id !== e.pointerId || start.target !== targetFor(e) ||
        performance.now() - start.time > 380 || Math.hypot(e.clientX-start.x,e.clientY-start.y)>16) {
      first = null;
      return;
    }
    const previous = first;
    first = start;
    if (!previous || previous.target !== start.target || start.time - previous.time > 400 ||
        Math.hypot(start.x-previous.x,start.y-previous.y)>42) return;
    first = null;
    lastTouch = performance.now();
    action(e, start.target);
  },true);
  return () => performance.now() - lastTouch < 550;
}

(document.addEventListener ? document.addEventListener.bind(document) : () => {})("click", (event) => {
  const button = event.target.closest("[data-reaction]");
  if (!button) return;
  guarded(button, async () => {
    try {
      const data = await postJson(
        `/posts/${button.dataset.reaction}/reactions`,
        { emoji: button.dataset.emoji });
      const bar = button.closest(".reaction-bar");
      bar.querySelectorAll("[data-reaction]").forEach((btn) => {
        const mine = data.mine === btn.dataset.emoji;
        btn.classList.toggle("mine", mine);
        btn.setAttribute("aria-pressed", mine ? "true" : "false");
        const count = data.counts[btn.dataset.emoji] || 0;
        btn.querySelector("[data-reaction-count]").textContent =
          count ? String(count) : "";
      });
      button.classList.remove("pop");
      void button.offsetWidth;
      button.classList.add("pop");
    } catch (e) { showToast(e.message, "error"); }
  });
});

(document.addEventListener ? document.addEventListener.bind(document) : () => {})("click", (event) => {
  const button = event.target.closest("[data-bookmark]");
  if (!button) return;
  guarded(button, async () => {
    try {
      const data = await postJson(`/posts/${button.dataset.bookmark}/bookmark`);
      button.setAttribute("aria-pressed", data.saved ? "true" : "false");
      button.setAttribute("aria-label",
        data.saved ? T.unsavePost : T.savePost);
      button.classList.toggle("saved", data.saved);
    } catch (e) { showToast(e.message, "error"); }
  });
});

(document.addEventListener ? document.addEventListener.bind(document) : () => {})("click", (event) => {
  const button = event.target.closest("[data-follow]");
  if (!button) return;
  guarded(button, async () => {
    try {
      const intent = button.dataset.requested === "1" ? "cancel" :
        button.dataset.following === "1" ? "unfollow" : "follow";
      const data = await postJson(`/users/${encodeURIComponent(button.dataset.follow)}/follow`, {intent});
      if (!data?.ok || typeof data.following !== "boolean") throw new Error(T.requestError);
      const requested = data.requested === true && !data.following;
      button.dataset.following = data.following ? "1" : "0";
      button.dataset.requested = requested ? "1" : "0";
      button.textContent = requested ? T.cancelFollowRequest : data.following ? T.following : T.follow;
      button.classList.toggle("btn-secondary", requested || data.following);
      button.classList.toggle("btn-primary", !requested && !data.following);
      if (button.matches(".watch-follow")) {
        for (const peer of document.querySelectorAll(".watch-follow")) {
          if (peer.dataset.follow !== button.dataset.follow) continue;
          peer.hidden = data.following;
          peer.dataset.requested = button.dataset.requested;
          peer.dataset.following = button.dataset.following;
          peer.textContent = button.textContent;
          peer.removeAttribute("aria-label");
        }
      }
      if (requested && intent === "follow") showToast(T.joinRequested);
      const profile = button.closest(".profile-head");
      if (profile && ((data.private && profile.id === "world-room") ||
                      (data.following && profile.id !== "world-room"))) {
        location.reload();
        return;
      }
      const n = data.follower_count;
      if (!Number.isInteger(n) || n < 0) return;
      const uk = document.documentElement.lang === "uk";
      const words = uk ? {one: "підписник", few: "підписники", many: "підписників", other: "підписників"}
                       : {one: "follower", other: "followers"};
      const unit = words[new Intl.PluralRules(uk ? "uk" : "en").select(n)] || words.other;
      const stats = button.closest(".person-card, .hero-person")?.querySelector(".person-sub br");
      if (stats?.nextSibling) stats.nextSibling.textContent = n + " " + unit;
      const counter = profile?.querySelector("[data-follower-count]");
      if (counter) {
        counter.textContent = n;
        counter.parentElement.replaceChildren(counter, " " + unit);
      }
    } catch (e) { showToast(e.message, "error"); }
  });
});

/* Підтвердження — власний нижній шит у стилі застосунку, не системний
   confirm(). Без <dialog> — чесний fallback на confirm(). */
function confirmSheet(message, actionLabel, signal) {
  return new Promise((resolve) => {
    const dlg = document.createElement("dialog");
    if (typeof dlg.showModal !== "function") { resolve(confirm(message)); return; }
    dlg.className = "confirm-sheet";
    const text = document.createElement("p");
    text.textContent = message;
    dlg.setAttribute("aria-label", message);
    const row = document.createElement("div");
    row.className = "confirm-sheet-row";
    const cancel = document.createElement("button");
    cancel.type = "button"; cancel.className = "btn btn-secondary";
    cancel.textContent = T.cancel || "Cancel";
    const ok = document.createElement("button");
    ok.type = "button"; ok.className = actionLabel ? "btn btn-primary" : "btn btn-danger";
    ok.textContent = actionLabel || T.confirm || "Confirm";
    row.append(cancel, ok); dlg.append(text, row);
    document.body.append(dlg);
    const done = value => {
      signal?.removeEventListener("abort", dismiss);
      dlg.close(); dlg.remove(); resolve(value);
    };
    const dismiss = () => done(false);
    signal?.addEventListener("abort", dismiss, {once:true});
    cancel.addEventListener("click", dismiss);
    ok.addEventListener("click", () => done(true));
    dlg.addEventListener("cancel", dismiss);
    dlg.addEventListener("click", (e) => { if (e.target === dlg) done(false); });
    dlg.showModal(); cancel.focus();
  });
}
document.querySelectorAll("form[data-confirm]").forEach((form) => {
  let pending = false;
  let replay = false;
  form.addEventListener("submit", async (event) => {
    if (replay || event.defaultPrevented) return;
    event.preventDefault();
    // Лише підтверджена дія має дійти до інших обробників форми.
    event.stopImmediatePropagation();
    if (pending || form.dataset.submitting) return;
    pending = true;
    const button = event.submitter;
    try {
      if (!await confirmSheet(form.dataset.confirm) || !form.isConnected) return;
      if (button && (button.form !== form || button.disabled)) return;
      replay = true;
      form.requestSubmit(button || undefined);
    } finally {
      replay = false;
      pending = false;
    }
  });
});
function renderLookFrame({renderer, scene, camera}, ctx) {
  const source = renderer.domElement;
  const out = ctx.canvas;
  if (renderer.getContext().isContextLost?.()) throw new Error("3D unavailable");
  // Render the current camera and pose at photo resolution, then restore
  // the drawing buffer before yielding control back to the editor.
  const ratio = renderer.getPixelRatio();
  const size = renderer.getSize({set: (width, height) => ({width, height})});
  try {
    renderer.setSize(out.width / ratio, out.height / ratio, false);
    renderer.render(scene, camera);
    ctx.drawImage(source, 0, 0, out.width, out.height);
  } finally {
    renderer.setSize(size.width, size.height, false);
    renderer.render(scene, camera);
  }
}

// Add the wardrobe draft before the standard submit guard and story picker bind.
function prepareLookStory() {
  const poster = document.getElementById("avatar-poster");
  const csrf = document.querySelector('meta[name="csrf-token"]');
  if (!poster || !csrf?.content || typeof DataTransfer !== "function" ||
      typeof HTMLDialogElement === "undefined" || !HTMLDialogElement.prototype.showModal) return;

  const form = document.createElement("form");
  form.action = "/stories";
  form.method = "post";
  form.enctype = "multipart/form-data";
  const token = document.createElement("input");
  token.type = "hidden";
  token.name = "csrf_token";
  token.value = csrf.content;
  const picker = document.createElement("input");
  picker.type = "file";
  picker.name = "image";
  picker.accept = "image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm";
  picker.hidden = true;
  picker.required = true;
  picker.dataset.autosubmitForm = "";
  form.append(token, picker);
  document.body.append(form);

  const button = document.createElement("button");
  button.id = "look-story";
  button.className = "tool-btn";
  button.type = "button";
  button.disabled = true;
  button.innerHTML = '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="1.8"><path d="M21 12a9 9 0 1 1-9-9M8 12h8m-4-4v8"/><circle cx="18.5" cy="5.5" r="1.8"/></svg><span></span>';
  const uk = document.documentElement.lang === "uk";
  const label = button.lastElementChild;
  const title = uk ? "В історію" : "Add to story";
  label.textContent = title;
  poster.before(button);
  form.addEventListener("close", () => button.focus({preventScroll: true}), true);
  button.addEventListener("click", async () => {
    const {camera} = editorViewer;
    button.disabled = true;
    label.textContent = uk ? "Готуємо…" : "Preparing…";
    try {
      const out = document.createElement("canvas");
      out.width = 900;
      out.height = Math.round(out.width / camera.aspect);
      const ctx = out.getContext("2d");
      const glow = ctx.createRadialGradient(630, 300, 30, 480, 480, 850);
      glow.addColorStop(0, "#865684");
      glow.addColorStop(.55, "#422967");
      glow.addColorStop(1, "#161026");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, out.width, out.height);
      renderLookFrame(editorViewer, ctx);
      const blob = await new Promise(resolve => out.toBlob(resolve, "image/jpeg", .94));
      if (!blob) throw new Error("Empty image");
      const transfer = new DataTransfer();
      transfer.items.add(new File([blob], "orysa-look.jpg", {type: blob.type}));
      picker.files = transfer.files;
      picker.dispatchEvent(new Event("change", {bubbles: true}));
    } catch {
      showToast(uk ? "Не вдалося створити фото образу" : "Could not capture the look");
    } finally {
      button.disabled = false;
      label.textContent = title;
    }
  });
}
prepareLookStory();

/* Блокуємо повторну відправку одразу. Даємо браузеру спочатку
   зчитати ім’я та значення кнопки, а AJAX-обробникам — скасувати перехід. */
document.querySelectorAll("form[method=post i], form[method=POST]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    if (form.dataset.submitting) {
      event.preventDefault();
      event.stopImmediatePropagation();
      return;
    }
    form.dataset.submitting = "1";
    setTimeout(() => {
      if (event.defaultPrevented) {
        delete form.dataset.submitting;
        return;
      }
      const buttons = form.querySelectorAll("button:enabled[type=submit], button:enabled:not([type])");
      buttons.forEach((b) => { b.disabled = true; b.setAttribute("aria-busy", "true"); });
      setTimeout(() => {
        delete form.dataset.submitting;
        buttons.forEach((b) => { b.disabled = false; b.removeAttribute("aria-busy"); });
      }, 15000);
    }, 0);
  });
});

document.querySelectorAll("textarea[data-counter]").forEach((area) => {
  const counter = document.getElementById(area.dataset.counter);
  if (!counter) return;
  const update = () => { counter.textContent = `${area.value.length} / ${area.maxLength}`; };
  area.addEventListener("input", update);
  update();
});

const isWebM = file => file.type === "video/webm" || /\.webm$/i.test(file.name);
function webmNotice() {
  return document.documentElement.lang === "uk"
    ? "Деякі браузери не підтримують WebM. Для ширшої сумісності виберіть MP4."
    : "Some browsers cannot play WebM. Choose MP4 for wider compatibility.";
}

/* Local attachments never leave the browser until the post form is submitted. */
document.querySelectorAll('.composer-form input[type="file"][name="image"]').forEach(input => {
  const form = input.form;
  const picker = input.closest("label");
  if (!form || !picker) return;
  const profilePost=!!form.closest("#profile-publish");
  const answering = form.classList.contains("video-reply-form");
  if (!answering && navigator.mediaDevices?.getUserMedia && window.DataTransfer) {
    const camera = document.createElement("button");
    camera.type = "button";
    camera.className = "btn btn-secondary composer-camera";
    camera.textContent = document.documentElement.lang === "uk" ? "Камера" : "Camera";
    camera.addEventListener("click", async () => {
      camera.disabled = true;
      try {
        const {composeCamera} = await import(versioned("/static/camera-tools.js"));
        await composeCamera(input);
      } catch { camera.textContent = T.requestError; }
      finally { camera.disabled = false; }
    });
    picker.after(camera);
  }
  if (window.DataTransfer && window.HTMLDialogElement) {
    const edit = document.createElement("button");
    const uk = document.documentElement.lang === "uk";
    edit.type = "button";
    edit.className = "btn btn-secondary";
    edit.dataset.testid = "video-edit";
    edit.textContent = uk ? "Монтаж відео" : "Edit video";
    // All entry points share the lazy import. A second tap must not open a
    // second native modal while the first editor is still loading. Keep the
    // launchers focusable (aria-disabled + a guard) so closing the dialog
    // can restore focus, and leave the media encoder's native disabled state
    // untouched.
    const launches = [edit];
    let editorLoading = false;
    async function launchEditor(trigger, open, failure) {
      if (editorLoading || trigger.disabled) return;
      editorLoading = true;
      const dialog = form.closest("dialog");
      const composer = form.closest("details.composer");
      let cancelled = false;
      const cancel = () => { cancelled = true; };
      const toggle = () => { if (!composer.open) cancel(); };
      const clearLoading = () => {
        for (const button of launches) button.removeAttribute("aria-disabled");
        trigger.removeAttribute("aria-busy");
      };
      for (const button of launches) button.setAttribute("aria-disabled", "true");
      trigger.setAttribute("aria-busy", "true");
      dialog?.addEventListener("close", cancel, {once:true});
      composer?.addEventListener("toggle", toggle);
      window.addEventListener("pagehide", cancel, {once:true});
      form.querySelector("video.composer-preview")?.pause();
      try {
        const tools = await import(versioned("/static/local-video.js"));
        // During the import the composer may be dismissed, a route mounted
        // in its place, or another modal opened. Never attach to a stale view.
        if (cancelled || !form.isConnected || trigger.disabled ||
            !trigger.getClientRects().length || trigger.closest("[hidden],[inert]") ||
            (composer && !composer.open) || (dialog && !dialog.open) ||
            [...document.querySelectorAll("dialog[open]")].some(d => !d.contains(form))) return;
        clearLoading();
        trigger.focus({preventScroll:true});
        open(tools);
      } catch {
        if (!cancelled && form.isConnected) failure();
      } finally {
        clearLoading();
        editorLoading = false;
        dialog?.removeEventListener("close", cancel);
        composer?.removeEventListener("toggle", toggle);
        window.removeEventListener("pagehide", cancel);
      }
    }
    if (location.pathname === "/video-editor") {
      const launch=document.createElement("div");
      launch.className="studio-launch";
      const full=document.createElement("button");
      full.type="button";
      full.className="btn studio-start";
      full.textContent=uk?"Відкрити OpenCut":"Open OpenCut";
      edit.className="btn btn-secondary cut-open";
      edit.textContent=uk?"Інші інструменти":"More tools";
      const note=document.createElement("small");
      note.setAttribute("role","status");
      note.textContent=uk?"OpenCut для повного монтажу. Для фільтрів і стиснення виберіть «Інші інструменти».":"OpenCut for full editing. Choose More tools for filters and compression.";
      const resume=document.createElement("button");
      resume.type="button";
      resume.className="btn studio-resume";
      resume.textContent=uk?"Продовжити попередній монтаж":"Resume last edit";
      const profile=document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
      const draftKey=profile&&"orysa.oc:"+profile+":"+location.pathname+location.search;
      const refresh=()=>{
        resume.hidden=true;
        try{resume.hidden=!draftKey||!sessionStorage.getItem(draftKey)}catch{}
      };
      refresh();
      launch.append(full,edit,resume,note);
      if(answering)picker.after(launch);
      else form.prepend(launch);
      launches.push(full,resume);
      full.onclick=resume.onclick=event=>{
        const trigger=event.currentTarget;
        const restore=trigger===resume;
        launchEditor(trigger,({startClassic})=>{
          startClassic(input,uk,()=>{
            note.textContent=uk?(answering?"Відео готове. Перевірте його й натисніть «Опублікувати відповідь».":"Відео готове. Перевірте його, додайте підпис і опублікуйте."):"Video ready. Review it before publishing.";
            form.querySelector(".attachment-preview")?.scrollIntoView({block:"center"});
          },restore?sessionStorage.getItem(draftKey):null,refresh);
        },()=>{note.textContent=uk?"Не вдалося відкрити монтаж. Спробуйте ще раз.":"Cannot load the editor. Try again."});
      };
    } else {
      edit.classList.add("inline-video-edit");
      picker.after(edit);
    }
    edit.addEventListener("click", () => launchEditor(edit,({editVideo})=>{
      editVideo(input, uk, versioned("/static/local-video-worker.js"));
    },()=>{
      edit.textContent = uk ? "Повторити запуск монтажу" : "Retry video editor";
    }));
  }
  const box = document.createElement("div");
  box.className = "attachment-preview";
  box.hidden = true;
  const details = document.createElement("div");
  const name = document.createElement("span");
  name.dir = "auto";
  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "btn btn-secondary";
  remove.textContent = T.removeFile;
  const feedback = document.createElement("small");
  feedback.setAttribute("role", "status");
  details.append(name, remove);
  box.append(details, feedback);
  const alt = form.elements.image_alt;
  const placeholder = form.querySelector("img.composer-preview");
  if (placeholder) placeholder.replaceWith(box);
  else form.querySelector(".composer-actions").before(box);
  let previewUrl = null;
  let preview;
  function release() {
    if (preview) {
      preview.onerror = null;
      preview.pause?.();
      preview.removeAttribute("src");
      if (preview.tagName === "VIDEO") preview.load();
      preview.remove();
      preview = null;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }
  function update(event) {
    release();
    const grade = form.querySelector('input[name="video_filter"]');
    if (grade && !event?.detail?.edited && event?.type === "change") grade.remove();
    input.setCustomValidity("");
    const file = input.files?.[0];
    if (answering) form.querySelector('button[type="submit"]').disabled = !file;
    box.hidden = !file;
    feedback.textContent = "";
    name.textContent = file?.name || "";
    const video = !!file && (file.type.startsWith("video/") || /\.(mp4|mov|webm)$/i.test(file.name));
    if (alt) alt.hidden = alt.disabled = video || !file;
    const inlineEdit = form.querySelector(".inline-video-edit");
    if (inlineEdit) {
      inlineEdit.hidden = profilePost ? !video : !!file && !video;
      inlineEdit.textContent = document.documentElement.lang === "uk"
        ? (video ? "Монтаж" : "Монтаж відео") : (video ? "Edit" : "Edit video");
    }
    form.classList.toggle("post-has-video",video);
    if (!file) return;
    const limit = video ? 25 : 5;
    if (file.size > limit * 1024 * 1024 || !file.size) {
      feedback.textContent = !file.size ? T.emptyFile : (video ? T.largeVideo : T.largeImage);
      input.setCustomValidity(feedback.textContent);
      // Large originals stay local. Let the user see and trim the clip while
      // phone-video.js prepares an uploadable copy in the background.
      if (!video || !file.size || file.size > 1e9) return;
    }
    if (isWebM(file)) feedback.textContent = webmNotice();
    preview = document.createElement(video ? "video" : "img");
    preview.className = "composer-preview";
    if (video) {
      preview.controls = true;
      preview.playsInline = true;
      preview.preload = "metadata";
      const applied = form.querySelector('input[name="video_filter"]')?.value;
      if (applied && /^[a-z]+$/.test(applied)) preview.classList.add("filter-" + applied);
      preview.setAttribute("aria-label", T.videoPreview);
    } else {
      preview.alt = T.photoPreview;
    }
    preview.onerror = () => {
      feedback.textContent = T.previewUnavailable;
      release();
    };
    previewUrl = URL.createObjectURL(file);
    preview.src = previewUrl;
    box.prepend(preview);
  }
  remove.addEventListener("click", () => {
    input.value = "";
    input.dispatchEvent(new Event("change", {bubbles: true}));
    input.focus({preventScroll: true});
  });
  input.addEventListener("change", update);
  form.addEventListener("reset", () => queueMicrotask(() => {
    form.querySelector('input[name="video_filter"]')?.remove();
    update();
  }));
  form.closest("details.composer")?.addEventListener("toggle", event => {
    if (!event.target.open) preview?.pause?.();
  });
  window.addEventListener("pagehide", release);
  window.addEventListener("pageshow", event => { if (event.persisted) update(); });
  update();
});

/* The picker only opens a local draft. Keep the original CSRF-protected form. */
document.querySelectorAll("input[data-autosubmit-form]").forEach(bindStoryDraft);
function bindStoryDraft(input) {
  const form = input.form;
  if (!form) return;
  const uk = document.documentElement.lang === "uk";
  const dialog = document.createElement("dialog");
  const title = uk ? "Ваша історія" : "Your story";
  const publish = uk ? "Опублікувати" : "Publish";
  if (!dialog.showModal) {
    input.addEventListener("change", () => {
      const file = input.files?.[0];
      if (!file) return;
      const warning = isWebM(file) ? webmNotice() + "\n" : "";
      if (confirm(warning + publish + "?")) input.form.submit();
      else input.value = "";
    });
    return;
  }
  dialog.className = "story-review";
  dialog.setAttribute("aria-label", title);
  const add = (tag, text = "") => {
    const el = document.createElement(tag);
    el.textContent = text;
    dialog.append(el);
    return el;
  };
  add("h2", title);
  const replace = add("button", uk ? "Змінити файл" : "Change file");
  replace.type = "button";
  replace.className = "btn btn-secondary";
  replace.addEventListener("click", () => input.click());
  const stage = add("div");
  const note = add("small");
  note.setAttribute("role", "status");
  const caption = add("textarea");
  caption.name = "body";
  caption.rows = 2;
  caption.maxLength = 280;
  caption.placeholder = uk ? "Додайте підпис…" : "Add a caption…";
  caption.setAttribute("aria-label", caption.placeholder);
  const audience = add("select");
  audience.name = "audience";
  audience.setAttribute("aria-label", uk ? "Аудиторія" : "Audience");
  audience.add(new Option(uk ? "Публічно, якщо дозволено" : "Public if allowed", "public"));
  audience.add(new Option(uk ? "Лише близькі друзі" : "Close friends only", "close"));
  const cancel = add("button", uk ? "Скасувати" : "Cancel");
  cancel.type = "button";
  cancel.className = "btn btn-secondary";
  cancel.addEventListener("click", () => dialog.close());
  const send = add("button", publish);
  send.type = "submit";
  send.className = "btn btn-primary";
  form.append(dialog);
  let url;
  function release() {
    const media = stage.firstElementChild;
    if (media) {
      media.onerror = null;
      media.pause?.();
      media.removeAttribute("src");
      media.load?.();
      media.remove();
    }
    if (url) URL.revokeObjectURL(url);
    url = null;
  }
  function clear() {
    release();
    input.value = "";
    caption.value = "";
    audience.selectedIndex = 0;
    send.disabled = true;
  }
  dialog.addEventListener("close", clear);
  window.addEventListener("pagehide", () => {
    if (dialog.open) dialog.close();
    clear();
  });
  input.addEventListener("change", () => {
    release();
    const file = input.files?.[0];
    send.disabled = true;
    if (!file) {
      note.textContent = uk ? "Виберіть файл" : "Choose a file";
      return;
    }
    if (!dialog.open) dialog.showModal();
    const video = file.type.startsWith("video/") || /\.(mp4|webm)$/i.test(file.name);
    if (!file.size || file.size > (video ? 25 : 5) * 1024 * 1024) {
      note.textContent = !file.size ? T.emptyFile : video ? T.largeVideo : T.largeImage;
      return;
    }
    note.textContent = isWebM(file) ? webmNotice() : (uk ? "Доступна 24 години" : "Visible for 24 hours");
    const media = document.createElement(video ? "video" : "img");
    if (video) {
      media.controls = true;
      media.playsInline = true;
      media.preload = "metadata";
      media.setAttribute("aria-label", T.videoPreview);
    } else media.alt = T.photoPreview;
    media.onerror = () => {
      note.textContent = T.previewUnavailable;
      send.disabled = true;
      release();
    };
    url = URL.createObjectURL(file);
    media.src = url;
    stage.append(media);
    send.disabled = false;
  });
}

/* Виділення вмісту readonly-поля одним кліком (посилання-подарунок);
   inline onclick CSP теж блокує. */
document.querySelectorAll("input[data-select-on-click]").forEach((input) => {
  input.addEventListener("click", () => input.select());
});

/* ============================ 3D-аватар ============================ */

function hexRgb(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}
function shade(hex, factor) {
  return hexRgb(hex).map((v) => Math.min(1, v * factor));
}

/* Матриці 4x4 (column-major, як у WebGL) */
const M = {
  identity: () => [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1],
  multiply(a, b) {
    const out = new Array(16).fill(0);
    for (let c = 0; c < 4; c++)
      for (let r = 0; r < 4; r++)
        for (let k = 0; k < 4; k++) out[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
    return out;
  },
  translate: (x, y, z) => [1,0,0,0, 0,1,0,0, 0,0,1,0, x,y,z,1],
  scale: (x, y, z) => [x,0,0,0, 0,y,0,0, 0,0,z,0, 0,0,0,1],
  rotX(a) { const c = Math.cos(a), s = Math.sin(a);
    return [1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]; },
  rotY(a) { const c = Math.cos(a), s = Math.sin(a);
    return [c,0,-s,0, 0,1,0,0, s,0,c,0, 0,0,0,1]; },
  rotZ(a) { const c = Math.cos(a), s = Math.sin(a);
    return [c,s,0,0, -s,c,0,0, 0,0,1,0, 0,0,0,1]; },
  perspective(fovy, aspect, near, far) {
    const f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far);
    return [f / aspect,0,0,0, 0,f,0,0, 0,0,(far + near) * nf,-1, 0,0,2 * far * near * nf,0];
  },
  apply(m, v) {
    return [
      m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12],
      m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13],
      m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14],
    ];
  },
  applyDir(m, v) {
    const out = [
      m[0] * v[0] + m[4] * v[1] + m[8] * v[2],
      m[1] * v[0] + m[5] * v[1] + m[9] * v[2],
      m[2] * v[0] + m[6] * v[1] + m[10] * v[2],
    ];
    const len = Math.hypot(out[0], out[1], out[2]) || 1;
    return out.map((x) => x / len);
  },
};

/* Збирач геометрії: трикутники з позиціями, нормалями та кольорами */
class Geometry {
  constructor() { this.pos = []; this.norm = []; this.col = []; }
  triangle(a, b, c, na, nb, nc, color, matrix) {
    for (const [p, n] of [[a, na], [b, nb], [c, nc]]) {
      this.pos.push(...M.apply(matrix, p));
      this.norm.push(...M.applyDir(matrix, n));
      this.col.push(...color);
    }
  }
  quad(a, b, c, d, n, color, matrix) { // a-b-c-d проти годинникової
    this.triangle(a, b, c, n, n, n, color, matrix);
    this.triangle(a, c, d, n, n, n, color, matrix);
  }
  matrix(o) {
    let m = M.translate(o.x || 0, o.y || 0, o.z || 0);
    if (o.rz) m = M.multiply(m, M.rotZ(o.rz));
    if (o.ry) m = M.multiply(m, M.rotY(o.ry));
    if (o.rx) m = M.multiply(m, M.rotX(o.rx));
    if (o.sx || o.sy || o.sz) m = M.multiply(m, M.scale(o.sx || 1, o.sy || 1, o.sz || 1));
    return m;
  }
  box(w, h, d, color, o = {}) {
    const m = this.matrix(o), x = w / 2, y = h / 2, z = d / 2;
    const faces = [
      { n: [0,0,1],  q: [[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]] },
      { n: [0,0,-1], q: [[x,-y,-z],[-x,-y,-z],[-x,y,-z],[x,y,-z]] },
      { n: [1,0,0],  q: [[x,-y,z],[x,-y,-z],[x,y,-z],[x,y,z]] },
      { n: [-1,0,0], q: [[-x,-y,-z],[-x,-y,z],[-x,y,z],[-x,y,-z]] },
      { n: [0,1,0],  q: [[-x,y,z],[x,y,z],[x,y,-z],[-x,y,-z]] },
      { n: [0,-1,0], q: [[-x,-y,-z],[x,-y,-z],[x,-y,z],[-x,-y,z]] },
    ];
    for (const f of faces) this.quad(...f.q, f.n, color, m);
  }
  cylinder(rTop, rBottom, h, color, o = {}, segments = 20) {
    const m = this.matrix(o), y = h / 2;
    for (let i = 0; i < segments; i++) {
      const a1 = (i / segments) * Math.PI * 2, a2 = ((i + 1) / segments) * Math.PI * 2;
      const p = (r, a, yy) => [r * Math.cos(a), yy, r * Math.sin(a)];
      const n1 = [Math.cos(a1), 0, Math.sin(a1)], n2 = [Math.cos(a2), 0, Math.sin(a2)];
      const b1 = p(rBottom, a1, -y), b2 = p(rBottom, a2, -y);
      const t1 = p(rTop, a1, y), t2 = p(rTop, a2, y);
      this.triangle(b1, b2, t2, n1, n2, n2, color, m);
      this.triangle(b1, t2, t1, n1, n2, n1, color, m);
      // кришки
      this.triangle([0, y, 0], t1, t2, [0,1,0], [0,1,0], [0,1,0], color, m);
      this.triangle([0, -y, 0], b2, b1, [0,-1,0], [0,-1,0], [0,-1,0], color, m);
    }
  }
  sphere(r, color, o = {}, latSeg = 16, lonSeg = 22) {
    const m = this.matrix(o);
    const point = (lat, lon) => {
      const phi = (lat / latSeg) * Math.PI, theta = (lon / lonSeg) * Math.PI * 2;
      return [r * Math.sin(phi) * Math.cos(theta), r * Math.cos(phi),
              r * Math.sin(phi) * Math.sin(theta)];
    };
    for (let lat = 0; lat < latSeg; lat++) {
      for (let lon = 0; lon < lonSeg; lon++) {
        const a = point(lat, lon), b = point(lat, lon + 1);
        const c = point(lat + 1, lon + 1), d = point(lat + 1, lon);
        const n = (p) => { const l = Math.hypot(...p) || 1; return p.map((v) => v / l); };
        this.triangle(a, d, c, n(a), n(d), n(c), color, m);
        this.triangle(a, c, b, n(a), n(c), n(b), color, m);
      }
    }
  }
  torus(radius, tube, color, o = {}, seg = 28, tubeSeg = 10) {
    const m = this.matrix(o);
    const point = (i, j) => {
      const a = (i / seg) * Math.PI * 2, b = (j / tubeSeg) * Math.PI * 2;
      const ring = radius + tube * Math.cos(b);
      return { p: [ring * Math.cos(a), ring * Math.sin(a), tube * Math.sin(b)],
               n: [Math.cos(b) * Math.cos(a), Math.cos(b) * Math.sin(a), Math.sin(b)] };
    };
    for (let i = 0; i < seg; i++) {
      for (let j = 0; j < tubeSeg; j++) {
        const a = point(i, j), b = point(i + 1, j), c = point(i + 1, j + 1), d = point(i, j + 1);
        this.triangle(a.p, b.p, c.p, a.n, b.n, c.n, color, m);
        this.triangle(a.p, c.p, d.p, a.n, c.n, d.n, color, m);
      }
    }
  }
}

/* Побудова фігури аватара з конфігурації гардероба */
function buildAvatar(cfg, time) {
  const g = new Geometry();
  const skin = hexRgb(cfg.skin_tone);
  const hair = hexRgb(cfg.hair_color);
  const top = hexRgb(cfg.top_color);
  const topDark = shade(cfg.top_color, 0.78);
  const bottom = hexRgb(cfg.bottom_color);
  const bottomDark = shade(cfg.bottom_color, 0.8);
  const shoe = hexRgb(cfg.shoe_color);
  const accent = hexRgb(cfg.accessory_color);
  const swing = Math.sin(time * 1.6) * 0.05; // легке «дихання»/гойдання рук

  // Кімната/сцена: подіум і декорації
  const scenes = {
    studio: { podium: [0.86, 0.90, 0.98], accent: [0.72, 0.78, 0.90] },
    sunset: { podium: [0.98, 0.72, 0.45], accent: [0.85, 0.45, 0.35] },
    neon: { podium: [0.2, 0.15, 0.4], accent: [0.9, 0.25, 0.85] },
  };
  if (!scenes[cfg.scene] && cfg.scene) {
    let h = 0; for (const ch of cfg.scene) h = (h * 31 + ch.charCodeAt(0)) % 360;
    const hsl = (l) => { const s2 = .55, l2 = l / 100, c2 = (1 - Math.abs(2 * l2 - 1)) * s2,
      x = c2 * (1 - Math.abs((h / 60) % 2 - 1)), m = l2 - c2 / 2;
      const rgb = h < 60 ? [c2, x, 0] : h < 120 ? [x, c2, 0] : h < 180 ? [0, c2, x]
        : h < 240 ? [0, x, c2] : h < 300 ? [x, 0, c2] : [c2, 0, x];
      return rgb.map((v) => v + m); };
    scenes[cfg.scene] = { podium: hsl(62), accent: hsl(45) };
  }
  const scene = scenes[cfg.scene] || scenes.studio;
  g.cylinder(1.05, 1.12, 0.07, scene.podium, { y: -0.035 });
  g.cylinder(0.62, 0.62, 0.012, scene.accent, { y: 0.006, sx: 1, sz: 0.72 });
  if (cfg.scene === "sunset") {
    g.sphere(0.42, [1, 0.62, 0.25], { x: -1.15, y: 2.6, z: -1.2 });
  } else if (cfg.scene === "neon") {
    g.torus(1.05, 0.035, [0.25, 0.85, 1], { y: 1.9, z: -0.85 });
    g.torus(1.05, 0.03, [0.95, 0.3, 0.9], { y: 0.12, rx: Math.PI / 2 });
  }

  // Взуття
  for (const side of [-1, 1]) {
    const x = side * 0.22;
    if (cfg.shoes === "boots") {
      g.box(0.34, 0.44, 0.52, shoe, { x, y: 0.24, z: 0.05 });
      g.box(0.37, 0.09, 0.58, shade(cfg.shoe_color, 0.65), { x, y: 0.045, z: 0.06 });
    } else if (cfg.shoes === "sandals") {
      g.box(0.3, 0.12, 0.5, skin, { x, y: 0.1, z: 0.05 });
      g.box(0.34, 0.06, 0.56, shoe, { x, y: 0.03, z: 0.05 });
      g.box(0.32, 0.05, 0.1, shoe, { x, y: 0.18, z: 0.12 });
      g.box(0.32, 0.05, 0.1, shoe, { x, y: 0.18, z: -0.08 });
    } else if (cfg.shoes === "shoes") {
      g.box(0.32, 0.16, 0.56, shoe, { x, y: 0.13, z: 0.06 });
      g.box(0.3, 0.12, 0.14, shoe, { x, y: 0.06, z: -0.18 });
      g.box(0.34, 0.05, 0.58, shade(cfg.shoe_color, 0.6), { x, y: 0.025, z: 0.06 });
    } else if (cfg.shoes === "platform") {
      g.box(0.36, 0.18, 0.6, shoe, { x, y: 0.3, z: 0.06 });
      g.box(0.39, 0.22, 0.64, shade(cfg.shoe_color, 0.7), { x, y: 0.11, z: 0.06 });
      g.box(0.32, 0.05, 0.22, [0.97, 0.97, 0.97], { x, y: 0.41, z: 0.08 });
    } else { // sneakers
      g.box(0.34, 0.2, 0.58, shoe, { x, y: 0.15, z: 0.06 });
      g.box(0.37, 0.09, 0.62, [0.97, 0.97, 0.97], { x, y: 0.045, z: 0.06 });
      g.box(0.3, 0.05, 0.2, shade(cfg.shoe_color, 0.75), { x, y: 0.26, z: 0.08 });
    }
  }

  // Ноги / низ
  for (const side of [-1, 1]) {
    const x = side * 0.22;
    if (cfg.bottoms === "shorts") {
      g.cylinder(0.2, 0.21, 0.55, bottom, { x, y: 1.08 });
      g.cylinder(0.145, 0.125, 0.78, skin, { x, y: 0.55 });
    } else if (cfg.bottoms === "skirt") {
      g.cylinder(0.145, 0.125, 1.05, skin, { x, y: 0.68 });
    } else {
      g.cylinder(0.19, 0.155, 1.18, bottom, { x, y: 0.79 });
      if (cfg.bottoms === "jeans") {
        g.cylinder(0.165, 0.165, 0.09, bottomDark, { x, y: 0.26 }); // манжета
      }
    }
  }
  if (cfg.bottoms === "skirt") {
    g.cylinder(0.44, 0.7, 0.68, bottom, { y: 1.14, sz: 0.82 });
    g.cylinder(0.46, 0.46, 0.1, bottomDark, { y: 1.46, sz: 0.82 }); // пояс
  } else {
    g.cylinder(0.47, 0.45, 0.34, bottom, { y: 1.36, sz: 0.78 }); // стегна/пояс
    g.box(0.5, 0.07, 0.06, bottomDark, { y: 1.5, z: 0.34 });      // ремінь спереду
  }

  if (cfg.bottoms === "cargo") {
    for (const side of [-1, 1]) {
      g.box(0.1, 0.34, 0.3, bottomDark, { x: side * 0.42, y: 0.92 });
      g.box(0.11, 0.08, 0.32, bottom, { x: side * 0.42, y: 1.1 });
    }
  }

  // Торс (верхній одяг)
  g.cylinder(0.5, 0.43, 0.98, top, { y: 1.94, sz: 0.74 });
  g.sphere(0.5, top, { y: 2.4, sy: 0.55, sz: 0.74 }); // плечі
  if (cfg.top === "jacket" || cfg.top?.startsWith("sofia_")) {
    g.box(0.22, 0.9, 0.06, [0.96, 0.96, 0.96], { y: 1.94, z: 0.35 }); // футболка під курткою
    g.box(0.05, 0.9, 0.03, topDark, { x: -0.13, y: 1.94, z: 0.38 });
    g.box(0.05, 0.9, 0.03, topDark, { x: 0.13, y: 1.94, z: 0.38 });
    g.box(0.2, 0.14, 0.04, topDark, { x: -0.3, y: 1.62, z: 0.33 });   // кишені
    g.box(0.2, 0.14, 0.04, topDark, { x: 0.3, y: 1.62, z: 0.33 });
  } else if (cfg.top === "blazer") {
    g.box(0.2, 0.88, 0.06, [0.96, 0.96, 0.96], { y: 1.94, z: 0.35 });
    g.box(0.16, 0.5, 0.04, topDark, { x: -0.2, y: 2.18, z: 0.37, rz: 0.35 });
    g.box(0.16, 0.5, 0.04, topDark, { x: 0.2, y: 2.18, z: 0.37, rz: -0.35 });
    g.sphere(0.04, [0.85, 0.7, 0.3], { y: 1.78, z: 0.39 });
    g.box(0.16, 0.05, 0.03, [0.96, 0.96, 0.96], { x: -0.3, y: 2.2, z: 0.36 });
  } else if (cfg.top === "hoodie" || cfg.top === "orysa_pulse") {
    g.box(0.44, 0.26, 0.07, topDark, { y: 1.66, z: 0.34 });           // кишеня-кенгуру
    g.sphere(0.34, topDark, { y: 2.52, z: -0.3, sy: 0.8, sz: 0.7 });  // капюшон ззаду
    g.cylinder(0.025, 0.025, 0.3, [0.95, 0.95, 0.95], { x: -0.1, y: 2.24, z: 0.38, rz: 0.12 });
    g.cylinder(0.025, 0.025, 0.3, [0.95, 0.95, 0.95], { x: 0.1, y: 2.24, z: 0.38, rz: -0.12 });
  } else if (cfg.top === "shirt" || cfg.top === "orysa_grid") {
    for (let i = 0; i < 4; i++) {
      g.sphere(0.035, [0.98, 0.98, 0.98], { y: 2.26 - i * 0.24, z: 0.38 });
    }
    g.box(0.34, 0.1, 0.05, topDark, { y: 2.46, z: 0.3, rx: 0.5 });    // комірець
    g.box(0.18, 0.16, 0.04, topDark, { x: -0.26, y: 2.12, z: 0.34 }); // нагрудні кишені
    g.box(0.18, 0.16, 0.04, topDark, { x: 0.26, y: 2.12, z: 0.34 });
  } else if (cfg.top === "sweater") {
    g.cylinder(0.24, 0.26, 0.18, topDark, { y: 2.5 });                 // висока горловина
    g.cylinder(0.45, 0.45, 0.12, topDark, { y: 1.5, sz: 0.76 });      // резинка низу
  } else { // tshirt
    g.torus(0.2, 0.045, topDark, { y: 2.46, rx: Math.PI / 2 });       // виріз горловини
  }

  // Руки й поза/анімація
  const pose = cfg.pose || "idle";
  const armAngles = (side) => {
    if (pose === "wave" && side === 1) {
      return [2.75 + Math.sin(time * 6) * 0.28, 0.35];
    }
    if (pose === "dance" || pose.startsWith("dance_")) {
      return [1.0 + Math.sin(time * 4.2 + (side > 0 ? 0 : Math.PI)) * 0.6,
              Math.sin(time * 4.2) * 0.5];
    }
    if (pose === "hero") return [0.85, -1.85];
    if (pose === "jump") return [2.9 + Math.sin(time * 5) * 0.15, 0.2];
    if (pose === "bow") return [0.5, -0.4];
    return [0.16 + swing, 0.08];
  };
  for (const side of [-1, 1]) {
    const [angle, bend] = armAngles(side);
    const shoulder = [side * 0.55, 2.34];
    const dir = (a) => [side * Math.sin(a), -Math.cos(a)];
    const upperDir = dir(angle);
    const elbow = [shoulder[0] + upperDir[0] * 0.52,
                   shoulder[1] + upperDir[1] * 0.52];
    const foreAngle = angle + bend;
    const foreDir = dir(foreAngle);
    const hand = [elbow[0] + foreDir[0] * 0.55, elbow[1] + foreDir[1] * 0.55];
    const sleeveColor = top;
    const forearmColor = ["tshirt", "orysa_loop"].includes(cfg.top) ? skin : top;
    g.cylinder(0.155, 0.14, 0.52, sleeveColor, {
      x: (shoulder[0] + elbow[0]) / 2, y: (shoulder[1] + elbow[1]) / 2,
      rz: Math.PI + side * angle });
    g.cylinder(0.125, 0.11, 0.55, forearmColor, {
      x: (elbow[0] + hand[0]) / 2, y: (elbow[1] + hand[1]) / 2,
      rz: Math.PI + side * foreAngle });
    g.sphere(0.13, skin, { x: hand[0], y: hand[1], sy: 1.15 }); // долоня
    if (cfg.accessory === "watch" && side === -1) {
      const wrist = [elbow[0] + foreDir[0] * 0.42, elbow[1] + foreDir[1] * 0.42];
      g.torus(0.13, 0.035, accent,
              { x: wrist[0], y: wrist[1], rx: Math.PI / 2, rz: side * foreAngle });
      g.box(0.13, 0.13, 0.05, [0.1, 0.1, 0.12],
            { x: wrist[0], y: wrist[1] + 0.1, z: 0.08 });
    }
  }

  // Шия й голова
  g.cylinder(0.16, 0.18, 0.3, shade(cfg.skin_tone, 0.92), { y: 2.56 });
  g.sphere(0.43, skin, { y: 3.02, sy: 1.08 });
  for (const side of [-1, 1]) {
    g.sphere(0.09, skin, { x: side * 0.43, y: 3.02, sz: 0.6 });        // вуха
    g.sphere(0.055, [0.12, 0.1, 0.1], { x: side * 0.16, y: 3.08, z: 0.4 }); // очі
    g.box(0.13, 0.03, 0.03, hair, { x: side * 0.16, y: 3.22, z: 0.41, rz: -side * 0.12 }); // брови
    g.sphere(0.07, [0.96, 0.62, 0.58], { x: side * 0.27, y: 2.92, z: 0.36, sz: 0.35 }); // рум'янець
  }
  g.sphere(0.06, shade(cfg.skin_tone, 0.9), { y: 2.98, z: 0.44 });     // ніс
  g.box(0.14, 0.035, 0.03, [0.72, 0.36, 0.34], { y: 2.82, z: 0.41 });  // рот

  // Волосся
  if (cfg.hair_style === "short") {
    g.sphere(0.455, hair, { y: 3.2, z: -0.1, sy: 0.92 });
  } else if (cfg.hair_style === "long") {
    g.sphere(0.455, hair, { y: 3.2, z: -0.1, sy: 0.92 });
    g.box(0.8, 1.35, 0.24, hair, { y: 2.5, z: -0.36 });
    g.box(0.18, 0.95, 0.2, hair, { x: -0.44, y: 2.72, z: 0.05 });
    g.box(0.18, 0.95, 0.2, hair, { x: 0.44, y: 2.72, z: 0.05 });
  } else if (cfg.hair_style === "bun") {
    g.sphere(0.455, hair, { y: 3.2, z: -0.1, sy: 0.92 });
    g.sphere(0.21, hair, { y: 3.52, z: -0.2 });
  } else if (cfg.hair_style === "buzz") {
    g.sphere(0.44, hair, { y: 3.16, z: -0.08, sy: 0.95 });
  } else if (cfg.hair_style === "ponytail") {
    g.sphere(0.455, hair, { y: 3.2, z: -0.1, sy: 0.92 });
    g.cylinder(0.11, 0.07, 0.95, hair, { y: 2.95, z: -0.48, rx: 0.18 });
    g.sphere(0.09, accent, { y: 3.42, z: -0.4 });
  } else if (cfg.hair_style === "mohawk") {
    for (let i = 0; i < 6; i++) {
      const z = 0.3 - i * 0.13;
      const h = 0.42 - Math.abs(i - 2.5) * 0.05;
      g.box(0.11, h, 0.14, hair, { y: 3.38 + h / 4, z, rx: (i - 2.5) * 0.16 });
    }
  }

  // Аксесуари
  if (cfg.accessory === "glasses" || cfg.accessory === "sunglasses") {
    const dark = cfg.accessory === "sunglasses";
    for (const side of [-1, 1]) {
      if (dark) {
        g.box(0.26, 0.19, 0.05, [0.08, 0.08, 0.1], { x: side * 0.17, y: 3.08, z: 0.43 });
      } else {
        g.torus(0.115, 0.02, accent, { x: side * 0.17, y: 3.08, z: 0.43 });
      }
      g.box(0.04, 0.04, 0.42, dark ? [0.08, 0.08, 0.1] : accent,
            { x: side * 0.42, y: 3.14, z: 0.2 }); // дужки
    }
    g.box(0.12, 0.035, 0.04, dark ? [0.08, 0.08, 0.1] : accent, { y: 3.12, z: 0.44 });
  } else if (cfg.accessory === "cap") {
    g.sphere(0.48, accent, { y: 3.24, z: -0.04, sy: 0.82 });
    g.cylinder(0.3, 0.34, 0.05, shade(cfg.accessory_color, 0.85),
               { y: 3.2, z: 0.52, sx: 1.15, sz: 1.25 }); // козирок
    g.sphere(0.06, shade(cfg.accessory_color, 0.8), { y: 3.62, z: -0.04 });
  } else if (cfg.accessory === "backpack") {
    g.box(0.72, 0.95, 0.34, accent, { y: 2.0, z: -0.52 });
    g.box(0.56, 0.4, 0.1, shade(cfg.accessory_color, 0.75), { y: 1.78, z: -0.72 });
    g.box(0.6, 0.12, 0.36, shade(cfg.accessory_color, 0.85), { y: 2.5, z: -0.52 });
    for (const side of [-1, 1]) {
      g.box(0.11, 0.72, 0.05, shade(cfg.accessory_color, 0.8),
            { x: side * 0.3, y: 2.12, z: 0.36, rz: side * 0.08 }); // лямки
    }
  } else if (cfg.accessory === "headphones") {
    g.torus(0.48, 0.05, accent, { y: 3.04 });
    for (const side of [-1, 1]) {
      g.cylinder(0.17, 0.17, 0.13, accent, { x: side * 0.46, y: 3.02, rz: Math.PI / 2 });
      g.cylinder(0.12, 0.12, 0.15, shade(cfg.accessory_color, 0.65),
                 { x: side * 0.46, y: 3.02, rz: Math.PI / 2 });
    }
  }
  return g;
}

/* Експорт аватара у glTF 2.0: та сама геометрія, що й на екрані,
   з кольорами вершин. Це міст до реалістичних glTF-моделей у майбутньому:
   формат, конвеєр і місця інтеграції вже готові. */
function avatarToGltf(cfg) {
  const geo = buildAvatar(cfg, 0);
  const positions = new Float32Array(geo.pos);
  const normals = new Float32Array(geo.norm);
  const colors = new Float32Array(geo.col);
  const byteLength = positions.byteLength + normals.byteLength + colors.byteLength;
  const buffer = new ArrayBuffer(byteLength);
  const view = new Uint8Array(buffer);
  view.set(new Uint8Array(positions.buffer), 0);
  view.set(new Uint8Array(normals.buffer), positions.byteLength);
  view.set(new Uint8Array(colors.buffer),
           positions.byteLength + normals.byteLength);
  let binary = "";
  const chunk = 0x8000;
  for (let i = 0; i < view.length; i += chunk) {
    binary += String.fromCharCode(...view.subarray(i, i + chunk));
  }
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < positions.length; i++) {
    const axis = i % 3;
    if (positions[i] < min[axis]) min[axis] = positions[i];
    if (positions[i] > max[axis]) max[axis] = positions[i];
  }
  const count = positions.length / 3;
  return {
    asset: { version: "2.0", generator: "Orysa avatar exporter" },
    scene: 0,
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0, name: "Orysa avatar" }],
    meshes: [{ name: "avatar", primitives: [{
      attributes: { POSITION: 0, NORMAL: 1, COLOR_0: 2 },
      material: 0, mode: 4,
    }] }],
    materials: [{ name: "avatar-material",
                  pbrMetallicRoughness: { baseColorFactor: [1, 1, 1, 1],
                                          metallicFactor: 0, roughnessFactor: 0.85 } }],
    accessors: [
      { bufferView: 0, componentType: 5126, count, type: "VEC3", min, max },
      { bufferView: 1, componentType: 5126, count, type: "VEC3" },
      { bufferView: 2, componentType: 5126, count, type: "VEC3" },
    ],
    bufferViews: [
      { buffer: 0, byteOffset: 0, byteLength: positions.byteLength },
      { buffer: 0, byteOffset: positions.byteLength,
        byteLength: normals.byteLength },
      { buffer: 0, byteOffset: positions.byteLength + normals.byteLength,
        byteLength: colors.byteLength },
    ],
    buffers: [{ byteLength,
                uri: "data:application/octet-stream;base64," + btoa(binary) }],
    extras: { orysaAvatarConfig: cfg },
  };
}

function makeAvatarPoster(canvas, config) {
  const parent = canvas.parentElement;
  if (!parent) return null;
  const stage = document.createElement("span");
  stage.className = "avatar-stage";
  parent.insertBefore(stage, canvas);
  stage.appendChild(canvas);
  const poster = document.createElement("span");
  poster.className = "avatar-poster";
  poster.setAttribute("aria-hidden", "true");
  // Лише hex-кольори в innerHTML: брудний конфіг не стане розміткою.
  const safeColor = (value, fallback) =>
    /^#[0-9a-fA-F]{6}$/.test(value || "") ? value : fallback;
  void safeColor; void config;
  poster.innerHTML =
    '<svg viewBox="0 0 120 120" role="img">' +
    '<defs><linearGradient id="poster-dawn" x1="0" y1="0" x2="1" y2="1">' +
    '<stop offset="0" stop-color="#8B6FF0"/><stop offset=".55" stop-color="#E86AA8"/>' +
    '<stop offset="1" stop-color="#FF9E7A"/></linearGradient></defs>' +
    '<circle cx="60" cy="60" r="42" fill="none" stroke="url(#poster-dawn)" stroke-width="7"/>' +
    '<circle cx="93" cy="31" r="9" fill="#FF9E7A"/></svg>' +
    '<span class="poster-title">Orysa 3D</span>' +
    '<span class="poster-note">' + T.posterNote + '</span>';
  stage.insertBefore(poster, canvas);
  return poster;
}

/* Постер реальної людини всюди (аудит №73 P0.1): міні-аватари й watch
   показують рендер того самого 3D-образу, що й профіль, а не мультяшного
   чоловічка. Рендер — один офскрін на унікальний образ, результат
   кешується в localStorage; фолбек — кільце світанку з ініціалами. */
const POSTER_FIELDS = ["body", "hair_style", "hair_color", "skin_tone",
  "top", "top_color", "bottoms", "bottom_color", "shoes", "shoe_color",
  "accessory", "accessory_color", "eye_color",
  "face_width", "face_length", "jaw_width", "cheek_full", "build"];
const posterSig = (cfg, framing) =>
  framing + ":portrait2:" + POSTER_FIELDS.map((f) => cfg[f] || "").join("|");
function paintPosterFallback(canvas) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const w = canvas.width, h = canvas.height;
  const grad = ctx.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, "#2A2138"); grad.addColorStop(0.6, "#4A2E4D");
  grad.addColorStop(1, "#8A4A3A");
  ctx.fillStyle = grad; ctx.fillRect(0, 0, w, h);
  // У картці нижню частину займають імʼя та опис.
  const card = canvas.closest(".person-photo, .hero-person-photo");
  const compactCard = canvas.matches('.search-faces canvas[data-studio-preview="0"]:not([data-picture])');
  const cx = w / 2, cy = h * (card && !compactCard ? 0.28 : 0.5);
  const r = compactCard ? Math.min(w * 0.21, 31 * w / Math.max(canvas.clientWidth, 1))
    : Math.min(w, h) * (card ? 0.23 : 0.33);
  const ring = ctx.createLinearGradient(cx - r, cy - r, cx + r, cy + r);
  ring.addColorStop(0, "#8B6FF0"); ring.addColorStop(0.55, "#E86AA8");
  ring.addColorStop(1, "#FF9E7A");
  ctx.strokeStyle = ring; ctx.lineWidth = Math.max(3, r * 0.14);
  ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
  ctx.fillStyle = "#FF9E7A";
  ctx.beginPath();
  ctx.arc(cx + r * 0.78, cy - r * 0.78, r * 0.16, 0, Math.PI * 2);
  ctx.fill();
  const initials = (canvas.dataset.initials || "").trim();
  if (initials) {
    ctx.fillStyle = "#F7F3EE";
    ctx.font = `600 ${Math.round(r * 0.82)}px -apple-system, "Segoe UI", sans-serif`;
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(initials.toUpperCase(), cx, cy + r * 0.04, r * 1.55);
  }
}
function paintPosterImage(canvas, img) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const w = canvas.width, h = canvas.height;
  const scale = Math.max(w / img.width, h / img.height);
  const dw = img.width * scale, dh = img.height * scale;
  ctx.drawImage(img, (w - dw) / 2, (h - dh) / 2, dw, dh);
  canvas.classList.add("poster-ready");
}
const assetV = (() => {
  const tag = document.querySelector('script[src*="/static/app.js?v="]');
  return tag ? tag.src.split("?v=")[1] : "";

})();
const versioned = (path) => assetV ? `${path}?v=${assetV}` : path;
// Спільний запит для постерів і профілю, щоб обидва показували те саме обличчя.
let heroChunk = null;
// A retry or a new page must reuse a still-loading chunk. face-morphs.js
// declares globals and cannot be evaluated twice in the same document.
const pendingAvatarScripts = window.orysaPendingAvatarScripts instanceof Map
  ? window.orysaPendingAvatarScripts : (window.orysaPendingAvatarScripts = new Map());
function loadScript(src) {
  if (!pendingAvatarScripts.has(src)) {
    const pending = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src;
      s.onload = resolve;
      s.onerror = () => {
        s.remove();
        reject(new Error("3D script unavailable"));
      };
      document.head.appendChild(s);
    }).finally(() => pendingAvatarScripts.delete(src));
    pendingAvatarScripts.set(src, pending);
  }
  return pendingAvatarScripts.get(src);
}
const loadAvatarChunks = () => {
  if (!heroChunk) {
    // Морфи обличчя потрібні лише разом із 3D-людиною: обидва чанки
    // ліниво й паралельно, звичайні сторінки їх не тягнуть.
    heroChunk = Promise.all([
      window.OrysaAvatar3D
        ? Promise.resolve() : loadScript(versioned("/static/avatar3d.js")),
      window.OrysaApplyFaceShape
        ? Promise.resolve() : loadScript(versioned("/static/face-morphs.js")),
    ]).catch((err) => {
      heroChunk = null;
      throw err;
    });
  }
  return heroChunk;
};
async function renderPosterDataUrl(cfg, framing) {
  await loadAvatarChunks();
  const off = document.createElement("canvas");
  off.width = 720; off.height = 840;
  const viewer = await window.OrysaAvatar3D.mountAvatar3D(off, {
    ...cfg, pose: "idle", scene: "studio", poster: true,
    framing: framing === "face" ? "face" : undefined,
  });
  try {
    await new Promise((r) => requestAnimationFrame(
      () => requestAnimationFrame(r)));
    window.OrysaApplyFaceShape(viewer, cfg);
    if (framing === "cover") {
      // Render the upper body directly instead of enlarging the full-body bitmap.
      viewer.renderer.setPixelRatio(1);
      viewer.renderer.setSize(720, 840, false);
      viewer.camera.setViewOffset(1200, 1400, 240, 0, 720, 840);
    }
    viewer.renderer.shadowMap.needsUpdate = true;
    viewer.renderer.render(viewer.scene, viewer.camera);
    const out = document.createElement("canvas");
    if (framing === "face") { out.width = 240; out.height = 240; }
    else { out.width = 720; out.height = 840; }
    const ctx = out.getContext("2d");
    const grad = ctx.createLinearGradient(0, 0, out.width, out.height);
    grad.addColorStop(0, "#241C33"); grad.addColorStop(0.55, "#3D2745");
    grad.addColorStop(1, "#6E3B34");
    ctx.fillStyle = grad; ctx.fillRect(0, 0, out.width, out.height);
    // Світанкове світло за людиною — та сама сцена, що в профілі.
    const glow = ctx.createRadialGradient(
      out.width * 0.72, out.height * 0.3, 8,
      out.width * 0.72, out.height * 0.3, out.width * 0.75);
    glow.addColorStop(0, "rgba(255,158,122,.5)");
    glow.addColorStop(1, "rgba(255,158,122,0)");
    ctx.fillStyle = glow; ctx.fillRect(0, 0, out.width, out.height);
    const scale = Math.max(out.width / off.width, out.height / off.height);
    const dw = off.width * scale, dh = off.height * scale;
    ctx.drawImage(off, (out.width - dw) / 2, (out.height - dh) / 2, dw, dh);
    return out.toDataURL("image/jpeg", 0.86);
  } finally {
    if (viewer.stop) viewer.stop();
  }
}
// Версія кешу постерів: піднімати, коли якість рендера аватара
// змінюється, інакше люди вічно бачать старий постер.
const POSTER_CACHE = "orysa-poster-v3:";
const posterCacheGet = (sig) => {
  try { return localStorage.getItem(POSTER_CACHE + sig); }
  catch (e) { return null; }
};
const posterCacheSet = (sig, url) => {
  try {
    localStorage.setItem(POSTER_CACHE + sig, url);
  } catch (e) {
    // Квота: чистимо старі постери й пробуємо ще раз один раз.
    try {
      Object.keys(localStorage)
        .filter((k) => k.startsWith("orysa-poster-"))
        .forEach((k) => localStorage.removeItem(k));
      localStorage.setItem(POSTER_CACHE + sig, url);
    } catch (e2) { /* кеш — лише оптимізація */ }
  }
};
const posterQueue = [];
let posterBusy = false;
async function drainPosterQueue() {
  if (posterBusy) return;
  posterBusy = true;
  while (posterQueue.length) {
    const job = posterQueue.shift();
    try {
      const url = await renderPosterDataUrl(job.cfg, job.framing);
      posterCacheSet(job.sig, url);
      const img = new Image();
      img.onload = () => job.canvases.forEach((c) => paintPosterImage(c, img));
      img.src = url;
    } catch (e) { /* лишається кільце-і-ініціали */ }
  }
  posterBusy = false;
}
// Share the same cast between profile cards, the studio and the wardrobe.
const studioRoster = [15,17,16,25];
const studioNames = document.documentElement.lang === 'uk'
  ? {15:'Марта',16:'Соломія',17:'Денис',25:'Максим'}
  : {15:'Marta',16:'Solomiia',17:'Denys',25:'Maksym'};
const retiredStudioModels = {
  1:15,2:17,3:17,4:17,5:15,6:17,7:15,8:15,9:16,10:17,11:15,12:15,13:16,14:17,
  18:25,19:17,20:17,21:17,22:16,23:15,24:16,26:15,27:17
};
const studioModelId = id => retiredStudioModels[id] ?? id;
// SS27 numbers identify purchasable outfits, not the people showing them.
const studioRunwayCast = Object.freeze({2:15,3:17,4:16,6:17});

// A person's card uses their published studio portrait or their initials.
// Never render the wardrobe mannequin or its cached image as their identity.
function paintIdentity(canvas) {
  paintPosterFallback(canvas);
  canvas.classList.add("poster-ready");
  const portrait = canvas.dataset.picture;
  if (portrait) {
    const image = new Image();
    image.onload = () => {
      if (canvas.isConnected && canvas.dataset.picture === portrait) paintPosterImage(canvas, image);
    };
    image.src = portrait;
    return;
  }
  const number = studioModelId(Number(canvas.dataset.studioPreview));
  if (!studioRoster.includes(number)) return;
  const image = new Image();
  image.onload = () => {
    const ctx = canvas.getContext("2d");
    if (!ctx || !canvas.isConnected) return;
    const w = canvas.width, h = canvas.height;
    const glow = ctx.createRadialGradient(w/2, h*.25, 0, w/2, h*.3, h*.76);
    glow.addColorStop(0, "#b99d9e");
    glow.addColorStop(1, "#35253b");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
    const width = w*.9;
    ctx.drawImage(image, (w-width)/2, h*.025, width, width*image.height/image.width);
  };
  image.src = versioned("/static/portrait-" + number + ".webp");
}
function initPosters(root = document) {
  root.querySelectorAll("canvas[data-studio-preview], canvas[data-avatar-mini][data-initials]").forEach(canvas => {
    if (canvas.dataset.posterInit) return;
    canvas.dataset.posterInit = "1";
    if (canvas.closest('.hero-person-photo[href="/profile/orysa_assistant"]') &&
        canvas.parentElement.querySelector(".badge-ai")) return;
    paintIdentity(canvas);
  });
  const groups = new Map();
  const collect = (selector, framing) => {
    root.querySelectorAll(selector).forEach((canvas) => {
      if (canvas.dataset.posterInit) return;
      canvas.dataset.posterInit = "1";
      let cfg;
      try { cfg = JSON.parse(canvas.dataset.avatarMini
        || canvas.dataset.avatarPoster); } catch (e) { return; }
      paintPosterFallback(canvas);
      const sig = posterSig(cfg, framing);
      if (!groups.has(sig)) groups.set(sig, { cfg, framing, sig, canvases: [] });
      groups.get(sig).canvases.push(canvas);
    });
  };
  // Великі картки (Discover/Live) — першими в черзі, міні — після.
  root.querySelectorAll(".hero-person-photo .person-sub, .discover-grid:not(.live-grid) .person-sub").forEach(label => {
    const parts = label.textContent.split(/\s+·\s+/);
    if (parts.length === 2) label.replaceChildren(parts[0], document.createElement("br"), parts[1]);
  });
  collect("canvas.hero-poster[data-avatar-poster], .hero-person-photo canvas[data-avatar-poster]", "cover");
  collect(".discover-grid .person-photo canvas[data-avatar-poster]", "cover");
  collect("canvas[data-avatar-poster]", "body");
  collect("canvas[data-avatar-mini]", "face");
  const saveData = navigator.connection && navigator.connection.saveData;
  if (saveData) document.documentElement.classList.add("save-data");
  const pendingMiniJobs = [];
  groups.forEach((job) => {
    const cached = posterCacheGet(job.sig);
    const look = job.canvases.every(canvas => canvas.closest(".look-preview"));
    if (!cached && !look && job.framing === "body") {
      // Кешоване обличчя того самого образу — миттєвий кадр людини,
      // поки рендериться повний постер (не величезна літера-ініціал).
      const face = posterCacheGet(posterSig(job.cfg, "face"));
      if (face) {
        const img = new Image();
        img.onload = () => job.canvases.forEach((c) => paintPosterImage(c, img));
        img.src = face;
      }
    }
    if (cached) {
      const img = new Image();
      img.onload = () => job.canvases.forEach((c) => paintPosterImage(c, img));
      img.src = cached;
    } else if (!saveData && !look && (job.framing === "body" || job.framing === "cover")
               && posterQueue.length < 24) {
      posterQueue.push(job);
    } else if (!saveData && (look || job.framing === "face")) {
      // Міні-постер рендеримо лише біля екрана: інакше перший візит
      // тягне 3D-чанк заради аватара внизу стрічки.
      pendingMiniJobs.push(job);
    }
  });
  if (pendingMiniJobs.length) {
    const enqueueMini = (job) => {
      if (posterQueue.length < 24) {
        posterQueue.push(job);
        if (!posterBusy) drainPosterQueue();
      }
    };
    if ("IntersectionObserver" in window) {
      // Один образ може одночасно бути в прихованій панелі та у стрічці.
      const jobs = new WeakMap();
      const io = new IntersectionObserver((entries) => {
        for (const entry of entries) {
          const job = jobs.get(entry.target);
          if (!entry.isIntersecting || !job) continue;
          for (const canvas of job.canvases) {
            jobs.delete(canvas);
            io.unobserve(canvas);
          }
          enqueueMini(job);
        }
      }, { rootMargin: "300px" });
      for (const job of pendingMiniJobs) {
        for (const canvas of job.canvases) {
          jobs.set(canvas, job);
          io.observe(canvas);
        }
      }
    } else {
      pendingMiniJobs.forEach(enqueueMini);
    }
  }
  if (posterQueue.length) {
    // Великі картки Discover/Live — головний контент екрана: їхній
    // постер людини не чекає idle (інакше перший кадр — ініціал).
    // Міні-аватари, як і раніше, рендеряться після idle.
    if (posterQueue.some((job) => job.framing === "body") || posterQueue[0].framing === "cover") {
      queueMicrotask(() => drainPosterQueue());
    } else if ("requestIdleCallback" in window) {
      requestIdleCallback(() => drainPosterQueue(), { timeout: 2500 });
    } else {
      setTimeout(drainPosterQueue, 600);
    }
  }
}
function attachLookViewer(poster, name, uk) {
  const trigger = document.createElement("button");
  trigger.type = "button";
  trigger.className = "look-expand";
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.setAttribute("aria-label", (uk ? "Переглянути в 3D · " : "View in 3D · ") + name);
  poster.before(trigger);
  trigger.append(poster);
  trigger.addEventListener("click", () => openLook(trigger, name, uk, poster));
}

function addFittingPhoto(dialog, viewer, hint, uk) {
  const note = hint.textContent;
  const footer = document.createElement("footer");
  footer.className = "jacket-actions";
  const save = document.createElement("button");
  save.type = "button";
  save.className = "btn btn-secondary";
  save.textContent = uk ? "Фото ↓" : "Photo ↓";
  save.setAttribute("aria-label", uk ? "Завантажити фото образу PNG" : "Download look photo as PNG");
  footer.append(hint, save);
  dialog.append(footer);
  save.onclick = async () => {
    if (save.disabled) return;
    save.disabled = true;
    const out = document.createElement("canvas");
    try {
      const aspect = viewer.camera.aspect;
      out.width = Math.min(1080, Math.round(1920 * aspect));
      out.height = Math.min(1920, Math.round(out.width / aspect));
      const ctx = out.getContext("2d");
      const x = out.width * .45, y = out.height * .45;
      const glow = ctx.createRadialGradient(x, y, 0, x, y, Math.hypot(x, y) * 1.22);
      glow.addColorStop(0, "#805db2");
      glow.addColorStop(.65, "#312348");
      glow.addColorStop(1, "#1a1327");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, out.width, out.height);
      renderLookFrame(viewer, ctx);
      const image = await new Promise(resolve => out.toBlob(resolve, "image/png"));
      if (!dialog.open) return;
      if (!image) throw new Error("Empty image");
      const link = document.createElement("a");
      const url = URL.createObjectURL(image);
      link.href = url;
      link.download = "orysa-look.png";
      try { link.click(); hint.textContent = note; }
      finally { setTimeout(() => URL.revokeObjectURL(url), 30000); }
    } catch {
      if (dialog.open) hint.textContent = uk ? "Не вдалося зберегти фото" : "Could not save photo";
    } finally {
      out.width = out.height = 0;
      save.disabled = false;
    }
  };
  return save;
}

async function openLook(trigger, name, uk, poster, jacketSource, draft) {
  const dialog = document.createElement("dialog");
  dialog.className = "look-inspector";
  if (jacketSource) dialog.classList.add("jacket-preview");
  dialog.setAttribute("aria-label", name);
  const title = document.createElement("strong");
  title.textContent = name;
  title.dir = "auto";
  const close = document.createElement("button");
  close.type = "button";
  close.textContent = "×";
  close.setAttribute("aria-label", T.close);
  const stage = document.createElement("div");
  const canvas = document.createElement("canvas");
  canvas.tabIndex = 0;
  const hint = document.createElement("p");
  hint.setAttribute("role", "status");
  hint.textContent = uk ? "Завантажуємо образ…" : "Loading look…";
  stage.append(canvas);
  dialog.append(title, close, stage, hint);
  document.body.append(dialog);
  let viewer, profileRequest;
  const dismiss = () => dialog.close();
  close.addEventListener("click", dismiss);
  window.addEventListener("pagehide", dismiss);
  dialog.addEventListener("close", () => {
    window.removeEventListener("pagehide", dismiss);
    profileRequest?.abort();
    viewer?.stop();
    dialog.remove();
    trigger?.focus({preventScroll: true});
  }, {once: true});
  dialog.showModal();
  try {
    let config;
    if (draft) {
      config = draft;
    } else if (jacketSource) {
      const profile = document.querySelector('.bottom-nav a[href^="/profile/"]');
      if (!profile) throw new Error("Sign in required");
      profileRequest = new AbortController();
      const deadline = setTimeout(() => profileRequest.abort(), 15000);
      try {
        const response = await fetch("/api/avatar/" + profile.pathname.split("/").pop(), {
          cache:"no-store", signal:profileRequest.signal
        });
        if (!response.ok) throw new Error("Avatar unavailable");
        const {avatar} = await response.json();
        if (!avatar) throw new Error("Missing avatar");
        config = avatar;
      } finally {
        clearTimeout(deadline);
        profileRequest = null;
      }
      if (!dialog.open) return;
    } else config = JSON.parse(poster.dataset.avatarPoster);
    const originalTop = config.top || "tshirt";
    if (jacketSource) config = {...config, top:"jacket"};
    await loadAvatarChunks();
    if (!dialog.open) return;
    const model = await window.OrysaAvatar3D.mountAvatar3D(canvas, {...config, pose: "idle", scene: "studio"}, jacketSource);
    if (!dialog.open) { model.stop(); return; }
    viewer = model;
    viewer.camera.zoom = 0.9;
    viewer.camera.updateProjectionMatrix();
    window.OrysaApplyFaceShape(viewer, config);
    mountWardrobeCamera(canvas, viewer);
    hint.textContent = uk ? "Поверніть образ свайпом або стрілками ← →" : "Swipe or use ← → to rotate";
    canvas.setAttribute("aria-label", hint.textContent);
    if (jacketSource) {
      const note = uk ? "Образ не змінено" : "Saved look unchanged";
      hint.textContent = note;
      const savePhoto = addFittingPhoto(dialog, model, hint, uk);
      const choices = document.createElement("section");
      choices.className = "jacket-compare";
      choices.setAttribute("role", "group");
      choices.setAttribute("aria-label", uk ? "Порівняти образи" : "Compare looks");
      for (const fit of [false, true]) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = fit ? "TripoSR" : (uk ? "Мій образ" : "My look");
        button.setAttribute("aria-pressed", String(fit));
        button.onclick = async () => {
          if (savePhoto.disabled || choices.hasAttribute("aria-busy") || button.getAttribute("aria-pressed") === "true") return;
          choices.setAttribute("aria-busy", "true");
          savePhoto.disabled = true;
          hint.textContent = uk ? "Змінюємо одяг…" : "Changing outfit…";
          try {
            await model.compareJacket(originalTop, fit);
            if (!dialog.open) return;
            window.OrysaApplyFaceShape(model, config);
            for (const option of choices.children)
              option.setAttribute("aria-pressed", String(option === button));
            hint.textContent = note;
          } catch {
            hint.textContent = uk ? "Не вдалося змінити одяг. Спробуйте ще раз." :
              "Could not switch outfits. Try again.";
          } finally {
            choices.removeAttribute("aria-busy");
            savePhoto.disabled = false;
          }
        };
        choices.append(button);
      }
      title.replaceWith(choices);
    }
  } catch (error) {
    if (!dialog.open) return;
    viewer?.stop();
    viewer = null;
    if (jacketSource) {
      const invalidFile = draft && error?.name === "StudioFormatError";
      const retry = document.createElement("button");
      retry.type = "button";
      retry.className = "btn btn-primary btn-block";
      retry.textContent = invalidFile ? T.studioReplace : T.itemRetry;
      retry.onclick = () => {
        dialog.close();
        if (invalidFile) trigger.click();
        else openLook(trigger, name, uk, null, jacketSource, draft);
      };
      dialog.classList.add("jacket-error");
      stage.replaceChildren(hint, retry);
      hint.textContent = invalidFile ? T.studioInvalid : (uk ?
        "Аватар не завантажився. Перевірте з’єднання." :
        "Avatar did not load. Check your connection.");
      return;
    }
    const copy = poster.cloneNode(false);
    copy.removeAttribute("class");
    copy.removeAttribute("data-avatar-poster");
    copy.getContext("2d").drawImage(poster, 0, 0);
    stage.replaceChildren(copy);
    hint.textContent = uk ? "3D недоступне. Речі можна переглянути в картці." :
      "3D unavailable. See the items on the look card.";
  }
}

// Ignore press, hover and entrance transforms when measuring history positions.
function offsetInView(link) {
  let top = -window.scrollY;
  for (let node = link; node; node = node.offsetParent) top += node.offsetTop;
  return top;
}

function initLookStudio() {
  if (!/^\/looks(?:\/\d+)?$/.test(window.location?.pathname)) return;
  const seen = new Set(), sections = new Map(), entries = [];
  const uk = document.documentElement.lang === "uk";
  // Only clothing colours from the wardrobe catalogue, never skin or hair.
  const colours = new Map([
    ["#ffffff", ["Білий", "White"]], ["#22252a", ["Чорний", "Black"]],
    ["#d64545", ["Червоний", "Red"]], ["#f08c2e", ["Помаранчевий", "Orange"]],
    ["#f2c94c", ["Жовтий", "Yellow"]], ["#3fae6a", ["Зелений", "Green"]],
    ["#3b6fd4", ["Синій", "Blue"]], ["#7b5cd6", ["Фіолетовий", "Purple"]],
    ["#d44a8a", ["Рожевий", "Pink"]], ["#8a8f98", ["Сірий", "Grey"]],
  ]);
  const searchText = value => value.normalize("NFC").toLowerCase().replace(/[’‘ʼ]/g, "'");
  let heading;
  for (const card of document.querySelectorAll(".look-card")) {
    const form = card.querySelector('form[action$="/apply"]');
    const canvas = card.querySelector("canvas[data-avatar-mini]");
    const name = card.querySelector("h3");
    if (!form || !canvas || !name) continue;
    // The daily pick also occurs in the community list. Keep its first slot.
    if (card.previousElementSibling?.matches("h2")) heading = card.previousElementSibling;
    if (heading && !sections.has(heading)) sections.set(heading, []);
    if (seen.has(form.action)) { card.remove(); continue; }
    seen.add(form.action);
    const link = document.createElement("a");
    link.href = form.action.slice(0, -"/apply".length);
    link.textContent = name.textContent;
    if (link.pathname !== location.pathname) name.replaceChildren(link);
    canvas.width = 288;
    canvas.height = 336;
    canvas.dataset.avatarPoster = canvas.dataset.avatarMini;
    canvas.dataset.initials = Array.from(name.textContent.trim())[0] || "";
    delete canvas.dataset.avatarMini;
    const more = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = T.lookDetails;
    more.append(summary, card.querySelector(".wardrobe-options"));
    for (const secondary of card.querySelectorAll("form")) {
      if (secondary !== form) more.append(secondary);
    }
    card.append(more);
    card.classList.add("look-preview");
    attachLookViewer(canvas, name.textContent, uk);
    const text = searchText([name, card.querySelector('a[href^="/profile/"]'),
      ...more.querySelectorAll(".chip")].map(el => el?.textContent).join(" "));
    let colour;
    const garments = new Set();
    try {
      const config = JSON.parse(canvas.dataset.avatarPoster);
      colour = config.top_color?.toLowerCase();
      for (const slot of ["top", "bottoms", "shoes", "accessory"]) {
        const item = config[slot];
        if (typeof item === "string" && item && item !== "none") garments.add(slot + ":" + item);
      }
    }
    catch { /* Keep the text search available for incomplete looks. */ }
    entries.push({ card, text, colour, garments, name: name.textContent, more, link });
    sections.get(heading)?.push(card);
  }
  for (const [heading, cards] of sections) if (!cards.length) heading.hidden = true;
  const save = document.querySelector('form[action="/looks/save"]')?.closest("section");
  if (!save || !entries.length) {
    const back = document.querySelector('main a[href="/looks"]');
    if (back && pageReferrer && history.length > 1) {
      const from = new URL(pageReferrer, location.origin);
      if (from.origin === location.origin && from.pathname === "/looks") {
        back.addEventListener("click", event => {
          if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
              event.altKey || event.shiftKey) return;
          event.preventDefault();
          history.back();
        });
      }
    }
    return;
  }
  const panel = document.createElement("details");
  const title = document.createElement("summary");
  title.textContent = save.querySelector("h2").textContent;
  save.querySelector("h2").remove();
  panel.append(title, ...save.childNodes);
  const intro = save.previousElementSibling;
  if (intro?.matches("h1 + p.muted")) title.after(intro);
  save.append(panel);
  save.classList.add("look-save-panel");
  const search = document.createElement("input");
  search.type = "search";
  search.className = "look-search";
  search.placeholder = T.lookSearch;
  search.setAttribute("aria-label", search.placeholder);
  const status = document.createElement("p");
  status.setAttribute("role", "status");
  status.className = "look-count";
  const palette = document.createElement("div");
  palette.className = "look-palette";
  palette.setAttribute("role", "group");
  palette.setAttribute("aria-label", uk ? "Колір верху" : "Top colour");
  const available = new Set(entries.map(entry => entry.colour));
  let selected = "";
  const addColour = (hex, name) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name;
    button.value = hex;
    if (hex) button.style.setProperty("--swatch", hex);
    button.addEventListener("click", () => {
      selected = selected === hex ? "" : hex;
      filter();
      const active = selected ? button : palette.firstElementChild;
      active.scrollIntoView({block: "nearest", inline: "nearest",
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
    });
    palette.append(button);
  };
  addColour("", uk ? "Усі кольори" : "All colours");
  for (const [hex, names] of colours) {
    if (available.has(hex)) addColour(hex, names[uk ? 0 : 1]);
  }
  palette.hidden = palette.childElementCount < 3;
  const clear = document.createElement("button");
  clear.type = "button";
  clear.className = "btn btn-secondary look-reset";
  clear.textContent = uk ? "Скинути" : "Reset";
  const results = document.createElement("div");
  results.className = "look-results";
  results.append(status, clear);
  const similarity = document.createElement("button");
  similarity.type = "button";
  similarity.className = "look-similarity";
  const label = document.createElement("span");
  const cross = document.createElement("span");
  cross.textContent = "×";
  cross.setAttribute("aria-hidden", "true");
  similarity.append(label, cross);
  save.after(search, palette, similarity, results);
  let similarTo = null;
  similarity.addEventListener("click", () => {
    similarTo = null;
    filter();
    if (results.hidden) search.focus();
    else clear.focus({preventScroll: true});
  });
  const matches = (source, candidate) => {
    if (source === candidate) return false;
    let shared = 0;
    for (const garment of source.garments)
      if (candidate.garments.has(garment) && ++shared >= 2) return true;
    return false;
  };
  for (const entry of entries) {
    if (!entries.some(candidate => matches(entry, candidate))) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-secondary look-similar";
    button.textContent = uk ? "Знайти схожі образи" : "Find similar looks";
    button.addEventListener("click", () => {
      similarTo = entry;
      entry.more.open = false;
      filter();
      clear.focus({preventScroll: true});
      results.scrollIntoView({block: "center",
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
    });
    entry.more.querySelector(".wardrobe-options").after(button);
  }
  const emptySections = [...save.parentElement.querySelectorAll(":scope > h2 + p.muted")]
    .filter(p => save.compareDocumentPosition(p) & Node.DOCUMENT_POSITION_FOLLOWING);
  function filter() {
    const query = searchText(search.value.trim());
    const words = query.split(/\s+/);
    const active = !!(selected || query || similarTo);
    for (const button of palette.children)
      button.setAttribute("aria-pressed", String(button.value === selected));
    let count = 0;
    for (const entry of entries) {
      const {card, text, colour} = entry;
      const names = colours.get(colour) || [];
      card.hidden = (!!similarTo && !matches(similarTo, entry)) || (!!selected && selected !== colour) ||
        !words.every(word => text.includes(word) || names.some(name => name.toLowerCase() === word));
      if (!card.hidden) count++;
    }
    for (const [heading, cards] of sections)
      heading.hidden = !cards.some(card => !card.hidden);
    for (const note of emptySections)
      note.hidden = note.previousElementSibling.hidden = active;
    similarity.hidden = !similarTo;
    if (similarTo) {
      label.textContent = uk ? "Схожі на «" + similarTo.name + "»" : "Like “" + similarTo.name + "”";
      similarity.setAttribute("aria-label", (uk ? "Прибрати фільтр " : "Remove filter ") + label.textContent);
      similarity.title = label.textContent + (uk ? " · щонайменше дві спільні речі" : " · at least 2 shared items");
    }
    status.textContent = !count ? T.lookEmpty : active ? T.lookMatches + count : "";
    results.hidden = !active;
  }
  function reset() {
    similarTo = null;
    search.value = selected = "";
    palette.scrollLeft = 0;
    filter();
    search.focus({preventScroll: true});
  }
  clear.addEventListener("click", reset);
  search.addEventListener("input", filter);
  search.addEventListener("keydown", e => {
    if (e.key === "Escape") reset();
  });
  // Keep the query in this history entry only, out of URLs and shared storage.
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  for (const {link} of entries) {
    link.addEventListener("click", event => {
      if (!profile || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
          event.altKey || event.shiftKey) return;
      const lookReturn = {
        profile, target: link.pathname, offset: offsetInView(link),
        query: search.value, colour: selected, source: similarTo?.link.pathname,
        expanded: entries.filter(e => e.more.open).map(e => e.link.pathname),
        paletteX: palette.scrollLeft
      };
      try { history.replaceState({...history.state, lookReturn}, ""); }
      catch { /* Native navigation still works with restricted history. */ }
    });
  }
  function restore() {
    const saved = history.state?.lookReturn;
    if (!saved) return;
    const {lookReturn, ...rest} = history.state;
    try { history.replaceState(rest, ""); } catch { /* Read-only history. */ }
    if (!profile || profile !== saved.profile) return;
    const target = entries.find(e => e.link.pathname === saved.target);
    if (!target) return;
    search.value = saved.query;
    selected = available.has(saved.colour) ? saved.colour : "";
    similarTo = entries.find(e => e.link.pathname === saved.source) || null;
    for (const entry of entries) entry.more.open = saved.expanded.includes(entry.link.pathname);
    filter();
    palette.scrollLeft = saved.paletteX;
    if (target.card.hidden) return;
    // Let browser scroll restoration and the filtered card layout settle first.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      target.link.focus({preventScroll: true});
      const offset = Math.max(60, Math.min(saved.offset, innerHeight - 130));
      window.scrollBy({top: offsetInView(target.link) - offset, behavior: "instant"});
    }));
  }
  filter();
  window.addEventListener("pageshow", restore);
}
initLookStudio();
function initFeedHome() {
  const tabs = document.querySelector("main > .feed-tabs");
  const guest = document.querySelector("main > .guest-feed-title");
  if (!tabs && !guest) return;
  // Watch and search reuse feed tabs without the home layout.
  if (location.pathname !== "/") return;
  // These are page links. Arrow keys move focus, Enter follows the link.
  tabs?.addEventListener("keydown", event => {
    if (event.altKey || event.metaKey || event.ctrlKey || event.shiftKey) return;
    const links = Array.from(tabs.querySelectorAll("a[href]"));
    const index = links.indexOf(event.target);
    if (index < 0) return;
    const step = getComputedStyle(tabs).direction === "rtl" ? -1 : 1;
    const next = {ArrowLeft: index - step, ArrowRight: index + step,
      Home: 0, End: links.length - 1}[event.key];
    if (!Number.isInteger(next)) return;
    event.preventDefault();
    const link = links[(next + links.length) % links.length];
    link.focus({preventScroll: true});
    revealControl(tabs, link);
  });
  const uk = document.documentElement.lang === "uk";
  if (tabs && document.getElementById("news-feed")) {
    tabs.classList.add("home-filters");
    return;
  }
  const rail = document.createElement("nav");
  rail.className = "home-links";
  rail.setAttribute("aria-label", uk ? "Розділи Orysa" : "Explore Orysa");
  function add(url, ua, en, path) {
    const link = document.createElement("a");
    link.href = url;
    link.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + path + '"/></svg>';
    link.append(uk ? ua : en);
    rail.append(link);
  }
  if (guest) {
    add("/people", "Люди", "People", "M15 8a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 20a6 6 0 1 1 12 0M18 6q5 3 0 6m1 2q3 1 3 5M6 6q-5 3 0 6m-1 2q-3 1-3 5");
    add("/watch", "Відео", "Watch", "M9 3h6q5 0 5 5v8q0 5-5 5H9q-5 0-5-5V8q0-5 5-5M10 8l6 4-6 4z");
    add("/trending", "Тренди", "Trends", "M3 17l6-6 4 4 8-9m-6 0h6v6");
    guest.after(rail);
  } else {
    const panels = [];
    add("/studio", "Студія автора", "Creator studio", "M3 5h18v14H3zM3 10h18M8 5l-2 5m8-5-2 5m8-5-2 5m-8 3 4 2-4 2z");
    panels.push(rail);
    tabs.classList.add("home-filters");
    const composer = document.querySelector("main > details.composer");
    const stories = document.querySelector("main > .stories-row");
    if (composer && stories) {
      const actions = document.createElement("div");
      actions.className = "feed-actions";
      composer.before(actions);
      actions.append(composer);
      const prompt = composer.querySelector(".composer-prompt");
      prompt.textContent = uk ? "Допис" : "Post";
      if (!stories.querySelector("a.story-ring")) {
        actions.append(stories);
        stories.querySelector(".story-add-label > span:last-of-type").textContent =
          uk ? "Історія" : "Story";
      }
      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "feed-sections";
      toggle.textContent = uk ? "Розділи" : "Explore";
      actions.append(toggle);
      panels.forEach((panel, index) => { panel.id = "feed-section-" + index; });
      toggle.setAttribute("aria-controls", panels.map(panel => panel.id).join(" "));

      function expand(open) {
        toggle.setAttribute("aria-expanded", String(open));
        for (const panel of panels) panel.hidden = !open;
      }
      expand(false);
      actions.after(...panels);
      toggle.addEventListener("click", () => expand(toggle.getAttribute("aria-expanded") !== "true"));
      for (const element of [toggle, ...panels]) {
        element.addEventListener("keydown", event => {
          if (event.key === "Escape") {
            expand(false);
            toggle.focus();
          }
        });
      }
    } else {
      tabs.before(...panels);
    }
  }
  add("/live", "Live", "Live", "M9 9a4 4 0 0 0 0 6m6-6a4 4 0 0 1 0 6M6 5a9 9 0 0 0 0 14M18 5a9 9 0 0 1 0 14M13 12a1 1 0 1 1-2 0 1 1 0 1 1 2 0");
}
initFeedHome();
// Notifications arrive newest first. Only direct messages share a single
// destination by design. A post, profile or market URL can mean many things.
function initNotificationList() {
  if (window.location?.pathname !== "/notifications") return;
  const list = document.querySelector("main > section.people-list");
  if (!list) return;
  const uk = document.documentElement.lang === "uk";
  const chats = new Map();
  const identities = new Map();
  const actions = new Map([
    ["підписався(лася) на вас", "Нова підписка"],
    ["вподобав(ла) ваш допис", "Вподобання допису"],
    ["прокоментував(ла) ваш допис", "Коментар до допису"],
    ["поділився(лася) вашим дописом", "Поширення допису"],
    ["згадав(ла) вас", "Згадка про вас"]
  ]);
  list.classList.add("activity-list");
  for (const link of list.querySelectorAll("a.dialog")) {
    const meta = link.querySelector(".person-meta");
    const actor = meta?.querySelector("strong");
    const icon = meta?.querySelector(".notif-icon");
    const avatar = link.querySelector("canvas.avatar-mini");
    if (!actor || !icon || !avatar) continue;
    const message = /^\/messages\/[^/]+$/.test(link.pathname);
    if (message && chats.has(link.pathname)) {
      const thread = chats.get(link.pathname);
      thread.count++;
      if (link.classList.contains("notif-unread")) thread.link.classList.add("notif-unread");
      link.remove();
      continue;
    }
    const description = actor.parentElement;
    if (message) chats.set(link.pathname, {link, description, count: 1});
    if (!avatar.dataset.initials) {
      avatar.dataset.initials = actor.textContent.trim().split(/\s+/).slice(0, 2)
        .map(word => Array.from(word)[0]).join("").toUpperCase();
    }
    const portrait = document.createElement("span");
    portrait.className = "activity-portrait";
    portrait.setAttribute("aria-hidden", "true");
    link.prepend(portrait);
    portrait.append(avatar, icon);
    const heading = document.createElement("span");
    heading.className = "activity-heading";
    const time = meta.querySelector(".muted");
    heading.append(actor);
    if (time) heading.append(time);
    meta.prepend(heading);
    const action = description.textContent.trim();
    if (message) description.textContent = uk ? "Повідомлення в чаті" : "Chat message";
    else if (uk && actions.has(action)) description.textContent = actions.get(action);
    // Post links only identify the post. Never infer an account from a name.
    const handle = link.pathname.match(/^\/(?:messages|profile)\/([a-z0-9_]+)$/i)?.[1];
    if (handle) {
      const name = actor.textContent.trim().toLowerCase();
      if (!identities.has(name)) identities.set(name, []);
      identities.get(name).push({heading, handle});
    }
  }
  for (const entries of identities.values()) {
    if (new Set(entries.map(entry => entry.handle)).size < 2) continue;
    for (const {heading, handle} of entries) {
      const username = document.createElement("small");
      username.className = "muted";
      username.textContent = "@" + handle;
      heading.after(username);
    }
  }
  for (const {description, count} of chats.values()) {
    if (count < 2) continue;
    description.textContent = (uk ? "Сповіщення з чату · " : "Chat notifications · ") + count;
  }
  for (const link of list.querySelectorAll(".notif-unread")) {
    const marker = document.createElement("span");
    marker.className = "visually-hidden";
    marker.textContent = uk ? "Нове сповіщення" : "New notification";
    link.prepend(marker);
  }
}
initNotificationList();
// Finish an invitation before the first-use tour starts a WebGL renderer.
// An ordinary visit (including the explicit tour link) still runs all steps.
if (document.querySelector(".welcome-progress")) showChatInvite();
initPosters();

/* Форма обличчя з фото: вершинні морфи голови — static/face-morphs.js
   (window.OrysaApplyFaceShape), підвантажується разом із 3D-чанком. */

/* 3D-переглядачі (профіль) та редактор гардероба */
// The first sixteen entries follow the wardrobe sprite's row order.
const studioCoats = [
  ["sofia_biker","Шкіряна косуха","Biker jacket","#22252a"],
  ["sofia_bomber","Графітовий бомбер","Graphite bomber","#444550"],
  ["sofia_lilac","Лавандова куртка","Lilac jacket","#aa93cd"],
  ["sofia_trench","Молочний тренч","Ivory trench","#e7dac6"]
];
const stylePieces = [
  ["tshirt","Футболка","T-shirt"], ["hoodie","Худі","Hoodie"],
  ["shirt","Сорочка","Shirt"], ["jacket","Куртка","Jacket"],
  ["sweater","Светр","Sweater"], ["blazer","Піджак","Blazer"],
  ["jeans","Джинси","Jeans"], ["trousers","Штани","Trousers"],
  ["shorts","Шорти","Shorts"], ["skirt","Спідниця","Skirt"],
  ["cargo","Карго","Cargo"], ["sneakers","Кросівки","Sneakers"],
  ["boots","Черевики","Boots"], ["shoes","Туфлі","Shoes"],
  ["sandals","Сандалі","Sandals"], ["platform","Платформа","Platforms"],
  ["glasses","Окуляри","Glasses"], ["sunglasses","Сонцезахисні окуляри","Sunglasses"],
  ["cap","Кепка","Cap"], ["headphones","Навушники","Headphones"],
  ["backpack","Рюкзак","Backpack"], ["watch","Годинник","Watch"],
  ["orysa_loop","Футболка Orysa Loop","Orysa Loop T-shirt"],
  ["orysa_pulse","Худі Orysa Pulse","Orysa Pulse hoodie"],
  ["orysa_grid","Сорочка Orysa Grid","Orysa Grid shirt"],
  ...studioCoats
];
// All product cutouts are rendered from the same meshes and prints as the
// owner preview. Keep separate editorial photography on the collection page.
const garmentKeys = [
  'tshirt','hoodie','shirt','jacket','sweater','blazer',
  'jeans','trousers','shorts','skirt','cargo','sneakers','boots','shoes','sandals','platform',
  'orysa_loop','orysa_pulse','orysa_grid',...studioCoats.map(c=>c[0])
];
function addGarmentPicture(parent, key, look, field) {
  const index = garmentKeys.indexOf(key);
  if (index < 0) return;
  const picture = document.createElement("span");
  picture.className = "garment-photo";
  picture.setAttribute("aria-hidden", "true");
  const slot = ["top", "bottoms", "shoes"].indexOf(field);
  if (slot >= 0 && /^[1-6]$/.test(look)) {
    // Same three columns and six rows as the runway and its receipt.
    picture.style.backgroundImage = "url(" + versioned("/static/wardrobe-ss27.webp") + ")";
    picture.style.backgroundSize = "300% 600%";
    picture.style.backgroundPosition = (slot * 50) + "% " + ((Number(look) - 1) * 20) + "%";
    parent.prepend(picture);
    return;
  }
  picture.style.backgroundImage = "url(" + versioned("/static/wardrobe-collection.webp") + ")";
  picture.style.backgroundSize = "500% 500%";
  picture.style.backgroundPosition = (index % 5 * 25) + "% " + (Math.floor(index / 5) * 25) + "%";
  parent.prepend(picture);
}

let editorViewer = null;
let editorConfig = null;
function mountWardrobeCamera(canvas, viewer) {
  if (!viewer.setZoom) return;
  const rail = document.createElement("div");
  rail.className = "wardrobe-camera";
  rail.setAttribute("role", "group");
  rail.setAttribute("aria-label", T.framing);
  T.cameraViews.forEach((description, index) => {
    const button = document.createElement("button");
    button.type = "button";
    const preset = index === 3 ? "shoes" : index + 1;
    if (preset === "shoes") {
      button.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M3 8q3 3 6-2l7 6 4 1q2 .5 2 3v2H2v-5zM2 15h20M12 9l-2 2m5 0-2 2"/></svg>';
    } else button.textContent = preset + "×";
    button.title = description;
    button.setAttribute("aria-label", preset === "shoes" ? description : button.textContent + " · " + description);
    button.setAttribute("aria-pressed", String(index === 0));
    button.addEventListener("click", () => {
      if (button.getAttribute("aria-pressed") === "true") return;
      viewer.setZoom(preset);
      canvas.parentElement.dataset.framing = String(preset);
      for (const option of rail.children)
        option.setAttribute("aria-pressed", String(option === button));
    });
    rail.append(button);
  });
  canvas.parentElement.append(rail);
  if (!canvas.dataset.avatarEditor || !viewer.resetView) return;
  const uk = document.documentElement.lang === "uk";
  const zoom = document.createElement("button");
  const reset = document.createElement("button");
  zoom.type = reset.type = "button";
  zoom.className = "studio-zoom";
  reset.className = "studio-reset";
  reset.setAttribute("aria-label", uk ? "Повернути вигляд спереду" : "Reset to front view");
  reset.title = reset.getAttribute("aria-label");
  rail.id = "studio-views";
  zoom.setAttribute("aria-controls", rail.id);
  function setOpen(open) {
    rail.hidden = !open;
    zoom.setAttribute("aria-expanded", String(open));
    const active = rail.querySelector('[aria-pressed="true"]');
    zoom.textContent = active.textContent || (uk ? "Низ" : "Feet");
    zoom.setAttribute("aria-label", T.framing + " · " + active.getAttribute("aria-label"));
    if (open) active.focus({preventScroll:true});
  }
  setOpen(false);
  zoom.addEventListener("click", () => setOpen(rail.hidden));
  rail.addEventListener("click", event => {
    if (!event.target.closest("button")) return;
    setOpen(false);
    zoom.focus({preventScroll:true});
  });
  reset.addEventListener("click", () => {
    viewer.resetView();
    canvas.parentElement.dataset.framing = "1";
    for (const option of rail.children)
      option.setAttribute("aria-pressed", String(option === rail.firstElementChild));
    setOpen(false);
  });
  canvas.parentElement.addEventListener("keydown", event => {
    if (event.key !== "Escape" || rail.hidden) return;
    setOpen(false);
    zoom.focus({preventScroll:true});
  });
  document.addEventListener("pointerdown", event => {
    if (!rail.hidden && !rail.contains(event.target) && event.target !== zoom) setOpen(false);
  });
  canvas.parentElement.append(zoom, reset);
}
// Only display a pre-rendered portrait for its exact starter configuration.
// Order follows POSTER_FIELDS plus pose and scene. Checked against STARTER_LOOKS.
const starterPortraits = {
  iris: ["female","bun","#1a1a1a","#f1c27d","shirt","#7b5cd6","jeans","#22252a","sneakers","#ffffff","none","#22252a","#4a6741",1.0,1.0,1.0,1.0,1.0,"idle","studio"],
  ocean: ["male","short","#4a2c14","#f1c27d","tshirt","#3b6fd4","jeans","#2e4a7a","sneakers","#ffffff","none","#22252a","#3f6d8e",1.0,1.0,1.0,1.0,1.0,"idle","studio"],
  coral: ["female","short","#b5522a","#e0ac69","tshirt","#d44a8a","jeans","#ffffff","sneakers","#ffffff","none","#22252a","#3b2314",1.0,1.0,1.0,1.0,1.0,"idle","studio"],
  onyx: ["male","buzz","#1a1a1a","#8d5524","shirt","#22252a","trousers","#c2a878","sneakers","#ffffff","none","#22252a","#3b2314",1.0,1.0,1.0,1.0,1.0,"idle","studio"],
};
function starterPortraitKey(cfg) {
  const fields = [...POSTER_FIELDS, "pose", "scene"];
  return Object.keys(cfg).length === fields.length && Object.keys(starterPortraits)
    .find(id => fields.every((name, i) => cfg[name] === starterPortraits[id][i]));
}
function addHeroPortrait(poster, cfg) {
  const key = starterPortraitKey(cfg);
  // A custom look can reuse its own previous render, never a similar template.
  const previous = !key && (posterCacheGet(posterSig(cfg, "cover")) ||
    posterCacheGet(posterSig(cfg, "body")));
  if (!key && !previous?.startsWith("data:image/jpeg;base64,")) return;
  const img = new Image();
  img.className = "hero-still";
  img.alt = "";
  img.draggable = false;
  img.onload = () => {
    if (!poster.classList.contains("poster-hidden")) poster.prepend(img);
  };
  img.src = key ? versioned("/static/starter-" + key + ".webp") : previous;
}

const initHeroAvatar = (canvas, cfg, existingPoster = null) => {
  const poster = existingPoster || makeAvatarPoster(canvas, cfg);
  const room = canvas.closest("#world-room .world-room");
  const portraitView = room || canvas.closest(".welcome-step");
  if (portraitView && poster && !existingPoster) {
    poster.classList.add("hero-preview");
    poster.querySelector(".poster-note").textContent = T.heroLoading;
    addHeroPortrait(poster, cfg);
  }
  if (room && !existingPoster && canvas.parentElement.classList.contains("avatar-stage")) {
    const skyline = document.createElement("img");
    skyline.alt = "";
    skyline.className = "world-skyline";
    skyline.src = versioned(document.body.classList.contains("world-profile") ? "/static/world-loft.webp" : "/static/world-studio.svg");
    skyline.draggable = false;
    room.dataset.scene = cfg.scene || "studio";
    canvas.parentElement.prepend(skyline);
  }
  loadAvatarChunks()
    .then(() => canvas.isConnected && window.OrysaAvatar3D.mountAvatar3D(canvas, { ...cfg }))
    .then((viewer) => {
      if (!canvas.isConnected) return viewer?.stop?.();
      if (viewer.stop) window.addEventListener("orysa:depart", viewer.stop, {once:true});
      window.OrysaApplyFaceShape(viewer, cfg);
      if (viewer.setConfig && !viewer._faceShapeWrapped) {
        viewer._faceShapeWrapped = true;
        const origSet = viewer.setConfig.bind(viewer);
        viewer.setConfig = (next) => Promise.resolve(origSet(next))
          .then(() => window.OrysaApplyFaceShape(viewer, next))
          .catch(() => { /* старий образ лишається, сторінка робоча */ });
      }
      if (canvas.closest(".live-room")) viewer.setZoom?.(2);
      if (canvas.closest(".call-stage")) viewer.setZoom?.(3);
      if (room) {
        viewer.camera.zoom = 0.9;
        viewer.camera.updateProjectionMatrix();
        canvas.tabIndex = 0;
        mountWardrobeCamera(canvas, viewer);
        canvas.orysaViewer = viewer;
        canvas.dispatchEvent(new Event("orysa-ready"));
      }
      if (canvas.dataset.avatarEditor && viewer && viewer.setConfig) {
        editorViewer = viewer;
        mountWardrobeCamera(canvas, viewer);
        const story = document.getElementById("look-story");
        if (story) story.disabled = false;
        // Застосовуємо зміни, які людина встигла зробити під час
        // завантаження моделі, а не лише початкову конфігурацію.
        viewer.setConfig({ ...(editorConfig || cfg) });
      }
      const refocus = poster?.contains(document.activeElement);
      poster?.classList.add("poster-hidden");
      poster?.setAttribute("aria-hidden", "true");
      if (refocus) {
        if (!canvas.hasAttribute("tabindex")) canvas.tabIndex = -1;
        canvas.focus({preventScroll:true});
      }
    })
    .catch(() => {
      // Повторне завантаження має повторити лише невдалий запит.
      heroChunk = null;
      if (!poster || (!canvas.dataset.avatarEditor && !portraitView)) return;
      poster.removeAttribute("aria-hidden");
      if (!portraitView) poster.querySelector("svg")?.remove();
      const note = poster.querySelector(".poster-note");
      note.setAttribute("role", "status");
      note.textContent = T.itemFailed;
      let retry = poster.querySelector("button");
      if (!retry) {
        retry = document.createElement("button");
        retry.type = "button";
        retry.className = "btn btn-secondary";
        retry.textContent = portraitView ? T.heroRetry : T.itemRetry;
        retry.addEventListener("click", () => {
          if (retry.getAttribute("aria-disabled") === "true") return;
          retry.setAttribute("aria-disabled", "true");
          note.textContent = portraitView ? T.heroLoading : T.posterNote;
          // Only the wardrobe has an unsaved local draft.
          initHeroAvatar(canvas, canvas.dataset.avatarEditor ? { ...editorConfig } : cfg, poster);
        });
        poster.append(retry);
      }
      retry.removeAttribute("aria-disabled");
    });
};
const initAvatarCanvas = (canvas) => {
  try {
    const cfg = JSON.parse(canvas.getAttribute("data-avatar-3d"));
    if (canvas.dataset.avatarHero) {
      // A live video should not compete with a 3D renderer during connection.
      // Use the authorized portrait first. A canvas with a 2D context cannot
      // be reused for WebGL, so replace it only when 3D is requested.
      if (canvas.dataset.liveCover === "1") {
        paintIdentity(canvas);
        canvas.addEventListener("orysa:live-avatar", () => {
          const model = canvas.cloneNode(false);
          model.removeAttribute("data-live-cover");
          model.classList.remove("poster-ready");
          canvas.replaceWith(model);
          initHeroAvatar(model, cfg);
        }, {once:true});
        return;
      }
      if (canvas.dataset.avatarEditor) {
        editorConfig = { ...cfg };
        // До готовності 3D зміни лише накопичуються в editorConfig;
        // initHeroAvatar застосує їх одразу після mount.
        editorViewer = { setConfig() {} };
        bindWardrobeEditor();
      }
      // A saved 3D cover has its own rig. Avoid a second hidden WebGL renderer.
      if (!canvas.closest('#world-room[data-portrait]:not([data-portrait=""]), #world-room[data-preview-model]:not([data-preview-model=""])')) {
        initHeroAvatar(canvas, cfg);
      }
      return;
    }
    // Не-hero canvas: постер реальної людини, без примітивного WebGL.
    makeAvatarPoster(canvas, cfg);
  } catch (e) { /* WebGL недоступний — сторінка лишається робочою */ }
};
// Лінива ініціалізація: у вертикальній стрічці багато canvas, а WebGL-
// контекстів браузер дає обмежено — створюємо лише видимі.
const avatarCanvases = document.querySelectorAll("canvas[data-avatar-3d]");
// Підказка «перетягніть» зникає після першого жесту — екран чистіший.
avatarCanvases.forEach((canvas) => {
  const hideHint = () => document.querySelectorAll(".avatar-hint")
    .forEach((hint) => hint.classList.add("hint-gone"));
  canvas.addEventListener("pointerdown", hideHint, { once: true });
  canvas.addEventListener("keydown", hideHint, { once: true });
});
if ("IntersectionObserver" in window) {
  const lazy = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        lazy.unobserve(entry.target);
        initAvatarCanvas(entry.target);
      }
    });
  }, { rootMargin: "200px" });
  avatarCanvases.forEach((canvas, i) => {
    // Перший/редакторський аватар — герой екрана: ініціалізуємо одразу,
    // не чекаючи IntersectionObserver (headless його може не дати).
    if (i === 0 || canvas.dataset.avatarEditor) initAvatarCanvas(canvas);
    else lazy.observe(canvas);
  });
} else {
  avatarCanvases.forEach(initAvatarCanvas);
}

/* Базові 3D-речі маркетплейсу: ліниво, лише видимі, рух — у чанку. */
const itemCanvases = document.querySelectorAll("canvas[data-item-3d]");
if (itemCanvases.length) {
  const startedItems = new WeakSet();
  const failedItems = new WeakMap();
  const posters = new WeakMap();
  const fittingCards = new Map();
  function showPoster(canvas) {
    if (posters.has(canvas)) return;
    const src = JSON.parse(canvas.getAttribute("data-item-3d")).src;
    const match = /^\/static\/models\/(item-(?:room|sneakers|jacket|dress|puppy|car))\.glb$/.exec(src);
    if (!match) return;
    const poster = new Image();
    poster.className = "item-poster";
    poster.alt = "";
    poster.loading = "lazy";
    poster.src = versioned("/static/" + match[1] + ".png");
    posters.set(canvas, poster);
    canvas.after(poster);
  }
  function moveItem(target, canvas) {
    target.prepend(canvas);
    window.OrysaAvatar3D?.placeItemControls?.(canvas);
    const poster = posters.get(canvas);
    if (poster) canvas.after(poster);
    const error = failedItems.get(canvas);
    if (error) target.append(error);
  }
  function loadItemChunk() {
    return window.OrysaAvatar3D?.mountItem3D
      ? Promise.resolve() : loadScript(versioned("/static/avatar3d.js"));
  }
  function dressAvatar(trigger, source) {
    const uk = document.documentElement.lang === "uk";
    if (!document.querySelector('meta[name="csrf-token"]')) {
      if (source === "triposr") location.assign("/login#item=triposr&from=market");
      return;
    }
    openLook(trigger, uk ? "Мій аватар · Куртка" : "My avatar · Jacket", uk, null, source);
  }
  function offerStudioPreview(grid) {
    const launch = document.createElement("button");
    launch.type = "button";
    launch.className = "btn btn-secondary studio-open";
    launch.textContent = T.studioOpen;
    launch.setAttribute("aria-haspopup", "dialog");
    grid.before(launch);
    launch.onclick = () => {
      const dialog = document.createElement("dialog");
      dialog.className = "item-viewer studio-viewer";
      dialog.setAttribute("aria-label", T.studioOpen);
      const title = document.createElement("strong");
      title.textContent = "TripoSR";
      const close = document.createElement("button");
      close.className = "btn btn-secondary";
      close.textContent = T.close;
      close.onclick = () => dialog.close();
      const frame = document.createElement("div");
      frame.className = "item-viewer-frame";
      frame.hidden = true;
      const note = document.createElement("p");
      note.textContent = T.studioNote;
      const status = document.createElement("p");
      status.setAttribute("role", "status");
      const file = document.createElement("input");
      file.type = "file";
      file.accept = ".glb";
      file.hidden = true;
      const choose = document.createElement("button");
      choose.className = "btn btn-primary";
      choose.textContent = T.studioChoose;
      choose.onclick = () => file.click();
      const guide = document.createElement("a");
      guide.href = "https://github.com/senseles1996/Orysa/tree/main/tools/triposr";
      guide.target = "_blank";
      guide.rel = "noopener noreferrer";
      guide.textContent = T.itemStudio;
      const fit = document.createElement("button");
      fit.className = "btn btn-primary item-tryon";
      fit.textContent = document.documentElement.lang === "uk" ? "Одягнути як куртку" : "Wear as a jacket";
      fit.setAttribute("aria-haspopup", "dialog");
      fit.hidden = true;
      let viewer, previewBytes;
      fit.onclick = () => dressAvatar(fit, previewBytes);
      file.onchange = async () => {
        const next = file.files[0];
        file.value = "";
        if (!next || choose.disabled || !dialog.open) return;
        if (!validStudioFile(next)) {
          status.textContent = T.studioInvalid;
          return;
        }
        fit.hidden = true;
        choose.disabled = true;
        status.textContent = T.studioLoading;
        const canvas = document.createElement("canvas");
        canvas.className = "basic3d-canvas";
        canvas.setAttribute("aria-label", T.studioOpen);
        canvas.setAttribute("role", "img");
        try {
          const [studioBytes] = await Promise.all([next.arrayBuffer(), loadItemChunk()]);
          if (!dialog.open) return;
          frame.hidden = false;
          frame.append(canvas);
          const model = await window.OrysaAvatar3D.mountItem3D(canvas, {
            studioBytes, useModelColors:true, yaw:Math.PI
          });
          if (!dialog.open) return model.stop();
          viewer?.stop();
          viewer = model;
          previewBytes = studioBytes;
          choose.className = "btn btn-secondary studio-replace";
          frame.querySelectorAll("canvas").forEach(old => { if (old !== canvas) old.remove(); });
          status.textContent = "";
          guide.hidden = prepare.hidden = true;
          note.textContent = T.studioLocal;
          choose.textContent = T.studioReplace;
        } catch (error) {
          canvas.remove();
          frame.hidden = !viewer;
          status.textContent = error.name === "StudioFormatError" ? T.studioInvalid : T.itemFailed;
        } finally {
          choose.disabled = false;
          fit.hidden = !viewer || !document.querySelector('meta[name="csrf-token"]');
        }
      };
      const prepare = document.createElement("button");
      prepare.className = "btn btn-secondary item-prepare";
      prepare.textContent = T.prepareItem;
      prepare.onclick = async () => {
        prepare.disabled = true;
        try {
          const {openCutout} = await import(versioned("/static/item-cutout.js"));
          prepare.disabled = false;
          if (dialog.open) {
            prepare.focus({preventScroll:true});
            openCutout(T.prepareItem, T.close);
          }
        } catch {
          prepare.disabled = false;
          status.textContent = T.itemFailed;
        }
      };
      dialog.append(title, close, frame, note, status, file, fit, choose, prepare, guide);
      dialog.onclose = () => {
        previewBytes = null;
        viewer?.stop();
        dialog.remove();
        launch.focus({preventScroll:true});
      };
      document.body.append(dialog);
      dialog.showModal();
    };
  }
  const initItem = (canvas) => {
    if (startedItems.has(canvas)) return;
    startedItems.add(canvas);
    canvas.setAttribute("aria-busy", "true");
    loadItemChunk()
      .then(() => {
        if (!canvas.isConnected) return;
        const item = JSON.parse(canvas.getAttribute("data-item-3d"));
        item.src = versioned(item.src);
        return window.OrysaAvatar3D.mountItem3D(canvas, item);
      })
      .then(viewer => {
        if (!canvas.isConnected) return viewer?.stop?.();
        if (viewer?.stop) window.addEventListener("orysa:depart", viewer.stop, {once:true});
      })
      .catch(() => {
        showPoster(canvas);
        canvas.classList.add("basic3d-failed");
        const status = document.createElement("span");
        status.setAttribute("role", "status");
        status.textContent = T.itemFailed;
        const retry = document.createElement("button");
        retry.type = "button";
        retry.className = "item-retry";
        retry.textContent = T.itemRetry;
        retry.addEventListener("click", () => {
          const dialog = canvas.closest("dialog");
          dialog?.querySelector("button")?.focus({preventScroll: true});
          status.remove();
          failedItems.delete(canvas);
          canvas.classList.remove("basic3d-failed");
          canvas.hidden = false;
          startedItems.delete(canvas);
          initItem(canvas);
        }, {once: true});
        status.append(retry);
        canvas.hidden = true;
        failedItems.set(canvas, status);
        canvas.parentElement.append(status);
      })
      .finally(() => canvas.removeAttribute("aria-busy"));
  };
  // Reuse the same canvas so opening an item keeps its angle and GPU context.
  if (typeof HTMLDialogElement !== "undefined") {
    const grid = document.querySelector(".basic3d-grid");
    if (grid) offerStudioPreview(grid);
    itemCanvases.forEach((canvas) => {
      const card = canvas.closest(".basic3d-card");
      if (!card) return;
      const stage = canvas.closest(".item-stage") || canvas.parentElement;
      const config = JSON.parse(canvas.getAttribute("data-item-3d"));
      fittingCards.set(config.src, card);
      const name = card.querySelector("strong").textContent;
      const expand = document.createElement("button");
      expand.type = "button";
      expand.className = "item-expand";
      expand.textContent = T.inspectItem;
      expand.setAttribute("aria-label", T.inspectItem + " · " + name);
      expand.setAttribute("aria-haspopup", "dialog");
      card.append(expand);
      let reconstruction;
      // A tap opens details. A drag rotates the model without opening it.
      let tap;
      stage.addEventListener("pointerdown", e => {
        tap = e.isPrimary && !e.button ? {x:e.clientX, y:e.clientY} : null;
      });
      stage.addEventListener("pointermove", e => {
        if (tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) > 7) tap = null;
      });
      stage.addEventListener("pointercancel", () => { tap = null; });
      stage.addEventListener("click", e => {
        if (tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) <= 7) expand.click();
        tap = null;
      });
      expand.addEventListener("click", () => {
        const dialog = document.createElement("dialog");
        dialog.className = "item-viewer";
        dialog.setAttribute("aria-label", name);
        const heading = document.createElement("strong");
        heading.textContent = name;
        const close = document.createElement("button");
        close.type = "button";
        close.className = "btn btn-secondary";
        close.textContent = T.close;
        let opening, closing = false;
        const reduced = matchMedia("(prefers-reduced-motion: reduce)");
        function dismiss() {
          if (closing) return;
          if (!opening || reduced.matches) return dialog.close();
          closing = true;
          opening.reverse();
          opening.finished.then(() => dialog.close(), () => dialog.close());
        }
        close.addEventListener("click", dismiss);
        dialog.addEventListener("cancel", e => { e.preventDefault(); dismiss(); });
        const frame = document.createElement("div");
        frame.className = "item-viewer-frame";
        const hint = document.createElement("p");
        hint.className = "muted";
        hint.textContent = card.querySelector(".market-meta").textContent;
        dialog.append(heading, close, frame, hint);
        if (config.src === "/static/models/item-jacket.glb") {
          const picker = document.createElement("div");
          picker.className = "item-compare";
          picker.setAttribute("role", "group");
          picker.setAttribute("aria-label", name);
          const input = new Image();
          input.className = "item-source";
          input.alt = name;
          input.hidden = true;
          const sample = document.createElement("div");
          sample.className = "item-viewer-frame";
          sample.hidden = true;
          const wear = document.createElement("button");
          wear.type = "button";
          wear.className = "btn btn-primary wear-jacket";
          wear.textContent = document.documentElement.lang === "uk" ? "Одягнути на аватара" : "Dress my avatar";
          wear.setAttribute("aria-haspopup", "dialog");
          wear.hidden = true;
          wear.onclick = () => dressAvatar(wear, "triposr");
          dialog.append(wear);
          const modes = [frame, input, sample];
          const descriptions = [hint.textContent, T.itemInput + " · " + name, T.itemRebuilt];
          [T.itemOriginal, T.itemInput, "TripoSR"].forEach((label, index) => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = label;
            button.setAttribute("aria-pressed", String(index === 0));
            button.addEventListener("click", () => {
              modes.forEach((node, i) => {
                node.hidden = i !== index;
                picker.children[i].setAttribute("aria-pressed", String(i === index));
              });
              hint.textContent = descriptions[index];
              dialog.querySelector(".item-tryon").hidden = index !== 0;
              wear.hidden = index !== 2;
              if (index === 1 && !input.src) input.src = versioned("/static/source-jacket.png");
              if (index !== 2) return;
              const guide = document.createElement("a");
              guide.href = "https://github.com/senseles1996/Orysa/tree/main/tools/triposr";
              guide.target = "_blank";
              guide.rel = "noopener noreferrer";
              guide.textContent = T.itemStudio;
              hint.append(document.createElement("br"), guide);
              if (!reconstruction) {
                reconstruction = document.createElement("canvas");
                reconstruction.className = "basic3d-canvas";
                reconstruction.setAttribute("role", "img");
                reconstruction.setAttribute("aria-label", T.itemRebuilt);
                reconstruction.setAttribute("data-item-3d", JSON.stringify({
                  ...config, src: "/static/models/triposr-jacket.glb", useModelColors: true, yaw: Math.PI
                }));
              }
              moveItem(sample, reconstruction);
              initItem(reconstruction);
            });
            picker.append(button);
          });
          frame.after(input, sample, picker);
        }
        const match = config.src.match(/item-(sneakers|jacket|dress)\.glb$/);
        if (match) {
          const link = document.createElement("a");
          link.className = "btn btn-primary item-tryon";
          const uk = document.documentElement.lang === "uk";
          if (match[1] === "dress") {
            link.href = "/shop?slot=top";
            link.textContent = uk ? "Сукня для огляду · До каталогу" : "Display dress · Browse catalogue";
          } else {
            link.href = "/shop?piece=" + match[1];
            link.textContent = uk ? "Базова версія в каталозі" : "Base version in catalogue";
          }
          dialog.append(link);
        }
        dialog.addEventListener("click", e => {
          if (e.target !== dialog) return;
          const r = dialog.getBoundingClientRect();
          if (e.clientX < r.left || e.clientX > r.right ||
              e.clientY < r.top || e.clientY > r.bottom) dismiss();
        });
        document.body.append(dialog);
        dialog.addEventListener("close", () => {
          moveItem(stage, canvas);
          reconstruction?.parentElement?.remove();
          dialog.remove();
          // Native dialog focus restoration can precede the queued close
          // event. Respect a user who has already moved to another control.
          if (document.activeElement === document.body && expand.isConnected)
            expand.focus({preventScroll: true});
        }, {once: true});
        const origin = stage.getBoundingClientRect();
        dialog.showModal();
        moveItem(frame, canvas);
        if (!reduced.matches && dialog.animate && origin.width) {
          const dest = dialog.getBoundingClientRect();
          const dx = origin.left + origin.width / 2 - dest.left - dest.width / 2;
          const dy = origin.top + origin.height / 2 - dest.top - dest.height / 2;
          const scale = Math.min(1, origin.width / dest.width);
          opening = dialog.animate([
            {transform: 'translate(' + dx + 'px,' + dy + 'px) scale(' + scale + ')', opacity: .3},
            {transform: "none", opacity: 1}
          ], {duration: 300, easing: "cubic-bezier(.2,.8,.25,1)"});
        }
        initItem(canvas);
      });
    });
  }
  if (location.hash === "#wear=triposr" && document.querySelector('meta[name="csrf-token"]')) {
    history.replaceState(history.state, "", location.pathname + location.search);
    dressAvatar(fittingCards.get("/static/models/item-jacket.glb")?.querySelector(".item-expand"), "triposr");
  }
  window.addEventListener("pageshow", () => {
    if (!history.state?.fittingItem) return;
    const {fittingItem, ...rest} = history.state;
    try { history.replaceState(rest, ""); } catch { /* Read-only history. */ }
    document.querySelector("dialog.item-viewer[open]")?.close();
    requestAnimationFrame(() => {
      const card = fittingCards.get(fittingItem);
      if (!card) return;
      card.querySelector(".item-expand")?.focus({preventScroll: true});
      card.scrollIntoView({block: "center", behavior: "instant"});
    });
  });
  if (navigator.connection?.saveData) {
    // Save-Data: 3D лише за тапом, трафік людини поважаємо.
    itemCanvases.forEach((canvas) => {
      showPoster(canvas);
      canvas.classList.add("basic3d-tap");
      canvas.addEventListener("click", () => initItem(canvas),
        { once: true });
    });
  } else if ("IntersectionObserver" in window) {
    const lazyItems = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          lazyItems.unobserve(entry.target);
          initItem(entry.target);
        }
      });
    }, { rootMargin: "160px" });
    itemCanvases.forEach((canvas) => lazyItems.observe(canvas));
  } else {
    itemCanvases.forEach(initItem);
  }
}

/* Вертикальна стрічка: стрілки клавіатури гортають слайди */
// Show the original frame without replacing the player or interrupting playback.
function bindWatchFraming(root) {
  for (const rail of root.querySelectorAll(".slide > .slide-rail")) {
    if (rail.querySelector(".watch-fit") || !rail.parentElement.querySelector(".post-image")) continue;
    const button = document.createElement("button");
    button.className = "rail-btn watch-fit";
    button.type = "button";
    button.title = document.documentElement.lang === "uk" ? "Показати весь кадр" : "Show full frame";
    button.setAttribute("aria-label", button.title);
    button.setAttribute("aria-pressed", "false");
    button.innerHTML = '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5"/><path d="M6 6l12 12M6 18L18 6"/></svg>';
    rail.prepend(button);
  }
}
// The server renders one unnumbered slide only when the current feed is empty.
function setupEmptyWatch(feed) {
  const message = feed.querySelector(":scope > .slide:only-child:not([id]) > .slide-info > .slide-body");
  const tabs = document.querySelector(".watch-tabs");
  if (!message || !tabs) return;
  const uk = document.documentElement.lang === "uk";
  const label = (ua, en) => uk ? ua : en;
  const following = tabs.querySelector('a[href$="mode=following"]');
  const subscriptions = following?.hasAttribute("aria-current");
  const previous = document.querySelector('.pager a[href*="page="]');
  const panel = document.createElement("div");
  panel.className = "watch-empty";
  const title = document.createElement("h2");
  title.textContent = previous ? label("Більше відео немає", "No more videos")
    : subscriptions ? label("У підписках поки немає відео", "No videos from people you follow yet")
    : label("Тут ще немає відео", "No videos yet");
  panel.append(title);
  function action(href, text) {
    const link = document.createElement("a");
    link.href = href;
    link.className = panel.childElementCount === 1 ? "btn btn-primary" : "watch-more";
    link.textContent = text;
    panel.append(link);
  }
  if (previous) {
    action(tabs.querySelector('[aria-current="page"]')?.href || "/watch",
      label("На початок стрічки", "Back to the start"));
  } else if (!following || subscriptions) {
    action("/people", label("Знайти людей", "Find people"));
    if (!subscriptions) action("/login", label("Увійти", "Log in"));
  } else {
    action("/#compose", label("Створити допис", "Create a post"));
    action("/people", label("Знайти людей", "Find people"));
  }
  message.parentElement.replaceWith(panel);
}

const watchFeed = document.querySelector(".watch-feed");
if (watchFeed) {
  setupEmptyWatch(watchFeed);
  // Scope the return position to this history entry. Leave shared links,
  // browser scroll restoration and the existing autoplay controller alone.
  const resumeId = history.state?.watchReturn;
  if (resumeId && !location.hash && !watchFeed.scrollTop) {
    const target = document.getElementById(resumeId);
    if (target?.parentElement === watchFeed && target.matches(".slide")) {
      watchFeed.scrollTo({top: target.getBoundingClientRect().top -
        watchFeed.getBoundingClientRect().top, behavior: "instant"});
    }
  }
  function rememberWatchSlide() {
    if (!watchFeed.isConnected || !watchFeed.clientHeight) return;
    const rect = watchFeed.getBoundingClientRect();
    const slide = document.elementFromPoint(rect.left + rect.width / 2,
      rect.top + rect.height / 2)?.closest(".slide[id]");
    if (slide?.parentElement !== watchFeed || history.state?.watchReturn === slide.id) return;
    try { history.replaceState({...history.state, watchReturn: slide.id}, ""); }
    catch { /* Native restoration still works. */ }
  }
  watchFeed.addEventListener("scrollend", rememberWatchSlide);
  window.addEventListener("pagehide", rememberWatchSlide);
  bindWatchFraming(watchFeed);
  let framed;
  function clearFrame() {
    if (!framed) return;
    framed.querySelector(".watch-fit").setAttribute("aria-pressed", "false");
    framed.classList.remove("watch-framed");
    framed = null;
  }
  watchFeed.addEventListener("click", event => {
    const button = event.target.closest(".watch-fit");
    if (!button) return;
    const slide = button.closest(".slide");
    const entering = framed !== slide;
    clearFrame();
    if (entering) {
      framed = slide;
      slide.classList.add("watch-framed");
      button.setAttribute("aria-pressed", "true");
    }
  });
  watchFeed.addEventListener("scroll", () => {
    if (!framed) return;
    const rect = framed.getBoundingClientRect();
    const center = watchFeed.getBoundingClientRect().top + watchFeed.clientHeight / 2;
    if (rect.top > center || rect.bottom < center) clearFrame();
  }, {passive: true});
  document.addEventListener("keydown", event => {
    if (framed && event.key === "Escape" && !event.defaultPrevented && !document.fullscreenElement) {
      const button = framed.querySelector(".watch-fit");
      clearFrame();
      button.focus({preventScroll: true});
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    if (event.defaultPrevented || event.altKey || event.metaKey || event.ctrlKey ||
        document.activeElement.closest("input, textarea, select, [contenteditable], dialog, video")) return;
    event.preventDefault();
    watchFeed.scrollBy({
      top: (event.key === "ArrowDown" ? 1 : -1) * watchFeed.clientHeight,
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
    });
  });
  // Жести watch (№78): подвійний тап по центру — лайк, по краях —
  // ±10 с відео, утримання — 2× до відпускання. Клавіатурний шлях
  // лишається кнопками рейла.
  let hold, feedback, feedbackTimer;
  function clearFeedback() {
    clearTimeout(feedbackTimer);
    feedback?.remove();
    feedback = null;
  }
  function showFeedback(slide, text, side) {
    clearFeedback();
    feedback = document.createElement("span");
    feedback.className = "watch-feedback";
    feedback.dataset.side = side;
    feedback.setAttribute("aria-hidden", "true");
    feedback.textContent = text;
    slide.append(feedback);
    if (side !== "center") feedbackTimer = setTimeout(clearFeedback, 650);
  }
  function endHold(e) {
    if (!hold || (e?.pointerId != null && hold.id !== e.pointerId)) return;
    clearTimeout(hold.timer);
    if (hold.rate != null) {
      hold.video.playbackRate = hold.rate;
      clearFeedback();
    }
    hold = null;
  }
  watchFeed.addEventListener("pointerdown", (e) => {
    endHold();
    if (!e.isPrimary || e.button || e.target.closest("a, button, input, .slide-rail, .slide-info")) return;
    const video = e.target.closest(".slide")?.querySelector("video");
    if (!video) return;
    hold = {video, x: e.clientX, y: e.clientY, id: e.pointerId};
    hold.timer = setTimeout(() => {
      hold.rate = video.playbackRate;
      video.playbackRate = 2;
      showFeedback(video.closest(".slide"), "2×", "center");
    }, 450);
  });
  document.addEventListener("pointermove", (e) => {
    if (hold && hold.id === e.pointerId && Math.hypot(e.clientX - hold.x, e.clientY - hold.y) > 10)
      endHold(e);
  }, {passive: true});
  for (const name of ["pointerup", "pointercancel"]) document.addEventListener(name, endHold);
  watchFeed.addEventListener("scroll", endHold, {passive: true});
  window.addEventListener("blur", endHold);
  document.addEventListener("visibilitychange", endHold);
  const slideAt = e => e.target.closest("a, button, input, .slide-rail, .slide-info") ? null : e.target.closest(".slide");
  const recentPair = watchTapPair(watchFeed, slideAt, watchPair);
  watchFeed.addEventListener("dblclick", e => {
    const slide = slideAt(e);
    if (slide && !recentPair()) watchPair(e, slide);
  });
  function watchPair(e, slide) {
    slide.dispatchEvent(new Event("watchdoubletap"));
    const rect = slide.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const video = slide.querySelector("video");
    if (video && (x < 0.3 || x > 0.7)) {
      const start = Number(video.dataset.trimStart) || 0;
      const end = Math.min(Number(video.dataset.trimEnd) || Infinity, video.duration || Infinity);
      const before = video.currentTime;
      const target = before + (x < 0.3 ? -10 : 10);
      video.currentTime = Math.max(start, Math.min(target, end - .05));
      const delta = Math.round(video.currentTime - before);
      showFeedback(slide, (delta > 0 ? "+" : "") + delta + " " + T.secondsUnit, x < 0.3 ? "left" : "right");
      return;
    }
    quickLike(slide.querySelector("[data-like]"), e.clientX, e.clientY);
  }
}

// Keep the page still while revealing a selected control in a horizontal row.
function revealControl(row, control, instant = false) {
  const rect = control.getBoundingClientRect();
  const bounds = row.getBoundingClientRect();
  if (rect.left >= bounds.left && rect.right <= bounds.right) return;
  row.scrollBy({
    left: rect.left + rect.width / 2 - bounds.left - bounds.width / 2,
    behavior: instant || matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"
  });
}

function simplifyProfile(room, nav, customize) {
  const main = room.closest("main");
  const uk = document.documentElement.lang === "uk";
  nav.previousElementSibling.remove();
  nav.remove();
  const album = document.getElementById("loft-tools");
  if (!album) room.querySelector(".profile-stats > span:first-child")?.remove();

  function fold(section, title) {
    const details = document.createElement("details");
    details.className = "profile-options";
    const summary = document.createElement("summary");
    summary.textContent = title;
    section.querySelector("h2")?.remove();
    section.replaceWith(details);
    details.append(summary, section);
    return details;
  }

  const grid = main.querySelector(".more-grid");
  const avatar = grid?.querySelector('[data-profile-closet]');
  if (avatar && customize) {
    const actions = customize.parentElement;
    actions.classList.add("profile-editors");
    avatar.className = "btn btn-primary";
    avatar.textContent = uk ? "Гардероб" : "Wardrobe";
    customize.textContent = uk ? "Гардероб" : "Wardrobe";
    customize.classList.replace("btn-primary", "btn-secondary");
    actions.prepend(avatar);
    const edit = main.querySelector('form[action="/profile/edit"]')?.closest("details");
    if (edit) {
      edit.className = "profile-options profile-edit";
      room.after(edit);
    }
    const account = grid.closest("section");
    account.querySelector(".more-note")?.remove();
    fold(account, uk ? "Обліковий запис" : "Account");
  }

  const block = room.querySelector('form[action$="/block"]');
  if (block) block.id = "block";
  const gifts = main.querySelector("section:has(.badges) + section.card");
  if (gifts?.querySelector('.gift-wall, form[action$="/gift"]')) {
    const panel = fold(gifts, uk ? "Подарунки" : "Gifts");
    panel.id = "gifts";
    panel.open = location.hash === "#gifts";
    window.addEventListener("hashchange", () => {
      if (location.hash === "#gifts") panel.open = true;
    });
  } else if (gifts?.querySelector("h2 + p.muted")) {
    gifts.remove();
  }
  main.querySelectorAll(":scope > section:has(.badges), #world-looks, :scope > .look-card, #world-wardrobe")
    .forEach(element => element.remove());
  if (!album) main.querySelectorAll("#world-posts ~ article.post, #world-posts + .empty, #world-posts")
    .forEach(element => element.remove());
}

function setupWorldNavigation() {
  const nav = document.querySelector(".world-head + .world-tabs");
  if (!nav) return;
  const customize = document.querySelector('#world-room .world-customize[href="#wardrobe"]');

  const room = document.querySelector("#world-room.profile-head");
  if (room && nav.previousElementSibling.querySelector(".world-title")) {
    simplifyProfile(room, nav, customize);
    return;
  }
  const items = Array.from(nav.querySelectorAll('a[href^="#world-"]'), link => ({
    link, section: document.getElementById(link.hash.slice(1))
  })).filter(item => item.section);
  if (!items.length) return;
  const topbar = document.querySelector(".topbar");
  let current, frame, offset;
  function update() {
    frame = 0;
    const atEnd = scrollY > 0 && scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
    const line = offset + Math.min(64, innerHeight * .08);
    let selected = items[0];
    for (const item of items) {
      if (item.section.getBoundingClientRect().top <= line || atEnd) selected = item;
    }
    if (selected === current) return;
    for (const {link} of items) {
      link.classList.toggle("chip-active", link === selected.link);
      if (link === selected.link) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
    revealControl(nav, selected.link, !current);
    current = selected;
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(update);
  }
  function measure() {
    const height = topbar?.offsetHeight || 0;
    offset = height + nav.offsetHeight + 12;
    nav.style.setProperty("--world-top", height + "px");
    nav.parentElement.style.setProperty("--world-offset", offset + "px");
    schedule();
  }
  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(measure);
    if (topbar) observer.observe(topbar);
    observer.observe(nav);
    observer.observe(nav.parentElement);
  }
  window.addEventListener("scroll", schedule, {passive: true});
  window.addEventListener("resize", measure);
  window.addEventListener("pageshow", measure);
  measure();
}
setupWorldNavigation();

// The profile currently supplies the category and source as one metadata line.
// Keep unrecognised entries (including limited editions) visible under All.
function setupCollection() {
  const grid = document.querySelector("#world-wardrobe .item-grid");
  if (!grid) return;
  const categories = new Map([
    ["Зачіска", ["hair", "Hair", "M5 19Q2 15 4 9C5 1 18 1 20 9Q22 15 19 19M4 12Q11 11 13 6Q15 11 20 12M8 15Q12 23 16 15"]],
    ["Верхній одяг", ["tops", "Tops", "M8 4L3 6L1 12L6 14L7 11V21H17V11L18 14L23 12L21 6L16 4C16 9 8 9 8 4Z"]],
    ["Низ", ["bottoms", "Bottoms", "M6 3H18L20 21H14L12 11L10 21H4ZM6 7H18"]],
    ["Взуття", ["shoes", "Shoes", "M3 8L7 10Q10 11 12 7L16 12L21 14Q23 15 22 19H3ZM3 16H22M14 10L12 12"]],
    ["Аксесуар", ["extras", "Accessories", "M2 10H10V13A4 4 0 0 1 2 13ZM14 10H22V13A4 4 0 0 1 14 13ZM10 12H14"]],
    ["Кімната / сцена", ["rooms", "Rooms", "M3 11L12 3L21 11V21H3ZM9 21V14H15V21"]]
  ]);
  const cards = Array.from(grid.querySelectorAll(".item-card"));
  const counts = new Map();
  const uk = document.documentElement.lang === "uk";
  for (const card of cards) {
    const meta = card.querySelector(".muted");
    if (!meta) continue;
    const [label, source] = meta.textContent.split(" · ");
    const type = categories.get(label);
    if (!type || !source) continue;
    const [id, english, path] = type;
    counts.set(id, (counts.get(id) || 0) + 1);
    card.dataset.collection = id;
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("viewBox", "0 0 24 24");
    icon.setAttribute("aria-hidden", "true");
    const line = document.createElementNS(icon.namespaceURI, "path");
    line.setAttribute("d", path);
    icon.append(line);
    card.prepend(icon);
    const origin = source === "starter" ? T.baseItem : source;
    meta.textContent = (uk ? label : english) + " · " + origin;
  }
  const stats = grid.parentElement.querySelector(":scope > h2 + p.muted");
  if (stats) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = stats.previousElementSibling.textContent;
    stats.previousElementSibling.replaceWith(details);
    details.append(summary, stats);
  }
  if (!counts.size || cards.length < 2) return;
  const row = document.createElement("div");
  row.className = "collection-filter";
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", T.filterLooks);
  function addFilter(id, name, count) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name + " · " + count;
    button.setAttribute("aria-pressed", String(!id));
    button.addEventListener("click", () => {
      for (const other of row.children) other.setAttribute("aria-pressed", String(other === button));
      for (const card of cards) card.hidden = !!id && card.dataset.collection !== id;
      revealControl(row, button);
    });
    row.append(button);
  }
  addFilter("", T.allItems, cards.length);
  for (const [label, [id, english]] of categories) {
    const shortLabel = {tops:"Верх", rooms:"Кімнати", extras:"Аксесуари"}[id] || label;
    if (counts.has(id)) addFilter(id, uk ? shortLabel : english, counts.get(id));
  }
  grid.before(row);
}
setupCollection();


// Назви беремо з перекладених легенд. Без JS усі поля лишаються на сторінці.
function setupWardrobe(wardrobe) {
  const controls = wardrobe.querySelector(".wardrobe-controls");
  const stage = wardrobe.querySelector(".wardrobe-stage");
  if (!controls || !stage || wardrobe.querySelector(".wardrobe-picker")) return;
  const sections = new Map();
  const pairs = { hair_color: "hair_style", top_color: "top", bottom_color: "bottoms",
    shoe_color: "shoes", accessory_color: "accessory" };
  for (const group of controls.querySelectorAll(".wardrobe-group")) {
    const field = group.querySelector("[data-avatar-field]")?.dataset.avatarField;
    const key = pairs[field] || field || group.querySelector("input[id]")?.id || group;
    if (!sections.has(key)) sections.set(key, []);
    sections.get(key).push(group);
  }
  if (!sections.size) return;
  const picker = document.createElement("div");
  picker.className = "wardrobe-picker";
  const buttons = new Map();
  const uk = document.documentElement.lang === "uk";
  const short = uk ? {top:"Верх", bottoms:"Низ", shoes:"Взуття", scene:"Кімната", pose:"Поза"}
    : {top:"Tops", bottoms:"Bottoms", shoes:"Shoes", scene:"Room", pose:"Pose"};
  const quick = ["top", "bottoms", "shoes"];
  let more, selected, expanded = false;
  function layout() {
    if (!more) return;
    more.setAttribute("aria-expanded", String(expanded));
    more.textContent = expanded ? (uk ? "Згорнути" : "Less") : (uk ? "Ще" : "More");
    const visible = quick.includes(selected) ? quick : ["top", "bottoms", selected];
    for (const [key, button] of buttons) button.hidden = !expanded && !visible.includes(key);
  }
  const lastCategory = "orysa:wardrobe-category";
  const activate = (key, initial = false) => {
    for (const [name, fields] of sections) {
      fields.forEach(field => { field.hidden = name !== key; });
      buttons.get(name).setAttribute("aria-pressed", String(name === key));
    }
    selected = key;
    expanded = false;
    layout();
    if (!more) revealControl(picker, buttons.get(key), initial);
    else for (const field of sections.get(key)) {
      const choice = field.querySelector(".garment-strip .selected, .fabric-strip .selected");
      if (choice) revealControl(choice.parentElement, choice, true);
    }
    if (!initial && typeof key === "string") {
      if (location.hash === "#room" && key !== "scene") {
        history.replaceState(history.state, "", location.pathname + location.search);
      }
      try { sessionStorage.setItem(lastCategory, key); } catch {}
    }
  };
  for (const [key, fields] of sections) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = fields[0].querySelector("legend").textContent;
    if (typeof key === "string") button.dataset.avatarSection = key;
    buttons.set(key, button);
    button.addEventListener("click", () => activate(key));
    if (key === "top") picker.prepend(button);
    else picker.append(button);
  }
  if (sections.size > 3 && quick.every(key => buttons.has(key))) {
    picker.classList.add("compact-picker");
    for (const key of quick) picker.append(buttons.get(key));
    for (const [key, button] of buttons) {
      if (!quick.includes(key)) picker.append(button);
      button.textContent = short[key] || button.textContent;
    }
    more = document.createElement("button");
    more.type = "button";
    more.className = "wardrobe-more";
    more.addEventListener("click", () => {
      expanded = !expanded;
      layout();
      if (expanded) picker.children[quick.length].focus({preventScroll:true});
    });
    picker.append(more);
    for (const button of controls.querySelectorAll('[data-locked="1"]')) {
      const label = button.textContent.trim();
      button.setAttribute("aria-label", label);
      button.textContent = label.replace(/\s*\((?:замкнено|locked)\)$/i, "");
      button.insertAdjacentHTML("beforeend", '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="10" width="14" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>');
    }
  }
  controls.prepend(picker);
  picker.addEventListener("keydown", event => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key) ||
        event.altKey || event.ctrlKey || event.metaKey) return;
    const order = Array.from(picker.children).filter(button => !button.hidden);
    const dir = getComputedStyle(picker).direction === "rtl" ? -1 : 1;
    const index = order.indexOf(event.target);
    const step = event.key === "ArrowRight" ? dir : -dir;
    const next = event.key === "Home" ? order[0] : event.key === "End" ? order.at(-1)
      : order[(index + step + order.length) % order.length];
    event.preventDefault();
    next.focus({preventScroll: true});
    if (!expanded && next !== more) next.click();
  });
  let initial = sections.has("top") ? "top" : sections.keys().next().value;
  try {
    const saved = sessionStorage.getItem(lastCategory);
    if (sections.has(saved)) initial = saved;
  } catch {}
  // A profile shortcut opens the room without replacing the last clothing tab.
  if (location.hash === "#room" && sections.has("scene")) initial = "scene";
  activate(initial, true);
  const tools = document.createElement("div");
  tools.className = "wardrobe-exports";
  for (const element of stage.querySelectorAll(".wardrobe-tools, #look-video-box, #avatar-gltf")) {
    tools.append(element);
  }
  if (tools.childElementCount) wardrobe.append(tools);
  const heading = wardrobe.previousElementSibling;
  const save = stage.querySelector("#avatar-save");
  if (!more || !heading?.matches("h1") || !save) return;
  wardrobe.classList.add("avatar-studio");
  const rooms = sections.get("scene")?.[0].querySelector(".wardrobe-options");
  if (rooms) setupRoomChoices(rooms, uk);
  const bar = document.createElement("div");
  bar.className = "studio-heading";
  heading.classList.remove("visually-hidden");
  save.textContent = uk ? "Зберегти" : "Save";
  bar.append(heading, save);
  stage.prepend(bar);
  for (const field of quick) {
    const row = sections.get(field)[0].querySelector(".wardrobe-options");
    row.classList.add("garment-strip");
    for (const btn of row.querySelectorAll("button")) addGarmentPicture(btn, btn.dataset.avatarValue);
  }
  const garments = [...controls.querySelectorAll('.garment-strip button[data-locked="0"]')]
    .filter(el => el.querySelector(".garment-photo"));
  if (garments.length && typeof HTMLDialogElement !== "undefined") {
    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "btn btn-secondary showroom-open";
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.textContent = uk ? "Мої речі" : "My items";
    trigger.onclick = async () => {
      trigger.disabled = true;
      try {
        const {openShowroom} = await import(versioned("/static/showroom.js"));
        openShowroom({trigger, garments, draft:{...editorConfig}, uk, load3D:loadAvatarChunks,
          field:quick.includes(selected) ? selected : "top",
          choose:button => {
            activate(button.dataset.avatarField);
            button.click();
            revealControl(button.parentElement, button, true);
          }});
      } catch {
        showToast(uk ? "Не вдалося відкрити речі. Спробуйте ще раз." : "Items unavailable. Try again.");
      } finally {
        trigger.disabled = false;
      }
    };
    stage.append(trigger);
  }
  for (const button of controls.querySelectorAll(".swatch")) {
    button.parentElement.classList.add("fabric-strip");
    const hex = button.dataset.swatch;
    if (hex && /^#[0-9a-f]{6}$/i.test(hex)) {
      const [r,g,b] = hex.slice(1).match(/../g).map(value => parseInt(value,16));
      button.style.color = r*.299 + g*.587 + b*.114 > 152 ? "#19132c" : "#fff";
    }
  }
  const palette = controls.querySelector('[data-avatar-field="top_color"]')?.parentElement;
  if (palette) {
    for (const hex of ["#7b5cd6","#8a8f98","#22252a","#ffffff"]) {
      const swatch = palette.querySelector('[data-swatch="' + hex + '"]');
      if (swatch) palette.prepend(swatch);
    }
  }
  activate(initial, true);
  setupWardrobeStrips(controls);
  const actions = tools.querySelector(".wardrobe-tools");
  if (actions) {
    const links = document.createElement("nav");
    links.className = "studio-links";
    links.setAttribute("aria-label", uk ? "Інструменти образу" : "Look tools");
    links.append(...actions.querySelectorAll("a.tool-btn"));
    for (const link of links.children) {
      const short = {
        "/looks": uk ? "Образи" : "Looks",
        "/tryon": uk ? "Примірка" : "Try on",
        "/photo3d": uk ? "З фото" : "From photo"
      }[link.pathname];
      const label = link.querySelector("span");
      if (!short || !label) continue;
      link.setAttribute("aria-label", label.textContent);
      link.dataset.short = short;
    }
    tools.prepend(links);
  }
}

// Browsing a strip should not apply new clothes or move the page vertically.
function setupWardrobeStrips(controls) {
  const resize = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(entries => {
    for (const {target: row, contentRect} of entries) {
      if (!contentRect.width) continue;
      const choice = row.querySelector("button:focus-visible") || row.querySelector('[aria-pressed="true"]');
      if (choice) revealControl(row, choice, true);
    }
  });
  for (const row of controls.querySelectorAll(".garment-strip, .fabric-strip")) {
    resize?.observe(row);
    row.addEventListener("focusin", event => {
      if (event.target.matches("button:focus-visible")) revealControl(row, event.target, true);
    });
    row.addEventListener("click", event => {
      const choice = event.target.closest("button");
      if (choice) revealControl(row, choice);
    });
    row.addEventListener("keydown", event => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      const choices = Array.from(row.querySelectorAll("button:not(:disabled):not([hidden])"));
      const index = choices.indexOf(event.target);
      if (index < 0) return;
      const step = getComputedStyle(row).direction === "rtl" ? -1 : 1;
      const next = {Home: 0, End: choices.length - 1,
        ArrowLeft: index - step, ArrowRight: index + step}[event.key];
      if (!Number.isInteger(next)) return;
      event.preventDefault();
      const choice = choices[(next + choices.length) % choices.length];
      choice.focus({preventScroll: true});
      revealControl(row, choice, true);
    });
  }
}

function setupRoomChoices(rooms, uk) {
  const locked = rooms.querySelectorAll('[data-locked="1"]:not(.selected)');
  if (!locked.length || !rooms.querySelector('[data-locked="0"]')) return;
  const details = document.createElement("details");
  details.className = "room-catalog";
  const summary = document.createElement("summary");
  summary.textContent = (uk ? "Замкнені кімнати" : "Locked rooms") + " (" + locked.length + ")";
  const list = document.createElement("div");
  list.className = "wardrobe-options room-choices";
  list.append(...locked);
  details.append(summary, list);
  rooms.classList.add("room-choices");
  rooms.after(details);
}

// Keep the draft and its saved inventory independent of the local preview.
function addJacketImport(anchor) {
  const uk = document.documentElement.lang === "uk";
  const file = document.createElement("input");
  file.type = "file";
  file.accept = ".glb";
  file.hidden = true;
  file.id = "wardrobe-jacket-file";
  const choose = document.createElement("button");
  choose.type = "button";
  choose.className = "btn btn-secondary btn-block";
  choose.id = "wardrobe-jacket";
  choose.textContent = uk ? "Приміряти куртку · GLB" : "Try on a jacket · GLB";
  const feedback = document.createElement("p");
  feedback.setAttribute("role", "status");
  feedback.className = "muted";
  feedback.hidden = true;
  anchor.before(choose, file, feedback);
  choose.onclick = () => file.click();
  file.onchange = async () => {
    const next = file.files[0];
    file.value = "";
    if (!next || choose.disabled) return;
    feedback.hidden = false;
    if (!validStudioFile(next)) {
      feedback.textContent = T.studioInvalid;
      return;
    }
    choose.disabled = true;
    feedback.textContent = T.studioLoading;
    let bytes;
    try {
      bytes = await next.arrayBuffer();
    } catch {
      feedback.textContent = T.itemFailed;
      return;
    } finally {
      choose.disabled = false;
    }
    feedback.hidden = true;
    openLook(choose, uk ? "Куртка TripoSR" : "TripoSR jacket", uk, null, bytes, {...editorConfig});
  };
}

function validStudioFile(file) {
  return /\.glb$/i.test(file.name) && file.size > 0 && file.size <= 8 * 1024 * 1024;
}

function bindWardrobeEditor() {
  if (!editorViewer || !editorConfig || bindWardrobeEditor.bound) return;
  bindWardrobeEditor.bound = true;
  const wardrobe = document.querySelector(".wardrobe");
  const editorCanvas = wardrobe?.querySelector("canvas[data-avatar-editor]");
  function describeOutfit() {
    if (!editorCanvas) return;
    const parts = [];
    for (const field of ["hair_style", "top", "bottoms", "shoes", "accessory", "pose", "scene"]) {
      const choice = wardrobe.querySelector(`[data-avatar-field="${field}"][aria-pressed="true"]`);
      if (!choice || choice.dataset.avatarValue === "none") continue;
      const category = choice.closest("fieldset")?.querySelector("legend")?.textContent.trim();
      const value = choice.textContent.trim();
      if (category && value) parts.push(category + ": " + value);
    }
    if (!parts.length) return;
    const title = document.documentElement.lang === "uk" ? "3D-аватар" : "3D avatar";
    editorCanvas.setAttribute("aria-label", title + ". " + parts.join(". "));
    // The server fallback repeats the saved outfit, even after a draft changes.
    const fallback = wardrobe.querySelector(".wardrobe-stage > p.visually-hidden");
    if (fallback) fallback.hidden = true;
  }
  const fitLink = wardrobe?.querySelector('[data-testid="tryon-link"]');
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const buildSlider = document.getElementById("avatar-build");
  let baseline = {...editorConfig};
  let previous = JSON.parse(editorCanvas.dataset.avatarPrevious);
  let preferred;
  function updateFitLink(field) {
    if (!fitLink) return;
    const {accessory, accessory_color, top, top_color, shoes, shoe_color} = editorConfig;
    const items = {
      accessory: ["glasses","sunglasses","cap","headphones"].includes(accessory) && [accessory, accessory_color],
      top: ["hoodie","jacket"].includes(top) && [top, top_color],
      shoes: shoes === "sneakers" && [shoes, shoe_color]
    };
    const key = {shoe_color:"shoes", top_color:"top", accessory_color:"accessory"}[field] || field;
    if (Object.hasOwn(items, key)) preferred = key;
    const choice = items[preferred] || items.accessory || items.top;
    fitLink.hash = choice ? new URLSearchParams({item:choice[0], color:choice[1]}).toString() : "";
  }
  // Keep only edits on this history entry. A fresh visit always uses the saved avatar.
  function takeDraft() {
    if (!history.state?.wardrobeReturn) return;
    const {wardrobeReturn, ...rest} = history.state;
    try { history.replaceState(rest, ""); } catch { /* Restricted history. */ }
    return wardrobeReturn;
  }
  if (profile && fitLink) {
    const draft = takeDraft();
    if (draft?.profile === profile && performance.getEntriesByType("navigation")[0]?.type === "back_forward") {
      for (const btn of wardrobe.querySelectorAll("[data-avatar-field]")) {
        const {avatarField:key, avatarValue:value, locked} = btn.dataset;
        const change = draft.edits[key];
        if (!change || change[0] !== baseline[key] || change[1] !== value || locked === "1") continue;
        editorConfig[key] = value;
        for (const option of btn.parentElement.querySelectorAll("[data-avatar-field]")) {
          option.classList.toggle("selected", option === btn);
          option.setAttribute("aria-pressed", String(option === btn));
        }
      }
      const build = draft.edits.build;
      if (buildSlider && build && build[0] === baseline.build && Number.isFinite(build[1])) {
        buildSlider.value = build[1];
        editorConfig.build = buildSlider.valueAsNumber;
      }
      preferred = draft.preferred;
      if (Object.keys(baseline).some(key => baseline[key] !== editorConfig[key])) {
        document.getElementById("avatar-status").textContent = T.unsaved;
      }
    }
    window.addEventListener("pageshow", event => { if (event.persisted) takeDraft(); });
    fitLink.addEventListener("click", event => {
      if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      const edits = {};
      for (const key of Object.keys(baseline)) {
        if (baseline[key] !== editorConfig[key]) edits[key] = [baseline[key], editorConfig[key]];
      }
      const wardrobeReturn = {profile, edits, preferred};
      try { history.replaceState({...history.state, wardrobeReturn}, ""); } catch { /* Native back still works. */ }
    });
  }
  if (wardrobe) setupWardrobe(wardrobe);
  describeOutfit();
  updateFitLink();
  document.querySelectorAll("[data-avatar-field]").forEach((button) => {
    button.addEventListener("click", () => {
      const status = document.getElementById("avatar-status");
      if (button.dataset.locked === "1") {
        if (status) {
          const open=document.createElement("a");
          open.href="/shop?piece="+encodeURIComponent(button.dataset.avatarValue);
          open.textContent=document.documentElement.lang==="uk"?"Знайти в магазині":"Find in shop";
          status.replaceChildren(open);
        }
        return;
      }
      const field = button.dataset.avatarField;
      editorConfig[field] = button.dataset.avatarValue;
      const coat = field === "top" && studioCoats.find(c => c[0]===editorConfig.top);
      if (coat) {
        editorConfig.top_color = coat[3];
        for (const choice of document.querySelectorAll('[data-avatar-field="top_color"]')) {
          const on = choice.dataset.avatarValue === coat[3];
          choice.classList.toggle('selected',on);
          choice.setAttribute('aria-pressed',String(on));
        }
      }
      updateFitLink(field);
      document.querySelectorAll(`[data-avatar-field="${field}"]`)
        .forEach((b) => {
          b.classList.toggle("selected", b === button);
          b.setAttribute("aria-pressed", b === button ? "true" : "false");
        });
      describeOutfit();
      editorViewer.setConfig({ ...editorConfig });
      if (status) status.textContent = T.unsaved;
    });
  });
  /* Статура (people-body P0): нейтральний слайдер 0.9–1.1, без
     числових підписів і без ваги/зросту — лише пропорція торса. */
  if (buildSlider) {
    buildSlider.addEventListener("input", () => {
      editorConfig.build = Math.min(1.1, Math.max(0.9,
        parseFloat(buildSlider.value) || 1));
      editorViewer.setConfig({ ...editorConfig });
      const status = document.getElementById("avatar-status");
      if (status) status.textContent = T.unsaved;
    });
  }
  const gltfButton = document.getElementById("avatar-gltf");
  if (gltfButton) {
    addJacketImport(gltfButton);
    gltfButton.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(avatarToGltf(editorConfig))],
                            { type: "model/gltf+json" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "orysa-avatar.gltf";
      link.click();
      URL.revokeObjectURL(link.href);
    });
  }
  const posterButton = document.getElementById("avatar-poster");
  if (posterButton) {
    posterButton.addEventListener("click", () => {
      // Фотосесія аватара: вертикальний постер 1080×1920 для інших
      // мереж — світанковий фон, людина по центру, маленьке кільце
      // образу. Все на пристрої, нічого не надсилається.
      const status = document.getElementById("avatar-status");
      const source = document.querySelector("canvas[data-avatar-editor]");
      if (!source) return;
      if (editorViewer && editorViewer.renderer && editorViewer.scene) {
        editorViewer.renderer.render(editorViewer.scene,
                                     editorViewer.camera);
      }
      const out = document.createElement("canvas");
      out.width = 1080; out.height = 1920;
      const ctx = out.getContext("2d");
      const grad = ctx.createLinearGradient(0, 0, 0, 1920);
      grad.addColorStop(0, "#241b3a");
      grad.addColorStop(0.55, "#4a2b4d");
      grad.addColorStop(1, "#12101A");
      ctx.fillStyle = grad; ctx.fillRect(0, 0, 1080, 1920);
      const glow = ctx.createRadialGradient(540, 760, 60, 540, 760, 720);
      glow.addColorStop(0, "rgba(255,158,122,0.55)");
      glow.addColorStop(1, "rgba(255,158,122,0)");
      ctx.fillStyle = glow; ctx.fillRect(0, 0, 1080, 1920);
      const scale = Math.min(980 / source.width, 1500 / source.height);
      const w = source.width * scale, h = source.height * scale;
      try {
        ctx.drawImage(source, (1080 - w) / 2, 190 + (1500 - h) / 2, w, h);
      } catch (e) { /* постер лишиться фоном із кільцем */ }
      ctx.strokeStyle = "#FF9E7A"; ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.arc(540, 1760, 54, Math.PI * 0.25, Math.PI * 1.95);
      ctx.stroke();
      ctx.fillStyle = "#FF9E7A";
      ctx.beginPath(); ctx.arc(540 + 54 * Math.cos(Math.PI * 0.12),
        1760 + 54 * Math.sin(Math.PI * 0.12), 13, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FAF6F0";
      ctx.font = "600 64px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("orysa", 540, 1888);
      out.toBlob((blob) => {
        if (!blob) return;
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "orysa-look-poster.png";
        link.click();
        URL.revokeObjectURL(link.href);
        if (status) status.textContent = T.posterSaved;
      }, "image/png");
    });
  }
  const lookVideoButton = document.getElementById("look-video");
  if (lookVideoButton) {
    let lookVideoBlob = null;
    lookVideoButton.addEventListener("click", () => {
      // Відео образу: 5 секунд вертикального відео — світанковий фон,
      // людина обертається на 360°. Запис лише на пристрої
      // (canvas.captureStream + MediaRecorder); публікація — окремий
      // свідомий дотик користувача.
      const status = document.getElementById("avatar-status");
      const source = document.querySelector("canvas[data-avatar-editor]");
      if (!source || !source.captureStream ||
          typeof MediaRecorder === "undefined") {
        if (status) status.textContent =
          T.noVideoRecord;
        return;
      }
      const out = document.createElement("canvas");
      out.width = 720; out.height = 1280;
      const ctx = out.getContext("2d");
      const mime = ["video/webm;codecs=vp9", "video/webm;codecs=vp8",
                    "video/webm", "video/mp4"]
        .find((m) => MediaRecorder.isTypeSupported(m));
      if (!mime) {
        if (status) status.textContent =
          T.noVideoSupport;
        return;
      }
      const stream = out.captureStream(30);
      const recorder = new MediaRecorder(stream,
        { mimeType: mime, videoBitsPerSecond: 2500000 });
      const chunks = [];
      recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
      const reduced = typeof matchMedia === "function" &&
    matchMedia("(prefers-reduced-motion: reduce)").matches;
      const duration = reduced ? 3000 : 5000;
      const started = performance.now();
      lookVideoButton.disabled = true;
      if (status) status.textContent = T.recordingLook;
      if (editorViewer && editorViewer.spin) editorViewer.spin(duration - 600);
      function drawFrame(now) {
        const grad = ctx.createLinearGradient(0, 0, 0, 1280);
        grad.addColorStop(0, "#241b3a");
        grad.addColorStop(0.55, "#4a2b4d");
        grad.addColorStop(1, "#12101A");
        ctx.fillStyle = grad; ctx.fillRect(0, 0, 720, 1280);
        const glow = ctx.createRadialGradient(360, 520, 40, 360, 520, 520);
        glow.addColorStop(0, "rgba(255,158,122,0.55)");
        glow.addColorStop(1, "rgba(255,158,122,0)");
        ctx.fillStyle = glow; ctx.fillRect(0, 0, 720, 1280);
        if (editorViewer && editorViewer.renderer && editorViewer.scene) {
          editorViewer.renderer.render(editorViewer.scene,
                                       editorViewer.camera);
        }
        const scale = Math.min(660 / source.width, 1020 / source.height);
        const w = source.width * scale, h = source.height * scale;
        try {
          ctx.drawImage(source, (720 - w) / 2, 90 + (1020 - h) / 2, w, h);
        } catch (e) { /* кадр лишиться фоном із кільцем */ }
        ctx.strokeStyle = "#FF9E7A"; ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.arc(360, 1170, 38, Math.PI * 0.25, Math.PI * 1.95);
        ctx.stroke();
        ctx.fillStyle = "#FAF6F0";
        ctx.font = "600 44px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("orysa", 360, 1252);
        if (now - started < duration) requestAnimationFrame(drawFrame);
        else recorder.stop();
      }
      recorder.onstop = () => {
        lookVideoBlob = new Blob(chunks, { type: mime.split(";")[0] });
        const url = URL.createObjectURL(lookVideoBlob);
        const box = document.getElementById("look-video-box");
        const preview = document.getElementById("look-video-preview");
        const download = document.getElementById("look-video-download");
        if (preview) preview.src = url;
        if (download) {
          download.href = url;
          download.download = mime.startsWith("video/mp4")
            ? "orysa-look.mp4" : "orysa-look.webm";
        }
        if (box) box.hidden = false;
        lookVideoButton.disabled = false;
        if (status) status.textContent =
          T.lookReady;
      };
      recorder.start(250);
      requestAnimationFrame(drawFrame);
    });
    const publishButton = document.getElementById("look-video-publish");
    if (publishButton) {
      publishButton.addEventListener("click", async () => {
        const status = document.getElementById("avatar-status");
        if (!lookVideoBlob) return;
        publishButton.disabled = true;
        try {
          const form = new FormData();
          const ext = lookVideoBlob.type === "video/mp4" ? "mp4" : "webm";
          form.append("image", lookVideoBlob, `orysa-look.${ext}`);
          form.append("body", T.lookBody);
          form.append("image_alt", T.lookAlt);
          const meta = document.querySelector('meta[name="csrf-token"]');
          if (meta) form.append("csrf_token", meta.content);
          const response = await fetch("/posts", {
            method: "POST", body: form,
            headers: { Accept: "application/json" },
          });
          if (!response.ok) throw new Error(String(response.status));
          if (status) status.textContent = T.lookPublished;
        } catch (e) {
          if (status) status.textContent =
            T.lookPublishFailed;
        } finally {
          publishButton.disabled = false;
        }
      });
    }
  }
  const saveButton = document.getElementById("avatar-save");
  if (saveButton) {
    saveButton.addEventListener("click", async () => {
      const status = document.getElementById("avatar-status");
      saveButton.disabled = true;
      try {
        const submitted = { ...editorConfig };
        const result = await postJson("/avatar/save", { avatar: submitted, previous });
        previous = result.avatar;
        baseline = submitted;
        const changed = Object.keys(editorConfig).some(key => editorConfig[key] !== submitted[key]);
        if (status) status.textContent = changed ? T.unsaved : T.avatarSaved;
      } catch (e) {
        if (status) status.textContent = T.saveFailed + e.message;
      } finally {
        saveButton.disabled = false;
      }
    });
  }
}

/* Відкриття нагородного ящика */
const crateForm = document.getElementById("crate-open-form");
if (crateForm) {
  crateForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = document.getElementById("crate-open");
    const result = document.getElementById("crate-result");
    const emoji = document.querySelector(".crate-visual");
    button.disabled = true;
    if (emoji) emoji.classList.add("crate-shaking");
    try {
      const data = await postJson("/crates/open");
      const reward = data.reward;
      if (emoji) {
        emoji.classList.remove("crate-shaking");
        emoji.classList.add("crate-opened");
      }
      if (result) {
        const rarity = ["common", "rare", "epic", "legendary", "mythic"]
          .includes(reward.rarity) ? reward.rarity : "common";
        result.innerHTML =
          T.crateOpened + `<strong></strong> ` +
          `<span class="rarity-tag rarity-${rarity}"></span> ` +
          `<a href="/me?tab=wardrobe">${T.crateWear}</a>`;
        result.querySelector("strong").textContent = reward.label;
        result.querySelector(".rarity-tag").textContent = reward.rarity_label;
        result.classList.add("crate-reveal");
      }
      setTimeout(() => window.location.reload(), 2600);
    } catch (e) {
      if (emoji) emoji.classList.remove("crate-shaking");
      if (result) result.textContent = e.message;
      button.disabled = false;
    }
  });
}

/* Нагадування про час у застосунку (налаштування користувача) */
const reminderMeta = document.querySelector('meta[name="time-reminder"]');
if (reminderMeta) {
  const minutes = parseInt(reminderMeta.getAttribute("content"), 10);
  if (minutes > 0) {
    setTimeout(() => {
      const toast = document.createElement("div");
      toast.className = "time-toast";
      toast.setAttribute("role", "status");
      toast.textContent =
        T.timeReminder(minutes);
      const close = document.createElement("button");
      close.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
      close.setAttribute("aria-label", T.close);
      close.addEventListener("click", () => toast.remove());
      toast.appendChild(close);
      document.body.appendChild(toast);
    }, minutes * 60 * 1000);
  }
}

/* PWA: офлайн-оболонка */
// Native clients provide recovery and back navigation. The marker is for UX only.
const orysaNativeShell = /\bOrysa(?:IOS|Android)\/\d+/.test(navigator.userAgent || "");
if (!orysaNativeShell && "serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}

/* Keep a still over the decoder until a real frame is ready. This does
   not start playback, seek the video, or issue a second video request. */
const feedPosterImages = new WeakMap();
const feedHandoffs = new WeakSet();
window.orysaHoldPoster = function (video) {
  if (feedHandoffs.has(video) || !video.parentElement) return;
  feedHandoffs.add(video);
  const watch = video.hasAttribute("data-autoplay-video");
  const curtain = document.createElement("span");
  curtain.className = "media-curtain";
  curtain.setAttribute("aria-hidden", "true");
  video.after(curtain);
  const scope = new AbortController();
  const opts = {signal:scope.signal};
  let frame, revealTimer, started, sampled = -1;
  function attach() {
    const src = video.poster || video.dataset.watchPoster;
    if (!src) return;
    const url = new URL(src, document.baseURI).href;
    const image = feedPosterImages.get(video) || new Image();
    feedPosterImages.delete(video);
    image.alt = "";
    image.draggable = false;
    image.decoding = "async";
    const paint = () => {
      if (!image.naturalWidth || scope.signal.aborted || image.src !== url ||
          src !== (video.poster || video.dataset.watchPoster)) return;
      try { if (blankVideoCover(image)) return; } catch { /* Keep a protected still. */ }
      curtain.replaceChildren(image);
    };
    if (image.src !== url) image.src = url;
    if (image.complete) paint();
    else image.addEventListener("load",paint,{...opts,once:true});
  }
  function reveal() {
    if (scope.signal.aborted) return;
    scope.abort();
    if (frame != null) video.cancelVideoFrameCallback?.(frame);
    clearTimeout(revealTimer);
    curtain.classList.add("media-revealed");
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) curtain.remove();
    else setTimeout(() => curtain.remove(), 200);
  }
  function inspect() {
    if (!video.isConnected) return reveal();
    if (video.readyState < 2 || video.seeking || video.currentTime + .04 < (Number(video.dataset.trimStart) || 0)) return;
    // Sample at most ten tiny thumbnails per second, and only at startup.
    if (Math.abs(video.currentTime - sampled) < .1) return;
    sampled = video.currentTime;
    try { if (blankVideoCover(video)) return; } catch { /* Tainted canvas: trust the decoder. */ }
    reveal();
  }
  function presented() {
    frame = null;
    inspect();
    if (!scope.signal.aborted && !video.paused) frame = video.requestVideoFrameCallback(presented);
  }
  function playing() {
    started = true;
    // A deliberately dark opening must not leave a permanent overlay.
    clearTimeout(revealTimer);
    revealTimer = setTimeout(reveal, 2100);
    if (video.requestVideoFrameCallback && frame == null) frame = video.requestVideoFrameCallback(presented);
    else if (!video.requestVideoFrameCallback) requestAnimationFrame(inspect);
  }
  attach();
  video.addEventListener("playing",playing,opts);
  video.addEventListener("timeupdate", () => { if (started) inspect(); },opts);
  video.addEventListener("seeked", () => { if (started || video.currentTime > 0) inspect(); },opts);
  video.addEventListener("pause", () => {
    clearTimeout(revealTimer);
    if (!watch || (started && video.readyState >= 2)) reveal();
  },opts);
  video.addEventListener("error", () => { if (!watch) reveal(); },opts);
  if (!video.paused && video.readyState >= 3) playing();
};

/* HLS: нативна підтримка (Safari/iOS) — плейлист, інші — MP4 як є. */
(() => {
  // Плейлист тягнемо лише біля екрана: 10-20 HLS-запитів на старті
  // Watch/стрічки — трафік і декодери в нікуди.
  const lightweight = (video) => {
    const connection = navigator.connection;
    const limited = connection?.saveData || /2g|3g/.test(connection?.effectiveType || "") ||
      (connection?.downlink > 0 && connection.downlink < 1.5);
    return limited && video.hasAttribute("data-autoplay-video") && video.dataset.lowSrc;
  };
  const attach = (video) => {
    const alternate = lightweight(video) ||
      (video.canPlayType("application/vnd.apple.mpegurl") && video.dataset.hls);
    if (!alternate || !video.paused || video.played.length) return;
    const fallback = video.getAttribute("src");
    let requested = false;
    const signals = new AbortController();
    video.addEventListener("play", () => { requested = true; }, {signal:signals.signal});
    video.addEventListener("pause", () => { if (!video.error) requested = false; }, {signal:signals.signal});
    video.addEventListener("error", () => {
      signals.abort();
      if (!fallback || video.getAttribute("src") !== alternate) return;
      const resume = video.hasAttribute("data-autoplay-video") && requested && !document.hidden && video.isConnected;
      video.src = fallback;
      if (resume) video.play().catch(() => {});
    }, { once: true });
    video.src = alternate;
  };
  const io = ("IntersectionObserver" in window)
    ? new IntersectionObserver((entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) { io.unobserve(e.target); attach(e.target); }
        });
      }, { rootMargin: "300px" })
    : null;
  const observeHls = (root) => {
    (root || document).querySelectorAll("video[data-hls]:not([data-hls-bound])")
      .forEach((v) => {
        v.dataset.hlsBound = "1";
        // Choose a known small, local file before an autoplay observer can
        // start the original. preload=none still defers the network request.
        if (io && !lightweight(v)) io.observe(v); else attach(v);
      });
  };
  observeHls(document);
  window.__orysaObserveHls = observeHls;
})();

/* Відео: автоплей лише у зоні видимості, пауза поза нею.
   Поважаємо prefers-reduced-motion та економію трафіку (Save-Data). */
(() => {
  const motion = window.matchMedia?.("(prefers-reduced-motion: reduce)");
  const ratios = new Map();
  const playing = new Set();
  function syncPlayback() {
    const net = navigator.connection;
    const manual = motion?.matches || window.orysaFluidStill?.() || net?.saveData ||
      /^(slow-)?2g$/.test(net?.effectiveType || "") || (net?.downlink > 0 && net.downlink < .5);
    let best = null, bestRatio = .6, userPausedVisible = false;
    ratios.forEach((ratio, video) => {
      if (ratio >= .6 && video.dataset.userPaused) userPausedVisible = true;
      if (ratio >= bestRatio && !video.dataset.userPaused && (!manual || !video.paused)) {
        best = video;
        bestRatio = ratio;
      }
    });
    if (userPausedVisible || document.hidden) best = null;
    // Work only on active players, even after many pages of swiping.
    const pauseOthers = (selected) => {
      playing.forEach((video) => {
        if (video !== selected && !video.paused) {
          video.dataset.autoPaused = "1";
          video.pause();
        }
      });
    };
    pauseOthers(best);
    if (best?.paused && !manual) {
      playing.add(best);
      best.play().catch(() => { if (best.paused) playing.delete(best); });
    }
  }
  const observer = "IntersectionObserver" in window && new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio > 0) ratios.set(entry.target, entry.intersectionRatio);
      else ratios.delete(entry.target);
    }
    syncPlayback();
  }, {threshold: [0, .6, 1]});
  function bindProgress(video) {
    const slide = video.closest(".slide");
    if (!slide) return;
    const bar = document.createElement("span");
    bar.className = "watch-progress";
    bar.setAttribute("aria-hidden", "true");
    const fill = document.createElement("i");
    bar.append(fill);
    slide.append(bar);
    const start = Number(video.dataset.trimStart) || 0;
    const end = Number(video.dataset.trimEnd) || Infinity;
    function update() {
      const length = Math.min(video.duration, end) - start;
      const fraction = length > 0 ? (video.currentTime - start) / length : 0;
      fill.style.transform = "scaleX(" + Math.max(0, Math.min(1, fraction)) + ")";
    }
    video.addEventListener("timeupdate", update);
    video.addEventListener("durationchange", update);
    update();
  }
  let listening = false;
  function observeAutoplay(root) {
    const fresh = root.querySelectorAll("video[data-autoplay-video]:not([data-autoplay-bound])");
    if (!fresh.length) return;
    if (!listening) {
      document.addEventListener("visibilitychange", syncPlayback);
      window.addEventListener("pageshow", syncPlayback);
      navigator.connection?.addEventListener?.("change", syncPlayback);
      motion?.addEventListener?.("change", syncPlayback);
      listening = true;
    }
    fresh.forEach(video => {
      video.dataset.autoplayBound = "1";
      bindProgress(video);
      video.controls = true;
      video.addEventListener("pause", () => {
        playing.delete(video);
        if (video.dataset.autoPaused) delete video.dataset.autoPaused;
        else video.dataset.userPaused = "1";
      });
      video.addEventListener("play", () => {
        delete video.dataset.userPaused;
        playing.add(video);
      });
      if (observer) observer.observe(video);
    });
  }
  observeAutoplay(document);
  window.__orysaObserveAutoplay = observeAutoplay;
})();

// Web Push: керування підпискою з налаштувань
(function () {
  var button = document.getElementById("push-toggle");
  if (!button || !("serviceWorker" in navigator) || !("PushManager" in window)) return;
  var status = document.getElementById("push-status");
  function csrf() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }
  function urlBase64ToUint8Array(base64) {
    var padding = "=".repeat((4 - (base64.length % 4)) % 4);
    var raw = atob((base64 + padding).replace(/-/g, "+").replace(/_/g, "/"));
    var output = new Uint8Array(raw.length);
    for (var i = 0; i < raw.length; i++) output[i] = raw.charCodeAt(i);
    return output;
  }
  navigator.serviceWorker.ready.then(function (registration) {
    registration.pushManager.getSubscription().then(function (sub) {
      button.textContent = sub ? T.pushOff : T.pushOn;
    });
    var pushBusy = false;
    button.addEventListener("click", function () {
      if (pushBusy) return;
      pushBusy = true;
      registration.pushManager.getSubscription().then(function (sub) {
        if (sub) {
          fetch("/push/unsubscribe", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
            body: JSON.stringify({ endpoint: sub.endpoint }),
          }).then(function (r) {
            if (!r.ok) throw new Error(T.pushOff);
            return sub.unsubscribe();
          })
            .then(function () { button.textContent = T.pushOn; })
            .catch(function (err) {
              if (status) status.textContent = String(err.message || err);
            })
            .then(function () { pushBusy = false; });
          return;
        }
        fetch("/push/vapid-public-key").then(function (r) { return r.json(); })
          .then(function (data) {
            if (!data.public_key) throw new Error(T.pushNotConfigured);
            return registration.pushManager.subscribe({
              userVisibleOnly: true,
              applicationServerKey: urlBase64ToUint8Array(data.public_key),
            });
          })
          .then(function (sub) {
            return fetch("/push/subscribe", {
              method: "POST",
              headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
              body: JSON.stringify(sub.toJSON()),
            }).then(function (r) {
              if (!r.ok) return sub.unsubscribe().then(function () {
                throw new Error(T.pushOn);
              });
            });
          })
          .then(function () { button.textContent = T.pushOff; })
          .catch(function (err) {
            if (status) status.textContent = String(err.message || err);
          })
          .then(function () { pushBusy = false; });
      });
    });
  });
})();

// Голосові повідомлення: запис через MediaRecorder
// Bind the envelope to this File only. A picked file or new take can't inherit it.
const voiceWaves = new WeakMap();
(function () {
  var button = document.getElementById("voice-record");
  if (!button || !navigator.mediaDevices || !window.MediaRecorder) return;
  var form = button.closest("form");
  var fileInput = form.querySelector('input[type="file"][name="voice"]');
  var secondsInput = document.getElementById("voice-seconds");
  var recorder = null, attempt = 0;
  var micIcon = button.querySelector("svg");
  function showRecordButton() {
    delete button.dataset.failed;
    button.textContent = T.voiceStart;
    if (micIcon) button.prepend(micIcon);
  }
  showRecordButton();
  function watchVoiceLevels(stream, ready) {
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) return;
    let context, source, timer, meter;
    function dispose() {
      clearInterval(timer);
      meter?.remove();
      try { source?.disconnect(); } catch {}
      try { context?.close().catch(() => {}); } catch {}
    }
    try {
      const start = performance.now();
      context = new Context();
      source = context.createMediaStreamSource(stream);
      const analyser = context.createAnalyser();
      // Overlap consecutive windows so short UI stalls don't leave gaps.
      analyser.fftSize = 2 ** Math.ceil(Math.log2(context.sampleRate * .08));
      source.connect(analyser); // No destination, so no mic feedback.
      if (context.state === "suspended") context.resume().catch(() => {});
      const data = new Float32Array(analyser.fftSize);
      const windowMs = data.length * 1000 / context.sampleRate;
      // 10ms cells, bounded to the recorder limit. Store level + 1 to
      // distinguish measured silence from gaps caused by a suspended tab.
      const levels = new Uint8Array(12000);
      const elapsed = () => Math.min(levels.length, (performance.now() - start) / 10);
      function peak(from, to, unknown) {
        let value = 0;
        for (let i = Math.max(0, Math.floor(from)); i < Math.ceil(to); i++) {
          value = Math.max(value, levels[i] ? levels[i] - 1 : unknown);
        }
        return value;
      }
      meter = document.createElement("canvas");
      meter.className = "voice-mic-meter";
      meter.width = 576;
      meter.height = 84;
      meter.setAttribute("aria-hidden", "true");
      const pen = meter.getContext("2d");
      if (pen) {
        const gradient = pen.createLinearGradient(0, 0, meter.width, 0);
        gradient.addColorStop(0, "#9377fa");
        gradient.addColorStop(1, "#ff7ca9");
        pen.strokeStyle = gradient;
        pen.lineWidth = 7;
        pen.lineCap = "round";
      }
      const redraw = matchMedia("(prefers-reduced-motion: reduce)").matches ? 25 : 8;
      let lastDraw = -redraw, lastTime = 0, coverage = 0;
      let runningSince = context.currentTime;
      context.onstatechange = () => { runningSince = context.currentTime; };
      function sample() {
        const now = elapsed();
        if (context.state !== "running" || context.currentTime <= lastTime) return;
        lastTime = context.currentTime;
        analyser.getFloatTimeDomainData(data);
        let energy = 0;
        for (let i = 0; i < data.length; i++) energy += data[i] * data[i];
        const db = 10 * Math.log10(energy / data.length);
        const level = db < -48 ? 0 : Math.min(15, 1 + Math.floor((db + 48) / 3));
        const sampledMs = Math.min(windowMs, (lastTime - runningSince) * 1000);
        const from = Math.max(0, Math.ceil(now - sampledMs / 10));
        for (let i = from; i < Math.floor(now); i++) {
          if (!levels[i]) coverage++;
          levels[i] = Math.max(levels[i], level + 1);
        }
        if (!pen || now - lastDraw < redraw) return;
        lastDraw = now;
        if (!meter.isConnected) form.querySelector(".voice-progress")?.before(meter);
        pen.clearRect(0, 0, meter.width, meter.height);
        pen.beginPath();
        for (let i = 0; i < 48; i++) {
          const end = now - (47 - i) * 8;
          const height = 1 + 2.3 * peak(end - 8, end, 0);
          pen.moveTo(6 + i * 12, 42 - height);
          pen.lineTo(6 + i * 12, 42 + height);
        }
        pen.stroke();
      }
      timer = setInterval(() => {
        try { sample(); } catch { dispose(); }
      }, 25);
      return () => {
        const count = elapsed();
        dispose();
        // Unknown audio must never be sped up as a known pause.
        if (!count || coverage < count * .6) return;
        let wave = "";
        for (let i = 0; i < 48; i++) {
          wave += peak(i * count / 48, (i + 1) * count / 48, 1).toString(16);
        }
        ready(wave);
      };
    } catch { dispose(); } // Analysis is optional, keep the recorder running.
  }
  var voiceClock, voiceTick, stopMeter;
  function recordingTime(active) {
    clearInterval(voiceTick);
    button.toggleAttribute("data-recording",active);
    if (!active) {
      stopMeter?.();
      stopMeter = null;
      if (voiceClock) voiceClock.hidden = true;
      return;
    }
    if (!voiceClock) {
      voiceClock = document.createElement("span");
      voiceClock.className = "voice-clock";
      voiceClock.setAttribute("role","timer");
      button.after(voiceClock);
    }
    voiceClock.hidden = false;
    function render() {
      const seconds = Math.min(120, Math.max(0, Math.floor((Date.now()-startedAt)/1000)));
      voiceClock.textContent = Math.floor(seconds/60)+":"+String(seconds%60).padStart(2,"0")+" / 2:00";
      form.style.setProperty("--voice-progress", seconds / 120 * 100 + "%");
    }
    render();
    voiceTick = setInterval(render,1000);
  }
  function resetRecording() {
    recordingTime(false);
    attempt++;
    clearTimeout(maxTimer);
    if (recorder) {
      if (recorder.state === "recording") recorder.stop();
      recorder.stream.getTracks().forEach(function (track) { track.stop(); });
    }
    recorder = null;
    starting = stopping = false;
    chunks = [];
    showRecordButton();
  }
  form.addEventListener("cancelrecording", resetRecording);
  fileInput.addEventListener("change", function () {
    resetRecording();
    secondsInput.value = "0";
  });
  var starting = false;
  var stopping = false;
  var maxTimer = null;
  var chunks = [];
  var startedAt = 0, stoppedAt = 0;
  function finishRecording() {
    if (!recorder || recorder.state !== "recording") return;
    stoppedAt = Date.now();
    recordingTime(false);
    stopping = true;
    recorder.stop();
    // Release the mic even if the browser suspends the queued stop event.
    recorder.stream.getTracks().forEach(function (track) { track.stop(); });
  }
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) return;
    if (starting) resetRecording();
    else finishRecording();
  });
  button.addEventListener("click", function () {
    if (document.hidden) return;
    if (recorder && recorder.state === "recording") {
      finishRecording();
      return;
    }
    if (starting || stopping) return; // другий дотик — не другий мікрофон
    var mine = ++attempt;
    delete button.dataset.failed;
    starting = true;
    navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
      if (mine === attempt && document.hidden) resetRecording();
      if (mine !== attempt) {
        stream.getTracks().forEach(function (track) { track.stop(); });
        return;
      }
      starting = false;
      chunks = [];
      var rec, wave;
      try { rec = new MediaRecorder(stream); }
      catch (error) { stream.getTracks().forEach(function (track) { track.stop(); }); throw error; }
      recorder = rec;
      stoppedAt = 0;
      startedAt = Date.now();
      rec.ondataavailable = function (event) { if (mine === attempt) chunks.push(event.data); };
      rec.onerror = function () {
        if (mine !== attempt) return;
        attempt++;
        recordingTime(false);
        clearTimeout(maxTimer); maxTimer = null;
        stream.getTracks().forEach(function (track) { track.stop(); });
        if (recorder === rec) recorder = null;
        stopping = false;
        button.dataset.failed = "1";
        button.textContent = T.voiceNoMic;
        fileInput.dispatchEvent(new Event("recorderror"));
      };
      rec.onstop = function () {
        if (mine !== attempt) return;
        recordingTime(false);
        clearTimeout(maxTimer); maxTimer = null;
        stream.getTracks().forEach(function (track) { track.stop(); });
        var blob = new Blob(chunks, { type: rec.mimeType || chunks[0]?.type || "audio/webm" });
        if (!blob.size) {
          resetRecording();
          button.dataset.failed = "1";
          button.textContent = T.voiceNoMic;
          fileInput.dispatchEvent(new Event("recorderror"));
          return;
        }
        var ext = blob.type.indexOf("ogg") >= 0 ? "ogg"
          : blob.type.indexOf("mp4") >= 0 ? "m4a" : "webm";
        var file = new File([blob], "voice." + ext, { type: blob.type });
        var transfer = new DataTransfer();
        transfer.items.add(file);
        fileInput.files = transfer.files;
        if (wave) voiceWaves.set(fileInput.files[0], wave);
        if (secondsInput) {
          secondsInput.value = String(Math.round(((stoppedAt || Date.now()) - startedAt) / 1000));
        }
        fileInput.dispatchEvent(new Event("recordready"));
        button.textContent = T.voiceRecorded;
        if (recorder === rec) recorder = null;
        stopping = false;
      };
      for (const track of stream.getAudioTracks()) {
        track.addEventListener("ended", () => {
          if (mine === attempt && !stopping) finishRecording();
        }, {once:true});
      }
      rec.start();
      fileInput.value = "";
      fileInput.dispatchEvent(new Event("recordstart"));
      // Межа 2 хвилини: забутий запис не з'їдає мікрофон і трафік,
      // файл не впирається в серверний ліміт після довгого монологу.
      maxTimer = setTimeout(function () {
        if (mine === attempt) finishRecording();
      }, 120000);
      button.textContent = T.voiceStop;
      recordingTime(true);
      stopMeter = watchVoiceLevels(stream, value => { wave = value; });
    }).catch(function () {
      if (mine !== attempt) return;
      resetRecording();
      button.dataset.failed = "1";
      button.textContent = T.voiceNoMic;
      fileInput.dispatchEvent(new Event("recorderror"));
    });
  });
  // Закриття/перехід зі сторінки не лишає мікрофон увімкненим.
  window.addEventListener("pagehide", resetRecording);
})();

// Edition IDs aren't exposed by search. Only navigate within visible primary
// editions, never infer an ID or transfer an action between cards.
function editionLink(title, author) {
  if (!title || !/^@[a-z0-9_]{3,30}$/i.test(author)) return "/marketplace";
  return "/marketplace#" + new URLSearchParams({edition:title, author});
}

// The home rail exposes a coin price but no author. Ignore the icon and
// approximate fiat conversion, which are separate elements on the market.
function editionPrice(element) {
  if (!element) return "";
  return Array.from(element.childNodes).filter(node => node.nodeType === Node.TEXT_NODE)
    .map(node => node.textContent).join("").trim();
}
function setupFeedEditions() {
  const items = Array.from(document.querySelectorAll('.rail-item[href="/marketplace"]'));
  if (!items.length) return;
  for (const link of items) {
    const edition = link.querySelector("strong")?.textContent;
    const coins = editionPrice(link.lastElementChild);
    if (!edition || !/^\d+$/.test(coins)) continue;
    link.hash = new URLSearchParams({edition, coins}).toString();
    link.addEventListener("click", event => {
      if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
          event.shiftKey || event.altKey) return;
      const feedEdition = {hash:link.hash, index:items.indexOf(link), top:offsetInView(link)};
      try { history.replaceState({...history.state, feedEdition}, ""); } catch { /* Native back still works. */ }
    });
  }
  window.addEventListener("pageshow", event => {
    const {feedEdition, ...rest} = history.state || {};
    if (!feedEdition) return;
    try { history.replaceState(rest, ""); } catch { /* Read-only history. */ }
    if (!event.persisted && performance.getEntriesByType("navigation")[0]?.type !== "back_forward") return;
    const original = items[feedEdition.index];
    const target = original?.hash === feedEdition.hash ? original : items.find(a => a.hash === feedEdition.hash);
    if (!target) return;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      target.focus({preventScroll:true});
      window.scrollBy({top:offsetInView(target) - feedEdition.top, behavior:"instant"});
      target.scrollIntoView({block:"nearest", inline:"nearest", behavior:"instant"});
    }));
  });
}
setupFeedEditions();

function setupMarketCategories() {
  const tabs = document.querySelector(".market-tabs");
  if (!tabs || location.pathname !== "/marketplace") return;
  const links = [...tabs.querySelectorAll("a.chip")];
  const current = tabs.querySelector('a[aria-current="page"]');
  if (!current || links.length <= 3) return;

  // Keep All and Items stable. The third slot follows a deeper category.
  const primary = links.slice(0, 3);
  if (!primary.includes(current)) primary[2] = current;
  const extra = document.createElement("div");
  extra.id = "market-categories";
  extra.hidden = true;
  extra.append(...links.filter(link => !primary.includes(link)));
  const more = document.createElement("button");
  more.type = "button";
  more.textContent = document.documentElement.lang === "uk" ? "Ще" : "More";
  more.setAttribute("aria-expanded", "false");
  more.setAttribute("aria-controls", extra.id);
  function expand(open) {
    more.setAttribute("aria-expanded", String(open));
    extra.hidden = !open;
  }
  more.addEventListener("click", () => expand(extra.hidden));
  tabs.addEventListener("keydown", event => {
    if (event.key === "Escape" && !extra.hidden) {
      expand(false);
      more.focus({preventScroll: true});
    }
  });
  tabs.classList.add("market-categories");
  tabs.append(more, extra);

  const intro = tabs.previousElementSibling;
  const header = intro?.previousElementSibling;
  const pricing = intro?.querySelector('a[href="/pricing"]');
  const rules = document.querySelector("main > details.rules-card > summary");
  if (pricing && rules && header?.matches(".screen-head") && intro.matches(".screen-sub")) {
    header.classList.add("market-heading");
    header.append(pricing);
    rules.after(intro);
  }
  // Reuse the viewer button and its full accessible name for the whole caption.
  for (const card of document.querySelectorAll(".basic3d-card")) {
    const button = card.querySelector(".item-expand");
    const caption = card.querySelector("strong");
    if (button && caption) {
      button.title = button.textContent;
      button.replaceChildren(caption);
    }
  }
  const launch = document.querySelector(".studio-open");
  const title = launch?.previousElementSibling;
  if (title?.matches("h2")) {
    const row = document.createElement("div");
    row.className = "market-tools";
    title.before(row);
    row.append(title, launch);
  }
}
setupMarketCategories();

function setupEditionSearch() {
  const tabs = document.querySelector(".market-tabs");
  if (!tabs || location.pathname !== "/marketplace") return;
  const uk = document.documentElement.lang === "uk";
  function showMatches() {
    document.querySelector(".edition-missing")?.remove();
    for (const card of document.querySelectorAll(".edition-match")) {
      card.classList.remove("edition-match");
      card.removeAttribute("tabindex");
      card.querySelector(".edition-next")?.remove();
    }
    const params = new URLSearchParams(location.hash.slice(1));
    const title = params.get("edition");
    const author = params.get("author");
    const coins = params.get("coins");
    if (!title || Array.from(title).length > 100) return;
    if (author === null ? !/^\d+$/.test(coins) : !/^@[a-z0-9_]{3,30}$/i.test(author)) return;
    const cards = Array.from(document.querySelectorAll(".market-card:not(.basic3d-card)"))
      .filter(card => {
        const meta = card.querySelector(".market-meta")?.textContent.trim();
        if (!meta || meta.startsWith("#") || card.querySelector("strong")?.textContent !== title) return false;
        if (author !== null) return meta.match(/@[a-z0-9_]+/i)?.[0] === author;
        const stock = card.querySelectorAll(".market-meta")[1]?.textContent.match(/(\d+)\s*\/\s*(\d+)/);
        return stock && Number(stock[1]) < Number(stock[2]) &&
          editionPrice(card.querySelector(".market-price")) === coins;
      });
    function reveal(target) {
      target.focus({preventScroll:true});
      target.scrollIntoView({block:"start", behavior:"instant"});
    }
    if (!cards.length) {
      const missing = document.createElement("p");
      missing.className = "edition-missing";
      missing.tabIndex = -1;
      missing.textContent = uk ? "Цього видання немає на вітрині. " : "This edition isn't on display. ";
      const search = document.createElement("a");
      search.href = "/search?tab=things&q=" + encodeURIComponent(title);
      search.textContent = uk ? "Знайти за назвою" : "Search by title";
      missing.append(search);
      tabs.after(missing);
      reveal(missing);
      return;
    }
    cards.forEach((card, index) => {
      card.classList.add("edition-match");
      card.tabIndex = -1;
      if (cards.length === 1) return;
      const next = document.createElement("button");
      next.type = "button";
      next.className = "edition-next";
      next.textContent = (uk ? "Збіг " : "Match ") + (index + 1) + "/" + cards.length + " →";
      next.setAttribute("aria-label", next.textContent + (uk ? " Наступний збіг" : " Next match"));
      next.addEventListener("click", () => reveal(cards[(index + 1) % cards.length]));
      card.prepend(next);
    });
    reveal(cards[0]);
  }
  window.addEventListener("hashchange", showMatches);
  window.addEventListener("pageshow", event => {
    if (!event.persisted) showMatches();
  });
}
setupEditionSearch();

// Only inspect the saved avatar already returned for each visible profile.
function wearingPiece(row, key) {
  const canvas = row.querySelector("canvas[data-avatar-mini]");
  if (!canvas) return false;
  try {
    const outfit = JSON.parse(canvas.dataset.avatarMini);
    return ["top", "bottoms", "shoes", "accessory"].some(slot => outfit[slot] === key);
  } catch { return false; }
}

function setupWearingFilter(results, uk) {
  const rows = Array.from(results.querySelectorAll(".style-person"));
  if (!rows.length) return;
  const wearing = rows.filter(row => row.classList.contains("wearing-piece"));
  const bar = document.createElement("div");
  bar.className = "style-filter";
  bar.setAttribute("role", "group");
  bar.setAttribute("aria-label", uk ? "Відбір серед результатів" : "Filter these results");
  const empty = document.createElement("p");
  empty.className = "muted";
  empty.setAttribute("role", "status");
  const all = document.createElement("button");
  const worn = document.createElement("button");
  all.type = worn.type = "button";
  all.textContent = (uk ? "У колекції" : "In wardrobe") + " · " + rows.length;
  worn.textContent = (uk ? "На аватарі" : "Wearing") + " · " + wearing.length;
  bar.append(all, worn);
  results.before(bar, empty);
  function apply(active) {
    all.setAttribute("aria-pressed", String(!active));
    worn.setAttribute("aria-pressed", String(active));
    for (const row of rows) row.hidden = active && !row.classList.contains("wearing-piece");
    empty.hidden = !active || wearing.length > 0;
    empty.textContent = empty.hidden ? "" : uk
      ? "Серед цих результатів ніхто не вдягнув цю річ."
      : "No one in these results is wearing this item.";
  }
  function select(active) {
    apply(active);
    const url = new URL(location.href);
    if (active) url.searchParams.set("wearing", "1");
    else url.searchParams.delete("wearing");
    try { history.replaceState(history.state, "", url); } catch { /* Filtering works without history. */ }
  }
  all.addEventListener("click", () => select(false));
  worn.addEventListener("click", () => select(true));
  apply(new URLSearchParams(location.search).get("wearing") === "1");
}

/* Автодоповнення пошуку */
document.querySelectorAll("[data-search-suggest]").forEach((input) => {
  const form = input.form;
  if (!form) return;
  const uk = document.documentElement.lang === "uk";
  for (const link of document.querySelectorAll('main .item-grid .item-card > a[href="/marketplace"]')) {
    const card = link.parentElement;
    const title = card.querySelector("strong")?.textContent;
    const author = card.querySelector(".muted")?.textContent.match(/^@[a-z0-9_]+/i)?.[0];
    link.href = editionLink(title, author);
  }
  const lang = uk ? 1 : 2;
  const normalize = s => s.trim().toLowerCase().replace(/[-\s]/g, "");
  const exactPiece = q => stylePieces.find(piece => piece.some(name => normalize(name) === normalize(q)));
  const styleURL = piece => "/search?" + new URLSearchParams({q:piece[0], tab:"style", piece:piece[0]});
  const styleTab = document.querySelector('.feed-tabs a[href*="tab=style"]');
  // A reused connection can carry labels from the previous viewer. Only
  // update search controls, leaving names and other user content untouched.
  if (["uk", "en"].includes(document.documentElement.lang)) {
    const title = uk ? "Пошук" : "Search";
    if (form.previousElementSibling?.matches("h1")) form.previousElementSibling.textContent = title;
    form.querySelector("button[type=submit]").textContent = uk ? "Знайти" : "Find";
    input.setAttribute("aria-label", title);
    input.placeholder = uk ? "Ім’я, спільнота, тег…" : "Name, community, tag…";
    const tabs = styleTab?.parentElement;
    if (tabs) {
      tabs.setAttribute("aria-label", uk ? "Типи результатів" : "Result types");
      const labels = uk
        ? {all:"Усе", people:"Люди", groups:"Спільноти", tags:"Теги", posts:"Дописи", things:"Речі й бренди", style:"Стиль"}
        : {all:"All", people:"People", groups:"Groups", tags:"Tags", posts:"Posts", things:"Items & brands", style:"Style"};
      for (const tab of tabs.querySelectorAll("a")) {
        const key = new URL(tab.href).searchParams.get("tab");
        if (Object.hasOwn(labels, key)) tab.textContent = labels[key];
      }
    }
  }
  const currentPiece = exactPiece(input.value);
  if (styleTab && currentPiece) styleTab.href = styleURL(currentPiece);
  if (styleTab?.hasAttribute("aria-current")) {
    const params = new URLSearchParams(location.search);
    const selected = currentPiece && params.get("piece") === currentPiece[0] ? currentPiece : null;
    if (selected) {
      input.value = selected[lang];
      for (const link of styleTab.parentElement.querySelectorAll('a[href^="/search?"]')) {
        if (link === styleTab) continue;
        const url = new URL(link.href);
        url.searchParams.set("q", input.value);
        link.href = url.href;
      }
    }
    requestAnimationFrame(() => revealControl(styleTab.parentElement, styleTab, true));
    const results = document.querySelector("main .people-list");
    results?.closest(".card")?.classList.replace("card", "style-results");
    const heading = document.querySelector(".style-results h2");
    if (heading && ["uk","en"].includes(document.documentElement.lang)) {
      heading.textContent = uk ? "Образи за стилем" : "Looks by style";
    }
    const rows = results?.querySelectorAll(".person") || [];
    for (const row of rows) {
      const meta = row.querySelector(".person-meta .muted");
      const key = meta?.textContent.split("/").pop().trim();
      const piece = stylePieces.find(item => item[0] === key);
      if (selected && key !== selected[0]) { row.remove(); continue; }
      if (!piece) continue;
      const handle = meta.textContent.split(" · ")[0];
      meta.textContent = handle;
      const label = document.createElement("small");
      const worn = wearingPiece(row, key);
      row.classList.toggle("wearing-piece", worn);
      const state = worn ? (uk ? "На аватарі" : "Wearing") : (uk ? "У колекції" : "Wardrobe");
      label.textContent = state + " · " + piece[lang];
      meta.after(label);
      addGarmentPicture(row, key);
      row.classList.add("style-person");
    }
    if (selected && results) setupWearingFilter(results, uk);
    if (rows.length && !results.querySelector(".person")) {
      results.textContent = uk ? "Збігів не знайдено." : "No matches found.";
    }
    form.addEventListener("submit", event => {
      const piece = exactPiece(input.value);
      if (!piece) return;
      event.preventDefault();
      location.assign(styleURL(piece));
    });
  }
  function styleLinks(q) {
    const prefix = normalize(q);
    if (prefix.length < 2) return [];
    return stylePieces.filter(piece => piece.some(name => normalize(name).startsWith(prefix)))
      .slice(0, 3).map(piece => {
        const link = document.createElement("a");
        link.href = styleURL(piece);
        link.className = "style-suggestion";
        const label = document.createElement("strong");
        label.textContent = piece[lang];
        const type = document.createElement("span");
        type.textContent = uk ? "Стиль" : "Style";
        link.append(label, type);
        addGarmentPicture(link, piece[0]);
        return link;
      });
  }
  const types = uk ? {user:"Профіль", group:"Спільнота", tag:"Тег", thing:"Річ"}
    : {user:"Profile", group:"Group", tag:"Tag", thing:"Item"};
  const list = document.createElement("nav");
  list.className = "search-matches";
  list.id = "search-matches";
  list.setAttribute("aria-label", uk ? "Підказки пошуку" : "Search suggestions");
  list.hidden = true;
  const count = document.createElement("span");
  count.setAttribute("role", "status");
  count.className = "visually-hidden";
  form.after(count, list);
  // Offer routes, not invented popular queries. Keep suggestions separate.
  const empty = form.parentElement.querySelector(":scope > section.card.empty");
  const initialQuery = input.value.trim();
  const noStyles = document.querySelector(".style-results .people-list:not(:has(.person))");
  if (!initialQuery || empty || noStyles) {
    const explore = document.createElement("nav");
    explore.className = "search-explore";
    explore.setAttribute("aria-label", uk ? "Розділи пошуку" : "Explore");
    for (const [path, label, icon] of [
      ["/people", uk ? "Люди" : "People", "M15 8a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 20a6 6 0 1 1 12 0M18 6q5 3 0 6m1 2q3 1 3 5M6 6q-5 3 0 6m-1 2q-3 1-3 5"],
      ["/trending", uk ? "Тренди" : "Trending", "M3 17l6-6 4 4 8-9m-6 0h6v6"],
      ["/groups", uk ? "Спільноти" : "Groups", "M4 4h16v12H9l-5 4zM8 9h8M8 12h5"]
    ]) {
      const link = document.createElement("a");
      link.href = path;
      link.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + icon + '"/></svg>';
      link.append(label);
      explore.append(link);
    }
    // Group the shortcuts and suggestions so they disappear together while typing.
    const discovery = document.createElement("div");
    discovery.className = "search-discovery";
    discovery.append(explore);
    discovery.append(...form.parentElement.querySelectorAll(":scope > .hero-people, :scope > .h-rail-wrap"));
    if (empty) {
      empty.classList.add("search-no-results");
      const retry = document.createElement("button");
      retry.type = "button";
      retry.textContent = uk ? "Змінити запит" : "Edit search";
      retry.addEventListener("click", () => { input.focus(); input.select(); });
      empty.append(retry);
    }
    (empty || noStyles?.closest(".style-results") || list).after(discovery);
    function syncExplore() {
      const query = input.value.trim();
      discovery.hidden = !!query && (query !== initialQuery || !list.hidden);
      if (empty) empty.hidden = query !== initialQuery || !list.hidden;
    }
    input.addEventListener("input", syncExplore);
    window.addEventListener("pageshow", syncExplore);
    new MutationObserver(syncExplore).observe(list, {attributes:true, attributeFilter:["hidden"]});
  }

  input.removeAttribute("list");
  input.setAttribute("aria-controls", list.id);
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname || "";
  let timer = null, pending = null;
  function dismiss() {
    clearTimeout(timer);
    if (pending) pending.abort();
    timer = pending = null;
    count.textContent = "";
    list.hidden = true;
    list.replaceChildren();
  }
  function matchLink(item) {
    if (!item?.label || !Object.hasOwn(types, item.type)) return;
    const prefix = {user:"/profile/", group:"/groups/", tag:"/tags/"}[item.type];
    if (prefix && !item.url?.startsWith(prefix)) return;
    const link = document.createElement("a");
    link.href = prefix ? item.url : editionLink(item.label, item.hint);
    const text = document.createElement("span");
    const name = document.createElement("strong");
    const hint = document.createElement("small");
    const type = document.createElement("span");
    name.textContent = item.label;
    hint.textContent = item.type === "tag" ? (uk ? "Дописів: " : "Posts: ") + item.hint : item.hint || "";
    type.textContent = types[item.type];
    text.append(name, hint);
    link.append(text, type);
    return link;
  }
  async function suggest(q, restore) {
    const request = new AbortController();
    pending = request;
    const local = styleLinks(q);
    list.replaceChildren(...local);
    list.hidden = !local.length;
    if (local.length) count.textContent = (uk ? "Підказок: " : "Suggestions: ") + local.length;
    const previous = local.find(a => a.href === restore?.href);
    if (previous) previous.focus();
    try {
      const response = await fetch("/api/search/suggest?q=" + encodeURIComponent(q),
        {headers:{Accept:"application/json"}, signal: pending.signal});
      if (!response.ok) return;
      const data = await response.json();
      if (pending !== request || q !== input.value.trim()) return;
      const remote = data.suggestions.map(matchLink).filter(Boolean);
      list.append(...remote);
      const links = local.concat(remote);
      list.hidden = !links.length;
      count.textContent = (uk ? "Підказок: " : "Suggestions: ") + links.length;
      if (restore && !previous) {
        const target = links.find(link => link.href === restore.href);
        if (target) {
          list.scrollTop = restore.scroll;
          target.focus({preventScroll:true});
          target.scrollIntoView({block:"nearest", behavior:"instant"});
        }
      }
    } catch { /* Звичайне надсилання форми завжди доступне. */ }
    finally { if (pending === request) pending = null; }
  }
  function update(event) {
    dismiss();
    const q = input.value.trim();
    if (!event.isComposing && q.length >= 2) timer = setTimeout(() => { timer = null; suggest(q); }, 200);
  }
  input.addEventListener("input", update);
  input.addEventListener("compositionend", update);
  input.addEventListener("click", event => {
    if (list.hidden && !pending) update(event);
  });
  function navigate(event) {
    if (event.isComposing || event.altKey || event.ctrlKey || event.metaKey) return;
    const current = event.target.closest("a");
    if (event.key === "Escape" && (!list.hidden || pending || timer)) {
      event.preventDefault();
      dismiss();
      input.focus({preventScroll:true});
      return;
    }
    if (list.hidden || !["ArrowDown","ArrowUp"].includes(event.key)) return;
    event.preventDefault();
    const down = event.key === "ArrowDown";
    const next = current ? (down ? current.nextElementSibling : current.previousElementSibling)
      : (down ? list.firstElementChild : list.lastElementChild);
    (next || input).focus();
  }
  input.addEventListener("keydown", navigate);
  list.addEventListener("keydown", navigate);
  document.addEventListener("click", e => {
    if (!form.contains(e.target) && !list.contains(e.target)) dismiss();
  });
  form.addEventListener("submit", dismiss);
  list.addEventListener("click", e => {
    const link = e.target.closest("a");
    if (!link || e.defaultPrevented || e.button || e.shiftKey || e.metaKey || e.ctrlKey || e.altKey) return;
    const searchReturn = {profile, q:input.value, href:link.href, scroll:list.scrollTop};
    try { history.replaceState({...history.state, searchReturn}, ""); } catch { /* Restricted history. */ }
  });
  window.addEventListener("pagehide", dismiss);
  window.addEventListener("pageshow", event => {
    const {searchReturn, ...rest} = history.state || {};
    if (!searchReturn) return;
    try { history.replaceState(rest, ""); } catch { /* Restricted history. */ }
    if (profile !== searchReturn.profile || (!event.persisted &&
        performance.getEntriesByType("navigation")[0]?.type !== "back_forward")) return;
    input.value = searchReturn.q;
    suggest(input.value.trim(), searchReturn);
  });
});

/* Подарунок дугою до аватара — фірмова анімація «пульс» */
if (document.addEventListener) document.addEventListener("submit", (event) => {
  const form = event.target;
  if (!form.action || !form.action.includes("/gift")) return;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const btn = form.querySelector("button[type=submit], button");
  const target = document.querySelector("canvas[data-avatar-hero], .avatar-3d, .ring");
  if (!btn || !target) return;
  const from = btn.getBoundingClientRect();
  const to = target.getBoundingClientRect();
  const fly = document.createElement("span");
  fly.className = "gift-fly";
  fly.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="8" width="17" height="4" rx="1"/><path d="M5.5 12v8.5h13V12M12 8v12.5M12 8s-4.5.2-4.5-2.3C7.5 3.6 10 3 11 4.4 11.8 5.5 12 8 12 8Zm0 0s4.5.2 4.5-2.3C16.5 3.6 14 3 13 4.4 12.2 5.5 12 8 12 8Z"/></svg>';
  fly.style.left = from.left + "px";
  fly.style.top = from.top + "px";
  document.body.appendChild(fly);
  const dx = to.left + to.width / 2 - from.left;
  const dy = to.top + to.height / 3 - from.top;
  fly.animate([
    { transform: "translate(0,0) scale(.7)", opacity: 0 },
    { transform: `translate(${dx * .5}px, ${dy * .5 - 90}px) scale(1.15)`, opacity: 1, offset: .55 },
    { transform: `translate(${dx}px, ${dy}px) scale(.9)`, opacity: 1 },
  ], { duration: 900, easing: "cubic-bezier(.22,1,.36,1)" })
    .onfinish = () => {
      fly.remove();
      target.classList.add("pulse");
      setTimeout(() => target.classList.remove("pulse"), 650);
    };
});

/* AR-примірка: кадр лишається на пристрої; FaceDetector — лише якщо є. */
(() => {
  const video = document.getElementById("tryon-video");
  if (!video) return;
  const overlay = document.getElementById("tryon-overlay");
  const ctx = overlay.getContext("2d");
  const item = document.getElementById("tryon-item");
  if (!item.querySelector('[value="dress"]')) item.add(new Option(T.fitDress, "dress"));
  const color = document.getElementById("tryon-color");
  const scale = document.getElementById("tryon-scale");
  const yShift = document.getElementById("tryon-y");
  const yaw = document.getElementById("tryon-yaw");
  const status = document.getElementById("tryon-status");
  const start = document.getElementById("tryon-start");
  const stop = document.getElementById("tryon-stop");
  const photo = document.getElementById("tryon-photo");
  let stream = null, raf = 0, face = null, detector = null, photoImg = null;
  let starting = false, objectUrl = null;
  let smooth = null;
  const fileInput = document.getElementById("tryon-file");
  let lastDraw = 0;
  const stage = overlay.parentElement;
  const card = stage.closest(".tryon-card");
  card.classList.remove("card");
  const title = card.querySelector("h1");
  const params = new URLSearchParams(location.hash.slice(1));
  const market = params.get("from") === "market";
  const back = document.createElement("a");
  back.className = "tryon-back";
  back.href = market ? "/marketplace?cat=items" : "/me?tab=wardrobe";
  back.setAttribute("aria-label", market ? T.fitMarket : T.fitBack);
  back.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path d="m15 5-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  back.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || !pageReferrer) return;
    const previous = new URL(pageReferrer, location.origin);
    if (previous.origin === location.origin && previous.pathname === back.pathname && history.length > 1) {
      event.preventDefault();
      history.back();
    }
  });
  title.prepend(back);
  const privacy = title.nextElementSibling;
  privacy.textContent = T.fitPrivate;
  if (Array.from(item.options).some(o => o.value === params.get("item"))) {
    item.value = params.get("item");
    if (/^#[0-9a-f]{6}$/i.test(params.get("color"))) color.value = params.get("color");
  }
  const controls = item.closest(".tryon-controls");
  const horizontal = document.createElement("label");
  horizontal.textContent = T.fitX;
  const xShift = document.createElement("input");
  xShift.type = "range";
  xShift.id = "tryon-x";
  xShift.min = -360; xShift.max = 360; xShift.value = 0;
  yShift.min = -480; yShift.max = 480;
  horizontal.append(xShift);
  yShift.parentElement.before(horizontal);
  const hint = document.createElement("p");
  hint.className = "muted tryon-hint";
  hint.textContent = T.fitHint;
  const reset = document.createElement("button");
  reset.type = "button";
  reset.className = "btn btn-secondary";
  reset.id = "tryon-reset";
  reset.textContent = T.fitReset;
  const clear = reset.cloneNode();
  clear.id = "tryon-clear";
  clear.textContent = T.fitClear;
  clear.hidden = true;
  const bar = document.createElement("div");
  bar.className = "tryon-bar";
  const upload = fileInput.parentElement;
  upload.className = "btn btn-secondary tryon-upload";
  upload.replaceChildren(T.fitPhoto, fileInput);
  start.textContent = T.fitCamera;
  reset.setAttribute("aria-label", T.fitReset);
  reset.title = T.fitReset;
  reset.innerHTML = '<svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10a8 8 0 1 1 1 7M4 4v6h6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  bar.append(start, stop, upload, clear);
  stage.after(bar);
  const adjust = document.createElement("details");
  adjust.className = "tryon-adjust";
  const summary = document.createElement("summary");
  summary.textContent = T.fitAdjust;
  controls.before(adjust);
  adjust.append(summary, controls, hint);
  item.parentElement.hidden = true;
  bar.after(photo);
  photo.after(status);
  adjust.addEventListener("toggle", () => {
    if (!adjust.open) return;
    const motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (motion && controls.animate) controls.animate([
      {opacity:0, transform:"translateY(-8px)"}, {opacity:1, transform:"none"}
    ], {duration:210, easing:"ease-out"});
    const top = summary.getBoundingClientRect().top - frame.getBoundingClientRect().height - 82;
    window.scrollBy({top, behavior:motion ? "smooth" : "instant"});
  });
  const frame = document.createElement("div");
  frame.className = "tryon-frame";
  stage.before(frame);
  frame.append(stage, reset);
  overlay.dataset.noEdgeBack = "";
  const pointers = new Map();
  let generation = 0, detectTimer, paint = 0;
  const dimensions = {studio: 485, glasses: 640, sunglasses: 610, cap: 440, headphones: 440, earrings: 525, necklace: 490, jacket: 485, dress: 555, hoodie: 545, sneakers: 380};
  const garment = kind => kind === "studio" || kind === "jacket" || kind === "dress" || kind === "hoodie";
  const modelFile = kind => kind === "hoodie" ? "top-hoodie" :
    (garment(kind) || kind === "sneakers") ? "item-" + kind : null;
  const angleLabel = yaw.parentElement.firstChild;
  const originalLabel = angleLabel.textContent;
  const ready3D = () => !!renderer && (!modelFile(item.value) || renderer.hasGarment(item.value));
  const icons = {
    hoodie: '<path d="M8 6q4-8 8 0l6 4-2 10-3-1V10v12H7V10v9l-3 1-2-10zM8 6l4 4 4-4M9 18l1-3h4l1 3"/>',
    dress: '<path d="M8 3h2q2 4 4 0h2l2 4-3 2v2l5 10H4l5-10V9L6 7zM9 11h6"/>',
    jacket: '<path d="M8 4h8l6 5-2 11-3-1V9v12H7V9v10l-3 1-2-11zM8 4l4 6 4-6m-4 6v11"/>',
    earrings: '<circle cx="6" cy="6" r="2"/><circle cx="18" cy="6" r="2"/><ellipse cx="6" cy="15" rx="4" ry="6"/><ellipse cx="18" cy="15" rx="4" ry="6"/>',
    necklace: '<path d="M3 3q1 12 9 12t9-12M12 15l3 3-3 4-3-4z"/>',
    sneakers: '<path d="M2 11l3-5 8 6 7 2q3 1 2 5H2zM2 16h20M10 10l-2 2m5 0-2 2"/>',
    glasses: '<circle cx="6" cy="14" r="4.5"/><circle cx="18" cy="14" r="4.5"/><path d="M10.5 13q1.5-2 3 0M2 12l2-6h2m16 6-2-6h-2"/>',
    sunglasses: '<path fill="currentColor" d="M2 10h8v4q0 4-4 4t-4-4zm12 0h8v4q0 4-4 4t-4-4z"/><path d="M10 12h4M2 10l2-4h2m16 4-2-4h-2"/>',
    cap: '<path d="M2 15v-2a8 8 0 0 1 16 0v2H2Zm9 0q6 5 12 3l-5-3M10 5q5 2 4 10"/>',
    headphones: '<path d="M3 16v-4a9 9 0 0 1 18 0v4"/><rect x="3" y="12" width="5" height="9" rx="2"/><rect x="16" y="12" width="5" height="9" rx="2"/>'
  };
  const choices = document.createElement("div");
  choices.dataset.noEdgeBack = "";
  choices.className = "tryon-choices";
  choices.setAttribute("role", "group");
  choices.setAttribute("aria-label", T.fitItems);
  for (const option of item.options) {
    if (!icons[option.value]) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.value = option.value;
    button.title = option.text;
    button.setAttribute("aria-label", option.text);
    button.innerHTML = '<svg aria-hidden="true" width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' + icons[option.value] + '</svg>';
    button.addEventListener("click", () => {
      item.value = option.value;
      item.dispatchEvent(new Event("input", { bubbles: true }));
    });
    choices.append(button);
  }
  const selectedName = document.createElement("strong");
  selectedName.className = "tryon-name";
  selectedName.setAttribute("aria-live", "polite");
  frame.after(selectedName, choices);
  const mode = document.createElement("button");
  mode.type = "button";
  mode.className = "tryon-mode";
  mode.setAttribute("aria-label", T.fitMode);
  const notice = document.createElement("span");
  notice.className = "tryon-notice";
  notice.setAttribute("role", "status");
  frame.append(mode, notice);
  const uk = document.documentElement.lang === "uk";
  const align = document.createElement("button");
  align.type = "button";
  align.className = "btn btn-secondary";
  align.id = "tryon-align";
  bar.append(align);
  const rotation = document.createElement("label");
  rotation.textContent = uk ? "Нахил" : "Tilt";
  const roll = document.createElement("input");
  roll.type = "range";
  roll.id = "tryon-roll";
  roll.min = -45; roll.max = 45; roll.value = 0;
  rotation.append(roll);
  controls.append(rotation);
  const guide = document.createElement("span");
  guide.className = "tryon-guide";
  guide.setAttribute("role", "status");
  frame.append(guide);
  let aligning = false, firstPoint = null, fit = null;
  // Only clip the accessory in the preview. Export always draws the full fit.
  const comparison = document.createElement("div");
  comparison.className = "tryon-comparison";
  comparison.dir = "ltr";
  const divider = document.createElement("span");
  divider.className = "tryon-divider";
  divider.setAttribute("aria-hidden", "true");
  stage.append(divider);
  const split = document.createElement("input");
  split.type = "range";
  split.id = "tryon-compare";
  split.min = 0;
  split.max = 100;
  split.value = 100;
  split.setAttribute("aria-label", uk ? "Порівняти фото з приміркою" : "Compare original and fitted photo");
  function endpoint(text, value) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.addEventListener("click", () => {
      split.value = value;
      compare();
    });
    return button;
  }
  const before = endpoint(uk ? "До" : "Before", 0);
  const after = endpoint(uk ? "Після" : "After", 100);
  comparison.append(before, split, after);
  frame.append(comparison);
  function compare() {
    const amount = split.valueAsNumber;
    comparison.hidden = !photoImg || aligning || !palette.hidden;
    divider.hidden = comparison.hidden || amount === 0 || amount === 100;
    divider.style.left = amount + "%";
    before.setAttribute("aria-pressed", String(amount === 0));
    after.setAttribute("aria-pressed", String(amount === 100));
    split.setAttribute("aria-valuetext", amount === 0 ? before.textContent :
      amount === 100 ? after.textContent : (uk ? "Примірка " : "Fitted ") + amount + "%");
    if (photoImg) renderSoon();
  }
  split.addEventListener("input", compare);
  // A separate handle keeps divider drags out of the canvas pan/pinch handlers.
  const grip = document.createElement("span");
  grip.className = "tryon-grip";
  grip.textContent = "↔";
  divider.append(grip);
  grip.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    grip.setPointerCapture(event.pointerId);
  });
  grip.addEventListener("pointermove", event => {
    if (!grip.hasPointerCapture(event.pointerId)) return;
    const rect = overlay.getBoundingClientRect();
    split.value = Math.round(100 * (event.clientX - rect.left) / rect.width);
    compare();
  });
  // Approximate shoulder span and vertical offset in the front-facing render.
  // Studio exports have no garment metadata, so use a jacket as the baseline.
  const shoulders = {jacket:[320,155], studio:[320,155], dress:[190,150], hoodie:[290,140]};
  const shoulderFits = new Map();
  const canAlign = () => !!photoImg && item.value !== "sneakers";
  // Only sample the visible crop, never the overlay or camera. This estimates
  // the neck-to-shoulder transition on a plain backdrop, not a skeleton.
  function silhouettePoints(image) {
    const sample = document.createElement("canvas");
    const w = sample.width = 180, h = sample.height = 240;
    const context = sample.getContext("2d");
    const sw = image.naturalWidth, sh = image.naturalHeight;
    const zoom = Math.max(w / sw, h / sh);
    context.drawImage(image, (w - sw * zoom) / 2, (h - sh * zoom) / 2, sw * zoom, sh * zoom);
    const pixels = context.getImageData(0, 0, w, h).data;
    const rows = [];
    for (let y = 0; y < h; y++) {
      const start = y * w * 4;
      const contrast = x => {
        const i = start + x * 4;
        let difference = 0;
        for (let c = 0; c < 4; c++) difference = Math.max(difference, Math.abs(pixels[i+c] - pixels[start+c]));
        return difference;
      };
      const edgeDifference = contrast(w-1);
      if (edgeDifference > 36) { rows.push(null); continue; }
      let left = w, right = -1, count = 0;
      for (let x = 0; x < w; x++) {
        if (contrast(x) < (edgeDifference < 10 ? 20 : 48)) continue;
        left = Math.min(left, x);
        right = x;
        count++;
      }
      const width = right - left + 1;
      rows.push(left > 2 && right < w-3 && count >= 6 && count >= width * .75
        ? {left, right, width} : null);
    }
    const top = rows.findIndex(row => row);
    if (top < 0) return null;
    // Require a narrower head above a sustained, roughly symmetric widening.
    for (let y = top + 21; y < h * .68; y++) {
      const torso = rows[y], below = rows[y+10];
      if (!torso || torso.width < 34 || !below || below.width < torso.width * .95) continue;
      // Exclude the sloping shoulder line from the head width on close portraits.
      const neck = y - Math.min(20, Math.max(10, Math.round((y-top) * .24)));
      const head = rows.slice(top, neck).filter(Boolean);
      if (head.length < (neck-top) * .8) continue;
      const headWidth = Math.max(...head.map(row => row.width));
      if (headWidth < torso.width * .24 || headWidth > torso.width * .68 ||
          y-top < headWidth || y-top > headWidth * 2.8) continue;
      const center = (below.left + below.right) / 2;
      if (head.some(row => Math.abs((row.left+row.right)/2 - center) > torso.width * .15)) continue;
      const half = below.width * .44;
      const edge = side => {
        const x = center + side * half;
        const inside = row => row && row.left <= x && row.right >= x;
        for (let j = y-14; j <= y; j++) {
          if (inside(rows[j]) && inside(rows[j+1]) && inside(rows[j+2])) {
            return {x:x * overlay.width/w, y:j * overlay.height/h};
          }
        }
      };
      const a = edge(-1), b = edge(1);
      if (a && b && Math.abs(a.y-b.y) < (b.x-a.x)*.35) return [a,b];
    }
    return null;
  }
  const estimate = document.createElement("button");
  estimate.type = "button";
  estimate.id = "tryon-estimate";
  estimate.className = "btn btn-secondary";
  estimate.textContent = uk ? "За силуетом" : "Fit silhouette";
  const estimateStatus = document.createElement("span");
  estimateStatus.setAttribute("role", "status");
  estimateStatus.className = "tryon-estimate-status";
  bar.append(estimate, estimateStatus);
  estimate.onclick = () => {
    if (!photoImg || !garment(item.value) || aligning) return;
    cancelPose();
    let points;
    try { points = silhouettePoints(photoImg); } catch { /* keep manual placement */ }
    if (!points) {
      estimateStatus.textContent = uk ? "Потрібен однотонний фон. Позначте плечі вручну."
        : "Use a plain background or mark the shoulders manually.";
      return;
    }
    fitPoints(...points);
    estimateStatus.textContent = uk ? "Приблизна посадка. Перевірте плечі." : "Approximate fit. Check the shoulders.";
    frame.scrollIntoView({block:"nearest", behavior:"instant"});
  };
  const pose = document.createElement("button");
  pose.id = "tryon-pose";
  pose.className = "btn btn-secondary";
  pose.type = "button";
  bar.insertBefore(pose, estimateStatus);
  const poseLabel = uk ? "За позою" : "Fit pose";
  let poseJob = null;
  function cancelPose() {
    if (poseJob) {
      clearTimeout(poseJob.timer);
      poseJob.worker.terminate();
      poseJob = null;
      estimateStatus.textContent = "";
    }
    pose.textContent = poseLabel;
    estimateStatus.removeAttribute("aria-busy");
  }
  pose.onclick = async () => {
    if (poseJob) return cancelPose();
    if (!photoImg || !garment(item.value) || aligning) return;
    const source = photoImg, kind = item.value;
    const sleeves = kind === "hoodie" && ready3D();
    const approved = await confirmSheet(uk
      ? (sleeves ? "Визначити плечі й руки для рукавів" : "Визначити плечі") + " на пристрої? Виберіть фото однієї людини спереду. Перше завантаження MoveNet — близько 6 МБ. Фото залишається на пристрої."
      : (sleeves ? "Locate shoulders and arms for the sleeves" : "Locate shoulders") + " on this device? Use a front view of one person. MoveNet downloads about 6 MB once. Your photo stays on this device.",
      uk ? "Визначити" : "Locate shoulders");
    if (!approved || photoImg !== source || kind !== item.value || aligning) return;
    const failed = () => {
      cancelPose();
      estimateStatus.textContent = uk ? "Модель недоступна. Позначте плечі вручну."
        : "Model unavailable. Mark the shoulders manually.";
    };
    try {
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 192;
      const context = canvas.getContext("2d");
      const zoom = Math.max(144/source.naturalWidth, 192/source.naturalHeight);
      const w = source.naturalWidth * zoom, h = source.naturalHeight * zoom;
      context.rect(24,0,144,192);
      context.clip();
      context.drawImage(source,(192-w)/2,(192-h)/2,w,h);
      const pixels = context.getImageData(0,0,192,192).data;
      const worker = new Worker(versioned("/static/pose-worker.js"));
      const job = poseJob = {worker, timer:setTimeout(failed, 30000)};
      pose.textContent = T.cancel;
      estimateStatus.setAttribute("aria-busy", "true");
      estimateStatus.textContent = uk ? "Визначаємо плечі…" : "Locating shoulders…";
      worker.onerror = event => {
        event.preventDefault();
        if (poseJob === job) failed();
      };
      worker.onmessage = ({data}) => {
        if (poseJob !== job) return;
        if (data.error) return failed();
        cancelPose();
        if (!data.points) {
          estimateStatus.textContent = uk ? "Плечі не видно чітко. Позначте їх вручну."
            : "Shoulders unclear. Mark them manually.";
          return;
        }
        fitPoints(...data.points.map(p => ({x:p.x*overlay.width, y:p.y*overlay.height})));
        if (sleeves) {
          const placement = shoulderFits.get(kind);
          const line = placement.tilt * Math.PI / 180;
          // Remove the shoulder tilt that is already applied to the whole canvas.
          const direction = d => {
            if (!d || Math.hypot(d.x,d.y) < 6) return null;
            return Math.atan2(d.x,d.y) + line;
          };
          const arms = data.points.map(p => ({upper:direction(p.upper), lower:direction(p.lower)}));
          if (arms.some(arm => arm.upper !== null)) placement.arms = arms;
        }
        estimateStatus.textContent = uk ? "Перевірте посадку на плечах." : "Check the shoulder fit.";
        frame.scrollIntoView({block:"nearest", behavior:"instant"});
      };
      worker.postMessage({rgba:pixels, sleeves}, [pixels.buffer]);
    } catch { failed(); }
  };
  for (const control of [xShift, yShift, scale, yaw, roll]) control.addEventListener("input", cancelPose);
  overlay.addEventListener("pointerdown", cancelPose);
  // Foreground strokes use the original photo's coordinates. Keep the
  // source separate from the garment so moving the latter can't move a hand.
  const strokes = new Map();
  let stroke = null, originalPattern = null;
  const brush = document.createElement("button");
  brush.type = "button";
  brush.id = "tryon-brush";
  brush.className = "btn btn-secondary";
  brush.textContent = uk ? "Повернути деталі" : "Restore details";
  bar.insertBefore(brush, estimateStatus);
  const palette = document.createElement("div");
  palette.className = "tryon-palette";
  palette.hidden = true;
  const instruction = document.createElement("span");
  instruction.textContent = uk ? "Проведіть по кистях або волоссю на фото" : "Brush over hands or hair in the photo";
  const undo = document.createElement("button");
  undo.type = "button";
  undo.setAttribute("aria-label", uk ? "Скасувати мазок" : "Undo stroke");
  undo.textContent = "↶";
  const diameter = document.createElement("input");
  diameter.type = "range";
  diameter.min = 8; diameter.max = 120; diameter.value = 42;
  diameter.setAttribute("aria-label", uk ? "Розмір пензля" : "Brush size");
  const done = document.createElement("button");
  done.type = "button";
  done.textContent = uk ? "Готово" : "Done";
  palette.append(instruction, undo, diameter, done);
  frame.append(palette);
  // The loupe shows the original under the garment, never the export canvas.
  const loupe = document.createElement("canvas");
  loupe.width = loupe.height = 240;
  loupe.className = "tryon-loupe";
  loupe.setAttribute("aria-hidden", "true");
  loupe.hidden = true;
  frame.append(loupe);
  const lens = loupe.getContext("2d");
  function hideLoupe() {
    if (loupe.hidden) return;
    loupe.hidden = true;
    lens.clearRect(0, 0, loupe.width, loupe.height);
  }
  function magnify(mark) {
    const [x,y] = mark.point;
    const center = loupe.width / 2;
    const zoom = loupe.width / Math.max(112, mark.width * 1.45);
    // Switch sides only after the pointer passes the middle band.
    if (loupe.hidden || x < overlay.width*.35 || x > overlay.width*.65) {
      loupe.classList.toggle("left", x > overlay.width/2);
    }
    lens.clearRect(0, 0, loupe.width, loupe.height);
    lens.save();
    lens.translate(center, center);
    lens.scale(zoom, zoom);
    lens.translate(-x, -y);
    lens.fillStyle = originalPattern;
    lens.fillRect(0, 0, overlay.width, overlay.height);
    lens.restore();
    lens.beginPath();
    lens.arc(center, center, mark.width * zoom / 2, 0, Math.PI * 2);
    lens.strokeStyle = "#241439";
    lens.lineWidth = 7;
    lens.stroke();
    lens.strokeStyle = "white";
    lens.lineWidth = 3;
    lens.stroke();
    loupe.hidden = false;
  }
  function brushMode(active) {
    hideLoupe();
    stroke = null;
    pointers.clear();
    palette.hidden = !active;
    brush.hidden = active || !photoImg || !garment(item.value) || aligning;
    undo.disabled = !strokes.get(item.value)?.length;
    overlay.classList.toggle("brushing", active);
    if (active) split.value = 100;
    compare();
  }
  brush.onclick = () => {
    cancelPose();
    brushMode(true);
    diameter.focus({preventScroll:true});
    frame.scrollIntoView({block:"nearest", behavior:"instant"});
  };
  done.onclick = () => {
    brushMode(false);
    brush.focus({preventScroll:true});
  };
  undo.onclick = () => {
    const history = strokes.get(item.value);
    if (!history?.length) return;
    history.pop();
    undo.disabled = !history.length;
    renderSoon();
  };
  function brushPoint(event) {
    const rect = overlay.getBoundingClientRect();
    return [(event.clientX-rect.left)*overlay.width/rect.width,
            (event.clientY-rect.top)*overlay.height/rect.height];
  }
  overlay.addEventListener("pointerdown", event => {
    if (palette.hidden || stroke || !event.isPrimary || event.button !== 0) return;
    overlay.setPointerCapture(event.pointerId);
    const path = new Path2D();
    const [x,y] = brushPoint(event);
    path.moveTo(x,y);
    path.lineTo(x+.01,y);
    stroke = {id:event.pointerId, path, width:diameter.valueAsNumber, point:[x,y]};
    renderSoon();
  });
  overlay.addEventListener("pointermove", event => {
    if (stroke?.id !== event.pointerId) return;
    stroke.point = brushPoint(event);
    stroke.path.lineTo(...stroke.point);
    renderSoon();
  });
  for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
    overlay.addEventListener(name, event => {
      if (stroke?.id !== event.pointerId) return;
      if (name === "pointerup") {
        stroke.path.lineTo(...brushPoint(event));
        const history = strokes.get(item.value) || [];
        history.push(stroke);
        strokes.set(item.value, history);
        undo.disabled = false;
      }
      stroke = null;
      hideLoupe();
      renderSoon();
    });
  }
  function foreground() {
    const history = strokes.get(item.value);
    if (!photoImg || (!history?.length && !stroke)) return;
    if (!originalPattern) {
      const source = document.createElement("canvas");
      source.width = overlay.width;
      source.height = overlay.height;
      drawSource(source.getContext("2d"), photoImg, photoImg.naturalWidth, photoImg.naturalHeight);
      originalPattern = ctx.createPattern(source, "no-repeat");
    }
    ctx.save();
    ctx.strokeStyle = originalPattern;
    ctx.lineCap = ctx.lineJoin = "round";
    function apply(mark) {
      ctx.lineWidth = mark.width;
      ctx.stroke(mark.path);
    }
    history?.forEach(apply);
    if (stroke) apply(stroke);
    ctx.restore();
    if (stroke) magnify(stroke);
  }
  function alignment(active) {
    cancelPose();
    pose.hidden = active || !photoImg || !garment(item.value) || !window.Worker;
    aligning = active && canAlign();
    estimate.hidden = aligning || !photoImg || !garment(item.value);
    estimateStatus.textContent = "";
    firstPoint = null;
    align.hidden = rotation.hidden = !canAlign();
    notice.hidden = aligning || status.parentElement === frame;
    align.setAttribute("aria-pressed", String(aligning));
    align.textContent = aligning ? (uk ? "Скасувати" : "Cancel")
      : garment(item.value) ? (uk ? "За плечима" : "Align shoulders")
      : (uk ? "За очима" : "Align eyes");
    guide.textContent = !aligning ? "" : garment(item.value)
      ? (uk ? "Торкніться краю одного плеча" : "Tap the tip of one shoulder")
      : (uk ? "Торкніться центру одного ока" : "Tap the centre of either eye");
    overlay.classList.toggle("aligning", aligning);
    photo.disabled = aligning;
    brushMode(false);
  }
  align.addEventListener("click", () => {
    alignment(!aligning);
    if (aligning) frame.scrollIntoView({block: "nearest", behavior: "instant"});
  });
  // Eye alignment belongs to the photo. Manual offsets belong to each item.
  const placements = new Map();
  const sliders = [xShift, yShift, yaw, scale];
  let placedItem = item.value, eyeTilt = 0;
  function applyPlacement(values = [0, 0, 0, 100]) {
    sliders.forEach((control, i) => { control.value = values[i]; });
  }
  function switchPlacement() {
    if (placedItem !== item.value) {
      if (placedItem !== "studio" || studioBytes) {
        placements.set(placedItem, sliders.map(control => control.value));
      }
      if (!garment(placedItem)) eyeTilt = roll.value;
      placedItem = item.value;
      roll.value = garment(placedItem) ? (shoulderFits.get(placedItem)?.tilt ?? 0) : eyeTilt;
      applyPlacement(placements.get(placedItem));
    }
    alignment(false);
  }
  item.addEventListener("input", switchPlacement);
  roll.addEventListener("input", () => {
    if (garment(item.value)) {
      const current = shoulderFits.get(item.value);
      shoulderFits.set(item.value, {...current, tilt:roll.value});
    }
    renderSoon();
  });
  overlay.addEventListener("click", event => {
    if (!aligning) return;
    const rect = overlay.getBoundingClientRect();
    const point = {
      x: (event.clientX - rect.left) * overlay.width / rect.width,
      y: (event.clientY - rect.top) * overlay.height / rect.height
    };
    if (!firstPoint) {
      firstPoint = point;
      guide.textContent = garment(item.value)
        ? (uk ? "Тепер торкніться краю другого плеча" : "Now tap the other shoulder tip")
        : (uk ? "Тепер торкніться центру другого ока" : "Now tap the centre of the other eye");
      renderSoon();
      return;
    }
    const [a, b] = point.x < firstPoint.x ? [point, firstPoint] : [firstPoint, point];
    fitPoints(a, b);
  });
  function fitPoints(a, b) {
    const dx = b.x - a.x, dy = b.y - a.y;
    const span = shoulders[item.value]?.[0] ?? 124;
    if (dx < (garment(item.value) ? 60 : 24) || Math.abs(dy) > dx) {
      guide.textContent = garment(item.value)
        ? (uk ? "Уточніть положення другого плеча" : "Check the second shoulder position")
        : (uk ? "Уточніть положення другого ока" : "Check the second eye position");
      return;
    }
    // The lens centres are 124 canvas units apart at the default model scale.
    split.value = 100;
    const anchor = {cx: (a.x + b.x) / 2, cy: (a.y + b.y) / 2, s: Math.hypot(dx, dy) / span};
    roll.value = Math.round(Math.atan2(dy, dx) * 180 / Math.PI);
    if (garment(item.value)) shoulderFits.set(item.value, {anchor, tilt:roll.value});
    else fit = anchor;
    xShift.value = yShift.value = yaw.value = 0;
    scale.value = 100;
    alignment(false);
  }
  alignment(false);

  let renderer = null, loading = false, wanted = !navigator.connection?.saveData;
  let visible = true;
  // Only direct Orysa Studio exports. No file URLs or model paths go to the server.
  const studio = document.createElement("div");
  studio.className = "tryon-studio";
  const glb = document.createElement("input");
  glb.type = "file";
  glb.id = "tryon-glb";
  glb.accept = ".glb";
  glb.hidden = true;
  const chooseModel = document.createElement("button");
  chooseModel.type = "button";
  chooseModel.className = "btn btn-secondary";
  // Keep one validated export in this page only. Release GPU resources on each switch.
  let studioBytes = null;
  chooseModel.onclick = () => {
    if (studioBytes && !custom()) importModel(studioBytes);
    else glb.click();
  };
  const removeModel = document.createElement("button");
  removeModel.type = "button";
  removeModel.className = "btn btn-secondary";
  removeModel.textContent = uk ? "Прибрати" : "Remove";
  const studioStatus = document.createElement("span");
  studioStatus.setAttribute("role", "status");
  studio.append(glb, chooseModel, removeModel, studioStatus);
  choices.after(studio);
  let lastPreset = item.value, importId = 0;
  const custom = () => item.value === "studio";
  function selectModel(kind) {
    item.value = kind;
    item.dispatchEvent(new Event("input", {bubbles:true}));
  }
  function releaseModel() {
    importId++;
    chooseModel.disabled = false;
    studioStatus.textContent = "";
    renderer?.clearStudio?.();
    item.querySelector('option[value="studio"]')?.remove();
  }
  removeModel.onclick = () => {
    strokes.delete("studio");
    placements.delete("studio");
    shoulderFits.delete("studio");
    studioBytes = null;
    if (custom()) selectModel(lastPreset);
    else {
      releaseModel();
      updateMode();
    }
    chooseModel.focus({preventScroll:true});
  };
  item.addEventListener("input", () => {
    if (custom()) return;
    releaseModel();
    lastPreset = item.value;
    if (!wanted && renderer) stopRenderer();
  });
  glb.onchange = async () => {
    const file = glb.files[0];
    glb.value = "";
    if (!file) return;
    if (!/\.glb$/i.test(file.name) || !file.size || file.size > 8 * 1024 * 1024) {
      studioStatus.textContent = T.studioInvalid;
      return;
    }
    await importModel(file.arrayBuffer());
  };
  async function importModel(source) {
    const id = ++importId;
    chooseModel.disabled = true;
    studioStatus.textContent = T.studioLoading;
    try {
      const [bytes] = await Promise.all([source, loadAvatarChunks()]);
      if (id !== importId || !visible) return;
      renderer ||= window.OrysaAvatar3D.createTryOnRenderer();
      try { renderer.setStudio(bytes); }
      catch {
        if (!wanted && !custom()) stopRenderer();
        studioStatus.textContent = T.studioInvalid;
        return;
      }
      if (custom() && studioBytes !== bytes) {
        strokes.delete("studio");
        shoulderFits.delete("studio");
        roll.value = 0;
        applyPlacement();
      }
      studioBytes = bytes;
      if (!custom()) item.add(new Option(T.studioOpen, "studio"));
      split.value = 100;
      selectModel("studio");
      studioStatus.textContent = T.studioLocal;
    } catch {
      if (id === importId) studioStatus.textContent = T.itemFailed;
    } finally {
      if (id === importId) chooseModel.disabled = false;
    }
  }
  function updateMode() {
    chooseModel.textContent = custom() ? T.studioReplace : studioBytes
      ? (uk ? "Повернути мою річ" : "Restore my item")
      : (uk ? "+ Моя річ GLB" : "+ My GLB item");
    removeModel.hidden = !studioBytes;
    color.parentElement.hidden = custom();
    if (selectedName.textContent !== item.selectedOptions[0].text) {
      selectedName.textContent = item.selectedOptions[0].text;
      angleLabel.textContent = modelFile(item.value) ? T.fitAngle + " " : originalLabel;
      const active = choices.querySelector('[value="' + item.value + '"]');
      if (active) {
        const motion = !matchMedia("(prefers-reduced-motion: reduce)").matches;
        choices.scrollTo({left:active.offsetLeft - (choices.clientWidth - active.offsetWidth) / 2,
          behavior:motion ? "smooth" : "instant"});
        if (motion && overlay.animate) overlay.animate([{opacity:.7}, {opacity:1}], {duration:150});
      }
    }
    for (const button of choices.children) {
      button.setAttribute("aria-pressed", String(button.value === item.value));
    }
    mode.hidden = custom() || !dimensions[item.value];
    mode.disabled = loading;
    mode.setAttribute("aria-pressed", String(ready3D()));
    mode.textContent = ready3D() ? "3D" : "2D";
    if (mode.hidden) notice.textContent = "";
  }
  function stopRenderer() {
    if (custom()) {
      item.value = lastPreset;
      releaseModel();
      switchPlacement();
    }
    renderer?.dispose();
    renderer = null;
    updateMode();
  }
  function fallback() {
    wanted = false;
    stopRenderer();
    notice.textContent = T.fitFallback;
  }
  async function enableRenderer() {
    updateMode();
    if (!visible || mode.hidden || !wanted || loading || ready3D()) return;
    loading = true;
    updateMode();
    const kind = item.value;
    notice.textContent = T.fitLoading;
    try {
      await loadAvatarChunks();
      if (visible && wanted && item.value === kind) {
        renderer ||= window.OrysaAvatar3D.createTryOnRenderer();
        if (modelFile(kind)) {
          await renderer.prepareGarment(kind, versioned("/static/models/" + modelFile(kind) + ".glb"));
        }
      }
      notice.textContent = "";
    } catch {
      if (visible && item.value === kind) fallback();
    } finally {
      loading = false;
      if (kind !== item.value) {
        notice.textContent = "";
        enableRenderer();
      }
      updateMode();
      if (visible) renderSoon();
    }
  }
  mode.addEventListener("click", () => {
    wanted = !renderer;
    notice.textContent = "";
    if (wanted) enableRenderer();
    else stopRenderer();
    renderSoon();
  });
  item.addEventListener("input", enableRenderer);
  function drawSource(context, source, sw, sh) {
    const w = overlay.width, h = overlay.height;
    const zoom = Math.max(w / sw, h / sh);
    const dx = (w - sw * zoom) / 2, dy = (h - sh * zoom) / 2;
    context.drawImage(source, dx, dy, sw * zoom, sh * zoom);
    return {dx, dy, zoom};
  }
  function draw(full = false) {
    const w = overlay.width, h = overlay.height;
    ctx.clearRect(0, 0, w, h);
    const live = stream && video.readyState >= 2 && video.videoWidth && video.videoHeight;
    const source = photoImg || (live ? video : null);
    let target = { cx: w / 2, cy: h * 0.38, s: 1.35 };
    if (source) {
      const sw = photoImg ? source.naturalWidth : video.videoWidth;
      const sh = photoImg ? source.naturalHeight : video.videoHeight;
      ctx.save();
      if (!photoImg) { ctx.translate(w, 0); ctx.scale(-1, 1); }
      const {dx,dy,zoom} = drawSource(ctx, source, sw, sh);
      ctx.restore();
      // Use the same crop and mirror for the detection box and the camera frame.
      if (face && live && !photoImg) target = {
        cx: w - dx - (face.x + face.width / 2) * zoom,
        cy: dy + (face.y + face.height * 0.38) * zoom,
        s: face.width * zoom / 220
      };
    }
    if (aligning) {
      if (firstPoint) {
        ctx.save();
        ctx.beginPath();
        ctx.arc(firstPoint.x, firstPoint.y, 14, 0, Math.PI * 2);
        ctx.lineWidth = 8; ctx.strokeStyle = "#4216ae"; ctx.stroke();
        ctx.lineWidth = 4; ctx.strokeStyle = "#fff"; ctx.stroke();
        ctx.restore();
      }
      return;
    }
    const placement = photoImg && shoulderFits.get(item.value);
    const shoulder = placement?.anchor;
    const arms = ready3D() && placement?.arms;
    if (fit && canAlign() && !garment(item.value)) target = fit;
    if (item.value === "sneakers") {
      target = {cx: w / 2, cy: h * .80, s: 1.2};
    } else if (shoulder) {
      // The hoodie's rig spans 174 canvas units between shoulder joints.
      target = arms ? {...shoulder, s:shoulder.s * shoulders.hoodie[0] / (174 * 1.16)} : shoulder;
    } else if (garment(item.value) && !(live && face)) {
      target.cy = h * .10;
      target.s = 1.18;
    }
    // Keep the same response time on 30, 60 and 120 Hz displays.
    const now = performance.now();
    if (!smooth || !live) smooth = target;
    else {
      const weight = 1 - Math.exp(-(now - lastDraw) / 40);
      for (const key of ["cx", "cy", "s"]) smooth[key] += (target[key] - smooth[key]) * weight;
    }
    lastDraw = now;
    const cx = smooth.cx + Number(xShift.value);
    const s = smooth.s * Number(scale.value) / 100;
    // The necklace rests at the neck, below the eye-centred fitting origin.
    const pivotY = smooth.cy + Number(yShift.value);
    // Lower the raised hood rim below the chin on a front-view photo.
    const offset = arms ? -165 : shoulder ? -shoulders[item.value][1] : item.value === "necklace" ? 85 : 0;
    const cy = pivotY + offset * s;
    const yawRad = Number(yaw?.value || 0) * Math.PI / 180;
    ctx.save();
    if (photoImg && !full && split.valueAsNumber < 100) {
      ctx.beginPath();
      ctx.rect(0, 0, w * split.valueAsNumber / 100, h);
      ctx.clip();
    }
    if (canAlign() && Number(roll.value)) {
      ctx.translate(cx, pivotY);
      ctx.rotate(Number(roll.value) * Math.PI / 180);
      ctx.translate(-cx, -pivotY);
    }
    if (ready3D() && dimensions[item.value]) {
      try {
        const image = custom()
          ? renderer.render("studio", "#ffffff", yawRad + Math.PI)
          : renderer.render(item.value, color.value, yawRad, arms);
        const size = dimensions[item.value] * s;
        const top = item.value === "hoodie" ? cy + 12 * s :
          garment(item.value) ? cy + 88 * s : cy - size / 2;
        ctx.drawImage(image, cx - size / 2, top, size, size);
        ctx.restore();
        foreground();
        return;
      } catch {
        fallback();
      }
    }
    // Canvas fallback for unsupported devices and items without a mesh.
    const persp = Math.max(0.45, Math.cos(yawRad));
    ctx.translate(cx + Math.sin(yawRad) * 26 * s, cy);
    ctx.scale(persp, 1);
    ctx.translate(-cx, -cy);
    ctx.shadowColor = "rgba(18,16,26,0.35)";
    ctx.shadowBlur = 14 * s; ctx.shadowOffsetY = 6 * s;
    ctx.strokeStyle = color.value; ctx.fillStyle = color.value;
    ctx.lineWidth = 9 * s; ctx.lineCap = "round";
    if (item.value === "glasses" || item.value === "sunglasses") {
      for (const dx of [-62, 62]) {
        ctx.beginPath(); ctx.ellipse(cx + dx * s, cy, 52 * s, 38 * s, 0, 0, Math.PI * 2);
        if (item.value === "sunglasses") { ctx.globalAlpha = 0.88; ctx.fill(); ctx.globalAlpha = 1; }
        ctx.stroke();
      }
      ctx.beginPath(); ctx.moveTo(cx - 12 * s, cy - 8 * s); ctx.lineTo(cx + 12 * s, cy - 8 * s); ctx.stroke();
    } else if (item.value === "cap") {
      ctx.beginPath(); ctx.ellipse(cx, cy - 78 * s, 118 * s, 72 * s, 0, Math.PI, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.ellipse(cx, cy - 72 * s, 150 * s, 24 * s, 0, 0, Math.PI * 2); ctx.fill();
    } else if (item.value === "headphones") {
      ctx.beginPath(); ctx.ellipse(cx, cy - 12 * s, 122 * s, 118 * s, 0, Math.PI, Math.PI * 2); ctx.stroke();
      for (const dx of [-122, 122]) {
        ctx.beginPath(); ctx.roundRect(cx + dx * s - 24 * s, cy - 42 * s, 48 * s, 92 * s, 22 * s); ctx.fill();
      }
    }
    else if (item.value === "earrings") {
      for (const dx of [-118, 118]) {
        ctx.beginPath(); ctx.arc(cx + dx * s, cy + 58 * s, 10 * s, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.ellipse(cx + dx * s, cy + 102 * s, 16 * s, 26 * s, 0, 0, Math.PI * 2);
        ctx.globalAlpha = 0.9; ctx.fill(); ctx.globalAlpha = 1;
        ctx.fillStyle = "rgba(255,255,255,0.55)";
        ctx.beginPath(); ctx.ellipse(cx + dx * s - 5 * s, cy + 92 * s, 5 * s, 9 * s, -0.4, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = color.value;
      }
    } else if (item.value === "necklace") {
      ctx.beginPath();
      ctx.ellipse(cx, cy + 96 * s, 96 * s, 74 * s, 0, Math.PI * 0.12, Math.PI * 0.88);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(cx, cy + 168 * s);
      ctx.lineTo(cx - 18 * s, cy + 196 * s); ctx.lineTo(cx, cy + 232 * s);
      ctx.lineTo(cx + 18 * s, cy + 196 * s); ctx.closePath(); ctx.fill();
    }
    else if (garment(item.value) && item.value !== "hoodie") {
      ctx.translate(cx, cy + 105 * s);
      ctx.scale(s, s);
      const dress = item.value === "dress";
      const silhouette = new Path2D(dress
        ? "M-55 0 Q0 45 55 0 L97 12 130 86 90 103 74 80 64 182 Q98 280 162 493 Q0 532 -162 493 Q-98 280 -64 182 L-74 80 -90 103 -130 86 -97 12 Z"
        : "M-56 0 Q0 45 56 0 L170 40 220 355 160 367 121 142 132 392 Q0 406 -132 392 L-121 142 -160 367 -220 355 -170 40 Z");
      ctx.fill(silhouette);
      ctx.shadowColor = "transparent";
      ctx.clip(silhouette);
      const folds = ctx.createLinearGradient(-160, 0, 160, 0);
      for (const [stop, tone] of [[0,"#0005"],[.28,"#fff3"],[.5,"#0002"],[.68,"#fff2"],[1,"#0005"]]) {
        folds.addColorStop(stop, tone);
      }
      ctx.fillStyle = folds;
      ctx.fillRect(-230, 0, 460, 530);
      ctx.strokeStyle = "#0005";
      ctx.lineWidth = 4;
      ctx.stroke(new Path2D(dress ? "M-66 182 Q0 192 66 182" : "M0 22V400 M-115 284l60 34 M115 284l-60 34"));
    }
    else if (item.value === "hoodie") {
      ctx.globalAlpha = 0.92;
      ctx.beginPath();
      ctx.roundRect(cx - 150 * s, cy + 105 * s, 300 * s, 330 * s, 70 * s);
      ctx.fill(); ctx.globalAlpha = 1;
      ctx.beginPath(); ctx.ellipse(cx, cy + 105 * s, 82 * s, 46 * s, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.roundRect(cx - 78 * s, cy + 330 * s, 156 * s, 72 * s, 24 * s); ctx.stroke();
    } else if (item.value === "sneakers") {
      for (const dx of [-92, 92]) {
        ctx.beginPath();
        ctx.roundRect(cx + dx * s - 82 * s, cy - 31 * s, 164 * s, 62 * s, 28 * s);
        ctx.fill();
        ctx.fillStyle = "#FAF6F0";
        ctx.fillRect(cx + dx * s - 82 * s, cy + 15 * s, 164 * s, 14 * s);
        ctx.fillStyle = color.value;
      }
    }
    ctx.restore();
    foreground();
  }
  function loop() {
    draw();
    // Цикл лише поки жива камера: статичне фото й порожній екран
    // не мають крутити requestAnimationFrame вічно (батарея).
    raf = stream ? requestAnimationFrame(loop) : 0;
  }
  function renderSoon() {
    if (!raf && !paint) paint = requestAnimationFrame(() => { paint = 0; draw(); });
  }
  function distance() {
    const [a, b] = pointers.values();
    return Math.hypot(a.x - b.x, a.y - b.y);
  }
  let pinch;
  overlay.addEventListener("pointerdown", e => {
    if (!palette.hidden || aligning || e.button !== 0 || pointers.size >= 2) return;
    overlay.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY,
      left: Number(xShift.value), top: Number(yShift.value) });
    if (pointers.size === 2) pinch = Number(scale.value) / Math.max(1, distance());
  });
  overlay.addEventListener("pointermove", e => {
    const point = pointers.get(e.pointerId);
    if (!point) return;
    if (pointers.size === 2) {
      point.x = e.clientX; point.y = e.clientY;
      scale.value = Math.round(distance() * pinch);
    } else {
      const rect = overlay.getBoundingClientRect();
      xShift.value = Math.round(point.left + (e.clientX - point.x) * overlay.width / rect.width);
      yShift.value = Math.round(point.top + (e.clientY - point.y) * overlay.height / rect.height);
    }
    renderSoon();
  });
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
    overlay.addEventListener(event, e => {
      if (!pointers.delete(e.pointerId)) return;
      for (const p of pointers.values()) {
        p.left = Number(xShift.value); p.top = Number(yShift.value);
      }
    });
  }
  reset.addEventListener("click", () => {
    strokes.delete(item.value);
    if (garment(item.value)) shoulderFits.delete(item.value);
    else fit = null;
    roll.value = 0;
    split.value = 100;
    alignment(false);
    xShift.value = yShift.value = yaw.value = 0;
    scale.value = 100;
    renderSoon();
  });
  function releaseUrl() {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = null;
  }
  // Keep the current fitting until its replacement is ready.
  function setPhoto(image) {
    photoImg = image;
    originalPattern = null;
    strokes.clear();
    placements.clear();
    shoulderFits.clear();
    eyeTilt = 0;
    applyPlacement();
    fit = null;
    roll.value = 0;
    split.value = 100;
    alignment(false);
  }
  function sourceError(message) {
    notice.before(status);
    notice.hidden = true;
    status.textContent = message;
  }
  const stopLabel = stop.textContent;
  function release({keepPhoto = false} = {}) {
    generation++;
    pointers.clear();
    clearTimeout(detectTimer);
    cancelAnimationFrame(raf); raf = 0;
    cancelAnimationFrame(paint); paint = 0;
    stream?.getTracks().forEach(t => t.stop());
    video.srcObject = null;
    stream = face = smooth = detector = null;
    photo.after(status);
    if (!keepPhoto) setPhoto(null);
    else alignment(false);
    releaseUrl();
    starting = start.hidden = start.disabled = false;
    stop.hidden = true;
    stop.textContent = stopLabel;
    clear.hidden = photo.hidden = !photoImg;
    status.textContent = "";
    draw();
  }
  let tracking = 0;
  function resetTracking() {
    tracking++;
    clearTimeout(detectTimer);
    face = smooth = null;
    if (!stream || starting) return;
    status.textContent = T.cameraManual;
    if (item.value === "sneakers" || !window.FaceDetector) return;
    try {
      detector ??= new FaceDetector({ fastMode: true });
    } catch { return; }
    detect(generation, tracking);
  }
  item.addEventListener("input", resetTracking);
  async function detect(id, run, misses = 0, failures = 0) {
    if (id !== generation || run !== tracking || !stream) return;
    let box;
    try {
      const faces = await detector.detect(video);
      box = faces[0]?.boundingBox;
      failures = 0;
    } catch {
      failures++;
    }
    if (id !== generation || run !== tracking) return;
    // A blink or a single dropped sample should not recenter the accessory.
    if (box) {
      face = box;
      misses = 0;
    } else if (++misses >= 2) {
      face = null;
    }
    const message = face ? T.cameraTracked : T.cameraManual;
    if (status.textContent !== message) status.textContent = message;
    if (failures < 3) detectTimer = setTimeout(() => detect(id, run, misses, failures), 180);
  }
  function stopCamera() {
    release({keepPhoto:true});
    status.textContent = T.cameraOff;
  }
  start.addEventListener("click", async () => {
    if (starting || stream) return;
    release({keepPhoto:true});
    const id = generation;
    starting = start.hidden = true;
    stop.textContent = uk ? "Скасувати" : "Cancel";
    stop.hidden = false;
    status.textContent = T.cameraPending;
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user" }, audio: false });
      if (id !== generation) {
        media.getTracks().forEach(track => track.stop());
        return;
      }
      stream = media;
      media.getVideoTracks()[0]?.addEventListener("ended", () => {
        if (id === generation) stopCamera();
      });
      video.srcObject = media;
      await video.play();
      if (id !== generation) return;
      setPhoto(null);
      clear.hidden = true;
      stop.textContent = stopLabel;
      starting = false;
      photo.hidden = false;
      resetTracking();
      loop();
    } catch (error) {
      if (id !== generation) return;
      release({keepPhoto:true});
      sourceError(error?.name === "NotAllowedError" ? T.cameraDenied : T.cameraFailed);
    }
  });
  stop.addEventListener("click", stopCamera);
  clear.addEventListener("click", () => release());
  window.addEventListener("pagehide", () => {
    visible = false;
    studioBytes = null;
    if (!custom()) releaseModel();
    stopRenderer();
    release();
  });
  window.addEventListener("pageshow", e => {
    if (!e.persisted) return;
    visible = true;
    enableRenderer();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && (stream || starting)) stopCamera();
  });
  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    fileInput.value = "";
    release({keepPhoto:true});
    const id = generation;
    const img = new Image();
    img.onload = () => {
      if (id !== generation) return;
      releaseUrl();
      setPhoto(img);
      clear.hidden = photo.hidden = false;
      status.textContent = T.photoLocal;
      draw();
    };
    img.onerror = () => {
      if (id !== generation) return;
      releaseUrl();
      sourceError(T.fitFailed);
    };
    objectUrl = URL.createObjectURL(file);
    img.src = objectUrl;
  });
  photo.addEventListener("click", () => {
    if (aligning || (!stream && !photoImg)) return;
    draw(true);
    const link = document.createElement("a");
    link.href = overlay.toDataURL("image/png");
    if (photoImg && split.valueAsNumber < 100) draw();
    link.download = "orysa-tryon.png"; link.click();
  });
  for (const el of [item, color, scale, xShift, yShift, yaw])
    el.addEventListener("input", renderSoon);
  draw();
  enableRenderer();
})();

// Доступність: помилка форми отримує фокус і звʼязується з полями.
(() => {
  const alertBox = document.getElementById("form-error");
  if (alertBox) {
    document.querySelectorAll("main form input, main form textarea, main form select")
      .forEach((field) => {
        if (field.type === "hidden") return;
        const described = (field.getAttribute("aria-describedby") || "")
          .split(/\s+/).filter(Boolean);
        if (!described.includes("form-error")) described.push("form-error");
        field.setAttribute("aria-describedby", described.join(" "));
        // Порожнє необовʼязкове поле — не помилка; позначаємо лише
        // обовʼязкові порожні, решту сервер уже описав у alert.
        if (field.required && !field.value) {
          field.setAttribute("aria-invalid", "true");
        }
      });
    alertBox.focus();
  }
  window.orysaAnnounce = (text) => {
    const region = document.getElementById("live-region");
    if (region) { region.textContent = ""; requestAnimationFrame(() => { region.textContent = text; }); }
  };
})();

// One small, lazy-loaded original ringtone. No network or audio work until
// the server confirms a ring. A blocked autoplay can be retried on a tap.
window.orysaRingtone?.stop();
window.orysaRingtone=(()=>{
  let audio=null,owner=null,blocked=false,attempt=0;
  const pause=()=>{attempt++;audio?.pause();};
  function sound(){
    if(owner===null||document.hidden||!audio||!audio.paused)return;
    const ticket=++attempt;
    audio.play().then(()=>{if(ticket===attempt)blocked=false;})
      .catch(()=>{if(ticket===attempt)blocked=true;});
  }
  function stop(id){
    if(id!==undefined&&owner!==id)return;
    owner=null;blocked=false;pause();
    if(audio){audio.removeAttribute("src");audio.load();audio=null;}
  }
  function start(id,incoming=true){
    if(!Number.isSafeInteger(Number(id)))return;
    id=Number(id);
    if(owner===id){if(!blocked)sound();return;}
    stop();
    window.orysaSound?.stop();
    owner=id;
    audio=new Audio("/static/orysa-ring.mp3");
    audio.loop=true;audio.preload="none";audio.volume=incoming?.65:.28;
    sound();
  }
  document.addEventListener("pointerdown",()=>{if(blocked)sound();},{capture:true});
  document.addEventListener("visibilitychange",()=>document.hidden?pause():sound());
  window.addEventListener("pagehide",()=>stop());
  window.addEventListener("orysa:depart",()=>stop());
  return {start,stop,get active(){return owner!==null;}};
})();
// Вхідні дзвінки: банер лише для взаємних підписників (сервер перевіряє).
(() => {
  if (!document.querySelector('meta[name="csrf-token"]')) return;
  let banner = null, expiry = null;
  // Chat supplies a hint only. Confirm via the existing authenticated call
  // endpoint before showing a banner, including after cancellation.
  let lastHint = 0;
  document.addEventListener("orysa:ring", ({detail}) => {
    if (document.hidden || !Number.isSafeInteger(detail) || detail <= lastHint ||
        pollInFlight || banner?.dataset.callId === String(detail)) return;
    lastHint = detail;
    poll();
  });
  function clearBanner() {
    clearTimeout(expiry);
    if(banner)window.orysaRingtone?.stop(Number(banner.dataset.callId));
    banner?.remove();
    banner = null;
  }
  function showCall(call) {
    if (!Number.isSafeInteger(call?.id) || call.id <= 0 ||
        (location.pathname.startsWith("/calls/") &&
         new URLSearchParams(location.search).get("incoming") === String(call.id))) {
      clearBanner();
      return;
    }
    if (banner?.dataset.callId === String(call.id)) return;
    clearBanner();
    const current = banner = document.createElement("aside");
    current.className = "incoming-call";
    current.dataset.callId = String(call.id);
    current.setAttribute("aria-label", T.incomingCall);
    const link = document.createElement("a");
    link.href = "/calls/" + encodeURIComponent(call.from) +
      "?incoming=" + call.id + "&mode=" + encodeURIComponent(call.mode);
    const name = document.createElement("strong");
    name.dir = "auto";
    name.textContent = call.name || call.from;
    const mode = document.createElement("span");
    mode.textContent = T.callTypes[call.mode] || T.incomingCall;
    const title = name.textContent + " · " + mode.textContent;
    link.setAttribute("aria-label", T.openIncoming + " · " + title);
    const icon = document.createElement("span");
    icon.className = "incoming-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = '<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 3h3l2 5-2 2a14 14 0 0 0 6 6l2-2 5 2v3a2 2 0 0 1-2 2A18 18 0 0 1 3 5a2 2 0 0 1 2-2Z"/><path d="M15 3a7 7 0 0 1 6 6m-6-2a3 3 0 0 1 2 2"/></svg>';
    link.append(icon, name, mode);
    const decline = document.createElement("button");
    decline.type = "button";
    decline.textContent = T.declineCall;
    const error = document.createElement("span");
    error.setAttribute("role", "status");
    decline.onclick = async () => {
      if (decline.disabled || banner !== current) return;
      decline.disabled = true;
      error.textContent = "";
      const request = new AbortController();
      const timeout = setTimeout(() => request.abort(), 8000);
      try {
        const result = await postJson("/calls/" + call.id + "/decline", {}, request.signal);
        if (!result.ok || result.status !== "declined") throw new Error(T.requestError);
        if (banner !== current) return;
        clearBanner();
        // Ignore an earlier poll that still listed the declined call.
        resume();
      } catch {
        if (banner !== current) return;
        decline.disabled = false;
        error.textContent = T.declineError;
        resume();
      } finally {
        clearTimeout(timeout);
      }
    };
    current.append(link, decline, error);
    document.body.append(current);
    window.orysaRingtone?.start(call.id);
    window.orysaAnnounce?.(title);
    expiry = setTimeout(clearBanner, 60000);
  }
  // Backoff: офлайн або помилки сервера не мають бити запитами кожні
  // 5 с — інтервал росте до хвилини й скидається після успіху.
  let pendingCall = false, pollDelay = 5000, pollTimer = null, pollInFlight = null;
  const schedule = () => {
    clearTimeout(pollTimer);
    pollTimer = setTimeout(poll, pollDelay);
  };
  function updateBadge(target, count) {
    if (!target || !Number.isSafeInteger(count)) return;
    const host = target.querySelector(".bn-icon") || target;
    let badge = host.querySelector(".badge");
    const label = (target.getAttribute("aria-label") || "").replace(/ \(\d+\)$/, "");
    if (label) target.setAttribute("aria-label", label + (count ? " (" + count + ")" : ""));
    if (!count) return badge?.remove();
    if (!badge) {
      badge = document.createElement("span");
      badge.className = "badge";
      badge.setAttribute("aria-hidden","true");
      host.append(badge);
    }
    if (badge.textContent !== String(count)) badge.textContent = String(count);
  }
  const poll = () => {
    // Прихована вкладка не поллить: економія батареї й навантаження;
    // при поверненні — миттєва перевірка нижче.
    if (pollInFlight) return;
    if (document.hidden) return;
    const request = pollInFlight = new AbortController();
    const deadline = setTimeout(() => request.abort(), 8000);
    const headers = {"Accept":"application/json"};
    if (location.pathname === "/messages") headers["X-Orysa-Inbox"] = "1";
    fetch("/api/poll", { signal: request.signal, cache:"no-store", headers })
      .then((r) => {
        if (!r.ok) throw new Error("poll");
        return r.json();
      })
      .then((data) => {
        if (request !== pollInFlight) return;
        pollDelay = 5000;
        // One successful read can resume chat even if the phone missed "online".
        window.dispatchEvent(new Event("orysa:reachable"));
        const current = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
        if (data.viewer && current !== "/profile/" + data.viewer) return;
        updateBadge(document.querySelector('.bottom-nav a[href="/messages"]'), data.unread_messages);
        updateBadge(document.querySelector('header.topbar a[href="/notifications"]'), data.unread_notifications);
        if (data.viewer) window.dispatchEvent(new CustomEvent("orysa:counts", {detail:data}));
        if (navigator.setAppBadge) {
          const total = data.unread_total ?? ((data.unread_messages || 0) + (data.unread_notifications || 0));
          if (total > 0) navigator.setAppBadge(total).catch(() => {});
          else if (navigator.clearAppBadge)
            navigator.clearAppBadge().catch(() => {});
        }
        showCall(data.incoming?.[0]);
      })
      .catch(() => { if (request === pollInFlight) pollDelay = Math.min(pollDelay * 2, 60000); })
      .finally(() => {
        clearTimeout(deadline);
        if (request !== pollInFlight) return;
        pollInFlight = null;
        const repeat = pendingCall && pollDelay === 5000;
        pendingCall = false;
        if (repeat) poll();
        else schedule();
      });
  };
  function stopPoll() {
    clearTimeout(pollTimer);
    pollInFlight?.abort();
    pollInFlight = null;
    pendingCall = false;
  }
  function resume(event) {
    stopPoll();
    pollDelay = 5000;
    if (!document.hidden && event?.type !== "offline") poll();
    else {
      clearBanner();
      if (!document.hidden) schedule();
    }
  }
  document.addEventListener("visibilitychange", resume);
  addEventListener("pagehide", stopPoll);
  addEventListener("online", resume);
  addEventListener("offline", resume);
  addEventListener("pageshow", e => { if (e.persisted) resume(); });
  // Wakeups only. Existing authenticated reads remain authoritative.
  const endpoint = document.querySelector('meta[name="orysa-events"]')?.content;
  if (endpoint && window.WebSocket) {
    let socket, retry, deadline, backoff = 1000;
    function stop() {
      clearTimeout(retry);
      clearTimeout(deadline);
      const old = socket;
      socket = null;
      old?.close();
    }
    function connect() {
      if (socket || document.hidden || !navigator.onLine) return;
      clearTimeout(retry);
      const url = new URL(endpoint, location.origin);
      url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
      let ws;
      try { ws = socket = new WebSocket(url); }
      catch { return; }
      deadline = setTimeout(() => ws.close(), 7000);
      ws.onopen = () => {
        if (ws !== socket) return;
        clearTimeout(deadline);
        backoff = 1000;
      };
      ws.onmessage = ({data}) => {
        if (ws !== socket || document.hidden) return;
        if (data === "ring" || data === "call") {
          if (pollInFlight) pendingCall = true;
          else {
            pollDelay = 5000;
            poll();
          }
        }
        if (["message", "signal", "call"].includes(data))
          window.dispatchEvent(new Event("orysa:" + data));
      };
      ws.onclose = ({code}) => {
        if (ws !== socket) return;
        stop();
        if (code === 1008) return;
        retry = setTimeout(connect, backoff + Math.random() * 800);
        backoff = Math.min(60000, backoff * 2);
      };
    }
    document.addEventListener("visibilitychange", () => document.hidden ? stop() : connect());
    addEventListener("pagehide", stop);
    addEventListener("offline", stop);
    addEventListener("pageshow", connect);
    addEventListener("online", connect);
    connect();
  }
  poll();
})();

// A fade-in or an undecoded first frame can produce an entirely black
// automatic preview. Test a tiny thumbnail, never read back a full frame.
function blankVideoCover(source) {
  const sample = document.createElement("canvas");
  sample.width = sample.height = 8;
  const context = sample.getContext("2d");
  context.drawImage(source, 0, 0, 8, 8);
  return !context.getImageData(0, 0, 8, 8).data.some((channel, i) => i % 4 !== 3 && channel > 18);
}

// Decode only visible covers. Never seek the actual player: the
// chosen frame belongs to the original, not the trimmed playback timeline.
function bindVideoCover(video, at = Number(video.dataset.coverAt)) {
  const connection = navigator.connection;
  if (!(at > 0) || !window.IntersectionObserver || connection?.saveData ||
      /2g/.test(connection?.effectiveType || "")) return;
  const source = video.src;
  let probe, timer, fallback, frame, paint;
  function release() {
    clearTimeout(timer);
    clearTimeout(fallback);
    cancelAnimationFrame(paint);
    if (!probe) return;
    if (frame != null) probe.cancelVideoFrameCallback?.(frame);
    frame = null;
    probe.onloadedmetadata = probe.onseeked = probe.onerror = null;
    probe.removeAttribute("src");
    probe.load();
    probe = null;
  }
  function finish() {
    observer.disconnect();
    video.removeEventListener("play", finish);
    release();
  }
  const observer = new IntersectionObserver(entries => {
    if (!entries[entries.length - 1].isIntersecting) return release();
    if (!video.paused || video.played.length) return finish();
    if (probe) return;
    const decoder = probe = document.createElement("video");
    probe.muted = probe.playsInline = true;
    probe.preload = "metadata";
    probe.onerror = finish;
    // A seek can complete before the requested frame is available to canvas.
    // Listen before seeking, including for a paused video with just one frame.
    let sought = false, presented = false, retried = false, target = at;
    const onFrame = (_, metadata) => {
      if (probe !== decoder) return;
      frame = null;
      // The initial frame can still arrive while the seek is in progress.
      if (decoder.seeking || (metadata.mediaTime === 0 && target > 0.1)) {
        frame = decoder.requestVideoFrameCallback(onFrame);
        return;
      }
      presented = true;
      if (sought) capture();
    };
    function seek(time) {
      sought = presented = false;
      if (frame != null) decoder.cancelVideoFrameCallback?.(frame);
      clearTimeout(fallback);
      cancelAnimationFrame(paint);
      target = time;
      frame = decoder.requestVideoFrameCallback?.(onFrame);
      decoder.currentTime = time;
    }
    probe.onloadedmetadata = () => {
      if (!(at < probe.duration)) return finish();
      seek(at);
    };
    probe.onseeked = () => {
      sought = true;
      if (presented) return capture();
      // Some browsers do not present frames for detached videos.
      const afterPaint = () => {
        if (probe !== decoder) return;
        paint = requestAnimationFrame(() => {
          if (probe === decoder) paint = requestAnimationFrame(capture);
        });
      };
      if (frame == null) afterPaint();
      else fallback = setTimeout(afterPaint, 350);
    };
    function capture() {
      if (probe !== decoder || decoder.seeking || !sought) return;
      let retry = false;
      try {
        if (!video.paused || !probe.videoWidth || !probe.videoHeight) return;
        // Only automatic home-feed covers may move. Keep Studio selections,
        // the real player's position, and the source's trim boundaries intact.
        if (!retried && !video.dataset.coverAt && video.closest("article.post") && blankVideoCover(probe)) {
          const end = Math.min(probe.duration, Number(video.dataset.trimEnd) || Infinity);
          const next = at + Math.min(1.5, (end - at) / 2);
          if (next > at + .04) {
            retried = true;
            seek(next);
            retry = true;
            return;
          }
        }
        const canvas = document.createElement("canvas");
        const scale = Math.min(1, 720 / Math.max(probe.videoWidth, probe.videoHeight));
        canvas.width = Math.max(1, Math.round(probe.videoWidth * scale));
        canvas.height = Math.max(1, Math.round(probe.videoHeight * scale));
        canvas.getContext("2d").drawImage(probe, 0, 0, canvas.width, canvas.height);
        if (Number.isFinite(probe.duration) && probe.duration > 0) video.dataset.coverDuration = String(probe.duration);
        video.poster = canvas.toDataURL("image/jpeg", 0.82);
      } catch { /* Keep the server poster if canvas decoding is unavailable. */ }
      finally { if (!retry) finish(); }
    }
    timer = setTimeout(finish, 8000);
    probe.src = source;
  });
  video.addEventListener("play", finish);
  observer.observe(video);
}

/* Монтаж автора: обрізка й швидкість застосовуються при відтворенні. */
function bindVideoEdits(root) {
  root.querySelectorAll("video[data-trim-start], video[data-trim-end], video[data-speed], video[data-cover-at]").forEach((video) => {
    // The studio edits the original. Feed playback must not rewind its recorder.
    if (video.dataset.editBound || video.classList.contains("studio-export-source")) return;
    video.dataset.editBound = "1";
    if (video.dataset.coverAt) bindVideoCover(video);
    if (!video.dataset.trimStart && !video.dataset.trimEnd && !video.dataset.speed) return;
    const start = parseFloat(video.dataset.trimStart || "0") || 0;
    const end = parseFloat(video.dataset.trimEnd || "0") || 0;
    const speed = parseFloat(video.dataset.speed || "1") || 1;
    video.playbackRate = speed;
    video.addEventListener("loadedmetadata", () => {
      if (start && video.currentTime < start) video.currentTime = start;
    });
    video.addEventListener("play", () => {
      video.playbackRate = speed;
      if (start && video.currentTime < start) video.currentTime = start;
      if (end && video.currentTime >= end) video.currentTime = start;
    });
    video.addEventListener("timeupdate", () => {
      if (end && video.currentTime >= end) {
        if (video.loop) { video.currentTime = start; }
        else { video.pause(); video.currentTime = start; }
      }
    });
  });
}
bindVideoEdits(document);

/* Числові поля: цифрова клавіатура телефона замість повної.
   Цілі значення — numeric, дробові (step із крапкою) — decimal. */
document.querySelectorAll('input[type="number"]:not([inputmode])')
  .forEach((input) => {
    const step = input.getAttribute("step") || "";
    input.inputMode = step.includes(".") ? "decimal" : "numeric";
  });

/* М'яка поява медіа: клас лише для lazy-зображень, кешовані показуємо
   одразу без блимання; помилка завантаження не ховає alt-текст. */
(document.querySelectorAll ? document.querySelectorAll('img[loading="lazy"]') : []).forEach((img) => {
  if (img.complete && img.naturalWidth) return;
  img.classList.add("media-reveal");
  const done = () => img.classList.add("media-loaded");
  img.addEventListener("load", done, { once: true });
  img.addEventListener("error", done, { once: true });
});

/* Продуктивність: prefetch сторінки за наміром (hover/дотик до посилання),
   один раз на URL; Save-Data і повільні мережі не чіпаємо, зовнішні й
   службові посилання пропускаємо. */
(() => {
  if (typeof document.addEventListener !== "function") return;
  const conn = navigator.connection;
  if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ""))) return;
  const seen = new Set();
  const prefetch = (a) => {
    const url = a && a.href;
    if (!url || seen.has(url)) return;
    const u = new URL(url, location.href);
    if (u.origin !== location.origin || u.pathname === location.pathname
        || u.pathname.startsWith("/media/") || u.pathname.startsWith("/api/")
        || u.searchParams.has("logout")) return;
    // These GET handlers acknowledge unread items. Hover and scrolling
    // gestures must never act as a visit.
    if (/^\/(messages|chats|notifications)(\/|$)/.test(u.pathname)) return;
    seen.add(url);
    const link = document.createElement("link");
    link.rel = "prefetch"; link.href = url; link.as = "document";
    document.head.appendChild(link);
  };
  document.addEventListener("mouseover", (e) => {
    prefetch(e.target.closest && e.target.closest("a[href]"));
  }, { passive: true });
  document.addEventListener("touchstart", (e) => {
    prefetch(e.target.closest && e.target.closest("a[href]"));
  }, { passive: true });
})();

/* Мобільний №94: легкий haptic на лайк/подарунок (reduced-motion — ні),
   install-промпт лише після першої цінності й не частіше разу на 30 днів,
   бейдж іконки застосунку з непрочитаних чатів. */
(() => {
  if (typeof addEventListener !== "function") return;
  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-like], .rail-gift, [data-reaction]"))
      window.orysaHaptic?.("reaction");
  }, { passive: true });
  let deferredInstall = null;
  const showInstallBar = (ios) => {
    if (orysaNativeShell) return;
    try {
      const last = Number(localStorage.getItem("orysa-install-asked") || 0);
      const valued = localStorage.getItem("orysa-valued");
      if (!valued || Date.now() - last < 30 * 864e5) return;
      localStorage.setItem("orysa-install-asked", String(Date.now()));
      const bar = document.createElement("div");
      bar.className = "install-bar";
      bar.setAttribute("role", "status");
      bar.innerHTML = '<img src="/static/icon-192.png" alt="" width="40" height="40">' +
        (ios
          ? '<span>Orysa як застосунок: «Поділитися» → «На екран Домівки»</span>' +
            '<button type="button" class="btn btn-primary">Зрозуміло</button>'
          : '<span>Orysa на екрані Домівки — швидше й зручніше</span>' +
            '<button type="button" class="btn btn-primary">Встановити</button>') +
        '<button type="button" class="btn btn-secondary">Не зараз</button>';
      bar.querySelector(".btn-primary").addEventListener("click", async () => {
        bar.remove();
        if (deferredInstall) { deferredInstall.prompt(); deferredInstall = null; }
      });
      bar.querySelector(".btn-secondary").addEventListener("click", () => {
        // «Не зараз» — нагадати за 7 днів, а не за 30.
        try { localStorage.setItem("orysa-install-asked",
          String(Date.now() - 23 * 864e5)); } catch (err) {}
        bar.remove();
      });
      document.body.appendChild(bar);
    } catch (err) { /* localStorage недоступний — без промпта */ }
  };
  addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstall = e;
    showInstallBar(false);
  });
  // iOS Safari не має beforeinstallprompt: інструкція вручну.
  if (/iPhone|iPad/.test(navigator.userAgent || "") &&
      navigator.standalone === false) {
    setTimeout(() => showInstallBar(true), 4000);
  }
  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-like], [data-follow]")) {
      try { localStorage.setItem("orysa-valued", "1"); } catch (err) {}
    }
  }, { passive: true });
  if (navigator.setAppBadge) {
    const badge = document.querySelector(
      '.bottom-nav a[href="/messages"] .badge');
    const n = badge ? parseInt(badge.textContent, 10) || 0 : 0;
    if (n > 0) navigator.setAppBadge(n).catch(() => {});
    else if (navigator.clearAppBadge) navigator.clearAppBadge().catch(() => {});
  }
})();

// Keep individual profiles visible before optional bulk subscriptions.
(function () {
  const search = document.querySelector('form.search-form[action="/people"]');
  if (!search) return;
  const input = search.querySelector('input[name="q"]');
  search.addEventListener("submit", () => {
    if (input) input.value = input.value.trim().replace(/^@(?=\w)/, "");
  });
  // Keep the selection on this history entry only. Results can reorder after a follow.
  const grid = document.querySelector(".discover-grid");
  const viewer = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  if (grid && viewer) {
    grid.addEventListener("click", event => {
      const photo = event.target.closest("a.person-photo");
      if (!photo || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey ||
          event.altKey || event.shiftKey) return;
      const peopleReturn = {viewer, path: photo.pathname,
        top: offsetInView(photo), expanded: !!document.querySelector(".people-packs[open]")};
      try { history.replaceState({...history.state, peopleReturn}, ""); }
      catch { /* Native restoration still works. */ }
    });
    window.addEventListener("pageshow", event => {
      const saved = history.state?.peopleReturn;
      if (!saved) return;
      const {peopleReturn, ...rest} = history.state;
      try { history.replaceState(rest, ""); } catch { /* Read-only history. */ }
      if (saved.viewer !== viewer || !Number.isFinite(saved.top)) return;
      if (!event.persisted && performance.getEntriesByType("navigation")[0]?.type !== "back_forward") return;
      const photo = Array.from(grid.querySelectorAll("a.person-photo")).find(a => a.pathname === saved.path);
      if (!photo) return;
      const details = document.querySelector(".people-packs");
      if (details && saved.expanded) {
        details.open = true;
        for (const animation of details.getAnimations()) {
          if (animation.transitionProperty === "block-size") animation.finish();
        }
      }
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const top = document.querySelector(".topbar")?.offsetHeight || 0;
        const bottom = innerHeight - (document.querySelector(".bottom-nav")?.offsetHeight || 0);
        const offset = Math.max(top, Math.min(saved.top, bottom - 80));
        photo.focus({preventScroll: true});
        // Offscreen rows initially use contain-intrinsic-size. Realign as their
        // actual heights arrive, but release control immediately on user input.
        const align = () => window.scrollBy({top: offsetInView(photo) - offset, behavior: "instant"});
        align();
        if (!window.ResizeObserver) return;
        const observer = new ResizeObserver(align);
        observer.observe(grid);
        if (details) observer.observe(details);
        const inputs = ["wheel", "pointerdown", "keydown", "touchstart", "pagehide"];
        function stop() {
          observer.disconnect();
          for (const type of inputs) window.removeEventListener(type, stop, true);
        }
        for (const type of inputs) window.addEventListener(type, stop, {capture:true, passive:true});
        setTimeout(stop, 600);
      }));
    });
  }
  const packs = document.querySelector("main > .starter-packs");
  if (!packs) return;
  const details = document.createElement("details");
  details.className = "people-packs";
  const summary = document.createElement("summary");
  summary.textContent = document.documentElement.lang === "uk" ? "Добірки людей" : "People collections";
  packs.before(details);
  details.append(summary, packs);
})();

/* Discover: свайп картки людини зі spring-поверненням; сильний свайп
   відкриває профіль. WebGPU лише детектиться для майбутнього bloom. */
(function () {
  if (navigator.gpu) document.documentElement.dataset.webgpu = "1";
  const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)");
  document.querySelectorAll(".person-card").forEach((card) => {
    const link = card.querySelector("a.person-photo");
    if (!link) return;
    let drag, frame, settle, suppressClick = false;
    link.draggable = false;
    function reset() {
      if (!drag) return;
      const active = drag.active;
      drag = null;
      cancelAnimationFrame(frame);
      frame = 0;
      card.classList.remove("swiping");
      if (active && !reduced?.matches) {
        card.classList.add("swipe-back");
        clearTimeout(settle);
        settle = setTimeout(() => card.classList.remove("swipe-back"), 400);
      }
      card.style.transform = "";
    }
    card.addEventListener("pointerdown", (e) => {
      reset();
      suppressClick = false;
      if (!e.isPrimary || e.button || !link.contains(e.target) ||
          e.clientX < 24 || e.clientX > innerWidth - 24) return;
      drag = {id: e.pointerId, x: e.clientX, y: e.clientY,
              lastX: e.clientX, time: e.timeStamp, speed: 0, active: false};
    });
    card.addEventListener("pointermove", (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.active) {
        if (Math.max(Math.abs(dx), Math.abs(dy)) < 9) return;
        suppressClick = true;
        if (Math.abs(dx) < Math.abs(dy) * 1.35) return reset();
        drag.active = true;
        card.classList.remove("swipe-back");
        card.classList.add("swiping");
        card.setPointerCapture(e.pointerId);
      }
      const dt = e.timeStamp - drag.time;
      if (dt > 0) drag.speed = (e.clientX - drag.lastX) / dt;
      drag.lastX = e.clientX;
      drag.time = e.timeStamp;
      if (frame || reduced?.matches) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (!drag) return;
        const x = 64 * Math.tanh((drag.lastX - drag.x) / 118);
        card.style.transform = 'translate3d(' + x + 'px,0,0) rotate(' + x * .023 + 'deg)';
      });
    });
    card.addEventListener("pointerup", (e) => {
      if (!drag || drag.id !== e.pointerId) return;
      const dx = e.clientX - drag.x;
      const vel = e.timeStamp - drag.time < 85 ? drag.speed : 0;
      const flick = Math.abs(dx) >= 38 && Math.abs(vel) > 0.55 && dx * vel > 0;
      const open = drag.active && Math.abs(dx) > Math.abs(e.clientY - drag.y) * 1.35 &&
        (Math.abs(dx) >= 110 || flick);
      reset();
      if (open) link.click();
    });
    for (const name of ["pointercancel", "lostpointercapture"]) {
      card.addEventListener(name, (e) => {
        if (drag?.id === e.pointerId) reset();
      });
    }
    card.addEventListener("click", (e) => {
      if (!suppressClick || !e.detail) return;
      suppressClick = false;
      e.preventDefault();
      e.stopPropagation();
    }, true);
  });
})();

/* Нескінченний скрол стрічки: sentinel довантажує наступну сторінку
   без перезавантаження; пейджер лишається no-JS фолбеком. Save-Data —
   лише вручну кнопкою. Чесний кінець: жодної нескінченної петлі. */
(function () {
  var pager = document.querySelector(".pager");
  if (!pager || !("IntersectionObserver" in window) ||
      !window.fetch || !window.DOMParser) return;
  var conn = navigator.connection;
  if (conn && (conn.saveData || /2g/.test(conn.effectiveType || ""))) return;
  var loading = false;
  const feed = document.querySelector(".watch-feed");
  const seen = new Set();
  function bind() {
    var next = pager.querySelector("a[data-infinite-next]");
    if (!next) {
      /* Чесний кінець, але посилання «новіші» не ховаємо. */
      if (feed) {
        pager.classList.remove("watch-paging");
        return;
      }
      if (!pager.querySelector("a")) {
        var end = document.createElement("p");
        end.className = "feed-end";
        end.textContent = "—";
        pager.replaceChildren(end);
      }
      return;
    }
    // Watch's fixed pager is always on screen. Observe the actual last slide.
    const target = feed ? feed.lastElementChild : next;
    if (!target || seen.has(next.href)) {
      pager.classList.remove("watch-paging");
      return;
    }
    if (feed) pager.classList.add("watch-paging");
    io.observe(target);
  }
  var io = new IntersectionObserver(function (entries) {
    if (!entries.some(function (e) { return e.isIntersecting; }) ||
        loading) return;
    var next = pager.querySelector("a[data-infinite-next]");
    if (!next) return;
    var url = new URL(next.href, location.href);
    if (url.origin !== location.origin || seen.has(url.href)) return;
    seen.add(url.href);
    loading = true;
    pager.dataset.loading = "1";
    pager.setAttribute("aria-busy", "true");
    io.disconnect();
    fetch(url.pathname + url.search, {
      credentials: "same-origin",
      headers: { "X-Requested-With": "fetch" }
    }).then(function (r) {
      if (!r.ok) throw new Error("http " + r.status);
      return r.text();
    }).then(function (htmlText) {
      if (!pager.isConnected) return;
      var doc = new DOMParser().parseFromString(htmlText, "text/html");
      var added = 0;
      const watchFeed = feed;
      const batch = document.createDocumentFragment();
      doc.querySelectorAll("article.card.post[id], section.slide[id]")
        .forEach(function (card) {
          if (document.getElementById(card.id)) return;
          var node = document.importNode(card, true);
          if (watchFeed && !card.classList.contains("slide")) return;
          if (!watchFeed && location.pathname === "/") node.dataset.feedPage = url.searchParams.get("page") || "1";
          batch.appendChild(node);
          added += 1;
        });
      if (watchFeed && !added) throw new Error("No new slides");
      if (added) {
        prepareFeedCards(batch);
        bindVideoEdits(batch);
        bindPostPhotos(batch);
        if (typeof initPosters === "function") initPosters(batch);
        window.__orysaObserveHls?.(batch);
        window.__orysaObserveAutoplay?.(batch);
        if (watchFeed) {
          bindWatchFraming(batch);
          watchFeed.appendChild(batch);
        }
        else pager.before(batch);
      }
      var newPager = doc.querySelector(".pager");
      pager.innerHTML = newPager ? newPager.innerHTML : "";
      if (!watchFeed) {
        try { history.replaceState(history.state, "", url.pathname + url.search); }
        catch (e) { /* адреса не критична */ }
      }
      loading = false;
      delete pager.dataset.loading;
      pager.removeAttribute("aria-busy");
      bind();
    }).catch(function () {
      /* Мережа впала — кнопка лишається, людина тисне сама. */
      pager.classList.remove("watch-paging");
      loading = false;
      delete pager.dataset.loading;
      pager.removeAttribute("aria-busy");
    });
  }, feed ? { root: feed, rootMargin: "0px 0px 240px" } : { rootMargin: "900px" });
  bind();
})();

/* Рейки з нативною інерцією дотику й трекпада. Власна інерція лише для миші. */
(function () {
  const selector = ".h-rail, .starter-packs, .stories-list, .feed-tabs, .world-tabs, .live-rings," +
    " .wardrobe-options, .item-rail, .hero-people-rail, .collection-filter";
  const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)");
  document.querySelectorAll(selector).forEach((rail, i) => {
    const key = "orysa-rail:" + location.pathname + ":" + i;
    try {
      const saved = Number(sessionStorage.getItem(key));
      if (saved && Number.isFinite(saved)) rail.scrollTo({left: saved, behavior: "instant"});
    } catch {}
    let saveTimer;
    function save() {
      clearTimeout(saveTimer);
      try { sessionStorage.setItem(key, String(rail.scrollLeft)); } catch {}
    }
    rail.addEventListener("scroll", () => {
      clearTimeout(saveTimer);
      saveTimer = setTimeout(save, 140);
    }, {passive: true});
    window.addEventListener("pagehide", () => {
      drag = null;
      blocked = false;
      stop();
      save();
    });

    let drag, blocked = false, raf = 0;
    function stop() {
      cancelAnimationFrame(raf);
      raf = 0;
      rail.classList.remove("rail-dragging");
    }
    // Never consume vertical wheel events or browser zoom.
    rail.addEventListener("wheel", stop, {passive: true});
    rail.addEventListener("keydown", stop);
    rail.addEventListener("focusin", () => { if (!drag) stop(); });
    rail.addEventListener("dragstart", e => { if (drag) e.preventDefault(); });
    rail.addEventListener("pointerdown", e => {
      stop();
      blocked = false;
      drag = null;
      if (e.pointerType !== "mouse" || e.button !== 0 ||
          rail.scrollWidth <= rail.clientWidth || e.target.closest("input, select, textarea, canvas")) return;
      drag = {id: e.pointerId, x: e.clientX, prev: e.clientX, t: e.timeStamp,
              left: rail.scrollLeft, speed: 0};
    });
    rail.addEventListener("pointermove", e => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.x;
      if (!blocked) {
        if (Math.abs(dx) < 6) return;
        blocked = true;
        rail.setPointerCapture(e.pointerId);
        rail.classList.add("rail-dragging");
      }
      const dt = e.timeStamp - drag.t;
      if (dt > 0) {
        // Filter mouse jitter over time rather than trusting the last pointer event.
        const velocity = Math.max(-2, Math.min(2, (drag.prev - e.clientX) / dt));
        const weight = velocity * drag.speed < 0 ? 1 : 1 - Math.exp(-dt / 32);
        drag.speed += (velocity - drag.speed) * weight;
      }
      drag.prev = e.clientX;
      drag.t = e.timeStamp;
      rail.scrollLeft = drag.left - dx;
    });
    function release(e) {
      if (!drag || drag.id !== e.pointerId) return;
      const gesture = drag;
      drag = null;
      if (!blocked || e.type !== "pointerup" || e.timeStamp - gesture.t > 80 ||
          reduced?.matches) return stop();
      const start = performance.now(), left = rail.scrollLeft;
      // Integrate velocity over elapsed time, independent of refresh rate.
      function glide(now) {
        const decay = Math.exp(-Math.max(0, now - start) / 150);
        const target = left + gesture.speed * 150 * (1 - decay);
        rail.scrollLeft = target;
        if (Math.abs(gesture.speed * decay) < .05 || Math.abs(rail.scrollLeft - target) > 2 ||
            reduced?.matches) return stop();
        raf = requestAnimationFrame(glide);
      }
      raf = requestAnimationFrame(glide);
    }
    for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
      rail.addEventListener(name, release);
    }
    rail.addEventListener("click", e => {
      if (blocked && e.detail) {
        blocked = false;
        e.preventDefault();
        e.stopPropagation();
      }
    }, true);
  });
})();

// Keep the same tabs on detail pages. Only exact destinations are current pages.
(function () {
  const nav = document.querySelector(".bottom-nav");
  if (!nav) return;
  const path = location.pathname;
  const peopleLabel = nav.dataset.peopleLabel;

  // A contextual return link preserves filters without hijacking Search.
  if (path.startsWith("/profile/") && pageReferrer) {
    const source = new URL(pageReferrer, location.origin);
    if (source.origin === location.origin && source.pathname === "/people") {
      const back = document.createElement("a");
      back.className = "people-back";
      back.href = source.pathname + source.search;
      back.textContent = "← " + peopleLabel;
      document.querySelector("main")?.prepend(back);
      back.addEventListener("click", event => {
        if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
            event.altKey || event.shiftKey) return;
        const navigation = window.navigation;
        const entries = navigation?.entries();
        let index = navigation?.currentEntry?.index;
        while (index > 0 && entries[index - 1]?.sameDocument) index--;
        const previous = entries?.[index - 1];
        const url = previous?.url && new URL(previous.url);
        if (url && url.origin === source.origin && url.pathname === source.pathname &&
            url.search === source.search) {
          event.preventDefault();
          navigation.traverseTo(previous.key);
        } else if (source.search) {
          event.preventDefault();
          location.assign(source.pathname + source.search);
        }
      });
    }
  }
  const active = nav.querySelector('a[aria-current="page"]');
  if (active && active.href === location.href) {
    active.addEventListener("click", event => {
      if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
          event.shiftKey || event.altKey || active.href !== location.href) return;
      event.preventDefault();
      if (!window.scrollY) return;
      window.scrollTo({top:0, behavior:(window.orysaFluidStill?.() ??
        matchMedia("(prefers-reduced-motion: reduce)").matches) ? "instant" : "smooth"});
    });
  }
})();

/* Переходи між карткою та профілем за фактичним маршрутом. */
(function () {
  function navDir(e) {
    const act = e.activation || window.navigation?.activation;
    if (act?.navigationType === "traverse" && act.entry && act.from &&
        act.entry.index < act.from.index) return "back";
    return "forward";
  }
  function transition(e) {
    const vt = e.viewTransition;
    if (!vt) return;
    document.documentElement.dataset.moved = "1";
    // A snapshot of the collapsed form can obscure the focused editor.
    const destination = e.type === "pageswap" ? e.activation?.entry?.url : location.href;
    if (destination === location.origin + "/#compose" ||
        (window.orysaFluidStill ? window.orysaFluidStill() :
         window.matchMedia?.("(prefers-reduced-motion: reduce)").matches)) {
      vt.skipTransition();
      return;
    }
    vt.types?.add(navDir(e));
    const act = e.activation || window.navigation?.activation;
    const other = e.type === "pageswap" ? act?.entry : act?.from;
    if (!other?.url) return;
    const url = new URL(other.url);
    if (url.origin !== location.origin) return;
    // Only peer destinations slide across. Profiles of other users and
    // individual conversations retain the shared portrait transition.
    const tabs = Array.from(document.querySelectorAll("nav.bottom-nav:not([data-guest]) > a"), a => a.pathname);
    const here = tabs.indexOf(location.pathname), there = tabs.indexOf(url.pathname);
    if (here >= 0 && there >= 0 && here !== there) {
      const delta = e.type === "pageswap" ? there - here : here - there;
      vt.types?.add((delta > 0) !== (document.documentElement.dir === "rtl") ? "tab-next" : "tab-prev");
      return;
    }
    if (url.pathname === "/messages" || url.pathname.startsWith("/messages/")) {
      const avatar = url.pathname === "/messages"
        ? document.querySelector(".conversation-head .avatar-mini")
        : Array.from(document.querySelectorAll("a.dialog")).find(a => a.pathname === url.pathname)
          ?.querySelector(".avatar-mini");
      if (!avatar) return;
      const rect = avatar.getBoundingClientRect();
      if (!rect.width || rect.bottom <= 0 || rect.top >= innerHeight) return;
      avatar.style.viewTransitionName = "chat-partner";
      vt.finished.finally(() => { avatar.style.viewTransitionName = ""; }).catch(() => {});
      return;
    }
    if (!url.pathname.startsWith("/profile/")) return;
    // Match the actual profile in both directions, including BFCache restores.
    const photos = document.querySelectorAll("a.person-photo, a.hero-person-photo");
    const photo = Array.from(photos).find(a => {
      if (a.pathname !== url.pathname) return false;
      const r = a.getBoundingClientRect();
      return r.height && r.width && r.bottom > 0 && r.right > 0 &&
        r.top < innerHeight && r.left < innerWidth;
    });
    if (!photo || document.querySelector(".profile-head .avatar-3d")) return;
    photo.style.viewTransitionName = "hero-person";
    vt.finished.finally(() => { photo.style.viewTransitionName = ""; }).catch(() => {});
  }
  window.addEventListener?.("pageswap", transition);
  window.addEventListener?.("pagereveal", transition);
})();

// Keep only packet counters between samples. Never render addresses, candidate
// URLs, credentials, or raw reports. Removing a panel releases its counters.
(function () {
  const samples = new WeakMap();
  function reset(panel) {
    if (!panel) return;
    samples.delete(panel);
    panel.hidden = true;
    panel.open = false;
    panel.replaceChildren();
  }
  function selectedPair(report) {
    const active = new Set(), nominated = [];
    report.forEach(s => {
      if (s.type === "transport" && s.selectedCandidatePairId) active.add(s.selectedCandidatePairId);
      if (s.type === "candidate-pair" && s.state === "succeeded" && (s.selected || s.nominated)) {
        nominated.push(s);
      }
    });
    if (active.size > 1) return null;
    if (!active.size) return nominated.length === 1 ? nominated[0] : null;
    const pair = report.get([...active][0]);
    return pair?.type === "candidate-pair" && pair.state === "succeeded" ? pair : null;
  }
  function measure(report, previous) {
    const pair = selectedPair(report);
    const types = pair ? [pair.localCandidateId, pair.remoteCandidateId]
      .map(id => report.get(id)?.candidateType) : [];
    const relay = types.includes("relay");
    // Candidate protocol describes the peer-facing leg. Only relayProtocol
    // identifies this browser's transport to its own TURN server.
    const transport = types[0] === "relay" ? report.get(pair.localCandidateId)?.relayProtocol : null;
    const relayProtocol = ["udp","tcp","tls"].includes(transport) ? transport.toUpperCase() : null;
    const direct = types.length && types.every(t => ["host","srflx","prflx"].includes(t));
    const rtt = Number.isFinite(pair?.currentRoundTripTime) ? Math.round(pair.currentRoundTripTime * 1000) : null;
    const counters = new Map();
    let received = 0, lost = 0, sentAudio = null, receivedAudio = null;
    report.forEach(s => {
      const inbound = s.type === "inbound-rtp";
      if (s.isRemote || (!inbound && s.type !== "outbound-rtp")) return;
      const packets = inbound ? s.packetsReceived : s.packetsSent;
      if (!Number.isFinite(packets)) return;
      counters.set(s.id, {packets, lost: s.packetsLost});
      const old = previous?.get(s.id);
      if (!old || packets < old.packets) return;
      const delta = packets - old.packets;
      if ((s.kind || s.mediaType) === "audio") {
        if (inbound) receivedAudio = (receivedAudio || 0) + delta;
        else sentAudio = (sentAudio || 0) + delta;
      }
      if (inbound && Number.isFinite(s.packetsLost) && Number.isFinite(old.lost)) {
        received += delta;
        lost += Math.max(0, s.packetsLost - old.lost);
      }
    });
    const loss = received + lost ? 100 * lost / (received + lost) : null;
    return {relay, relayProtocol, direct, rtt, loss, sentAudio, receivedAudio, counters};
  }
  // Let WebRTC handle short fluctuations. Reduce outgoing video only after
  // sustained congestion, using feedback from the receiver, not local loss.
  const videoLimits = new WeakMap();
  async function adaptVideo(pc, report, rtt) {
    const sender = pc.getSenders?.().find(s => s.track?.kind === "video" && s.track.readyState === "live");
    if (!sender?.getParameters || !sender.setParameters) return false;
    let state = videoLimits.get(sender);
    if (!state) {
      state = {bad:0, good:0, limited:false, pending:false};
      videoLimits.set(sender, state);
    }
    if (state.pending || pc.signalingState !== "stable") return state.limited;
    let loss = null;
    report.forEach(s => {
      if (s.type === "remote-inbound-rtp" && Number.isFinite(s.fractionLost) &&
          s.fractionLost >= 0 && s.fractionLost <= 1) loss = Math.max(loss ?? 0, s.fractionLost);
    });
    const poor = rtt >= 350 || loss >= .06;
    const healthy = rtt !== null && rtt < 200 && (loss === null || loss < .02);
    state.bad = poor ? state.bad + 1 : 0;
    state.good = healthy ? state.good + 1 : 0;
    if (state.limited ? state.good < 3 : state.bad < 2) return state.limited;
    state.pending = true;
    try {
      const params = sender.getParameters();
      if (params.encodings?.length !== 1) return state.limited;
      const encoding = params.encodings[0];
      if (!state.limited) {
        if (encoding.maxBitrate <= 300000) return false;
        state.original = encoding.maxBitrate;
        encoding.maxBitrate = 300000;
      } else {
        if (encoding.maxBitrate !== 300000) {
          videoLimits.delete(sender);
          return false;
        }
        if (state.original == null) delete encoding.maxBitrate;
        else encoding.maxBitrate = state.original;
      }
      await sender.setParameters(params);
      state.limited = !state.limited;
    } catch {
      // Some browsers or codec configurations don't support bitrate limits.
    } finally {
      state.pending = false;
      state.bad = state.good = 0;
    }
    return state.limited;
  }
  async function update(panel, pc, labels, optimizeVideo = false) {
    if (!panel || !pc) return;
    if (pc.connectionState !== "connected" || !pc.getStats) return reset(panel);
    const previous = samples.get(panel)?.counters;
    const sample = {};
    samples.set(panel, sample);
    try {
      const report = await pc.getStats();
      if (samples.get(panel) !== sample) return;
      if (pc.connectionState !== "connected") return reset(panel);
      const stats = measure(report, previous);
      sample.counters = stats.counters;
      const limited = optimizeVideo && await adaptVideo(pc, report, stats.rtt);
      if (samples.get(panel) !== sample || pc.connectionState !== "connected") return;
      const uk = document.documentElement.lang === "uk";
      const {relay, direct, rtt, loss, sentAudio, receivedAudio} = stats;
      const route = relay ? "TURN" : direct ? (uk ? "Напряму" : "Direct") : (uk ? "З’єднання" : "Connection");
      const parts = [stats.relayProtocol ? route + " · " + stats.relayProtocol : route];
      if (rtt !== null) parts.push(rtt + labels.qMs);
      if (loss !== null) {
        parts.push((rtt >= 300 || loss >= 5) ? labels.qPoor :
          (rtt >= 150 || loss >= 2) ? labels.qOk : labels.qGood);
      }
      if (!panel.firstChild) {
        panel.append(document.createElement("summary"), document.createElement("p"));
      }
      if (limited) parts.push(uk ? "Пріоритет голосу" : "Voice priority");
      panel.firstChild.textContent = parts.join(" · ");
      const audio = uk ? "Аудіопакети за інтервал" : "Audio packets since last check";
      const incoming = uk ? "Отримано" : "Received";
      const outgoing = uk ? "Надіслано" : "Sent";
      const missing = "—";
      panel.lastChild.textContent = [audio, incoming + " " + (receivedAudio ?? missing) +
        " · " + outgoing.toLowerCase() + " " + (sentAudio ?? missing),
        labels.qLoss + (loss === null ? missing : loss.toFixed(1) + "%")].join("\n");
      panel.hidden = false;
    } catch {
      if (samples.get(panel) === sample) reset(panel);
    }
  }
  window.orysaCallStats = {update, reset};
})();

// A connected peer can still be silent when the browser blocks playback.
// Keep all blocked remote streams behind a single user gesture per call.
window.orysaCallPlayback = (() => {
  const controls = new WeakMap();
  const bindings = new WeakMap();

  function detach(video) {
    const binding = bindings.get(video);
    if (!binding) return;
    bindings.delete(video);
    video.removeEventListener("playing", binding.playing);
    video.removeEventListener("pause", binding.paused);
    document.removeEventListener("visibilitychange", binding.visibility);
    window.removeEventListener("orysa:native-resume", binding.visibility);
    binding.playing();
    video.srcObject = null;
  }
  function attach(video, stream, card) {
    if (bindings.has(video) && video.srcObject === stream) return;
    detach(video);
    let control = controls.get(card);
    if (!control) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "btn btn-primary call-playback";
      button.textContent = document.documentElement.lang === "uk" ? "Увімкнути звук" : "Enable sound";
      button.hidden = true;
      card.querySelector(".call-actions").prepend(button);
      control = {button, blocked: new Set()};
      controls.set(card, control);
      button.onclick = () => {
        // Invoke every play() synchronously while user activation is valid.
        for (const binding of [...control.blocked]) binding.play();
      };
    }
    const {button, blocked} = control;
    let resumeOnReturn = false, hadPlayback=false, starting=false;
    const binding = {
      visibility(event) {
        // A web visibility event must not retry a stream already waiting
        // for a gesture. Native audio-session recovery can also arrive after
        // the OS paused playback, so use the last successful play only then.
        if (document.hidden) {
          resumeOnReturn = !video.paused && !video.muted && !blocked.has(binding);
          return;
        }
        const nativeResume = event?.type==="orysa:native-resume" && hadPlayback;
        if (!resumeOnReturn && !nativeResume) return;
        resumeOnReturn = false;
        if (video.srcObject === stream && stream.active && video.paused && !video.muted) {
          binding.play();
        }
      },
      playing() {
        hadPlayback=video.srcObject===stream && !video.paused;
        blocked.delete(binding);
        button.hidden = !blocked.size;
      },
      paused() {
        if (bindings.get(video) !== binding || video.srcObject !== stream || !stream.active || !video.paused) return;
        blocked.add(binding);
        button.hidden = false;
      },
      async play() {
        if(starting)return;
        starting=true;
        try {
          await video.play();
          if (!video.paused) binding.playing();
        } catch {
          hadPlayback=false;
          binding.paused();
        } finally {
          starting=false;
        }
      }
    };
    bindings.set(video, binding);
    document.addEventListener("visibilitychange", binding.visibility);
    window.addEventListener("orysa:native-resume", binding.visibility);
    video.addEventListener("playing", binding.playing);
    video.addEventListener("pause", binding.paused);
    video.autoplay = false;
    video.srcObject = stream;
    binding.play();
  }
  return {attach, detach};
})();

// One outstanding SDP upload per peer, independent of signalling polls and
// of any other participants. New negotiations supersede old retries.
window.orysaCallDescriptions = (() => {
  const pending = new WeakMap();
  function stop(pc) {
    const job = pending.get(pc);
    if (!job) return;
    pending.delete(pc);
    clearTimeout(job.retry);
    job.request.abort();
  }
  function start(pc, api, path, body) {
    stop(pc);
    const job = {attempt: 0};
    pending.set(pc, job);
    async function send() {
      if (pending.get(pc) !== job) return;
      const request = job.request = new AbortController();
      const deadline = setTimeout(() => request.abort(), 4000);
      try {
        await api(path, body, request.signal);
      } catch (error) {
        if (pending.get(pc) !== job) return;
        if (job.attempt < 2 && (!error.status || [408, 500, 502, 503, 504].includes(error.status))) {
          job.retry = setTimeout(send, job.attempt++ ? 1500 : 500);
          return;
        }
      } finally {
        clearTimeout(deadline);
      }
      if (pending.get(pc) === job) pending.delete(pc);
    }
    send();
  }
  return {start, stop};
})();

// Relay credentials come only from the successful call admission response.
// Never persist them or reuse them on a subsequent call.
window.orysaCallPeer = function (turn) {
  const stun = {urls: "stun:stun.l.google.com:19302"};
  if (turn && Array.isArray(turn.urls) && turn.urls.length && turn.username && turn.credential &&
      turn.urls.every(url => typeof url === "string" && /^turns?:/.test(url))) {
    try {
      return new RTCPeerConnection({iceServers: [stun, {
        urls: turn.urls, username: turn.username, credential: turn.credential
      }]});
    } catch { /* Unsupported relay URL. Keep direct calling available. */ }
  }
  return new RTCPeerConnection({iceServers: [stun]});
};

// Incoming calls may start on any page. Always return to this participant's
// conversation, leaving its per-account session draft to the chat editor.
(() => {
  const card = document.querySelector(".call-card[data-call-target]");
  const target = card?.dataset.callTarget;
  if (!target || !/^[A-Za-z0-9_]{3,30}$/.test(target)) return;
  const link = document.createElement("a");
  link.className = "call-return-chat";
  link.href = "/messages/" + target;
  link.textContent = document.documentElement.lang === "uk" ? "До чату" : "Open chat";
  card.querySelector(".call-actions")?.after(link);
})();

// History contains separate lists for active rooms and personal calls.
// Keep the original links and let the call page enforce mutual follows.
(function () {
  if (window.location?.pathname !== "/calls") return;
  const main = document.querySelector("main");
  const section = main?.querySelector("h1 ~ section.card:last-of-type");
  if (!section) return;
  const uk = document.documentElement.lang === "uk";
  main.classList.add("calls-log");
  section.classList.replace("card", "personal-history");
  const list = section.querySelector("ul.call-history");
  if (!list) {
    const hint = section.querySelector("p.muted");
    if (!hint) return;
    hint.textContent = uk
      ? "Дзвінків ще немає. Відкрийте чат із взаємним підписником і натисніть слухавку."
      : "No calls yet. Open a chat with someone you follow who follows you back and tap the phone.";
    const chats = document.createElement("a");
    chats.href = "/messages";
    chats.className = "btn btn-primary";
    chats.textContent = uk ? "Перейти до чатів" : "Open chats";
    section.append(chats);
    return;
  }
  const rows = [];
  const english = new Map([["вхідний", "Incoming"], ["вихідний", "Outgoing"],
    ["Голосовий", "Audio"], ["Відео", "Video"], ["Аватар-режим", "Avatar"],
    ["дзвонить", "Ringing"], ["триває", "Active"], ["відхилено", "Declined"],
    ["завершено", "Ended"], ["пропущено", "Missed"]]);
  for (const row of list.querySelectorAll(".call-history-row")) {
    const phone = row.querySelector('a[href^="/calls/"]');
    const profile = row.querySelector('a[href^="/profile/"]');
    const detail = row.querySelector(".muted");
    const icon = row.querySelector("svg");
    if (!phone || !profile || !detail || !icon) continue;
    const [direction, mode, status] = detail.textContent.split("·").map(s => s.trim());
    if (!mode || !status) continue;
    const missed = status === "пропущено" && direction === "вхідний";
    const unanswered = status === "пропущено" && direction === "вихідний";
    const translate = value => uk ? value : english.get(value) || value;
    const outcome = unanswered ? (uk ? "Без відповіді" : "No answer") : translate(status);
    detail.textContent = [translate(direction), translate(mode), outcome].join(" · ");
    const handle = phone.pathname.slice("/calls/".length);
    const identity = (profile.querySelector(".call-person-name")?.textContent || profile.textContent) + " (@" + handle + ")";
    const message = document.createElement("a");
    message.className = "chat-icon";
    message.href = "/messages/" + handle;
    message.title = (uk ? "Написати " : "Message ") + identity;
    message.setAttribute("aria-label", message.title);
    message.innerHTML = '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-8 8H4l-1 1V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8Z"/></svg>';
    phone.before(message);
    phone.title = (uk ? "Зателефонувати " : "Call ") + identity;
    phone.setAttribute("aria-label", phone.title);
    phone.className = "chat-icon";
    phone.replaceChildren(icon);
    row.classList.add("personal-call");
    row.classList.toggle("call-missed", missed);
    rows.push(row);
  }
  if (!rows.length) return;
  const missed = rows.filter(row => row.classList.contains("call-missed")).length;
  const controls = document.createElement("div");
  controls.className = "inbox-filters";
  controls.setAttribute("role", "group");
  controls.setAttribute("aria-label", uk ? "Особисті дзвінки" : "Personal calls");
  const empty = document.createElement("p");
  empty.className = "muted";
  empty.setAttribute("role", "status");
  empty.textContent = uk ? "Серед останніх дзвінків немає пропущених." : "No missed calls in recent history.";
  empty.hidden = true;
  for (const [index, title] of [uk ? "Усі" : "All", uk ? "Пропущені" : "Missed"].entries()) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = title + (index && missed ? " · " + missed : "");
    button.setAttribute("aria-pressed", String(!index));
    button.addEventListener("click", () => {
      for (const item of controls.children) item.setAttribute("aria-pressed", String(item === button));
      for (const row of rows) row.hidden = !!index && !row.classList.contains("call-missed");
      empty.hidden = !index || missed > 0;
    });
    controls.append(button);
  }
  list.before(controls, empty);
})();

// A new conversation after "Delete for me" must never revive an old tab's draft.
function chatDraftSuffix(node) {
  const floor = Number(node.dataset.clearedThrough);
  return floor > 0 ? ":after-" + floor + ":" : ":";
}

// The same actions handle the inbox and the open conversation. The server
// checks the participant and the last message observed before deletion.
(function () {
  const form = document.querySelector("main > .screen-head + form.chat-search");
  if (!form && !document.querySelector("main .message-form")) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua,en) => uk ? ua : en;
  const viewerPath = () => document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const shapes = {
    pin: "M8 3h8l-1 7 4 4v1H5v-1l4-4Zm4 12v6",
    unpin: "M3 3l18 18M9 10l-4 4v1h10M11 3h5l-1 7 4 4M12 15v6",
    mute: "M4 9v6h4l5 4V5L8 9ZM17 10l5 5m0-5-5 5",
    unmute: "M4 9v6h4l5 4V5L8 9ZM17 8q4 4 0 8M20 5q6 7 0 14",
    hide: "M3 3l18 18M8 5.4a10.6 10.6 0 0 1 4-.8C18.2 4.6 22 12 22 12a20 20 0 0 1-3.1 4.1M15.9 18.6a10.4 10.4 0 0 1-3.9.8C5.8 19.4 2 12 2 12a20 20 0 0 1 3.1-4.1M10 10a3 3 0 0 0 4 4",
    show: "M2 12S5.6 4.8 12 4.8 22 12 22 12s-3.6 7.2-10 7.2S2 12 2 12Zm13.2 0a3.2 3.2 0 1 1-6.4 0 3.2 3.2 0 1 1 6.4 0Z",
    delete: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
    back: "M15 5l-7 7 7 7",
    more: "M5 12h.1m6.9 0h.1m6.9 0h.1",
    voice: "M9 6a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0m-7 7v3",
    image: "M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2ZM3 16l5-5 4 4 3-3 6 5M15 9h.1",
    circle: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM10 8.5l5.5 3.5-5.5 3.5Z",
    file: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4"
  };
  function symbol(key) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
    const shape = document.createElementNS(svg.namespaceURI,"path");
    svg.setAttribute("aria-hidden","true");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("class","inbox-glyph");
    shape.setAttribute("d",shapes[key]);
    svg.append(shape);
    return svg;
  }
  function make(tag,css,label) {
    const el = document.createElement(tag);
    el.className = css;
    if (label) el.textContent = label;
    if (tag === "button") el.type = "button";
    return el;
  }
  const showLabel = t("Повернути до чатів","Move back to chats");
  const hideLabel = t("Приховати чат","Hide chat");
  const deleteLabel = t("Видалити для себе","Delete for me");
  const hiddenHint = t("Нові повідомлення залишаться в «Прихованих». Для входу потрібен пароль Orysa або ключ доступу.",
    "New messages stay in Hidden. Enter your Orysa password or use a passkey to open it.");
  const hiddenPage = new URLSearchParams(location.search).get("hidden") === "1";
  const listPath = hiddenPage ? "/messages?hidden=1" : "/messages";
  let editing = false;
  function pickAction({name,kind,hidden,through,pinned,muted}, confirm) {
    return new Promise(resolve => {
      const dialog = make("dialog","inbox-options" + (confirm ? " inbox-confirm" : ""));
      const title = make("h2","inbox-options-title",confirm ? t("Видалити чат для себе?","Delete chat for me?") : name);
      title.id = "inbox-options-title";
      title.dir = "auto";
      dialog.setAttribute("aria-labelledby",title.id);
      dialog.append(title);
      function button(action,label) {
        const control = make("button","inbox-choice",label);
        control.dataset.action = action;
        if (action !== "cancel" && !confirm) control.prepend(symbol(action));
        control.addEventListener("click", () => dialog.close(action));
        dialog.append(control);
        return control;
      }
      if (confirm) {
        const person = make("strong","inbox-confirm-name",name);
        person.dir = "auto";
        const text = make("p","inbox-explanation",t("Відновити історію й чернетку не вдасться. У співрозмовника чат залишиться. Нове повідомлення, зокрема заплановане, поверне чат у загальний список.",
          "Your history and draft can’t be restored. The other person keeps their copy. New messages, including scheduled ones, will bring the chat back to your main inbox."));
        person.id = "inbox-confirm-name";
        text.id = "inbox-confirm-description";
        dialog.setAttribute("aria-describedby",person.id + " " + text.id);
        dialog.append(person,text);
        button("delete",deleteLabel);
      } else {
        if (kind === "direct" && through > 0) {
          button(pinned ? "unpin" : "pin", pinned ? t("Відкріпити","Unpin") : t("Закріпити нагорі","Pin to top"));
          button(muted ? "unmute" : "mute", muted ? t("Увімкнути сповіщення","Unmute messages") :
            t("Вимкнути сповіщення","Mute messages"));
        }
        const move = button(hidden ? "show" : "hide", hidden ? showLabel : hideLabel);
        if (!hidden) {
          const hint = make("p","inbox-explanation",hiddenHint);
          hint.id = "inbox-move-hint";
          move.setAttribute("aria-describedby",hint.id);
          dialog.append(hint);
        }
        if (kind === "direct" && through > 0) button("delete",deleteLabel);
      }
      const cancel = button("cancel",t("Скасувати","Cancel"));
      if (confirm) cancel.autofocus = true;
      dialog.addEventListener("click",e => {
        if (e.target !== dialog) return;
        const r = dialog.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
      });
      dialog.addEventListener("close",() => {
        dialog.remove();
        resolve(dialog.returnValue);
      },{once:true});
      document.body.append(dialog);
      dialog.showModal();
    });
  }
  function forgetDraft(href) {
    const viewer = viewerPath();
    if (!viewer || !href) return;
    const path = new URL(href,location.origin).pathname;
    const prefix = "orysa-draft:" + viewer + ":" + path + ":";
    try {
      for (const key of Object.keys(sessionStorage)) if (key.startsWith(prefix)) sessionStorage.removeItem(key);
      sessionStorage.removeItem("orysa:thread:" + path);
    } catch {}
  }
  // The shortcut always goes through the lock. No contact name or message
  // is kept in a notice, even when hiding from inside the conversation.
  const movedKey = "orysa:inbox-moved";
  function movedNotice() {
    const open = make("a", "open-hidden", t("Відкрити","Open"));
    open.href = "/messages?hidden=1";
    open.setAttribute("aria-label",t("Відкрити приховані чати","Open hidden chats"));
    showToast(t("Чат у «Прихованих»","Moved to Hidden"), null, open);
  }
  window.orysaChatActions = async options => {
    if (editing || !options) return false;
    const {kind,name,hidden,href,fromThread} = options;
    const target = Number(options.target);
    const through = Number(options.through);
    if (!Number.isSafeInteger(target) || target < 1 || !["direct","group"].includes(kind)) return false;
    editing = true;
    try {
      const action = options.action || await pickAction(options,false);
      const preference = kind === "direct" && ["pin","unpin","mute","unmute"].includes(action);
      if (!preference && action !== (hidden ? "show" : "hide") && action !== "delete") return false;
      const payload = {kind,target,action};
      if (action === "delete") {
        if (kind !== "direct" || !Number.isSafeInteger(through) || through < 1) return false;
        if (await pickAction(options,true) !== "delete") return false;
        payload.through = through;
      }
      if (fromThread && action === "hide") hidingOpenChat = true;
      const result = await postJson("/messages/inbox/organize",payload,AbortSignal.timeout(10000));
      if (result.ok !== true) throw new Error();
      if (!pageMain?.isConnected) return true;
      if (preference) {
        if (!fromThread) {
          favoriteRevision++;
          version = null;
          await refreshLists("preference");
          rows.find(entry => entry.link.pathname === href)?.more?.focus({preventScroll:true});
        }
        return true;
      }
      if (action === "delete") forgetDraft(href);
      if (fromThread || !form || !main.classList.contains("chat-inbox")) {
        if (action === "hide") {
          try { sessionStorage.setItem(movedKey, String(Date.now())); } catch {}
        }
        returnToInbox(action === "delete" && hidden);
      } else {
        removeEntry(href);
        if (action === "hide") movedNotice();
        else showToast(action === "show" ? t("Чат повернуто","Chat restored") : t("Чат видалено для тебе","Deleted for you"));
      }
      return true;
    } catch (e) {
      if (!pageMain?.isConnected) return false;
      if (hidingOpenChat) {
        hidingOpenChat = false;
        if (document.body.hidden) {
          returnToInbox(false);
          return false;
        }
      }
      if (e.status === 409) showToast(t("Є нові повідомлення. Онови чат і підтвердь видалення ще раз.",
        "New messages arrived. Refresh the chat before confirming again."),"error");
      else showToast(t("Зміну не підтверджено. Онови список чатів.","Change not confirmed. Refresh your chats."),"error");
      return false;
    } finally { editing = false; }
  };
  window.addEventListener("orysa:depart", () => { delete window.orysaChatActions; }, {once:true});
  if (!form) return;
  const input = form.querySelector('input[name="q"]');
  const main = form.parentElement;
  let direct = main.querySelector("[data-direct-list]");
  if (!input || !direct?.matches("section.people-list")) return;
  if (new URLSearchParams(location.search).get("q")?.trim()) {
    const reset = document.createElement("a");
    reset.href = listPath;
    reset.textContent = uk ? "Усі чати" : "All chats";
    reset.className = "inbox-reset";
    form.after(reset);
    return;
  }
  let secrets, groups;
  function prepareLists() {
    secrets = main.querySelector(".secret-list");
    groups = main.querySelector('a.dialog[href^="/chats/"]')?.closest("section");
    if (groups) {
      groups.classList.add("inbox-groups");
      for (const link of groups.querySelectorAll("a.dialog")) {
        const badge = link.querySelector(".badge");
        if (badge && !badge.closest(".dialog-side")) link.append(badge);
        const icon = document.createElement("span");
        icon.className = "group-symbol";
        icon.setAttribute("aria-hidden", "true");
        icon.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M15 8a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 20a6 6 0 1 1 12 0M18 6q5 3 0 6m1 2q3 1 3 5M6 6q-5 3 0 6m-1 2q-3 1-3 5"/></svg>';
        if (link.dataset.kind === "channel") {
          icon.classList.add("channel-symbol");
          icon.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="1.8"><path d="M3 9h5l12-5v15L8 14H3zm5 5 2 6H6l-2-6M8 9v5"/></svg>';
        }
        link.prepend(icon);
      }
    }
  }
  prepareLists();
  const normalize = s => s.trim().toLowerCase();
  // Show only the presence of an unsent draft. Never index or display its text.
  let favoriteRevision = 0;
  function makeStar(link, group, name) {
    const target = Number(link.dataset.inboxId);
    if (!Number.isSafeInteger(target) || target < 1) return;
    if (link.nextElementSibling?.matches(".inbox-star")) link.nextElementSibling.remove();
    const button = document.createElement("button");
    button.className = "inbox-star";
    button.type = "button";
    button.innerHTML = '<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="1.6"><path d="M12 2.8 15 9l6.8 1-4.9 4.8 1.2 6.7-6.1-3.2-6.1 3.2 1.2-6.7L2.2 10 9 9Z"/></svg>';
    button.setAttribute("aria-label", (uk ? "Обране · " : "Favorites · ") + name.trim());
    function sync() {
      const selected = link.dataset.starred === "1";
      button.setAttribute("aria-pressed", String(selected));
      button.title = selected ? (uk ? "Вилучити з обраного" : "Remove from favorites")
                              : (uk ? "Додати в обране" : "Add to favorites");
    }
    sync();
    button.addEventListener("click", () => guarded(button, async () => {
      const selected = link.dataset.starred !== "1";
      favoriteRevision++;
      try {
        const result = await postJson("/messages/favorites/set",
          {kind:group ? "group" : "direct",target,selected},AbortSignal.timeout(9000));
        if (result.ok !== true || result.selected !== selected) throw new Error();
        link.dataset.starred = selected ? "1" : "0";
        sync();
        const focused = document.activeElement;
        rebuildFilters();
        render();
        if ((focused === button && button.hidden) || focused?.dataset.filter) {
          filters.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
        }
      } catch {
        showToast(uk ? "Не вдалося оновити обране. Спробуй ще раз." : "Could not update favorites. Try again.", "error");
      } finally { favoriteRevision++; }
    }));
    link.after(button);
    return button;
  }
  function decoratePreview(link) {
    const stamp = link.querySelector(".dialog-side .muted");
    const raw = stamp?.dataset.sentAt || link.dataset.sentAt;
    if (raw && stamp) {
      const date = new Date(raw);
      const today = new Date();
      if (Number.isFinite(date.getTime())) {
        const sameDay = date.toDateString() === today.toDateString();
        const locale = t("uk-UA","en-GB");
        stamp.textContent = sameDay ? date.toLocaleTimeString(locale,{hour:"2-digit",minute:"2-digit"}) :
          date.toLocaleDateString(locale,{day:"2-digit",month:"2-digit"});
        stamp.title = date.toLocaleString(locale);
      }
    }
    const media = link.dataset.attachKind;
    const preview = link.querySelector(".dialog-preview");
    if (preview && ["image","voice","circle","file"].includes(media) && !preview.querySelector("svg")) {
      preview.prepend(symbol(media));
    }
  }
  function menuButton(link,star,group,name) {
    if (!star) return;
    const hidden = link.dataset.hidden === "1" || hiddenPage;
    const options = {kind:group?"group":"direct",target:Number(link.dataset.inboxId),hidden,
      pinned:link.dataset.pinned === "1",muted:link.dataset.muted === "1",
      through:Number(link.dataset.lastId),name:name.trim(),href:link.pathname};
    const control = make("button","inbox-more");
    control.append(symbol("more"));
    control.setAttribute("aria-haspopup","dialog");
    control.setAttribute("aria-label",t("Дії з чатом","Chat actions") + " · " + options.name);
    control.addEventListener("click", () => window.orysaChatActions(options));
    star.after(control);
    if (link.dataset.menuBound) return control;
    link.dataset.menuBound = "1";
    // Do not capture scrolls, system-edge gestures or a long press on another link.
    let gesture, suppress = false;
    function clear() {
      clearTimeout(gesture?.timer);
      gesture = null;
      link.classList.remove("inbox-hold");
    }
    function open() {
      clear();
      suppress = true;
      if (link.isConnected && !link.hidden) window.orysaChatActions(options);
    }
    link.addEventListener("pointerdown", event => {
      clear();
      suppress = false;
      if (event.button !== 0 || !event.isPrimary || event.pointerType === "mouse" ||
          event.clientX < 22 || event.clientX > innerWidth - 22) return;
      gesture = {id:event.pointerId,x:event.clientX,y:event.clientY,timer:setTimeout(open,510)};
      link.classList.add("inbox-hold");
    });
    // The stories pull claims touchmove, which may stop pointermove delivery.
    link.addEventListener("touchmove", event => {
      if (!gesture) return;
      if (event.touches.length !== 1) return clear();
      const dy = Math.abs(event.touches[0].clientY - gesture.y);
      if (dy > 5 && dy > Math.abs(event.touches[0].clientX - gesture.x)) clear();
    }, {passive:true});
    link.addEventListener("pointermove", event => {
      if (!gesture || event.pointerId !== gesture.id) return;
      const dx = event.clientX - gesture.x, dy = event.clientY - gesture.y;
      if (Math.abs(dy) > 16) return clear();
      if (Math.abs(dx) > 10) clearTimeout(gesture.timer);
      if (dx < -74) open();
    });
    for (const key of ["pointercancel","pointerup","pointerleave"]) link.addEventListener(key,clear);
    // Touch release can otherwise click through to a choice or the backdrop
    // in the dialog that just opened under the finger.
    link.addEventListener("touchend", event => {
      if (suppress && event.cancelable) event.preventDefault();
    },{passive:false});
    link.addEventListener("contextmenu", event => {
      if (gesture || suppress) event.preventDefault();
    });
    link.addEventListener("click", event => {
      if (suppress && event.detail) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    },true);
    return control;
  }
  function indexRows() {
    for (const node of main.querySelectorAll(".inbox-more")) node.remove();
    const viewer = viewerPath();
    return Array.from(main.querySelectorAll("a.dialog"), link => {
      link.querySelector(".inbox-draft")?.remove();
      const group = link.pathname.startsWith("/chats/");
      const name = link.querySelector(".author-name").textContent;
      const preview = link.querySelector(".dialog-preview")?.textContent || "";
      let draft = false, pending = false;
      const key = "orysa-draft:" + viewer + ":" + link.pathname + (group ? "/messages" : "") + chatDraftSuffix(link);
      if (viewer && link.dataset.reader !== "1") {
        try {
          draft = !!sessionStorage.getItem(key)?.trim();
          pending = draft && !!sessionStorage.getItem(key + "unconfirmed");
        } catch {}
      }
      if (draft) {
        const marker = document.createElement("span");
        marker.className = "inbox-draft";
        marker.textContent = pending ? t("Не підтверджено · ","Unconfirmed · ") : t("Чернетка · ","Draft · ");
        if (pending) marker.title = t("Надсилання не підтверджено","Sending hasn’t been confirmed");
        link.querySelector(".person-meta > .muted")?.prepend(marker);
      }
      const star = makeStar(link, group, name);
      decoratePreview(link);
      const meta = link.querySelector(".author-name");
      for (const [key, shape, label] of [["pinned","pin",t("Закріплено","Pinned")],
          ["muted","mute",t("Без сповіщень","Muted")]]) {
        if (link.dataset[key] !== "1" || meta.querySelector("." + shape)) continue;
        const mark = make("span","chat-flag " + shape);
        mark.setAttribute("role","img");
        mark.setAttribute("aria-label",label);
        mark.append(symbol(shape));
        meta.append(mark);
      }
      const more = menuButton(link, star, group, name);
      return {link, group, draft, star, more, unread: !!link.querySelector(".badge:not(.badge-ai)"),
        text: normalize([name, preview, group ? "" : "@" + link.pathname.split("/").pop()].join(" "))};
    });
  }
  let rows = indexRows();
  function unreadLabel() {
    const count = rows.filter(row => row.unread).length + (secrets?.querySelectorAll(".sealed-link .badge").length || 0);
    return (uk ? "Непрочитані" : "Unread") + (count ? " · " + count : "");
  }
  const filters = document.createElement("div");
  filters.className = "inbox-filters";
  filters.setAttribute("role", "group");
  filters.setAttribute("aria-label", uk ? "Фільтр чатів" : "Filter chats");
  const status = document.createElement("p");
  status.className = "inbox-status muted";
  status.setAttribute("role", "status");
  const recovery = document.createElement("div");
  recovery.className = "inbox-recovery";
  const retry = document.createElement("button");
  retry.type = "button";
  retry.className = "btn btn-secondary";
  const people = document.createElement("a");
  // A search can contain a private message. Never pass it to discovery.
  people.href = "/people";
  people.textContent = uk ? "Знайти людей" : "Find people";
  recovery.append(retry, people);
  let matchesOutsideFilter = false;
  retry.addEventListener("click", () => {
    if (matchesOutsideFilter) {
      mode = "all";
      render();
      filters.querySelector('[data-filter="all"]').focus();
    } else {
      input.value = "";
      render();
      input.focus();
    }
  });
  let mode = "all";
  function filter(key, text) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.dataset.filter = key;
    button.addEventListener("click", () => { mode = key; render(); });
    filters.append(button);
  }
  function rebuildFilters() {
    filters.replaceChildren();
    filters.classList.remove("has-channels");
    filter("all", uk ? "Усі" : "All");
    filter("unread", unreadLabel());
    const favorites = rows.filter(row => row.link.dataset.starred === "1").length;
    if (favorites) {
      filters.classList.add("has-channels");
      filter("favorites", (uk ? "Обране · " : "Favorites · ") + favorites);
    }
    const drafts = rows.filter(row => row.draft).length;
    if (drafts) {
      filters.classList.add("has-channels");
      filter("drafts", (uk ? "Чернетки · " : "Drafts · ") + drafts);
    }
    if (rows.some(row => row.link.dataset.kind === "group")) filter("groups", uk ? "Групи" : "Groups");
    if (rows.some(row => row.link.dataset.kind === "channel")) {
      filters.classList.add("has-channels");
      filter("channels", uk ? "Канали" : "Channels");
    }
    if (!filters.querySelector('[data-filter="' + mode + '"]')) mode = "all";
  }
  rebuildFilters();
  function notifyPrivateTabs() {
    try {
      const channel = new BroadcastChannel("orysa:chat-lock");
      channel.postMessage("closed");
      channel.close();
    } catch {}
  }
  if (document.querySelector('meta[name="orysa-chat-closed"]')) notifyPrivateTabs();
  window.addEventListener("pageshow", e => {
    if (!e.persisted) return;
    // A restored public inbox bypasses the normal GET that closes the
    // private folder. Keep filters and scroll, but wait for that decision.
    if (!hiddenPage) {
      folder.inert = true;
      postJson("/messages/lock/close", {}).then(() => {
        notifyPrivateTabs();
        folder.inert = false;
      }).catch(() => location.reload());
    }
    rows = indexRows();
    rebuildFilters();
    render();
  });
  // Refresh only the conversation lists. Keep the open composer, keyboard
  // focus, scroll position and local filter intact. Never cross sessions.
  let version = form.dataset.snapshot, refreshing = null;
  window.addEventListener("pagehide", () => {
    refreshing?.abort();
    refreshing = null;
  });
  function removeEntry(href) {
    const row = rows.find(entry => entry.link.pathname === href);
    if (!row) return location.replace(listPath);
    for (const control of [row.link,row.star,row.more]) control?.remove();
    rows = rows.filter(item => item !== row);
    favoriteRevision++;
    version = null;
    rebuildFilters();
    render();
    filters.querySelector("[aria-pressed=true]")?.focus({preventScroll:true});
    refreshLists("changed");
  }
  window.addEventListener("orysa:counts", ({detail}) => {
    if (!editing) refreshLists(detail.inbox);
  });
  async function refreshLists(stamp) {
    if (!main.isConnected || !stamp || stamp === version || refreshing || document.hidden ||
        document.querySelector("dialog[open]")) return;
    if (main.querySelector(".inbox-star[data-busy]")) return;
    const revision = favoriteRevision;
    const request = refreshing = new AbortController();
    const deadline = setTimeout(() => request.abort(), 8000);
    try {
      const response = await fetch(listPath,{cache:"no-store",redirect:"error",headers:{"X-Requested-With":"fetch"},signal:request.signal});
      if (request !== refreshing) return;
      if (response.status === 423) return lockConversation();
      if (!response.ok) return;
      const next = new DOMParser().parseFromString(await response.text(),"text/html");
      if (request !== refreshing) return;
      const account = '.bottom-nav a[href^="/profile/"]';
      const nextForm = next.querySelector("main .chat-search");
      const nextVersion = nextForm?.dataset.snapshot;
      if (revision !== favoriteRevision || !nextVersion || nextVersion === version || !csrfToken() ||
          next.querySelector('meta[name="csrf-token"]')?.content !== csrfToken() ||
          next.querySelector(account)?.pathname !== document.querySelector(account)?.pathname ||
          document.querySelector("dialog[open]")) return;
      const nextDirect = next.querySelector("[data-direct-list]");
      if (!nextDirect?.matches("section.people-list")) return;
      const nextSecret = next.querySelector("main .secret-list");
      const nextGroups = next.querySelector('main a.dialog[href^="/chats/"]')?.closest("section");
      const active = document.activeElement;
      const morePath = active?.matches(".inbox-more") && active.previousElementSibling?.previousElementSibling?.pathname;
      const starPath = active?.matches(".inbox-star") && active.previousElementSibling?.pathname;
      const path = active?.matches("a.dialog,.sealed-link") && active.pathname;
      const key = active?.dataset.filter;
      main.dispatchEvent(new Event("orysa:leave-empty"));
      for (const part of [secrets,groups]) part?.remove();
      direct.replaceWith(...[nextDirect,nextSecret,nextGroups].filter(Boolean));
      direct = nextDirect;
      prepareLists();
      rows = indexRows();
      rebuildFilters();
      render();
      form.dataset.hasSaved = nextForm.dataset.hasSaved;
      main.dispatchEvent(new Event("orysa:lists-updated"));
      if (key) filters.querySelector('[data-filter="'+key+'"]')?.focus({preventScroll:true});
      if (path) Array.from(main.querySelectorAll("a.dialog,.sealed-link")).find(a=>a.pathname===path)?.focus({preventScroll:true});
      if (morePath) rows.find(r => r.link.pathname === morePath)?.more?.focus({preventScroll:true});
      if (starPath) rows.find(r => r.link.pathname === starPath)?.star?.focus({preventScroll:true});
      version = nextVersion;
    } catch { /* Retry on the next successful poll. */ }
    finally {
      clearTimeout(deadline);
      if (request === refreshing) refreshing = null;
    }
  }
  function render() {
    const query = normalize(input.value);
    let found = 0, matches = 0;
    for (const row of rows) {
      const inScope = mode === "all" || (mode === "favorites" && row.link.dataset.starred === "1") ||
        (mode === "drafts" && row.draft) || (mode === "groups" && row.link.dataset.kind === "group") ||
        (mode === "channels" && row.link.dataset.kind === "channel") || (mode === "unread" && row.unread);
      const match = row.text.includes(query);
      if (match) matches++;
      row.link.hidden = !inScope || !match;
      if (row.star) row.star.hidden = row.link.hidden;
      if (row.more) row.more.hidden = row.link.hidden;
      if (!row.link.hidden) found++;
    }
    if (secrets) {
      for (const entry of secrets.querySelectorAll(".sealed-link")) {
        const match = normalize(entry.textContent + " @" + entry.pathname.split("/")[2]).includes(query);
        if (match) matches++;
        entry.hidden = !match || !(mode === "all" || (mode === "unread" && entry.querySelector(".badge")));
        if (!entry.hidden) found++;
      }
      secrets.hidden = !secrets.querySelector(".sealed-link:not([hidden])");
    }
    const welcome = direct.querySelector(".empty-state");
    if (welcome) welcome.hidden = !!query || mode !== "all" || !!groups || !!secrets;
    for (const section of [direct, groups]) {
      if (section) section.hidden = !section.querySelector(".dialog:not([hidden]),.empty-state:not([hidden])");
    }
    for (const button of filters.children) {
      button.setAttribute("aria-pressed", String(button.dataset.filter === mode));
    }
    const emptyFolder = hiddenPage && !rows.length;
    const firstVisit = welcome && !welcome.hidden;
    recovery.hidden = found > 0 || emptyFolder || firstVisit;
    matchesOutsideFilter = !found && matches > 0;
    people.hidden = hiddenPage || matches > 0;
    if (emptyFolder) {
      status.textContent = t("Прихованих чатів поки немає","No hidden chats yet");
    } else if (found || firstVisit) {
      status.textContent = "";
    } else if (matchesOutsideFilter) {
      status.textContent = query
        ? (uk ? "Збіги в інших чатах" : "Matches in other chats") + " · " + matches
        : (uk ? "Непрочитаних чатів немає" : "No unread chats");
      retry.textContent = uk ? "Показати в усіх чатах" : "Show in all chats";
    } else {
      status.textContent = uk ? "У цьому списку збігів немає" : "No matches in this list";
      retry.textContent = uk ? "Очистити пошук" : "Clear search";
    }
  }
  main.classList.add("chat-inbox");
  const folder = make("a","inbox-folder");
  folder.href = hiddenPage ? "/messages" : "/messages?hidden=1";
  folder.dataset.filter = hiddenPage ? "visible" : "hidden";
  folder.title = hiddenPage ? t("До чатів","Back to chats") : t("Приховані чати","Hidden chats");
  folder.setAttribute("aria-label",folder.title);
  folder.append(symbol(hiddenPage ? "back" : "hide"),make("span","",folder.title));
  if (hiddenPage) {
    main.classList.add("inbox-private");
    const head = main.querySelector(".screen-head");
    head.prepend(folder);
    const setTitle = () => {
      head.querySelector("h1").textContent = t("Приховані","Hidden chats");
    };
    if (document.readyState === "complete") setTitle();
    else document.addEventListener("DOMContentLoaded", setTitle, {once:true});
    const hint = make("p","inbox-hint",t("Чати залишаються тут і після нових повідомлень. Натисни замок, щоб закрити доступ.",
      "These chats stay here when new messages arrive. Tap the lock to secure them."));
    head.after(hint);
  } else {
    form.append(folder);
    try {
      const elapsed = Date.now() - Number(sessionStorage.getItem(movedKey));
      sessionStorage.removeItem(movedKey);
      if (elapsed >= 0 && elapsed < 15000) movedNotice();
    } catch {}
  }
  input.placeholder = uk ? "Ім’я, група, текст…" : "Name, group, text…";
  input.setAttribute("aria-label", uk ? "Пошук за іменем, групою або останнім повідомленням" : "Search names, groups or last messages");
  form.querySelector("button[type=submit]").hidden = true;
  form.after(filters, status, recovery);
  form.addEventListener("submit", event => { event.preventDefault(); render(); input.blur(); });
  input.addEventListener("input", render);
  input.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.isComposing || event.defaultPrevented) return;
    if (input.value) input.value = "";
    else if (mode !== "all") mode = "all";
    else return;
    event.preventDefault();
    render();
  });
  window.addEventListener("pageshow",e => {
    if (e.persisted) {
      version = null;
      refreshLists("restored");
    }
    render();
  });
  render();
})();

// Progressive enhancement: keep server forms usable without JavaScript.
function setupMessageComposer(original) {
  if (!original || !original.form?.requestSubmit) return;
  const field = document.createElement("textarea");
  for (const {name,value} of original.attributes) {
    if (!["type","value"].includes(name)) field.setAttribute(name,value);
  }
  field.rows = 1;
  field.defaultValue = original.defaultValue;
  field.value = original.value;
  const focused = document.activeElement === original;
  original.replaceWith(field);
  const touch = matchMedia("(pointer: coarse)");
  field.addEventListener("keydown", e => {
    if (e.defaultPrevented || e.key !== "Enter" || e.isComposing || e.keyCode === 229 ||
        e.shiftKey || e.altKey || (touch.matches && !e.ctrlKey && !e.metaKey)) return;
    e.preventDefault();
    const send = field.form.querySelector('button[type="submit"]');
    if (!e.repeat && field.value.trim() && send && !send.disabled &&
        send.getAttribute("aria-busy") !== "true") field.form.requestSubmit(send);
  });
  if (!window.CSS?.supports("field-sizing","content")) {
    const resize = () => {
      const top = field.scrollTop;
      field.style.height = "auto";
      field.style.height = field.scrollHeight + "px";
      field.scrollTop = top;
    };
    field.addEventListener("input", resize);
    field.addEventListener("composerresize", resize);
    window.addEventListener("resize", resize);
    window.addEventListener("pageshow", resize);
    requestAnimationFrame(resize);
  }
  if (focused) field.focus({preventScroll:true});
}
document.querySelectorAll('main > form.message-form input[type="text"][name="body"]').forEach(setupMessageComposer);

// Place the call entry in a human conversation. The server checks mutual
// follows and offers call modes before any device can be switched on.
(function () {
  const uk = document.documentElement?.lang === "uk";
  const reply = document.querySelector(".message-form #reply-box");
  if (reply) reply.placeholder = uk ? "Повідомлення…" : "Message…";
  const history = document.querySelector('.screen-head > a[href="/calls"]');
  if (history) {
    history.className = "chat-icon";
    history.title = uk ? "Історія дзвінків" : "Call history";
    history.setAttribute("aria-label", history.title);
    history.innerHTML = '<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M3 5v5h5"/><path d="M3 10a9 9 0 1 1 1 7M12 7v5l3 2"/></svg>';
  }
  function panel(title, kind) {
    const dialog = document.createElement("dialog");
    dialog.className = "broadcast-sheet chat-sheet";
    dialog.setAttribute("aria-label", title);
    const row = document.createElement("div");
    row.className = "sheet-head";
    const label = document.createElement("h2");
    label.textContent = title;
    const close = document.createElement("button");
    close.type = "button";
    close.className = "broadcast-icon";
    close.setAttribute("aria-label", uk ? "Закрити" : "Close");
    close.textContent = "×";
    close.addEventListener("click", () => dialog.close());
    row.append(label, close);
    dialog.append(row);
    document.body.append(dialog);
    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "chat-icon " + kind;
    trigger.setAttribute("aria-label", title);
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.addEventListener("click", () => dialog.showModal());
    return {dialog, trigger};
  }
  const start = document.querySelector(".screen-head .new-chat");
  const group = start?.querySelector(".new-chat-form");
  const owner = document.querySelector('.bottom-nav a[href^="/profile/"]');
  if (group && owner && window.HTMLDialogElement?.prototype.showModal) {
    const {dialog, trigger} = panel(uk ? "Новий чат" : "New chat", "chat-start");
    const invite = panel(uk ? "Запросити друга" : "Invite a friend", "invite-friend");
    const sheet = invite.dialog;
    invite.trigger.className = "btn btn-secondary invite-friend";
    invite.trigger.textContent = sheet.getAttribute("aria-label");
    document.querySelector("main .chat-search")?.after(invite.trigger);
    const username = owner.pathname.slice("/profile/".length);
    const link = document.createElement("input");
    link.readOnly = true;
    link.setAttribute("aria-label", uk ? "Посилання для друга" : "Friend link");
    link.addEventListener("click", () => link.select());
    const info = document.createElement("p");
    info.className = "muted";
    info.setAttribute("role", "status");
    const copy = document.createElement("button");
    copy.type = "button";
    copy.className = "btn btn-primary";
    copy.textContent = uk ? "Скопіювати посилання" : "Copy link";
    const create = document.createElement("button");
    create.type = "button";
    create.className = "btn btn-secondary";
    create.textContent = uk ? "Створити одноразове запрошення для реєстрації" : "Create one-use signup link";
    create.hidden = true;
    sheet.classList.add("friend-sheet");
    const apply = document.createElement("button");
    apply.type = "button";
    apply.className = "btn btn-secondary";
    apply.textContent = uk ? "Друг без акаунта? Заявка на бету" : "No account? Beta application";
    apply.hidden = true;
    apply.addEventListener("click", () => {
      const signup = link.value === existing;
      link.value = signup ? location.origin + "/beta" : existing;
      info.textContent = signup
        ? (uk ? "Після заявки код видає адміністратор." : "An admin issues the code after application.")
        : (uk ? "Для друга з акаунтом Orysa." : "For an existing Orysa member.");
      apply.textContent = signup ? (uk ? "Назад до чату" : "Back to chat")
        : (uk ? "Заявка на бету" : "Beta application");
    });
    sheet.append(info, link, copy, create, apply);
    const existing = location.origin + "/login#chat=" + username;
    let pendingInvite = false;
    invite.trigger.addEventListener("click", async () => {
      if (link.value) return;
      link.value = existing;
      info.textContent = uk ? "Для друга, який уже має акаунт Orysa." : "For a friend who already uses Orysa.";
      // Only offer issuance if the server exposes the operator form.
      // Do not insert the private beta page into the DOM.
      try {
        const signup = await fetch("/register", {credentials:"omit", cache:"no-store", redirect:"error"});
        if (!signup.ok) return;
        const form = await signup.text();
        if (form.includes('action="/register"') && !form.includes('name="invite_code"')) {
          link.value = location.origin + "/register#chat=" + username;
          info.textContent = uk ? "Друг зможе зареєструватися або увійти й відкрити чат."
            : "Your friend can sign up or sign in and open your chat.";
          return;
        }
        const response = await fetch("/beta", {cache:"no-store", redirect:"error"});
        if (!response.ok) return;
        const html = await response.text();
        create.hidden = !html.includes('action="/beta/invites"');
      } catch { /* Existing members can still share a chat link offline. */ }
      apply.hidden = !create.hidden;
    });
    create.addEventListener("click", async () => {
      if (pendingInvite || link.value !== existing) return;
      pendingInvite = true;
      create.disabled = copy.disabled = true;
      try {
        const result = await postJson("/beta/invites", {wave:1, days:1, max_uses:1});
        if (!/^ORYSA-[\w-]{16}$/.test(result.code)) throw new Error();
        link.value = location.origin + "/register#chat=" + username + "&invite=" + result.code;
        create.hidden = true;
        info.textContent = uk ? "Для однієї реєстрації на 24 години. Надішліть приватно."
          : "One signup within 24 hours. Send privately.";
      } catch {
        info.textContent = uk ? "Запрошення не підтверджено. Перевірте сторінку бети."
          : "Invite not confirmed. Check the beta page.";
      } finally {
        pendingInvite = false;
        copy.disabled = false;
      }
    });
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(link.value);
        info.textContent = uk ? "Скопійовано. Надішліть другу приватно." : "Copied. Send privately.";
      } catch {
        link.select();
        info.textContent = uk ? "Скопіюйте виділене посилання." : "Copy the selected link.";
      }
    });
    window.addEventListener("pagehide", () => {
      link.value = "";
      create.hidden = apply.hidden = true;
      sheet.close();
    });
    dialog.classList.add("chat-picker");
    dialog.addEventListener("keydown", event => {
      if (event.key !== "Escape" || event.defaultPrevented || event.isComposing) return;
      event.preventDefault();
      dialog.close();
    });
    trigger.className = "btn btn-primary btn-icon chat-start";
    trigger.append(...start.querySelector("summary").childNodes);
    start.replaceWith(trigger);
    const modes = document.createElement("div");
    modes.className = "chat-modes";
    modes.setAttribute("role", "group");
    modes.setAttribute("aria-label", uk ? "Тип чату" : "Chat type");
    const direct = document.createElement("div");
    const field = document.createElement("input");
    field.type = "search";
    field.maxLength = 50;
    field.autocomplete = "off";
    field.placeholder = uk ? "Ім’я або @нік" : "Name or @username";
    field.setAttribute("aria-label", field.placeholder);
    const note = document.createElement("p");
    note.className = "muted";
    note.setAttribute("role", "status");
    const results = document.createElement("div");
    results.className = "chat-people";
    direct.append(field, note, results);
    // A link from Miso selects a person and opens a preview. No invite is sent here.
    let challenge = location.hash === "#ricochet";
    function personLink(url, displayName, username) {
      if (challenge && url === "/messages/orysa_assistant") return;
      const link = document.createElement("a");
      link.href = url + (challenge ? "#ricochet" : "");
      if (challenge) {
        link.className = "duel-person";
        const initial = document.createElement("span");
        initial.setAttribute("aria-hidden", "true");
        initial.textContent = Array.from(displayName.replace(/^@/, "").trim())[0]?.toUpperCase() || "•";
        link.append(initial);
      }
      const name = document.createElement("strong");
      name.textContent = displayName;
      const handle = document.createElement("small");
      handle.textContent = username;
      link.append(name, handle);
      results.append(link);
    }
    group.classList.remove("card");
    const kind = group.querySelector('[name="kind"]');
    kind.onchange = () => {
      const channel = kind.value === "channel";
      group.querySelector(".channel-note").hidden = !channel;
      group.querySelector("[type=submit]").textContent = channel
        ? (uk ? "Створити канал" : "Create channel") : (uk ? "Створити чат" : "Create chat");
    };
    dialog.append(modes, direct, group);

    let timer, pending;
    function cancelSearch() {
      clearTimeout(timer);
      pending?.abort();
      pending = null;
      results.replaceChildren();
      note.textContent = "";
    }
    async function lookup(q) {
      const request = new AbortController();
      pending = request;
      note.textContent = uk ? "Шукаємо…" : "Searching…";
      try {
        const response = await fetch("/api/search/suggest?q=" + encodeURIComponent(q),
          {signal: request.signal, headers: {Accept: "application/json"}});
        if (!response.ok) throw new Error();
        const data = await response.json();
        if (pending !== request) return;
        for (const item of data.suggestions) {
          if (item.type !== "user" || item.url === owner.pathname ||
              !/^\/profile\/[a-zA-Z0-9_]{3,30}$/.test(item.url)) continue;
          personLink(item.url.replace("/profile/", "/messages/"), item.hint || item.label, item.label);
        }
        note.textContent = results.childElementCount
          ? (uk ? "Знайдено людей · " : "People found · ") + results.childElementCount
          : (uk ? "Нікого не знайдено" : "No people found");
      } catch {
        if (pending === request) note.textContent = uk
          ? "Пошук недоступний. Спробуйте ще раз." : "Search unavailable. Try again.";
      } finally {
        if (pending === request) pending = null;
      }
    }
    function searchPeople(event) {
      cancelSearch();
      const q = field.value.trim();
      if (event?.isComposing) return;
      if (challenge && !q) {
        for (const row of document.querySelectorAll('main a.dialog[data-inbox-id][href^="/messages/"]')) {
          if (results.childElementCount === 5) break;
          personLink(row.pathname, row.querySelector(".author-name").textContent, "@" + row.pathname.split("/").pop());
        }
        note.textContent = uk ? "Обери суперника. Перед надсиланням побачиш умови гри."
          : "Pick an opponent. Review the rules before sending.";
        return;
      }
      if (q.replace(/^[@#]+/, "").length < 2) {
        note.textContent = uk ? "Введіть хоча б два символи" : "Enter at least two characters";
        return;
      }
      timer = setTimeout(() => lookup(q), 220);
    }
    field.addEventListener("input", searchPeople);
    field.addEventListener("keydown", event => {
      if (event.key === "Enter" && !event.isComposing) {
        event.preventDefault();
        if (results.firstElementChild) results.firstElementChild.focus();
        else if (!pending) searchPeople();
      }
    });
    function selectMode(isGroup) {
      direct.hidden = isGroup;
      group.hidden = !isGroup;
      modes.firstElementChild.setAttribute("aria-pressed", String(!isGroup));
      modes.lastElementChild.setAttribute("aria-pressed", String(isGroup));
      cancelSearch();
      if (!isGroup) searchPeople();
      (isGroup ? group.elements.namedItem("title") : field).focus();
    }
    for (const [label, isGroup] of [[uk ? "Особистий" : "Direct", false], [uk ? "Група / канал" : "Group / channel", true]]) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", () => selectMode(isGroup));
      modes.append(button);
    }
    const viewport = window.visualViewport;
    function positionPicker() {
      const inset = viewport?.scale === 1 ? Math.max(0, innerHeight - viewport.height - viewport.offsetTop) : 0;
      dialog.style.setProperty("--live-keyboard", Math.ceil(inset) + "px");
    }
    trigger.addEventListener("click", () => {
      viewport?.addEventListener("resize", positionPicker);
      viewport?.addEventListener("scroll", positionPicker);
      positionPicker();
      selectMode(false);
    });
    dialog.addEventListener("close", () => {
      if (dialog.open) return;
      trigger.focus({preventScroll:true});
      viewport?.removeEventListener("resize", positionPicker);
      viewport?.removeEventListener("scroll", positionPicker);
      cancelSearch();
      field.value = "";
    });
    if (challenge) {
      window.history.replaceState(window.history.state, "", location.pathname + location.search);
      const heading = dialog.querySelector("h2");
      const original = heading.textContent;
      heading.textContent = uk ? "Перлинний рикошет" : "Pearl Ricochet";
      dialog.setAttribute("aria-label", heading.textContent);
      modes.remove();
      const join = document.createElement("button");
      join.type = "button";
      join.className = "btn btn-secondary duel-friend";
      join.textContent = uk ? "Запросити друга в Orysa" : "Invite a friend to Orysa";
      invite.trigger.hidden = true;
      join.onclick = () => { dialog.close(); invite.trigger.click(); };
      dialog.append(join);
      dialog.addEventListener("close", () => {
        challenge = false;
        heading.textContent = original;
        dialog.setAttribute("aria-label", original);
        direct.before(modes);
        join.remove();
        invite.trigger.hidden = false;
      }, {once:true});
      trigger.click();
    }
  }
  const profile = document.querySelector("#world-room .profile-actions");
  if (profile?.querySelector('a[href^="/messages/"]')) profile.querySelector('a[href^="/calls/"]')?.remove();
  const head = document.querySelector(".conversation-head");
  function setupChatLayout(back) {
    back.setAttribute("aria-label", back.textContent.trim());
    back.className = "chat-icon chat-back";
    back.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 5-7 7 7 7"/></svg>';
    const wrapper = back.parentElement;
    head.prepend(back);
    wrapper.remove();
  }
  const groupInput = document.querySelector('.message-form[action^="/chats/"] textarea[name=body]');
  if (head && groupInput && window.HTMLDialogElement?.prototype.showModal) {
    const back = head.previousElementSibling?.querySelector('a[href="/messages"]');
    const members = head.querySelector(".muted");
    if (!back || !members) return;
    document.body.classList.add("group-chat");
    setupChatLayout(back);
    const options = panel(uk ? "Учасники групи" : "Group members", "chat-more");
    options.trigger.textContent = "•••";
    head.append(options.trigger);
    options.dialog.classList.add("group-options");
    options.dialog.append(members);
    for (const action of document.querySelectorAll('main > form[action$="/members"], main > form[action$="/leave"]')) {
      options.dialog.append(action);
    }
    return;
  }
  const box = document.querySelector(".conversation[data-poll-user]");
  if (!head || !box || !document.querySelector(".voice-form")) return;
  const callPath = "/calls/" + encodeURIComponent(box.dataset.pollUser);
  const calls = document.createElement("div");
  calls.className = "call-pair";
  calls.setAttribute("role", "group");
  calls.setAttribute("aria-label", uk ? "Дзвінок" : "Call");
  head.append(calls);
  function callLink(kind, label, path) {
    const link = document.createElement("a");
    link.className = "chat-icon " + kind;
    function sync(event) {
      const online = navigator.onLine || event?.type === "orysa:reachable";
      if (online) {
        link.setAttribute("href", path);
        link.removeAttribute("aria-disabled");
        link.removeAttribute("role");
      } else {
        link.removeAttribute("href");
        link.setAttribute("role", "link");
        link.setAttribute("aria-disabled", "true");
      }
      link.title = online ? label : (uk ? "Дзвінок недоступний без мережі" : "Calls unavailable offline");
      link.setAttribute("aria-label", link.title);
    }
    for (const type of ["offline", "online", "pageshow", "orysa:reachable"]) {
      window.addEventListener(type, sync);
    }
    sync();
    calls.append(link);
  }
  callLink("chat-call", uk ? "Голос" : "Voice", callPath);
  callLink("chat-video", uk ? "Відео" : "Video", callPath + "?mode=video");
  const back = document.querySelector('.back-link a[href="/messages"]');
  const search = document.querySelector(".chat-search");
  const voice = document.querySelector(".voice-form");
  // Меню «+» вкладень ініціалізується окремо нижче: шит живе
  // всередині форми повідомлення й власних форм не має.
  const block = document.querySelector("main > a.chat-block-link");
  if (!window.HTMLDialogElement || !reply || !back || !voice || !search) return;
  document.body.classList.add("direct-chat");
  setupChatLayout(back);
  const more = panel(uk ? "Дії в чаті" : "Chat options", "chat-more");
  // Search, saved messages and settings belong to the conversation.
  // Keep the full text field available while typing, even on narrow devices.
  head.append(more.trigger);
  more.trigger.title = more.trigger.getAttribute("aria-label");
  more.dialog.classList.add("chat-tools");
  more.dialog.append(search);
  // Keep the action sheet inside the part of the page above the keyboard.
  if (window.visualViewport) {
    const viewport = window.visualViewport;
    const moveTools = () => {
      if (!more.dialog.open) return;
      const inset = Math.max(0, innerHeight - viewport.height - viewport.offsetTop);
      more.dialog.style.setProperty("--tools-inset", inset + "px");
      more.dialog.style.setProperty("--tools-height", viewport.height + "px");
      if (search.contains(document.activeElement)) {
        const field = search.getBoundingClientRect();
        const bottom = Math.min(viewport.offsetTop + viewport.height, more.dialog.getBoundingClientRect().bottom);
        if (field.bottom > bottom - 8) more.dialog.scrollTop += field.bottom - bottom + 8;
      }
    };
    more.trigger.addEventListener("click", () => {
      moveTools();
      viewport.addEventListener("resize", moveTools);
      viewport.addEventListener("scroll", moveTools);
    });
    more.dialog.addEventListener("close", () => {
      viewport.removeEventListener("resize", moveTools);
      viewport.removeEventListener("scroll", moveTools);
    });
  }
  if (block) more.dialog.append(block);
  const audio = panel(T.voiceNote, "chat-audio");
  const record = voice.querySelector("#voice-record");
  const file = voice.querySelector('input[type="file"]');
  const submit = voice.querySelector('[type="submit"]');
  const pick = file.closest("label");
  reply.after(audio.trigger);
  audio.dialog.append(voice);
  record.hidden = !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder;
  pick.tabIndex = 0;
  pick.setAttribute("role", "button");
  pick.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); file.click(); }
  });
  const player = document.createElement("audio");
  player.controls = true;
  player.setAttribute("aria-label", T.voiceNote);
  const notice = document.createElement("small");
  notice.setAttribute("role", "status");
  const discard = document.createElement("button");
  discard.type = "button";
  discard.className = "voice-discard btn btn-secondary";
  const canRecord = !record.hidden;
  const progress = document.createElement("div");
  progress.className = "voice-progress";
  progress.setAttribute("aria-hidden", "true");
  submit.before(progress, player, notice, discard);
  discard.addEventListener("click", () => {
    if (busy) return;
    player.pause();
    file.value = "";
    // The existing change handler also revokes any pending recorder callbacks.
    file.dispatchEvent(new Event("change"));
    (canRecord ? record : pick).focus();
  });
  function voiceControls() {
    const ready = !!file.files.length;
    const live = record.hasAttribute("data-recording");
    pick.hidden = ready || live;
    record.hidden = ready || !canRecord;
    progress.hidden = !live;
    discard.hidden = !(ready || live);
    discard.disabled = busy;
    discard.textContent = ready ? T.removeFile : (uk ? "Скасувати" : "Cancel");
  }
  new MutationObserver(voiceControls).observe(record, {attributes:true,attributeFilter:["data-recording"]});
  let busy = false, uncertain = false, failure = "", voiceId, stopChecking;
  const sendLabel = submit.textContent;
  const closeVoice = audio.dialog.querySelector(".sheet-head button");
  audio.dialog.addEventListener("cancel", event => { if (busy) event.preventDefault(); });
  function syncVoiceSend() {
    voiceControls();
    const offline = navigator.onLine === false;
    submit.disabled = audio.trigger.disabled || busy || offline || !file.files.length;
    record.disabled = audio.trigger.disabled || busy;
    closeVoice.disabled = busy;
    submit.textContent = busy ? (uk ? "Надсилання…" : "Sending…") :
      uncertain ? (uk ? "Повторити" : "Retry") : sendLabel;
    let message = failure;
    if (busy) message = "";
    else if (offline) message = uk
      ? "Без мережі. Залиште вікно відкритим і надішліть запис після підключення."
      : "Offline. Keep this window open and send the recording when you reconnect.";
    else if (uncertain) message = uk ? "Надсилання не підтверджено. Можна повторити без дублювання."
      : "Delivery unconfirmed. You can retry without sending a duplicate.";
    notice.hidden = !message || !file.files.length;
    notice.textContent = notice.hidden ? "" : message;
  }
  for (const type of ["online", "offline", "pageshow"]) {
    window.addEventListener(type, syncVoiceSend);
  }
  file.addEventListener("click", event => { if (busy) event.preventDefault(); });
  voice.addEventListener("submit", async event => {
    event.preventDefault();
    syncVoiceSend();
    if (submit.disabled) return;
    const selected = file.files[0];
    stopChecking?.();
    busy = true;
    syncVoiceSend();
    const request = new AbortController();
    const cancel = () => request.abort();
    let deadline;
    try {
      if (!navigator.onLine || selected !== file.files[0]) return;
      player.pause();
      const body = new FormData(voice);
      body.set("client_message_id", voiceId);
      const wave = voiceWaves.get(selected);
      if (wave) body.set("voice_wave", wave);
      // Cancel a pending microphone grant before uploading the current preview.
      voice.dispatchEvent(new Event("cancelrecording"));
      deadline = setTimeout(cancel, 60000);
      window.addEventListener("offline", cancel);
      box.addEventListener("chatdenied", cancel);
      const response = await fetch(voice.action, {
        method: "POST", credentials: "same-origin", redirect: "error",
        headers: {Accept: "application/json"}, body, signal: request.signal
      });
      const result = await response.json();
      if (audio.trigger.disabled) return;
      if (isWriteRefusal(response, result) && !uncertain) {
        if (selected === file.files[0]) {
          failure = result.error;
          uncertain = false;
        }
        return;
      }
      const replayed = response.status === 200 && result.replayed === true;
      if ((!replayed && response.status !== 201) || result.ok !== true ||
          !Number.isSafeInteger(result.id) || result.id <= 0) throw new Error(T.chatUnconfirmed);
      if (selected === file.files[0]) {
        chatPulse();
        file.value = "";
        audio.dialog.close();
      }
      box.dispatchEvent(new CustomEvent("chatattachment", {detail: result.id}));
    } catch {
      if (selected === file.files[0] && audio.dialog.open) {
        uncertain = true;
        const path = voice.getAttribute("action").replace(/\/voice$/, "");
        stopChecking = watchChatReceipt(path, "voice", voiceId, notice, result => {
          if (selected !== file.files[0] || !audio.dialog.open) return;
          if (result.state === "sent") chatPulse();
          file.value = "";
          audio.dialog.close();
          showChatReceipt(box, result.state);
        });
      }
    } finally {
      window.removeEventListener("offline", cancel);
      box.removeEventListener("chatdenied", cancel);
      clearTimeout(deadline);
      busy = false;
      syncVoiceSend();
    }
  });
  function showAudio() {
    stopChecking?.();
    uncertain = false;
    failure = "";
    if (player.src) URL.revokeObjectURL(player.src);
    player.removeAttribute("src");
    const selected = file.files[0];
    voiceId = selected ? newMessageId() : null;
    player.hidden = submit.hidden = !selected;
    syncVoiceSend();
    if (selected) {
      player.src = URL.createObjectURL(selected);
      if (audio.dialog.open) player.focus({preventScroll:true});
    }
    else player.load();
  }
  showAudio();
  file.addEventListener("change", showAudio);
  file.addEventListener("recordstart", showAudio);
  file.addEventListener("recordready", showAudio);
  function clearVoice() {
    voice.dispatchEvent(new Event("cancelrecording"));
    player.pause();
    voice.reset();
    showAudio();
  }
  audio.dialog.addEventListener("close", () => {
    if (!audio.trigger.disabled) clearVoice();
  });
  box.addEventListener("chatdenied", () => {
    // Cancel synchronously. Permission can resolve before the queued close event.
    audio.trigger.disabled = file.disabled = true;
    clearVoice();
    audio.dialog.close();
  }, {once:true});
})();

// Keep the local file and its receipt together until confirmed or discarded.
// Never persist private media in the browser's draft storage.
(() => {
  const menu = document.querySelector(".attach-menu");
  if (!menu) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua,en) => uk ? ua : en;
  const box = document.querySelector(".conversation[data-poll-user]");
  const dialog = document.createElement("dialog");
  dialog.className = "attachment-review";
  dialog.setAttribute("aria-labelledby","attachment-title");
  dialog.innerHTML = '<h2 id="attachment-title"></h2><img alt="" hidden><strong dir="auto"></strong>' +
    '<small></small><p role="status"></p><footer><button type="button"></button><button type="button"></button></footer>';
  const image = dialog.querySelector("img");
  const [cancel,send] = dialog.querySelectorAll("button");
  const status = dialog.querySelector("p");
  cancel.textContent = t("Скасувати","Cancel");
  document.body.append(dialog);
  let pending, busy = false;
  function sync() {
    if (!pending) return;
    cancel.disabled = busy;
    dialog.classList.toggle("preparing-photo",pending.preparing);
    send.disabled = busy || pending.preparing || !navigator.onLine || !!pending.invalid;
    send.textContent = busy ? t("Надсилання…","Sending…") :
      pending.retry ? t("Повторити","Retry") : t("Надіслати","Send");
    status.textContent = pending.preparing ?
      t("Готуємо фото на пристрої…","Preparing photo on this device…") :
      pending.invalid || (!navigator.onLine ?
      t("Без мережі. Залиште вікно відкритим і повторіть після підключення.",
        "Offline. Keep this window open and retry when connected.") : pending.notice);
    status.hidden = !status.textContent;
  }
  function discard() {
    pending?.stopChecking?.();
    pending?.source?.removeAttribute("src");
    if (pending?.url) URL.revokeObjectURL(pending.url);
    pending = null;
    image.removeAttribute("src");
    image.hidden = true;
    dialog.querySelector("strong").textContent = "";
  }
  dialog.addEventListener("close", () => {
    discard();
    menu.querySelector("summary")?.focus({preventScroll:true});
  });
  dialog.addEventListener("cancel", e => { if (busy) e.preventDefault(); });
  cancel.onclick = () => dialog.close();
  for (const type of ["online","offline","pageshow"]) window.addEventListener(type,sync);
  // Server limits apply to the final upload, not the camera original.
  const maxPhoto = Number(menu.dataset.photoBytes) || 5 * 1048576;
  const maxEdge = Number(menu.dataset.photoEdge) || 8000;
  const maxPixels = Number(menu.dataset.photoPixels) || 25000000;
  const maxFile = Number(menu.dataset.fileBytes) || 10 * 1048576;
  const sizeLabel = dialog.querySelector("small");
  function formatBytes(bytes) {
    const mb = bytes >= 1048576;
    return new Intl.NumberFormat(uk ? "uk-UA":"en", {
      style:"unit", unit:mb ? "megabyte":"kilobyte", maximumFractionDigits:2
    }).format(bytes / (mb ? 1048576 : 1024));
  }

  // Canvas exports a single frame. Check the container before converting.
  async function animated(attempt) {
    const file = attempt.file;
    const header = new Uint8Array(await file.slice(0,32).arrayBuffer());
    const tag = (offset,length) => String.fromCharCode(...header.slice(offset,offset+length));
    if (tag(0,3) === "GIF") return true;
    if (tag(8,4) === "WEBP") return tag(12,4) === "VP8X" && !!(header[20] & 2);
    if (tag(1,3) !== "PNG") return false;
    // acTL must precede the first IDAT. Skip metadata without reading its payload.
    let offset = 8;
    while (pending === attempt && offset + 8 <= file.size) {
      const chunk = new DataView(await file.slice(offset,offset+8).arrayBuffer());
      const type = chunk.getUint32(4);
      if (type === 0x6163544c) return true; // acTL
      if (type === 0x49444154) break; // IDAT
      offset += chunk.getUint32(0) + 12;
    }
    return false;
  }

  function hasTransparency(ctx, width, height) {
    // Only needed when WebP export falls back to PNG. Bound the scratch buffer.
    for (let y=0; y<height; y+=64) {
      const bytes = ctx.getImageData(0,y,width,Math.min(64,height-y)).data;
      for (let a=3; a<bytes.length; a+=4) if (bytes[a] !== 255) return true;
    }
    return false;
  }

  async function fitPhoto(attempt, source) {
    const {naturalWidth:w, naturalHeight:h} = source;
    const canvas = document.createElement("canvas");
    // Bound canvas memory on phones and draw from the original on each pass.
    let scale = Math.min(1, Math.min(4096,maxEdge)/Math.max(w,h),
      Math.sqrt(Math.min(12500000,maxPixels)/(w*h)));
    let type = /\.jpe?g$/i.test(attempt.file.name) ? "image/jpeg" : "image/webp";
    const encode = quality => new Promise(resolve => canvas.toBlob(resolve,type,quality));
    try {
      for (let pass=0; pass<5 && pending === attempt; pass++) {
        canvas.width = Math.max(1,Math.floor(w*scale));
        canvas.height = Math.max(1,Math.floor(h*scale));
        const ctx = canvas.getContext("2d");
        if (!ctx) break;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(source,0,0,canvas.width,canvas.height);
        let result = await encode(.94);
        if (pending !== attempt) return;
        if (type === "image/webp" && (!result || result.type !== type)) {
          type = hasTransparency(ctx,canvas.width,canvas.height) ? "image/png" : "image/jpeg";
          if (result?.type !== type) result = await encode(.94);
        }
        if (result?.size > maxPhoto && type !== "image/png" && pending === attempt) {
          result = await encode(.85);
        }
        if (result?.size && result.size <= maxPhoto) {
          const ext = {"image/webp":"webp","image/png":"png","image/jpeg":"jpg"}[result.type];
          if (!ext) break;
          const name = attempt.file.name.replace(/\.[^.]+$/,"") || "photo";
          return {file:new File([result],name + "." + ext,{type:result.type}),
                  width:canvas.width, height:canvas.height};
        }
        scale *= result?.size ? Math.min(.82,.93*Math.sqrt(maxPhoto/result.size)) : .65;
      }
    } finally {
      canvas.width = canvas.height = 0;
    }
  }

  async function preparePhoto(attempt) {
    const original = attempt.file;
    const convert = /\.hei[cf]$/i.test(original.name);
    const source = new Image();
    attempt.source = source;
    try {
      source.src = attempt.url = URL.createObjectURL(original);
      await source.decode();
      if (pending !== attempt || !dialog.open) return;
      const w = source.naturalWidth, h = source.naturalHeight;
      if (!w || !h) throw new Error("Empty image");
      if (convert || original.size > maxPhoto || Math.max(w,h) > maxEdge || w*h > maxPixels) {
        if (await animated(attempt)) {
          URL.revokeObjectURL(attempt.url);
          attempt.url = null;
          attempt.invalid = t("Анімація завелика. Виберіть меншу, щоб зберегти всі кадри.",
                              "Animation too large. Choose a smaller one to keep all frames.");
          return;
        }
        const copy = await fitPhoto(attempt,source);
        if (pending !== attempt || !dialog.open) return;
        if (!copy) throw new Error("Photo encoding failed");
        URL.revokeObjectURL(attempt.url);
        attempt.file = copy.file;
        attempt.url = URL.createObjectURL(copy.file);
        dialog.querySelector("strong").textContent = copy.file.name;
        sizeLabel.textContent = formatBytes(original.size) + " → " + formatBytes(copy.file.size) +
          " · " + copy.width + " × " + copy.height;
      }
      image.src = attempt.url;
      image.hidden = false;
    } catch {
      if (attempt.url) URL.revokeObjectURL(attempt.url);
      attempt.url = null;
      attempt.invalid = convert ?
        t("Браузер не зміг відкрити це фото. Виберіть JPEG або PNG.",
          "This browser could not open the photo. Choose JPEG or PNG.") :
        t("Не вдалося підготувати фото. Спробуйте інше зображення або меншу копію.",
          "Could not prepare this photo. Try another image or a smaller copy.");
    } finally {
      source.removeAttribute("src");
      attempt.source = null;
      attempt.preparing = false;
      if (pending === attempt) sync();
    }
  }

  function preview(input) {
    const file = input.files?.[0];
    input.value = "";
    if (!file || pending) return;
    menu.open = false;
    const photo = /\.(png|jpe?g|webp|gif|hei[cf])$/i.test(file.name);
    const invalid = !file.size ? t("Файл порожній.","Empty file.") :
      !photo && file.size > maxFile ? t("Ліміт для файлів — ","File limit is ") + formatBytes(maxFile) + "." :
      /\.gif$/i.test(file.name) && file.size > maxPhoto ?
        t("Виберіть GIF до ","Choose a GIF up to ") + formatBytes(maxPhoto) + "." : "";
    pending = {file, id:newMessageId(), invalid, notice:"", preparing:photo && !invalid};
    const who = document.querySelector(".conversation-head .author-name")?.textContent;
    dialog.querySelector("h2").textContent = who ? t("Кому — ","To ") + who : t("Вкладення","Attachment");
    dialog.querySelector("strong").textContent = file.name;
    sizeLabel.textContent = formatBytes(file.size);
    sync();
    dialog.showModal();
    if (pending.preparing) preparePhoto(pending);
  }
  send.onclick = async () => {
    if (!pending || busy || pending.preparing || !navigator.onLine || pending.invalid) return;
    const attempt = pending;
    attempt.stopChecking?.();
    busy = true;
    attempt.notice = "";
    sync();
    const request = new AbortController();
    const abort = () => request.abort();
    const timeout = setTimeout(abort,60000);
    window.addEventListener("offline",abort);
    try {
      const body = new FormData();
      body.append("csrf_token", menu.dataset.csrf || "");
      body.append("client_message_id",attempt.id);
      body.append("file",attempt.file);
      const response = await fetch(menu.dataset.action, {
        method:"POST", credentials:"same-origin", redirect:"error", signal:request.signal,
        headers:{Accept:"application/json"}, body
      });
      const result = await response.json();
      if (pending !== attempt) return;
      if (isWriteRefusal(response, result) && !attempt.uncertain) {
        attempt.notice = result.error;
        attempt.retry = true;
        return;
      }
      if (!(response.status === 201 || (response.status === 200 && result.replayed === true)) ||
          result.ok !== true || !Number.isSafeInteger(result.id) || result.id <= 0) throw new Error();
      dialog.close();
      if (box) box.dispatchEvent(new CustomEvent("chatattachment",{detail:result.id}));
      else location.reload();
    } catch {
      if (!dialog.open || pending !== attempt) return;
      attempt.retry = attempt.uncertain = true;
      attempt.notice = t("Надсилання не підтверджено. Можна повторити без дублювання.",
        "Delivery unconfirmed. You can retry without sending a duplicate.");
      const path = menu.dataset.action.replace(/\/attach$/, "");
      attempt.stopChecking = watchChatReceipt(path, "attach", attempt.id, status, result => {
        if (pending !== attempt || !dialog.open) return;
        dialog.close();
        showChatReceipt(box, result.state);
      });
    } finally {
      busy = false;
      window.removeEventListener("offline",abort);
      clearTimeout(timeout);
      sync();
    }
  };
  menu.querySelectorAll(".attach-input").forEach(input => {
    input.addEventListener("change", () => preview(input));
  });
  // Закриття шита: дотик поза ним, Escape або свайп униз.
  document.addEventListener("pointerdown", event => {
    if (menu.open && !menu.contains(event.target)) {
      menu.removeAttribute("open");
    }
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open) {
      menu.removeAttribute("open");
    }
  });
  const sheet = menu.querySelector(".attach-options");
  let touchY = null;
  sheet?.addEventListener("touchstart", event => {
    touchY = event.touches[0]?.clientY ?? null;
  }, {passive: true});
  sheet?.addEventListener("touchend", event => {
    const endY = event.changedTouches[0]?.clientY;
    if (touchY !== null && endY !== undefined && endY - touchY > 48) {
      menu.removeAttribute("open");
    }
    touchY = null;
  }, {passive: true});
})();

function setupPeerTyping(header, presence, box) {
  const initialTyping = header.querySelector(".typing");
  const typing = document.createElement("span");
  typing.className = "peer-typing";
  typing.setAttribute("role","status");
  typing.innerHTML = '<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span>';
  typing.append(document.documentElement.lang === "uk" ? "друкує" : "typing");
  presence.after(typing);
  let typingExpiry;
  function setTyping(active) {
    clearTimeout(typingExpiry);
    typing.hidden = !active;
    presence.hidden = active;
    if (active) typingExpiry = setTimeout(() => setTyping(false), 5100);
  }
  setTyping(!!initialTyping);
  initialTyping?.remove();
  box.addEventListener("chatupdate", ({detail}) => setTyping(detail.typing === true));
  window.addEventListener("offline", () => setTyping(false));
  window.addEventListener("pagehide", () => setTyping(false));
}

function setupChatSendButton(send) {
  send.setAttribute("aria-label", send.textContent.trim());
  send.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 3 9.8 14.2M21 3l-7 18-4.2-6.8L3 10Z"/></svg>';
}

// Keep the draft, focus and selection in the native textarea. All send paths
// still go through the existing delivery and retry checks on the form.
function setupChatEditor(input, send, nearLatest, showLatest) {
  const form = input.form;
  const uk = document.documentElement.lang === "uk";
  const mobile = navigator.userAgentData?.mobile || /Android|iPhone|iPad|Mobile/.test(navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  if (!mobile) {
    input.setAttribute("aria-description", uk ? "Enter надсилає, Shift + Enter додає рядок." :
      "Enter to send, Shift + Enter for a new line.");
  }
  input.addEventListener("keydown", event => {
    if (event.key !== "Enter" || event.defaultPrevented || event.isComposing || event.keyCode === 229 ||
        event.shiftKey || event.altKey || (mobile && !event.ctrlKey && !event.metaKey)) return;
    event.preventDefault();
    if (!event.repeat && !send.disabled && input.value.trim()) form.requestSubmit(send);
  });

  const counter = document.createElement("span");
  counter.className = "chat-remaining";
  counter.id = "chat-remaining";
  input.setAttribute("aria-describedby", counter.id);
  form.append(counter);
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "chat-icon emoji-toggle";
  toggle.title = uk ? "Додати емодзі" : "Insert emoji";
  toggle.setAttribute("aria-label", toggle.title);
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-controls", "chat-emoji");
  toggle.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9.25"/><path d="M8 14a4.8 4.8 0 0 0 8 0M9 9h.01M15 9h.01"/></svg>';
  const picker = document.createElement("div");
  picker.id = "chat-emoji";
  picker.className = "chat-emoji";
  picker.hidden = true;
  picker.setAttribute("role", "group");
  picker.setAttribute("aria-label", toggle.title);
  if (form.querySelector(".chat-audio")) {
    const field = document.createElement("div");
    field.className = "chat-write";
    input.before(field, picker);
    field.append(input, toggle);
  } else input.before(toggle, picker);
  // Pointer users can tap the controls without dismissing the keyboard.
  for (const target of [send, toggle, picker]) {
    target.addEventListener("mousedown", event => {
      if (document.activeElement === input) event.preventDefault();
    });
  }
  function close() {
    picker.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
  }
  toggle.addEventListener("click", () => {
    if (!picker.hidden) return close();
    if (!picker.childElementCount) {
      for (const symbol of "😊 😂 🥹 😍 🥰 😘 😎 🤔 🙌 👋 👍 🫶 💜 ❤️ 🔥 ✨ 🎉 🌻".split(" ")) {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = symbol;
        button.addEventListener("click", () => {
          const start = input.selectionStart, end = input.selectionEnd;
          close();
          input.focus({preventScroll: true});
          if (input.value.length - (end - start) + symbol.length > input.maxLength) return;
          input.setRangeText(symbol, start, end, "end");
          input.dispatchEvent(new Event("input", {bubbles: true}));
        });
        picker.append(button);
      }
    }
    const free = input.maxLength - input.value.length + input.selectionEnd - input.selectionStart;
    for (const button of picker.children) button.disabled = button.textContent.length > free;
    const top = form.getBoundingClientRect().top - (window.visualViewport?.offsetTop || 0);
    picker.style.maxHeight = Math.max(52, top - 80) + "px";
    picker.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
  });
  for (const type of ["pointerdown", "focusin"]) {
    document.addEventListener(type, event => {
      if (!picker.hidden && !picker.contains(event.target) && !toggle.contains(event.target)) close();
    });
  }
  form.addEventListener("keydown", event => {
    if (event.key !== "Escape" || picker.hidden) return;
    event.preventDefault();
    close();
    input.focus({preventScroll: true});
  });

  // Only follow the keyboard while editing at the end of the thread. A
  // search sheet or a pinch gesture must not reposition the conversation.
  const viewport = window.visualViewport;
  if (viewport) {
    const main = form.closest("main");
    let previousInset = 0;
    function positionComposer() {
      const editing = form.contains(document.activeElement) && viewport.scale === 1;
      const inset = editing ? Math.ceil(Math.max(0, innerHeight - viewport.height - viewport.offsetTop)) : 0;
      const top = editing ? Math.max(0, Math.round(viewport.offsetTop)) : 0;
      main.style.setProperty("--chat-visual-top", top + "px");
      if (inset === previousInset) return;
      const follow = inset > previousInset && nearLatest();
      previousInset = inset;
      main.style.setProperty("--chat-inset", inset + "px");
      if (follow) {
        if (input.selectionEnd === input.value.length) input.scrollTop = input.scrollHeight;
        showLatest(true);
      }
    }
    viewport.addEventListener("resize", positionComposer);
    viewport.addEventListener("scroll", positionComposer);
    window.addEventListener("resize", positionComposer);
    form.addEventListener("focusin", () => {
      positionComposer();
      // iOS повідомляє про клавіатуру із затримкою після фокуса:
      // повторні перевірки не дають композеру лишитися під нею.
      setTimeout(positionComposer, 60);
      setTimeout(positionComposer, 300);
    });
    form.addEventListener("focusout", event => {
      if (!form.contains(event.relatedTarget)) positionComposer();
    });
  }

  function fit() {
    const height = form.offsetHeight;
    const follow = nearLatest();
    const scroll = input.scrollTop;
    const remaining = input.maxLength - input.value.length;
    counter.hidden = remaining > 80;
    counter.textContent = counter.hidden ? "" : (uk ? "Залишилось " : "Remaining ") + remaining;
    form.classList.toggle("has-text", !!input.value.trim());
    // Use the whole width on small screens for paragraphs and longer drafts.
    const direct = form.querySelector(".chat-write");
    // Expand only for multi-line drafts. Previously the entire toolbar
    // jumped onto its own row after seven characters at 320px.
    const limit = direct ? Math.max(22, Math.floor((form.clientWidth - 190) / 4.6)) : 48;
    form.classList.toggle("chat-long", input.value.length > limit || /\n[^\n]*\n/.test(input.value));
    input.style.height = "auto";
    // While a send is pending both action buttons may still occupy space.
    // Do not measure a wrapped placeholder as a second line of input.
    if (input.value) input.style.height = input.scrollHeight + "px";
    input.scrollTop = input.selectionEnd === input.value.length ? input.scrollHeight : scroll;
    if (form.offsetHeight !== height && follow && document.activeElement === input) showLatest(true);
  }
  input.addEventListener("input", () => { close(); fit(); });
  form.addEventListener("submit", close);
  window.addEventListener("resize", fit);
  document.fonts?.ready.then(fit);
  fit();
  return fit;
}

/* Shared delivery and draft protection. Only direct chats have a polling API. */
(function () {
  const group = document.querySelector('.message-form[action^="/chats/"][action$="/messages"]');
  const form = group || document.querySelector('.message-form[action^="/messages/"]');
  const box = document.querySelector(group ? ".conversation" : ".conversation[data-poll-user]");
  if (!form || !box || !window.fetch) return;
  const input = form.querySelector('textarea[name="body"]');
  const send = form.querySelector('button[type="submit"]');
  if (!input || !send) return;
  for (const actions of box.querySelectorAll(".bubble-actions")) {
    const details = document.createElement("details");
    details.className = "chat-options";
    const toggle = document.createElement("summary");
    toggle.textContent = "•••";
    toggle.setAttribute("aria-label", T.chatActions);
    actions.before(details);
    details.append(toggle, actions);
  }
  // The viewer uses the open conversation only. Loading a photo must not
  // fetch the rest of a private album or change the chat's position.
  if (window.HTMLDialogElement?.prototype.showModal) {
    const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
    const chatPhotos = () => [...box.querySelectorAll("img.chat-photo")];
    let activePhoto, denied = false;
    function markChatPhotos() {
      for (const img of chatPhotos()) {
        if (img.tabIndex < 0) {
          const link = img.closest("a.chat-photo-link");
          if (link) link.tabIndex = -1;
          img.tabIndex = 0;
          img.setAttribute("role", "button");
          img.setAttribute("aria-label", t("Відкрити фото", "Open photo") + (img.alt ? " · " + img.alt : ""));
          img.setAttribute("aria-haspopup", "dialog");
        }
      }
    }
    markChatPhotos();
    box.addEventListener("chatupdate", markChatPhotos);
    box.addEventListener("chatack", markChatPhotos);
    box.addEventListener("chatdenied", () => {
      denied = true;
      activePhoto?.close();
      for (const img of chatPhotos()) {
        img.removeAttribute("src");
        (img.closest("a.chat-photo-link") || img).remove();
      }
    });

    box.addEventListener("galleryphoto", event => {
      const img = event.detail;
      if (!img?.matches?.(".gallery-item img")) return;
      const gallery = img.closest("dialog.chat-gallery[open]");
      if (gallery) openChatPhoto(img, gallery);
    });
    function openChatPhoto(startImg, gallery = null) {
      if (denied || activePhoto || !(gallery || box).contains(startImg)) return;
      const viewer = document.createElement("dialog");
      activePhoto = viewer;
      viewer.className = "post-viewer chat-photo-viewer";
      viewer.setAttribute("aria-label", t("Фото з розмови", "Conversation photo"));
      const lifetime = new AbortController();
      const options = {signal: lifetime.signal};
      function add(parent, tag, cls) {
        const node = document.createElement(tag);
        node.className = cls;
        parent.append(node);
        return node;
      }
      function control(parent, cls, label, path, action) {
        const btn = add(parent, "button", cls);
        btn.type = "button";
        btn.setAttribute("aria-label", label);
        btn.title = label;
        btn.innerHTML = '<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + path + '"/></svg>';
        btn.onclick = action;
        return btn;
      }
      const head = add(viewer, "div", "photo-top");
      control(head, "viewer-close", T.close, "M6 6l12 12M6 18 18 6", () => viewer.close());
      const meta = add(head, "div", "photo-from");
      const sender = add(meta, "strong", "");
      sender.dir = "auto";
      const when = add(meta, "small", "");
      const counter = add(head, "span", "viewer-counter");
      counter.setAttribute("role", "status");
      const stage = add(viewer, "div", "photo-stage");
      const image = add(stage, "img", "");
      image.draggable = false;
      const error = add(stage, "span", "photo-failed");
      error.setAttribute("role", "status");
      error.textContent = t("Не вдалося відкрити фото", "Could not load the photo");
      error.hidden = true;
      const tools = add(viewer, "div", "photo-tools");
      const prev = control(tools, "viewer-nav viewer-prev", t("Попереднє фото", "Previous photo"),
        "M15 5l-7 7 7 7", () => show(-1));
      const zoom = control(tools, "photo-zoom", "", "M17 17l4 4M19 11a8 8 0 1 1-16 0 8 8 0 0 1 16 0M8 11h6", () => toggle(0, 0));
      const mark = document.createElementNS("http://www.w3.org/2000/svg", "path");
      mark.setAttribute("d", "M11 8v6");
      zoom.querySelector("svg").append(mark);
      zoom.setAttribute("aria-keyshortcuts", "Plus - 0");
      const percent = add(zoom, "span", "");
      let current = startImg, jump = false;
      const go = control(tools, "photo-jump", t("Перейти до повідомлення", "Go to message"),
        "M5 17l-2 4 6-2h8a4 4 0 0 0 4-4V8a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v6q0 2 2 3M8 10h8M8 14h5",
        () => { jump = true; viewer.close(); });
      add(go, "span", "").textContent = t("До чату", "Message");
      const next = control(tools, "viewer-nav viewer-next", t("Наступне фото", "Next photo"),
        "M9 5l7 7-7 7", () => show(1));

      // All gesture coordinates are relative to the center of the viewport.
      // Fit the actual photo without treating its letterbox as part of it.
      const pointers = new Map();
      let scale = 1, x = 0, y = 0, width = 0, height = 0, fitW = 0, fitH = 0;
      let start, previousTap, pinching;
      const clamp = (v, limit) => Math.max(-limit, Math.min(limit, v));
      function paint() {
        x = clamp(x, Math.max(0, (fitW * scale - width) / 2));
        y = clamp(y, Math.max(0, (fitH * scale - height) / 2));
        image.style.transform = "translate3d(" + x + "px," + y + "px,0) scale(" + scale + ")";
        const value = Math.round(scale * 100) + "%";
        const label = scale > 1 ? t("Повернути розмір", "Fit photo") : t("Збільшити фото", "Zoom in");
        mark.style.display = scale > 1 ? "none" : "";
        if (percent.textContent !== value) percent.textContent = value;
        zoom.title = label;
        zoom.setAttribute("aria-label", label + " · " + value);
        stage.classList.toggle("zoomed", scale > 1);
      }
      function fit() {
        width = stage.clientWidth;
        height = stage.clientHeight;
        const ratio = Math.min(width / image.naturalWidth, height / image.naturalHeight);
        fitW = image.naturalWidth * ratio || 0;
        fitH = image.naturalHeight * ratio || 0;
        pointers.clear();
        start = previousTap = null;
        scale = 1;
        x = y = 0;
        paint();
      }
      function magnify(value, fromX = 0, fromY = 0, toX = fromX, toY = fromY) {
        if (zoom.disabled) return;
        const nextScale = Math.max(1, Math.min(5, value));
        x = toX - (fromX - x) * nextScale / scale;
        y = toY - (fromY - y) * nextScale / scale;
        scale = nextScale;
        paint();
      }
      function toggle(cx, cy) {
        magnify(scale > 1 ? 1 : 2.5, cx, cy);
      }
      image.onload = () => {
        error.hidden = true;
        zoom.disabled = false;
        fit();
        image.style.visibility = "";
      };
      image.onerror = () => {
        error.hidden = false;
        image.style.visibility = "hidden";
        zoom.disabled = true;
      };
      function show(step) {
        if (!viewer.open) return;
        const photos = gallery ? [...gallery.querySelectorAll(".gallery-item img")] : chatPhotos();
        const old = photos.indexOf(current);
        if (old < 0) return viewer.close();
        const index = (old + step + photos.length) % photos.length;
        const selected = photos[index];
        counter.textContent = (index + 1) + " / " + photos.length;
        prev.hidden = next.hidden = photos.length < 2;
        if (current === selected && image.hasAttribute("src")) return;
        current = selected;
        const row = current.closest(gallery ? ".gallery-item" : ".bubble-row");
        sender.textContent = row.classList.contains("mine") ? t("Ти", "You") :
          document.querySelector(".conversation-head .author-name")?.textContent.trim() || box.dataset.pollUser || "";
        const date = new Date(gallery ? row.dataset.date : row.querySelector("time")?.dateTime);
        when.textContent = Number.isFinite(date.getTime()) ? date.toLocaleString(document.documentElement.lang,
          {day:"numeric", month:"short", year:"numeric", hour:"2-digit", minute:"2-digit"}) : "";
        zoom.disabled = true;
        error.hidden = true;
        image.style.visibility = "hidden";
        image.alt = current.alt;
        image.src = current.currentSrc || current.src;
        fit();
        if (gallery) gallery.dispatchEvent(new CustomEvent("gallerypreview",{detail:{viewer,row}}));
      }

      function pair() {
        const [a, b] = pointers.values();
        return {x:(a.x + b.x)/2, y:(a.y + b.y)/2, distance:Math.max(1, Math.hypot(a.x - b.x, a.y - b.y))};
      }
      function point(event) {
        const rect = stage.getBoundingClientRect();
        return {x:event.clientX - rect.left - width/2, y:event.clientY - rect.top - height/2};
      }
      // Own the pan completely. A native fling can otherwise swallow the
      // next tap on the controls even with touch-action set to none.
      stage.addEventListener("touchmove", event => {
        if (event.cancelable) event.preventDefault();
      }, {passive:false});
      stage.onpointerdown = event => {
        if (event.button !== 0 || pointers.size >= 2) return;
        const p = point(event);
        pointers.set(event.pointerId, p);
        stage.setPointerCapture(event.pointerId);
        pinching = pointers.size === 2;
        if (pinching) previousTap = null;
        start = { ...p, at:performance.now(), zoomed:scale > 1 };
      };
      stage.onpointermove = event => {
        const previous = pointers.get(event.pointerId);
        if (!previous) return;
        const before = pointers.size === 2 && pair();
        const p = point(event);
        pointers.set(event.pointerId, p);
        if (before) {
          const after = pair();
          magnify(scale * after.distance / before.distance, before.x, before.y, after.x, after.y);
        } else if (scale > 1) {
          x += p.x - previous.x;
          y += p.y - previous.y;
          paint();
        }
      };
      stage.onpointercancel = stage.onlostpointercapture = event => {
        if (pointers.delete(event.pointerId)) previousTap = start = null;
      };
      stage.onpointerup = event => {
        if (!pointers.delete(event.pointerId) || pointers.size || !start || pinching) return;
        const p = point(event);
        const dx = p.x - start.x, dy = p.y - start.y;
        const now = performance.now();
        if (!start.zoomed && Math.abs(dx) > 48 && Math.abs(dx) > 1.5 * Math.abs(dy)) {
          previousTap = null;
          show(dx < 0 ? 1 : -1);
        } else if (Math.hypot(dx, dy) < 12 && now - start.at < 420) {
          if (previousTap && now - previousTap.at < 350 && Math.hypot(previousTap.x - p.x, previousTap.y - p.y) < 42) {
            previousTap = null;
            toggle(p.x, p.y);
          } else previousTap = {...p, at:now};
        } else previousTap = null;
      };
      viewer.onkeydown = event => {
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        const key = event.key;
        if (key === "+" || key === "=") magnify(scale * 1.5);
        else if (key === "-") magnify(scale / 1.5);
        else if (key === "0") magnify(1);
        else if (scale > 1 && ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(key)) {
          x += key === "ArrowLeft" ? 64 : key === "ArrowRight" ? -64 : 0;
          y += key === "ArrowUp" ? 64 : key === "ArrowDown" ? -64 : 0;
          paint();
        } else if (key === "ArrowLeft" || key === "ArrowRight") show(key === "ArrowLeft" ? -1 : 1);
        else return;
        event.preventDefault();
      };
      const resize = new ResizeObserver(fit);
      resize.observe(stage);
      box.addEventListener("chatupdate", () => show(0), options);
      box.addEventListener("messagechange", () => show(0), options);
      gallery?.addEventListener("close", () => viewer.close(), options);
      window.addEventListener("pagehide", () => viewer.close(), options);
      viewer.onclose = () => {
        lifetime.abort();
        resize.disconnect();
        image.removeAttribute("src");
        viewer.remove();
        activePhoto = null;
        if (denied) return;
        const target = jump ? current : startImg;
        if (gallery) {
          if (gallery.open && gallery.contains(target)) {
            const row = target.closest(".gallery-item");
            row.focus({preventScroll:true});
            if (jump) row.dispatchEvent(new Event("galleryjump",{bubbles:true}));
          }
        } else if (box.contains(target)) {
          target.focus({preventScroll:true});
          if (jump) target.scrollIntoView({block:"center", behavior:"instant"});
        }
      };
      document.body.append(viewer);
      viewer.showModal();
      show(0);
    }
    function photoTarget(event) {
      return event.target.closest?.("img.chat-photo") || event.target.closest?.("a.chat-photo-link")?.querySelector("img.chat-photo");
    }
    box.addEventListener("click", event => {
      const img = photoTarget(event);
      if (!img || !box.contains(img)) return;
      event.preventDefault();
      if (!box.classList.contains("msg-selecting")) openChatPhoto(img);
    });
    box.addEventListener("keydown", event => {
      if (!["Enter", " "].includes(event.key)) return;
      const img = photoTarget(event);
      if (!img) return;
      event.preventDefault();
      if (!box.classList.contains("msg-selecting")) openChatPhoto(img);
    });
  }
  const params = new URLSearchParams(location.search);
  const filtered = !!params.get("q") || !!params.get("before") || params.get("saved") === "1" ||
    (!group && !!box.dataset.around);
  const live = !group && !filtered;
  const path = form.getAttribute("action");
  const account = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const reply = form.elements.reply_to;
  let fragment = "";
  // One draft follows the conversation when a quote is changed or cancelled.
  const topic = Number(box.dataset.topic) || 0;
  const topicQuery = topic ? "?topic=" + topic : "";
  const draftKey = "orysa-draft:" + account + ":" + path + topicQuery + chatDraftSuffix(box);
  // A receipt travels only with this account's matching draft and quote.
  const uncertainKey = draftKey + "unconfirmed";
  let receipt = null, uncertain = "", confirming, draftRevision = 0, replyRevision = 0, stopChecking;
  function matchesUnconfirmed() {
    return !!uncertain && input.value.trim() === uncertain;
  }
  function markUncertain(body) {
    uncertain = body.trim();
    if (!uncertain) receipt = null;
    syncUncertainFlag();
  }
  // Keep the last attempt in memory until it is resolved or superseded.
  // Persist no additional message text, even on reload or undo.
  function syncUncertainFlag() {
    if (!account) return;
    try {
      if (matchesUnconfirmed()) sessionStorage.setItem(uncertainKey, receipt ? JSON.stringify(receipt) : "1");
      else sessionStorage.removeItem(uncertainKey);
    } catch {}
  }
  const replyKey = draftKey + "reply";
  // Only a timestamp inserted by the voice controls belongs to the
  // reply. A matching string typed by the user stays part of the draft.
  let voicePrefix = "";
  function saveReply() {
    if (!account) return;
    try {
      if (input.value.trim() && reply.value && messageRow(Number(reply.value))) {
        sessionStorage.setItem(replyKey, reply.value);
        sessionStorage.setItem(replyKey + ":part", fragment);
        if (voicePrefix) sessionStorage.setItem(replyKey + ":cue", voicePrefix);
        else sessionStorage.removeItem(replyKey + ":cue");
      } else {
        sessionStorage.removeItem(replyKey);
        sessionStorage.removeItem(replyKey + ":part");
        sessionStorage.removeItem(replyKey + ":cue");
      }
    } catch {}
  }
  function saveDraft() {
    if (!account) return;
    saveReply();
    try {
      if (input.value) sessionStorage.setItem(draftKey, input.value);
      else sessionStorage.removeItem(draftKey);
    } catch {}
  }
  try {
    if (account && !input.value) {
      input.value = (reply?.value && sessionStorage.getItem(draftKey + reply.value)) ||
        sessionStorage.getItem(draftKey) || "";
      if (reply?.value && input.value) {
        sessionStorage.setItem(draftKey, input.value);
        sessionStorage.removeItem(draftKey + reply.value);
      }
    }
  } catch {}
  try {
    if (account && sessionStorage.getItem(uncertainKey)) {
      uncertain = input.value.trim();
      const saved = JSON.parse(sessionStorage.getItem(uncertainKey));
      if (typeof saved?.id === "string") receipt = saved;
      if (!uncertain) markUncertain("");
    }
  } catch {}
  let reachable = navigator.onLine;
  const header = document.querySelector(".conversation-head");
  const presence = header?.querySelector(".chat-presence");
  if (presence) setupPeerTyping(header, presence, box);

  // Only send the flag. Keep start/stop ordered even on a slow connection.
  let lastTyping = 0, typingTimer, postingTyping = false, queuedTyping;
  async function sendTyping(active) {
    queuedTyping = active;
    if (postingTyping) return;
    postingTyping = true;
    while (queuedTyping !== undefined) {
      const value = queuedTyping;
      queuedTyping = undefined;
      const request = new AbortController();
      const timeout = setTimeout(() => request.abort(), 4000);
      try { await postJson(path + "/typing", {active:value}, request.signal); }
      catch {} finally { clearTimeout(timeout); }
    }
    postingTyping = false;
  }
  function stopTyping() {
    clearTimeout(typingTimer);
    if (lastTyping) sendTyping(false);
    lastTyping = 0;
  }
  input.addEventListener("blur", stopTyping);
  form.addEventListener("submit", stopTyping);
  document.addEventListener("visibilitychange", () => { if (document.hidden) stopTyping(); });
  input.addEventListener("input", () => {
    draftRevision++;
    if (voicePrefix && !input.value.startsWith(voicePrefix)) voicePrefix = "";
    if (status.dataset.refused) {
      delete status.dataset.refused;
      status.textContent = reachable ? "" : offline;
    }
    saveDraft();
    if (uncertain) {
      syncUncertainFlag();
      if (!send.disabled && matchesUnconfirmed()) status.textContent = T.chatUnconfirmed;
      else if (status.textContent === T.chatUnconfirmed) status.textContent = reachable ? "" : offline;
    }
    if (group || !reachable || document.hidden) return;
    if (!input.value.trim()) return stopTyping();
    clearTimeout(typingTimer);
    typingTimer = setTimeout(stopTyping, 2800);
    const now = Date.now();
    if (now - lastTyping < 2000) return;
    lastTyping = now;
    sendTyping(true);
  });

  const status = document.createElement("span");
  status.className = "chat-status";
  if (uncertain) status.textContent = T.chatUnconfirmed;
  status.setAttribute("role", "status");
  const offline = document.documentElement.lang === "uk"
    ? "Немає мережі. Текст залишився в чаті." : "Offline. Your text is still here.";
  const recovering = document.documentElement.lang === "uk"
    ? "Відновлюємо зв’язок…" : "Reconnecting…";
  form.addEventListener("submit", submitMessage);
  if (!group) form.addEventListener("sendoptions", submitMessage);
  const jump = document.createElement("button");
  jump.className = "chat-jump";
  jump.type = "button";
  jump.hidden = true;
  form.prepend(status, jump);
  const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)");
  const unseen = new Set();
  function nearLatest(tolerance = 72) {
    const bottom = Math.min(form.getBoundingClientRect().top, window.innerHeight);
    return box.getBoundingClientRect().bottom <= bottom + tolerance;
  }
  function clearJump() {
    unseen.clear();
    jump.hidden = true;
  }
  function offerLatest() {
    jump.textContent = document.documentElement.lang === "uk" ? "↓ До останніх" : "↓ Latest";
    jump.hidden = false;
  }
  function rememberIncoming(ids) {
    for (const id of ids) if (messageRow(id)) unseen.add(id);
    if (!unseen.size) return;
    // Group refresh rebuilds the rows. Resolve stable IDs again after deletions.
    for (const id of unseen) if (!messageRow(id)) unseen.delete(id);
    if (!unseen.size) {
      if (nearLatest(8)) clearJump();
      else offerLatest();
      return;
    }
    jump.textContent = "↓ " + T.newMessages + " · " + unseen.size;
    jump.hidden = false;
  }
  box.addEventListener("messagechange", ({detail}) => {
    if (detail?.deleted) rememberIncoming([]);
  });
  function showLatest(instant = false) {
    const rows = box.querySelectorAll(":scope > .bubble-row"); const row = rows[rows.length - 1];
    if (!row) return;
    // The sticky composer can grow with a quote or delivery notice.
    const inset = parseFloat(getComputedStyle(form).bottom) || 0;
    row.style.scrollMarginBottom = Math.ceil(inset + form.getBoundingClientRect().height + 8) + "px";
    row.scrollIntoView({block: "end", behavior: instant || reduced?.matches ? "instant" : "smooth"});
    row.style.removeProperty("scroll-margin-bottom");
    clearJump();
  }
  jump.addEventListener("click", () => {
    const first = messageRow(unseen.values().next().value);
    if (!first) return showLatest();
    const start = first.getBoundingClientRect().top;
    const top = Math.max(0, header?.getBoundingClientRect().bottom || 0) + 14;
    const end = Math.min(form.getBoundingClientRect().top, innerHeight) - 12;
    first.tabIndex = -1;
    first.focus({preventScroll:true});
    first.classList.add("first-incoming");
    setTimeout(() => first.classList.remove("first-incoming"), 2300);
    if (box.getBoundingClientRect().bottom - start <= end - top) return showLatest();
    // The batch spans several screens. A second tap takes the reader to the end.
    unseen.clear();
    offerLatest();
    window.scrollBy({top:start - top, behavior: reduced?.matches ? "instant" : "smooth"});
  });
  function syncJump() {
    if (!live && !group) return;
    // Keep the target until the last row clears the composer. Browsers can
    // scroll a focused sticky button into view before delivering the click.
    if (nearLatest(8)) clearJump();
    else if (!unseen.size && jump.hidden && box.getBoundingClientRect().bottom > innerHeight + 180) offerLatest();
  }
  window.addEventListener("scroll", syncJump, {passive: true});
  // Restoring a conversation may cause no scroll event.
  window.addEventListener("pageshow", () => requestAnimationFrame(syncJump));
  setupChatSendButton(send);
  const sendLabel = send.getAttribute("aria-label");
  function deliveryLabel() {
    const retry = matchesUnconfirmed() && (!receipt || receipt.target === (reply?.value || ""));
    send.classList.toggle("chat-retry", retry);
    if (!send.disabled) send.setAttribute("aria-label", retry ? T.itemRetry : sendLabel);
  }
  deliveryLabel();
  input.addEventListener("input", deliveryLabel);
  const fitComposer = setupChatEditor(input, send, nearLatest, showLatest);
  const refreshGroup = group && setupGroupHistory();
  const preview = document.createElement("div");
  preview.className = "chat-reply";
  const quote = document.createElement("span");
  quote.setAttribute("role", "status");
  const cancel = document.createElement("button");
  cancel.type = "button";
  cancel.textContent = "×";
  cancel.setAttribute("aria-label", T.cancel + " · " + T.chatReply);
  preview.append(quote, cancel);
  form.prepend(preview);
  // Rebuild UTC day breaks in the reader's timezone. Use the same clock
  // for history and live messages, keeping the server's read receipts.
  const locale = document.documentElement.lang || undefined;
  const clock = new Intl.DateTimeFormat(locale, {hour: "2-digit", minute: "2-digit"});
  const calendar = new Intl.DateTimeFormat(locale, {day: "numeric", month: "long", year: "numeric"});
  let lastDay = "", lastMine;
  function localizeRow(row, time) {
    const date = new Date(time.dateTime);
    if (!Number.isFinite(date.getTime())) return;
    time.textContent = clock.format(date);
    const day = date.toDateString();
    const mine = row.classList.contains("mine");
    const unread = row.previousElementSibling?.id === "unread-divider";
    row.classList.toggle("grouped", !unread && day === lastDay && mine === lastMine);
    lastMine = mine;
    if (day === lastDay) return;
    lastDay = day;
    const divider = document.createElement("p");
    divider.className = "chat-day";
    const label = document.createElement("span");
    label.textContent = day === new Date().toDateString()
      ? (locale === "uk" ? "Сьогодні" : "Today") : calendar.format(date);
    divider.append(label);
    (unread ? row.previousElementSibling : row).before(divider);
  }
  for (const divider of box.querySelectorAll(".chat-day")) divider.remove();
  for (const time of box.querySelectorAll(".bubble-time time[datetime]")) {
    localizeRow(time.closest(".bubble-row"), time);
  }
  function groupClock(target, source) {
    const stamp = source.dataset.sentAt;
    const date = new Date(stamp);
    if (!Number.isFinite(date.getTime())) return;
    target.dataset.sentAt = stamp;
    target.textContent = clock.format(date);
    target.title = calendar.format(date);
  }
  if (group) box.querySelectorAll(".bubble-time[data-sent-at]").forEach(t => groupClock(t, t));
  const sentQuotes = new Map();
  function excerpt(row) {
    const content = row?.querySelector(".bubble > p");
    const note = content?.querySelector("video.chat-circle-video");
    if (note) return note.getAttribute("aria-label");
    if (content?.querySelector("audio[data-music]")) return content.querySelector("audio").dataset.music;
    return content?.querySelector("audio") ? T.voiceNote : chatExcerpt(content).slice(0, 120);
  }
  function messageRow(id, batch) {
    if (!Number.isSafeInteger(id) || id <= 0) return null;
    const key = "msg-" + id;
    const row = batch?.getElementById(key) || document.getElementById(key);
    return row?.matches(".bubble-row") && (box.contains(row) || batch?.contains(row)) ? row : null;
  }
  function quotedAuthor(row) {
    if (!row) return "";
    return group ? row.querySelector(".bubble > span.muted")?.textContent :
      (row.classList.contains("mine") ? box.dataset.selfName : box.dataset.peerName);
  }
  function quoteCard(target, author, label) {
    const card = document.createElement("div");
    card.className = "quote-preview";
    if (author) {
      const name = document.createElement("strong");
      name.className = "quote-author";
      name.dir = "auto";
      name.textContent = author;
      card.append(name);
    }
    const block = document.createElement("blockquote");
    block.className = "bubble-quote";
    block.dataset.replyTo = String(target);
    block.textContent = label;
    card.append(block);
    return card;
  }
  function linkQuote(container, original, label) {
    const author = container.previousElementSibling?.matches(".quote-author") ?
      container.previousElementSibling.textContent : "";
    const description = [T.chatOriginal,author,label].filter(Boolean).join(" · ");
    if (!original) {
      const id = Number(container.dataset.replyTo);
      if (!group && Number.isSafeInteger(id) && id > 0) {
        const link = document.createElement("a");
        link.href = path + "?around=" + id + "#msg-" + id;
        link.textContent = label;
        link.setAttribute("aria-label", description);
        container.replaceChildren(link);
      } else container.textContent = label;
      return;
    }
    const link = document.createElement("a");
    link.href = "#" + original.id;
    link.textContent = label;
    link.setAttribute("aria-label", description);
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      original = messageRow(Number(link.hash.slice(5)));
      if (!original) return;
      original.tabIndex = -1;
      original.focus({preventScroll: true});
      original.scrollIntoView({block: "center", behavior: reduced?.matches ? "instant" : "smooth"});
    });
    container.replaceChildren(link);
  }
  // Server-rendered history can opt in without matching ambiguous text.
  for (const block of box.querySelectorAll(".bubble-quote[data-reply-to]")) {
    const original = messageRow(Number(block.dataset.replyTo));
    linkQuote(block, original, block.textContent);
  }
  function selectReply(id, focus = true, part = "", prefix = "") {
    if (box.dataset.reader === "1" && id) return;
    if (!focus && id && String(id) === reply.value) prefix = voicePrefix;
    const previous = input.value.startsWith(voicePrefix) ? voicePrefix : "";
    if (prefix && input.maxLength >= 0 && input.value.length - previous.length + prefix.length > input.maxLength) {
      showToast(document.documentElement.lang === "uk" ?
        "Скоротіть повідомлення, щоб додати час" : "Shorten the message to add a timestamp");
      return;
    }
    replyRevision++;
    fragment = part;
    reply.value = id;
    voicePrefix = prefix;
    if (prefix !== previous) {
      input.setRangeText(prefix, 0, previous.length, "preserve");
      if (input.selectionStart < prefix.length) input.setSelectionRange(prefix.length, prefix.length);
      input.dispatchEvent(new Event("input", {bubbles:true}));
    }
    deliveryLabel();
    // Viewing a search or older page alone must not discard the live draft.
    if (focus || !filtered || id) saveReply();
    preview.hidden = !id;
    const original = messageRow(Number(id));
    linkQuote(quote, original, id ? (quotedAuthor(original) || T.chatReply) + " · " +
      (fragment || excerpt(original) || "#" + id) : "");
    const url = new URL(location.href);
    if (id) url.searchParams.set("reply", id);
    else url.searchParams.delete("reply");
    if (url.hash === "#reply-box") url.hash = "";
    if (url.href !== location.href) {
      try { history.replaceState(history.state, "", url); } catch {}
    }
    if (focus) input.focus({preventScroll: true});
  }
  // Returning from a call opens the plain conversation URL. Restore only
  // the ID of a message still present in this account's loaded history.
  let selected = reply.value;
  if (account && !filtered && input.value.trim()) {
    try {
      const saved = sessionStorage.getItem(replyKey);
      if (saved && (!params.has("reply") || params.get("reply") === saved) && messageRow(Number(saved))) {
        selected = String(Number(saved));
        const part = sessionStorage.getItem(replyKey + ":part");
        if (part && chatExcerpt(messageRow(Number(saved)).querySelector(".bubble > p")).includes(part)) fragment = part;
        const cue = sessionStorage.getItem(replyKey + ":cue");
        if (!group && /^\[\d+:[0-5]\d\] $/.test(cue) && input.value.startsWith(cue) &&
            messageRow(Number(saved)).querySelector("audio:not([data-music])")) voicePrefix = cue;
      }
    } catch {}
  }
  selectReply(selected, false, fragment, voicePrefix);
  box.addEventListener("chatquote", ({detail}) => selectReply(detail.id, true, detail.part));
  if (!group) box.addEventListener("voicereply", ({detail}) => {
    const {id, seconds} = detail;
    if (input.disabled || input.readOnly || !Number.isSafeInteger(seconds) || seconds <= 0 ||
        !messageRow(id)?.querySelector(".voice-note .note-play:enabled")) return;
    const stamp = Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
    selectReply(String(id), true, "", "[" + stamp + "] ");
  });
  cancel.addEventListener("click", () => selectReply(""));
  function answerRow(row) {
    const follow = nearLatest();
    row.querySelector(".chat-options")?.removeAttribute("open");
    selectReply(row.id.slice(4));
    if (follow) showLatest();
  }
  box.addEventListener("click", e => {
    const link = e.target.closest('a[href^="?reply="]');
    if (!link || e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    answerRow(link.closest(".bubble-row"));
  });

  // Keep vertical scrolling, pinch zoom and the browser's back edge available.
  let drag;
  function resetDrag() {
    if (!drag) return;
    drag.bubble.classList.remove("reply-drag","reply-ready");
    drag.bubble.style.translate = "";
    drag.cue?.remove();
    drag = null;
  }
  box.addEventListener("pointerdown", e => {
    resetDrag();
    if (e.pointerType !== "touch" || !e.isPrimary || e.clientX < 40 ||
        e.target.closest("a,button,input,select,audio,video,details,form")) return;
    const bubble = e.target.closest(".bubble");
    if (bubble) drag = {bubble, id:e.pointerId, x:e.clientX, y:e.clientY};
  });
  box.addEventListener("pointermove", e => {
    if (drag?.id !== e.pointerId) return;
    const dx = e.clientX - drag.x;
    if (dx < -8 || Math.abs(e.clientY - drag.y) > Math.max(10, dx * .6)) return resetDrag();
    if (dx < 6) {
      drag.bubble.style.translate = "";
      drag.bubble.classList.remove("reply-ready");
      return;
    }
    if (window.orysaFluidStill?.() || reduced?.matches) {
      drag.bubble.style.translate = "";
      drag.bubble.classList.remove("reply-drag", "reply-ready");
      drag.cue?.remove();
      drag.cue = null;
      return;
    }
    if (!drag.cue) {
      const cue = document.createElement("span");
      cue.setAttribute("aria-hidden","true");
      cue.className = "reply-cue";
      cue.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5-6 6 6 6M3 11h10c5 0 8 3 8 8"/></svg>';
      drag.bubble.append(cue);
      drag.cue = cue;
    }
    drag.bubble.classList.toggle("reply-ready",dx>=68);
    drag.bubble.classList.add("reply-drag");
    drag.bubble.style.translate = Math.min(dx * .75, 54) + "px 0";
  });
  box.addEventListener("pointercancel", resetDrag);
  box.addEventListener("pointerup", e => {
    if (drag?.id !== e.pointerId) return;
    const row = drag.bubble.closest(".bubble-row");
    const activate = e.clientX - drag.x >= 68 && Math.abs(e.clientY - drag.y) < 45;
    resetDrag();
    if (activate) {
      row.dataset.swiped = "1";
      setTimeout(() => delete row.dataset.swiped, 350);
      answerRow(row);
    }
  });
  function addQuote(row, id, replyId, batch, part, remoteExcerpt, author, originalMine) {
    const target = sentQuotes.get(id) ?? replyId;
    sentQuotes.delete(id);
    if (!Number.isSafeInteger(target) || target >= id || row.querySelector(".bubble-quote")) return;
    const original = messageRow(target, batch);
    const label = part || excerpt(original) || remoteExcerpt;
    if (!label) return;
    const card = quoteCard(target,author || quotedAuthor(original),label);
    const mine = originalMine ?? original?.classList.contains("mine");
    if (!group && typeof mine === "boolean") card.dataset.quoteSide = mine ? "self" : "peer";
    linkQuote(card.lastElementChild, original, label);
    row.querySelector(".bubble").prepend(card);
  }
  // On a normal open the last row is the starting point. Game cards, media
  // and fonts can change its position after this script has run. Never pull
  // someone back to the bottom once they start reading or follow a link.
  if (!filtered && !location.hash && !params.has("reply") && !params.has("around") &&
      !params.has("unread") && !history.state?.chatGallery && !box.dataset.deferredRead) {
    const stop = new AbortController();
    const options = {capture:true, passive:true, signal:stop.signal};
    const settle = () => {
      if (!box.isConnected || location.hash || document.querySelector("dialog[open]")) return;
      showLatest(true);
    };
    const layout = window.ResizeObserver && new ResizeObserver(settle);
    const release = () => { layout?.disconnect(); stop.abort(); };
    for (const type of ["pointerdown","touchstart","wheel","keydown","hashchange","pagehide"])
      window.addEventListener(type, release, options);
    window.addEventListener("pageshow", () => {
      requestAnimationFrame(() => { if (!stop.signal.aborted) settle(); });
    }, options);
    layout?.observe(box);
    layout?.observe(form);
    setTimeout(release, 4500);
    settle();
  }

  box.addEventListener("messagechange", event => {
    const {id, deleted} = event.detail;
    const original = messageRow(id);
    for (const block of box.querySelectorAll('.bubble-quote[data-reply-to="' + id + '"]')) {
      if (deleted) (block.closest(".quote-preview") || block).remove();
      else if (original) linkQuote(block, original, excerpt(original));
      else if (event.detail.edited) linkQuote(block, null, (event.detail.body || T.chatOriginal).slice(0,120));
    }
    if (Number(reply.value) === id) selectReply(deleted ? "" : String(id), false);
  });
  box.addEventListener("chatrefresh", () => {
    if (live) tick();
    else if (group && !filtered) refreshGroup();
    else location.reload();
  });
  // A removed or unavailable photo leaves the original author's initial in place.
  box.addEventListener("error", event => {
    if (event.target.matches?.(".forwarded-avatar > img")) event.target.remove();
  }, true);
  for (const picture of box.querySelectorAll(".forwarded-avatar > img")) {
    if (picture.complete && !picture.naturalWidth) picture.remove();
  }
  if (group) return;
  let last = Number(box.dataset.lastId) || 0;
  // On a fresh Back navigation the DOM already contains the unread rows.
  // Resume at their first ID after the user actually closes the gallery.
  if (box.dataset.deferredRead) last = Number(box.dataset.deferredRead) - 1;
  let pendingId = 0, delay = 4000, timer, polling = null, again = false;
  let fastRetryUsed = false;
  // Speed up short exchanges without running a permanent fast poll.
  let activeUntil = 0;
  function activeChat() { activeUntil = performance.now() + 12000; }
  input.addEventListener("input", () => {
    if (!live || !reachable || document.hidden) return;
    if (performance.now() >= activeUntil && !polling && delay > 750 && delay <= 4000) schedule(750);
    activeChat();
  });
  function schedule(ms) {
    clearTimeout(timer);
    if (box.isConnected && !group && !document.hidden && reachable) timer = setTimeout(tick, ms);
  }
  function refreshSent(id) {
    activeChat();
    pendingId = id;
    if (last >= pendingId) { pendingId = 0; showLatest(); }
    else tick();
  }
  box.addEventListener("chatattachment", event => {
    if (live) refreshSent(event.detail);
    else location.assign(path);
  });
  box.addEventListener("chatrecovered", () => {
    // A late acknowledgement must not jump away from older history, a
    // search or a different message the user has already started writing.
    if (live) tick();
  });
  function reconcileDraft(revision, quotedRevision) {
    if (group || !receipt?.id) return;
    const attempt = receipt;
    stopChecking = watchChatReceipt(path, "dm", attempt.id, status, result => {
      if (receipt !== attempt) return;
      confirming?.abort();
      const same = revision === draftRevision && matchesUnconfirmed() &&
        quotedRevision === replyRevision && attempt.target === (reply?.value || "") &&
        (attempt.part || "") === fragment;
      markUncertain("");
      if (same && result.state !== "failed") {
        input.value = "";
        if (attempt.target) selectReply("", false);
        fitComposer();
        saveDraft();
      }
      if ([T.chatUnconfirmed, T.chatPreviousUnconfirmed, recovering, offline].includes(status.textContent)) {
        status.textContent = "";
      }
      deliveryLabel();
      showChatReceipt(box, result.state);
    });
  }
  if (uncertain) reconcileDraft(draftRevision, replyRevision);
  function makeRow(m, batch) {
    const row = document.createElement("div");
    row.className = "bubble-row bubble-new" + (m.mine ? " mine" : "");
    row.id = "msg-" + m.id;
    const bubble = document.createElement("div");
    bubble.className = "bubble" + (m.mine ? " bubble-mine" : "");
    const p = document.createElement("p");
    if (m.attach && m.attach.kind === "image") {
      // Той самий вигляд, що й серверний рендер: фото обгорнуте
      // посиланням на /attach/<id> (фолбек без JS і гачок переглядача).
      const link = document.createElement("a");
      link.className = "chat-photo-link";
      link.href = "/attach/" + m.id;
      const img = document.createElement("img");
      img.className = "chat-photo";
      img.src = "/attach/" + m.id;
      img.alt = m.attach.label || "";
      img.loading = "lazy";
      link.append(img);
      p.append(link);
    } else if (m.attach?.kind === "circle") {
      const note = document.createElement("video");
      const wrap = document.createElement("span");
      wrap.className = "chat-circle";
      note.className = "chat-circle-video";
      note.controls = note.playsInline = true;
      note.preload = "none";
      note.setAttribute("aria-label", m.attach.label);
      note.src = "/attach/" + m.id;
      wrap.append(note);
      p.append(wrap);
    } else if (m.attach) {
      const link = document.createElement("a");
      link.className = "chat-file";
      link.href = "/attach/" + m.id;
      link.textContent = "📄 " + (m.attach.label || "Файл");
      p.append(link);
    } else if (m.voice) {
      const audio = document.createElement("audio");
      audio.controls = true;
      audio.preload = "none";
      audio.dataset.seconds = String(m.seconds || 0);
      audio.src = "/voice/" + m.id;
      if (m.music) audio.dataset.music = m.music;
      else if (typeof m.wave === "string" && /^[0-9a-f]{48}$/.test(m.wave)) audio.dataset.wave = m.wave;
      audio.setAttribute("aria-label", m.music || T.voiceNote);
      p.append(audio);
    } else if (m.world && account) {
      const world = document.createElement("a");
      world.className = "world-invite";
      world.href = (m.mine ? account : "/profile/" + encodeURIComponent(box.dataset.pollUser)) + "#world-room";
      world.textContent = m.body;
      p.append(world);
    } else {
      p.textContent = m.body || "";
    }
    const time = document.createElement("time");
    time.className = "bubble-time";
    const date = new Date(m.created_at);
    if (Number.isFinite(date.getTime())) time.dateTime = date.toISOString();
    const answer = document.createElement("a");
    answer.className = "chat-answer";
    answer.href = "?reply=" + m.id + "#reply-box";
    answer.setAttribute("aria-label", T.chatReply);
    answer.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 4-6 6 6 6M3 10h10q8 0 8 10"/></svg>';
    if (m.forwarded) bubble.append(forwardCaption(m));
    bubble.append(p, time, answer);
    row.append(bubble);
    addQuote(row, m.id, m.reply_to_id, batch, m.quote_text, m.original, m.original_author, m.original_mine);
    return row;
  }
  function forwardCaption(m) {
    const label = document.createElement("span");
    label.className = "forwarded-from";
    label.dir = "auto";
    if (m.forwarded_initial) {
      const avatar = document.createElement("span");
      avatar.className = "forwarded-avatar";
      avatar.setAttribute("aria-hidden", "true");
      avatar.textContent = m.forwarded_initial;
      // Rebuild only server-issued chat portraits, including sanitized group rows.
      const previous = /^\/static\/(?:runway-(8|9|10|13|14)|portrait-(\d{2}))\.webp$/.exec(m.forwarded_picture);
      const model = previous && studioModelId(Number(previous[1] || previous[2]));
      const src = studioRoster.includes(model) ? "/static/portrait-" + model + ".webp" : m.forwarded_picture;
      if (/^\/profile-photo\/[a-f0-9]{32}\.jpg$/.test(src) ||
          /^\/media\/[a-f0-9]{32}\.(?:png|jpg|gif|webp)$/.test(src) ||
          studioRoster.includes(model)) {
        const picture = document.createElement("img");
        picture.alt = "";
        picture.loading = "lazy";
        picture.src = src;
        avatar.append(picture);
      }
      label.append(avatar);
    }
    const name = document.createElement("span");
    name.className = "forwarded-caption";
    name.textContent = m.forwarded;
    label.append(name);
    return label;
  }
  function receive(data) {
    const follow = nearLatest();
    const batch = document.createDocumentFragment();
    const incoming = [];
    for (const m of data.messages || []) {
      if (!Number.isSafeInteger(m.id) || m.id <= last) continue;
      last = m.id;
      if (document.getElementById("msg-" + m.id)) continue;
      const row = makeRow(m, batch);
      batch.append(row);
      localizeRow(row, row.querySelector(".bubble-time"));
      if (!m.mine) incoming.push(m.id);
    }
    const changed = batch.childElementCount > 0;
    if (changed) {
      box.querySelector(":scope > p.muted:only-child")?.remove();
      box.append(batch);
    }
    box.dispatchEvent(new CustomEvent("chatupdate", {detail:data}));
    if (!changed) return;
    box.dataset.lastId = String(last);
    const sent = pendingId && last >= pendingId;
    if (sent) pendingId = 0;
    if (!data.ringing && Array.isArray(data.sound_ids) && incoming.some(id => data.sound_ids.includes(id))) window.orysaSound?.message();
    if (follow || sent) showLatest();
    else rememberIncoming(incoming);
  }
  async function tick() {
    if (!box.isConnected || document.hidden || group || !reachable) return;
    if (polling) { again = true; return; }
    const request = polling = new AbortController();
    const deadline = setTimeout(() => request.abort(), 8000);
    clearTimeout(timer);
    try {
      const pollStart = performance.now();
      const readOnly = !live || !!history.state?.chatGallery || !!document.querySelector("dialog.chat-gallery[open]");
      const cursor = readOnly ? "changes_only=1" : "after=" + last;
      const response = await fetch(path + "/poll?" + cursor + "&revision=" + (box.dataset.revision || 0), {
        signal: request.signal, cache:"no-store", credentials: "same-origin", headers: {"X-Requested-With": "fetch"}
      });
      if (request !== polling) return;
      if (response.status === 423) return lockConversation();
      if (response.status === 401 || response.status === 403) box.dispatchEvent(new Event("chatdenied"));
      if (!response.ok) throw new Error(response.status);
      const data = await response.json();
      if (request !== polling) return;
      if (Number(data.cleared_through) > Number(box.dataset.clearedThrough || 0)) {
        // Another tab cleared this exact thread. Close any open attachment
        // before navigating, including when viewing saved items or a search.
        polling = null;
        reachable = false;
        box.dispatchEvent(new Event("chatdenied"));
        for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
        box.replaceChildren();
        try {
          for (const key of [draftKey, replyKey, uncertainKey]) sessionStorage.removeItem(key);
        } catch {}
        returnToInbox(false);
        return;
      }
      if ((box.dataset.hidden === "1") !== !!data.hidden) box.dataset.hidden = data.hidden ? "1" : "0";
      if (status.textContent === recovering || status.textContent === offline) status.textContent = "";
      if (!document.hidden) {
        data.pollStart = pollStart;
        if (!readOnly) receive(data);
        else if (data.changes?.length) box.dispatchEvent(new CustomEvent("chatupdate", {detail:data}));
        if (Number.isSafeInteger(data.revision)) box.dataset.revision = String(data.revision);
        if (data.ringing) document.dispatchEvent(new CustomEvent("orysa:ring", {detail:data.ringing}));
      }
      fastRetryUsed = false;
      if (data.messages?.length || data.typing || data.listening || data.apple_cue ||
          data.together || document.querySelector(".four-panel[open]")) activeChat();
      delay = data.messages?.length === 50 || data.changes?.length === 100 ? 0 :
        readOnly ? 4000 : performance.now() < activeUntil ? 750 : data.online ? 2000 : 4000;
    } catch {
      if (request !== polling) return;
      if (!navigator.onLine) reachable = false;
      if (!status.textContent) status.textContent = reachable ? recovering : offline;
      delay = Math.min(Math.max(delay, 4000) * 2, 30000);
    } finally {
      clearTimeout(deadline);
      if (request === polling) {
        polling = null;
        schedule(again ? 0 : delay);
        again = false;
      }
    }
  }
  function stopPolling() {
    clearTimeout(timer);
    polling?.abort();
    polling = null;
    again = false;
  }
  function reconnect() {
    stopPolling();
    delay = 4000;
    fastRetryUsed = false;
    reachable = navigator.onLine;
    if (!reachable && status.textContent !== T.chatUnconfirmed &&
        status.textContent !== T.chatPreviousUnconfirmed) status.textContent = offline;
    if (reachable && status.textContent === offline) status.textContent = live ? recovering : "";
    schedule(0);
  }
  window.addEventListener("orysa:reachable", () => {
    if (document.hidden) return;
    if (reachable) {
      // A phone can stay "online" throughout a network handoff. Allow
      // one early history read, keeping backoff if only chat is down.
      if (polling || delay <= 4000 || fastRetryUsed) return;
      fastRetryUsed = true;
    }
    reachable = true;
    if (status.textContent === offline) status.textContent = live ? recovering : "";
    // Only refresh history. Sending still requires an explicit user action.
    schedule(0);
  });
  window.addEventListener("orysa:message", () => {
    if (group || !reachable || document.hidden) return;
    if (delay > 4000) delay = 4000;
    if (polling) again = true;
    else schedule(25);
  });
  box.addEventListener("galleryclosed", () => { if (live) schedule(0); });
  box.addEventListener("chatdenied", () => {
    for (const media of box.querySelectorAll("audio,video")) {
      media.pause();
      media.removeAttribute("src");
      media.load();
    }
    for (const file of box.querySelectorAll(".chat-file")) file.removeAttribute("href");
  });
  document.addEventListener("visibilitychange", reconnect);
  window.addEventListener("pagehide", stopPolling);
  window.addEventListener("pageshow", e => { if (e.persisted) reconnect(); });
  window.addEventListener("online", reconnect);
  window.addEventListener("offline", reconnect);
  if (navigator.onLine) schedule(0);
  else reconnect();

  // Groups expose a server-rendered window of 100 messages, without row IDs.
  // Read it on recovery or user action only. Each GET marks the group as read.
  function setupGroupHistory() {
    group.classList.add("group-composer");
    const url = path.slice(0, -"/messages".length) + topicQuery;
    const refresh = document.createElement("button");
    refresh.type = "button";
    refresh.className = "chat-icon chat-refresh";
    refresh.title = T.chatRefresh;
    refresh.setAttribute("aria-label", T.chatRefresh);
    refresh.innerHTML = '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2 6M20 5v6h-6"/></svg>';
    const head = document.querySelector(".conversation-head");
    head?.insertBefore(refresh, head.querySelector(".chat-more"));
    let pending, retryOnRecovery = false;
    function render(html, sent) {
      const page = new DOMParser().parseFromString(html, "text/html");
      const next = page.querySelector(".conversation");
      // Another tab may have changed accounts. Never mix groups or sessions.
      if (!account || !next || !csrfToken() ||
          page.querySelector('.bottom-nav a[href^="/profile/"]')?.getAttribute("href") !== account ||
          page.querySelector(".message-form")?.getAttribute("action") !== path ||
          page.querySelector('meta[name="csrf-token"]')?.content !== csrfToken()) throw new Error();
      const messages = next.querySelectorAll(":scope > .bubble-row");
      const current = box.querySelectorAll(":scope > .bubble-row");
      if (!next.dataset.revision || next.dataset.group !== box.dataset.group ||
          (!messages.length && !next.querySelector(":scope > p.muted"))) throw new Error();
      if (next.dataset.topic !== box.dataset.topic) throw new Error();
      if (next.dataset.reader !== box.dataset.reader || next.dataset.owner !== box.dataset.owner) {
        location.reload();
        return;
      }
      const menu = document.querySelector(".topic-picker");
      const members = document.querySelector(".group-options > .muted, .conversation-head .muted");
      const roster = page.querySelector(".conversation-head .muted");
      if (members && roster && members.textContent !== roster.textContent) {
        members.replaceChildren(...roster.childNodes);
      }
      const freshMenu = page.querySelector(".topic-picker");
      if (menu && freshMenu && !menu.open) menu.replaceChildren(...freshMenu.childNodes);
      const follow = sent || nearLatest();
      const previousLast = Number(current[current.length-1]?.id.slice(4) || 0);
      const appended = [...messages].filter(row => Number(row.id.slice(4)) > previousLast);
      const selected = new Set([...current].filter(row => row.classList.contains("msg-selected")).map(row => row.id));
      // Preserve the visible reading position even if edits or deletions above it change the height.
      const top = head?.getBoundingClientRect().bottom || 0;
      const anchor = !follow && scrollY > 0 && [...current].find(row =>
        row.getBoundingClientRect().bottom > top && row.getBoundingClientRect().top < innerHeight && next.querySelector("#" + row.id));
      const offset = anchor && anchor.getBoundingClientRect().top;
      // Reconstruct only trusted elements. Never inject fetched message HTML.
      const fresh = document.createDocumentFragment();
      for (const row of messages) {
        if (!/^msg-\d+$/.test(row.id)) throw new Error();
        const mine = row.classList.contains("mine");
        const item = document.createElement("div");
        item.id = row.id;
        item.className = mine ? "bubble-row mine" : "bubble-row";
        if (selected.has(row.id)) item.classList.add("msg-selected");
        item.dataset.pinned = row.dataset.pinned;
        item.dataset.saved = row.dataset.saved;
        const bubble = document.createElement("div");
        bubble.className = mine ? "bubble bubble-mine" : "bubble";
        item.append(bubble);
        for (const selector of ["span.muted","span.forwarded-from","div.quote-preview","p","span.msg-edited",
                                 "span.bubble-time","span.bubble-reactions"]) {
          const source = row.querySelector(".bubble > " + selector);
          if (!source) continue;
          const [tag, cls] = selector.split(".");
          if (cls === "forwarded-from") {
            const avatar = source.querySelector(".forwarded-avatar");
            bubble.append(forwardCaption({
              forwarded: source.querySelector(".forwarded-caption")?.textContent ?? source.textContent,
              forwarded_initial: avatar?.textContent,
              forwarded_picture: avatar?.querySelector("img")?.getAttribute("src")
            }));
            continue;
          }
          const field = document.createElement(tag);
          if (cls) field.className = cls;
          if (cls === "quote-preview") {
            const block = source.querySelector("blockquote");
            if (block) bubble.append(quoteCard(block.dataset.replyTo,source.querySelector(".quote-author")?.textContent,block.textContent));
            continue;
          }
          field.textContent = source.textContent;
          if (cls === "bubble-time") groupClock(field, source);
          bubble.append(field);
        }
        fresh.append(item);
      }
      if (!messages.length) {
        const empty = document.createElement("p");
        empty.className = "muted";
        empty.textContent = next.querySelector(":scope > p.muted").textContent;
        fresh.append(empty);
      }
      box.dataset.revision = next.dataset.revision;
      box.dataset.owner = next.dataset.owner;
      box.replaceChildren(fresh);
      for (const block of box.querySelectorAll(".bubble-quote")) {
        linkQuote(block, messageRow(Number(block.dataset.replyTo)), block.textContent);
      }
      if (reply.value) {
        const original = messageRow(Number(reply.value));
        const part = chatExcerpt(original?.querySelector(".bubble > p")).includes(fragment) ? fragment : "";
        selectReply(original ? reply.value : "", false, part);
      }
      box.dispatchEvent(new CustomEvent("chatupdate", {detail:{group:true}}));
      if (anchor) {
        const delta = messageRow(Number(anchor.id.slice(4)))?.getBoundingClientRect().top - offset;
        if (delta) window.scrollBy({top:delta,behavior:"instant"});
      }
      if (follow) {
        if (appended.length || sent) showLatest();
        else clearJump();
      } else {
        rememberIncoming(appended.filter(row => !row.classList.contains("mine")).map(row => Number(row.id.slice(4))));
      }
    }
    function pause() {
      pending?.abort();
      pending = null;
      refresh.removeAttribute("aria-busy");
    }
    async function read(sent = false, allowRetry = true, background = false) {
      if (!box.isConnected || !reachable || document.hidden || filtered) return;
      pause();
      retryOnRecovery = false;
      const request = pending = new AbortController();
      const timeout = setTimeout(() => request.abort(), 8000);
      refresh.setAttribute("aria-busy", "true");
      try {
        const response = await fetch(background ? url + (topic ? "&revision=" : "?revision=") + box.dataset.revision : url, {
          cache:"no-store", redirect:"error", credentials:"same-origin", signal:request.signal, headers:{"X-Requested-With":"fetch"}
        });
        if (request !== pending) return;
        if (response.status === 423) return lockConversation();
        if (response.status === 204) return;
        if (!response.ok) {
          allowRetry = allowRetry && response.status >= 500;
          throw new Error();
        }
        const html = await response.text();
        if (request !== pending || document.hidden) return;
        allowRetry = false;
        if (background && (document.querySelector("dialog[open]") || window.getSelection()?.toString())) return;
        render(html, sent);
        if (status.textContent === T.chatRefreshFailed) status.textContent = "";
      } catch {
        if (request !== pending) return;
        retryOnRecovery = allowRetry;
        if (!status.textContent) status.textContent = T.chatRefreshFailed;
      } finally {
        clearTimeout(timeout);
        if (request === pending) {
          pending = null;
          refresh.removeAttribute("aria-busy");
        }
      }
    }
    function sync(event) {
      const wasOffline = !reachable;
      reachable = event.type === "orysa:reachable" || navigator.onLine;
      refresh.disabled = !reachable;
      if (!reachable && (!status.textContent || status.textContent === T.chatRefreshFailed)) status.textContent = offline;
      if (reachable && status.textContent === offline) status.textContent = "";
      if (!reachable || document.hidden) pause();
      else if (!pending && (wasOffline || event.persisted || event.type === "visibilitychange")) read();
      // The first group GET can fail while a phone switches networks.
      else if (!pending && retryOnRecovery && event.type === "orysa:reachable") read(false, false);
    }
    refresh.hidden = filtered;
    refresh.addEventListener("click", () => { if (!pending) read(); });
    if (!filtered) setInterval(() => {
      if (!pending && !document.querySelector("dialog[open]") && !send.disabled &&
          !window.getSelection()?.toString()) read(false, true, true);
    }, 4000);
    // A sticky composer is already in view even at the top of a long thread.
    // Scroll to the actual last row, respecting history and explicit anchors.
    if (!location.hash && performance.getEntriesByType("navigation")[0]?.type !== "back_forward") {
      window.addEventListener("pageshow", event => {
        if (!event.persisted) showLatest(true);
      }, {once:true});
    }
    for (const type of ["online", "offline", "pageshow", "orysa:reachable"]) {
      window.addEventListener(type, sync);
    }
    document.addEventListener("visibilitychange", sync);
    window.addEventListener("pagehide", pause);
    sync({type:"initial"});
    return read;
  }

  async function submitMessage(event) {
    if (event.defaultPrevented) return;
    event.preventDefault();
    const body = input.value;
    if (send.disabled || confirming || !body.trim()) return;
    if (!reachable) {
      if (status.textContent !== T.chatUnconfirmed) status.textContent = offline;
      return;
    }
    const target = reply?.value || "";
    const options = event.type === "sendoptions" ? event.detail : null;
    const retrying = matchesUnconfirmed() && (!receipt ||
      (receipt.target === target && (receipt.part || "") === fragment));
    if (retrying) {
      const quoted = reply?.value;
      const originalReceipt = receipt;
      confirming = new AbortController();
      try {
        const retryLabel = receipt?.send_at ? (document.documentElement.lang === "uk"
          ? "Повторити початковий запит за розкладом?" : "Retry the original scheduled send?") : T.chatResend;
        if (!await confirmSheet(retryLabel, T.itemRetry, confirming.signal)) return;
      } finally { confirming = null; }
      if (!form.isConnected || receipt !== originalReceipt || input.value !== body ||
          reply?.value !== quoted || !reachable) return;
    }
    stopChecking?.();
    const revision = draftRevision, sentReplyRevision = replyRevision;
    saveDraft();
    if (!retrying || !receipt) receipt = {
      id: newMessageId(), target, part:fragment, silent: options?.silent === true, send_at: options?.send_at
    };
    markUncertain(body);
    delete status.dataset.refused;
    const outgoing = new AbortController();
    const timeout = setTimeout(() => outgoing.abort(), 15000);
    send.disabled = true;
    send.classList.remove("chat-retry");
    send.setAttribute("aria-busy", "true");
    const sending = document.documentElement.lang === "uk" ? "Надсилається…" : "Sending…";
    send.setAttribute("aria-label", sending);
    status.textContent = "";
    try {
      const original = target && messageRow(Number(target));
      const result = await postJson(path, {
        body, topic: group ? topic : undefined, reply_to: target, quote_text: receipt.part || "", client_message_id: receipt.id, after: live ? last : undefined,
        silent: receipt.silent, send_at: receipt.send_at
      }, outgoing.signal);
      if (!form.isConnected) return;
      if (!result.ok || !result.id) throw new Error(T.requestError);
      if (!result.replayed && !receipt.silent) {
        if (result.scheduled) window.orysaSound?.confirm();
        else window.orysaSound?.sent();
      }
      markUncertain("");
      if (revision === draftRevision && input.value === body) {
        input.value = "";
        fitComposer();
        saveDraft();
      }
      if (group) {
        if (target && replyRevision === sentReplyRevision) selectReply("", false);
        if (filtered) return location.assign(path.slice(0, -"/messages".length) + topicQuery);
        refreshGroup(true);
        return;
      }
      if (result.scheduled) {
        if (target && replyRevision === sentReplyRevision) selectReply("", false);
        showToast(document.documentElement.lang === "uk" ? "Повідомлення заплановано" : "Message scheduled");
        return;
      }
      if (target) {
        if (original) {
          sentQuotes.set(result.id, Number(target));
          const existing = document.getElementById("msg-" + result.id);
          if (existing) addQuote(existing, result.id);
        }
        // A new draft may quote even the same message while we wait.
        if (replyRevision === sentReplyRevision) selectReply("", false);
      }
      if (!live) {
        location.assign(path);
        return;
      }
      if (result.message?.id === result.id && result.message.mine && result.id > last) {
        // An acknowledgement isn't a presence or typing update.
        const batch = document.createDocumentFragment();
        const row = makeRow(result.message, batch);
        batch.append(row);
        localizeRow(row, row.querySelector(".bubble-time"));
        box.querySelector(":scope > p.muted:only-child")?.remove();
        box.append(batch);
        last = result.id;
        box.dataset.lastId = String(last);
        box.dispatchEvent(new Event("chatack"));
      }
      refreshSent(result.id);
    } catch (error) {
      if (!form.isConnected) return;
      const follow = live && nearLatest();
      // Refusing a retry says nothing about delivery of the original attempt.
      if (error?.rejected && !retrying) {
        markUncertain("");
        status.dataset.refused = "true";
        status.textContent = error.message;
        if (follow) showLatest(true);
        return;
      }
      // The composer may already contain a different, unsent draft.
      status.textContent = matchesUnconfirmed() ? T.chatUnconfirmed : T.chatPreviousUnconfirmed;
      reconcileDraft(revision, sentReplyRevision);
      if (follow) showLatest(true);
      // Refresh the history without replaying the write or inferring
      // delivery from a matching text (identical messages are valid).
      if (group) refreshGroup();
      else reconnect();
    } finally {
      clearTimeout(timeout);
      send.disabled = false;
      send.removeAttribute("aria-busy");
      deliveryLabel();
    }
  }
})();

/* Кнопка «вгору»: з'являється після глибокого скролу, spring-поява,
   поважає reduced-motion; у Watch не потрібна (snap-стрічка). */
(function () {
  if (!document.body || document.body.classList.contains("watch-page") ||
      document.body.classList.contains("entry-page")) return;
  var btn = document.createElement("button");
  btn.type = "button";
  btn.className = "to-top";
  btn.setAttribute("aria-label", "Вгору");
  btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' +
    '<path d="M12 19V5m-6 6 6-6 6 6"/></svg>';
  document.body.appendChild(btn);
  var reduced = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  btn.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  });
  var ticking = false;
  var topbar = document.querySelector(".topbar");
  window.addEventListener("scroll", function () {
    if (ticking) return; ticking = true;
    requestAnimationFrame(function () {
      ticking = false;
      btn.classList.toggle("show", window.scrollY > 1400);
      // iOS feel: хедер ущільнюється на скролі (тінь + глибший блюр).
      if (topbar) topbar.classList.toggle("scrolled", window.scrollY > 8);
    });
  }, { passive: true });
})();

/* 🍏 iOS feel P1 (people-iosfeel): свайп-назад від краю екрана й
   long-press контекстне меню допису. Обидва жести — точкові й
   обережні: MPA-навігація не перехоплюється, історія — рідна. */
(function () {
  if (!document.addEventListener) return;
  var rtl = !!(document.documentElement &&
               document.documentElement.dir === "rtl");
  var EDGE = 24, BACK_DX = 72, MAX_DY = 48;
  var start = null;
  var blocked = function (target) {
    return !target || (target.closest && target.closest(
      "input, textarea, select, canvas, video, audio, [contenteditable]," +
      " .item-rail, .rail, .story-rail, .look-palette, .collection-filter, .wardrobe-picker, .hero-people-rail, .stories-list, .live-rings," +
      " .feed-tabs, .world-tabs, .watch-feed, dialog, [data-no-edge-back]"));
  };
  document.addEventListener("touchstart", function (e) {
    start = null;
    // Safari already owns screen-edge navigation outside standalone mode.
    if (orysaNativeShell || navigator.standalone === false || e.touches.length !== 1 || window.history.length < 2 ||
        window.navigation?.canGoBack === false) return;
    var t = e.touches[0];
    var atEdge = rtl ? t.clientX >= window.innerWidth - EDGE
                     : t.clientX <= EDGE;
    start = atEdge && !blocked(e.target)
      ? { x: t.clientX, y: t.clientY, id: t.identifier, at: Date.now() } : null;
  }, { passive: true });
  document.addEventListener("touchend", function (e) {
    if (!start) return;
    var t = e.changedTouches[0], s = start; start = null;
    if (!t || t.identifier !== s.id || Date.now() - s.at > 700) return;
    var dx = t.clientX - s.x, dy = Math.abs(t.clientY - s.y);
    var back = rtl ? dx < -BACK_DX : dx > BACK_DX;
    if (back && dy < MAX_DY) window.history.back();
  }, { passive: true });
  document.addEventListener("touchmove", function (e) {
    if (!start) return;
    const t = e.touches[0];
    if (e.touches.length !== 1 || t.identifier !== start.id) { start = null; return; }
    const dx = (t.clientX - start.x) * (rtl ? -1 : 1);
    const dy = Math.abs(t.clientY - start.y);
    if (dx < -8 || dy > MAX_DY || (dy > 10 && dy > dx)) start = null;
  }, { passive: true });
  document.addEventListener("touchcancel", function () { start = null; }, { passive: true });

  /* Long-press (550 мс, без руху) на картці допису відкриває її ж
     наявне меню дій (поділитися/закладка/скарга у details.share-menu) —
     жодних нових дій і ендпоінтів, меню не дублюється в DOM. */
  var timer = null, post = null, sx = 0, sy = 0, firedAt = 0;
  var cancel = function () {
    if (timer) clearTimeout(timer);
    timer = null; post = null;
  };
  document.addEventListener("pointerdown", function (e) {
    cancel();
    if (e.pointerType === "mouse" || e.button || !e.isPrimary) return;
    var card = e.target.closest && e.target.closest("article.post");
    if (!card || e.target.closest(
        "a, button, input, textarea, select, summary, form, video," +
        " canvas, details")) return;
    post = card; sx = e.clientX; sy = e.clientY;
    timer = setTimeout(function () {
      timer = null;
      var menu = post && post.querySelector("details.share-menu");
      if (!menu) return;
      firedAt = Date.now();
      document.querySelectorAll("details.share-menu[open]")
        .forEach(function (m) { if (m !== menu) m.open = false; });
      menu.open = true;
      post.classList.add("longpress-active");
      setTimeout(function () {
        card.classList.remove("longpress-active");
      }, 450);
      window.orysaHaptic?.("hold");
      var summary = menu.querySelector("summary");
      if (summary) summary.focus({ preventScroll: true });
    }, 550);
  });
  document.addEventListener("pointermove", function (e) {
    if (timer && (Math.abs(e.clientX - sx) > 10 ||
                  Math.abs(e.clientY - sy) > 10)) cancel();
  }, { passive: true });
  ["pointerup", "pointercancel"].forEach(function (name) {
    document.addEventListener(name, cancel, { passive: true });
  });
  /* Після long-press браузерний contextmenu й наступний click на
     картці глушимо, щоб меню не закрилося тим самим жестом. */
  document.addEventListener("contextmenu", function (e) {
    if (Date.now() - firedAt < 800 && e.target.closest &&
        e.target.closest("article.post")) e.preventDefault();
  });
  document.addEventListener("click", function (e) {
    if (Date.now() - firedAt < 350 && e.target.closest("article.post") &&
        !e.target.closest("details.share-menu")) { firedAt = 0; e.preventDefault(); }
  }, true);
})();

/* Довгі сторінки (налаштування/довіра/правила/ціни): липке
   оглавлення-рейка з h2 + scrollspy. Будується на клієнті,
   без JS сторінка лишається звичайною. */
(function () {
  var main = document.querySelector("main.container");
  if (!main || main.querySelector("#world-room, .world-head + .world-tabs") ||
      !/^\/(rules|trust|pricing|help|beta)(\/|$)/.test(location.pathname)) return;
  var heads = Array.prototype.slice.call(main.querySelectorAll("h2"))
    .filter(function (h) { return h.textContent.trim(); });
  if (heads.length < 4) return;
  var nav = document.createElement("nav");
  nav.className = "toc-rail";
  nav.setAttribute("aria-label", "Розділи");
  var links = heads.map(function (h, i) {
    if (!h.id) h.id = "sec-" + i;
    h.classList.add("toc-anchor");
    var a = document.createElement("a");
    a.className = "chip"; a.href = "#" + h.id;
    a.textContent = h.textContent.trim();
    nav.appendChild(a);
    return a;
  });
  var h1 = main.querySelector("h1");
  if (h1 && h1.parentNode === main) h1.after(nav);
  else main.prepend(nav);
  // A narrow observer band can skip a heading on a fling or anchor jump.
  // Track the last heading above the sticky rail, including on first paint.
  var current = -1, pending = false;
  function syncSection() {
    pending = false;
    if (!nav.isConnected) return;
    var edge = nav.getBoundingClientRect().bottom + 24, idx = 0;
    for (var n = 1; n < heads.length; n++) {
      if (heads[n].getBoundingClientRect().top > edge) break;
      idx = n;
    }
    if (window.scrollY > 0 && window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) {
      idx = heads.length - 1;
    }
    if (current === idx) return;
    current = idx;
    links.forEach(function (a, i) {
      a.classList.toggle("selected", i === idx);
      if (i === idx) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
    var active = links[idx], rect = active.getBoundingClientRect(), rail = nav.getBoundingClientRect();
    var dx = rect.left < rail.left ? rect.left - rail.left - 8
      : rect.right > rail.right ? rect.right - rail.right + 8 : 0;
    if (dx) nav.scrollBy({left:dx, behavior:window.orysaCueTime?.(160) ? "smooth" : "instant"});
  }
  function scheduleSync() {
    if (!pending) {
      pending = true;
      requestAnimationFrame(syncSection);
    }
  }
  syncSection();
  window.addEventListener("scroll", scheduleSync, {passive:true});
  window.addEventListener("resize", scheduleSync);
  window.addEventListener("pageshow", scheduleSync);
  document.fonts?.ready.then(scheduleSync);
})();

/* Жива кімната: світанковий пил-частинки у My World/гардеробі.
   Reduced-motion і Save-Data — без частинок. */
(function () {
  if (window.matchMedia
      && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (navigator.connection && navigator.connection.saveData) return;
  document.querySelectorAll(".world-room, .wardrobe-stage").forEach((room) => {
    for (let i = 0; i < 14; i += 1) {
      const dust = document.createElement("span");
      dust.className = "motion-dust";
      dust.setAttribute("aria-hidden", "true");
      dust.style.left = (4 + Math.random() * 92) + "%";
      dust.style.top = (18 + Math.random() * 74) + "%";
      dust.style.animationDelay = (-Math.random() * 5) + "s";
      dust.style.animationDuration = (3.6 + Math.random() * 3) + "s";
      room.appendChild(dust);
    }
  });
  // Let swipes and the 3D viewer own touch input. Only tilt on mouse hover.
  document.querySelectorAll(".market-card, .item-card, .person-card")
    .forEach((card) => {
      card.addEventListener("pointermove", (event) => {
        if (event.pointerType !== "mouse" || event.buttons || event.target.closest("canvas[data-item-3d]")) return;
        const rect = card.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width - .5;
        const y = (event.clientY - rect.top) / rect.height - .5;
        card.style.transform = "perspective(700px) rotateY(" + (x * 7)
          + "deg) rotateX(" + (-y * 7) + "deg) translateY(-3px)";
      });
      card.addEventListener("pointerleave", () => {
        card.style.transform = "";
      });
    });
})();

/* Живі цифри: count-up статистики профілю при появі (пульс, не цирк).
   Reduced-motion/Save-Data — одразу фінальне значення. */
(() => {
  const els = document.querySelectorAll("[data-countup]");
  if (!els.length) return;
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    || (navigator.connection && navigator.connection.saveData);
  els.forEach((el) => {
    const target = parseInt(el.textContent.replace(/[^0-9]/g, ""), 10);
    if (!Number.isFinite(target) || target < 2 || calm) return;
    const run = () => { const start = performance.now(), dur = 700;
    const tick = (now) => {
      const k = Math.min(1, (now - start) / dur);
      el.textContent = String(Math.round(target * (1 - Math.pow(1 - k, 3))));
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick); };
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((es) => es.forEach((e) => {
        if (e.isIntersecting) { io.disconnect(); run(); } }), {threshold: .4});
      io.observe(el);
    } else run();
  });
})();

// Keep only a validated public handle through the auth redirect. The invite
// code is submitted in the registration form, never in the redirect or storage.
function showChatInvite() {
  if (typeof location === "undefined" || !location.hash) return;
  const params = new URLSearchParams(location.hash.slice(1));
  const chat = params.get("chat");
  if (!params.has("invite") && !params.has("chat")) return;
  document.querySelector(".friend-actions")?.remove();
  history.replaceState(history.state, "", location.pathname + location.search);
  const input = document.querySelector('input[name="invite_code"]');
  if (input) input.value = params.get("invite") || "";
  const auth = document.querySelector('.auth-card form[action^="/login"], .auth-card form[action^="/register"]');
  if (auth) {
    auth.action = new URL(auth.action).pathname;
    document.querySelector(".friend-hint")?.remove();
    const switchLink = document.querySelector('.auth-card a[href^="/login"], .auth-card a[href^="/register"]');
    if (switchLink) switchLink.setAttribute("href", switchLink.pathname);
  }
  if (!chat || !/^[a-zA-Z0-9_]{3,30}$/.test(chat)) return;
  const uk = document.documentElement.lang === "uk";
  if (auth) {
    auth.action += "#chat=" + chat;
    const hint = document.createElement("p");
    hint.className = "friend-hint";
    hint.textContent = (uk ? "Запрошення в чат від @" : "Chat invitation from @") + chat;
    auth.before(hint);
    const switchLink = document.querySelector('.auth-card a[href="/login"], .auth-card a[href="/register"]');
    if (switchLink) switchLink.setAttribute("href", switchLink.pathname + "#chat=" + chat);
    return;
  }
  const account = document.querySelector('.bottom-nav a[href^="/profile/"]');
  const main = document.querySelector("main");
  const ownPath = account?.pathname || (main?.dataset?.tourOwner && "/profile/" + main.dataset.tourOwner);
  if (!ownPath || !main || ownPath.toLowerCase() === "/profile/" + chat.toLowerCase()) return;
  // Opening a conversation can mark messages as read. Leave this to the recipient.
  const open = document.createElement("a");
  open.className = "btn btn-primary friend-open";
  open.href = "/messages/" + chat;
  open.textContent = (uk ? "Відкрити чат з @" : "Open chat with @") + chat;
  const actions = document.createElement("div");
  actions.className = "friend-actions";
  const profile = document.createElement("a");
  profile.className = "btn btn-secondary";
  profile.href = "/profile/" + chat;
  profile.textContent = uk ? "Профіль" : "Profile";
  const hint = document.createElement("small");
  hint.className = "muted";
  hint.textContent = uk ? "Для дзвінків підпишіться одне на одного." : "Follow each other to enable calls.";
  actions.append(open, profile, hint);
  if (main.querySelector(".welcome-progress")) {
    const title = document.createElement("h1");
    title.textContent = uk ? "Запрошення в чат" : "Chat invitation";
    const tour = document.createElement("a");
    tour.href = "/welcome";
    tour.className = "invite-tour";
    tour.textContent = uk ? "Перейти до знайомства з Orysa" : "Explore Orysa";
    main.classList.add("welcome-invite");
    main.replaceChildren(title, actions, tour);
    return;
  }
  main.prepend(actions);
}
showChatInvite();
if (typeof window !== "undefined") window.addEventListener?.("hashchange", showChatInvite);
/* Жива перевірка username при реєстрації: вільне/зайняте + варіанти. */
(() => {
  const input = document.querySelector('form[action^="/register"] input[name="username"], form[action="/settings/username"] input[name="username"]');
  if (!input) return;
  const hint = input.parentElement.querySelector(".field-hint");
  if (!hint) return;
  const uk = document.documentElement.lang === "uk";
  const base = uk ? hint.textContent : "3–30 letters (A–Z), digits or underscores";
  const valid = name => /^[A-Za-z0-9_]{3,30}$/.test(name);
  const choices = document.createElement("div");
  choices.className = "username-choices";
  input.parentElement.after(choices);
  hint.setAttribute("role", "status");
  hint.textContent = base;
  let timer, seq = 0;
  function checkName() {
    clearTimeout(timer);
    const mine = ++seq;
    const name = input.value;
    choices.replaceChildren();
    hint.textContent = base;
    if (!valid(name)) return;
    timer = setTimeout(async () => {
      try {
        const response = await fetch("/api/username-available?u=" + encodeURIComponent(name),
          { headers: { Accept: "application/json" } });
        if (!response.ok) return;
        const data = await response.json();
        if (mine !== seq || input.value !== name || !data.ok) return;
        if (data.available) {
          hint.textContent = uk ? "✓ @" + name + " доступне" : "✓ @" + name + " is available";
        } else if (data.reason === "taken") {
          hint.textContent = uk ? "Ім’я недоступне. Спробуйте інше." : "Name unavailable. Try another.";
          for (const suggestion of data.suggestions || []) {
            if (typeof suggestion !== "string" || !valid(suggestion)) continue;
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = "@" + suggestion;
            button.addEventListener("click", () => {
              input.value = suggestion;
              input.focus({preventScroll: true});
              input.dispatchEvent(new Event("input", {bubbles: true}));
            });
            choices.append(button);
          }
        }
      } catch { /* Registration still validates names when the check is unavailable. */ }
    }, 450);
  }
  input.addEventListener("input", checkName);
  if (input.value) checkName();

  const form = input.form;
  if (new URL(form.action).pathname !== "/register") return;
  const emailNote = form.elements.email.closest("label").querySelector(".muted");
  if (emailNote && ["uk", "en"].includes(document.documentElement.lang)) {
    emailNote.textContent = uk ? "· для відновлення пароля, необов’язково"
      : "· optional, for password recovery";
  }
  const password = form.elements.password;
  const lengthHint = password.closest("label").querySelector(".field-hint");
  if (lengthHint) {
    const minimum = password.minLength;
    lengthHint.setAttribute("role", "status");
    function showLength() {
      const left = minimum - Array.from(password.value).length;
      password.setCustomValidity(password.value && left > 0
        ? (uk ? "Мінімальна довжина пароля — " + minimum + " символів." : "Use at least " + minimum + " characters.") : "");
      lengthHint.textContent = !password.value
        ? (uk ? "Щонайменше " + minimum + " символів" : "At least " + minimum + " characters")
        : left > 0
          ? (uk ? "Бракує символів: " : "Characters needed: ") + left
          : (uk ? "✓ Довжина достатня" : "✓ Length requirement met");
    }
    password.addEventListener("input", showLength);
    showLength();
  }
  const birth = form.elements.date_of_birth;
  // Mirror the UTC cutoff used by registration. Clamp leap day to February.
  const latest = new Date();
  const month = latest.getUTCMonth();
  latest.setUTCFullYear(latest.getUTCFullYear() - 13);
  if (latest.getUTCMonth() !== month) latest.setUTCDate(0);
  birth.max = latest.toISOString().slice(0, 10);
  birth.addEventListener("input", () => {
    birth.setCustomValidity(birth.validity.rangeOverflow
      ? (uk ? "Orysa доступна від 13 років." : "You must be at least 13 to join Orysa.") : "");
  });
})();
/* Keep feed geometry intact, including cards appended by the pager. */
// Home feed only. Preserve disclosure labels, polls, reposts and transcripts.
function prepareFeedCards(root) {
  if (!document.querySelector("main > .feed-tabs, main > .guest-feed-title")) return;
  const uk = document.documentElement.lang === "uk";
  const home = document.querySelector("main > .home-filters");
  for (const post of root.querySelectorAll("article.card.post")) {
    if (home) {
      // Later prefetches advance the URL even if the reader scrolls back up.
      post.dataset.feedPage ||= new URLSearchParams(location.search).get("page") || "1";
      // The feed waits for a tap to play. Give visible clips without a
      // server or Studio poster a still frame, including on subsequent pages.
      for (const video of post.querySelectorAll("video.post-video")) {
        video.playsInline = true;
        if (!video.poster && !video.dataset.coverAt) {
          bindVideoCover(video, Number(video.dataset.trimStart) || 0.001);
        } else if (window.IntersectionObserver && !video.dataset.coverAt && video.poster.startsWith(location.origin + "/media/") &&
                   !navigator.connection?.saveData && !/2g/.test(navigator.connection?.effectiveType || "")) {
          // Previously generated server posters may still be the black first
          // frame. Inspect the same image only while the card is on screen.
          const check = new IntersectionObserver(entries => {
            if (!entries.at(-1).isIntersecting) return;
            check.disconnect();
            if (video.played.length || !video.paused) return;
            const image = new Image();
            const recover = () => {
              if (video.isConnected && !video.played.length && video.paused && image.src === video.poster) {
                video.removeAttribute("poster");
                bindVideoCover(video, Number(video.dataset.trimStart) || 0.001);
              }
            };
            image.onerror = recover;
            image.onload = () => {
              try {
                if (blankVideoCover(image)) recover();
                else if (image.src === video.poster) feedPosterImages.set(video, image);
              } catch { /* Keep a protected poster. */ }
            };
            image.src = video.poster;
          });
          check.observe(video);
        }
      }
      const group = post.querySelector(".post-meta > .group-chip");
      if (group) {
        group.title = (uk ? "Спільнота " : "Community ") + group.textContent.trim();
        group.setAttribute("aria-label", group.title);
      }
      const reply = post.querySelector(":scope > .comment-form input[name=body]");
      if (reply) reply.enterKeyHint = "send";
    }
    const caption = post.querySelector(":scope > .post-body");
    const media = caption?.nextElementSibling;
    if (media?.matches("img.post-image, video.post-video, .video-wrap, .duet-pair")) {
      media.after(caption);
      caption.classList.add("media-caption");
    }
    const head = post.querySelector(":scope > .post-head");
    const remove = head?.querySelector(':scope > form[action$="/delete"][data-confirm]');
    if (!remove) continue;
    const invite = head.querySelector('form[action$="/collab/invite"]')?.closest("details");
    const actions = document.createElement("div");
    actions.className = "feed-owner";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = "•••";
    toggle.setAttribute("aria-label", uk ? "Дії з дописом" : "Post options");
    const panel = document.createElement("div");
    panel.id = post.id + "-options";
    toggle.setAttribute("aria-controls", panel.id);
    function expand(open) {
      toggle.setAttribute("aria-expanded", String(open));
      panel.hidden = !open;
    }
    expand(false);
    toggle.addEventListener("click", () => expand(panel.hidden));
    if (invite) panel.append(invite);
    const button = remove.querySelector("button");
    button.append(button.getAttribute("aria-label"));
    panel.append(remove);
    actions.append(toggle, panel);
    head.append(actions);
    actions.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      expand(false);
      toggle.focus();
    });
  }
}
prepareFeedCards(document);

// Captions, text-only posts and video surfaces, including paged-in cards.
(() => {
  if (!document.addEventListener) return;
  function surface(e) {
    if (e.target.closest("a,button,summary,form,input,select,details,.slide")) return null;
    const area = e.target.closest(".post-body,video.post-video");
    if (!area?.closest("article.post")) return null;
    if (area.controls && e.clientY > area.getBoundingClientRect().bottom - 54) return null;
    return area;
  }
  function like(e,area) {
    const button = area.closest("article.post").querySelector(".post-actions button[data-like]");
    quickLike(button,e.clientX,e.clientY);
  }
  const recentPair = watchTapPair(document,surface,like);
  document.addEventListener("dblclick",e => {
    const area = surface(e);
    if (area && !recentPair()) like(e,area);
  });
})();

function bindPostPhotos(root) {
  if (typeof HTMLDialogElement === "undefined" || !HTMLDialogElement.prototype.showModal) return;
  root.querySelectorAll("article.post > img.post-image, article.post > .repost-embed > img.post-image").forEach(photo => {
    photo.tabIndex = 0;
    photo.setAttribute("role", "button");
    photo.setAttribute("aria-haspopup", "dialog");
    photo.setAttribute("aria-label", [T.photoPreview, photo.alt].filter(Boolean).join(" — "));
    photo.addEventListener("keydown", event => {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      if (!event.repeat) photo.click();
    });
    let tap, down, touchAt = -Infinity;
    function cancelPhotoTap() {
      clearTimeout(tap?.timer);
      tap = down = null;
    }
    photo.addEventListener("pointerdown", event => {
      touchAt = -Infinity;
      if (!event.isPrimary || event.button) return cancelPhotoTap();
      if (tap) {
        clearTimeout(tap.timer);
        tap.timer = setTimeout(cancelPhotoTap,420);
      }
      if (event.pointerType !== "mouse") {
        down = {id:event.pointerId, x:event.clientX, y:event.clientY, time:performance.now()};
      }
    });
    photo.addEventListener("pointercancel", cancelPhotoTap);
    photo.addEventListener("pointerup", event => {
      if (down?.id !== event.pointerId) return;
      const start = down;
      down = null;
      touchAt = performance.now();
      if (touchAt - start.time > 420 || Math.hypot(event.clientX-start.x,event.clientY-start.y)>15) {
        return cancelPhotoTap();
      }
      photoTap(event);
    });
    photo.addEventListener("click", event => {
      if (event.isTrusted && performance.now()-touchAt < 700) {
        // A focus change during the compatibility click may restart a smooth scroll.
        if (tap && !event.defaultPrevented) window.scrollTo(tap.origin);
        return;
      }
      photoTap(event);
    });
    function photoTap(event) {
      clearTimeout(tap?.timer);
      const first = tap;
      tap = null;
      if (event.defaultPrevented) return; // Long press opened the share menu.
      const like = photo.closest("article.post")?.querySelector(".post-actions button[data-like]");
      const origin = { left: window.scrollX, top: window.scrollY, behavior: "instant" };
      window.scrollTo(origin);
      const x = event.clientX, y = event.clientY;
      // Safari can deliver a plain MouseEvent for the synthesized click.
      // Keyboard and assistive activations still open the viewer immediately.
      if (!like || !(event.detail || x || y) || window.visualViewport?.scale > 1) return openPhoto(origin);
      if (first && Math.hypot(x-first.x,y-first.y)<42 && performance.now()-first.time < 500) {
        quickLike(like,x,y);
        return;
      }
      tap = {x,y,origin,time:performance.now(),timer:setTimeout(() => {
        tap = null;
        // A canceled smooth scroll can still deliver its last few pixels
        // after the touch click. Use the same tolerance as the viewer drag.
        if (!document.hidden && Math.abs(scrollY-origin.top)<=6 && document.elementFromPoint(x,y) === photo &&
            !document.querySelector("dialog[open]")) {
          if (scrollY !== origin.top) window.scrollTo(origin);
          openPhoto(origin);
        }
      },350)};
    }
    function openPhoto(origin) {
      const viewer = document.createElement("dialog");
      viewer.className = "post-viewer";
      viewer.setAttribute("aria-label", T.photoPreview);
      const close = document.createElement("button");
      close.type = "button";
      close.textContent = "×";
      close.setAttribute("aria-label", T.close);
      const image = document.createElement("img");
      image.src = photo.currentSrc || photo.src;
      image.alt = photo.alt;
      image.draggable = false;
      viewer.append(close, image);
      document.body.append(viewer);
      viewer.addEventListener("close", () => {
        viewer.remove();
        if (photo.isConnected) {
          photo.focus({preventScroll: true});
          window.scrollTo(origin);
        }
      });
      viewer.showModal();
      const reduced = matchMedia("(prefers-reduced-motion: reduce)");
      let closing = false;
      function dismiss() {
        if (closing) return;
        closing = true;
        if (reduced.matches || !viewer.animate) return viewer.close();
        viewer.animate([{opacity: 1}, {opacity: 0}], {duration: 150, fill: "forwards"})
          .finished.finally(() => viewer.close());
      }
      viewer.addEventListener("cancel", e => { e.preventDefault(); dismiss(); });
      close.addEventListener("click", dismiss);
      viewer.addEventListener("click", e => { if (e.target === viewer) dismiss(); });
      if (!reduced.matches && image.animate) {
        const reveal = () => {
          if (closing || !viewer.open || reduced.matches) return;
          const a = photo.getBoundingClientRect(), b = image.getBoundingClientRect();
          if (!a.width || !b.width || !b.height) return;
          const x = a.left - b.left + (a.width - b.width) / 2;
          const y = a.top - b.top + (a.height - b.height) / 2;
          const scale = Math.min(a.width / b.width, a.height / b.height);
          image.animate([{opacity: .6, transform: `translate(${x}px,${y}px) scale(${scale})`},
            {opacity: 1, transform: "none"}], {duration: 360, easing: "cubic-bezier(.2,.78,.22,1)"});
        };
        if (image.complete) reveal();
        else image.addEventListener("load", reveal, {once:true});
      }

      // Leave pinch zoom to the browser. Never dismiss a magnified view.
      let start;
      function restore() {
        start = null;
        image.style.translate = "";
        image.classList.remove("dragging");
      }
      viewer.addEventListener("pointerdown", e => {
        if (!e.isPrimary) return restore();
        if (e.target !== image || e.button || window.visualViewport?.scale > 1) return;
        start = {x: e.clientX, y: e.clientY, id: e.pointerId};
        image.setPointerCapture(e.pointerId);
      });
      viewer.addEventListener("pointermove", e => {
        if (start?.id !== e.pointerId) return;
        const dy = e.clientY - start.y;
        if (dy < 0 || Math.abs(e.clientX - start.x) > Math.max(12, dy)) return restore();
        if (dy > 6 && !reduced.matches) {
          image.classList.add("dragging");
          image.style.translate = "0 " + dy + "px";
        }
      });
      viewer.addEventListener("pointerup", e => {
        if (start?.id !== e.pointerId) return;
        const dy = e.clientY - start.y;
        if (dy > Math.min(110, viewer.clientHeight * .15) &&
            dy > Math.abs(e.clientX - start.x) && !(window.visualViewport?.scale > 1)) dismiss();
        else restore();
      });
      viewer.addEventListener("pointercancel", restore);
    }
  });
}
bindPostPhotos(document);

// A guest arriving from the marketplace goes through /tryon → /login.
// Keep the selection in the fragment across the form POST and its redirect.
// No account data, arbitrary return URLs or persistent storage are involved.
(function () {
  if (typeof location === "undefined" || !location.hash) return;
  if (location.pathname !== "/login" && location.pathname !== "/") return;
  const params = new URLSearchParams(location.hash.slice(1));
  const kind = params.get("item");
  const color = params.get("color");
  if (params.get("from") !== "market" || !["dress", "jacket", "sneakers", "triposr"].includes(kind) ||
      (kind !== "triposr" && !/^#[0-9a-f]{6}$/i.test(color))) return;
  const fragment = kind === "triposr" ? "#item=triposr&from=market"
    : "#" + new URLSearchParams({ item: kind, color, from: "market" });
  if (location.pathname === "/") {
    if (document.querySelector('.bottom-nav a[href^="/profile/"]')) {
      location.replace(kind === "triposr" ? "/marketplace?cat=items#wear=triposr" : "/me?tab=wardrobe&piece=" + kind);
    }
    return;
  }
  const form = document.querySelector('.auth-card form[action="/login"]');
  if (!form) return;
  form.action = "/login" + fragment;
  const uk = document.documentElement.lang === "uk";
  const names = uk ? {dress:"Сукня", jacket:"Куртка", sneakers:"Кросівки"}
                   : {dress:"Dress", jacket:"Jacket", sneakers:"Sneakers"};
  const hint = document.createElement("p");
  hint.className = "fit-return";
  const label = document.createElement("strong");
  label.textContent = kind === "triposr" ? T.fitSample : names[kind];
  const note = document.createElement("span");
  note.textContent = kind === "triposr" ? (uk ? "Увійдіть, щоб одягнути аватара" : "Sign in to dress your avatar") :
    uk ? "Увійдіть для примірки (18+)" : "Sign in to try on (18+)";
  hint.append(label, note);
  form.before(hint);
})();

// Keep the original label, input and autocomplete tokens for password managers.
(function () {
  const password = document.querySelector('.auth-card input[name="password"]');
  if (!password) return;
  const uk = document.documentElement.lang === "uk";
  const form = password.form;
  function fieldWithButton(input, className) {
    const group = document.createElement("div");
    group.className = className;
    const label = input.closest("label");
    const button = document.createElement("button");
    button.type = "button";
    label.before(group);
    group.append(label, button);
    return button;
  }
  const reveal = fieldWithButton(password, "auth-password");
  reveal.setAttribute("aria-label", uk ? "Показати пароль" : "Show password");
  reveal.innerHTML = '<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M2 12Q12-3 22 12Q12 27 2 12Z"/><circle cx="12" cy="12" r="3"/><path class="eye-slash" d="M3 3L21 21"/></svg>';
  function showPassword(show) {
    password.type = show ? "text" : "password";
    reveal.setAttribute("aria-pressed", String(show));
  }
  showPassword(false);
  reveal.addEventListener("click", () => showPassword(password.type === "password"));
  form.addEventListener("submit", () => showPassword(false));
  window.addEventListener("pagehide", () => showPassword(false));
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) showPassword(false);
  });

  const otp = form.elements.totp_code;
  if (!otp) return;
  otp.placeholder = uk ? "Якщо 2FA увімкнено" : "If 2FA is enabled";
  const factor = otp.closest("details");
  if (factor) {
    // Preserve the server's challenge and reveal codes supplied by autofill.
    const revealCode = () => { if (otp.value) factor.open = true; };
    const clearHiddenCode = () => { if (!factor.open) otp.value = ""; };
    revealCode();
    otp.addEventListener("input", revealCode);
    factor.addEventListener("toggle", clearHiddenCode);
    // The toggle event can arrive after a same-turn form submission.
    form.addEventListener("submit", clearHiddenCode);
  }
  const switchCode = fieldWithButton(otp, "auth-code");
  const heading = otp.closest("label").firstChild;
  const initial = heading.textContent;
  const recovery = uk ? "Резервний код" : "Recovery code";
  const regular = uk ? "Код 2FA" : "2FA code";
  switchCode.textContent = recovery;
  switchCode.addEventListener("click", () => {
    const useRecovery = otp.inputMode === "numeric";
    otp.inputMode = useRecovery ? "text" : "numeric";
    heading.textContent = useRecovery ? recovery : initial;
    switchCode.textContent = useRecovery ? regular : recovery;
    otp.focus();
  });
})();

// Enhance the existing welcome page only when all three sections are present.
(function () {
  const composer = document.querySelector("details.composer");
  if (composer && location.hash === "#compose") {
    composer.classList.add("compose-entry");
    composer.addEventListener("toggle", () => composer.classList.remove("compose-entry"), {once: true});
    composer.open = true;
    composer.scrollIntoView({block: "start", behavior: "instant"});
    // Fragment navigation can reset focus after deferred scripts run.
    window.addEventListener("pageshow", () => requestAnimationFrame(() => {
      if (location.hash !== "#compose") return;
      if (composer.open && document.activeElement === document.body) {
        composer.querySelector("textarea[name=body]")?.focus({preventScroll: true});
      }
      history.replaceState(history.state, "", location.pathname + location.search);
    }), {once: true});
  }
  const rail = document.querySelector(".welcome-progress");
  const finish = document.querySelector(".welcome-finish");
  const panels = Array.from(document.querySelectorAll(".welcome-step"));
  if (!rail || !finish || panels.length !== 3) return;
  const uk = document.documentElement.lang === "uk";
  const names = uk ? ["Образ", "Люди", "Допис"] : ["Avatar", "People", "Post"];
  const submit = finish.querySelector('button[type="submit"]');
  const done = submit.textContent.trim();
  const next = document.createElement("button");
  next.type = "button";
  next.className = "btn btn-primary";
  next.textContent = uk ? "Далі" : "Next";
  finish.prepend(next);
  const tabs = names.map((name, i) => {
    const tab = document.createElement("button");
    tab.type = "button";
    tab.textContent = name;
    tab.id = "welcome-tab-" + i;
    const panel = panels[i];
    panel.id = "welcome-panel-" + i;
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-controls", panel.id);
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tab.id);
    panel.tabIndex = 0;
    tab.addEventListener("click", () => select(i));
    tab.addEventListener("keydown", event => {
      const direction = document.documentElement.dir === "rtl" ? -1 : 1;
      const offsets = {ArrowRight: direction, ArrowLeft: -direction, Home: -i, End: 2-i};
      if (!Object.hasOwn(offsets, event.key)) return;
      event.preventDefault();
      select((i + offsets[event.key] + 3) % 3);
    });
    return tab;
  });
  rail.removeAttribute("aria-hidden");
  rail.setAttribute("role", "tablist");
  rail.setAttribute("aria-label", uk ? "Знайомство з Orysa" : "Explore Orysa");
  rail.replaceChildren(...tabs);
  let current = 0;
  function select(index, initial = false) {
    current = index;
    tabs.forEach((tab, i) => {
      tab.setAttribute("aria-selected", String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
      panels[i].hidden = i !== index;
    });
    next.hidden = index === 2;
    submit.textContent = index === 2 ? done : (uk ? "Пропустити" : "Skip");
    if (!initial) {
      const url = new URL(location.href);
      // Keep a pending wardrobe, model or runway destination through the tour.
      if (!url.hash || /^#step-[123]$/.test(url.hash)) {
        url.hash = "step-" + (index + 1);
        history.replaceState(history.state, "", url);
      }
      tabs[index].focus({preventScroll: true});
      rail.scrollIntoView({block: "nearest", behavior: "instant"});
    }
  }
  next.addEventListener("click", () => select(Math.min(current + 1, 2)));
  const step = /^#step-([123])$/.exec(location.hash);
  select(step ? Number(step[1])-1 : 0, true);
})();

// Guests can discover stories, but only authenticated viewers may open them.
(() => {
  if (typeof location === "undefined") return;
  const uk = document.documentElement.lang === "uk";
  if (document.querySelector("main > .guest-feed-title")) {
    document.querySelectorAll(".stories-list a.story-ring").forEach(link => {
      const match = /^\/stories\/([A-Za-z0-9_]{3,30})$/.exec(link.pathname);
      if (!match) return;
      link.href = "/login#story=" + match[1];
      const hint = document.createElement("span");
      hint.className = "story-login";
      hint.textContent = uk ? "Увійти для перегляду" : "Sign in to watch";
      link.append(hint);
    });
  }
  const story = /^#story=([A-Za-z0-9_]{3,30})$/.exec(location.hash);
  if (!story) return;
  if (location.pathname === "/" && document.querySelector('.bottom-nav a[href^="/profile/"]')) {
    location.replace("/stories/" + story[1]);
  } else if (location.pathname === "/login") {
    const form = document.querySelector('.auth-card form[action="/login"]');
    if (!form) return;
    form.action = "/login" + story[0];
    const hint = document.createElement("p");
    hint.className = "fit-return";
    hint.textContent = (uk ? "Увійдіть, щоб переглянути історії @" : "Sign in to view stories by @") + story[1];
    form.before(hint);
  }
})();

// Leave server-rendered controls usable if the live room module fails to load.
if (document.querySelector(".live-room")) {
  const script = document.createElement("script");
  script.src = versioned("/static/live-room.js");
  document.head.append(script);
}

// Both Live entry points use #new-live. Keep the form in document flow:
// no modal, autofocus, or script is required for the first tap to work.
(() => {
  const grid = document.querySelector(".live-grid");
  if (!grid) return;
  if (grid.querySelector(".live-card")) grid.parentElement.querySelector(".live-rings")?.remove();
  const open = document.querySelector(".live-directory-head .live-open");
  const panel = document.querySelector("#new-live.live-setup");
  const form = panel?.querySelector("form");
  if (!open || !form) return;
  const expanded = () => location.hash === "#new-live";
  function sync() {
    open.setAttribute("aria-expanded", String(expanded()));
    if (location.hash === "#live-directory") open.focus({preventScroll:true});
  }
  sync();
  window.addEventListener("hashchange", sync);
  window.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented || !expanded() ||
        document.querySelector("dialog[open]")) return;
    event.preventDefault();
    panel.querySelector(".live-collapse").click();
  });
  // iOS reduces the visual viewport while the keyboard is up. Scroll just
  // enough to expose the action without moving the title above the header.
  const input = form.querySelector("input[name=title]");
  const submit = form.querySelector("button[type=submit]");
  function fit() {
    const view = window.visualViewport;
    if (!expanded() || !input || !view || document.activeElement !== input ||
        !submit || view.scale !== 1) return;
    const bottom = view.offsetTop + view.height;
    const nav = document.querySelector("body > .bottom-nav")?.getBoundingClientRect();
    const limit = nav && nav.height && nav.top > view.offsetTop ? Math.min(bottom, nav.top) : bottom;
    const top = document.querySelector("body > .topbar")?.getBoundingClientRect().bottom || 0;
    const delta = Math.min(submit.getBoundingClientRect().bottom + 10 - limit,
                           input.getBoundingClientRect().top - Math.max(top, view.offsetTop) - 8);
    if (delta > 1) window.scrollBy({top:Math.ceil(delta), behavior:"instant"});
  }
  input?.addEventListener("focus", () => requestAnimationFrame(fit));
  window.visualViewport?.addEventListener("resize", fit);
  window.addEventListener("pageshow", event => {
    // Reload start/stop state after a form submission restored from bfcache.
    if (event.persisted && form.dataset.submitting) location.reload();
    else sync();
  });
})();

// Fixed destinations only. Pass the fragment through sign-in, passkeys and onboarding.
(() => {
  if (typeof location === "undefined") return;
  const {pathname,hash} = location;
  // Keep only a public clip id and, for an isolated trial, its opaque code.
  // Fragments survive the auth redirect without becoming a server-side next URL.
  const watch = /^#watch=([1-9][0-9]{0,17})(?:\.([A-Za-z0-9_-]{32}))?$/.exec(hash);
  if (watch) {
    const target = "/watch?clip=" + watch[1] + (watch[2] ? "#ticket=" + watch[2] : "");
    if ((pathname === "/" || pathname === "/welcome") &&
        document.querySelector('meta[name="csrf-token"]')?.content) {
      location.replace(target);
    } else if (pathname === "/login" || pathname === "/register") {
      const form = document.querySelector(".auth-card form");
      if (!form) return;
      form.action = pathname + hash;
      const info = document.createElement("p");
      info.className = "return-info";
      info.textContent = document.documentElement.lang === "uk" ?
        "Після входу повернемо тебе до відео." : "You’ll return to the video after signing in.";
      form.before(info);
      for (const link of document.querySelectorAll('a[href="/login"], a[href="/register"]'))
        link.setAttribute("href", link.pathname + hash);
    }
    return;
  }
  const match = /^#piece=([a-z0-9_]{1,48})(?:&runway=([1-6]))?$/.exec(hash);
  const piece = match?.[1];
  const variant = match?.[2] ? "&runway=" + match[2] : "";
  const look = /^#outfit=([1-6])$/.exec(hash)?.[1];
  const destination = look ? "/me?tab=wardrobe&runway=" + look : hash === "#runway" ? "/shop/runway#bag" :
      hash === "#mine" ? "/model#mine" : hash === "#model" ? "/model#draft" :
      hash === "#wardrobe" ? "/me?tab=wardrobe" : piece ? "/me?tab=wardrobe&piece=" + piece + variant : null;
  if (!destination) return;
  if (pathname === "/" && document.querySelector('meta[name="csrf-token"]')?.content) {
    location.replace(destination);
  } else if (pathname === "/welcome") {
    const finish = document.querySelector("form.welcome-finish");
    if (finish) finish.action = "/welcome/finish" + hash;
  } else if (["/login", "/register"].includes(pathname)) {
    const form = document.querySelector(".auth-card form");
    if (!form) return;
    form.action = pathname + hash;
    const uk = document.documentElement.lang === "uk";
    const info = document.createElement("p");
    info.className = "return-info";
    info.textContent = hash === "#runway"
      ? (uk ? "Після входу повернемо вас до кошика." : "You’ll return to your bag after signing in.")
      : (uk ? "Щоб змінити свій образ, увійдіть." : "Sign in to edit your look.");
    const back = document.createElement("a");
    back.href = look ? "/shop/runway?look=" + look :
      piece ? "/shop?piece=" + piece + (match[2] ? "&look=" + match[2] : "") :
      hash === "#wardrobe" ? "/shop" : "/shop/runway";
    back.textContent = piece || hash === "#wardrobe" ? (uk ? "До каталогу" : "Back to catalogue") : (uk ? "На подіум" : "Back to runway");
    if(hash==="#model") {
      back.href="/model#draft";
      back.textContent=uk ? "До моделі" : "Back to model";
    }
    if(hash==="#mine") {
      info.textContent=uk ? "Після входу відкриється «Мої 3D»." : "My 3D will open after sign-in.";
      back.href="/model";
      back.textContent=uk ? "До студії" : "Back to studio";
    }
    info.append(" ", back);
    form.before(info);
    for (const link of document.querySelectorAll('a[href="/login"], a[href="/register"]')) link.hash = hash;
  }
})();

// The four campaign photos share a camera and pose. Swap only after decoding,
// then reveal the new garment from shoulder to hem. No intermediate blank frame.
function revealCoat(rail, image, reverse, instant) {
  const old=rail.querySelector('img:last-of-type');
  for(const prior of rail.querySelectorAll('img')){
    prior.getAnimations().forEach(anim=>anim.cancel());
    if(prior!==old)prior.remove();
  }
  rail.append(image);
  if(!old || instant || !image.animate){old?.remove();return;}
  const cut=at=>reverse
    ? `polygon(0 0,100% 0,100% ${at+13}%,0 ${at}%)`
    : `polygon(0 0,100% 0,100% ${at}%,0 ${at+13}%)`;
  image.animate([
    {opacity:0,clipPath:cut(-14)},
    {opacity:1,clipPath:cut(24),offset:.24},
    {opacity:1,clipPath:cut(102)}
  ],{duration:610,easing:'cubic-bezier(.32,.02,.19,1)'}).finished.then(()=>old.remove(),()=>{});
  rail.getAnimations().filter(a=>a.id==='coat-camera').forEach(a=>a.cancel());
  rail.animate([{scale:'1'},{scale:'1.055',offset:.39},{scale:'1'}],
    {id:'coat-camera',duration:820,easing:'cubic-bezier(.22,.65,.21,1)'});
}

function worldIcon(name) {
  const icons = {
    hanger:'M9 6a3 3 0 1 1 4 2.82q-1 .3-1 1.6v1L2 18q-1 2 1 2h18q2 0 1-2l-10-6.58',
    home:'M2.6 11 11 3.8a1.55 1.55 0 0 1 2 0l8.4 7.2v9.1a.9.9 0 0 1-1.2.85 24 24 0 0 0-16.4 0 .9.9 0 0 1-1.2-.85Z',
    search:'M18.2 10.5a7.7 7.7 0 1 1-15.4 0 7.7 7.7 0 1 1 15.4 0ZM16 16l5.5 5.5',
    chat:'M21.8 11.3c0 5.1-4.4 8.9-9.9 8.9a12 12 0 0 1-4.4-.85L2.6 21l1.7-4.45a8.5 8.5 0 0 1-2.1-5.3c0-4.85 4.45-8.55 9.8-8.55s9.8 3.7 9.8 8.6Z',
    profile:'M16.55 6.5a4.55 4.55 0 1 1-9.1 0 4.55 4.55 0 1 1 9.1 0ZM3.2 22c0-4.7 3.9-8.2 8.8-8.2s8.8 3.5 8.8 8.2',
    like:'M12 21.33C9 18.7 1.6 13.1 1.6 8.1c0-5.8 7.2-7.6 10.4-2.65C15.2.5 22.4 2.3 22.4 8.1c0 5-7.4 10.6-10.4 13.23Z',
    bookmark:'M4 21.8V2.5h16v19.3l-8-6.2Z',
    share:'M2 10.8 22.7 1.6 15 22l-3.5-8.6ZM11.5 13.4 22 2',
    next:'M9 5l7 7-7 7', arrow:'M4 20 20 4M8 4h12v12',
    close:'M6 6l12 12M6 18 18 6', more:'M6 12h.1m5.9 0h.1m5.9 0h.1'
  };
  const svg = name=>`<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${name==='more'?3:1.38}" stroke-linejoin="round" stroke-linecap="round"><path d="${icons[name]}"/></svg>`;
  return svg(name);
}

// Shared by the deferred page scripts and the on-demand 3D tools.
Object.assign(window, {
  T, csrfToken, postJson, isWriteRefusal, showToast, confirmSheet, offsetInView,
  newMessageId, chatExcerpt, chatPulse, lockConversation, watchChatReceipt, showChatReceipt,
  bindVideoCover, bindStoryDraft, worldIcon, revealCoat, orysaNativeShell,
  assetV, versioned, loadAvatarChunks, M, Geometry, hexRgb, shade, buildAvatar,
  avatarToGltf, makeAvatarPoster, paintIdentity, initPosters, initAvatarCanvas,
  avatarCanvases, itemCanvases, watchFeed, studioCoats, studioModelId,
  studioRunwayCast, studioRoster, studioNames, stylePieces, addGarmentPicture,
  setupWardrobe, bindWardrobeEditor
});
// The asynchronous viewer replaces these values after initialisation.
Object.defineProperties(window, {
  editorViewer: {configurable: true, get: () => editorViewer},
  editorConfig: {configurable: true, get: () => editorConfig}
});
})();

// TikTok-style recording: filters, timer, green screen and captions
document.addEventListener("click", async (e) => {
  const copy = e.target.closest("[data-copy-link]");
  if (copy) {
    const path = copy.getAttribute("data-copy-link");
    try {
      await navigator.clipboard.writeText(location.origin + path);
      copy.textContent = "Скопійовано";
      setTimeout(() => copy.textContent = "Копіювати посилання", 1500);
    } catch {}
    return;
  }
  const rec = e.target.closest("[data-record-video]");
  if (!rec) return;
  e.preventDefault();
  if (rec.dataset.recording) { rec._stop?.(); return; }
  const input = rec.form?.querySelector('input[type="file"][name="image"]');
  if (!input || document.hidden) return;
  const form = rec.form;
  const original = input.files?.[0];
  const composer = form.closest("details.composer");
  const label = rec.textContent;
  const uk = document.documentElement.lang === "uk";
  let stream, canvasStream, recorder, wrap, video, frameId, done = false;
  let stopping = false, timerId, tracksStopped = false;
  function stopTracks() {
    if (tracksStopped) return;
    tracksStopped = true;
    if (frameId) cancelAnimationFrame(frameId);
    stream?.getTracks().forEach(track => {
      track.removeEventListener("ended", finish);
      track.stop();
    });
    canvasStream?.getVideoTracks().forEach(track => track.stop());
  }
  function finish() {
    if (done || stopping) return;
    if (!recorder) return release();
    stopping = true;
    rec.disabled = true;
    rec.textContent = uk ? "Завершення…" : "Finishing…";
    timerId = setTimeout(fail, 15000);
    try {
      if (recorder.state !== "inactive") recorder.stop();
      stopTracks();
    } catch { fail(); }
  }
  function background() {
    if (document.hidden) finish();
  }
  function panelChanged() {
    if (!composer.open) finish();
  }
  function holdPost(event) {
    event.preventDefault();
    event.stopImmediatePropagation();
    showToast(uk ? "Спочатку завершіть запис відео." : "Finish recording before posting.");
  }
  function release() {
    if (done) return;
    done = true;
    window.removeEventListener("pagehide", release);
    document.removeEventListener("visibilitychange", background);
    form.removeEventListener("submit", holdPost, true);
    form.removeEventListener("reset", release);
    composer?.removeEventListener("toggle", panelChanged);
    clearTimeout(timerId);
    stopTracks();
    if (video) video.srcObject = null;
    wrap?.remove();
    delete rec.dataset.recording;
    delete rec._stop;
    rec.textContent = label;
    rec.disabled = false;
  }
  function fail() {
    if (done) return;
    release();
    showToast(uk ? "Не вдалося записати відео. Перевірте доступ до камери й мікрофона." :
      "Recording failed. Check camera and microphone access.");
  }
  rec.dataset.recording = "pending";
  rec.disabled = true;
  window.addEventListener("pagehide", release);
  document.addEventListener("visibilitychange", background);
  form.addEventListener("submit", holdPost, true);
  form.addEventListener("reset", release);
  composer?.addEventListener("toggle", panelChanged);
  try {
    stream = await navigator.mediaDevices.getUserMedia({video:true, audio:true});
    if (done || !rec.isConnected || document.hidden) {
      stream.getTracks().forEach(track => track.stop());
      release();
      return;
    }
    for (const track of stream.getTracks()) {
      if (track.readyState === "ended") return fail();
      track.addEventListener("ended", finish);
    }
    video = document.createElement("video");
    video.autoplay = video.muted = video.playsInline = true;
    video.srcObject = stream;
    video.style.cssText = "width:100%;max-height:280px;border-radius:12px;background:#000";

    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    let currentFilter = "none", green = false, text = "";
    const bar = window.OrysaFilters ? OrysaFilters.picker(n => { currentFilter = n; OrysaFilters.apply(video, n); }) : null;

    const controls = document.createElement("div");
    controls.style.cssText = "display:flex;gap:.4rem;flex-wrap:wrap;margin:.4rem 0;font-size:.85rem";
    const timer = document.createElement("span");
    timer.textContent = "0:00";
    const greenBtn = document.createElement("button");
    greenBtn.type="button"; greenBtn.className="chip"; greenBtn.textContent=uk ? "Зелений екран" : "Green screen";
    greenBtn.onclick = () => { green = !green; greenBtn.classList.toggle("selected", green); };
    const textIn = document.createElement("input");
    textIn.placeholder = uk ? "Текст на відео…" : "Video caption…"; textIn.style.cssText="flex:1;min-width:120px;padding:.3rem;border-radius:8px;border:1px solid var(--border)";
    textIn.oninput = () => text = textIn.value;
    const bgInput = document.createElement("input");
    bgInput.type = "file";
    bgInput.accept = "image/png,image/jpeg,image/webp";
    bgInput.hidden = true;
    const bgBtn = document.createElement("button");
    bgBtn.type = "button";
    bgBtn.className = "chip";
    bgBtn.textContent = uk ? "Фон" : "Background";
    bgBtn.onclick = () => bgInput.click();
    bgInput.onchange = async () => {
      const file = bgInput.files[0];
      if (!file) return;
      const url = URL.createObjectURL(file);
      try {
        const image = new Image();
        image.src = url;
        await image.decode();
        if (done || file !== bgInput.files[0]) return;
        const tmp = document.createElement("canvas");
        tmp.width = canvas.width;
        tmp.height = canvas.height;
        const background = tmp.getContext("2d");
        background.drawImage(image, 0, 0, tmp.width, tmp.height);
        bgData = background.getImageData(0, 0, tmp.width, tmp.height).data;
        if (!green) greenBtn.click();
      } catch { if (!done) showToast(uk ? "Не вдалося відкрити фон" : "Cannot open background"); }
      finally { URL.revokeObjectURL(url); }
    };
    let bgData;
    controls.append(timer, greenBtn, bgBtn, bgInput, textIn);

    wrap = document.createElement("div");
    wrap.style.cssText = "margin:.5rem 0";
    wrap.append(video, controls);
    if (bar) wrap.append(bar);
    rec.parentElement.insertBefore(wrap, rec.nextSibling);

    rec.dataset.recording = "1";
    rec.textContent = uk ? "Зупинити" : "Stop";
    await video.play();
    if (done) return;
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const startT = Date.now();
    const draw = () => {
      if (done || stopping) return;
      const t = (Date.now() - startT) / 1000;
      timer.textContent = Math.floor(t/60) + ":" + String(Math.floor(t%60)).padStart(2,"0");
      ctx.filter = (window.OrysaFilters && OrysaFilters.FILTERS[currentFilter]) || "none";
      // Draw video first
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      if (green) {
        const frame = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const d = frame.data;
        for (let i = 0; i < d.length; i += 4) {
          const r = d[i], g = d[i+1], b = d[i+2];
          // Green screen: high G, low R/B
          if (g > 80 && g > r * 1.4 && g > b * 1.4) {
            if (bgData) {
              d[i] = bgData[i]; d[i+1] = bgData[i+1]; d[i+2] = bgData[i+2];
            } else {
              d[i] = d[i+1] = d[i+2] = 0; // transparent-ish black if no bg
            }
          }
        }
        ctx.putImageData(frame, 0, 0);
      }

      if (text) {
        ctx.filter = "none";
        ctx.fillStyle = "#fff";
        ctx.font = "bold 28px sans-serif";
        ctx.textAlign = "center";
        ctx.strokeStyle = "#000";
        ctx.lineWidth = 3;
        ctx.strokeText(text, canvas.width/2, canvas.height - 40);
        ctx.fillText(text, canvas.width/2, canvas.height - 40);
      }
      frameId = requestAnimationFrame(() => { try { draw(); } catch { fail(); } });
    };
    draw();
    canvasStream = canvas.captureStream(30);
    stream.getAudioTracks().forEach(track => canvasStream.addTrack(track));
    recorder = new MediaRecorder(canvasStream);
    const chunks = [];
    recorder.ondataavailable = ev => { if (ev.data.size) chunks.push(ev.data); };
    recorder.onerror = fail;
    recorder.onstop = () => {
      if (done) return;
      try {
        if (!chunks.length || !input.isConnected) return fail();
        if (input.files?.[0] !== original) {
          release();
          showToast(uk ? "Залишено вибраний файл замість запису." : "Kept your selected file instead of the recording.");
          return;
        }
        const type = (chunks[0].type || recorder.mimeType).split(";")[0];
        if (!["video/mp4", "video/webm"].includes(type)) return fail();
        const dt = new DataTransfer();
        dt.items.add(new File(chunks, "recording." + type.split("/")[1], {type}));
        input.files = dt.files;
        release();
        input.dispatchEvent(new Event("change", {bubbles:true}));
      } catch { fail(); }
    };
    recorder.start();
    rec.disabled = false;
    rec._stop = finish;
  } catch { fail(); }
});
