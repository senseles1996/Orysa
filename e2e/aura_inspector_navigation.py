"""Retired Aura links return to the saved interior without a phantom history entry."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "aura_back_owner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl", "--disable-features=BackForwardCache"])
        for name, width, height in (("iPhone 13", 390, 844), ("Pixel 7", 915, 412)):
            page = browser.new_page(**{**pw.devices[name], "viewport": {"width": width, "height": height}},
                                    locale="uk-UA", reduced_motion="reduce", service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
            page.set_default_timeout(6000)
            errors, writes = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
            page.goto(base + "/profile/aura_back_owner")
            page.goto(base + "/me?tab=world&room=aura")
            room_url = page.url
            expect(page.locator(".miso-floor")).to_be_visible()
            assert 'room=aura' not in room_url
            page.go_back()
            expect(page).to_have_url(base + "/profile/aura_back_owner")
            page.go_forward()
            expect(page).to_have_url(room_url)
            expect(page.locator(".miso-floor")).to_be_visible()
            expect(page.locator(".aura-inspect,.aura-detail,.aura-choice")).to_have_count(0)
            assert not writes and not errors, (writes, errors)
            page.close()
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
