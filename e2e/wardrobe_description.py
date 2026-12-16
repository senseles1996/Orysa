"""Verify the accessible wardrobe description before 3D loads and after edits."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(browser, port, lang, initial, changed, pose):
    user = register(port, "outfit_" + lang)
    assert user.post_json("/settings/language", {"language": lang})[0] == 200
    url = f"http://127.0.0.1:{port}"
    page = browser.new_page(locale=lang, viewport={"width": 320, "height": 568},
                            service_workers="block", reduced_motion="reduce")
    page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in user.cookies.items()])
    page.route("**/avatar3d.js*", lambda route: route.abort())
    page.goto(url + "/avatar")
    canvas = page.locator("canvas[data-avatar-editor]")
    label = canvas.get_attribute("aria-label")
    print(lang, label)
    assert initial in label and pose in label and "tshirt" not in label
    expect(page.locator(".wardrobe-stage > p.visually-hidden")).to_be_hidden()
    page.locator('[data-avatar-value="shirt"]').click()
    next_label = canvas.get_attribute("aria-label")
    assert changed in next_label and initial not in next_label
    page.locator('[data-avatar-value="hoodie"]').click()
    expect(canvas).to_have_attribute("aria-label", next_label)
    page.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=which("chromium"))
            check(browser, server.server_port, "uk", "Футболка", "Сорочка", "Спокійна")
            check(browser, server.server_port, "en", "T-shirt", "Shirt", "Relaxed")
            browser.close()
        finally:
            server.shutdown()
            server.server_close()
