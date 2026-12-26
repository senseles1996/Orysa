"""Use the same studio controls as a phone. No private scan or network service."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from shutil import which
from struct import unpack
import os
from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app


def run(port, folder):
    url = f"http://127.0.0.1:{port}"
    user = register(port, "studio_proof")
    errors, posts = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or which("chromium"),
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                  "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": 390, "height": 844},
                                has_touch=True, is_mobile=True, locale="uk-UA",
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in user.cookies.items()])
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text)
                if msg.type == "error" and "Shader Error" in msg.text else None)
        page.set_default_timeout(60000)
        editor = page.locator("#portrait-editor")
        canvas = editor.locator(".pm-figure.live canvas[data-renderer=rigged]")
        dialog = page.locator("dialog.pm-proof")
        shutter = editor.locator(".pm-shutter")
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}")
                if "portrait-card" in r.url and not r.ok else None)
        page.goto(url+"/me?tab=studio&look=15&hairStyle=3")
        expect(canvas).to_be_visible(timeout=60000)
        expect(editor.locator('[data-key=hairStyle][data-value="3"]')).to_have_attribute("aria-pressed", "true")
        page.on("request", lambda req: posts.append(req.url)
                if req.method not in ("GET", "HEAD") else None)

        for actor, frame in [(15, 2), (17, 2), (16, 1), (25, 0)]:
            if actor != 15:
                editor.locator("[data-tab=cast]").tap()
                editor.locator(f'[data-key=model][data-value="{actor}"]').tap()
            expect(canvas).to_have_attribute("data-model", str(actor), timeout=60000)
            editor.locator('[data-tab=shape]').tap()
            editor.locator('[data-key=emotion][data-value="1"]').tap()
            editor.locator('[data-tab=style]').tap()
            editor.locator('[data-rack=bottomStyle]').tap()
            editor.locator('[data-key=bottomStyle][data-value="3"]').tap()
            editor.locator('[data-rack=hairStyle]').tap()
            if actor in (15, 16):
                editor.locator('[data-key=hairStyle][data-value="3"]').tap()
            if actor == 17:
                editor.locator('[data-key=hairStyle][data-value="1"]').tap()
            editor.locator(f'[data-key=frame][data-value="{frame}"]').tap()
            expect(shutter).to_be_visible()
            page.wait_for_timeout(500)
            state = "c=>[c.width,c.height,c.dataset.model,c.closest('.pm-set').querySelector('.pm-touch').ariaValueNow]"
            before = canvas.evaluate(state)
            if os.getenv("MODEL_SHOTS"):
                page.screenshot(path=folder / f"controls-{actor}.png")
            if actor == 15:
                shutter.tap()
                dialog.locator("button").tap()
                expect(dialog).to_have_count(0, timeout=60000)
            shutter.tap()
            link = dialog.locator("a")
            expect(link).to_be_visible(timeout=150000)
            assert link.get_attribute("href").startswith("blob:")
            assert dialog.locator("img").evaluate("i=>[i.naturalWidth,i.naturalHeight]") == [3840, 2160]
            with page.expect_download() as info:
                link.click()
            path = folder / f"proof-{actor}.png"
            info.value.save_as(path)
            with path.open("rb") as f:
                header = f.read(24)
            assert header.startswith(b"\x89PNG\r\n\x1a\n")
            assert unpack(">II", header[16:24]) == (3840, 2160)
            dialog.locator("button").tap()
            expect(dialog).to_have_count(0, timeout=60000)
            assert before == canvas.evaluate(state)
            print(actor, frame, before, path.stat().st_size, flush=True)
        assert not errors, errors
        assert not posts, posts
        browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp+"/qa.db")
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port, Path(os.getenv("MODEL_SHOTS", tmp)))
        finally:
            server.shutdown()
            server.server_close()
