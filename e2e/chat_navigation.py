"""Read a long direct conversation in a small mobile viewport, on a disposable DB."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def test_navigation(browser, port, database, width):
    base = f"http://127.0.0.1:{port}"
    member, contact = f"reader_{width}", f"author_{width}"
    person = register(port, member)
    author = register(port, contact)
    with social_app.connect(database) as conn:
        uid, pid = (conn.execute("SELECT id FROM users WHERE username=?", (name,)).fetchone()[0]
                    for name in (member, contact))
        conn.executemany("INSERT INTO messages(sender_id,recipient_id,created_at,body) VALUES(?,?,?,?)",
                         [(pid, uid, social_app.now_iso(), f"Листівка {n}") for n in range(1, 232)])
    page = browser.new_page(viewport={"width": width, "height": width * 2}, locale="uk-UA", is_mobile=True,
                            has_touch=True, reduced_motion="reduce", service_workers="block")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in person.cookies.items()])
    path = base + "/messages/" + contact
    page.goto(path)
    divider = page.locator("#unread-divider")
    count = page.locator(".unread-count")
    link = page.locator("a.unread-open")
    draft = page.locator("#reply-box")
    expect(divider).to_contain_text("· 100")
    expect(count).to_have_text("131")
    # Ordinary opens start at the latest message. The first unread batch
    # is still reachable via the return control tested immediately below.
    expect(page.get_by_text("Листівка 231", exact=True)).to_be_in_viewport(ratio=.99)
    expect(link).to_be_in_viewport()
    expect(page.locator(".unread-top")).to_be_in_viewport()
    page.locator(".unread-top").click()
    expect(divider).to_be_in_viewport()
    draft.fill("Продовжу читати")
    link.click()
    expect(page.get_by_text("Листівка 1", exact=True)).to_be_in_viewport()
    expect(count).to_have_text("31")
    expect(page.locator(".history-actions")).to_have_count(0)
    expect(draft).to_have_value("Продовжу читати")
    for view in (page.locator(".unread-pages"), link, page.locator(".unread-latest")):
        expect(view).to_be_in_viewport()
        assert view.evaluate("e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.evaluate("window.scrollTo(0,document.documentElement.scrollHeight)")
    expect(page.locator(".unread-top")).to_be_in_viewport()
    page.locator(".unread-top").click()
    expect(divider).to_be_in_viewport()
    link.click()
    expect(divider).to_contain_text("· 31")
    expect(link).to_have_count(0)
    expect(page.get_by_text("Листівка 101", exact=True)).to_be_in_viewport()
    first = page.locator(".bubble-row").first.get_attribute("id").split("-")[-1]
    assert author.post_json(f"/messages/{member}/{first}/delete", {})[0] == 200
    expect(divider).to_contain_text("· 30", timeout=8000)
    expect(page.get_by_text("Листівка 102", exact=True)).to_be_in_viewport()
    next_id = page.locator(".bubble-row").first.get_attribute("id").split("-")[-1]
    expect(page).to_have_url(path + "?unread=" + next_id)
    page.locator(".unread-latest").click()
    page.wait_for_url(path)
    expect(page.locator(".unread-pages")).to_have_count(0)
    expect(page.get_by_text("Листівка 231", exact=True)).to_be_in_viewport()
    expect(draft).to_have_value("Продовжу читати")
    assert not errors, errors
    page.context.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        database = str(Path(tmp) / "chat.db")
        server = social_app.make_server("127.0.0.1", 0, database, str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                         args=["--disable-webgl"])
            for size in (320, 390):
                test_navigation(browser, server.server_port, database, size)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()
