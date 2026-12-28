"""Nested editing tools must open exactly once, return focus and cancel stale launches."""
from pathlib import Path
import subprocess
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "editor_nested")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])

        def device():
            page = browser.new_page(viewport={"width":390,"height":844}, locale="uk-UA",
                                    is_mobile=True, has_touch=True, service_workers="block",
                                    reduced_motion="reduce")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
            held, errors, writes = [], [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
            page.route("**/opencut-classic.js*", lambda route: held.append(route))
            # Only the host's navigation is under test; no separately built
            # OpenCut bundle is needed to exercise its native modal.
            page.route("**/opencut/", lambda route: route.fulfill(content_type="text/html", body="<p>Editor</p>"))
            page.goto(base + "/video-editor")
            page.locator(".cut-open").tap()
            expect(page.get_by_test_id("video-editor")).to_be_visible()
            return page, held, errors, writes

        page, held, errors, writes = device()
        editor = page.get_by_test_id("video-editor")
        pro, multi = editor.locator(".oc-pro"), editor.locator(".oc-open")
        multi.scroll_into_view_if_needed()
        target = multi.bounding_box()
        assert target
        with page.expect_request("**/opencut-classic.js*"):
            pro.tap()
        # Use real touch coordinates while Motion & captions is still loading;
        # clicking another launch control at that moment must not create a
        # second editor or steal the intended tool.
        page.touchscreen.tap(target["x"] + target["width"]/2, target["y"] + target["height"]/2)
        expect(pro).to_have_attribute("aria-busy","true")
        expect(multi).to_have_attribute("aria-disabled","true")
        full = editor.locator(".oc-full")
        expect(full).to_have_attribute("aria-disabled","true")
        # aria-disabled leaves the launchers focusable; keyboard activation
        # must be guarded too, in addition to the blocked touch above.
        full.focus()
        page.keyboard.press("Enter")
        expect(page.locator(".classic-host")).to_have_count(0)
        assert len(held) == 1
        held.pop().continue_()
        enhanced = page.locator("dialog.ory-cut.oc-enhanced")
        expect(enhanced).to_be_visible()
        expect(page.locator("dialog.ory-cut[open]")).to_have_count(1)
        expect(page.locator("dialog[open]")).to_have_count(2)
        enhanced.locator("header > button").first.tap()
        expect(page.locator("dialog.ory-cut")).to_have_count(0)
        expect(editor).to_be_visible()
        expect(pro).to_be_focused()
        expect(pro).not_to_have_attribute("aria-busy","true")
        expect(multi).to_be_enabled()
        multi.tap()
        expect(page.locator("dialog.ory-cut:not(.oc-enhanced)")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("dialog.ory-cut")).to_have_count(0)
        expect(multi).to_be_focused()
        full.tap()
        host = page.locator(".classic-host")
        expect(host).to_be_visible()
        expect(page.locator("dialog[open]")).to_have_count(2)
        host.get_by_role("button", name="Закрити").tap()
        expect(host).to_have_count(0)
        expect(full).to_be_focused()
        page.keyboard.press("Escape")
        expect(editor).to_have_count(0)
        expect(page.locator(".cut-open")).to_be_focused()
        assert not errors and not writes, (errors,writes)
        page.close()

        # Cancellation during a pending import should never launch a timeline
        # into a closed quick editor. A new explicit visit is still possible.
        page, held, errors, writes = device()
        editor = page.get_by_test_id("video-editor")
        with page.expect_request("**/opencut-classic.js*"):
            editor.locator(".oc-pro").tap()
        editor.get_by_role("button", name="Скасувати").tap()
        expect(editor).to_have_count(0)
        assert len(held) == 1
        with page.expect_response("**/opencut-classic.js*"):
            held.pop().continue_()
        page.locator(".cut-open").tap()
        expect(editor).to_be_visible()
        expect(page.locator("dialog.ory-cut")).to_have_count(0)
        editor.locator(".oc-pro").tap()
        expect(page.locator("dialog.ory-cut.oc-enhanced")).to_be_visible()
        page.keyboard.press("Escape")
        expect(editor.locator(".oc-pro")).to_be_focused()
        assert not errors and not writes, (errors,writes)
        browser.close()


def check_timeline_layout(port, folder):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "timeline_layout")
    clip = Path(folder) / "timeline.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "color=c=teal:s=160x90:r=12:d=2", "-an", "-c:v", "libvpx",
                    "-y", str(clip)], check=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for theme in ("light", "dark"):
            page = browser.new_page(viewport={"width":320,"height":640}, locale="uk-UA",
                                    color_scheme=theme, is_mobile=True, has_touch=True,
                                    service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()] +
                                     [{"name":"orysa_theme","value":theme,"url":base}])
            errors, writes = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
            page.goto(base + "/video-editor")
            page.locator(".cut-open").tap()
            quick = page.get_by_test_id("video-editor")
            quick.locator(".oc-pro").tap()
            studio = page.locator("dialog.ory-cut.oc-enhanced")
            expect(studio).to_be_visible()
            studio.locator('input[type=file][accept="video/*"]').set_input_files(str(clip))
            track = studio.locator(".oc-track > button")
            expect(track).to_have_count(1, timeout=20000)
            expect(studio.locator(".oc-stage canvas")).to_be_visible()
            studio.get_by_role("button", name="Субтитри", exact=True).tap()
            studio.locator("input[data-captions]").set_input_files({
                "name":"caption.srt", "mimeType":"text/plain",
                "buffer":b"1\n00:00:00,000 --> 00:00:01,500\nA short caption\n"
            })
            chip = studio.locator(".oc-captions button")
            expect(chip).to_have_text("A short caption")
            caption_height = chip.bounding_box()["height"]
            page.set_viewport_size({"width": 740, "height": 320})
            # Bring the last control into view: the preview and export must
            # stay available while the detail panel scrolls.
            studio.locator(".oc-tools small").scroll_into_view_if_needed()
            geometry = studio.evaluate("""el => {
                const rect = selector => {
                    const r = el.querySelector(selector).getBoundingClientRect();
                    return {left:r.left, top:r.top, right:r.right, bottom:r.bottom, height:r.height};
                };
                return {header:rect("header"), stage:rect(".oc-stage"),
                        controls:rect(".oc-tools"), bar:rect(".oc-bar"), height:innerHeight, width:innerWidth};
            }""")
            assert caption_height >= 44 and geometry["header"]["top"] >= 0 and (
                geometry["stage"]["top"] >= geometry["header"]["bottom"] - 1
                and geometry["stage"]["bottom"] <= geometry["height"]
                and geometry["stage"]["right"] <= geometry["controls"]["left"]
                and geometry["stage"]["height"] >= 120
                and geometry["bar"]["top"] >= geometry["stage"]["bottom"] - 1
                and geometry["bar"]["bottom"] <= geometry["height"]
            ), (theme, caption_height, geometry)
            expect(studio.get_by_role("button", name="Перегляд", exact=True)).to_be_in_viewport()
            studio.get_by_role("button", name="Монтаж", exact=True).tap()
            # Switching tools and rotating back preserve the actual timeline.
            expect(track).to_have_attribute("aria-pressed", "true")
            expect(studio.get_by_role("button", name="Монтаж", exact=True)).to_have_attribute("aria-pressed","true")
            page.set_viewport_size({"width":320,"height":640})
            expect(track).to_have_count(1)
            expect(chip).to_have_text("A short caption")
            assert studio.evaluate("el => el.scrollWidth <= el.clientWidth")
            studio.locator("header > button").first.tap()
            expect(quick).to_be_visible()
            expect(quick.locator(".oc-pro")).to_be_focused()
            assert not errors and not writes, (errors, writes)
            page.close()
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1",0,str(Path(folder)/"app.db"),str(Path(folder)/"uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
            check_timeline_layout(server.server_port, folder)
            print("Single nested tool, return focus, reopen, stale cancellation and rotating timeline layout passed")
        finally:
            server.shutdown()
            server.server_close()
