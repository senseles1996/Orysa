"""Verify organizing the inbox on a narrow touch device using temporary accounts."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def test_inbox(port):
    base = f"http://127.0.0.1:{port}"
    me, peer = register(port, "inbox_me"), register(port, "inbox_friend")
    direct = '/messages/inbox_friend'
    draft = f"orysa-draft:/profile/inbox_me:{direct}:"
    group_id = json.loads(peer.post_json('/chats', {
        'title': 'Друзі Місо', 'usernames': 'inbox_me'})[2])['id']
    assert peer.post_json('/messages/inbox_me', {'body': 'Ти тут?'})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        context = browser.new_context(viewport={"width": 320, "height": 685}, locale="uk-UA",
                                is_mobile=True, has_touch=True, reduced_motion="reduce",
                                service_workers="block")
        page = context.new_page()
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in me.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/messages")
        dm = page.locator(f'a.dialog[href="{direct}"]')
        group = page.locator(f'a.dialog[href="/chats/{group_id}"]')
        folder = page.locator(".inbox-folder")

        def menu(row):
            row.locator("+ .inbox-star + .inbox-more").tap()
            expect(page.locator(".inbox-options")).to_be_visible()

        def action(key):
            page.locator(f'.inbox-choice[data-action="{key}"]').tap()

        def open_folder(shortcut=False):
            if shortcut:
                link = page.locator(".chat-moved a")
                expect(link).to_be_in_viewport(ratio=1)
                link.tap()
            else:
                folder.tap()
            page.wait_for_url(base + '/messages?hidden=1')
            expect(page.locator("#hidden-gate")).to_be_visible()
            expect(dm).to_have_count(0)
            page.locator("#hidden-password").fill("temporary123")
            page.locator("#hidden-open").tap()
            expect(dm).to_be_visible()

        # Folders are independent of search and do not expose drafts.
        page.evaluate("""key => {
            sessionStorage.setItem(key,'Приватний текст');
            sessionStorage.setItem(key+'unconfirmed','1');
        }""", draft)
        page.reload()
        expect(dm.locator(".inbox-draft")).to_contain_text('Не підтверджено')
        expect(dm).not_to_contain_text("Приватний текст")
        # A long press opens the same menu without navigating into the thread.
        touch = page.context.new_cdp_session(page)
        rect = dm.bounding_box()
        point = {"x": rect["x"]+80, "y": rect["y"]+28}
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
        expect(page.locator(".inbox-options")).to_be_visible()
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        action("hide")
        expect(dm).to_have_count(0)
        # Wait for a fresh layout before taking coordinates for a second gesture.
        page.reload()
        expect(group).to_be_visible()
        # Swipe left on a group to reveal only the actions valid for a group.
        rect = group.bounding_box()
        for kind, offset in (("touchStart", 175), ("touchMove", 70), ("touchEnd", None)):
            points = [] if offset is None else [{"x": rect["x"]+offset, "y": rect["y"]+26}]
            touch.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
        expect(page.locator(".inbox-options")).to_be_visible()
        expect(page.locator('.inbox-choice[data-action="delete"]')).to_have_count(0)
        expect(page.locator('.inbox-choice[data-action="hide"]')).to_be_focused()
        page.keyboard.press("Enter")
        expect(group).to_have_count(0)
        assert peer.post_json('/messages/inbox_me', {'body': 'Ще тут?'})[0] == 201
        page.reload()
        expect(dm).to_have_count(0)
        expect(group).to_have_count(0)
        expect(page.locator('main')).not_to_contain_text("Ще тут?")
        open_folder()
        expect(dm).to_contain_text('Ще тут?')
        expect(group).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('.chat-search input[name=q]').fill('Місо')
        expect(dm).to_be_hidden()
        expect(group).to_be_visible()
        page.locator('.chat-search input[name=q]').fill('')
        for row in (group, dm):
            menu(row)
            action('show')
            expect(row).to_have_count(0)
        expect(page.locator('.inbox-status')).to_be_visible()
        folder.tap()
        page.wait_for_url(base + '/messages')
        expect(group).to_be_visible()
        expect(dm.locator(".inbox-draft")).to_be_visible()

        # Require a second, explicit deletion confirmation for the exact history seen.
        menu(dm)
        action('delete')
        expect(page.locator('.inbox-confirm')).to_be_visible()
        action('cancel')
        expect(dm).to_be_visible()
        menu(dm)
        action('delete')
        assert peer.post_json('/messages/inbox_me', {'body': 'Зачекай!'})[0] == 201
        with page.expect_response("**/messages/inbox/organize") as stale:
            action('delete')
        assert stale.value.status == 409
        expect(dm).to_be_visible()
        page.reload()
        expect(dm).to_contain_text('Зачекай!')
        menu(dm)
        action('delete')
        action('delete')
        expect(dm).to_have_count(0)
        assert page.evaluate('key => sessionStorage.getItem(key)', draft) is None
        assert page.evaluate('key => sessionStorage.getItem(key+"unconfirmed")', draft) is None
        page.reload()
        expect(dm).to_have_count(0)
        assert peer.post_json('/messages/inbox_me', {'body': 'Зустрінемось?'})[0] == 201
        page.reload()
        expect(dm).to_contain_text('Зустрінемось?')
        expect(dm.locator(".inbox-draft")).to_have_count(0)
        # A draft from a different browser tab before deletion must not reappear.
        page.evaluate("key => sessionStorage.setItem(key,'Стара чернетка')", draft)
        dm.tap()
        page.wait_for_url(base + direct)
        expect(page.locator("textarea[name=body]")).to_have_value("")
        expect(page.locator(".conversation")).not_to_contain_text('Зачекай!')

        def thread_action(key):
            page.locator(".chat-more").tap()
            row = page.locator(".chat-manage-row")
            expect(row).to_be_visible()
            assert page.locator(".chat-tools").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            row.locator(f'[data-action="{key}"]').tap()

        thread_action("hide")
        page.wait_for_url(base + "/messages")
        expect(dm).to_have_count(0)
        open_folder(shortcut=True)
        dm.tap()
        expect(page.locator(".chat-back")).to_have_attribute("href", "/messages?hidden=1")
        thread_action("show")
        page.wait_for_url(base + "/messages")
        dm.tap()
        page.wait_for_url(base + direct)
        other = page.context.new_page()
        other.on("pageerror", lambda e: errors.append(str(e)))
        other.goto(base + direct)
        expect(other.locator(".conversation")).to_contain_text("Зустрінемось?")
        other.locator(".chat-more").click()
        other.locator(".gallery-open").click()
        expect(other.locator(".chat-gallery")).to_be_visible()
        thread_action("delete")
        expect(page.locator(".inbox-confirm")).to_be_visible()
        action("delete")
        page.wait_for_url(base + "/messages")
        expect(dm).to_have_count(0)
        other.bring_to_front()
        other.wait_for_url(base + "/messages", timeout=12000)
        expect(other.locator(f'a.dialog[href="{direct}"]')).to_have_count(0)
        other.close()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "inbox.db"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            test_inbox(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
