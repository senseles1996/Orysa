"""Profile cover privacy, filters, editing, and navigation on a disposable server."""
import base64
import json
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app

PHOTO = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")


def check(port, db):
    base = f"http://127.0.0.1:{port}"
    alice, bob = Client(port), Client(port)
    for client, name in zip((alice,bob), ("alice","bobb")):
        assert client.request("POST","/register",data={
            "username":name,"display_name":name,"date_of_birth":"1992-03-01",
            "password":"private-password","rules_accepted":"1","starter_look":"ocean"})[0] == 303
    images = []
    for audience in ("public", "close"):
        code, _, raw = alice.post_multipart("/posts", fields={
            "body":"my photo", "image_alt":audience, "audience":audience},
            file_field="image",filename="photo.png", file_bytes=PHOTO)
        assert code == 201, raw
        images.append(json.loads(raw))
    public, close = images
    assert alice.post_json(f"/posts/{close['id']}/pin")[0] == 200
    for visitor in (Client(port), bob):
        status,_,html = visitor.request("GET","/profile/alice")
        assert status == 200 and close["image_url"] not in html and 'class="loft-cover"' not in html
        assert 'class="loft-closet"' not in html
    with sync_playwright() as pw:
        engine = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),args=["--disable-webgl"])
        page = engine.new_page(has_touch=True,locale="uk-UA",viewport={"width":390,"height":844},service_workers="block")
        errors = []
        page.on("pageerror",lambda err:errors.append(str(err)))
        page.context.add_cookies([{"name":key,"value":value,"url":base} for key,value in alice.cookies.items()])
        page.goto(base+"/profile/alice")
        photo = page.locator(".loft-cover")
        expect(photo).to_have_attribute("src", close["image_url"])
        for w,h in [(320,568),(390,844),(768,900),(1280,900)]:
            page.set_viewport_size({"width":w,"height":h})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":390,"height":844})
        account = page.locator("[data-account]")
        account.focus()
        page.keyboard.press("Enter")
        expect(page.locator('.loft-menu a[href="/settings#privacy"]')).to_be_visible()
        expect(page.locator('.loft-menu form[action="/logout"] button')).to_be_visible()
        expect(page.locator('a[href="/saved"]')).to_have_count(1)
        page.keyboard.press("Escape")
        expect(account).to_be_focused()
        expect(page.locator(".loft-menu[open]")).to_have_count(0)
        # Horizontal swipes switch only the local filters, never the page.
        # A regular tap still opens the selected photo.
        bar = page.locator(".loft-filters")
        bar.scroll_into_view_if_needed()
        rect = bar.bounding_box()
        y = rect["y"] + rect["height"] / 2
        cdp = page.context.new_cdp_session(page)
        for start, finish, kind in ((258, 110, "video"), (110, 258, "all")):
            for event, x in (("touchStart", start), ("touchMove", finish), ("touchEnd", None)):
                pts = [] if x is None else [{"x": x, "y": y}]
                cdp.send("Input.dispatchTouchEvent", {"type":event,"touchPoints":pts})
            expect(bar.locator(f'[data-kind="{kind}"]')).to_have_attribute("aria-pressed", "true")
            expect(page.locator(".loft-dialog[open]")).to_have_count(0)
            assert page.url.endswith("/profile/alice")
        cdp.detach()
        bar.locator('[data-kind=all]').focus()
        page.keyboard.press("ArrowRight")
        expect(bar.locator('[data-kind=video]')).to_be_focused()
        expect(page.locator("#gallery .loft-tile:visible")).to_have_count(0)
        expect(page.locator(".loft-empty")).to_be_visible()
        page.locator('[data-kind=all]').click()
        expect(page.locator("#gallery .loft-tile:visible")).to_have_count(2)
        page.locator("[data-account]").click()
        page.locator("[data-edit-profile]").click()
        page.locator("[data-cover-select]").click()
        with page.expect_navigation():
            page.locator('dialog[open] .loft-tile:has(img[alt="public"])').click()
        expect(photo).to_have_attribute("src", public["image_url"])
        page.evaluate("""() => {
          window.depthRuns = 0;
          const animate = Element.prototype.animate;
          Element.prototype.animate = function(...args) {
            if (this.matches('.loft-depth')) window.depthRuns++;
            return animate.apply(this, args);
          };
        }""")
        page.locator('.loft-actions a[href="#world-room"]').click()
        expect(page.locator('.loft-title')).to_be_visible()
        page.keyboard.press("Escape")
        expect(photo).to_be_visible()
        assert page.evaluate("depthRuns") == 2
        page.emulate_media(reduced_motion="reduce")
        page.locator('.loft-actions a[href="#world-room"]').click()
        expect(page.locator('.loft-title')).to_be_visible()
        page.keyboard.press("Escape")
        expect(photo).to_be_visible()
        assert page.evaluate("depthRuns") == 2
        # A room visit started from an in-profile anchor must return to that
        # history entry, not create a duplicate profile before Browser Back.
        profile_url = base + "/profile/alice"
        page.locator(".loft-count").click()
        expect(page).to_have_url(profile_url + "#gallery")
        page.locator('.loft-actions a[href="#world-room"]').click()
        expect(page).to_have_url(profile_url + "#world-room")
        page.locator("[data-loft-back]").click()
        expect(page).to_have_url(profile_url + "#gallery")
        expect(page.locator('.loft-actions a[href="#world-room"]')).to_be_focused()
        page.go_back()
        expect(page).to_have_url(profile_url)
        # Profile in the wardrobe dock should unwind both nested entries,
        # even when the room originated from the gallery rather than home.
        page.locator(".loft-count").click()
        expect(page).to_have_url(profile_url + "#gallery")
        page.locator('.loft-actions a[href="#world-room"]').click()
        page.locator(".loft-room-closet").click()
        expect(page.locator("dialog.profile-wardrobe")).to_be_visible()
        page.locator(".wc-dock button").click()
        expect(page.locator("dialog.profile-wardrobe")).to_be_hidden()
        expect(page).to_have_url(profile_url + "#gallery")
        expect(page.locator('.loft-actions a[href="#world-room"]')).to_be_focused()
        page.go_back()
        expect(page).to_have_url(profile_url)
        page.locator("[data-account]").click()
        page.locator("[data-edit-profile]").click()
        page.locator("[data-cover-select]").click()
        with page.expect_navigation():
            page.locator(".loft-remove").click()
        expect(photo).to_have_count(0)
        expect(page.locator(".loft-style .loft-choose")).to_be_visible()
        expect(page.locator("[data-avatar-hero]")).to_have_count(0)
        # A short landscape viewport needs room for the identity, statistics and
        # filters above the fixed dock when no model or pinned cover is present.
        page.set_viewport_size({"width":844,"height":390})
        # Both orientations now use min-height:0. Wait for the resized
        # portrait and cover grid to reflow before measuring the dock.
        page.wait_for_function("""() => {
            const hero = document.querySelector('.loft-hero');
            return innerWidth === 844 && innerHeight === 390 &&
                parseFloat(getComputedStyle(hero).minHeight) <= 320 &&
                parseFloat(getComputedStyle(hero).gridTemplateRows) <= 182 &&
                document.querySelector('.loft-story-frame').offsetHeight <= 54;
        }""")
        page.evaluate("scrollTo(0, 0)")
        geometry=page.evaluate("""() => {
            const r = s => document.querySelector(s).getBoundingClientRect();
            return [r('.loft-choose').bottom,r('.loft-idbar').top,
                r('.loft-filters').bottom,r('.bottom-nav').top];
        }""")
        assert geometry[0] <= geometry[1] and geometry[2] <= geometry[3]+1, geometry
        page.locator(".loft-choose").click()
        wardrobe = page.locator("dialog.profile-wardrobe")
        expect(wardrobe).to_be_visible()
        expect(wardrobe.locator('[aria-controls="wc-tabs"]')).to_have_count(1)
        # Even the compact landscape and small portrait layouts keep the
        # wardrobe's most-used controls at the shared 44px touch target.
        for width,height in [(844,390),(320,568),(390,844)]:
            page.set_viewport_size({"width":width,"height":height})
            page.wait_for_function("() => Math.abs(document.querySelector('dialog.profile-wardrobe').clientHeight - innerHeight) <= 1")
            controls=wardrobe.evaluate("""d => {
                const r = d.getBoundingClientRect();
                return ['.wc-close','.wc-inventory','.wc-mine','.wc-sections','.wc-shop'].map(s => {
                    const b=d.querySelector(s).getBoundingClientRect();
                    return [s, b.width, b.height, b.left >= r.left && b.right <= r.right &&
                        b.top >= r.top && b.bottom <= r.bottom];
                });
            }""")
            assert all(w >= 43.5 and h >= 43.5 and inside for _,w,h,inside in controls), (width,height,controls)
        page.set_viewport_size({"width":568,"height":320})
        inventory=wardrobe.locator(".wc-inventory")
        expect(wardrobe.locator(".wc-head .wc-inventory")).to_be_visible()
        if inventory.get_attribute("aria-expanded") != "true":
            inventory.click()
        expect(wardrobe.locator("#wc-tabs")).to_be_visible()
        inventory.click()
        expect(wardrobe.locator("#wc-tabs")).to_be_hidden()
        page.set_viewport_size({"width":390,"height":844})
        expect(wardrobe.locator("#closet-heading .wc-inventory")).to_be_visible()
        wardrobe.locator(".wc-close").click()
        expect(wardrobe).to_be_hidden()
        # Keep the close-friends photo outside the visitor's total, even over the page limit.
        with social_app.connect(db) as conn:
            conn.executemany("INSERT INTO posts(author_id,body,created_at) "
                             "SELECT id,?,datetime('now') FROM users WHERE username='alice'",
                             [(f"public {n}",) for n in range(50)])
            conn.commit()
        visitor = engine.new_page(locale="uk-UA", viewport={"width":390, "height":844},
                                  reduced_motion="reduce", service_workers="block")
        visitor.on("pageerror",lambda err:errors.append(str(err)))
        visitor.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in bob.cookies.items()])
        visitor.goto(base + "/profile/alice")
        expect(visitor.locator(".loft-choose, .loft-style, [data-avatar-hero]")).to_have_count(0)
        expect(visitor.locator(".loft-count strong")).to_have_text("51")
        expect(visitor.locator("#gallery .loft-tile")).to_have_count(50)
        expect(visitor.locator("[data-account]")).to_have_count(0)
        # Preserve the same local history behavior for public profiles,
        # without exposing owner-only wardrobe or edit controls.
        visitor.locator(".loft-count").click()
        expect(visitor).to_have_url(profile_url + "#gallery")
        visitor.locator('.loft-visitor a[href="#world-room"]').click()
        expect(visitor).to_have_url(profile_url + "#world-room")
        visitor.keyboard.press("Escape")
        expect(visitor).to_have_url(profile_url + "#gallery")
        expect(visitor.locator('.loft-visitor a[href="#world-room"]')).to_be_focused()
        visitor.go_back()
        expect(visitor).to_have_url(profile_url)
        expect(visitor.locator("#block button")).to_be_hidden()
        visitor.locator("[data-loft-more]").click()
        expect(visitor.locator("#block button")).to_be_visible()
        visitor.locator(".loft-menu .post-menu summary").click()
        expect(visitor.locator(".loft-menu input[name=reason]")).to_be_visible()
        visitor.keyboard.press("Escape")
        expect(visitor.locator("#block button")).to_be_hidden()
        visitor.locator("#gallery .loft-tile").first.click()
        visitor.locator('dialog[open] a[href$="#gifts"]:visible').click()
        expect(visitor.locator("dialog[open]")).to_have_count(0)
        expect(visitor.locator('#gifts[open] form[action$="/gift"]')).to_be_visible()
        visitor.goto(base + "/profile/alice#block")
        expect(visitor.locator("#block button")).to_be_in_viewport()
        assert not errors, errors
        engine.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"),str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port, str(Path(tmp)/"test.db"))
        finally:
            server.shutdown()
            server.server_close()
