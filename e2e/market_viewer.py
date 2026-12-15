"""Exercise keyboard navigation and canvas reuse without making network requests."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "static/app.js").read_text()
items = source[source.index("const itemCanvases ="):source.index("const watchFeed =")]

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page(viewport={"width": 320, "height": 640})
    page.set_default_timeout(5000)
    page.set_content("""
      <html data-theme="dark"><body><div class="basic3d-grid">
        <div class="basic3d-card">
          <div class="basic3d-stage">
            <canvas class="basic3d-canvas" data-item-3d='{"src":"shirt"}'></canvas>
          </div>
          <strong>Сорочка</strong><span class="market-meta">Оберніть пальцем</span>
        </div>
      </div></body></html>""")
    page.add_style_tag(path=ROOT / "static/styles.css")
    page.add_script_tag(content="""
      const T = {inspectItem:"Оглянути в 3D", close:"Закрити", itemFailed:"Помилка"};
      const versioned = () => "data:text/javascript,void%200";
      window.renders = 0;
      window.OrysaAvatar3D = {mountItem3D: () => window.renders++};
      Object.defineProperty(navigator, "connection", {value: {saveData: true}});
    """ + items)
    button = page.locator(".item-expand")
    assert page.evaluate("window.renders") == 0
    for _ in range(2):
        button.focus()
        page.keyboard.press("Enter")
        page.locator("dialog[open] canvas").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Escape")
        page.locator(".basic3d-stage canvas").wait_for()
        assert button.evaluate("b => b === document.activeElement")
    assert page.evaluate("window.renders") == 1
    browser.close()
