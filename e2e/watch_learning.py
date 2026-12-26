"""A real clip, two accounts and an isolated database. No external traffic."""
import json
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(server, root):
    port = server.server_port
    url = f"http://127.0.0.1:{port}"
    source = root / "mountain.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=270x480:rate=12:duration=4", "-c:v", "libvpx",
                    "-threads", "1", str(source)], check=True)
    author = register(port, "mountain_author")
    viewer = register(port, "mountain_viewer")
    status, _, body = author.post_multipart(
        "/posts", fields={"body": "Коротка подорож у гори"}, file_field="image",
        filename=source.name, file_bytes=source.read_bytes(), file_type="video/webm")
    assert status == 201
    pid = json.loads(body)["id"]
    assert author.request("POST", f"/studio/edit/{pid}", {
        "csrf_token": author.csrf(), "trim_start": "1", "trim_end": "3"})[0] == 303

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(has_touch=True, locale="uk-UA", viewport={"width": 390, "height": 844},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(7000)
        endpoint = f"/posts/{pid}/completion"
        reports, errors = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: reports.append(r.post_data_json)
                if r.url.endswith(endpoint) else None)
        page.goto(url + "/watch?mode=latest")
        expect(page.locator("[data-learn-watch]")).to_have_count(0)
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in viewer.cookies.items()])
        page.reload()
        video = page.locator("[data-learn-watch] video")
        video.evaluate("v => v.preload='metadata'")
        expect(page.locator(".watch-seek")).to_have_attribute("max", "2")
        video.evaluate("v => v.currentTime = 2.9")
        page.wait_for_timeout(250)
        assert not reports
        video.evaluate("v => v.currentTime = 1")
        expect(video).to_have_js_property("seeking", False)
        with page.expect_response("**" + endpoint) as result:
            page.locator(".watch-play").click()
        assert result.value.ok
        page.wait_for_timeout(2350)
        assert len(reports) == 1 and 0.8 <= reports[0]["fraction"] <= 1, reports
        with social_app.connect(str(root / "test.db")) as conn:
            def weights():
                return [r[0] for r in conn.execute("SELECT weight FROM user_interests WHERE kind='author'")]
            assert weights() == [0.5]
            assert viewer.post_json(endpoint, {"fraction": 1})[0] == 200
            assert weights() == [0.5]
            page.set_viewport_size({"width": 320, "height": 640})
            page.goto(url + "/settings#interests")
            toggle = page.locator('#interests form[action="/settings/interests"] button')
            expect(toggle).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            toggle.tap()
            expect(toggle).to_have_text("Увімкнути персоналізацію")
            assert weights() == [0.5]
            page.goto(url + "/watch")
            expect(page.locator("[data-learn-watch]")).to_have_count(0)
            page.goto(url + "/settings#interests")
            page.locator('#interests form[action$="/reset"] button').tap()
            page.locator("dialog.confirm-sheet .btn-danger").tap()
            expect(toggle).to_be_visible()
            assert not weights()
            assert conn.execute("SELECT COUNT(*) FROM post_completions").fetchone()[0] == 0
            toggle.tap()
            expect(toggle).to_have_text("Вимкнути персоналізацію")
            page.goto(url + "/watch")
            expect(page.locator("[data-learn-watch]")).to_have_count(1)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(root / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server, root)
        finally:
            server.shutdown()
            server.server_close()
