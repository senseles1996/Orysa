// Reuse the same vector mark as the app header at native store resolution.
const fs = require('node:fs');
const path = require('node:path');
const mark = fs.readFileSync(path.join(__dirname, '../static/orysa-infinity.svg'), 'utf8');

function brandPage(banner = false) {
  return `<!doctype html><html lang="uk"><meta charset="utf-8">
  <style>
    body { margin:0; height:100vh; display:flex; align-items:center; justify-content:center;
      color:#fff; font-family:system-ui,sans-serif;
      background:radial-gradient(ellipse at 52% 12%,#332054,transparent 66%),
        radial-gradient(ellipse at 32% 100%,#251146,transparent 56%),#090817; }
    svg { width:78vw; filter:drop-shadow(0 18px 44px #8541ff50); }
    .banner { flex-direction:column; gap:36px; }
    .banner svg { width:224px; }
    strong { display:flex; align-items:center; gap:24px; font-size:128px;
      font-weight:750; line-height:1.12; letter-spacing:-.045em; }
    p { margin:0; font-size:36px; color:#e4d8f9; letter-spacing:-.015em; }
  </style>
  ${banner ? `<body class="banner"><strong>${mark}Orysa</strong><p>Твоє життя. Твій образ. Твої люди.</p>` : `<body>${mark}`}
  </body></html>`;
}

async function renderBrand(browser, output) {
  const page = await browser.newPage();
  try {
    for (const [height, file] of [[1024, 'icon-1024.png'], [500, 'feature-graphic-1024x500.png']]) {
      await page.setViewport({width:1024, height, deviceScaleFactor:1});
      await page.setContent(brandPage(height === 500));
      await page.screenshot({path:path.join(output, file)});
    }
  } finally {
    await page.close();
  }
}

module.exports = {brandPage, renderBrand};
