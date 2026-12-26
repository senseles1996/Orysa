"""Local end-to-end checks for SS27 checkout and opt-in WebRTC co-view."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from relay_peer import assert_relay, install_peer


def check(port, db, relay=False):
    base = f"http://127.0.0.1:{port}"
    alice, bob = register(port, "ss_buyer"), register(port, "ss_friend")
    for user, name in [(alice, "ss_friend"), (bob, "ss_buyer")]:
        assert user.post_json(f"/users/{name}/follow", {})[0] == 200
    with social_app.connect(db) as conn:
        conn.execute("INSERT OR REPLACE INTO wallets(user_id,balance) "
                     "SELECT id, 500 FROM users WHERE username='ss_buyer'")
        conn.commit()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--enable-unsafe-swiftshader", "--use-fake-device-for-media-stream",
            "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
        errors = []

        def new_page():
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                    service_workers="block", reduced_motion="reduce")
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.set_default_timeout(12000)
            install_peer(page, relay)
            page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
            return page

        a = new_page()
        shop = base + "/shop/runway"
        a.goto(shop)
        expect(a.locator(".figure.live")).to_be_visible()
        a.locator('nav a[href="/shop/runway?studio=1"]').click()
        expect(a.locator(".studio-figure.live canvas")).to_be_visible()
        a.locator(".frames button").nth(1).click()
        a.keyboard.press("ArrowRight")
        a.locator(".studio-switch button").last.click()
        expect(a.locator(".spin-control input")).to_have_value("15")
        expect(a.locator(".studio-figure.live canvas")).to_be_visible()
        expect(a.locator(".studio-figure img")).to_have_attribute("alt", "Leo · Raw Edge")
        a.locator("#spin").click()
        expect(a.locator(".spin-control input")).not_to_have_value("15")
        a.locator("#reset-angle").click()
        expect(a.locator(".spin-control input")).to_have_value("0")
        expect(a.locator(".frames button").first).to_have_attribute("aria-pressed", "true")
        a.goto(shop)
        for i in range(6):
            a.locator(".ticks button").nth(i).click()
            expect(a.locator(".figure").nth(i).locator("canvas")).to_be_visible()
            a.locator(".figure.live").click()
            for k in range(3):
                a.locator(".pin").nth(k).click()
                expect(a.locator(".pin.active")).to_be_in_viewport()
                a.keyboard.press("Escape")
            a.keyboard.press("Escape")
        a.locator("#next").click()
        a.locator(".plus").first.click()
        a.locator(".size").first.click()
        a.locator(".add").first.click()
        expect(a.locator(".line")).to_have_count(1)
        a.locator(".line button").click()
        a.keyboard.press("Escape")
        a.locator("#bundle").click()
        expect(a.locator(".bill")).to_contain_text("270 OC")
        a.locator("#checkout").click()
        a.locator('input[name="username"]').fill("ss_buyer")
        a.locator('input[name="password"]').fill("temporary123")
        a.locator('[data-testid="auth-submit"]').click()
        a.wait_for_url(shop)
        expect(a.locator("dialog")).to_be_visible()
        expect(a.locator(".line")).to_have_count(3)
        a.locator("#checkout").click()
        expect(a.locator(".bill")).to_contain_text("230 OC")
        a.locator("#checkout").click()
        a.wait_for_url(base + "/profile/ss_buyer#outfit=1")
        expect(a.locator('.wc-rack [data-piece="1"]')).to_have_attribute("aria-pressed","true",timeout=15000)
        expect(a.locator('.wc-save')).to_be_enabled()
        a.goto(shop)
        expect(a.locator("#bundle")).to_contain_text("Приміряти")
        print("Guest, six looks, studio switch, 18 camera targets, sign-in, debit and fitting passed", flush=True)

        b = new_page()
        b.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in bob.cookies.items()])
        for page in (a,b):
            # Isolate the dedicated runway renderer from the independent
            # animated talking avatar in software-rendered CI.
            page.route("**/static/avatar3d.js*", lambda route: route.abort())
        b.goto(base + "/messages/ss_buyer")
        # Дзвінок стартує одразу при завантаженні сторінки.
        a.goto(base + "/calls/ss_friend")
        b.locator(".incoming-call a").click(timeout=15000)
        b.get_by_role("button", name="Прийняти").click(timeout=30000)
        for page in (a,b):
            expect(page.locator(".call-runway-toggle")).to_be_visible(timeout=30000)
            if relay:
                assert_relay(page, 1, relay)
            page.wait_for_function("""async () => [...(await peerUnderTest.getStats()).values()]
                .some(s => s.type==='inbound-rtp' && s.kind==='audio' && s.bytesReceived>0)""")
        a.locator(".call-runway-toggle").click()
        expect(b.locator(".shared-runway")).to_be_hidden()
        expect(b.locator(".call-runway-toggle")).to_contain_text("Приєднатися")
        b.locator(".call-runway-toggle").click()
        expect(a.locator(".shared-runway small")).to_contain_text("синхронізовано")
        a.locator(".shared-runway button").last.click()
        expect(b.locator(".shared-runway a")).to_have_attribute("href","/shop/runway?look=2")
        for page in (a,b):
            expect(page.locator(".shared-model.live canvas")).to_be_visible()
        b.locator(".shared-runway input").press("End")
        expect(a.locator(".shared-runway input")).to_have_value("180")
        a.locator(".shared-runway button").first.click()
        for page in (a, b):
            expect(page.locator(".shared-runway a")).to_have_attribute("href", "/shop/runway?look=1")
            expect(page.locator(".shared-model.live canvas")).to_be_visible()
            expect(page.locator(".shared-runway input")).to_have_value("0")
        a.locator(".shared-runway input").press("Home")
        expect(b.locator(".shared-runway input")).to_have_value("-180")
        b.locator(".call-runway-toggle").click()
        expect(a.locator(".shared-runway small")).to_contain_text("Очікуємо")
        a.locator("#call-hangup").click()
        for page in (a,b):
            expect(page.locator(".shared-runway")).to_have_count(0,timeout=10000)
        assert not errors, errors
        print("Call opt-in, two models, rotation both ways, leave and teardown passed")
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1", 0, db)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, db)
        finally:
            server.shutdown()
            server.server_close()
