"""Two independent phone sessions. Use a synthetic track, never a private recording."""
from pathlib import Path
from shutil import which
from time import monotonic
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def wait_for(page, predicate):
    deadline = monotonic() + 9
    while not page.evaluate(predicate):
        assert monotonic() < deadline, predicate
        page.wait_for_timeout(100)


def check(server):
    base = f"http://127.0.0.1:{server.server_port}"
    users = [register(server.server_port, user) for user in ("song_owner","song_peer")]
    for client, peer in zip(users, ("song_peer","song_owner")):
        assert client.post_json(f"/users/{peer}/follow", {})[0] == 200
    audio = subprocess.check_output(["ffmpeg","-v","error","-f","lavfi","-i","sine=d=65",
                                     "-c:a","libmp3lame","-f","mp3","pipe:1"])
    with sync_playwright() as pw:
        browsers = [pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                       args=["--disable-webgl"]) for _ in users]
        a,b = [browser.new_page(viewport={"width":width,"height":700},locale="uk-UA",is_mobile=True,
                                has_touch=True,service_workers="block") for browser,width in zip(browsers,(390,320))]
        errors = []
        for page,client,peer in zip((a,b),users,("song_peer","song_owner")):
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.set_default_timeout(9000)
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in client.cookies.items()])
            page.goto(base+"/messages/"+peer)
        a.locator("#reply-box").fill("Привіт")
        dots = b.locator(".peer-typing .typing-dots")
        expect(dots).to_be_visible(timeout=7500)
        assert dots.evaluate("d => d.children.length === 3 && d.getAnimations({subtree:true}).length === 3")
        a.locator("#reply-box").fill("")
        expect(dots).to_be_hidden()
        a.locator(".attach-plus").tap()
        a.locator(".song-option").tap()
        with a.expect_file_chooser() as chooser:
            a.locator(".music-local").tap()
        chooser.value.set_files({"name":"Вечір біля моря.mp3","mimeType":"audio/mpeg","buffer":audio})
        a.locator(".song-upload .btn-primary").tap()
        expect(a.locator(".song-track")).to_be_visible(timeout=10000)
        a.locator(".song-track").tap()
        expect(b.locator(".listen-bar")).to_be_visible(timeout=8000)
        expect(b.locator(".listen-title")).to_have_text("Вечір біля моря")
        assert b.locator(".listen-audio").evaluate("p=>p.paused && !p.currentSrc")
        wait_for(a,"document.querySelector('.listen-audio').currentTime>2")
        b.locator(".listen-toggle").tap()
        wait_for(b,"document.querySelector('.listen-audio').currentTime>1.5")
        def position(page):
            return page.locator(".listen-audio").evaluate("p=>p.currentTime")
        print("join",position(a),position(b))
        assert abs(position(a)-position(b)) < .65
        b.locator("#reply-box").fill("Чую!")
        b.locator(".message-form button[type=submit]").tap()
        expect(a.get_by_text("Чую!",exact=True)).to_be_visible(timeout=8000)
        for page in (a,b):
            assert page.locator(".listen-bar").evaluate("""bar=>bar.clientWidth>=bar.scrollWidth &&
                  document.documentElement.scrollWidth<=innerWidth && !bar.querySelector('audio').paused""")
        b.locator(".listen-toggle").tap()
        for page in (a,b):
            wait_for(page,"document.querySelector('.listen-audio').paused")
        a.locator(".listen-seek").evaluate("""s=>{s.value=31000;s.dispatchEvent(new Event("change"))}""")
        wait_for(b,"Math.abs(document.querySelector('.listen-audio').currentTime-31)<.5")
        a.locator(".listen-toggle").tap()
        wait_for(b,"document.querySelector('.listen-audio').currentTime>32")
        assert abs(position(a)-position(b)) < .65
        b.reload()
        expect(b.locator(".song-track")).to_be_visible()
        expect(b.locator(".listen-bar")).to_be_visible()
        assert b.locator(".listen-audio").evaluate("p=>p.paused")
        b.locator(".listen-close").tap()
        expect(b.locator(".listen-bar")).to_be_hidden()
        assert not a.locator(".listen-audio").evaluate("p=>p.paused")
        b.locator(".song-track").tap()
        wait_for(b,"document.querySelector('.listen-audio').currentTime>30")
        a.locator(".listen-close").tap()
        for page in (a,b):
            expect(page.locator(".listen-bar")).to_be_hidden(timeout=8000)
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
