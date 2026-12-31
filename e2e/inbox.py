"""Check direct and group inbox filters with disposable users."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "lilia_demo")
    friend = register(port, "maks_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/messages")
        expect(page.locator(".empty-state")).to_be_visible()
        assert friend.post_json("/messages/lilia_demo", {"body": "Зустрінемось біля моря?"})[0] == 201
        code, _, body = friend.post_json("/chats", {"title": "Друзі", "usernames": "lilia_demo"})
        assert code == 201
        chat = "/chats/" + str(json.loads(body)["id"])
        assert friend.post_json(chat + "/messages", {"body": "Вітаю!"})[0] == 201
        page.reload()
        visible = page.locator("a.dialog:visible")
        field = page.locator(".chat-search input")
        unread = page.locator('[data-filter="unread"]')
        expect(visible).to_have_count(2)
        expect(visible.first).to_have_attribute("href", "/messages/maks_demo")
        expect(page.locator('a.dialog[href="/messages/orysa_assistant"]')).to_have_count(0)
        expect(unread).to_have_text("Непрочитані · 2")
        # Merely moving over a row or starting a scroll must not mark it read.
        for link in (visible.first, visible.nth(1), page.locator('.topbar a[href="/notifications"]')):
            link.hover()
            link.dispatch_event("touchstart")
        assert not page.evaluate("""[...document.querySelectorAll('link[rel=prefetch]')]
            .some(l => ['/messages/', '/chats/', '/notifications'].some(prefix =>
                new URL(l.href).pathname.startsWith(prefix)))""")
        page.reload()
        expect(unread).to_have_text("Непрочитані · 2")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 740})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator(".inbox-filters button").evaluate_all("""buttons=>buttons.every(b=>{
                const r=b.getBoundingClientRect();
                return r.height>=44 && r.width>=44 && b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
            })""")
            # Organizing controls are hydrated client-side after the inbox
            # appears, so wait for all four fixture actions and their hit boxes.
            page.wait_for_function("""() => {
                const buttons = [...document.querySelectorAll('.inbox-star,.inbox-more')]
                    .filter(b=>b.getClientRects().length);
                return buttons.length===4 && buttons.every(b=>{
                    const r=b.getBoundingClientRect();
                    return r.height>=44 && r.width>=44 && b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
                });
            }""")
        sent = []
        page.on("request", lambda r: sent.append(r.url) if "/messages?" in r.url else None)
        unread.click()
        expect(visible).to_have_count(2)
        field.fill("ДРУЗІ")
        field.press("Enter")
        expect(visible).to_have_count(1)
        expect(visible).to_have_attribute("href", chat)
        field.fill("@maks")
        expect(visible).to_have_count(1)
        field.fill("моря")
        expect(visible).to_have_attribute("href", "/messages/maks_demo")
        page.locator('[data-filter="groups"]').click()
        expect(visible).to_have_count(0)
        status = page.locator(".inbox-status")
        retry = page.locator(".inbox-recovery button")
        people = page.locator(".inbox-recovery a")
        expect(status).to_have_text("Збіги в інших чатах · 1")
        expect(people).to_be_hidden()
        retry.click()
        expect(field).to_have_value("моря")
        expect(page.locator('[data-filter="all"]')).to_be_focused()
        expect(visible).to_have_attribute("href", "/messages/maks_demo")
        expect(retry).to_be_hidden()
        page.locator('[data-filter="groups"]').click()
        field.fill("приватний текст")
        expect(status).to_contain_text("збігів немає")
        expect(people).to_have_attribute("href", "/people")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 640})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for control in (people, retry):
                expect(control).to_be_in_viewport()
                assert control.bounding_box()["height"] >= 44
        retry.click()
        expect(field).to_be_focused()
        expect(field).to_have_value("")
        expect(visible).to_have_attribute("href", chat)
        field.fill("моря")
        field.press("Escape")
        expect(visible).to_have_attribute("href", chat)
        field.press("Escape")
        expect(visible).to_have_count(2)
        page.locator('[data-filter="groups"]').click()
        expect(visible).to_have_attribute("href", chat)
        assert not sent
        visible.click()
        page.wait_for_url(base + chat)
        page.goto(base + "/messages")
        expect(unread).to_have_text("Непрочитані · 1")
        unread.click()
        visible.click()
        page.wait_for_url(base + "/messages/maks_demo")
        page.goto(base + "/messages")
        unread.click()
        expect(page.locator(".inbox-status")).to_contain_text("Непрочитаних чатів немає")
        retry.click()
        expect(visible).to_have_count(2)
        field.fill("приватний текст")
        people.click()
        page.wait_for_url(base + "/people")
        assert not sent
        page.goto(base + "/messages?q=maks")
        page.locator(".inbox-reset").click()
        expect(visible).to_have_count(2)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "inbox.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
