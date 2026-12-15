"""Exercise the look studio against a disposable server and test accounts."""
import json
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port):
    owner, friend = Client(port), Client(port)
    for client, username in ((owner, "demo_stylist"), (friend, "demo_reader")):
        assert client.request("POST", "/register", data={
            "username": username, "display_name": username,
            "password": "temporary123", "date_of_birth": "1990-01-01",
            "rules_accepted": "1"})[0] == 303

    def save(client, name):
        status, _, data = client.post_json("/looks/save", {"name": name})
        assert status == 201
        return json.loads(data)["id"]

    save(owner, "Приватний")
    public = save(owner, "Вечір у Києві")
    owner.post_json(f"/looks/{public}/publish")
    assert friend.post_json("/avatar/save", {"avatar": {"top_color": "#3fae6a"}})[0] == 200
    save(friend, "Мій ранок")
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in friend.cookies.items()])
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/looks")
        cards = page.locator(".look-preview:visible")
        expect(cards).to_have_count(2)
        assert "Приватний" not in page.content()
        assert not any("avatar3d.js" in r for r in requests)
        search = page.locator(".look-search")
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width":width, "height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":390,"height":844})
        palette = page.locator(".look-palette")
        expect(palette.locator("button")).to_have_count(3)
        page.set_viewport_size({"width":320,"height":844})
        purple = palette.get_by_role("button", name="Фіолетовий")
        purple.press("Space")
        expect(purple).to_be_in_viewport(ratio=0.99)
        expect(cards.locator("h3")).to_have_text("Вечір у Києві")
        purple.press("Space")
        expect(cards).to_have_count(2)
        page.set_viewport_size({"width":390,"height":844})
        before = list(requests)
        green = palette.get_by_role("button", name="Зелений")
        green.press("Enter")
        expect(green).to_have_attribute("aria-pressed", "true")
        expect(cards).to_have_count(1)
        expect(cards.locator("h3")).to_have_text("Мій ранок")
        search.fill("Києві")
        expect(cards).to_have_count(0)
        page.locator(".look-reset").click()
        expect(search).to_be_focused()
        expect(cards).to_have_count(2)
        search.fill("purple @demo_stylist")
        expect(cards).to_have_count(1)
        search.fill("ЗЕЛЕНИЙ джинси")
        expect(cards.locator("h3")).to_have_text("Мій ранок")
        assert requests == before
        search.fill("києві @demo_Stylist джинси")
        expect(cards).to_have_count(1)
        expect(cards.locator("h3")).to_have_text("Вечір у Києві")
        search.fill("невідомий")
        expect(cards).to_have_count(0)
        expect(page.locator(".look-count")).to_contain_text("немає")
        search.press("Escape")
        expect(cards).to_have_count(2)
        page.locator(".look-save-panel summary").click()
        expect(page.locator('[data-testid="look-save"]')).to_be_visible()
        expect(page.locator(".look-save-panel summary + p.muted")).to_be_visible()
        page.locator(".look-save-panel summary").click()
        cards.last.locator("summary").click()
        expect(page.locator('[data-testid="look-publish"]')).to_be_visible()
        expect(page.locator('[data-testid="look-delete"]')).to_be_visible()
        cards.first.locator("h3 a").click()
        page.wait_for_url(url + f"/looks/{public}")
        cards.first.locator("summary").click()
        expect(cards.first.locator(".chip")).to_have_count(6)
        cards.first.locator('[data-testid="look-apply"]').click()
        expect(page.locator("h1")).to_contain_text("Образ приміряно")
        page.goto(url + "/looks")
        page.locator(".look-save-panel summary").click()
        page.locator('.look-save-panel input[name="name"]').fill("Прогулянка")
        page.locator('[data-testid="look-save"]').click()
        expect(cards).to_have_count(3)
        expect(page.locator(".look-preview h3").filter(has_text="Прогулянка")).to_be_visible()
        assert friend.post_json("/avatar/save", {"avatar": {
            "top": "shirt", "bottoms": "trousers", "shoes": "sneakers"}})[0] == 200
        save(friend, "Діловий · П’ятниця")
        page.reload()
        expect(cards).to_have_count(4)
        for query in ("п'ятниця", "ПʼЯТНИЦЯ", "п’ятниця"):
            search.fill(query)
            expect(cards.locator("h3")).to_contain_text("Діловий")
        search.fill("")
        different = cards.filter(has_text="Діловий")
        expect(different.locator(".look-similar")).to_have_count(0)
        source = cards.filter(has_text="Вечір у Києві")
        source.locator("summary").click()
        expect(source.locator(".look-similar")).to_be_visible()
        before = list(requests)
        source.locator(".look-similar").press("Enter")
        expect(cards).to_have_count(2)
        expect(cards.filter(has_text="Вечір у Києві")).to_have_count(0)
        expect(different).to_have_count(0)
        expect(page.locator(".look-reset")).to_be_focused()
        expect(page.locator(".look-similarity")).to_contain_text("Вечір у Києві")
        search.fill("ранок")
        expect(cards.locator("h3")).to_have_text("Мій ранок")
        green.click()
        expect(cards).to_have_count(1)
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert requests == before
        page.set_viewport_size({"width": 320, "height": 510})
        link = cards.locator("h3 a")
        link.evaluate("a => a.scrollIntoView({block:'center', behavior:'instant'})")
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
        initial = page.evaluate("scrollY")
        for use_link in (True, False):
            link.click()
            page.wait_for_url(url + "/looks/*")
            if use_link:
                page.locator('main a[href="/looks"]').click()
            else:
                page.go_back()
            page.wait_for_url(url + "/looks")
            expect(search).to_have_value("ранок", timeout=2500)
            expect(green).to_have_attribute("aria-pressed", "true")
            expect(page.locator(".look-similarity")).to_contain_text("Вечір у Києві")
            expect(cards).to_have_count(1)
            expect(link).to_be_focused()
            expect(link).to_be_in_viewport()
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
            assert abs(page.evaluate("scrollY") - initial) <= 1
        remove = page.locator(".look-similarity")
        expect(remove).to_have_accessible_name("Прибрати фільтр Схожі на «Вечір у Києві»")
        remove.press("Enter")
        expect(remove).to_be_hidden()
        expect(search).to_have_value("ранок")
        expect(green).to_have_attribute("aria-pressed", "true")
        expect(cards).to_have_count(1)
        expect(page.locator(".look-reset")).to_be_focused()
        page.locator(".look-reset").click()
        expect(cards).to_have_count(4)
        source.locator("summary").click()
        source.locator(".look-similar").click()
        remove.click()
        expect(search).to_be_focused()
        expect(cards).to_have_count(4)
        page.reload()
        expect(cards).to_have_count(4)
        expect(search).to_have_value("")
        page.goto(url + f"/looks/{public}")
        page.locator('main a[href="/looks"]').click()
        page.wait_for_url(url + "/looks")
        expect(cards).to_have_count(4)
        page.set_viewport_size({"width": 390, "height": 844})
        search.fill("ранок")
        trigger = cards.locator(".look-expand")
        dialog = page.locator(".look-inspector")
        pending_face = []
        page.route("**/face-morphs.js*", lambda route: pending_face.append(route))
        page.route("**/avatar3d.js*", lambda route: route.abort())
        trigger.click()
        expect(dialog).to_contain_text("3D недоступне")
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        page.unroute("**/avatar3d.js*")
        trigger.press("Enter")
        expect(page.locator('script[src*="avatar3d.js"]')).to_have_count(2)
        assert len(pending_face) == 1
        pending_face[0].continue_()
        page.unroute("**/face-morphs.js*")
        model = dialog.locator("canvas[data-avatar3d-ready]")
        expect(model).to_be_visible(timeout=20000)
        expect(page.locator('script[src*="face-morphs.js"]')).to_have_count(1)
        model.focus()
        front = model.screenshot()
        model.press("ArrowRight")
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
        assert model.screenshot() != front
        zoom = dialog.locator(".wardrobe-camera button")
        zoom.nth(1).click()
        expect(zoom.nth(1)).to_have_attribute("aria-pressed", "true")
        shoes = dialog.get_by_role("button", name="Взуття", exact=True)
        shoes.click()
        expect(shoes).to_have_attribute("aria-pressed", "true")
        expect(zoom.nth(1)).to_have_attribute("aria-pressed", "false")
        for width, height in ((320, 568), (768, 480), (667, 375)):
            page.set_viewport_size({"width": width, "height": height})
            assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
            expect(shoes).to_be_in_viewport(ratio=0.99)
            expect(dialog.get_by_role("button", name="Закрити")).to_be_in_viewport()
        dialog.get_by_role("button", name="Закрити").click()
        expect(dialog).to_have_count(0)
        expect(trigger).to_be_focused()
        expect(search).to_have_value("ранок")
        expect(cards).to_have_count(1)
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
