"""Check guest setup, sharing, system prompt lifecycle and the settings link."""
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    url = base + "/install"
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        options = dict(viewport={"width": 320, "height": 568}, has_touch=True, is_mobile=True,
                       reduced_motion="reduce", service_workers="block")
        ios = browser.new_page(**options, user_agent="Mozilla/5.0 (iPhone) Mobile Safari", locale="uk-UA")
        ios.on("pageerror", lambda error: errors.append(str(error)))
        ios.set_default_timeout(6000)
        ios.add_init_script("""(() => {
          Object.defineProperty(navigator, 'share', {value: async data => {
            if (window.cancelShare) throw new DOMException('cancel', 'AbortError');
            window.shared = data;
          }});
          Object.defineProperty(navigator, 'clipboard', {value: {writeText: async text => {
            if (window.denied) throw new Error('denied');
            window.copied = text;
          }}});
        })()""")
        ios.goto(base + "/")
        ios.locator(".arrival-install").tap()
        expect(ios).to_have_url(url)
        ios.goto(url + "?invite=private#token")
        expect(ios.locator("#ios")).to_be_visible()
        expect(ios.locator("#android")).to_be_hidden()
        expect(ios.locator("#scan")).to_be_hidden()
        ios.locator("#ios summary").tap()
        expect(ios.locator("#ios details p")).to_be_visible()
        for width, height in [(320, 568), (390, 844), (844, 390)]:
            ios.set_viewport_size({"width": width, "height": height})
            assert ios.evaluate("document.documentElement.scrollWidth <= innerWidth")
        ios.locator("button[aria-controls=android]").tap()
        expect(ios.locator("#android")).to_be_visible()
        ios.locator("#send").tap()
        assert ios.evaluate("window.shared") == {"title": "Orysa", "url": url}
        ios.evaluate("window.cancelShare = true")
        ios.locator("#send").tap()
        assert not ios.evaluate("window.copied")
        ios.locator("#copy").tap()
        assert ios.evaluate("window.copied") == url
        ios.evaluate("window.denied = true")
        ios.locator("#copy").tap()
        expect(ios.locator("#manual")).to_have_value(url)
        expect(ios.locator("#manual")).to_be_focused()
        ios.add_init_script("Object.defineProperty(navigator, 'standalone', {value:true});")
        ios.reload()
        expect(ios.locator("#guide")).to_be_hidden()
        expect(ios.locator("#tag")).to_contain_text("вже на пристрої")
        ios.locator("#open").tap()
        expect(ios.locator(".arrival-install")).to_have_count(0)
        ios.close()

        page = browser.new_page(**options, user_agent="Mozilla/5.0 (Linux; Android 14) Chrome Mobile",
                                locale="en-US")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(6000)
        page.goto(url)
        expect(page.locator("#android")).to_be_visible()
        expect(page.locator("#android")).to_contain_text("Chrome")
        page.evaluate("""() => {
          window.prompts = 0;
          const event = new Event('beforeinstallprompt', {cancelable:true});
          event.prompt = async () => window.prompts++;
          event.userChoice = Promise.resolve({outcome:'dismissed'});
          window.dispatchEvent(event);
        }""")
        expect(page.locator("#prompt")).to_be_visible()
        assert page.evaluate("window.prompts") == 0
        page.locator("#prompt").tap()
        assert page.evaluate("window.prompts") == 1
        expect(page.locator("#prompt")).to_be_hidden()
        expect(page.locator("#guide")).to_be_visible()
        page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
        expect(page.locator("#guide")).to_be_hidden()
        expect(page.locator("#notice")).to_have_text("Installed")

        user = register(port, "install_test")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.goto(base + "/settings")
        page.locator("#install-app summary").tap()
        page.locator("#install-app a").tap()
        expect(page).to_have_url(url)
        expect(page.locator("#open")).to_have_attribute("href", "/")
        browser.close()
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        server = social_app.make_server("127.0.0.1", 0, directory + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
