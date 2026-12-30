"""Profile model selection, garment layouts, paid sets and concurrent saves."""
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
from test_personal_format import AVATAR_JS


def check(port, db_path):
    url = f"http://127.0.0.1:{port}"
    path = "/profile/loft_owner"
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "loft_owner", "display_name": "Орися", "starter_look": "onyx",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303

    # Test currency in the disposable local database only.
    with social_app.connect(db_path) as conn:
        uid = conn.execute("SELECT id FROM users WHERE username='loft_owner'").fetchone()[0]
        conn.execute("INSERT OR REPLACE INTO wallets(user_id,balance) VALUES (?,1000)", (uid,))
        conn.commit()

    def current():
        status, _, body = owner.request("GET", "/api/avatar/loft_owner")
        assert status == 200, body
        return json.loads(body)["avatar"]

    # Check that committing a shirt preserves previously customized features.
    initial = dict(current(), face_width=1.03, build=0.97)
    assert owner.post_json("/avatar/save", {"avatar": initial})[0] == 200
    errors, writes, orders = [], [], []

    def owner_page(browser, locale):
        page = browser.new_page(locale=locale, viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in owner.cookies.items()])
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: writes.append(req.post_data_json)
                if req.method == "POST" and req.url.endswith("/avatar/save") else None)
        page.on("request", lambda req: orders.append(req.post_data_json)
                if req.method == "POST" and req.url.endswith(("/shop/checkout", "/shop/buy")) else None)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.set_default_timeout(25000)
        page.goto(url + path, wait_until="domcontentloaded")
        return page

    def capture(page, name):
        if os.environ.get("WARDROBE_SNAPSHOTS"):
            page.screenshot(path=str(Path(os.environ["WARDROBE_SNAPSHOTS"]) / (name+".png")))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"), args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        guest = browser.new_page(service_workers="block")
        guest.goto(url + path + "#wardrobe", wait_until="domcontentloaded")
        expect(guest.locator("[data-collection], .loft-closet, .profile-wardrobe")).to_have_count(0)
        expect(guest.locator("#world-room [data-avatar-hero]")).to_have_count(0)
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
        buy = dialog.locator(".wc-buy")
        offer = dialog.locator("#wc-offer")
        identity = dialog.locator(".wc-logo small")
        pin = dialog.locator(".piece-pin")
        layout = dialog.locator(".wc-layout")
        models = dialog.locator('.wc-rack[data-mode="choose"] button[data-model]')

        def expect_profile():
            expect(dialog.locator(".wc-logo")).to_contain_text("@loft_owner")
            expect(page.locator("#world-room [data-avatar-hero]")).to_have_count(0)
            expect(dialog.locator("[data-avatar-editor]")).to_have_count(0)
            expect(photo).to_have_count(0)

        def expect_chooser(live=False):
            expect(models).to_have_count(4, timeout=15000)
            expect(models).to_have_text(["Марта", "Денис", "Соломія", "Максим"])
            for index, number in enumerate((15,17,16,25)):
                expect(models.nth(index)).to_have_attribute("data-model", str(number))
            if live:
                expect(dialog.locator(".wc-studio-host .pm-figure.live canvas")).to_be_visible()
            else:
                expect(dialog.locator(".wc-display img")).to_be_visible()
            expect(dialog.locator(".wc-create")).to_be_visible()
            expect(compare).to_be_hidden()
            expect(layout).to_have_count(0)
            expect_profile()

        def expect_layout(*items, config=None):
            expect(layout).to_be_visible()
            for key in items:
                expect(layout.locator(f'[data-item="{key}"]')).to_be_visible()
            if config is not None:
                assert json.loads(layout.get_attribute("data-config")) == config
            expect_profile()

        def slot(name):
            if not dialog.locator("#wc-tabs").is_visible():
                dialog.locator(".wc-inventory").click()
            dialog.locator(f'#wc-tabs [data-slot="{name}"]').click()

        def compare_coats():
            slot("coats")
            expect(rack).to_have_count(4)
            expect(compare).to_have_attribute("aria-pressed", "false")
            expect_layout(dialog.locator('.wc-rack [aria-pressed="true"]').get_attribute("data-piece"))
            if dialog.locator("#wc-tabs").is_visible():
                dialog.locator(".wc-inventory").click()
            compare.click()
            expect(compare).to_have_attribute("aria-pressed", "true")
            expect(photo).to_be_visible()
            expect(save).to_be_hidden()

        # With no pinned model, choosing a preview must never publish one.
        expect(page).to_have_url(url + path + "#wardrobe")
        expect_chooser()
        capture(page, "phone")
        choice = dialog.locator('.wc-rack [data-model="16"]')
        choice.click()
        expect(choice).to_have_attribute("aria-pressed", "true")
        expect(identity).to_have_text("Огляд · Соломія")
        expect(dialog.locator(".wc-create")).to_have_attribute("href", "/me?tab=studio&look=16")
        assert urlsplit(dialog.locator(".wc-display img").get_attribute("src")).path == "/static/portrait-16.webp"
        dialog.locator(".wc-create").click()
        expect(page.locator("#portrait-editor")).to_be_visible()
        expect(page.locator('[data-key="model"][data-value="16"]')).to_have_attribute("aria-pressed", "true")
        assert not writes and current() == initial
        page.goto(url + path + "#wardrobe")
        expect_chooser()
        slot("top")
        expect(dialog.locator('[data-piece="shirt"]')).to_have_attribute("aria-pressed", "true")
        expect_layout("shirt", config=initial)
        expect(compare).to_be_hidden()
        expect(save).to_be_disabled()
        capture(page, "garments")
        pin.click()
        expect(pin).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("Escape")
        expect(pin).to_have_attribute("aria-pressed", "false")
        expect_layout("shirt")
        slot("shoes")
        expect_layout(initial["shoes"], config=initial)
        compare_coats()
        expect(rack.first).to_have_attribute("aria-pressed", "true")
        capture(page, "campaign")
        dialog.locator(".piece-pin").click()
        expect(dialog.locator(".piece-pin")).to_have_attribute("aria-pressed","true")
        capture(page, "zoom")
        pin.click()
        expect(pin).to_have_attribute("aria-pressed", "false")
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
        expect_chooser()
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
        expect_layout("sofia_lilac", config=lilac)
        expect(save).to_be_enabled()
        assert not writes and current() == initial
        page.route("**/avatar/save",lambda r:r.abort(), times=1)
        save.click()
        expect(save).to_be_enabled()
        expect(dialog.locator(".wc-message")).to_contain_text("Спробуйте")
        save.click()
        expect(dialog).to_have_attribute("aria-busy", "false")
        expect(save).to_be_disabled()
        assert current() == lilac
        page.goto(url + "/me?tab=wardrobe")
        expect_chooser()
        assert page.locator("#world-room").evaluate("e=>JSON.parse(e.dataset.collection).outfit") == lilac
        slot("coats")
        expect(rack.nth(2)).to_have_attribute("aria-pressed","true")
        expect_layout("sofia_lilac")
        expect(compare).to_have_attribute("aria-pressed", "false")
        expect(save).to_be_disabled()
        dialog.locator(".wc-close").click()
        expect(page.locator(".wc-cover img")).to_have_count(0)
        expect(page.locator("#world-room [data-avatar-hero]")).to_have_count(0)
        capture(page, "saved")
        page.locator("#pm-studio-tab").click()
        page.locator('[data-tab="style"]').click()
        page.locator("a.pm-garments").click()
        expect_chooser()
        dialog.locator(".wc-close").click()
        expect(page).to_have_url(url+path+"#studio")
        expect(page.locator('[data-tab="style"]')).to_have_attribute("aria-selected","true")
        page.goto(url+path+"#world-room")
        actor = page.locator("#world-room .pm-set")
        expect(actor.locator(".pm-figure.live canvas")).to_be_visible(timeout=20000)
        actor.evaluate("el=>{window.draftCanvas=el.querySelector('canvas')}")
        actor.locator('[data-guide="light"]').click()
        actor.locator('[data-guide="frame"]').click()
        actor.locator(".pm-touch").press("ArrowRight")
        angle = actor.locator(".pm-touch").get_attribute("aria-valuenow")
        light = actor.get_attribute("data-light")
        page.locator(".loft-room-closet").click()
        expect_chooser(live=True)
        assert dialog.evaluate("el=>el.querySelector('canvas')===window.draftCanvas")
        chosen = dialog.locator('.wc-rack [aria-pressed="true"]').get_attribute("data-model")
        models.nth(1 if chosen=="15" else 0).click()
        expect(dialog.locator(".wc-chooser img")).to_be_visible()
        dialog.locator(f'.wc-rack [data-model="{chosen}"]').click()
        expect_chooser(live=True)
        expect(dialog.locator(".pm-set")).to_have_attribute("data-light",light)
        dialog.locator(".pm-touch").press("ArrowRight")
        dialog.locator(".wc-close").click()
        expect(actor).to_have_attribute("data-frame","1")
        expect(actor).to_have_attribute("data-light",light)
        expect(actor.locator(".pm-touch")).to_have_attribute("aria-valuenow",angle)
        assert actor.evaluate("el=>el.querySelector('canvas')===window.draftCanvas")
        page.locator(".loft-room-closet").click()
        expect_chooser(live=True)
        slot("coats")
        expect_layout("sofia_lilac")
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
        expect_layout("sofia_bomber", config=dict(changed, top="sofia_bomber", top_color="#444550"))
        slot("models")
        dialog.locator('[data-piece="dress"]').click()
        expect(dialog.locator('[data-piece="dress"]')).to_have_attribute("aria-pressed","true")
        expect(dialog.locator(".wc-save")).to_be_hidden()
        expect(dialog.locator(".wc-shop")).to_have_attribute("href","/marketplace?cat=items")
        slot("top")
        dialog.locator('[data-piece="hoodie"]').click()
        expect(dialog.locator('[data-piece="hoodie"]')).to_have_attribute("aria-pressed","true")
        expect(dialog.locator(".wc-save")).to_be_disabled()
        expect(dialog.locator(".wc-buy")).to_be_visible()
        expect(offer).to_have_text("До колекції · 3D-образ не зміниться")
        expect(buy).to_have_attribute("aria-describedby", "wc-offer")
        expect_layout("hoodie", config=dict(changed, top="hoodie", top_color="#d2b89c"))
        capture(page,"item")
        # Browsing a different slot must not put a paid hoodie in the cart.
        slot("bottoms")
        expect_layout(changed["bottoms"], config=changed)
        expect(layout.locator('[data-item="hoodie"]')).to_have_count(0)
        expect(dialog.locator(".wc-buy")).to_be_hidden()
        expect(offer).to_be_hidden()
        slot("top")
        dialog.locator('[data-piece="orysa_loop"]').click()
        expect(dialog.locator(".wc-save")).to_be_enabled()
        expect(compare).to_be_hidden()
        pending = dict(changed, top="orysa_loop", top_color="#ffffff")
        expect_layout("orysa_loop", config=pending)
        # A runway outfit or a read-only item must not replace a pending shirt.
        slot("looks")
        assert rack.evaluate_all("bs => bs.map(b => b.dataset.piece)") == ["2","3","4","6"]
        assert rack.evaluate_all("bs => bs.map(b => new URL(b.querySelector('img').src).pathname)") == [
            f"/static/portrait-{number}.webp" for number in (15,17,16,17)]
        dialog.locator('[data-piece="4"]').click()
        runway = dict(changed, **social_app.runway.outfit(3))
        expect_layout("jacket", "cargo", "boots", config=runway)
        expect(save).to_be_disabled()
        expect(compare).to_have_attribute("aria-pressed", "false")
        compare.click()
        expect(compare).to_have_attribute("aria-pressed", "true")
        expect(save).to_be_hidden()
        expect(dialog.locator(".wc-display.wc-runway")).to_be_visible()
        assert urlsplit(dialog.locator(".wc-runway img").get_attribute("src")).path == "/static/portrait-16.webp"
        for w,h in [(390,844),(568,320),(844,390)]:
            page.set_viewport_size({"width":w,"height":h})
            # Device emulation can deliver the landscape media query before
            # dynamic viewport units adopt the new visual viewport.
            page.wait_for_function("""([w,h])=>innerWidth===w && innerHeight===h &&
              Math.round(visualViewport.width)===w && Math.round(visualViewport.height)===h""",arg=[w,h])
            page.evaluate("()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")
            box=dialog.locator(".wc-runway").bounding_box()
            panel=dialog.locator(".wc-bottom").bounding_box()
            assert box["y"]>=-1 and box["y"]+box["height"]<=h+1, box
            assert box["x"]+box["width"]<=panel["x"]+1 or box["y"]+box["height"]<=panel["y"]+1, (box,panel)
        page.set_viewport_size({"width":390,"height":844})
        slot("models")
        expect(dialog.locator('[data-piece="dress"]')).to_have_attribute("aria-pressed","true")
        slot("coats")
        expect(dialog.locator('[data-piece="sofia_bomber"]')).to_have_attribute("aria-pressed","true")
        slot("top")
        expect(dialog.locator('[data-piece="orysa_loop"]')).to_have_attribute("aria-pressed","true")
        expect(save).to_be_enabled()
        expect_layout("orysa_loop", config=pending)
        dialog.locator(".wc-close").click()
        # A single piece from a runway set keeps its runway colour and does
        # not silently preview or purchase the rest of that set.
        page.goto(url + "/me?tab=wardrobe&piece=sweater&runway=1")
        expect(page).to_have_url(url + path + "#piece=sweater&runway=1")
        expect_layout("sweater", config=dict(changed, top="sweater", top_color="#22252a"))
        expect(dialog.locator(".wc-shop")).to_have_attribute("href", "/shop?piece=sweater&look=1")
        expect(save).to_be_disabled()
        dialog.locator(".wc-close").click()
        assert current() == changed
        assert not orders

        # An underfunded set has a missions shortcut and a separate shortfall.
        # Return to the exact outfit without a charge or profile change.
        with social_app.connect(db_path) as conn:
            conn.execute("UPDATE wallets SET balance=20 WHERE user_id=?", (uid,))
            conn.commit()
        page.goto(url + "/me?tab=wardrobe&runway=4")
        expect(buy).to_have_text("До місій")
        expect(offer).to_have_text("Ціна 630 OC · Бракує 610 OC")
        for w, h in [(320, 568), (568, 320), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            expect(buy).to_be_in_viewport(ratio=.99)
            expect(offer).to_be_in_viewport(ratio=.99)
        buy.click()
        expect(page).to_have_url(url + "/missions#outfit=4")
        page.locator(".mission-return").click()
        expect(page).to_have_url(url + path + "#outfit=4")
        expect(buy).to_have_text("До місій")
        assert not orders and current() == changed
        with social_app.connect(db_path) as conn:
            assert conn.execute("SELECT balance FROM wallets WHERE user_id=?", (uid,)).fetchone()[0] == 20
            conn.execute("UPDATE wallets SET balance=1000 WHERE user_id=?", (uid,))
            conn.commit()

        # A paid trio has one discounted charge. Confirmation unlocks the set
        # and a separate save applies its colours without affecting the model.
        page.goto(url + "/me?tab=wardrobe&runway=4")
        expect(page).to_have_url(url + path + "#outfit=4")
        expect_layout("jacket", "cargo", "boots", config=runway)
        expect(buy).to_contain_text("630 OC")
        expect(offer).to_have_text("До колекції · 3D-образ не зміниться")
        buy.click()
        page.locator(".confirm-sheet .btn-secondary").click()
        expect(buy).to_be_enabled()
        assert not orders and current() == changed
        buy.click()
        with page.expect_response("**/shop/checkout") as purchase:
            page.locator(".confirm-sheet .btn-primary").click()
        assert purchase.value.ok and purchase.value.json()["balance"] == 370
        assert len(orders) == 1 and orders[0]["total"] == 630
        assert set(orders[0]["items"]) == {"jacket", "cargo", "boots"}
        expect(buy).to_be_hidden()
        expect(offer).to_be_hidden()
        expect(save).to_be_enabled()
        assert current() == changed
        with page.expect_response("**/avatar/save") as applied:
            save.click()
        assert applied.value.ok and current() == runway

        # A public studio portrait supersedes the chooser. Its actual mounted
        # actor returns to the profile when the wardrobe closes.
        portrait = dict(social_app.model_studio.DEFAULT, active=1, model=17, tone=3)
        assert owner.post_json("/model/save", {"settings": portrait, "revision": 1})[0] == 200
        # Simulate a profile pinned before the cast changed. Browsing should
        # show the replacement, preserving the user's tone, set and revision.
        legacy = json.dumps(dict(portrait, model=2))
        with social_app.connect(db_path) as conn:
            conn.execute("UPDATE profile_models SET settings=? WHERE user_id=?", (legacy,uid))
            conn.commit()
        page.goto(url + "/me?tab=wardrobe")
        expect(dialog.locator('.wc-rack[data-mode="portrait"] button')).to_have_count(7, timeout=15000)
        expect(dialog.locator(".wc-studio-host .pm-set")).to_be_visible()
        expect(identity).to_have_text("У профілі · Денис")
        assert page.locator("#world-room").evaluate("e=>JSON.parse(e.dataset.studio)") == portrait
        expect(dialog.locator(".wc-shop")).to_have_attribute("href", "/shop/runway?look=3")
        expect(rack.nth(3)).to_have_attribute("aria-pressed", "true")
        expect_profile()
        dialog.locator(".wc-close").click()
        expect(page.locator("#world-room .pm-set")).to_be_visible()

        # The room uses the existing actor. A preview of an unowned
        # background never writes to the profile, purchases or cover camera.
        actor = page.locator("#world-room .pm-set")
        before_writes, before_orders = len(writes), len(orders)
        actor.locator('[data-guide="frame"]').click()
        expect(page).to_have_url(url + path + "#world-room")
        expect(actor).to_have_attribute("data-frame", "0")
        actor.locator('[data-guide="frame"]').click()
        actor.locator('[data-guide="light"]').click()
        expect(actor).to_have_attribute("data-frame", "1")
        expect(actor).to_have_attribute("data-light", "2")
        actor.evaluate("el=>{window.testActor=el}")
        actor.locator('[data-guide="scene"]').click()
        expect(dialog.locator('.wc-rack[data-mode="scene"]')).to_be_visible()
        dialog.locator('[data-piece="balcony"]').click()
        expect(dialog.locator('.wc-location[data-scene="balcony"]')).to_be_visible()
        assert dialog.locator('.wc-studio-host .pm-set').evaluate("el=>el===window.testActor")
        expect(dialog.locator('.pm-guides')).to_be_hidden()
        expect(save).to_be_disabled()
        dialog.locator(".wc-close").click()
        expect(actor).to_have_attribute("data-frame", "1")
        expect(actor).to_have_attribute("data-light", "2")
        expect(actor.locator(".pm-land:not(.pm-fading) .pm-place")).to_have_attribute("data-scene", runway["scene"])
        assert len(writes) == before_writes and len(orders) == before_orders and current() == runway
        with social_app.connect(db_path) as conn:
            row = conn.execute("SELECT settings,revision FROM profile_models WHERE user_id=?", (uid,)).fetchone()
            assert (row["settings"],row["revision"]) == (legacy,2)

        # A local synthetic rig takes precedence only in this device's shelf.
        page.evaluate("async () => {" + AVATAR_JS + """
            const api = await import('/static/personal-store.js?v=7');
            const owner = document.querySelector('#world-room').dataset.scan;
            const [id] = await api.addAvatars(owner, [{name:'Local',buffer:avatar('Local')}]);
            await api.setActive(owner, {id,frame:0,angle:0,scene:0,light:1,motion:0});
        }""")
        page.goto(url + "/me")
        page.wait_for_function("""async () => {
            const api=await import('/static/personal-account.js?v=3');
            return !!(await api.listAvatars(document.querySelector('#world-room').dataset.scan)).active;
        }""")
        page.locator(".loft-wardrobe").click()
        expect(dialog.locator('.wc-rack[data-mode="personal"]')).to_have_count(1, timeout=30000)
        expect(dialog.locator(".pc-people button")).to_have_text("Local")
        expect(identity).to_have_text("Лише я · Local")
        expect(models).to_have_count(0)
        expect_profile()
        assert current() == runway
        assert not errors, errors
        browser.close()
        print("Model chooser, profile, private model, garment layouts, checkout, retry and conflict passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1", 0, db_path)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, db_path)
        finally:
            server.shutdown()
            server.server_close()
