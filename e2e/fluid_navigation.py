"""Run against disposable data. Opening the create sheet must not publish."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "nav_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 640},
                                service_workers="block")
        page.set_default_timeout(6000)
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" and
                r.url.endswith(("/stories", "/posts", "/live/start")) else None)
        trigger = page.locator(".fluid-plus")
        sheet = page.locator("#fluid-create")
        page.goto(base + "/login")
        expect(trigger).to_have_count(0)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.goto(base + "/search")
        for width in [320, 390, 761, 1280]:
            page.set_viewport_size({"width": width, "height": 680})
            assert page.evaluate("""() => [...document.querySelectorAll('.bottom-nav > *')].every(a=>{
              const b=a.getBoundingClientRect();
              return b.width>=44 && b.height>=44 && b.left>=0 && b.right<=innerWidth &&
                a.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
            })"""), width
        page.set_viewport_size({"width": 320, "height": 600})
        trigger.click()
        expect(sheet.locator("[data-create]")).to_have_count(5)
        expect(sheet.locator('.create-workshop a[href="/studio"]')).to_be_visible()
        expect(sheet.locator('.create-workshop [data-create=model]')).to_be_visible()
        assert sheet.evaluate("s=>s.scrollWidth <= s.clientWidth + 1")
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()

        def choose(key):
            trigger.click()
            sheet.locator(f'[data-create="{key}"]').click()

        with page.expect_file_chooser() as picker:
            choose("story")
        picker.value.set_files(str(Path(__file__).resolve().parents[1] / "static/icon-192.png"))
        expect(page.locator("dialog.story-review")).to_be_visible()
        page.keyboard.press("Escape")
        choose("video")
        expect(page).to_have_url(base + "/video-editor")
        with page.expect_file_chooser() as picker:
            page.locator(".studio-compose .file-btn").click()
        accepts = "video/mp4,video/webm"
        if picker.value.element.get_attribute("data-local-mov"):
            accepts += ",video/quicktime,.mov"
        assert picker.value.element.get_attribute("accept") == accepts
        picker.value.set_files([])
        choose("post")
        body = page.locator("details.composer textarea[name=body]")
        body.fill("Тест чернетки")
        choose("post")
        expect(body).to_have_value("Тест чернетки")
        page.goto(base + "/messages")
        choose("live")
        expect(page.locator("#new-live.live-setup")).to_be_visible()
        page.keyboard.press("Escape")
        page.emulate_media(reduced_motion="reduce")
        choose("post")
        expect(body).to_be_visible()
        choose("model")
        page.wait_for_url(base + "/model")
        expect(trigger).to_have_count(0)
        assert not errors and not writes, (errors, writes)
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
