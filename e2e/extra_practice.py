"""Play both device-only games from a real chat. Neither should send moves."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


def run(port):
    people = [register(port, name) for name in ("viktoriia", "oleksii")]
    assert people[0].post_json("/users/oleksii/follow")[0] == 200
    assert people[1].post_json("/users/viktoriia/follow")[0] == 200
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":390,"height":844}, has_touch=True,
                                is_mobile=True, reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([dict(name=k,value=v,url=base) for k,v in people[0].cookies.items()])
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def track(request):
            path = urlsplit(request.url).path
            if path.endswith(("/board", "/duel", "/four", "/play", "/api/arena")):
                requests.append((request.method, path))

        page.on("request", track)
        page.set_default_timeout(8000)
        page.goto(base+"/messages/oleksii")
        page.locator("#reply-box").fill("Локальний чернетковий текст")
        arena = page.locator("dialog.arena-room")
        stage = arena.locator(".arena-stage")

        def capture(tag):
            if os.environ.get("PRACTICE_SHOTS"):
                page.screenshot(path=Path(os.environ["PRACTICE_SHOTS"])/(tag+".png"))

        def open_game(game):
            page.locator(".chat-more").tap()
            page.locator(".together-open:visible").tap()
            page.locator(".ob-practice-menu").tap()
            page.locator('[data-activity="'+game+'"]').tap()
            expect(arena).to_have_attribute("data-game",game)
            expect(arena).to_have_attribute("data-solo","true")
            expect(stage).to_have_attribute("data-turn","you")

        def resize(w,h,tag):
            page.set_viewport_size(dict(width=w,height=h))
            page.wait_for_timeout(150)
            assert stage.evaluate("""s=>s.scrollHeight<=s.clientHeight+1 &&
                s.scrollWidth<=s.clientWidth+1 && s.getBoundingClientRect().bottom<=innerHeight+1""")
            capture(tag)

        open_game("four")
        columns = stage.locator(".practice-column")
        expect(columns).to_have_count(7)
        expect(stage.locator(".practice-rack")).to_be_visible()
        for i in range(22):
            available = stage.locator(".practice-column:enabled")
            if not available.count():
                break
            available.first.tap()
            page.wait_for_function("""()=>document.querySelector('.arena-stage').dataset.turn!=='bot'""")
            if i==1:
                resize(690,320,"solo-four-land")
                resize(320,568,"solo-four-small")
            if stage.get_attribute("data-turn")=="over":
                break
        expect(stage.locator(".practice-win")).to_have_count(4)
        capture("solo-four-result")
        stage.locator(".practice-again").tap()
        expect(stage.locator(".practice-disc")).to_have_count(0)
        expect(arena.locator(".arena-score")).to_have_text("0 : 0")
        arena.locator(".arena-back").tap()

        open_game("duel")
        aim = stage.locator(".practice-aim")
        expect(aim).to_be_visible()
        capture("solo-duel-small")
        resize(690,320,"solo-duel-land")
        resize(390,844,"solo-duel")
        aim.tap()
        expect(stage.locator(".practice-fire")).to_have_text("Постріл")
        expect(stage.locator(".practice-choice")).to_be_enabled()
        stage.locator(".practice-fire").tap()
        expect(stage).to_have_attribute("data-turn","bot",timeout=13000)
        capture("solo-duel-bot")
        expect(stage).to_have_attribute("data-turn","you",timeout=14000)
        expect(stage.locator(".practice-title")).to_contain_text("2 / 6")
        stage.locator(".practice-fire").tap()
        page.wait_for_timeout(180)
        stage.locator(".practice-fire").tap()
        for _ in range(6):
            page.wait_for_function("""()=>{
              const stage=document.querySelector('.arena-stage');
              const button=stage.querySelector('.practice-fire');
              return stage.dataset.turn==='over'||(stage.dataset.turn==='you'&&!button.disabled&&button.textContent==='Постріл');
            }""", timeout=41000)
            if stage.get_attribute("data-turn")=="over":
                break
            stage.locator(".practice-fire").tap()
        expect(stage.locator(".practice-again")).to_be_visible()
        capture("solo-duel-result")
        stage.locator(".practice-again").tap()
        expect(stage.locator(".practice-title")).to_contain_text("1 / 6")
        expect(arena.locator(".arena-score")).to_have_text("0 : 0")
        arena.locator(".arena-back").tap()
        expect(stage).to_have_count(0)
        expect(page.locator("#reply-box")).to_have_value("Локальний чернетковий текст")
        assert not requests,requests
        assert not errors,errors

        # Opening a two-player dialog obtains its current invitation normally.
        # Its separate solo button must not post another request or invite.
        for game,dialog in (("four",".four-panel"),("duel",".duel-offer")):
            page.locator(".chat-more").tap()
            page.locator(".together-open:visible").tap()
            page.locator('[data-activity="'+game+'"]').tap()
            page.locator(dialog+'[open]:not([aria-busy="true"]) .practice-local').wait_for()
            page.wait_for_timeout(250)
            count=len(requests)
            page.locator(dialog+" .practice-local").tap()
            expect(arena).to_have_attribute("data-game",game)
            expect(stage).to_have_attribute("data-turn","you")
            assert len(requests)==count,requests
            arena.locator(".arena-back").tap()
        page.goto(base+"/play")
        requests.clear()
        for game in ("four", "duel"):
            page.locator('[data-activity="'+game+'"]').tap()
            expect(stage).to_have_attribute("data-turn","you")
            # Reserve the exact embedded-video slot without contacting YouTube.
            arena.evaluate("""m=>{m.classList.add("arena-with-video");
               m.querySelector(".arena-film").hidden=false;}""")
            resize(320,568,"practice-video-"+game)
            arena.locator(".arena-back").tap()
        assert not requests,requests
        assert not errors,errors
        browser.close()
        print("Local Four and Ricochet, bot turns, rematch, rotation and no gameplay requests OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"),str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
