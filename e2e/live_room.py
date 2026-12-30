"""Live room on a disposable server. All gifts use test accounts and test coins."""
from pathlib import Path
from shutil import which
import sqlite3
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_live(port, db):
    host, viewer = Client(port), Client(port)
    for client, username, name in [(host,"live_artist","Андрій"), (viewer,"viewer_test","Марта")]:
        assert client.request("POST", "/register", data={
            "username":username, "display_name":name, "password":"temporary123",
            "date_of_birth":"1990-01-01", "rules_accepted":"1"})[0] == 303
    with sqlite3.connect(db) as conn:
        uid = conn.execute("SELECT id FROM users WHERE username='viewer_test'").fetchone()[0]
        conn.execute("INSERT OR REPLACE INTO wallets(user_id,balance) VALUES(?,1000)",(uid,))
        social_app.grant_items(conn,uid,[("top","hoodie")],"test")
    assert host.post_json("/live/start", {"title":"Вечір у моєму світі"})[0] == 201
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", reduced_motion="reduce")
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: writes.append(r.url) if r.method=="POST" else None)
        def enter(client=None):
            page.context.clear_cookies()
            if client:
                page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in client.cookies.items()])
            page.goto(url+"/live/live_artist")
            expect(page.locator(".broadcast-head")).to_be_visible()
        enter(viewer)
        gift = page.locator(".broadcast-gift")
        expect(gift).to_be_visible()
        expect(page.locator(".live-room canvas[data-avatar3d-ready]")).to_be_visible(timeout=60000)
        for width,height in ((320,568),(768,850),(390,844)):
            page.set_viewport_size({"width":width,"height":height})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            expect(page.locator(".bottom-nav")).to_be_hidden()
            expect(page.locator(".broadcast-actions")).to_be_in_viewport(ratio=.99)
        field = page.locator('.broadcast-actions input[name=body]')
        field.focus()
        page.evaluate("""() => {
            Object.defineProperty(visualViewport, 'height', {value:400, configurable:true});
            visualViewport.dispatchEvent(new Event('resize'));
        }""")
        page.wait_for_function("document.querySelector('.broadcast-actions').getBoundingClientRect().bottom <= 400", timeout=1500)
        box = field.bounding_box()
        assert box["y"] + box["height"] <= 400
        page.evaluate("delete visualViewport.height; visualViewport.dispatchEvent(new Event('resize'))")
        field.fill("Привіт! Який гарний образ 💜")
        field.press("Enter")
        expect(page.locator(".live-chat-item")).to_contain_text("Марта")
        expect(page.locator(".live-chat .muted")).to_have_count(0)
        expect(page.locator(".comments")).to_have_count(0)
        toggle = page.locator(".broadcast-head [aria-controls=broadcast-chat]")
        toggle.click()
        expect(page.locator(".live-chat")).to_be_hidden()
        toggle.click()
        expect(page.locator(".live-chat")).to_be_visible()
        expect(page.locator(".broadcast-leave")).to_have_count(0)
        page.locator(".broadcast-head button").first.click()
        expect(page.locator('dialog[open] form[action^="/report/"]')).to_be_visible()
        page.keyboard.press("Escape")
        gift.click()
        tiles = page.locator(".gift-tile")
        expect(tiles).to_have_count(60, timeout=12000)
        expect(page.locator(".gift-tabs button").first).to_have_attribute("aria-pressed","true")
        page.set_viewport_size({"width":320,"height":568})
        budget = page.locator(".gift-budget")
        expect(page.locator(".gift-tools .gift-info")).to_contain_text("1000 ◈")
        tiles.last.click()
        expect(page.locator(".gift-review .btn-primary")).to_be_disabled()
        budget.select_option("balance")
        expect(page.locator(".gift-review")).to_be_hidden()
        visible = page.locator(".gift-tile:visible")
        for option, limit in [("balance",1000), ("250",250), ("50",50)]:
            budget.select_option(option)
            prices = visible.evaluate_all("tiles => tiles.map(tile => Number(tile.dataset.price))")
            assert max(prices) == limit and len(prices) < 60
        budget.select_option("all")
        expect(visible).to_have_count(60)
        tiles.first.click()
        sample = page.locator(".gift-sample .gift-art")
        replay = page.locator(".gift-replay")
        expect(sample).to_have_text("✨")
        expect(replay).to_be_hidden()
        assert sample.evaluate("el => getComputedStyle(el).animationName") == "none"
        expect(page.locator(".gift-review .btn-primary")).to_be_in_viewport()
        assert page.locator("dialog[open]").evaluate("el => el.scrollWidth <= el.clientWidth")
        assert len(writes)==1
        page.locator(".gift-review .btn-primary").click()
        expect(page.locator(".broadcast-status")).to_contain_text("надіслано")
        expect(page.locator(".live-effect")).to_have_count(0)
        page.emulate_media(reduced_motion="no-preference")
        gift.click()
        tiles.nth(1).click()
        expect(sample).to_have_text("🌹")
        expect(page.locator(".gift-review .btn-primary")).to_contain_text("10 ◈")
        replay.click()
        assert sample.evaluate("el => getComputedStyle(el).animationName") == "orysa-preview-arrival"
        page.set_viewport_size({"width":390,"height":844})
        page.locator(".gift-tabs button").last.click()
        expect(sample).to_be_hidden()
        expect(budget).to_be_hidden()
        shirt = tiles.filter(has_text="Худі")
        expect(shirt).to_be_visible()
        shirt.click()
        expect(sample.locator(".garment-photo")).to_be_visible()
        expect(page.locator(".gift-review")).to_contain_text("@live_artist")
        assert len(writes)==2
        page.locator(".gift-review .btn-primary").click()
        expect(page.locator(".live-effect")).to_be_visible()
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT balance FROM wallets WHERE user_id=?", (uid,)).fetchone()[0] == 995
            assert conn.execute("SELECT username FROM users JOIN inventory ON user_id=users.id WHERE field='top' AND value='hoodie'").fetchall() == [("live_artist",)]
        assert len(writes)==3
        chat_url = page.locator(".broadcast-actions form").get_attribute("action")
        for i in range(6):
            assert host.post_json(chat_url, {"body":f"{i} " + "Добрий вечір! " * 6})[0] == 201
        enter()
        chat = page.locator(".live-chat")
        chat.evaluate("el => el.scrollTop = 0")
        assert host.post_json(chat_url, {"body":"Нове повідомлення"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        jump = page.locator(".broadcast-jump")
        expect(jump).to_be_visible()
        assert chat.evaluate("el => el.scrollTop") == 0
        jump.click()
        expect(jump).to_be_hidden()
        expect(chat.locator(".live-chat-item").last).to_be_in_viewport()
        expect(gift).to_have_count(0)
        expect(page.locator(".broadcast-login")).to_be_visible()
        enter(host)
        expect(gift).to_have_count(0)
        leave = page.locator(".broadcast-leave")
        exit_link = page.locator(".broadcast-head > a")
        exit_link.click()
        expect(leave.locator("a")).to_have_attribute("href","/live")
        page.keyboard.press("Escape")
        expect(leave).to_be_hidden()
        assert len(writes)==3
        exit_link.click()
        leave.locator(".btn-primary").click()
        page.wait_for_url(url+"/live")
        assert writes[3:] == [url+"/live/stop"]
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT COUNT(*) FROM live_sessions WHERE ended_at IS NULL").fetchone()[0] == 0
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp)/"test.db")
        server = social_app.make_server("127.0.0.1",0,db)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check_live(server.server_port,db)
        finally:
            server.shutdown()
            server.server_close()
