// Експорт монтажу автора на пристрої: відео + фільтр + текст поверх
// записуються у вертикальний WebM без водяного знака. Нічого не
// надсилається на сервер; оригінал і монтаж лишаються у автора.
(function () {
  "use strict";
  var T = document.documentElement.lang === "uk" ? {
    cover: "Обкладинка", sec: "с", coverMark: "Вибрати кадр", coverShow: "Показати", coverSave: "↓ PNG",
    coverHint: "Виберіть кадр або введіть час і натисніть «Показати». Збережіть монтаж, щоб змінити обкладинку в стрічці. За економії трафіку залишається стандартна обкладинка. PNG містить кадр оригіналу.",
    coverRange: "Введіть час від нуля до кінця відео з точністю до десятої секунди.",
    coverError: "Не вдалося зберегти кадр.",
    markStart: "Почати тут", markEnd: "Завершити тут", cancel: "Скасувати",
    trimHint: "Виберіть кадр у відео. Кінець 0 означає до кінця відео.",
    badTrim: "Перевірте межі. Початок має бути у відео, а кінець — пізніше або 0.",
    cancelled: "Експорт скасовано.",
    importFile: "Імпорт SRT / VTT", apply: "Додати", replace: "Замінити текст",
    invalidFile: "Перевірте формат SRT або VTT, таймкоди й кодування UTF-8.",
    tooLong: "Межі імпорту — 256 КБ, 4000 символів після перетворення та час до 99:59.",
    rounded: "Час округлено до секунд. Мінімальна тривалість репліки — одна секунда.",
    review: "Перевірте текст і час. Щоб опублікувати зміни, збережіть монтаж.",
    jump: "Перейти до репліки", outside: "За межами відео",
    preview: "Перегляд субтитрів на оригіналі", time: "Час ",
    clip: "↓ VTT монтажу", original: "↓ VTT оригіналу", emptyClip: "У вибраному фрагменті немає субтитрів.",
    download: "Завантажити субтитри VTT", full: "Для таймкоду бракує місця в полі.",
    unreadable: "Відео не відтворюється. Субтитри можна редагувати й завантажувати.",
    ignored: "Текст до першого таймкоду не потрапить у субтитри.",
    hint: "Виберіть рядок і натисніть «Час», щоб задати його початок на оригіналі.",
    noExport: "Цей браузер не вміє експортувати відео.",
    noRecord: "Цей браузер не підтримує запис відео.",
    done: "Відео експортовано без водяного знака ✓",
    exporting: "Експорт триває. Залишайтеся на цій вкладці.",
    interrupted: "Експорт перервано. Файл не збережено. Повторіть експорт і тримайте вкладку відкритою.",
    playFailed: "Не вдалося відтворити відео для експорту.",
  } : {
    cover: "Cover", sec: "s", coverMark: "Pick frame", coverShow: "Show", coverSave: "↓ PNG",
    coverHint: "Pick a frame or enter a time and press Show. Save the edit to change the feed cover. Data Saver keeps the default cover. PNG uses the original frame.",
    coverRange: "Enter a time before the end of the video in tenths of a second.",
    coverError: "Could not save the frame.",
    markStart: "Start here", markEnd: "End here", cancel: "Cancel",
    trimHint: "Select a frame in the video. End 0 means the end of the video.",
    badTrim: "Start must be within the video. End must be later or 0.",
    cancelled: "Export cancelled.",
    importFile: "Import SRT / VTT", apply: "Add", replace: "Replace text",
    invalidFile: "Check the SRT or VTT format, timestamps and UTF-8 encoding.",
    tooLong: "Import limits are 256 KB, 4000 converted characters and a maximum time of 99:59.",
    rounded: "Times rounded to whole seconds. Each cue lasts at least one second.",
    review: "Check the text and timing. Save the edit to publish your changes.",
    jump: "Jump to caption", outside: "Outside the video",
    preview: "Caption preview on original video", time: "Time ",
    clip: "↓ Edited VTT", original: "↓ Original VTT", emptyClip: "No captions in the selected clip.",
    download: "Download VTT captions", full: "Not enough space for a timestamp.",
    unreadable: "Video unavailable. You can still edit and download captions.",
    ignored: "Text before the first timestamp will be omitted.",
    hint: "Select a line and press Time to set its start on the original video.",
    noExport: "This browser cannot export video.",
    noRecord: "This browser does not support video recording.",
    done: "Video exported without a watermark ✓",
    exporting: "Exporting. Keep this tab visible.",
    interrupted: "Export interrupted. No file saved. Try again and keep this tab visible.",
    playFailed: "Could not play the video for export.",
  };
  // The server uses "image" for both plain text and photos. Keep the
  // original inputs in the form so a save preserves earlier edit graphs.
  const uk = document.documentElement.lang === "uk";
  function addStudioActions() {
    const heading = document.querySelector("main > h1");
    if (!heading || location.pathname !== "/studio") return;
    const main = heading.parentElement;
    const actions = document.createElement("nav");
    actions.className = "studio-actions";
    actions.setAttribute("aria-label", uk ? "Дії автора" : "Creator actions");
    const create = document.createElement("a");
    create.className = "btn btn-primary";
    create.href = "/#compose";
    create.textContent = uk ? "Створити допис" : "Create post";
    const drafts = document.createElement("a");
    drafts.href = "/drafts";
    drafts.textContent = uk ? "Чернетки" : "Drafts";
    actions.append(create, drafts);

    // The server can also render community templates before the empty hint.
    const empty = main.querySelector(':scope > p:not(.muted):has(+ script[src*="studio-export.js"])');
    if (empty && !main.querySelector('form[action^="/studio/edit/"]')) {
      const start = document.createElement("div");
      start.className = "studio-start";
      const title = document.createElement("h2");
      title.textContent = uk ? "Перший допис" : "Your first post";
      const hint = document.createElement("p");
      hint.textContent = uk
        ? "Додайте фото, відео або текст. У меню «Ще можливості» можна зберегти чернетку."
        : "Add a photo, video or text. You can save a draft under More features.";
      start.append(title, hint, actions);
      empty.remove();
      heading.after(start);
    } else {
      heading.after(actions);
    }
  }
  addStudioActions();
  const states = uk
    ? {published: "Опубліковано", draft: "Чернетка", scheduled: "Заплановано"}
    : {published: "Published", draft: "Draft", scheduled: "Scheduled"};
  for (const form of document.querySelectorAll('form[action^="/studio/edit/"]')) {
    const card = form.closest("section.card");
    const meta = card?.querySelector("p:first-child");
    const id = form.getAttribute("action").match(/^\/studio\/edit\/(\d+)$/)?.[1];
    // Only enhance known metadata. Never infer a type from user content.
    const type = meta?.textContent.match(/^\s*#\d+\s*·\s*(published|scheduled|draft)\s*·\s*(image|video)\s*·/);
    if (!type || !id) continue;
    const [, status, kind] = type;
    const video = kind === "video";
    const title = video ? (uk ? "Відео" : "Video") : (uk ? "Допис" : "Post");
    card.classList.add("studio-entry");
    for (const node of meta.childNodes) {
      if (node.nodeType === Node.TEXT_NODE && node.textContent.includes(status)) {
        node.textContent = " · " + title + " · " + states[status] + " · ";
      }
    }
    const link = document.createElement("a");
    link.className = "studio-destination";
    link.href = status === "published" ? "/posts/" + id + "/comments" : "/drafts";
    link.textContent = status === "published"
      ? (uk ? "Коментарі" : "Comments") : (uk ? "До чернеток" : "Open drafts");
    link.setAttribute("aria-label", link.textContent + " · " + title + " #" + id);
    form.before(link);
    if (video) continue;
    const settings = document.createElement("details");
    settings.className = "studio-settings";
    const summary = document.createElement("summary");
    summary.textContent = uk ? "Налаштування й шаблони" : "Settings and templates";
    settings.append(summary);
    form.before(settings);
    settings.append(form);
    const apply = card.querySelector('form[action^="/studio/template/apply/"]');
    if (apply) settings.append(apply);
    for (const field of ["trim_start", "trim_end", "cover_at", "speed", "captions",
                         "captions_en", "overlay_pos", "avatar_overlay", "text_overlay"]) {
      const row = form.elements.namedItem(field)?.closest("label");
      if (row) row.hidden = true;
    }
    const hint = document.createElement("p");
    hint.className = "muted";
    hint.textContent = uk ? "Фільтр зберігається для відеошаблону. Вигляд допису не зміниться."
      : "The filter is saved for video templates. This post will look the same.";
    form.elements.namedItem("filter")?.closest("label")?.before(hint);
  }

  // Match captions_to_vtt, including continuations and implicit cue ends.
  function captionCues(value) {
    const cues = [], plain = [];
    for (const raw of value.split(/\r?\n/)) {
      const line = raw.trim().replaceAll("-->", "->");
      if (!line) continue;
      const m = line.match(/^\[(\d{1,2}):([0-5]\d)(?:\s*-\s*(\d{1,2}):([0-5]\d))?\]\s*(.*)$/);
      if (m) {
        cues.push({start: m[1] * 60 + Number(m[2]),
          end: m[3] ? m[3] * 60 + Number(m[4]) : 0, text: m[5]});
      } else if (cues.length) {
        cues[cues.length - 1].text += "\n" + line;
      } else plain.push(line);
    }
    if (!cues.length && plain.length) return {cues: [{start: 0, end: 600, text: plain.join("\n")}], ignored: false};
    cues.sort((a, b) => a.start - b.start);
    cues.forEach((cue, i) => {
      if (cue.end <= cue.start) {
        cue.end = cues[i + 1] ? Math.max(cue.start + 1, cues[i + 1].start) : cue.start + 4;
      }
    });
    return {cues, ignored: plain.length > 0};
  }

  const pad = n => String(n).padStart(2, "0");
  const clock = n => pad(Math.floor(n / 60)) + ":" + pad(Math.floor(n % 60));
  function stamp(ms) {
    const seconds = Math.floor(ms / 1000);
    return pad(Math.floor(seconds / 3600)) + ":" + clock(seconds % 3600) +
      "." + String(ms % 1000).padStart(3, "0");
  }

  // Import plain SRT/WebVTT cues into the studio's whole-second format.
  function parseSubtitleFile(source, limit) {
    const blocks = source.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").trim().split(/\n(?:[ \t]*\n)+/);
    const vtt = /^WEBVTT(?:[ \t]|$)/.test(blocks[0].split("\n", 1)[0]);
    if (vtt && blocks.shift().includes("-->")) throw new Error(T.invalidFile);
    const seconds = token => {
      const match = token.match(/^(?:(\d{2,}):)?([0-5]\d):([0-5]\d)[.,](\d{3})$/);
      if (!match) throw new Error(T.invalidFile);
      return Number(match[1] || 0) * 3600 + Number(match[2]) * 60 + Number(match[3]) + Number(match[4]) / 1000;
    };
    const cues = [];
    let rounded = false;
    for (const block of blocks) {
      if (vtt && /^(NOTE(?:[ \t]|$)|STYLE$|REGION$)/.test(block.split("\n", 1)[0])) continue;
      const lines = block.split("\n").map(line => line.trim());
      if (!lines[0].includes("-->") && (vtt || /^\d+$/.test(lines[0]))) lines.shift();
      const timing = lines.shift()?.match(/^(\S+)[ \t]+-->[ \t]+(\S+)(?:[ \t]+.*)?$/);
      if (!timing || !lines.length || lines.some((line, i) =>
          !line || line.includes("-->") || (i && /^\[\d{1,2}:[0-5]\d/.test(line)))) {
        throw new Error(T.invalidFile);
      }
      const start = seconds(timing[1]), end = seconds(timing[2]);
      if (end <= start) throw new Error(T.invalidFile);
      const from = Math.round(start), to = Math.max(from + 1, Math.round(end));
      if (to >= 6000) throw new Error(T.tooLong);
      rounded ||= start !== from || end !== to;
      cues.push("[" + clock(from) + "-" + clock(to) + "] " + lines.join("\n"));
    }
    const text = cues.join("\n");
    if (!text || /[\0\v\f\u001c-\u001e\u0085\u2028\u2029]/.test(text)) throw new Error(T.invalidFile);
    if (text.length > limit) throw new Error(T.tooLong);
    return {text, rounded};
  }

  function setupTrim(video, form, panel) {
    const strip = document.createElement("div");
    strip.className = "studio-trim";
    const markers = [];
    for (const [name, label] of [["trim_start", T.markStart], ["trim_end", T.markEnd]]) {
      const field = form.elements[name];
      const column = document.createElement("div");
      const mark = document.createElement("button");
      mark.type = "button";
      mark.textContent = label;
      mark.addEventListener("click", () => {
        video.pause();
        field.value = video.currentTime.toFixed(1);
        field.dispatchEvent(new Event("input", {bubbles: true}));
      });
      column.append(field.closest("label"), mark);
      strip.append(column);
      markers.push(mark);
    }
    const hint = document.createElement("small");
    hint.textContent = T.trimHint;
    panel.append(strip, hint);
    function sync() {
      for (const mark of markers)
        mark.disabled = !!video.error || !video.controls || video.readyState < 1 || video.currentTime > 3600;
    }
    for (const event of ["loadedmetadata", "timeupdate", "emptied", "error", "controlschange"])
      video.addEventListener(event, sync);
    sync();
  }

  function setupCover(video, form, panel) {
    const field = form.elements.cover_at;
    const details = document.createElement("details");
    details.className = "studio-cover";
    const summary = document.createElement("summary");
    const tools = document.createElement("div");
    const note = document.createElement("small");
    note.setAttribute("role", "status");
    note.textContent = T.coverHint;
    function action(text, handler) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = text;
      button.addEventListener("click", handler);
      tools.append(button);
      return button;
    }
    const mark = action(T.coverMark, () => {
      video.pause();
      // Rounding the last frame up to duration would seek past the video.
      const last = Math.max(0, (Math.ceil(video.duration * 10) - 1) / 10);
      field.value = Math.min(video.currentTime, last).toFixed(1);
      field.dispatchEvent(new Event("input", {bubbles: true}));
      video.currentTime = field.valueAsNumber;
    });
    const show = action(T.coverShow, () => {
      video.pause();
      video.currentTime = field.valueAsNumber;
    });
    let saving = false;
    const save = action(T.coverSave, () => {
      if (!atCover()) return;
      const canvas = document.createElement("canvas");
      const scale = Math.min(1, 3840 / Math.max(video.videoWidth, video.videoHeight));
      canvas.width = Math.round(video.videoWidth * scale);
      canvas.height = Math.round(video.videoHeight * scale);
      saving = true;
      sync();
      function done(blob) {
        saving = false;
        sync();
        if (!blob) { note.textContent = T.coverError; return; }
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "orysa-cover.png";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 4000);
      }
      try {
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(done, "image/png");
      } catch { done(null); }
    });
    function atCover() {
      return video.paused && !video.seeking && video.readyState >= 2 &&
        Math.abs(video.currentTime - field.valueAsNumber) < 0.001;
    }
    function sync() {
      const ready = video.controls && !video.error && Number.isFinite(video.duration);
      const valid = field.validity.valid && field.valueAsNumber < video.duration;
      mark.disabled = !ready || video.currentTime > 3600 || video.seeking;
      show.disabled = !ready || !valid;
      save.disabled = saving || show.disabled || !atCover();
      const title = T.cover + (field.value ? " · " + field.value + " " + T.sec : "");
      if (summary.textContent !== title) summary.textContent = title;
    }
    field.addEventListener("input", () => {
      sync();
      note.textContent = !mark.disabled && show.disabled ? T.coverRange : T.coverHint;
    });
    for (const event of ["loadeddata", "durationchange", "emptied", "error", "controlschange",
                         "seeking", "seeked", "timeupdate", "pause", "play"]) {
      video.addEventListener(event, sync);
    }
    field.addEventListener("invalid", () => { details.open = true; });
    details.append(summary, field.closest("label"), tools, note);
    panel.append(details);
    sync();
  }

  function setupCueList(video, panel) {
    const menu = document.createElement("details");
    menu.className = "studio-cues";
    const summary = document.createElement("summary");
    const list = document.createElement("div");
    menu.append(summary, list);
    panel.append(menu);
    let cues = [], rows = [], second = -1;
    function update() {
      if (!menu.open || menu.hidden) return;
      // Studio timestamps are whole seconds. Avoid rewriting on every timeupdate.
      const now = Math.floor(video.currentTime);
      if (now === second) return;
      second = now;
      rows.forEach((button, index) => {
        const cue = cues[index];
        if (cue.start <= now && now < cue.end) button.setAttribute("aria-current", "time");
        else button.removeAttribute("aria-current");
      });
    }
    function availability() {
      rows.forEach((button, index) => {
        const outside = cues[index].start >= video.duration;
        button.disabled = outside || !video.controls || !!video.error || video.readyState < 1;
        button.title = outside ? T.outside : "";
      });
    }
    function render() {
      if (!menu.open || menu.hidden) return;
      rows = cues.map(cue => {
        const button = document.createElement("button");
        button.type = "button";
        const time = document.createElement("span");
        time.textContent = clock(cue.start);
        const line = document.createElement("span");
        line.dir = "auto";
        line.textContent = cue.text;
        button.append(time, line);
        button.addEventListener("click", () => {
          if (!video.controls || button.disabled) return;
          video.pause();
          video.currentTime = cue.start;
          video.scrollIntoView({block: "nearest", behavior: "instant"});
          update();
        });
        return button;
      });
      list.replaceChildren(...rows);
      second = -1;
      availability();
      update();
    }
    menu.addEventListener("toggle", render);
    for (const event of ["timeupdate", "seeked"]) video.addEventListener(event, update);
    for (const event of ["loadedmetadata", "durationchange", "controlschange", "emptied", "error"])
      video.addEventListener(event, availability);
    return (next, language) => {
      cues = next;
      rows = [];
      list.replaceChildren();
      menu.hidden = !cues.length;
      summary.textContent = T.jump + " · " + language + " (" + cues.length + ")";
      render();
    };
  }

  function setupCaptions(video) {
    const form = video.closest(".card")?.querySelector('form[action^="/studio/edit/"]');
    if (!form || !form.elements.captions || !form.elements.captions_en) return;
    const fields = [form.elements.captions, form.elements.captions_en];
    const panel = document.createElement("div");
    panel.className = "caption-panel";
    fields[0].closest("label").before(panel);
    video.controls = true;
    video.removeAttribute("aria-hidden");
    video.setAttribute("aria-label", T.preview);
    panel.append(video);
    const showCues = setupCueList(video, panel);
    setupTrim(video, form, panel);
    setupCover(video, form, panel);
    const bar = document.createElement("div");
    bar.className = "caption-bar";
    panel.append(bar);
    function action(label, handler) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = label;
      btn.addEventListener("click", handler);
      bar.append(btn);
      return btn;
    }
    let active = 0, cues = [];
    const track = window.VTTCue && video.addTextTrack("captions", T.preview);
    const tabs = fields.map((field, i) => {
      field.addEventListener("focus", () => select(i));
      field.addEventListener("input", () => select(i));
      return action(i ? "EN" : "UA", () => select(i));
    });
    const insert = action("", () => {
      const field = fields[active];
      const pos = field.selectionStart;
      const start = field.value.slice(0, pos).lastIndexOf("\n") + 1;
      const line = field.value.slice(start).split("\n", 1)[0];
      const prefix = line.match(/^\s*\[\d{1,2}:[0-5]\d(\s*-\s*\d{1,2}:[0-5]\d)?\]\s*/);
      const end = start + (prefix ? prefix[0].length : 0);
      const value = "[" + clock(video.currentTime) + (prefix?.[1] || "") + "] ";
      if (field.value.length + value.length - (end - start) > field.maxLength) {
        note.textContent = T.full;
        return;
      }
      video.pause();
      field.setRangeText(value, start, end, "end");
      field.focus();
      field.dispatchEvent(new Event("input", {bubbles: true}));
    });
    const picker = document.createElement("input");
    picker.type = "file";
    picker.accept = ".vtt,.srt";
    picker.hidden = true;
    const load = action(T.importFile, () => picker.click());
    video.addEventListener("controlschange", () => { load.disabled = !video.controls; });
    const review = document.createElement("dialog");
    review.className = "caption-review";
    review.setAttribute("aria-label", T.importFile);
    const heading = document.createElement("strong");
    const message = document.createElement("p");
    const preview = document.createElement("pre");
    preview.tabIndex = 0;
    preview.dir = "auto";
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "btn btn-secondary";
    cancel.textContent = T.cancel;
    cancel.autofocus = true;
    cancel.addEventListener("click", () => review.close());
    const apply = document.createElement("button");
    apply.type = "button";
    apply.className = "btn btn-primary";
    const actions = document.createElement("div");
    actions.append(cancel, apply);
    review.append(heading, message, preview, actions);
    panel.append(picker, review);
    let target;
    review.addEventListener("close", () => { if (!review.open) preview.textContent = ""; });
    picker.addEventListener("change", async () => {
      const file = picker.files[0];
      picker.value = "";
      if (!file || !video.controls) return;
      target = fields[active];
      video.pause();
      select(active);
      load.disabled = true;
      try {
        if (file.size > 256 * 1024) throw new Error(T.tooLong);
        const source = new TextDecoder("utf-8", {fatal:true}).decode(await file.arrayBuffer());
        const result = parseSubtitleFile(source, target.maxLength);
        heading.textContent = T.importFile + " · " + (target === fields[0] ? "UA" : "EN");
        preview.textContent = result.text;
        message.textContent = (result.rounded ? T.rounded + " " : "") + T.review;
        apply.textContent = target.value ? T.replace : T.apply;
        review.showModal();
      } catch (error) {
        note.textContent = error.message === T.tooLong ? T.tooLong : T.invalidFile;
      } finally {
        load.disabled = !video.controls;
      }
    });
    apply.addEventListener("click", () => {
      target.value = preview.textContent;
      review.close();
      target.dispatchEvent(new Event("input", {bubbles: true}));
      target.focus();
    });
    const {trim_start, trim_end, speed} = form.elements;
    function download(edited) {
      const start = edited ? Number(trim_start.value) : 0;
      const end = edited ? Math.min(Number(trim_end.value) || Infinity, video.duration) : Infinity;
      const rate = edited ? Number(speed.value) : 1;
      if (edited && (!Number.isFinite(video.duration) || video.error)) {
        note.textContent = T.unreadable;
        return;
      }
      if (edited && (!trim_start.validity.valid || !trim_end.validity.valid || end <= start || !(rate > 0))) {
        note.textContent = T.badTrim;
        return;
      }
      const lines = ["WEBVTT", ""];
      const timeline = t => Math.round((t - start) * 1000 / rate);
      for (const c of cues) {
        const from = timeline(Math.max(c.start, start)), to = timeline(Math.min(c.end, end));
        if (to > from) lines.push(stamp(from) + " --> " + stamp(to), c.text, "");
      }
      if (lines.length === 2) {
        note.textContent = T.emptyClip;
        return;
      }
      const url = URL.createObjectURL(new Blob([lines.join("\n")], {type: "text/vtt;charset=utf-8"}));
      const link = document.createElement("a");
      link.href = url;
      link.download = "orysa-" + (active ? "en" : "uk") + (edited ? "-clip.vtt" : ".vtt");
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    }
    const clip = action(T.clip, () => download(true));
    const save = action("↓ VTT", () => download(false));
    function syncDownloads() {
      clip.disabled = save.disabled || !Number.isFinite(video.duration) || !!video.error;
      clip.hidden = !Number(trim_start.value) && !Number(trim_end.value) && Number(speed.value) === 1;
      save.textContent = clip.hidden ? "↓ VTT" : T.original;
      save.setAttribute("aria-label", clip.hidden ? T.download : T.original);
      if ([T.emptyClip, T.badTrim].includes(note.textContent)) note.textContent = T.hint;
    }
    for (const field of [trim_start, trim_end, speed]) field.addEventListener("input", syncDownloads);
    const note = document.createElement("small");
    note.setAttribute("role", "status");
    panel.append(note);
    function select(i) {
      active = i;
      tabs.forEach((tab, j) => tab.setAttribute("aria-pressed", String(i === j)));
      const result = captionCues(fields[i].value);
      cues = result.cues;
      showCues(cues, i ? "EN" : "UA");
      save.disabled = !cues.length;
      syncDownloads();
      note.textContent = video.error ? T.unreadable : (result.ignored ? T.ignored : T.hint);
      if (track) {
        track.mode = "showing";
        while (track.cues.length) track.removeCue(track.cues[0]);
        // Chromium can retain the previous cue on an exact paused seek.
        // Separate adjacent preview cues by 1 ms without changing either VTT export.
        const starts = new Set(cues.map(c => c.start));
        for (const c of cues) {
          const end = starts.has(c.end) ? c.end - .001 : c.end;
          track.addCue(new VTTCue(c.start, end, c.text));
        }
      }
    }
    function sync() {
      insert.textContent = T.time + clock(video.currentTime);
      insert.disabled = !!video.error || !video.controls || video.readyState < 1 || video.currentTime >= 6000;
    }
    for (const event of ["loadedmetadata", "timeupdate", "emptied", "controlschange"]) {
      video.addEventListener(event, sync);
    }
    video.addEventListener("error", () => { note.textContent = T.unreadable; sync(); });
    for (const event of ["durationchange", "emptied", "error"]) video.addEventListener(event, syncDownloads);
    select(0);
    sync();
  }

  var FILTERS = {
    none: "none",
    dawn: "sepia(0.35) saturate(1.25) hue-rotate(-8deg) brightness(1.05)",
    plum: "sepia(0.2) saturate(1.1) hue-rotate(18deg) brightness(0.96)",
    warm: "sepia(0.45) saturate(1.15) brightness(1.03)",
    mono: "grayscale(1) contrast(1.08)",
    soft: "contrast(0.94) saturate(0.9) brightness(1.06)",
    vivid: "saturate(1.45) contrast(1.08)",
    fade: "contrast(0.9) saturate(0.8) brightness(1.08)",
    night: "brightness(0.78) saturate(1.15) hue-rotate(14deg) contrast(1.06)"
  };
  document.querySelectorAll('select[name="filter"]').forEach(function (select) {
    var video = select.closest("section") && select.closest("section").querySelector("video");
    function preview() {
      if (!video) return;
      video.style.filter = FILTERS[select.value] || "none";
    }
    select.addEventListener("change", preview);
    preview();
  });
  document.querySelectorAll("[data-testid='studio-export']").forEach(
    function (button) {
      const box = button.closest(".studio-export");
      const video = box && box.querySelector(".studio-export-source");
      if (video) setupCaptions(video);
      function exporting(busy) {
        button.disabled = busy;
        video.controls = !busy;
        video.dispatchEvent(new Event("controlschange"));
      }
      button.addEventListener("click", function () {
        var status = box && box.querySelector("[data-export-status]");
        function say(text) { if (status) status.textContent = text; }
        if (!video || typeof MediaRecorder === "undefined" ||
            !document.createElement("canvas").captureStream) {
          say(T.noExport);
          return;
        }
        var mime = ["video/webm;codecs=vp8", "video/webm;codecs=vp9",
                    "video/webm", "video/mp4"].find(function (m) {
          return MediaRecorder.isTypeSupported(m);
        });
        if (!mime) { say(T.noRecord); return; }
        const form = video.closest("form");
        if (!form || !form.reportValidity()) return;
        const fields = form.elements;
        const trimStart = Number(fields.trim_start.value);
        const trimEnd = Number(fields.trim_end.value);
        if ((trimEnd && trimEnd <= trimStart) || trimStart >= video.duration) {
          say(T.badTrim);
          return;
        }
        if (video.error || video.readyState < 1) { say(T.unreadable); return; }
        const speed = Number(fields.speed.value);
        const text = fields.text_overlay.value;
        const filter = FILTERS[fields.filter.value] || "none";
        const original = {time: video.currentTime, rate: video.playbackRate, muted: video.muted};
        var out = document.createElement("canvas");
        out.width = 720; out.height = 1280;
        var ctx = out.getContext("2d", {alpha: false, willReadFrequently: true});
        var stream = out.captureStream(30);
        // Звук оригіналу, якщо браузер віддає його з відеоелемента.
        try {
          var vs = video.captureStream && video.captureStream();
          if (vs) vs.getAudioTracks().forEach(function (t) {
            stream.addTrack(t);
          });
        } catch (e) { /* експорт лишиться без звуку, чесно скажемо */ }
        const release = () => {
          for (const track of stream.getTracks()) track.stop();
          if (vs) for (const track of vs.getTracks()) track.stop();
        };
        let recorder;
        try {
          recorder = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: 3000000 });
        } catch (error) {
          release();
          say(T.noRecord);
          return;
        }
        let finished = false, frame;
        const cancel = document.createElement("button");
        cancel.type = "button";
        cancel.className = "btn btn-secondary studio-cancel";
        cancel.textContent = T.cancel;
        button.after(cancel);
        const fail = () => finish(T.playFailed);
        const interrupted = () => {
          if (recorder.state === "recording" && (document.hidden || (video.paused && !video.ended))) {
            finish(T.interrupted);
          }
        };
        function finish(message) {
          if (finished) return;
          finished = true;
          cancelAnimationFrame(frame);
          video.removeEventListener("error", fail);
          video.removeEventListener("pause", interrupted);
          document.removeEventListener("visibilitychange", interrupted);
          video.pause();
          if (recorder.state !== "inactive") recorder.stop();
          release();
          cancel.remove();
          video.muted = original.muted;
          video.playbackRate = original.rate;
          if (video.readyState >= 1) video.currentTime = original.time;
          exporting(false);
          say(message);
        }
        cancel.onclick = () => { finish(T.cancelled); button.focus(); };
        recorder.onerror = fail;
        video.addEventListener("error", fail);
        video.addEventListener("pause", interrupted);
        document.addEventListener("visibilitychange", interrupted);
        var chunks = [];
        recorder.ondataavailable = function (e) {
          if (e.data.size) chunks.push(e.data);
        };
        recorder.onstop = function () {
          if (finished) return;

          var blob = new Blob(chunks, { type: mime.split(";")[0] });
          if (blob.size < 16) { fail(); return; }
          var link = document.createElement("a");
          link.href = URL.createObjectURL(blob);
          link.download = mime.startsWith("video/mp4")
            ? "orysa-export.mp4" : "orysa-export.webm";
          link.click();
          setTimeout(function () { URL.revokeObjectURL(link.href); }, 4000);
          finish(T.done);
        };
        // Canvas capture runs in real time. A suspended animation loop can
        // silently drop the end of a clip while the source keeps playing.
        let lastDrawn = trimStart;
        function draw() {
          if (finished) return;
          const now = video.currentTime;
          if (document.hidden || (now - lastDrawn) / speed > 0.5) {
            finish(T.interrupted);
            return;
          }
          lastDrawn = now;
          ctx.fillStyle = "#12101A";
          ctx.fillRect(0, 0, 720, 1280);
          if (video.videoWidth) {
            var scale = Math.max(720 / video.videoWidth,
                                 1280 / video.videoHeight);
            var w = video.videoWidth * scale;
            var h = video.videoHeight * scale;
            ctx.filter = filter;
            try {
              ctx.drawImage(video, (720 - w) / 2, (1280 - h) / 2, w, h);
            } catch (e) { fail(); return; }
            ctx.filter = "none";
          }
          if (text) {
            ctx.font = "600 44px system-ui, sans-serif";
            ctx.textAlign = "center";
            ctx.shadowColor = "rgba(0,0,0,0.65)";
            ctx.shadowBlur = 12;
            ctx.fillStyle = "#FAF6F0";
            ctx.fillText(text, 360, 1180, 660);
            ctx.shadowBlur = 0;
          }
          var end = trimEnd > trimStart ? trimEnd
            : (isFinite(video.duration) ? video.duration : 0);
          if (!video.ended && (!end || video.currentTime < end)) {
            frame = requestAnimationFrame(draw);
          } else if (recorder.state === "recording") {
            recorder.stop();
          }
        }
        exporting(true);
        say(T.exporting);
        video.muted = false;
        video.playbackRate = speed;
        video.currentTime = trimStart;
        video.play().then(function () {
          if (finished) return;
          try { recorder.start(250); } catch (e) { fail(); return; }
          draw();
        }).catch(fail);
      });
    });
})();
