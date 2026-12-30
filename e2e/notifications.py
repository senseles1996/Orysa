"""Exercise notification grouping without touching a shared database."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
from test_app import Client


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "owner_demo")
    friends = []
    for name in ("marta_demo", "maria_demo"):
        client = Client(port)
        assert client.request("POST", "/register", data={
            "username": name, "display_name": "Марта Коваль", "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})[0] == 303
        friends.append(client)
    first, second = friends
    _, _, body = owner.post_json("/posts", {"body": "Сьогодні на виставці"})
    post = json.loads(body)["id"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/notifications")
        expect(page.locator(".activity-list")).to_contain_text("Поки що тихо")
        first.post_json("/users/owner_demo/follow")
        first.post_json(f"/posts/{post}/like")
        first.post_json(f"/posts/{post}/comments", {"body": "Привіт!"})
        for i, client in enumerate((first, second, first)):
            assert client.post_json("/messages/owner_demo", {"body": f"Повідомлення {i}"})[0] == 201
        page.reload()
        rows = page.locator(".activity-list a.dialog")
        expect(rows).to_have_count(5)
        expect(rows.first).to_have_attribute("href", "/messages/marta_demo")
        expect(rows.first).to_contain_text("Сповіщення з чату · 2")
        expect(rows.nth(1)).to_have_attribute("href", "/messages/maria_demo")
        expect(rows.nth(1)).to_contain_text("Повідомлення в чаті")
        expect(rows.first).to_contain_text("@marta_demo")
        expect(rows.nth(1)).to_contain_text("@maria_demo")
        expect(rows.nth(2).locator("small")).to_have_count(0)
        expect(rows.first.locator("canvas")).to_have_attribute("data-initials", "МК")
        expect(page.locator(".activity-list .notif-unread")).to_have_count(5)
        expect(page.locator(f'.activity-list a[href="/?notice_post={post}#post-{post}"]')).to_have_count(2)
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert rows.evaluate_all("""links=>links.every(a=>{
                const r=a.getBoundingClientRect();
                return r.height>=44 && a.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
            })""")
        rows.first.click()
        page.wait_for_url(base + "/messages/marta_demo")
        expect(page.locator(".conversation")).to_contain_text("Повідомлення 2")
        page.goto(base + "/notifications")
        expect(page.locator(".activity-list .notif-unread")).to_have_count(0)
        expect(rows).to_have_count(5)
        rows.nth(2).click()
        page.wait_for_url(base + f"/?notice_post={post}#post-{post}")
        expect(page.locator(f"#post-{post}")).to_be_visible()
        page.goto(base + "/notifications")
        rows.last.click()
        page.wait_for_url(base + "/profile/marta_demo")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "notifications.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
