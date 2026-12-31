"""Cold news, publisher links, per-profile saves and compact mobile controls."""
import tempfile
import threading
from shutil import which
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
import discovery


def check(port):
    base = f"http://127.0.0.1:{port}"
    alice, bob = (register(port, name) for name in ("reader_a", "reader_b"))
    item = {"source": "Межа", "link": "https://mezha.ua/news/test/", "lang": "uk",
            "title": "Місто відкриває нову бібліотеку", "date": "2026-12-22T09:11:00Z"}
    edition = {"items": [], "pending": True, "retryAfter": 5}
    with patch.object(discovery, "edition", return_value=edition), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", is_mobile=True, has_touch=True,
                                viewport={"width": 320, "height": 640}, service_workers="block")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def visit(reader):
            page.context.clear_cookies()
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in reader.cookies.items()])
            page.goto(base + "/?feed=news")

        visit(alice)
        edition.update(items=[item], pending=False, retryAfter=1800)
        save = page.locator(".news-card .news-save")
        expect(save).to_be_visible(timeout=2900)
        for width in (320, 390, 430):
            page.set_viewport_size({"width": width, "height": 740})
            assert page.locator(".news-modes").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            assert page.locator(".news-modes > *, .news-card button").evaluate_all("""els => els.every(el => {
                const r = el.getBoundingClientRect();
                return r.width >= 44 && r.height >= 44 && r.x >= 0 && r.right <= innerWidth &&
                   el.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
            })""")
        save.tap()
        expect(save).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".news-follow")).to_have_attribute("aria-pressed", "false")
        edition["items"] = []
        library = page.locator(".news-library")
        for reader, count in ((bob, 0), (alice, 1)):
            visit(reader)
            page.locator(".news-saved").tap()
            expect(library).to_be_visible()
            expect(library.locator("a")).to_have_count(count)
        expect(library.locator("a")).to_have_attribute("href", item["link"])
        library.locator(".news-save").tap()
        expect(library.locator("a")).to_have_count(0)
        edition.update(items=[item])
        page.reload()
        expect(save).to_have_attribute("aria-pressed", "false")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/news.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
