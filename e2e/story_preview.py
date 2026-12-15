"""Check local story drafts against a temporary Orysa instance."""
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(tmp, port):
    clip = tmp / "sample.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=12:duration=4", "-c:v", "libx264",
                    "-threads", "1", str(clip)], check=True)
    webm = tmp / "sample.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(clip),
                    "-threads", "1", "-c:v", "libvpx", str(webm)], check=True)
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "preview_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        posts, errors = [], []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(url + "/")
        picker = page.locator(".story-add input[type=file]")
        dialog = page.locator(".story-review")
        send = dialog.locator("button[type=submit]")
        caption = dialog.locator("textarea")
        picker.set_input_files({"name": "bad.png", "mimeType": "image/png", "buffer": b""})
        expect(send).to_be_disabled()
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        picker.set_input_files(webm)
        expect(dialog.locator("small")).to_contain_text("WebM")
        expect(dialog.locator("video")).to_be_visible()
        caption.fill("Моя історія")
        dialog.locator("select").select_option("close")
        with page.expect_file_chooser() as chooser:
            dialog.locator("button").first.click()
        chooser.value.set_files(ROOT / "static/icon-192.png")
        expect(dialog.locator("img")).to_have_js_property("naturalWidth", 192)
        expect(caption).to_have_value("Моя історія")
        expect(dialog.locator("select")).to_have_value("close")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 760})
            page.evaluate("w => document.documentElement.dataset.theme = w === 320 ? 'light' : 'dark'", width)
            assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
            expect(send).to_be_in_viewport()
        dialog.locator("button").nth(1).click()
        expect(dialog).to_be_hidden()
        picker.set_input_files(clip)
        expect(caption).to_have_value("")
        expect(dialog.locator("select")).to_have_value("public")
        page.wait_for_function("document.querySelector('.story-review video')?.readyState >= 1")
        assert not posts, posts
        caption.fill("Вечір")
        dialog.locator("select").select_option("close")
        send.click()
        page.wait_for_url(url + "/stories/preview_demo")
        expect(page.locator(".story-card")).to_contain_text("Вечір")
        assert posts == [url + "/stories"], posts
        with social_app.connect(str(tmp / "test.db")) as db:
            assert db.execute("SELECT audience FROM stories").fetchone()[0] == "close"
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
