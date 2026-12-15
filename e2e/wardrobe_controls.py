"""Test the wardrobe UI with Playwright, without WebGL, a server or a database."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check_controls():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 320, "height": 700})
        page.set_default_timeout(3000)
        page.set_content("""
          <html lang="uk"><body><main class="container">
          <div class="wardrobe">
            <section class="wardrobe-stage">
              <button id="avatar-save">Зберегти</button>
              <div class="wardrobe-tools"><button id="avatar-poster">Постер</button></div>
              <p id="avatar-status"></p>
            </section>
            <section class="wardrobe-controls">
              <fieldset class="wardrobe-group"><legend>Тіло</legend>
                <button data-avatar-field="body" data-avatar-value="female">А</button>
              </fieldset>
              <fieldset class="wardrobe-group"><legend>Верхній одяг</legend>
                <button data-avatar-field="top" data-avatar-value="hoodie">Худі</button>
                <button data-avatar-field="top" data-avatar-value="jacket">Куртка</button>
              </fieldset>
              <fieldset class="wardrobe-group"><legend>Колір верху</legend>
                <button data-avatar-field="top_color" data-avatar-value="#ffffff">Білий</button>
              </fieldset>
              <fieldset class="wardrobe-group"><legend>Статура</legend>
                <input id="avatar-build" type="range">
              </fieldset>
            </section>
          </div></main></body></html>
        """)
        page.add_style_tag(path=ROOT / "static/styles.css")
        page.add_script_tag(path=ROOT / "static/app.js")
        page.evaluate("""() => {
          editorConfig = {top: 'tshirt'};
          editorViewer = {setConfig() {}};
          bindWardrobeEditor();
          window.fetch = (_, opts) => new Promise(resolve => {
            window.sent = JSON.parse(opts.body).avatar;
            window.finish = () => resolve(new Response('{}'));
          });
        }""")
        assert page.locator(".wardrobe-picker button").count() == 3
        picker = page.locator(".wardrobe-picker")
        picker.locator("button").first.focus()
        page.keyboard.press("End")
        assert page.locator("#avatar-build").is_visible()
        page.keyboard.press("Home")
        assert page.locator("[data-avatar-field=top_color]").is_visible()
        page.keyboard.press("ArrowRight")
        assert page.locator("[data-avatar-field=body]").is_visible()
        page.evaluate("document.documentElement.dir='rtl'")
        page.keyboard.press("ArrowRight")
        assert page.locator("[data-avatar-field=top_color]").is_visible()
        page.evaluate("document.documentElement.dir='ltr'")
        assert page.locator(".wardrobe-exports #avatar-poster").is_visible()
        page.get_by_role("button", name="Статура").click()
        assert page.locator("#avatar-build").is_visible()
        assert page.locator("[data-avatar-field=top_color]").is_hidden()
        page.get_by_role("button", name="Верхній одяг").click()
        assert page.locator("[data-avatar-field=top_color]").is_visible()
        page.get_by_text("Худі").click()
        page.locator("#avatar-save").click()
        page.get_by_text("Куртка").click()
        assert page.evaluate("sent.top") == "hoodie"
        page.evaluate("finish()")
        page.wait_for_function("!document.querySelector('#avatar-save').disabled")
        assert page.evaluate("document.querySelector('#avatar-status').textContent === T.unsaved")
        page.locator("#avatar-save").click()
        assert page.evaluate("sent.top") == "jacket"
        page.evaluate("finish()")
        page.wait_for_function("document.querySelector('#avatar-status').textContent === T.avatarSaved")
        browser.close()


if __name__ == "__main__":
    check_controls()
