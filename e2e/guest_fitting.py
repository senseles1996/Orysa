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
        page.locator('.basic3d-card:has(canvas[data-item-3d*="dress.glb"]) .item-expand').click()
        expect(page.locator("dialog .item-poster")).to_be_visible()
        expect(page.locator("dialog [role=status]")).to_be_visible(timeout=15000)
        expect(page.locator("dialog .item-poster")).to_be_visible()
        page.locator("dialog .item-tryon").click()
        expect(page.locator(".fit-return strong")).to_have_text("Сукня")
        for width in (320, 390):
            page.set_viewport_size({"width":width, "height":844})
            page.evaluate("w => document.documentElement.dataset.theme = w === 320 ? 'light' : 'dark'", width)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.locator('.auth-card a[href="/register"]').evaluate("""a => {
                const r = a.getBoundingClientRect();
                return r.bottom <= document.querySelector(".bottom-nav").getBoundingClientRect().top;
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
        factor = page.locator(".auth-factor summary")
        expect(otp).to_be_hidden()
        factor.press("Enter")
        expect(otp).to_be_visible()
        otp.fill("123456")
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
        expect(page.locator("#tryon-item")).to_have_value("dress")
        expect(page.locator("#tryon-color")).to_have_value("#c96f8a")
        page.locator(".tryon-back").click()
        page.wait_for_url(url + "/marketplace?cat=items")
        page.goto(url + "/")
        expect(page.locator(".composer")).to_be_visible()
        # Use a disposable Chromium authenticator for this test account only.
        session = page.context.new_cdp_session(page)
        session.send("WebAuthn.enable")
        session.send("WebAuthn.addVirtualAuthenticator", {"options": {
            "protocol":"ctap2", "transport":"internal", "hasResidentKey":True,
            "hasUserVerification":True, "isUserVerified":True,
            "automaticPresenceSimulation":True}})
        page.goto(url + "/settings")
        page.fill("#passkey-label", "Test device")
        page.click("#passkey-add")
        expect(page.locator('form[action^="/settings/passkeys/"][action$="/delete"]')).to_have_count(1)
        page.context.clear_cookies()
        page.goto(url + "/tryon#item=jacket&color=%235a6b8c&from=market")
        expect(page.locator(".fit-return strong")).to_have_text("Куртка")
        page.click("#passkey-login")
        expect(page.locator("#tryon-item")).to_have_value("jacket")
        expect(page.locator("#tryon-color")).to_have_value("#5a6b8c")
        page.context.clear_cookies()
        status, _, data = user.post_json("/settings/2fa/setup", {"password":"temporary123"})
        assert status == 200
        code = social_app.totp_code_at(json.loads(data)["secret"], int(time.time() // 30))
        status, _, data = user.post_json("/settings/2fa/confirm", {"code":code})
        assert status == 200
        page.goto(url + "/login")
        page.fill("input[name=username]", "guest_fit")
        password.fill("temporary123")
        expect(otp).to_be_hidden()
        page.click('[data-testid=auth-submit]')
        expect(page.locator("#form-error")).to_be_visible()
        expect(otp).to_be_visible()
        expect(page.locator(".composer")).to_have_count(0)
        password.fill("temporary123")
        recovery_button.click()
        otp.fill(json.loads(data)["recovery_codes"][0])
        page.click('[data-testid=auth-submit]')
        expect(page.locator(".composer")).to_be_visible()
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
