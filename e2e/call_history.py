"""Exercise call history with two temporary accounts and expired test calls."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from shutil import which
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    a = register(port, "marta_demo")
    b = register(port, "lilia_demo")
    for user, name in ((a, "lilia_demo"), (b, "marta_demo")):
        assert user.post_json(f"/users/{name}/follow", {})[0] == 200
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--disable-webgl", "--disable-back-forward-cache"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(5000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url) if r.method == "POST" else None)
        page.add_init_script("""window.devicesRequested = false;
          navigator.mediaDevices.getUserMedia = async () => {
            window.devicesRequested = true;
            throw Error('Unexpected capture');
          };""")
        page.goto(base + "/calls")
        # The empty-state shortcut is deliberately hidden while the dock
        # provides the same destination. Follow the visible control.
        page.locator('nav.bottom-nav a[href="/messages"]:visible, .calls-log a[href="/messages"]:visible').click()
        page.wait_for_url(base + "/messages")
        expired = (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat(timespec="seconds")
        with patch.object(social_app, "now_iso", return_value=expired):
            assert a.post_json("/calls", {"to": "lilia_demo", "mode": "audio"})[0] == 201
        assert b.request("GET", "/calls/incoming")[0] == 200
        page.goto(base + "/calls")
        filters = page.locator(".calls-log .inbox-filters button")
        filters.last.click()
        expect(page.locator(".calls-log [role=status]")).to_be_visible()
        with patch.object(social_app, "now_iso", return_value=expired):
            assert b.post_json("/calls", {"to": "marta_demo", "mode": "video"})[0] == 201
        assert a.request("GET", "/calls/incoming")[0] == 200
        status, _, data = b.post_json("/calls", {"to": "marta_demo", "mode": "avatar"})
        assert status == 201
        assert a.post_json(f'/calls/{json.loads(data)["id"]}/decline', {})[0] == 200
        page.reload()
        rows = page.locator(".personal-call:visible")
        expect(rows).to_have_count(3)
        expect(rows.locator(".call-person-link .chat-face")).to_have_count(3)
        expect(rows.first.locator(".call-person-link .chat-face")).to_have_css("border-radius", "50%")
        expect(rows.first.locator(".call-person-link .chat-face")).to_have_css("width", "44px")
        assert rows.first.locator(".call-person-link .chat-face").evaluate(
            "e=>e.classList.contains('face-ready') || getComputedStyle(e,'::before').content !== 'none'"), "empty portrait fallback"
        expect(rows.last).to_contain_text("Без відповіді")
        expect(rows.locator(".chat-face")).to_have_count(3)
        rows.first.locator(".call-details").click()
        history = page.locator("dialog.contact-calls")
        expect(history.locator("li")).to_have_count(3)
        expect(history.locator("li.missed")).to_have_count(1)
        expect(history.locator("a").first).to_have_attribute("href", "/calls/lilia_demo")
        expect(history.locator("a").last).to_have_attribute("href", "/calls/lilia_demo?mode=video")
        assert not page.evaluate("devicesRequested")
        page.keyboard.press("Escape")
        expect(history).to_be_hidden()
        page.locator(".recent-launch").click()
        sheet = page.locator(".recent-sheet")
        expect(sheet.locator(".recent-person:visible")).to_have_count(1)
        sheet.locator(".recent-find").fill("unknown")
        expect(sheet.locator(".recent-person:visible")).to_have_count(0)
        sheet.locator(".recent-find").fill("@lilia")
        expect(sheet.locator('a[href="/calls/lilia_demo"]')).to_be_visible()
        assert not page.evaluate("devicesRequested") and base + "/calls" not in requests
        sheet.locator("h2 button").focus()
        page.keyboard.press("Escape")
        expect(sheet).to_be_hidden()
        expect(sheet.locator(".recent-find")).to_have_value("")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 740})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert rows.locator("a").evaluate_all("""links=>links.every(a=>{
              const r=a.getBoundingClientRect();
              return r.left>=0 && r.right<=innerWidth && r.width>=44 && r.height>=44 && a.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
            })""")
        filters.last.click()
        expect(rows).to_have_count(1)
        expect(rows).to_contain_text("вхідний · Відео · пропущено")
        expect(filters.last).to_have_attribute("aria-pressed", "true")
        # A chat opened via the recent contacts sheet must return to the
        # same filter, just like a direct row link.
        page.locator(".recent-launch").click()
        sheet.locator('a[href="/messages/lilia_demo"]').click()
        page.wait_for_url(base + "/messages/lilia_demo")
        page.go_back()
        expect(filters.last).to_have_attribute("aria-pressed", "true")
        expect(rows).to_have_count(1)
        filters.first.click()
        expect(rows).to_have_count(3)
        page.set_viewport_size({"width": 320, "height": 568})
        assert rows.locator(".call-details .muted").evaluate_all("""labels =>
            labels.length === 3 && labels.every(el => el.scrollWidth <= el.clientWidth + 1 &&
              el.scrollHeight <= el.clientHeight + 1)"""), "Call outcomes must remain readable"
        filters.first.focus()
        page.keyboard.press("ArrowRight")
        expect(filters.last).to_be_focused()
        expect(filters.first).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("Home")
        expect(filters.first).to_be_focused()
        page.keyboard.press("End")
        expect(filters.last).to_be_focused()
        page.keyboard.press("Enter")
        expect(rows).to_have_count(1)
        search = page.locator(".call-search")
        search.fill("невідомий контакт")
        expect(rows).to_have_count(0)
        expect(page.locator(".calls-log [role=status]")).to_be_visible()
        search.fill("@lilia_demo")
        expect(rows).to_have_count(1)
        rows.locator('a[href^="/messages/"]').click()
        page.wait_for_url(base + "/messages/lilia_demo")
        page.go_back()
        expect(page).to_have_url(base + "/calls")
        expect(filters.last).to_have_attribute("aria-pressed", "true")
        expect(rows).to_have_count(1)
        # Search input stays local; never persist a person's name or handle.
        expect(search).to_have_value("")
        assert "@lilia_demo" not in page.evaluate("JSON.stringify(history.state)")
        rows.locator('a[href^="/profile/"]').click()
        page.wait_for_url(base + "/profile/lilia_demo")
        page.go_back()
        expect(filters.last).to_have_attribute("aria-pressed", "true")
        expect(rows).to_have_count(1)
        page.goto(base + "/messages")
        page.goto(base + "/calls")
        expect(filters.first).to_have_attribute("aria-pressed", "true")
        expect(rows).to_have_count(3)
        filters.last.click()
        expect(rows.locator('a[href^="/messages/"]')).to_have_attribute("aria-label", "Написати lilia_demo (@lilia_demo)")
        rows.locator('a[href^="/calls/"]').click()
        # Проміжної сторінки більше немає: перехід із журналу одразу
        # починає дзвінок — сервер створює виклик, а стаб пристроїв
        # відповідає відмовою, і екран чесно показує «немає доступу».
        page.wait_for_url(base + "/calls/lilia_demo")
        page.wait_for_function("devicesRequested")
        assert base + "/calls" in requests
        expect(page.locator("#call-status")).to_contain_text("Немає доступу")
        page.go_back()
        expect(filters.last).to_have_attribute("aria-pressed", "true")
        expect(rows).to_have_count(1)
        page.goto(base + "/calls")
        rows.first.locator('a[href^="/messages/"]').click()
        page.wait_for_url(base + "/messages/lilia_demo")
        page.goto(base + "/calls")
        page.set_viewport_size({"width": 320, "height": 340})
        link = rows.last.locator('a[href^="/profile/"]')
        link.scroll_into_view_if_needed()
        offset = page.evaluate("scrollY")
        assert offset > 0
        link.click()
        page.wait_for_url(base + "/profile/lilia_demo")
        page.go_back()
        expect(filters.first).to_have_attribute("aria-pressed", "true")
        page.wait_for_function("() => Math.abs(scrollY - history.state.orysaCalls.y) < 3")
        assert abs(page.evaluate("scrollY") - offset) < 3
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "calls.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
