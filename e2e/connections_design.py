"""Connection requests use the same Figma actions and retain directory context."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from figma_design_system import action


def check(port):
    base = f"http://127.0.0.1:{port}"
    me = register(port, "cx_design_owner")
    assert me.post_json("/settings/privacy", {"is_private": "1"})[0] == 200
    people = [(register(port, "cx_design_peer_" + str(n)), "cx_design_peer_" + str(n)) for n in range(3)]
    for peer, _ in people:
        assert peer.post_json("/users/cx_design_owner/follow", {})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl","--disable-features=BackForwardCache"])
        for n, (theme,w,h) in enumerate((("dark",320,640),("light",390,844))):
            page = browser.new_page(viewport={"width":w,"height":h}, locale="uk-UA",
                color_scheme=theme, is_mobile=True, has_touch=True, service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in me.cookies.items()] +
                                     [{"name":"orysa_theme","value":theme,"url":base}])
            page.set_default_timeout(6000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            name = people[n][1]
            directory = base + "/connections?tab=requests&q=" + name
            page.goto(directory)
            expect(page.locator(".cx-person")).to_have_count(1)
            approve, reject = ".cx-approve", ".cx-reject"
            action(page, approve, "primary", theme)
            action(page, reject, "secondary", theme)
            action(page, ".cx-directory form[role=search] button", "quiet", theme, size=44, radius=22)
            tabs = page.locator(".cx-tabs")
            assert tabs.evaluate("""nav => [...nav.querySelectorAll('a')].every(a =>
              a.scrollWidth <= a.clientWidth + 1 && a.getBoundingClientRect().height >= 44)"""), "Truncated tab label"
            page.wait_for_function("""() => {
              const row=document.querySelector('.cx-tabs').getBoundingClientRect();
              const a=document.querySelector('.cx-tabs [aria-current=page]').getBoundingClientRect();
              return a.left >= row.left-1 && a.right <= row.right+1;
            }""")
            # Two equal text actions plus no horizontal overflow.
            boxes = [page.locator(x).bounding_box() for x in (approve, reject)]
            assert abs(boxes[0]["width"]-boxes[1]["width"]) <= 1 and boxes[0]["y"] == boxes[1]["y"], boxes
            # Native Back restores the chosen person, query and current tab.
            row = page.locator(".cx-person")
            row.tap()
            expect(page).to_have_url(base + "/profile/" + name)
            page.go_back()
            expect(page).to_have_url(directory)
            expect(page.locator(".cx-directory input[type=search]")).to_have_value(name)
            expect(row).to_be_focused()
            page.keyboard.press("Tab")
            expect(page.locator(approve)).to_be_focused()
            expected = "rgb(178, 203, 250)" if theme == "dark" else "rgb(51, 91, 150)"
            expect(page.locator(approve)).to_have_css("outline-width", "2px")
            expect(page.locator(approve)).to_have_css("outline-color", expected)
            expect(page.locator(approve)).to_have_css("outline-style", "solid")
            # Approve/decline are distinct actions and still process the correct request.
            page.locator(approve if n == 0 else reject).tap()
            expect(page.locator(".cx-empty")).to_be_visible()
            expect(page.locator(".cx-status")).to_contain_text("прийнято" if n==0 else "відхилено")
            assert not errors, errors
            page.close()
        page = browser.new_page(viewport={"width":320,"height":640},locale="uk-UA",service_workers="block",color_scheme="dark")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in me.cookies.items()])
        page.goto(base + "/connections?tab=followers")
        expect(page.locator('.cx-person[href="/profile/' + people[0][1] + '"]')).to_be_visible()
        expect(page.locator('.cx-person[href="/profile/' + people[1][1] + '"]')).to_have_count(0)
        action(page, ".cx-chat", "secondary", "dark", size=44, radius=22)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
            print("Connections Figma actions, accessible tabs, request decisions and Back passed")
        finally:
            server.shutdown()
            server.server_close()
