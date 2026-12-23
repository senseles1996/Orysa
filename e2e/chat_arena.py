"""Two authenticated mobile players using the real chat, renderer and board API."""
from pathlib import Path
from shutil import which
import os
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    people = ["mariia", "andrii"]
    users = [register(port, name) for name in people]
    for i, client in enumerate(users):
        assert client.post_json("/users/" + people[1-i] + "/follow")[0] == 200
    assert users[1].post_json("/settings/language", {"language": "en"})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        pages, errors = [], []
        for i, user in enumerate(users):
            p = browser.new_page(viewport={"width": [390,320][i], "height": [844,600][i]},
                                 has_touch=True, is_mobile=True, service_workers="block",
                                 reduced_motion=["no-preference","reduce"][i])
            p.set_default_timeout(12000)
            p.on("pageerror", lambda error: errors.append(str(error)))
            p.context.add_cookies([dict(name=k,value=v,url=base) for k,v in user.cookies.items()])
            p.goto(base+"/messages/"+people[1-i])
            pages.append(p)
        a,b = pages

        def capture(p, name):
            if os.environ.get("ARENA_SHOTS"):
                p.screenshot(path=str(Path(os.environ["ARENA_SHOTS"])/(name+".png")))

        def synced(game, revision):
            for p in pages:
                shell=p.locator(f'.arena-room[open][data-game="{game}"]')
                expect(shell).to_have_attribute("data-revision",str(revision),timeout=14000)
                assert shell.evaluate("""d=>d.scrollWidth<=d.clientWidth+1 &&
                    d.scrollHeight<=d.clientHeight+1 && document.documentElement.scrollWidth<=innerWidth"""), game
            assert not errors, errors

        def play(p, button):
            with p.expect_response(lambda r:r.url.endswith("/board") and
                    r.request.method=="POST" and r.request.post_data_json["action"]=="move") as result:
                p.locator(".arena-room "+button).tap()
            assert result.value.ok, result.value.status
            return result.value.json()["board"]

        draft = "До наступної партії!"
        a.locator("#reply-box").fill(draft)
        for game, button in (("pool",".pool-shoot"), ("tennis",".rally-hit"), ("hockey",".rally-hit"),
                             ("penalty",".op-confirm"), ("tower",".tw-drop")):
            a.locator(".chat-more").tap()
            a.locator(".together-open:visible").tap()
            expect(a.locator(".pair-grid .game-miniature")).to_have_count(14)
            a.locator('[data-activity="'+game+'"]').tap()
            a.locator(".ob-start").tap()
            b.locator('.ob-panel[data-game="'+game+'"] .ob-open').tap()
            synced(game,0)
            a.locator(".arena-help").tap()
            expect(a.locator(".arena-instructions")).to_be_visible()
            a.locator(".arena-help").tap()
            b.locator(".arena-audio").tap()
            expect(b.locator(".arena-audio")).to_have_attribute("aria-pressed","true")
            for size in ({"width":690,"height":320},{"width":320,"height":600}):
                b.set_viewport_size(size)
                b.wait_for_timeout(235)
                assert b.locator(".arena-stage").evaluate("""s=>{
                  const r=s.getBoundingClientRect();
                  return r.left>=-1 && r.top>=0 && r.bottom<=innerHeight+1 &&
                    s.scrollWidth<=s.clientWidth+1 && s.scrollHeight<=s.clientHeight+1 &&
                    [...s.querySelectorAll('canvas')].some(c=>c.width>0&&c.height>0&&c.clientWidth>60)
                }"""),(game,size)
                capture(b,game+str(size["width"]))
            result = play(b,button)
            synced(game,1)
            assert result["revision"] == 1
            if game=="penalty":
                assert result["board"]["last"] is None
                assert play(a,button)["board"]["last"]
            else:
                assert result["board"]["turn"]==0
                play(a,button)
            synced(game,2)
            for p in pages:
                p.locator(".arena-back").tap()
                expect(p.locator(".arena-stage")).to_have_count(0)
            expect(a.locator("#reply-box")).to_have_value(draft)
            print(game,"two moves, rotation, return and draft OK",flush=True)
        b.reload()
        b.locator(".pair-gamepad").tap()
        b.locator('[data-activity=tower]').tap()
        expect(b.locator(".arena-room")).to_have_attribute("data-revision","2")
        b.evaluate("document.dispatchEvent(new Event('orysa:chat-locked'))")
        expect(b.locator(".arena-room,.ob-panel,.together-hub")).to_have_count(0)
        assert not errors,errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"),str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
