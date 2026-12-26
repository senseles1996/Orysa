// Orysa E2E: ключові шляхи користувача в реальному браузері (headless Chrome).
// Запуск: node run.js   (puppeteer-core береться з /tmp/shots/node_modules,
// перевизначається змінною PUPPETEER_CORE; Chrome — CHROME_PATH).
// Піднімає застосунок на тимчасовій БД у /tmp, код застосунку не чіпає.
const fs = require('fs');
const path = require('path');
const { spawn, execFileSync } = require('child_process');

const puppeteer = require(process.env.PUPPETEER_CORE || '/tmp/shots/node_modules/puppeteer-core');
const CHROME = process.env.CHROME_PATH ||
  '/tmp/shots/chrome-headless-shell/linux-159.0.8154.59/chrome-headless-shell-linux64/chrome-headless-shell';
const APP_DIR = process.env.APP_DIR || path.join(process.env.HOME, 'workspace/social-network');
const PORT = process.env.E2E_PORT || '8199';
const BASE = `http://127.0.0.1:${PORT}`;
const DB = '/tmp/orysa-e2e.db';
const SHOTS = path.join(__dirname, 'screenshots');
fs.mkdirSync(SHOTS, { recursive: true });
for (const f of [DB, DB + '-wal', DB + '-shm']) { try { fs.unlinkSync(f); } catch {} }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const results = [];
let currentPage = null;

async function scenario(name, fn) {
  const t0 = Date.now();
  try {
    await fn();
    results.push({ name, ok: true, ms: Date.now() - t0 });
    console.log(`PASS  ${name}`);
  } catch (e) {
    const shot = path.join(SHOTS, `FAIL-${name.replace(/[^\wа-яіїєґ-]+/gi, '_')}.png`);
    if (currentPage) await currentPage.screenshot({ path: shot }).catch(() => {});
    results.push({ name, ok: false, ms: Date.now() - t0, error: String(e.message || e), screenshot: shot });
    console.log(`FAIL  ${name}: ${e.message}  (скриншот: ${shot})`);
  }
}
function assert(cond, msg) { if (!cond) throw new Error(msg); }
async function bodyText(page) { return page.evaluate(() => document.body.innerText); }
async function goto(page, url) {
  currentPage = page;
  const resp = await page.goto(BASE + url, { waitUntil: 'domcontentloaded', timeout: 30000 });
  return resp;
}
async function submit(page, selector) {
  await Promise.all([
    page.waitForNavigation({ waitUntil: 'domcontentloaded', timeout: 30000 }).catch(() => {}),
    page.$eval(selector, f => f.requestSubmit()),
  ]);
  await sleep(300);
}
async function register(page, { name, username, dob = '1996-05-01' }) {
  await goto(page, '/register');
  await page.type('input[name=display_name]', name);
  await page.$eval('input[name=date_of_birth]', (el, v) => el.value = v, dob);
  await page.click('input[name=rules_accepted]');
  await page.type('input[name=username]', username);
  await page.type('input[name=password]', 'e2e-password-1');
  await submit(page, 'form[action="/register"]');
  assert(!page.url().includes('/register'), `реєстрація ${username} не пройшла, URL=${page.url()}`);
}
// Фікстура: монети заробляються повільно (+5/допіс), тому для купівлі/подарунка
// сідимо баланс напряму в тимчасову БД (як місії/сезон). Застосунок не чіпаємо.
function seedCoins(username, amount) {
  execFileSync('python3', ['-c', `
import sqlite3, sys
conn = sqlite3.connect(sys.argv[1])
uid = conn.execute("SELECT id FROM users WHERE username=?", (sys.argv[2],)).fetchone()[0]
conn.execute("INSERT INTO coin_transactions (user_id, amount, reason, created_at)"
             " VALUES (?, ?, 'mission', datetime('now'))", (uid, int(sys.argv[3])))
try:
    conn.execute("INSERT INTO wallets (user_id, balance) VALUES (?, ?)"
                 " ON CONFLICT(user_id) DO UPDATE SET balance = balance + excluded.balance",
                 (uid, int(sys.argv[3])))
except sqlite3.OperationalError:
    pass
conn.commit()`, DB, username, String(amount)]);
}

(async () => {
  const server = spawn('python3', ['app.py'], {
    cwd: APP_DIR,
    env: { ...process.env, PORT, DATABASE_PATH: DB, PBKDF2_ITERATIONS: '1000' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let serverLog = '';
  server.stdout.on('data', d => serverLog += d);
  server.stderr.on('data', d => serverLog += d);
  try {
    for (let i = 0; i < 50; i++) {
      try { const r = await fetch(BASE + '/'); if (r.ok) break; } catch {}
      await sleep(300);
    }
    const browser = await puppeteer.launch({
      executablePath: CHROME,
      args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader'],
    });
    const mkPage = async () => {
      const ctx = await browser.createBrowserContext();
      const page = await ctx.newPage();
      await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
      page.on('dialog', d => d.accept().catch(() => {})); // data-confirm
      page.on('pageerror', e => console.log('  [pageerror]', String(e).slice(0, 200)));
      return page;
    };
    const A = await mkPage(); // основний користувач
    const B = await mkPage(); // другий: отримувач подарунка й повідомлень

    await scenario('1-реєстрація', async () => {
      await register(A, { name: 'Тест Один', username: 'e2e_one' });
      await register(B, { name: 'Тест Два', username: 'e2e_two' });
      await goto(A, '/');
      assert((await bodyText(A)).includes('Стрічка'), 'після реєстрації немає стрічки');
    });

    await scenario('1b-вікові-ворота', async () => {
      const C = await mkPage();
      await goto(C, '/register');
      await C.type('input[name=display_name]', 'Дитина');
      const dob = new Date(); dob.setFullYear(dob.getFullYear() - 10);
      await C.$eval('input[name=date_of_birth]', (el, v) => el.value = v, dob.toISOString().slice(0, 10));
      await C.click('input[name=rules_accepted]');
      await C.type('input[name=username]', 'e2e_kid');
      await C.type('input[name=password]', 'e2e-password-1');
      await submit(C, 'form[action="/register"]');
      assert(C.url().includes('/register'), 'дитину до 13 років зареєстровано!');
      await C.close();
    });

    await scenario('2-образ-аватар', async () => {
      await goto(A, '/avatar');
      const chip = await A.$('button[data-avatar-field][data-locked="0"]:not(.selected)');
      assert(chip, 'немає доступних опцій гардероба');
      await chip.click();
      await sleep(300);
      await A.click('#avatar-save');
      await A.waitForFunction(
        () => (document.querySelector('#avatar-status') || {}).textContent?.trim().length > 0,
        { timeout: 10000 }).catch(() => {});
      const status = await A.$eval('#avatar-status', el => el.textContent.trim()).catch(() => '');
      assert(status.length > 0, 'збереження аватара не дало статусу');
      await A.screenshot({ path: path.join(SHOTS, 'avatar.png') });
    });

    await scenario('3-допис', async () => {
      const text = 'E2E допис про мій образ ✨ #e2e';
      await goto(A, '/');
      const toggle = await A.$('summary.composer-open');
      if (toggle) { await toggle.click(); await sleep(300); }
      const ta = await A.$('form[action="/posts"] textarea[name=body]');
      assert(ta, 'немає композера допису на головній');
      await ta.type(text);
      await submit(A, 'form[action="/posts"]');
      await goto(A, '/');
      assert((await bodyText(A)).includes('E2E допис'), 'допис не зʼявився у стрічці');
      await goto(B, '/profile/e2e_one');
      assert((await bodyText(B)).includes('E2E допис'), 'допис не видно іншому користувачу в профілі');
    });

    await scenario('4-купівля-в-магазині', async () => {
      seedCoins('e2e_one', 500);
      await goto(A, '/shop');
      const before = await bodyText(A);
      assert(before.includes('500') || before.includes('505'), 'баланс після сіду не видно');
      const form = await A.$('form[action="/shop/buy"]');
      assert(form, 'немає доступної для купівлі речі');
      await submit(A, 'form[action="/shop/buy"]');
      await goto(A, '/shop');
      const after = await bodyText(A);
      assert(after.includes('У колекції'), 'куплена річ не позначена «У колекції»');
      await A.screenshot({ path: path.join(SHOTS, 'shop.png') });
    });

    await scenario('5-подарунок', async () => {
      await goto(A, '/profile/e2e_two');
      await A.evaluate(() => document.querySelectorAll('details').forEach(d => d.open = true));
      const form = await A.$('form[action="/users/e2e_two/gift"]');
      assert(form, 'немає форми подарунка в профілі');
      const select = await A.$('form[action="/users/e2e_two/gift"] select[name=gift_key]');
      if (select) await A.select('form[action="/users/e2e_two/gift"] select[name=gift_key]', 'rose');
      await submit(A, 'form[action="/users/e2e_two/gift"]');
      await goto(B, '/profile/e2e_two');
      const text = await bodyText(B);
      assert(text.includes('🌹') || /подарун/i.test(text), 'подарунок не видно отримувачу');
      await B.screenshot({ path: path.join(SHOTS, 'gift.png') });
    });

    await scenario('6-повідомлення', async () => {
      const msg = 'Привіт з E2E! 👋';
      await goto(A, '/messages/e2e_two');
      await A.type('form[action="/messages/e2e_two"] textarea[name=body]', msg);
      await submit(A, 'form[action="/messages/e2e_two"]');
      assert((await bodyText(A)).includes(msg), 'повідомлення не в історії відправника');
      await goto(B, '/messages/e2e_one');
      assert((await bodyText(B)).includes(msg), 'повідомлення не дійшло отримувачу');
      await B.screenshot({ path: path.join(SHOTS, 'messages.png') });
    });

    await browser.close();
  } finally {
    server.kill();
  }
  const passed = results.filter(r => r.ok).length;
  fs.writeFileSync(path.join(__dirname, 'results.json'),
    JSON.stringify({ at: new Date().toISOString(), passed, total: results.length, results }, null, 2));
  console.log(`\n${passed}/${results.length} сценаріїв зелені`);
  if (passed < results.length) { console.log('Лог сервера (хвіст):\n' + serverLog.slice(-1500)); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });
