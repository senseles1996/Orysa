// A dedicated entry point. Never display a browser prompt without a tap.
(() => {
  const byId = id => document.getElementById(id);
  const uk = document.documentElement.lang === "uk";
  const t = (a, b) => uk ? a : b;
  const url = new URL("/install", location.origin).href;
  const ua = navigator.userAgent;
  const native = /\bOrysa(?:IOS|Android)\/\d+/.test(ua);
  const iphone = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  const standalone = matchMedia("(display-mode: standalone)");
  const inApp = () => native || navigator.standalone || standalone.matches;
  const guide = byId("guide"), choice = byId("choice"), prompt = byId("prompt");
  const open = byId("open"), notice = byId("notice"), tag = byId("tag");
  const initialTag = tag.textContent;
  let deferred, installed = false;
  function showPlatform(platform) {
    for (const button of choice.children) {
      const key = button.getAttribute("aria-controls");
      button.setAttribute("aria-pressed", String(key === platform));
      byId(key).hidden = key !== platform;
    }
  }
  for (const button of choice.children) {
    button.addEventListener("click", () => showPlatform(button.getAttribute("aria-controls")));
  }
  showPlatform(/Android/.test(ua) ? "android" : "ios");
  choice.hidden = false;
  function update() {
    const added = installed || inApp();
    guide.hidden = added;
    tag.textContent = added ? t("Orysa вже на пристрої", "Orysa is on this device") : initialTag;
    prompt.hidden = added || !deferred;
    open.classList.toggle("primary", prompt.hidden);
    byId("scan").hidden = iphone || /Android/.test(ua) || native ||
      location.origin !== "https://orysa-production.up.railway.app";
  }
  window.addEventListener("beforeinstallprompt", e => {
    if (inApp() || installed) return;
    e.preventDefault();
    deferred = e;
    update();
  });
  window.addEventListener("appinstalled", () => {
    installed = true;
    deferred = null;
    notice.textContent = t("Встановлено", "Installed");
    update();
  });
  standalone.addEventListener?.("change", update);
  window.addEventListener("pageshow", update);
  prompt.addEventListener("click", async () => {
    if (!deferred || inApp()) return;
    const request = deferred;
    deferred = null;
    notice.textContent = "";
    update();
    try {
      await request.prompt();
      if ((await request.userChoice)?.outcome === "accepted" && !installed)
        notice.textContent = t("Додавання розпочато", "Installation started");
    } catch {
      notice.textContent = t("Скористайся меню браузера.", "Use your browser menu.");
    }
  });
  // Share only the public URL. An invite, fragment or query must never travel with it.
  const copy = byId("copy"), send = byId("send"), manual = byId("manual");
  async function copyLink() {
    try {
      await navigator.clipboard.writeText(url);
      manual.hidden = true;
      notice.textContent = t("Посилання скопійовано", "Link copied");
    } catch {
      manual.value = url;
      manual.hidden = false;
      manual.focus();
      manual.select();
      notice.textContent = t("Скопіюй виділене посилання", "Copy the selected link");
    }
  }
  copy.hidden = false;
  copy.addEventListener("click", copyLink);
  send.hidden = typeof navigator.share !== "function";
  send.addEventListener("click", async () => {
    notice.textContent = "";
    try { await navigator.share({title:"Orysa", url}); }
    catch (error) { if (error.name !== "AbortError") await copyLink(); }
  });
  if (!native && "serviceWorker" in navigator)
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  update();
})();
