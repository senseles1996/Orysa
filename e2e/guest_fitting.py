"""Verify a guest can resume a selected marketplace item after sign-in."""
from pathlib import Path
from shutil import which
import json
import time
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_signed_in_composer(page):
    # The feed now opens the editor from the Create menu.
    expect(page.locator('.bottom-nav a[href="/profile/guest_fit"]')).to_be_visible()
    page.locator(".fluid-plus").click()
    page.locator('[data-create="post"]').click()
    expect(page.locator(".composer textarea[name=body]")).to_be_visible()


def check_passkey_retry(page, url):
    """Return to the same fitting link after a cancelled or interrupted prompt."""
    login_url = page.url
    page.goto(url + "/language/en")
    deferred = []
    page.route("**/static/passkeys.js*", lambda route: deferred.append(route), times=1)
    page.goto(login_url, wait_until="commit")
    button = page.locator("#passkey-login")
    status = page.locator("#passkey-status")
    expect(button).to_be_attached()
    expect(button).to_be_hidden()
    expect(page.locator("[data-testid=auth-submit]")).to_be_enabled()
    deferred.pop().continue_()
    expect(button).to_be_visible()
    expect(page.locator(".to-top")).to_have_count(0)
    expect(page.locator(".fit-return strong")).to_have_text("Jacket")

    # Hold the first browser prompt, then restore the real virtual authenticator.
    page.evaluate("""() => {
        const get = navigator.credentials.get.bind(navigator.credentials);
        navigator.credentials.get = () => new Promise((_, reject) => {
            window.cancelPasskey = () => {
                navigator.credentials.get = get;
                reject(new DOMException("Cancelled", "NotAllowedError"));
            };
        });
    }""")
    challenges = []
    page.on("request", lambda r: challenges.append(r) if r.url.endswith("/login/passkey/options") else None)
    button.click()
    page.wait_for_function("typeof window.cancelPasskey === 'function'")
    expect(button).to_be_disabled()
    expect(button).to_have_attribute("aria-busy", "true")
    expect(status).to_have_text("Waiting for your passkey…")
    button.dispatch_event("click")
    page.evaluate("window.cancelPasskey()")
    expect(status).to_have_text("Sign-in cancelled.")
    expect(button).to_be_enabled()
    assert not button.get_attribute("aria-busy")
    assert len(challenges) == 1

    page.route("**/login/passkey/options", lambda route: route.abort(), times=1)
    button.click()
    expect(status).to_have_text("Something went wrong. Please try again.")
    expect(button).to_be_enabled()
    button.click()
    page.wait_for_url(url + "/profile/guest_fit#piece=jacket", wait_until="domcontentloaded", timeout=20000)
    assert len(challenges) == 3


def check(port):
    url = f"http://localhost:{port}"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "guest_fit", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.set_default_timeout(10000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/register")
        expect(page.locator(".to-top")).to_have_count(0)
        page.evaluate("document.documentElement.dataset.theme = 'light'")
        new_password = page.locator('input[autocomplete="new-password"]')
        expect(new_password).to_be_visible()
        page.locator(".auth-password button").click()
        expect(new_password).to_have_attribute("type", "text")
        page.evaluate("""() => {
            Object.defineProperty(document, "hidden", {value:true, configurable:true});
            document.dispatchEvent(new Event("visibilitychange"));
            delete document.hidden;
        }""")
        expect(new_password).to_have_attribute("type", "password")
        page.goto(url + "/login#item=unknown&color=%23abcdef&from=market")
        expect(page.locator(".fit-return")).to_have_count(0)
        expect(page.locator(".auth-card form")).to_have_attribute("action", "/login")
        resources = []
        page.on("request", lambda req: resources.append(req.url))
        page.goto(url + "/marketplace")
        posters = page.locator(".basic3d-stage .item-poster")
        expect(posters).to_have_count(6)
        for poster in posters.all():
            poster.scroll_into_view_if_needed()
            poster.evaluate("img => img.decode()")
            assert poster.evaluate("img => img.naturalWidth === 192 && img.naturalHeight === 192")
        assert not any(".glb" in resource or "avatar3d.js" in resource for resource in resources)
        page.goto(url + "/marketplace?cat=items")
        page.get_by_role("button", name="Оглянути в 3D · Сукня", exact=True).click()
        expect(page.locator("dialog .item-poster")).to_be_visible()
        # Preview-only dresses link to the catalog. Old try-on links still
        # arrive through the sign-in screen and resume in the wardrobe.
        expect(page.locator('dialog a[href="/shop?slot=top"]')).to_be_visible()
        page.goto(url + "/tryon#item=dress&color=%23c96f8a&from=market")
        expect(page.locator(".fit-return strong")).to_have_text("Сукня")
        for width in (320, 390):
            page.set_viewport_size({"width":width, "height":844})
            page.evaluate("w => document.documentElement.dataset.theme = w === 320 ? 'light' : 'dark'", width)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator('.auth-card a[href="/register"]').evaluate("""a => {
                const r = a.getBoundingClientRect();
                return r.bottom <= innerHeight;
            }""")
        page.fill('input[name=username]', "guest_fit")
        password = page.locator("input[name=password]")
        reveal = page.get_by_role("button", name="Показати пароль")
        reveal.click()
        expect(password).to_have_attribute("type", "text")
        reveal.click()
        expect(password).to_have_attribute("type", "password")
        otp = page.locator("input[name=totp_code]")
        recovery_button = page.get_by_role("button", name="Резервний код")
        factor = page.locator(".entry-help summary")
        expect(otp).to_be_hidden()
        factor.press("Enter")
        expect(otp).to_be_visible()
        otp.fill("123456")
        factor.click()
        expect(otp).to_be_hidden()
        expect(otp).to_have_value("")
        # Password managers can populate the one-time-code field while collapsed.
        otp.evaluate("""field => {
            field.value = '123456';
            field.dispatchEvent(new Event('input', {bubbles: true}));
        }""")
        expect(otp).to_be_visible()
        expect(otp).to_have_value("123456")
        factor.click()
        expect(otp).to_have_value("")
        factor.click()
        recovery_button.click()
        expect(otp).to_have_attribute("inputmode", "text")
        expect(otp).to_be_focused()
        page.get_by_role("button", name="Код 2FA").click()
        expect(otp).to_have_attribute("inputmode", "numeric")
        page.fill('input[name=password]', "incorrect123")
        page.click('[data-testid=auth-submit]')
        expect(page.locator("#form-error")).to_be_visible()
        expect(otp).to_be_hidden()
        expect(page.locator(".fit-return")).to_contain_text("Сукня")
        page.fill('input[name=password]', "temporary123")
        page.click('[data-testid=auth-submit]')
        page.wait_for_url(url + "/profile/guest_fit#piece=dress", wait_until="domcontentloaded", timeout=20000)
        page.goto(url + "/")
        check_signed_in_composer(page)
        # Use a disposable Chromium authenticator for this test account only.
        session = page.context.new_cdp_session(page)
        session.send("WebAuthn.enable")
        session.send("WebAuthn.addVirtualAuthenticator", {"options": {
            "protocol":"ctap2", "transport":"internal", "hasResidentKey":True,
            "hasUserVerification":True, "isUserVerified":True,
            "automaticPresenceSimulation":True}})
        page.goto(url + "/settings")
        page.locator("#passkeys > summary").click()
        page.fill("#passkey-label", "Test device")
        page.fill("#passkey-password", "temporary123")
        page.click("#passkey-add")
        expect(page.locator('form[action^="/settings/passkeys/"][action$="/delete"]')).to_have_count(1)
        page.context.clear_cookies()
        page.goto(url + "/tryon#item=jacket&color=%235a6b8c&from=market")
        expect(page.locator(".fit-return strong")).to_have_text("Куртка")
        check_passkey_retry(page, url)
        page.context.clear_cookies()
        status, _, data = user.post_json("/settings/2fa/setup", {"password":"temporary123"})
        assert status == 200
        code = social_app.totp_code_at(json.loads(data)["secret"], int(time.time() // 30))
        status, _, data = user.post_json("/settings/2fa/confirm", {"code":code})
        assert status == 200
        page.goto(url + "/login")
        page.fill("input[name=username]", "guest_fit")
        password.fill("temporary123")
        # Let the server request the second factor after a valid password.
        expect(otp).to_be_hidden()
        page.click('[data-testid=auth-submit]')
        expect(page.locator("#form-error")).to_be_visible()
        expect(otp).to_be_visible()
        expect(page.locator(".composer")).to_have_count(0)
        password.fill("temporary123")
        recovery_button.click()
        otp.fill(json.loads(data)["recovery_codes"][0])
        page.click('[data-testid=auth-submit]')
        check_signed_in_composer(page)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
