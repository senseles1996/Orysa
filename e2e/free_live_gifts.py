"""Check free live effects between three local tabs without charging a wallet."""
from shutil import which
import os
import subprocess
from pathlib import Path
from unittest.mock import patch
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from live_room import Client, social_app


def check(port, db):
    url = f"http://127.0.0.1:{port}"
    host, fan, audience = [Client(port) for _ in range(3)]
    for client, username, name in ((host, "my_host", "Катя"), (fan, "my_fan", "Тарас"),
                                   (audience, "my_audience", "Марія")):
        status, _, _ = client.request("POST", "/register", data={
            "username": username, "display_name": name, "password": "temporary123",
            "date_of_birth": "1990-01-01", "rules_accepted": "1"})
        assert status == 303
    assert audience.post_json("/settings/language", {"language":"en"})[0] == 200
    with social_app.connect(db) as conn:
        uid = conn.execute("SELECT id FROM users WHERE username='my_audience'").fetchone()[0]
        earned = social_app.earn_coins(conn, uid, "mission")
        conn.commit()
    assert host.post_json("/live/start", {"title":"Музика на заході сонця"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        errors, posts = [], []

        def enter(user, reduce):
            page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                                    has_touch=True, is_mobile=True, service_workers="block",
                                    reduced_motion="reduce" if reduce else "no-preference")
            page.add_init_script("""window.roomEffects = [];
                new MutationObserver(records => {
                  for (const record of records) for (const node of record.addedNodes) {
                    if (!node.matches?.('.live-applause-pill')) continue;
                    window.roomEffects.push({text: node.textContent,
                      animation: getComputedStyle(node).animationName});
                  }
                }).observe(document, {subtree:true,childList:true})""")
            page.set_default_timeout(8000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and not (r.url.endswith("/gifts") and r.post_data_json.get("kind") == "enter") else None)
            page.context.add_cookies([{"name":k, "value":v, "url":url} for k,v in user.cookies.items()])
            page.goto(url + "/live/my_host")
            expect(page.locator(".live-applause")).to_have_count(1)
            return page

        h, f, a = enter(host, False), enter(fan, False), enter(audience, True)
        expect(h.locator(".live-free-gift")).to_have_count(0)
        f.locator(".broadcast-gift").tap()
        expect(f.locator(".live-free-gift:visible")).to_have_count(4)
        expect(f.locator(".gift-tile")).to_have_count(60)
        expect(f.locator(".gift-shelf .film-art")).to_have_count(9)
        assert not f.evaluate("performance.getEntriesByType('resource').some(e=>e.name.includes('/firebird'))")
        a.locator(".broadcast-gift").tap()
        for page, amount, heading, activity in (
            (f, 0, "Як заробити OC", "Операцій ще немає"),
            (a, earned, "How to earn OC", "Mission"),
        ):
            wallet = page.locator(".wallet-sheet")
            if page is a:
                page.route("**/api/v1/me/wallet?*", lambda route: route.fulfill(status=503), times=1)
            page.locator(".wallet-open").tap()
            if page is a:
                wallet.locator(".wallet-retry").tap()
            expect(wallet.locator(".wallet-card strong")).to_have_text(f"{amount} OC")
            expect(wallet.locator(".wallet-earn h3")).to_have_text(heading)
            expect(wallet.locator(".wallet-body a, .wallet-body button")).to_have_count(0)
            expect(wallet).not_to_contain_text("$")
            wallet.locator("summary").tap()
            expect(wallet.locator(".wallet-history")).to_contain_text(activity)
            if amount:
                expect(wallet.locator(".wallet-row b")).to_have_text(f"+{amount} OC")
            assert wallet.evaluate("d => d.scrollWidth <= d.clientWidth")
            wallet.locator(".honor-close").tap()
            expect(page.locator(".wallet-open")).to_be_visible()
            assert page.url == url + "/live/my_host"
        a.keyboard.press("Escape")
        for width, height in [(320,568), (390,844), (568,320)]:
            f.set_viewport_size({"width":width, "height":height})
            assert f.locator(".broadcast-sheet[open]").evaluate("d => d.scrollWidth <= d.clientWidth")
            assert f.locator(".live-free-gift:visible").evaluate_all("""els => els.every(el => {
              const r = el.getBoundingClientRect();
              return r.height >= 44 && r.width >= 44 && r.left >= 0 && r.right <= innerWidth;
            })""")
        f.set_viewport_size({"width":390, "height":844})
        f.locator('.live-free-gift[data-kind="comet"]').tap()
        expect(f.locator(".free-submit")).to_be_in_viewport()
        assert not posts, posts
        f.locator(".free-submit").tap()
        expect(f.locator(".broadcast-sheet[open]")).to_have_count(0)
        for page, name, motion in ((f, "Ви", True), (h, "Тарас", True), (a, "Тарас", False)):
            for _ in range(80):
                if page.evaluate("window.roomEffects.length"):
                    break
                page.wait_for_timeout(100)
            assert page.evaluate("window.roomEffects.length") == 1
            data = page.evaluate("window.roomEffects[0]")
            assert name in data["text"] and ("Comet" if page is a else "Комета") in data["text"], data
            assert (data["animation"] != "none") == motion
        for page in (h, f, a):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        f.wait_for_timeout(900)
        for page in (h, f, a):
            assert page.evaluate("window.roomEffects.length") == 1
        assert len(posts) == 1 and posts[0].endswith("/gifts"), posts
        # Actual local MP4 with AAC audio, never use a paid or public gift.
        # Each phone-shaped context receives and decodes the same private film.
        with tempfile.TemporaryDirectory() as films:
            clip = Path(films) / "orysa-firebird-v2.mp4"
            subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",
                "color=c=purple:s=160x160:r=24:d=8","-f","lavfi","-i",
                "sine=frequency=440:duration=8","-c:v","libx264","-pix_fmt","yuv420p",
                "-c:a","aac","-shortest","-movflags","+faststart",str(clip)],check=True)
            with patch.dict(os.environ,{"ORYSA_PRIVATE_GIFTS":films,"ORYSA_GIFT_WEBM":"0"}):
                h.set_viewport_size({"width":430,"height":932})
                for phone in (h,f):
                    expect(phone.locator(".live-applause-pill")).to_have_count(0,timeout=10000)
                    sound=phone.locator(".honor-sound")
                    expect(sound).to_have_attribute("aria-pressed","true")
                    sound.tap()
                    expect(sound).to_have_attribute("aria-pressed","false")
                    sound.tap()
                    expect(sound).to_have_attribute("aria-pressed","true")
                f.locator(".broadcast-gift").tap()
                expect(f.locator('.live-free-gift[data-kind="firebird"]')).to_be_visible(timeout=12000)
                f.locator('.live-free-gift[data-kind="firebird"]').tap()
                f.locator(".free-submit").tap()
                for phone in (h,f):
                    video=phone.locator(".firebird-film")
                    expect(video).to_have_count(1,timeout=10000)
                    phone.wait_for_function("""() => {const v=document.querySelector('.firebird-film');
                      return v && !v.muted && !v.paused && v.webkitAudioDecodedByteCount>0;}""",timeout=10000)
                print("Two mobile viewports decoded the gift's AAC audio",flush=True)
        host.post_json("/live/stop")
        f.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(f.locator(".live-free-gift")).to_have_count(0)
        expect(f.locator(".live-free-gifts, main .card.empty")).to_contain_text("ефір", ignore_case=True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        db = folder + "/test.db"
        server = social_app.make_server("127.0.0.1", 0, db)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, db)
        finally:
            server.shutdown()
            server.server_close()
