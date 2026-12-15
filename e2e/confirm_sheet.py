"""Exercise the bundled form handlers in Chromium without a server or database."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check_confirmation():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 360, "height": 640})
        page.set_default_timeout(2000)
        page.set_content("""
          <html lang="uk"><body>
          <form method="post" action="/example" data-confirm="Підтвердити дію?">
            <button name="choice" value="one">Перша</button>
            <button name="choice" value="two">Друга</button>
          </form></body></html>
        """)
        page.add_style_tag(path=ROOT / "static/styles.css")
        page.add_script_tag(path=ROOT / "static/app.js")
        page.evaluate("""() => {
          window.attempts = [];
          document.addEventListener('submit', event => {
            if (!event.defaultPrevented) {
              attempts.push(new FormData(event.target, event.submitter).get('choice'));
            }
            event.preventDefault();
          });
        }""")
        action = page.get_by_text("Друга", exact=True)
        for cancel in ("button", "escape"):
            action.click()
            if cancel == "escape":
                page.keyboard.press("Escape")
            else:
                page.locator(".confirm-sheet .btn-secondary").click()
            assert action.is_enabled(), "Cancel left the submit button disabled"
            assert page.evaluate("attempts") == []
        for count in (1, 2):
            action.click()
            page.evaluate("document.querySelector('form').requestSubmit()")
            assert page.locator("dialog[open]").count() == 1
            page.locator(".confirm-sheet .btn-danger").click()
            assert page.evaluate("attempts") == ["two"] * count
        # Capture native submission in an isolated frame without contacting a server.
        page = browser.new_page()
        page.route("**/*", lambda route: route.fulfill(status=204))
        page.set_content("""
            <iframe name="sink"></iframe>
            <form method="post" action="https://wardrobe.test/example" target="sink">
              <button name="choice" value="two">Submit</button>
              <button disabled>Unavailable</button>
            </form>
        """)
        page.add_script_tag(path=ROOT / "static/app.js")
        with page.expect_request("https://wardrobe.test/example", timeout=3000) as request:
            submits = page.evaluate("""() => {
              const form = document.querySelector('form');
              const button = form.querySelector('button');
              let count = 0;
              document.addEventListener('submit', () => count++);
              form.requestSubmit(button);
              form.requestSubmit(button);
              return count;
            }""")
        assert submits == 1
        assert request.value.post_data == "choice=two"
        assert page.locator("button[aria-busy]").count() == 1
        browser.close()


if __name__ == "__main__":
    check_confirmation()
