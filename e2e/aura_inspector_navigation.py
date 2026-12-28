"""The Aura furniture inspector is a local step, not an exit from the room."""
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
            inspect = page.locator(".aura-inspect")
            dialog = page.locator("dialog.aura-detail")
            expect(inspect).to_be_visible()
            original_length = page.evaluate("history.length")
            inspect.tap()
            expect(dialog).to_be_visible()
            page.evaluate("history.back()")
            expect(dialog).to_be_hidden()
            expect(page).to_have_url(room_url)
            expect(inspect).to_be_focused()
            # Forward opens exactly the same local inspector, not another room.
            page.evaluate("history.forward()")
            expect(dialog).to_be_visible()
            expect(page).to_have_url(room_url)
            assert page.evaluate("history.length") == original_length + 1
            # Both on-screen close and Escape consume only the inspector entry.
            dialog.locator(".aura-close").tap()
            expect(dialog).to_be_hidden()
            expect(inspect).to_be_focused()
            page.wait_for_function("history.state?.orysaAuraInspector == null")
            inspect.tap()
            expect(dialog).to_be_visible()
            page.keyboard.press("Escape")
            expect(dialog).to_be_hidden()
            expect(inspect).to_be_focused()
            page.wait_for_function("history.state?.orysaAuraInspector == null")
            assert page.evaluate("history.length") == original_length + 1
            assert not page.locator(".aura-orbit canvas").count()
            # Reloading a local history entry restores its inspector without
            # adding another entry or making Close navigate out of the room.
            inspect.tap()
            expect(dialog).to_be_visible()
            page.reload()
            expect(dialog).to_be_visible()
            dialog.locator(".aura-close").tap()
            expect(dialog).to_be_hidden()
            expect(inspect).to_be_focused()
            page.wait_for_function("history.state?.orysaAuraInspector == null")
            expect(page).to_have_url(room_url)
            assert page.evaluate("history.length") == original_length + 1
            # A second Back is free to leave the room.
            page.evaluate("history.back()")
            expect(page).to_have_url(base + "/profile/aura_back_owner")
            assert not writes and not errors, (writes, errors)
            print(f"Aura inspector Back / Forward / Close / Escape passed at {width}x{height}", flush=True)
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
