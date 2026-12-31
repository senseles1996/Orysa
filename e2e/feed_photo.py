"""Check full-frame photo viewing against a temporary Orysa instance."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(tmp, port):
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "preview_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    assert user.post_multipart("/posts", fields={"body": "Фото", "image_alt": "Orysa"},
                               file_field="image", filename="logo.png",
                               file_bytes=(ROOT / "static/icon-192.png").read_bytes())[0] == 201
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", has_touch=True)
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/")
        photo = page.locator("article.post > img.post-image").first
        post = page.locator("article.post").first
        expect(post.locator("img.post-image + .media-caption")).to_have_text("Фото")
        photo.evaluate("p=>p.scrollIntoView({block:'center',behavior:'instant'})")
        viewer = page.locator(".post-viewer")
        like_photo = post.locator(".post-actions button[data-like]")

        def double_tap(target, gap_ms=0):
            # Re-running locator actionability and scrolling between taps can
            # exceed the gesture deadline, even when aiming at a stationary card.
            target.tap(trial=True)
            x, y = target.evaluate("""el => {
              const r = el.getBoundingClientRect();
              const x = r.left + r.width / 2, y = r.top + r.height / 2;
              if (!el.contains(document.elementFromPoint(x,y))) throw new Error("Covered tap target");
              window.photoHits = [];
              const hits = window.photoHits;
              function track(event) {
                hits.push(event.isTrusted && event.pointerType === "touch" && el.contains(event.target));
                if (hits.length === 2) document.removeEventListener("pointerdown", track, true);
              }
              document.addEventListener("pointerdown", track, true);
              return [x,y];
            }""")
            page.touchscreen.tap(x, y)
            if gap_ms:
                page.wait_for_timeout(gap_ms)
            page.touchscreen.tap(x, y)
            assert page.evaluate("window.photoHits") == [True, True]

        for _ in range(2):
            double_tap(photo)
            expect(page.locator(".fluid-photo-like").last).to_be_visible()
            expect(like_photo).to_have_attribute("aria-pressed", "true")
            expect(viewer).to_have_count(0)
            expect(page.locator(".fluid-photo-like")).to_have_count(0)
        like_photo.evaluate("b => b.click()")
        expect(like_photo).to_have_attribute("aria-pressed", "false")
        photo.evaluate("p=>p.scrollIntoView({block:'center',behavior:'instant'})")
        # The second tap may have no synthesized click at all.
        photo.evaluate("""el => {
            const box = el.getBoundingClientRect();
            for (let i=1;i<3;i++) for (const type of ["pointerdown","pointerup"]) {
                el.dispatchEvent(new PointerEvent(type, {pointerType:"touch",pointerId:i,
                    isPrimary:true,bubbles:true,button:0,clientX:box.left+58,clientY:box.top+68}));
            }
        }""")
        expect(like_photo).to_have_attribute("aria-pressed", "true")
        expect(viewer).to_have_count(0)
        like_photo.evaluate("b => b.click()")
        expect(like_photo).to_have_attribute("aria-pressed", "false")
        # Safari compatibility clicks can arrive as plain MouseEvents.
        photo.evaluate("""el => {
            const rect = el.getBoundingClientRect();
            for (let i=0; i<2; ++i) el.dispatchEvent(new MouseEvent("click", {
                bubbles:true, detail:1, clientX:rect.left+60, clientY:rect.top+60
            }));
        }""")
        expect(like_photo).to_have_attribute("aria-pressed", "true")
        expect(viewer).to_have_count(0)
        like_photo.evaluate("b => b.click()")
        expect(like_photo).to_have_attribute("aria-pressed", "false")
        caption = post.locator(".post-body")
        double_tap(caption, 260)
        expect(like_photo).to_have_attribute("aria-pressed", "true")
        like_photo.evaluate("b => b.click()")
        expect(like_photo).to_have_attribute("aria-pressed", "false")
        photo.evaluate("p=>p.scrollIntoView({block:'center',behavior:'instant'})")
        before = page.evaluate("scrollY")
        photo.tap()
        expect(viewer.locator("img")).to_have_js_property("naturalWidth", 192)
        expect(viewer.locator("img")).to_have_attribute("alt", "Orysa")
        expect(viewer.locator("img")).to_have_js_property("clientWidth", 390)
        page.keyboard.press("Escape")
        expect(viewer).to_have_count(0)
        expect(photo).to_be_focused()
        assert abs(page.evaluate("scrollY") - before) < 2
        photo.press("Enter")
        viewer.locator("button").click()
        expect(viewer).to_have_count(0)
        for motion in ("reduce", "no-preference"):
            page.emulate_media(reduced_motion=motion)
            photo.press("Space")
            expect(viewer).to_be_visible()
            touch = page.context.new_cdp_session(page)
            for distance in (45, 160):
                for kind, offset in (("touchStart", 0), ("touchMove", distance), ("touchEnd", None)):
                    points = [] if offset is None else [{"x":195,"y":420+offset}]
                    touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
                if distance == 45:
                    expect(viewer).to_be_visible()
            expect(viewer).to_have_count(0)
            touch.detach()
            assert abs(page.evaluate("scrollY") - before) < 2
        toggle = post.locator(".feed-owner > button")
        remove = post.locator('.feed-owner form[action$="/delete"] button')
        expect(remove).to_be_hidden()
        toggle.press("Enter")
        expect(remove).to_be_visible()
        post.locator(".feed-owner .post-menu summary").click()
        expect(post.locator('[data-testid="collab-invite-btn"]')).to_be_visible()
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert post.evaluate("p => p.scrollWidth <= p.clientWidth + 1")
            assert photo.evaluate("""el => {
                const r = el.getBoundingClientRect();
                return Math.abs(r.left) < 1 && Math.abs(r.right - innerWidth) < 1 &&
                    getComputedStyle(el).borderRadius === '0px';
            }"""), width
            assert post.locator(".post-meta").bounding_box()["width"] > 120
            assert post.locator(".feed-owner > div").bounding_box()["width"] >= post.bounding_box()["width"] - 40
        page.set_viewport_size({"width":390,"height":844})
        remove.click()
        page.locator(".confirm-sheet .btn-secondary").click()
        expect(post).to_be_visible()
        toggle.press("Escape")
        expect(remove).to_be_hidden()
        expect(toggle).to_be_focused()
        # Measure from the tap itself, after any browser scrolling to reach the photo.
        photo.evaluate("""el => el.addEventListener('click', () => {
            window.photoTapY = scrollY;
            // Reproduce a smooth scroll still in flight from a menu focus change.
            scrollTo({top: scrollY > 80 ? 0 : 120, behavior: "smooth"});
        }, {once: true, capture: true})""")
        photo.tap()
        expect(viewer).to_be_visible()
        page.keyboard.press("Escape")
        expect(photo).to_be_focused()
        assert page.evaluate("Math.abs(scrollY - window.photoTapY) < 2")
        page.set_viewport_size({"width":320, "height":720})
        send = post.locator(".comment-form .btn-send")
        field = post.locator('.comment-form input[name="body"]')
        assert send.evaluate("b => b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.getBoundingClientRect().right <= innerWidth")
        # Hold the real HTTP response until the next draft has been entered.
        pending = []
        page.route("**/posts/*/comments", lambda route: pending.append(route))
        field.fill("Вітаю!")
        with page.expect_request("**/posts/*/comments"):
            send.click()
        field.fill("Наступний коментар")
        assert len(pending) == 1
        pending[0].continue_()
        expect(post.locator("[data-comment-count]")).to_have_text("1")
        expect(post.locator(".comments")).to_contain_text("Вітаю!")
        expect(field).to_have_value("Наступний коментар")
        page.goto(url + "/watch")
        # Photos belong to the regular timeline and must not become video slides.
        expect(page.locator(".slide img.post-image,.slide-3d,.watch-world")).to_have_count(0)
        assert page.locator(".slide").evaluate_all("slides => slides.every(s=>!!s.querySelector('video'))")
        page.goto(url + "/watch?mode=latest")
        expect(page.locator(".watch-empty")).to_be_visible()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(tmp / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(tmp, server.server_port)
        finally:
            server.shutdown()
            server.server_close()
