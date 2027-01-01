"""Real service worker navigation during loss and recovery of the local server."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import social_app


def start(db, port=0):
    server = social_app.make_server("127.0.0.1", port, db)

    # A keep-alive socket could still serve the page after shutdown.
    class CloseAfterResponse(server.RequestHandlerClass):
        def end_headers(self):
            self.send_header("Connection", "close")
            super().end_headers()

    server.RequestHandlerClass = CloseAfterResponse
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def stop(server):
    server.shutdown()
    server.server_close()


def check(browser, db, locale, scheme):
    server = start(db)
    port = server.server_port
    base = f"http://127.0.0.1:{port}"
    target = base + "/marketplace?cat=items"
    context = browser.new_context(locale=locale, color_scheme=scheme, has_touch=True,
                                  viewport={"width": 320, "height": 568})
    try:
        page = context.new_page()
        page.goto(base + "/static/manifest.json")
        page.evaluate("""async () => {
          await caches.open('keep-unrelated');
          await caches.open('orysa-shell-v5');
          await navigator.serviceWorker.register('/sw.js');
          await navigator.serviceWorker.ready;
          if (!navigator.serviceWorker.controller) await new Promise(resolve =>
            navigator.serviceWorker.addEventListener('controllerchange', resolve, {once:true}));
        }""")
        names = page.evaluate("caches.keys()")
        assert 'keep-unrelated' in names and 'orysa-shell-v5' not in names
        version = social_app.static_version()
        assert 'orysa-shell-' + version in names
        for resource in ('app.js', 'styles.css'):
            path = f'/static/{resource}?v={version}'
            assert page.evaluate("url => caches.match(url).then(r => !!r)", path), path
        assert page.evaluate("caches.match('/offline').then(r => !r)")
        assert page.evaluate("caches.match('/static/orysa-infinity.svg').then(r => !!r)")
        stop(server)
        server = None
        response = page.goto(target)
        assert response.status == 503 and response.from_service_worker
        assert response.headers['cache-control'] == 'no-store'
        expect(page.locator('html')).to_have_attribute('lang', locale[:2])
        link = page.get_by_role('link', name='Try again' if locale == 'en-US' else 'Спробувати знову')
        expect(link).to_be_in_viewport(ratio=1)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.evaluate("caches.match(location.href).then(r => !r)")
        server = start(db, port)
        with page.expect_navigation() as restored:
            link.tap()
        assert restored.value.status == 200 and page.url == target
        expect(page.locator('.market-tabs')).to_be_visible()
    finally:
        if server:
            stop(server)
        context.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        for locale, scheme in [('uk-UA', 'dark'), ('en-US', 'light')]:
            check(browser, str(Path(tmp) / 'test.db'), locale, scheme)
        browser.close()
