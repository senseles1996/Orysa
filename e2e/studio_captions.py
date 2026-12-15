"""Exercise the real studio with a generated MP4 and an isolated test account."""
import os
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


def check_studio(tmp, port):
    clip = tmp / "sample.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=12:duration=4", "-c:v", "libx264", "-threads", "1",
                    str(clip)], check=True)
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "caption_test", "display_name": "Автор",
        "password": "test-only-123", "date_of_birth": "2000-01-01",
        "rules_accepted": "1"})[0] == 303
    assert user.post_multipart("/posts", fields={"body": "Тест"},
                               file_field="image", filename=clip.name,
                               file_bytes=clip.read_bytes(),
                               file_type="video/mp4")[0] in (200, 201, 303)
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width": 360, "height": 760})
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url + "/studio")
        video = page.locator(".caption-panel video")
        expect(video).to_have_js_property("duration", 4)
        video.evaluate("v => v.currentTime = 1.5")
        expect(video).to_have_js_property("seeking", False)
        uk = page.locator("textarea[name=captions]")
        uk.fill("[00:00-00:03] Привіт")
        page.locator(".caption-bar button").nth(2).click()
        assert uk.input_value() == "[00:01-00:03] Привіт"
        assert video.evaluate("v => v.textTracks[0].activeCues[0]?.text") == "Привіт"
        en = page.locator("textarea[name=captions_en]")
        en.fill("[00:02] Next\nline --> 2\n[00:00] Start")
        assert video.evaluate("v => v.textTracks[0].cues[0].text") == "Start"
        for field, lang in [(en, "en"), (uk, "uk")]:
            field.focus()
            with page.expect_download() as saved:
                page.locator(".caption-bar button").last.click()
            assert saved.value.suggested_filename == f"orysa-{lang}.vtt"
            assert saved.value.path().read_text() == social_app.captions_to_vtt(field.input_value())
        assert video.evaluate("v => v.parentElement.getBoundingClientRect().right <= innerWidth")
        with page.expect_download(timeout=20000) as export:
            page.locator("[data-testid=studio-export]").click()
        assert export.value.path().stat().st_size > 0
        assert video.evaluate("v => v.controls")
        with page.expect_navigation():
            page.locator("[data-testid=studio-save]").click()
        expect(video).to_be_visible()
        assert uk.input_value() == "[00:01-00:03] Привіт"
        assert "Start" in en.input_value()
        # Chromium may skip a cross-document animation on the POST redirect.
        for message in errors:
            assert message == "Transition was aborted because of invalid state. ViewTransition opt-in disabled", message
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ["UPLOAD_DIR"] = str(Path(folder) / "uploads")
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_studio(Path(folder), server.server_port)
        finally:
            server.shutdown()
            server.server_close()
