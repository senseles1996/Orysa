// Injected by the two disposable debug builds after their own /play has loaded.
// Only fixed, non-sensitive progress labels leave the web component.
(() => {
  "use strict";
  if (window.__orysaQA) return;
  window.__orysaQA = "start";
  const games = ["hockey", "tennis", "tower", "penalty", "puzzle", "race", "fleet",
    "detective", "sketch", "durak", "deberts", "sky", "catapult", "four", "duel", "pool"];
  const select = selector => document.querySelector(selector);
  const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
  const room = ".arena-room[open]";
  let step = "origin", game = "hall", broken = false;
  addEventListener("error", () => { broken = true; });
  addEventListener("unhandledrejection", () => { broken = true; });

  async function wait(label, test) {
    step = label;
    const end = performance.now() + 24000;
    while (performance.now() < end && !broken) {
      const value = test();
      if (value) return value;
      await delay(100);
    }
    throw Error();
  }
  function visible(el) {
    return el && el.getClientRects().length && getComputedStyle(el).visibility !== "hidden";
  }
  async function press(label, selector) {
    let scrolled;
    const button = await wait(label, () => {
      const el = Array.from(document.querySelectorAll(selector)).find(el => visible(el) && !el.disabled);
      if (!el) return false;
      if (scrolled !== el) {
        scrolled = el;
        el.scrollIntoView({block:"center", inline:"nearest", behavior:"auto"});
        return false;
      }
      const r = el.getBoundingClientRect();
      return el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) && el;
    });
    button.click();
  }
  async function run() {
    if (location.protocol !== "http:" || location.hostname !== "127.0.0.1" ||
        location.pathname !== "/play" || !/Orysa(Android|IOS)\/1/.test(navigator.userAgent)) throw Error();
    await wait("catalog", () => select("[data-practice-hall]") &&
      document.querySelectorAll(".ob-goal").length === games.length);
    for (game of games) {
      window.__orysaQA = "open:" + game;
      const direct = game === "sky" || game === "catapult";
      await press("menu", direct ? '[data-cat-play="' + game + '"]' : '[data-activity="' + game + '"]');
      if (game === "pool") {
        await wait("modes", () => document.querySelectorAll(".pool-mode").length === 5);
        await press("academy", ".pc-tabs button:last-child");
        await press("level", ".pc-level:first-child");
      }
      if (!["four", "duel", "catapult"].includes(game)) await press("solo", ".ob-solo");
      const arena = await wait("arena", () => select(room + '[data-solo="true"][data-game="' + game + '"]'));
      if (game === "hockey" || game === "tennis") {
        await wait("live", () => arena.dataset.connection === "live");
      }
      await wait("render", () => {
        const stage = arena.querySelector(".arena-stage, .arena-classic");
        return stage && stage.childElementCount && stage.clientWidth > 100 && stage.clientHeight > 60;
      });
      await delay(350);
      if (game !== "pool") {
        await press("back", room + " .arena-back");
        await wait("close", () => !select(room));
        continue;
      }
      await wait("table", () => {
        const c = arena.querySelector(".pool-canvas");
        return c && c.width > 100 && c.height > 100 && visible(c);
      });
      await press("shot", room + " .pool-shoot");
      const finished = () => arena.dataset.status === "complete" &&
        visible(arena.querySelector(".pc-stars")) && arena.querySelector(".pc-stars").textContent === "★★★" &&
        visible(arena.querySelector(".pc-next"));
      await wait("stars", finished);
      await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
      await delay(3500);
      if (!finished()) throw Error();
      if (broken) throw Error();
      window.__orysaQA = "ok:" + games.length;
    }
  }
  run().catch(() => {
    window.__orysaQA = "fail:" + game + ":" + (broken ? "javascript" : step);
  });
})();
