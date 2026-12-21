// Optional MusicKit catalog picker. Communicate one chosen URL, never tokens or chat content.
(async () => {
  const host = document.querySelector(".apple-picker main");
  if (!host) return;
  const progress = host.querySelector("[role=status]");
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  const key = location.hash.slice(1);
  if (!/^[0-9a-f]{32}$/.test(key) || !window.BroadcastChannel) {
    progress.textContent = t("Відкрий пошук з чату Orysa.","Open search from your Orysa chat.");
    return;
  }
  history.replaceState(null,"",location.pathname);
  const channel = new BroadcastChannel("apple-song-"+key);
  const token = host.dataset.token;
  delete host.dataset.token;
  const failure = t("Apple Music недоступний. У чаті можна вставити посилання на пісню.",
                    "Apple Music is unavailable. You can paste a song link in chat.");
  progress.textContent = t("Завантажуємо MusicKit…","Loading MusicKit…");
  let music;
  try {
    await new Promise((resolve,reject) => {
      const script = document.createElement("script");
      script.src = "https://js-cdn.music.apple.com/musickit/v3/musickit.js";
      const timeout = setTimeout(reject,12000);
      script.onerror = reject;
      document.addEventListener("musickitloaded", () => {
        clearTimeout(timeout);
        resolve();
      },{once:true});
      document.head.append(script);
    });
    music = await MusicKit.configure({developerToken:token,app:{name:"Orysa",build:"1"}});
  } catch {
    progress.textContent = failure;
    return;
  }
  const account = document.createElement("button");
  const form = document.createElement("form");
  const input = document.createElement("input");
  input.type = "search";
  input.required = true;
  input.maxLength = 100;
  input.placeholder = t("Пісня або виконавець","Song or artist");
  input.setAttribute("aria-label",input.placeholder);
  const search = document.createElement("button");
  search.textContent = t("Знайти","Search");
  const results = document.createElement("section");
  form.append(input,search);
  host.append(account,form,results);
  function sync() {
    account.textContent = music.isAuthorized ? t("Від’єднати Apple Music","Disconnect Apple Music") :
      t("Підключити Apple Music","Connect Apple Music");
    progress.textContent = t("Обери трек, а потім підтвердь надсилання в чаті.",
      "Pick a track, then confirm in the chat.");
  }
  sync();
  account.onclick = async () => {
    account.disabled = true;
    try {
      if (music.isAuthorized) await music.unauthorize();
      else await music.authorize();
      results.replaceChildren();
      sync();
    } catch {
      progress.textContent = t("Не вдалося змінити підключення.","Could not change the connection.");
    } finally { account.disabled = false; }
  };
  form.onsubmit = async event => {
    event.preventDefault();
    if (!input.value.trim() || search.disabled) return;
    search.disabled = true;
    results.replaceChildren();
    progress.textContent = t("Шукаємо…","Searching…");
    try {
      const store = music.storefrontId || (document.documentElement.lang === "uk" ? "ua" : "us");
      const res = await music.api.music("/v1/catalog/"+encodeURIComponent(store)+"/search",
        {term:input.value.trim(),types:"songs",limit:10});
      for (const item of res.data.results.songs?.data || []) {
        const song = item.attributes;
        if (!song?.url) continue;
        const pick = document.createElement("button");
        pick.textContent = song.name+" · "+song.artistName;
        pick.onclick = () => {
          channel.postMessage(song.url);
          progress.textContent = t("Повернися до чату й підтвердь надсилання.","Return to chat to confirm.");
        };
        results.append(pick);
      }
      if (results.childElementCount) sync();
      else progress.textContent = t("Нічого не знайдено.","No results.");
    } catch { progress.textContent = failure; }
    finally { search.disabled = false; }
  };
  channel.onmessage = e => { if (e.data === "selected") window.close(); };
})();
