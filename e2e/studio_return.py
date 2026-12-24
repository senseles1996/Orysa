"""Switch tabs while the private 3D editor is still loading."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_app import Client, social_app
from test_personal_format import AVATAR_JS


def check(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "studio_return", "display_name": "Studio", "starter_look": "model-16",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors, writes, delayed = [], [], []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: writes.append(req.url) if req.url.endswith("/model/save") else None)
        page.goto(url + "/profile/studio_return")
        page.evaluate("async () => {" + AVATAR_JS + """
            const owner=document.querySelector('#world-room').dataset.scan;
            const api=await import('/static/personal-store.js?v=4');
            const [id]=await api.addAvatars(owner,[{name:'Local',buffer:avatar('Local')}]);
            await api.setActive(owner,{id,frame:0,angle:0,scene:0,light:1,motion:0});
        }""")
        page.reload()
        expect(page.locator("#world-room .pm-person .pm-figure.live")).to_have_count(1)
        page.route("**/personal-studio.js*", lambda route: delayed.append(route))
        with page.expect_request("**/personal-studio.js*"):
            page.locator("#pm-studio-tab").click()
        page.locator("#pm-profile-tab").click()
        assert len(delayed) == 1
        delayed.pop().continue_()
        page.wait_for_function("() => !document.querySelector('#portrait-editor .pm-mine').disabled")
        page.locator("#pm-studio-tab").click()
        expect(page.locator("#portrait-editor.pm-personal-mode .pm-figure.live")).to_have_count(1)
        for _ in range(20):
            page.evaluate("() => {document.querySelector('#pm-profile-tab').click();"
                          "document.querySelector('#pm-studio-tab').click()}")
        expect(page.locator(".pm-figure canvas:visible")).to_have_count(1)
        page.locator("#pm-profile-tab").click()
        expect(page.locator("#world-room .pm-person canvas:visible")).to_have_count(1)
        assert not writes and not errors, (writes, errors)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
