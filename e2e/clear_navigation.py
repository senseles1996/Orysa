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
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"), args=["--disable-webgl",
                                     "--disable-features=BackForwardCache"])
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
        page.locator("#security > summary").click()
        page.locator('#security input[name="password"]').fill("UnsubmittedPasswordTest")
        find.fill("Правила")
        expect(about.locator('a[href="/rules"]')).to_be_visible()
        expect(about.locator('a[href="/trust"]')).to_be_hidden()
        expect(page.locator(".settings-group:visible")).to_have_count(0)
        assert "UnsubmittedPasswordTest" not in page.evaluate("JSON.stringify(history.state)")
        expect(page.locator('.clear-settings > [role="status"]')).to_be_hidden()
        rules = about.locator('a[href="/rules"]')
        rules.click()
        expect(page).to_have_url(base + "/rules")
        expect(page.locator(".bottom-nav [aria-current=location]")).to_have_attribute("href", "/profile/clear_owner")
        expect(page.locator("a.section-back")).to_have_attribute("href", "/settings")
        page.go_back()
        expect(find).to_have_value("Правила")
        expect(rules).to_be_focused()
        expect(about.locator('a[href="/trust"]')).to_be_hidden()
        expect(page.locator(".settings-group:visible")).to_have_count(0)
        # A fresh Settings visit should not reuse a different history entry's filter.
        page.goto(base + "/")
        page.goto(base + "/settings")
        expect(find).to_have_value("")
        expect(page.locator(".settings-group:visible")).to_have_count(5)
        find.fill("@clear_owner")
        expect(page.locator("#username > summary")).to_be_visible()
        page.locator('.bottom-nav a[href="/search"]').click()
        expect(page).to_have_url(base + "/search")
        page.go_back()
        expect(find).to_have_value("")
        assert page.evaluate("history.state.orysaSettings.query") == ""
        find.fill("незнайдений-запит")
        expect(page.locator(".settings-group:visible")).to_have_count(0)
        expect(about).to_be_hidden()
        expect(page.locator('.clear-settings > [role="status"]')).to_be_visible()
        page.goto(base + "/settings#privacy")
        expect(page.locator('#privacy form[action="/settings/privacy"]')).to_be_visible()
        expect(find).to_have_value("")
        privacy = page.locator('#privacy form[action="/settings/privacy"]')
        privacy.locator('input[name="is_private"]').check()
        privacy.locator('button[type="submit"]').click()
        expect(page).to_have_url(base + "/settings#privacy")
        expect(privacy).to_be_visible()
        expect(privacy.locator('input[name="is_private"]')).to_be_checked()
        expect(page.locator("#privacy > summary")).to_be_focused()
        privacy.locator('input[name="is_private"]').uncheck()
        privacy.locator('button[type="submit"]').click()
        expect(privacy.locator('input[name="is_private"]')).not_to_be_checked()
        page.goto(base + "/settings#notifications")
        preferences = page.locator('#notifications form[action="/settings"]')
        preferences.locator('input[name="notify_likes"]').uncheck()
        preferences.locator('button[type="submit"]').click()
        expect(page).to_have_url(base + "/settings#notifications")
        expect(preferences).to_be_visible()
        expect(preferences.locator('input[name="notify_likes"]')).not_to_be_checked()
        expect(page.locator("#notifications > summary")).to_be_focused()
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
        # Check in-app returns separately from browser Back, including
        # first-paint dock selection and separate detail/list queries.
        page.goto(base + "/settings")
        find.fill("Без руху")
        expect(page.locator("#motion .setting-note")).to_have_text("Система")
        expect(page.locator("#motion > summary")).to_be_visible()
        find.fill("Довіра")
        about.locator('a[href="/trust"]').click()
        current = page.locator(".toc-rail [aria-current]")
        expect(current).to_have_attribute("href", "#sec-0")
        page.locator('.toc-rail a[href="#sec-2"]').click()
        expect(current).to_have_attribute("href", "#sec-2")
        page.goto(base + "/settings")
        find.fill("Довіра")
        about.locator('a[href="/trust"]').click()
        page.locator("a.section-back").click()
        expect(find).to_have_value("Довіра")
        page.goto(base + "/help?q=3d")
        page.locator('main a[href^="/help/"]').first.click()
        page.locator(".help-return").click()
        expect(page).to_have_url(base + "/help?q=3d")
        page.goto(base + "/city")
        expect(page.get_by_role("heading", name="Моє місто", exact=True)).to_have_count(1)
        assert owner.post_json("/threads", {"action":"publish", "region":"2", "body":"Місцевий парк"})[0] == 200
        listing = base + "/threads?region=0&sort=active"
        page.goto(listing)
        expect(page.locator(".bottom-nav [aria-current=location]")).to_have_attribute("href", "/search")
        page.locator(".rt-card footer a").first.click()
        expect(page).to_have_url(re.compile(r"/threads\?topic=\d+$"))
        page.locator(".rt-back").click()
        expect(page).to_have_url(listing)
        expect(page.locator(".rt-filter select")).to_have_value("0")
        expect(page.locator(".rt-modes [aria-current]")).to_have_text("Обговорюють")
        page.locator(".rt-back").click()
        expect(page).to_have_url(base + "/search")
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
