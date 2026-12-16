// Генератор скриншотів Orysa для сторів (№38): реальний UI, тимчасова БД,
// демо-користувач, App Store 6.7" 1290x2796 (430x932 @3x), підпис-стрічка
// з плану store/metadata.json. Нічого не публікує.
// Запуск: node store/shots.js [uk|en]  (PUPPETEER_CORE / CHROME_PATH — як в e2e)
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const ROOT = path.join(__dirname, '..');
const puppeteer = require(process.env.PUPPETEER_CORE ||
  '/tmp/a11y2/node_modules/puppeteer-core');
const CHROME = process.env.CHROME_PATH ||
  '/tmp/a11y2/chrome-headless-shell/linux-159.0.8154.59/chrome-headless-shell-linux64/chrome-headless-shell';
const PORT = process.env.SHOTS_PORT || '8201';
const BASE = `http://127.0.0.1:${PORT}`;
const DB = '/tmp/orysa-store-shots.db';
const LANG = process.argv[2] === 'en' ? 'en' : 'uk';
const OUT = path.join(__dirname, 'screenshots', LANG);
fs.mkdirSync(OUT, { recursive: true });
for (const f of [DB, DB + '-wal', DB + '-shm']) { try { fs.unlinkSync(f); } catch {} }
const sleep = ms => new Promise(r => setTimeout(r, ms));
const meta = JSON.parse(fs.readFileSync(path.join(__dirname, 'metadata.json'), 'utf8'));
const SCREENS = {
  avatar: '/avatar', watch: '/watch', marketplace: '/marketplace',
  collections: '/collections', gift: '/profile/demo_friend',
  profile: '/profile/demo', community: '/groups',
  marketplace_edition: '/marketplace',
};

(async () => {
  const server = spawn('python3', ['app.py'], {
    cwd: ROOT,
    env: { ...process.env, PORT, DATABASE_PATH: DB, PBKDF2_ITERATIONS: '1000' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  try {
    for (let i = 0; i < 50; i++) {
      try { const r = await fetch(BASE + '/'); if (r.ok) break; } catch {}
      await sleep(300);
    }
    const browser = await puppeteer.launch({
      executablePath: CHROME,
      args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader'],
    });
    async function mkPage() {
      const ctx = await browser.createBrowserContext();
      const p = await ctx.newPage();
      await p.setViewport({ width: 430, height: 932, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
      p.on('dialog', d => d.accept().catch(() => {}));
      await p.setExtraHTTPHeaders({ 'Accept-Language': LANG });
      return p;
    }
    let page = await mkPage();
    async function register(name, username) {
      await page.goto(BASE + '/register', { waitUntil: 'domcontentloaded' });
      await page.waitForSelector('input[name=display_name]', { timeout: 15000 });
      await page.type('input[name=display_name]', name);
      await page.$eval('input[name=date_of_birth]', el => el.value = '1996-05-01');
      await page.click('input[name=rules_accepted]');
      await page.type('input[name=username]', username);
      await page.type('input[name=password]', 'demo-password-1');
      await Promise.all([page.waitForNavigation({ waitUntil: 'domcontentloaded' }).catch(() => {}),
        page.$eval('form[action="/register"]', f => f.requestSubmit())]);
      await sleep(400);
      // Мова профілю за замовчуванням uk — ставимо мову кадрів явно.
      await page.evaluate(async lang => {
        const csrf = document.querySelector('input[name=csrf_token]')?.value;
        if (csrf) await fetch('/settings/language', { method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({ csrf_token: csrf, language: lang }) });
      }, LANG);
    }
    await register(LANG === 'en' ? 'Demo Friend' : 'Демо Подруга', 'demo_friend');
    page = await mkPage();
    await register(LANG === 'en' ? 'Orysa Demo' : 'Орися Демо', 'demo');
    for (const shot of meta.screenshot_plan) {
      const url = SCREENS[shot.screen] || '/';
      await page.goto(BASE + url, { waitUntil: 'domcontentloaded' });
      if (['avatar', 'profile', 'gift'].includes(shot.screen)) {
        await page.waitForSelector('[data-avatar3d-ready="1"]', { timeout: 30000 })
          .catch(() => {});
      }
      await sleep(1200);
      await page.evaluate(caption => {
        const bar = document.createElement('div');
        bar.textContent = caption;
        bar.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:9999;' +
          'padding:44px 28px 20px;text-align:center;color:#fff;' +
          'font:700 30px/1.2 system-ui,sans-serif;' +
          'background:linear-gradient(180deg,#12101A 55%,rgba(18,16,26,0))';
        document.body.appendChild(bar);
        window.scrollTo(0, 0);
      }, shot[LANG] || shot.uk);
      await sleep(250);
      const file = path.join(OUT, `${String(shot.n).padStart(2, '0')}-${shot.screen}.png`);
      await page.screenshot({ path: file });
      console.log('shot', file);
    }
    await require('./brand').renderBrand(browser, __dirname);
    await browser.close();
  } finally {
    server.kill();
  }
})().catch(e => { console.error(e); process.exit(1); });
