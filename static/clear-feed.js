// The signed-in home page keeps its native form, draft values and privacy checks.
(() => {
  const home = document.querySelector("main > .home-filters");
  const editor = document.querySelector(".feed-actions details.composer");
  if (!home || !editor || location.pathname !== "/") return;
  const uk = document.documentElement.lang === "uk";
  const localCopy = uk || document.documentElement.lang === "en";
  const label = (ua, en) => uk ? ua : en;
  const main = home.parentElement;
  const form = editor.querySelector(".composer-form");
  const controls = form.elements;
  const field = name => controls.namedItem(name);
  const upload = field("image"), alt = field("image_alt");
  const audience = field("audience"), mode = field("status"), when = field("publish_at");
  const duets = field("duets_allowed"), captions = field("captions");
  const more = form.querySelector(".composer-more");
  const submit = form.querySelector("button[type=submit]");
  const title = editor.querySelector(".composer-prompt");
  const publishText = submit.textContent;
  const body = field("body");
  const isVideo = () => {
    const file = upload.files?.[0];
    return Boolean(file && (file.type.startsWith("video/") || /\.(mp4|webm)$/i.test(file.name)));
  };
  if (uk) {
    home.setAttribute("aria-label", "Режим стрічки");
    home.querySelector('[href="/?feed=following"]').textContent = "Підписки";
    home.querySelector('[href="/?feed=all"]').textContent = "Нові";
    const live = main.querySelector('.home-links a[href="/live"]');
    if (live) live.lastChild.textContent = "Наживо";
  }
  const sections = main.querySelector(".feed-sections");
  sections.textContent = label("Ще", "More");
  sections.setAttribute("aria-label", label("Ще — студія та ефіри", "More — studio and live"));
  // Give posts a continuous first run before suggesting people or trends.
  const posts = main.querySelectorAll(":scope > article.post");
  if (posts.length > 1) {
    const extras = main.querySelectorAll(":scope > .hero-people, :scope > .h-rail-wrap");
    posts[Math.min(3, posts.length - 1)].after(...extras);
  }

  function replaceLabel(node, text) {
    const first = [...node.childNodes].find(child =>
      child.nodeType === Node.TEXT_NODE && child.textContent.trim());
    if (first) first.textContent = text;
  }
  const picker = upload.closest("label");
  if (localCopy) replaceLabel(picker, label("Фото чи відео", "Photo or video"));
  const prompt = editor.querySelector(".composer-hint");
  const idea = document.createElement("details");
  idea.className = "post-idea";
  const tip = document.createElement("summary");
  tip.textContent = label("Ідея дня", "Daily idea");
  prompt.textContent = prompt.textContent.split(/:\s*/).slice(1).join(": ").trim() || prompt.textContent;
  idea.append(tip, prompt);
  const poll = form.querySelector(".poll-composer");
  if (localCopy) poll.querySelector("summary").textContent = label("Опитування", "Poll");
  const pair = document.createElement("div");
  pair.className = "post-tools";
  poll.before(pair);
  pair.append(poll, idea);
  // Keep the audience visible even when timing is collapsed.
  const people = audience.closest("label");
  replaceLabel(people, label("Хто побачить", "Audience"));
  audience.options[0].textContent = label("Усі", "Everyone");
  audience.options[1].textContent = label("Близькі друзі", "Close friends");
  audience.setAttribute("aria-label", label("Хто побачить допис", "Audience for this post"));
  const timing = mode.closest("label");
  replaceLabel(timing, label("Коли опублікувати", "When to publish"));
  mode.options[0].textContent = label("Зараз", "Now");
  mode.options[1].textContent = label("Чернетка", "Draft");
  mode.options[2].textContent = label("За розкладом", "Schedule");
  const calendar = when.closest("label");
  replaceLabel(calendar, label("Місцевий час · до 30 днів", "Local time · within 30 days"));
  const timingLabel = more.querySelector("summary");
  form.querySelector(".composer-actions").prepend(people);
  const videoTools = document.createElement("details");
  videoTools.className = "post-video-tools";
  const videoTitle = document.createElement("summary");
  videoTitle.textContent = label("Субтитри та дуети", "Captions and duets");
  const permission = duets.closest("label");
  replaceLabel(permission, label(" Дозволити дуети", " Allow duets"));
  const transcript = captions.closest("label");
  replaceLabel(transcript, label("Субтитри", "Captions"));
  captions.placeholder = label("Текст мовлення у відео", "Spoken words in the video");
  videoTools.append(videoTitle, permission, transcript);
  pair.before(videoTools);
  form.querySelector(".attachment-preview").after(alt);
  if (localCopy) alt.placeholder = label("Опис фото для озвучення", "Describe the photo for screen readers");

  const summary = editor.querySelector("summary");
  function refresh() {
    const scheduled = mode.value === "scheduled", draft = mode.value === "draft";
    const video = isVideo();
    const photo = !video && upload.files.length > 0;
    alt.hidden = alt.disabled = !photo;
    videoTools.hidden = !video;
    captions.disabled = !video;
    calendar.hidden = when.disabled = !scheduled;
    when.required = scheduled;
    const localTime = scheduled && when.value ? " · " + when.value.replace("T", " ") : "";
    timingLabel.textContent = scheduled ? mode.selectedOptions[0].textContent + localTime :
      draft ? label("Чернетка", "Draft") : label("Час і чернетки", "Timing and drafts");
    submit.textContent = scheduled ? label("Запланувати", "Schedule") :
      draft ? label("Зберегти", "Save draft") : publishText;
    title.textContent = editor.open ? label("Новий допис", "New post")
      : (body.value.trim() || upload.files.length || field("poll_question").value.trim())
      ? label("Продовжити", "Resume") : label("Допис", "Post");
  }
  // An unchecked HTML checkbox is otherwise absent, which the server treats as consent.
  form.addEventListener("formdata", event => {
    if (isVideo()) event.formData.set("duets_allowed", duets.checked ? "1" : "0");
    if (mode.value === "scheduled" && when.value) {
      const date = new Date(when.value);
      if (Number.isFinite(date.getTime())) event.formData.set("publish_at", date.toISOString());
    }
  });
  when.addEventListener("invalid", () => { more.open = true; });
  editor.addEventListener("toggle", () => {
    refresh();
    if (editor.open && document.activeElement === summary) body.focus({preventScroll:true});
  });
  editor.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented || event.isComposing) return;
    const nested = event.target.closest("details");
    const panel = nested?.open ? nested : editor;
    panel.open = false;
    panel.querySelector("summary").focus();
  });
  form.addEventListener("change", refresh);
  form.addEventListener("reset", () => queueMicrotask(refresh));
  window.addEventListener("pageshow", refresh);
  refresh();
})();

// With autoplay off and no poster from the server, start on a still frame.
// bindVideoCover observes visibility and respects Save-Data and slow networks.
if (matchMedia("(prefers-reduced-motion: reduce)").matches && typeof bindVideoCover === "function") {
  document.querySelectorAll("main > article.post video.post-video:not([poster]):not([data-cover-at])")
    .forEach(video => bindVideoCover(video, Number(video.dataset.trimStart) || 0.001));
}
