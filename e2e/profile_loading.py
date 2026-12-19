"""The mobile wardrobe must not download a second, hidden human model."""
import json
import os
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "photo_owner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                has_touch=True, is_mobile=True, service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors, models = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: models.append(urlsplit(r.url).path)
                if urlsplit(r.url).path.endswith((".glb", "avatar3d.js", "runway-3d.js")) else None)
        page.set_default_timeout(20000)
        for kind in ("starter", "custom", "campaign"):
            models.clear()
            page.goto(base + "/me?tab=wardrobe")
            expect(page.locator(".wc-photos img")).to_be_visible()
            page.wait_for_timeout(400)
            assert not models, (kind, models)
            if os.getenv("PROFILE_SHOTS"):
                page.screenshot(path=str(Path(os.environ["PROFILE_SHOTS"]) / (kind+".png")))
            page.locator(".wc-close").click()
            if kind == "starter":
                expect(page.locator("#world-room .pm-figure.live canvas")).to_be_visible(timeout=30000)
                assert any(m.endswith(".glb") for m in models)
                assert not any(m.endswith("avatar3d.js") for m in models)
            elif kind == "campaign":
                expect(page.locator(".wc-cover img")).to_be_visible()
                assert not models, models
                page.locator('.loft-actions [href="#world-room"]').click()
                expect(page.locator('.world-room canvas[data-avatar3d-ready]')).to_be_visible()
            else:
                expect(page.locator('.world-room canvas[data-avatar3d-ready]')).to_be_visible()
                assert not any(m.endswith("runway-3d.js") for m in models)
            if kind != "campaign":
                data = json.loads(user.request("GET", "/api/avatar/photo_owner")[2])["avatar"]
                data.update(top="sofia_trench" if kind == "custom" else "orysa_loop")
                assert user.post_json("/avatar/save", {"avatar":data})[0] == 200
        assert not errors, errors
        browser.close()
        print("No hidden rigs across three entry points. Profile and room restored.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
