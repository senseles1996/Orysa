"""Profile wardrobe navigation, draft isolation, accessibility and concurrent saves."""
import json
import os
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    path = "/profile/loft_owner"
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "loft_owner", "display_name": "Орися", "starter_look": "onyx",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303

    def current():
        status, _, body = owner.request("GET", "/api/avatar/loft_owner")
        assert status == 200, body
        return json.loads(body)["avatar"]

    # Check that committing a shirt preserves previously customized features.
    initial = dict(current(), face_width=1.03, build=0.97)
    assert owner.post_json("/avatar/save", {"avatar": initial})[0] == 200
    errors, writes = [], []

    def owner_page(browser, locale):
        page = browser.new_page(locale=locale, viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in owner.cookies.items()])
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: writes.append(req.post_data_json)
                if req.method == "POST" and req.url.endswith("/avatar/save") else None)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.set_default_timeout(8500)
        page.goto(url + path, wait_until="domcontentloaded")
        return page

    def capture(page, name):
        if os.environ.get("WARDROBE_SNAPSHOTS"):
            page.screenshot(path=str(Path(os.environ["WARDROBE_SNAPSHOTS"]) / (name+".png")))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        guest = browser.new_page(service_workers="block")
        guest.goto(url + path + "#wardrobe", wait_until="domcontentloaded")
        expect(guest.locator("[data-collection], .loft-closet, .profile-wardrobe")).to_have_count(0)
        guest.close()
        page = owner_page(browser, "uk-UA")
        page.wait_for_timeout(300)
        capture(page, "owner")
        assert not errors, errors
        page.locator(".loft-wardrobe").click()
        dialog = page.locator(".profile-wardrobe")
        expect(dialog).to_be_visible()
        rack = dialog.locator(".wc-rack button")
        save = dialog.locator(".wc-save")
        compare = dialog.locator(".wc-person")
        photo = dialog.locator(".wc-photos img")
        avatar = dialog.locator(".wc-display canvas[data-avatar-config]")

        def expect_owner(config):
            expect(dialog).to_have_attribute("aria-busy", "false", timeout=15000)
            expect(dialog.locator(".wc-logo")).to_contain_text("@loft_owner")
            expect(photo).to_have_count(0)
            expect(avatar).to_be_visible()
            assert json.loads(avatar.get_attribute("data-avatar-config")) == config

        def compare_coats():
            dialog.locator('[data-slot="coats"]').click()
            expect(rack).to_have_count(4)
            expect(compare).to_have_attribute("aria-pressed", "false")
            expect(avatar).to_be_visible()
            expect(photo).to_have_count(0)
            dialog.locator(".wc-inventory").click()
            compare.click()
            expect(compare).to_have_attribute("aria-pressed", "true")
            expect(photo).to_be_visible()
            expect(save).to_be_hidden()

        # Opening from the profile must keep the owner's existing clothes and
        # face. A campaign photo is a separate, explicitly requested comparison.
        expect(page).to_have_url(url + path + "#wardrobe")
        expect(dialog.locator('[data-piece="shirt"]')).to_have_attribute("aria-pressed", "true")
        expect_owner(initial)
        expect(compare).to_be_hidden()
        expect(save).to_be_disabled()
        expect(save).to_have_text("Збережено")
        capture(page, "phone")
        dialog.locator(".piece-pin").click()
        expect(dialog.locator(".piece-pin")).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("Escape")
        expect(dialog.locator(".piece-pin")).to_have_attribute("aria-pressed", "false")
        expect_owner(initial)
        compare_coats()
        expect(rack.first).to_have_attribute("aria-pressed", "true")
        capture(page, "campaign")
        dialog.locator(".piece-pin").click()
        expect(dialog.locator(".piece-pin")).to_have_attribute("aria-pressed","true")
        capture(page, "zoom")
        page.keyboard.press("Escape")
        expect(dialog).to_be_visible()
        page.mouse.move(305, 230)
        page.mouse.down()
        page.mouse.move(45, 250, steps=6)
        page.mouse.up()
        expect(rack.nth(1)).to_have_attribute("aria-pressed","true")
        page.keyboard.press("End")
        expect(rack.last).to_have_attribute("aria-pressed","true")
        dialog.locator(".wc-close").click()
        expect(dialog).to_be_hidden()
        assert not writes and current() == initial
        page.locator(".loft-wardrobe").click()
        expect_owner(initial)
        compare_coats()
        page.evaluate("""() => {
          const list=document.querySelectorAll('.wc-rack button');
          for(const i of [1,3,1,2]) list[i].click();
        }""")
        expect(rack.nth(2)).to_have_attribute("aria-pressed","true")
        assert urlsplit(photo.get_attribute("src")).path == "/static/sofia-2.webp"
        expect(dialog.locator(".wc-shop")).to_have_attribute("href","/shop?piece=sofia_lilac")
        for width, height in [(320,568),(844,390),(1280,800),(390,844)]:
            page.set_viewport_size({"width":width,"height":height})
            capture(page, "layout-"+str(width))
            assert dialog.evaluate("d=>d.scrollWidth<=d.clientWidth && d.scrollHeight<=d.clientHeight")
            expect(rack.last).to_be_in_viewport()
        expect(save).to_be_hidden()
        compare.click()
        expect(compare).to_have_attribute("aria-pressed", "false")
        lilac = dict(initial, top="sofia_lilac", top_color="#aa93cd")
        expect_owner(lilac)
        expect(save).to_be_enabled()
        assert not writes and current() == initial
        page.route("**/avatar/save",lambda r:r.abort(), times=1)
        save.click()
        expect(save).to_be_enabled()
        expect(dialog.locator(".wc-message")).to_contain_text("Спробуйте")
        save.click()
        expect(save).to_have_text("Збережено")
        assert current() == lilac
        page.goto(url + "/me?tab=wardrobe")
        expect(rack.nth(2)).to_have_attribute("aria-pressed","true")
        expect_owner(lilac)
        expect(compare).to_have_attribute("aria-pressed", "false")
        expect(save).to_be_disabled()
        dialog.locator(".wc-close").click()
        expect(page.locator(".wc-cover img")).to_have_count(0)
        hero = page.locator("#world-room [data-avatar-hero]")
        assert json.loads(hero.get_attribute("data-avatar-3d")) == lilac
        capture(page, "saved")
        page.locator("#pm-studio-tab").click()
        page.locator('[data-tab="style"]').click()
        page.locator("a.pm-garments").click()
        expect(dialog).to_be_visible()
        dialog.locator(".wc-close").click()
        expect(page).to_have_url(url+path+"#studio")
        expect(page.locator('[data-tab="style"]')).to_have_attribute("aria-selected","true")
        page.goto(url+path+"#world-room")
        page.locator(".loft-room-closet").click()
        expect(dialog).to_be_visible()
        changed = dict(current(), face_width=1.01)
        assert owner.post_json("/avatar/save", {"avatar":changed})[0] == 200
        rack.last.click()
        save.click()
        expect(dialog.locator(".wc-message")).to_contain_text("Оновіть")
        assert current() == changed
        page.goto(url+"/me?tab=wardrobe&piece=sofia_bomber")
        expect(page).to_have_url(url+path+"#piece=sofia_bomber")
        expect(rack.nth(1)).to_have_attribute("aria-pressed","true")
        expect(compare).to_have_attribute("aria-pressed", "false")
        expect_owner(dict(changed, top="sofia_bomber", top_color="#444550"))
        dialog.locator(".wc-inventory").click()
        dialog.locator('[data-slot="models"]').click()
        dialog.locator('[data-piece="dress"]').click()
        expect(dialog.locator('[data-piece="dress"]')).to_have_attribute("aria-pressed","true")
        expect(dialog.locator(".wc-save")).to_be_hidden()
        expect(dialog.locator(".wc-shop")).to_have_attribute("href","/marketplace?cat=items")
        dialog.locator('[data-slot="top"]').click()
        dialog.locator('[data-piece="hoodie"]').click()
        expect(dialog.locator('[data-piece="hoodie"]')).to_have_attribute("aria-pressed","true")
        expect(dialog.locator(".wc-save")).to_be_disabled()
        expect(dialog.locator(".wc-buy")).to_be_visible()
        expect_owner(dict(changed, top="hoodie", top_color="#d2b89c"))
        capture(page,"item")
        # Browsing a different slot must not put a paid hoodie in the cart.
        dialog.locator('[data-slot="bottoms"]').click()
        expect_owner(changed)
        expect(dialog.locator(".wc-buy")).to_be_hidden()
        dialog.locator('[data-slot="top"]').click()
        dialog.locator('[data-piece="orysa_loop"]').click()
        expect(dialog.locator(".wc-save")).to_be_enabled()
        expect(compare).to_be_hidden()
        pending = dict(changed, top="orysa_loop", top_color="#ffffff")
        expect_owner(pending)
        # A runway outfit or a read-only item must not replace a pending shirt.
        dialog.locator('[data-slot="looks"]').click()
        expect_owner(dict(changed, **social_app.runway.outfit(0)))
        expect(save).to_be_disabled()
        expect(compare).to_have_attribute("aria-pressed", "false")
        compare.click()
        expect(compare).to_have_attribute("aria-pressed", "true")
        expect(save).to_be_hidden()
        expect(dialog.locator(".wc-display.wc-runway")).to_be_visible()
        for w,h in [(390,844),(568,320),(844,390)]:
            page.set_viewport_size({"width":w,"height":h})
            box=dialog.locator(".wc-runway").bounding_box()
            panel=dialog.locator(".wc-bottom").bounding_box()
            assert box["y"]>=-1 and box["y"]+box["height"]<=h+1, box
            assert box["x"]+box["width"]<=panel["x"]+1 or box["y"]+box["height"]<=panel["y"]+1, (box,panel)
        page.set_viewport_size({"width":390,"height":844})
        dialog.locator('[data-slot="models"]').click()
        expect(dialog.locator('[data-piece="dress"]')).to_have_attribute("aria-pressed","true")
        dialog.locator('[data-slot="coats"]').click()
        expect(dialog.locator('[data-piece="sofia_bomber"]')).to_have_attribute("aria-pressed","true")
        dialog.locator('[data-slot="top"]').click()
        expect(dialog.locator('[data-piece="orysa_loop"]')).to_have_attribute("aria-pressed","true")
        expect(save).to_be_enabled()
        expect_owner(pending)
        dialog.locator(".wc-close").click()
        # A single piece from a runway set keeps its runway colour and does
        # not silently preview or purchase the rest of that set.
        page.goto(url + "/me?tab=wardrobe&piece=sweater&runway=1")
        expect(page).to_have_url(url + path + "#piece=sweater&runway=1")
        expect_owner(dict(changed, top="sweater", top_color="#22252a"))
        expect(dialog.locator(".wc-shop")).to_have_attribute("href", "/shop?piece=sweater&look=1")
        expect(save).to_be_disabled()
        dialog.locator(".wc-close").click()
        assert current() == changed
        assert not errors, errors
        browser.close()
        print("Profile, campaign coats, direct links, gestures, draft, retry and conflict passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
