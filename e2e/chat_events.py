"""Two independent Chromium sessions, with and without WebSocket delivery."""
from pathlib import Path
from shutil import which
import tempfile
import threading
from time import monotonic

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(server):
    base = f"http://127.0.0.1:{server.server_port}"
    a, b = (register(server.server_port, name) for name in ("lilia_demo", "maks_demo"))
    for client, name in [(a, "maks_demo"), (b, "lilia_demo")]:
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200
    frames, errors = [], []
    with sync_playwright() as pw:
        browsers = [pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                       args=["--disable-webgl"]) for _ in range(2)]
        sender, receiver = [browser.new_page(viewport={"width": 390, "height": 844},
                                             service_workers="block") for browser in browsers]
        receiver.on("websocket", lambda ws: ws.on("framereceived", lambda frame: frames.append(frame)))
        for page, client, partner in [(sender, a, "maks_demo"), (receiver, b, "lilia_demo")]:
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.goto(base + "/messages/" + partner)
        receiver.wait_for_timeout(350)
        sender.locator("#reply-box").fill("Вітаю з Orysa")
        start = monotonic()
        sender.locator(".message-form button[type=submit]").click()
        expect(receiver.get_by_text("Вітаю з Orysa", exact=True)).to_be_visible(timeout=8000)
        print("send to display (ms)", round(1000 * (monotonic() - start)))
        assert "message" in frames, frames
        start = monotonic()
        assert a.post_json("/calls", {"to": "maks_demo", "mode": "video"})[0] == 201
        expect(receiver.locator(".incoming-call")).to_be_visible()
        print("dial to banner (ms)", round(1000 * (monotonic() - start)))
        assert "ring" in frames, frames
        server.wakeups.enabled = False
        receiver.reload()
        expect(receiver.locator('meta[name="orysa-events"]')).to_have_count(0)
        assert a.post_json("/messages/maks_demo", {"body": "Резервна доставка"})[0] == 201
        expect(receiver.get_by_text("Резервна доставка", exact=True)).to_be_visible(timeout=9000)
        assert not errors, errors
        for browser in browsers:
            browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server)
        finally:
            server.shutdown()
            server.server_close()
