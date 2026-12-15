"""Test people discovery, pack disclosure, handles and subscription state."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_app import Client, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = Client(port)
    for index, name in enumerate(["Я", "МартаДовгеІмяБезПробілів", "Іван", "Наталя", "Софія"]):
        client = Client(port) if index else owner
        assert client.request("POST", "/register", data={
            "username": "person_demo_" + str(index), "display_name": name, "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width":390,"height":844},locale="uk-UA",service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.goto(base + "/people")
        expect(page.locator(".person-photo canvas.poster-ready").first).to_be_visible(timeout=60000)
        summary = page.locator(".people-packs summary")
        expect(page.locator(".starter-packs")).to_be_hidden()
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            page.evaluate("t => document.documentElement.dataset.theme=t", "light" if width==320 else "dark")
            summary.click()
            expect(page.locator(".pack-card button")).to_have_count(3)
            assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
                [...document.querySelectorAll('.pack-card button,.person-card button,.person-sub,.person-card .author-name')]
                  .every(el => el.scrollWidth <= el.clientWidth+1 && el.scrollHeight <= el.clientHeight+1)"""), width
            summary.press("Enter")
            expect(page.locator(".starter-packs")).to_be_hidden()
        page.set_viewport_size({"width": 390, "height": 844})
        button = page.locator('[data-follow="person_demo_4"]')
        label = page.locator('a[href="/profile/person_demo_4"] .person-sub')
        button.click()
        expect(label).to_contain_text("1 підписник")
        button.click()
        expect(label).to_contain_text("0 підписників")
        page.locator('.search-form input[name="q"]').fill("@person_demo_4")
        page.locator(".search-form button").click()
        page.wait_for_url(base + "/people?q=person_demo_4")
        expect(page.locator(".person-card")).to_have_count(1)
        page.locator(".person-photo").click()
        page.wait_for_url(base + "/profile/person_demo_4")
        people = page.locator('.bottom-nav a[href="/people"]')
        page.locator('.world-tabs a[href="#world-wardrobe"]').click()
        people.click()
        page.wait_for_url(base + "/people?q=person_demo_4")
        expect(page.locator(".person-photo")).to_be_focused()
        expect(page.locator(".search-form input[name=q]")).to_have_value("person_demo_4")
        assert page.evaluate("!history.state?.peopleReturn")

        page.emulate_media(reduced_motion="reduce")
        page.set_viewport_size({"width": 320, "height": 510})
        page.goto(base + "/people")
        summary.click()
        last = page.locator('a.person-photo[href="/profile/person_demo_1"]')
        page.wait_for_function("!document.querySelector('.people-packs').getAnimations().length")
        last.evaluate("el => el.scrollIntoView({block:'center',behavior:'instant'})")
        # Measure at activation, after Playwright scrolls the target into view.
        last.evaluate("""el => el.addEventListener('click', () => {
            sessionStorage.setItem('testClickY', el.getBoundingClientRect().top);
        }, {once: true})""")
        last.click()
        page.wait_for_url(base + "/profile/person_demo_1")
        page.go_back()
        expect(last).to_be_focused()
        expect(page.locator(".starter-packs")).to_be_visible()
        page.wait_for_timeout(700)  # Check the final position after deferred row layout.
        top = float(page.evaluate("sessionStorage.getItem('testClickY')"))
        restored = last.bounding_box()["y"]
        assert abs(restored - top) < 3, (top, restored)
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
