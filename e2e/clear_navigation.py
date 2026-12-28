"""Keep four first-paint tabs and verify shortcuts on a disposable account."""
from pathlib import Path
import re
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "clear_owner")
    contact = register(port, "clear_contact")
    assert contact.post_json("/users/clear_owner/follow", {})[0] in (200, 201)
    assert contact.post_json("/messages/clear_owner", {"body": "Вітаю"})[0] == 201
    status, _, html = owner.request("GET", "/settings")
    assert status == 200
    if isinstance(html, bytes):
        html = html.decode()
    nav = re.search(r'<nav class="bottom-nav".*?</nav>', html, re.S).group()
    assert re.findall(r'<a href="([^"]+)"', nav) == ["/", "/search", "/messages", "/profile/clear_owner"]
    assert re.search(r'href="/messages"[^>]*aria-label="[^"]*1', nav)
    assert nav.count('aria-current="location"') == 1
    assert '<form method="post" action="/settings/privacy"' in html
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", reduced_motion="reduce", service_workers="block",
                                viewport={"width": 320, "height": 640})
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        page.goto(base + "/profile/CLEAR_OWNER")
        expect(page.locator('.bottom-nav a[aria-current="page"]')).to_have_attribute("href", "/profile/clear_owner")
        page.goto(base + "/settings")
        expect(page.locator(".clear-settings .settings-group")).to_have_count(5)
        find = page.locator(".settings-search")
        about = page.locator("#about-orysa")
        assert page.evaluate("""() => [...document.querySelectorAll('.settings-group')].every(group =>
          group.compareDocumentPosition(document.querySelector('#about-orysa')) & Node.DOCUMENT_POSITION_FOLLOWING)""")
        find.fill("ПАРОЛЬ")
        expect(page.locator("#security > summary")).to_be_visible()
        expect(page.locator("#privacy > summary")).to_be_hidden()
        expect(about).to_be_hidden()
        find.fill("Правила")
        expect(about.locator('a[href="/rules"]')).to_be_visible()
        expect(about.locator('a[href="/trust"]')).to_be_hidden()
        expect(page.locator(".settings-group:visible")).to_have_count(0)
        expect(page.locator('.clear-settings > [role="status"]')).to_be_hidden()
        find.fill("незнайдений-запит")
        expect(page.locator(".settings-group:visible")).to_have_count(0)
        expect(about).to_be_hidden()
        expect(page.locator('.clear-settings > [role="status"]')).to_be_visible()
        page.goto(base + "/settings#privacy")
        expect(page.locator('#privacy form[action="/settings/privacy"]')).to_be_visible()
        expect(find).to_have_value("")
        page.goto(base + "/settings#appearance")
        page.locator('#appearance a[href^="/theme/light"]').click()
        expect(page).to_have_url(base + "/settings#appearance")
        expect(page.locator('#appearance a[aria-current="true"]')).to_have_attribute("href", re.compile("^/theme/light"))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator('#delete form[data-confirm] input[required]')).to_have_count(2)
        expect(page.locator('#delete form')).to_be_hidden()
        page.goto(base + "/groups")
        page.locator(".group-filters > summary").click()
        expect(page.locator(".group-filters input[name=city]")).to_be_visible()
        page.locator(".create-community > summary").click()
        expect(page.locator(".create-community form")).to_be_visible()
        page.goto(base + "/notifications")
        buttons = page.locator(".activity-filters button")
        expect(buttons).to_have_count(3)
        rows = page.locator("main .activity-list a.dialog:visible")
        total = rows.count()
        buttons.nth(2).click()
        expect(rows).to_have_count(1)
        expect(rows).to_have_attribute("href", re.compile("^/messages/clear_contact"))
        buttons.nth(1).click()
        expect(rows).to_have_count(total - 1)
        expect(page.locator('.activity-list a[href^="/messages/"]:visible')).to_have_count(0)
        buttons.first.click()
        expect(rows).to_have_count(total)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
