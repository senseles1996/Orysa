"""Exercise password and passkey unlock against a local server and virtual device."""
import re
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def test_lock(port):
    # Use a hostname as the RP ID. All sessions and credentials are temporary.
    base = f"http://localhost:{port}"
    user, peer = register(port, "lock_owner"), register(port, "lock_peer")
    text = "Плани на суботу"
    assert peer.post_json("/messages/lock_owner", {"body": text})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        context = browser.new_context(viewport={"width": 320, "height": 675}, locale="uk-UA",
                                      is_mobile=True, has_touch=True, reduced_motion="reduce",
                                      service_workers="block")
        page = context.new_page()
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        device = page.context.new_cdp_session(page)
        device.send("WebAuthn.enable")
        device.send("WebAuthn.addVirtualAuthenticator", {"options": {
            "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
            "hasUserVerification": True, "isUserVerified": True,
            "automaticPresenceSimulation": True}})
        page.goto(base + "/messages")
        row = page.locator('a.dialog[href="/messages/lock_peer"]')
        expect(row).to_contain_text(text)
        row.locator("+ .inbox-star + .inbox-more").tap()
        page.locator('.inbox-choice[data-action="hide"]').tap()
        expect(row).to_have_count(0)
        gate = page.locator("#hidden-gate")
        folder = page.locator(".inbox-folder")

        def check_gate():
            expect(gate).to_be_visible()
            expect(page.locator("main")).not_to_contain_text(text)
            expect(row).to_have_count(0)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def close_folder():
            clock = page.locator(".hidden-lock-time")
            expect(clock).to_be_visible()
            expect(clock).to_have_text(re.compile(r"^[0-5]:[0-5][0-9]$"))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator(".hidden-lock-now").tap()
            page.wait_for_url(base + "/messages")
            expect(row).to_have_count(0)

        folder.tap()
        check_gate()
        page.locator("#hidden-password").fill("typing-error")
        with page.expect_response("**/messages/lock/password") as failed:
            page.locator("#hidden-open").tap()
        assert failed.value.status == 403
        expect(page.locator("#hidden-status")).not_to_be_empty()
        check_gate()
        page.locator("#hidden-password").fill("temporary123")
        page.locator("#hidden-open").tap()
        expect(row).to_contain_text(text)
        close_folder()

        # A restored inbox must close an outstanding grant even without a new GET.
        private = context.new_page()
        private.goto(base + "/messages?hidden=1")
        for restored in (True, False):
            private.locator("#hidden-password").fill("temporary123")
            private.locator("#hidden-open").tap()
            expect(private.locator(".hidden-lock-now")).to_be_visible()
            if restored:
                with page.expect_response("**/messages/lock/close") as closed:
                    page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
                assert closed.value.ok
            else:
                page.reload()
            expect(private.locator("#hidden-gate")).to_be_visible()
        private.close()

        # Adding a key on an already signed-in device still requires confirmation.
        page.goto(base + "/settings#passkeys")
        page.locator("#passkey-label").fill("Test authenticator")
        page.locator("#passkey-password").fill("typing-error")
        with page.expect_response("**/settings/passkeys/options") as enrollment:
            page.locator("#passkey-add").tap()
        assert enrollment.value.status == 403
        page.locator("#passkey-password").fill("temporary123")
        with page.expect_response("**/settings/passkeys/register") as registration:
            page.locator("#passkey-add").tap()
        assert registration.value.ok
        expect(page.locator("#passkeys ul")).to_contain_text("Test authenticator")

        page.goto(base + "/messages?hidden=1")
        check_gate()
        # Cancelling the system prompt leaves both entry methods available.
        page.evaluate("""() => {
            navigator.credentials.get = async () => {
                throw new DOMException("test cancelled","NotAllowedError");
            };
        }""")
        page.locator("#hidden-passkey").tap()
        expect(page.locator("#hidden-status")).to_contain_text("не завершено")
        expect(page.locator("#hidden-open")).to_be_enabled()
        page.evaluate("delete navigator.credentials.get")
        check_gate()

        # A cooldown on one method must not disable the other one.
        page.route("**/messages/lock/password", lambda route: route.fulfill(
            status=429, headers={"Retry-After": "25"}, json={"ok": False}), times=1)
        page.locator("#hidden-password").fill("typing-error")
        page.locator("#hidden-open").tap()
        expect(page.locator(".gate-clock")).to_be_visible()
        expect(page.locator("#hidden-open")).to_be_disabled()
        expect(page.locator("#hidden-passkey")).to_be_enabled()
        with page.expect_response("**/messages/lock/passkey") as signed:
            page.locator("#hidden-passkey").tap()
        assert signed.value.ok
        expect(row).to_contain_text(text)
        row.tap()
        expect(page.locator(".conversation")).to_contain_text(text)
        # Closing in one tab clears a different tab, including a gallery and
        # a composer with an unsent draft, without waiting for another poll.
        other = context.new_page()
        other.on("pageerror", lambda error: errors.append(str(error)))
        other.goto(base + "/messages/lock_peer")
        other.locator("textarea[name=body]").fill("Моя чернетка")
        other.locator(".chat-more").tap()
        other.locator(".gallery-open").tap()
        expect(other.locator(".chat-gallery")).to_be_visible()
        page.locator(".chat-back").tap()
        expect(row).to_contain_text(text)
        close_folder()
        expect(other.locator("#hidden-gate")).to_be_visible()
        expect(other.locator("main")).not_to_contain_text(text)
        expect(other.locator("textarea[name=body]")).to_have_count(0)
        other.close()
        page.goto(base + "/messages/lock_peer")
        check_gate()
        expect(page.locator(".conversation")).to_have_count(0)
        # A phone can switch apps while an attachment overlay is open. Headless
        # Chromium keeps all tabs visible, so simulate only the OS visibility signal.
        page.locator("#hidden-passkey").tap()
        expect(page.locator(".conversation")).to_contain_text(text)
        page.locator(".chat-more").tap()
        page.locator(".gallery-open").tap()
        expect(page.locator(".chat-gallery")).to_be_visible()
        with page.expect_response("**/messages/lock/close") as autolock:
            page.evaluate("""() => {
                Object.defineProperty(document, "hidden", {configurable:true, value:true});
                document.dispatchEvent(new Event("visibilitychange"));
            }""")
        assert autolock.value.ok
        check_gate()

        # Offline during manual lock must not leave a modal over the only retry action.
        page.locator("#hidden-passkey").tap()
        expect(page.locator(".conversation")).to_contain_text(text)
        page.locator(".chat-more").tap()
        page.route("**/messages/lock/close", lambda route: route.abort(), times=1)
        page.locator(".hidden-lock-now").tap()
        expect(page.locator(".conversation")).to_be_hidden()
        page.locator(".gate-retry").tap()
        page.wait_for_url(base + "/messages")
        expect(row).to_have_count(0)

        # Restore from the actual hidden list, then recheck after the grant ends.
        folder.tap()
        check_gate()
        page.locator("#hidden-passkey").tap()
        expect(row).to_contain_text(text)
        row.locator("+ .inbox-star + .inbox-more").tap()
        with page.expect_response("**/messages/inbox/organize") as restored_chat:
            page.get_by_role("button", name="Повернути до чатів", exact=True).tap()
        assert restored_chat.value.ok
        expect(row).to_have_count(0)
        expect(folder).to_have_attribute("href", "/messages")
        folder.tap()
        page.wait_for_url(base + "/messages")
        expect(row).to_contain_text(text)
        page.go_back()
        page.wait_for_url(base + "/messages?hidden=1")
        check_gate()
        page.locator(".gate-back").tap()
        expect(row).to_contain_text(text)
        row.tap()
        page.wait_for_url(base + "/messages/lock_peer")
        page.reload()
        expect(gate).to_have_count(0)
        expect(page.locator(".conversation")).to_have_attribute("data-hidden", "0")
        expect(page.locator(".conversation")).to_contain_text(text)
        expect(page.locator(".chat-back")).to_have_attribute("href", "/messages")
        assert not errors, errors
        browser.close()


def test_lock_with_worker(port):
    base = f"http://127.0.0.1:{port}"
    owner, peer = register(port, "worker_owner"), register(port, "worker_peer")
    text = "Забронювати квитки"
    assert peer.post_json("/messages/worker_owner", {"body": text})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                is_mobile=True, has_touch=True, service_workers="allow",
                                user_agent=pw.devices["iPhone 13"]["user_agent"])
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.goto(base + "/messages")
        page.wait_for_function("() => !!navigator.serviceWorker.controller")
        row = page.locator('a.dialog[href="/messages/worker_peer"]')
        row.locator("+ .inbox-star + .inbox-more").tap()
        page.locator('.inbox-choice[data-action="hide"]').tap()
        expect(row).to_have_count(0)
        # Exercise the installed web app's own navigation handler. A
        # freshly loaded page without a worker would miss this regression.
        shortcut = page.locator(".chat-moved a")
        expect(shortcut).to_be_in_viewport(ratio=1)
        expect(shortcut).to_have_attribute("href", "/messages?hidden=1")
        with page.expect_response("**/messages?hidden=1") as navigation:
            page.locator(".inbox-folder").tap()
        assert navigation.value.from_service_worker
        assert navigation.value.status == 200, navigation.value.status
        assert navigation.value.headers["content-type"].startswith("text/html")
        expect(page.locator("#hidden-gate")).to_be_visible()
        expect(page.locator("main")).not_to_contain_text(text)
        page.locator("#hidden-password").fill("temporary123")
        page.locator("#hidden-open").tap()
        expect(row).to_contain_text(text)
        page.locator(".hidden-lock-now").tap()
        page.wait_for_url(base + "/messages")
        expect(row).to_have_count(0)
        page.goto(base + "/messages/worker_peer")
        expect(page.locator("#hidden-gate")).to_be_visible()
        expect(page.locator("main")).not_to_contain_text(text)
        page.locator(".gate-back").tap()
        page.wait_for_url(base + "/messages")
        expect(row).to_have_count(0)
        print("Hidden chats: service worker navigation, password and relock verified")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat-lock.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            test_lock(server.server_port)
            test_lock_with_worker(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
