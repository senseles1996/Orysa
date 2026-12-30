"""One lazy editor launch, real touch/keyboard return, no stale composer."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "editor_navigation")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for mobile, width, height in [(True, 390, 844), (False, 1100, 760)]:
            page = browser.new_page(viewport={"width":width,"height":height},
                                    locale="uk-UA", is_mobile=mobile, has_touch=mobile,
                                    service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
            errors, writes, held = [], [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
            # This exercises the real host dialog, with a small local iframe stub
            # instead of relying on the separately built OpenCut bundle.
            page.route("**/opencut/", lambda r:r.fulfill(content_type="text/html", body="<p>Editor</p>"))
            page.route("**/local-video.js*", lambda r:held.append(r))
            page.goto(base + "/video-editor")
            start = page.locator(".studio-start")
            quick = page.locator(".cut-open")
            resume = page.locator(".studio-resume")
            caption = page.locator(".composer-form textarea[name=body]")
            caption.fill("Зберегти підпис")
            if mobile:
                # Tap the real controls at their physical coordinates while
                # the first module import is intentionally kept pending.
                quick.scroll_into_view_if_needed()
                target = quick.bounding_box()
                assert target
                point = (target["x"] + target["width"]/2, target["y"] + target["height"]/2)
                with page.expect_request("**/local-video.js*"):
                    start.tap()
                expect(quick).to_have_attribute("aria-disabled","true")
                expect(resume).to_have_attribute("aria-disabled","true")
                page.touchscreen.tap(*point)
            else:
                # On desktop, even a keyboard activation of a second
                # aria-disabled launcher cannot supersede the first.
                quick.focus()
                with page.expect_request("**/local-video.js*"):
                    page.keyboard.press("Enter")
                expect(start).to_have_attribute("aria-disabled","true")
                start.focus()
                page.keyboard.press("Enter")
            assert len(held) == 1
            held.pop().continue_()
            host = page.locator(".classic-host")
            editor = page.get_by_test_id("video-editor")
            if mobile:
                expect(host).to_be_visible()
                expect(editor).to_have_count(0)
                expect(page.locator("dialog[open]")).to_have_count(1)
                host.get_by_role("button",name="Закрити").tap()
                expect(host).to_have_count(0)
                expect(start).to_be_focused()
                quick.tap()
            else:
                expect(editor).to_be_visible()
                expect(host).to_have_count(0)
                expect(page.locator("dialog[open]")).to_have_count(1)
                page.keyboard.press("Escape")
                expect(editor).to_have_count(0)
                expect(quick).to_be_focused()
                quick.click()
            expect(editor).to_be_visible()
            expect(editor.locator(".quick-pick")).to_be_visible()
            page.keyboard.press("Escape")
            expect(editor).to_have_count(0)
            expect(quick).to_be_focused()
            expect(caption).to_have_value("Зберегти підпис")
            # A normally hidden feed compose panel may be dismissed while
            # the network module is pending. No surprise popup should follow.
            page.goto(base + "/")
            page.locator(".fluid-plus").click()
            page.locator('#fluid-create [data-create="post"]').click()
            composer = page.locator("details.composer")
            expect(composer).to_have_attribute("open","")
            with page.expect_request("**/local-video.js*"):
                composer.get_by_test_id("video-edit").click()
            composer.locator("summary.composer-open").click()
            expect(composer).not_to_have_attribute("open","")
            assert len(held) == 1
            held.pop().continue_()
            expect(composer.get_by_test_id("video-edit")).not_to_have_attribute("aria-disabled","true")
            expect(editor).to_have_count(0)
            page.locator(".fluid-plus").click()
            page.locator('#fluid-create [data-create="post"]').click()
            composer.get_by_test_id("video-edit").click()
            expect(editor).to_be_visible()
            page.keyboard.press("Escape")
            expect(editor).to_have_count(0)
            expect(composer.get_by_test_id("video-edit")).to_be_focused()
            assert not errors and not writes, (errors,writes)
            page.close()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1",0,str(Path(folder)/"app.db"),str(Path(folder)/"uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            print("Single editor launch, keyboard focus and dismissed composer passed")
        finally:
            server.shutdown()
            server.server_close()
