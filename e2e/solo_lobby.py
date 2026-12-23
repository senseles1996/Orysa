"""A single new account can play without contacts or a chat."""
from pathlib import Path
import os
from shutil import which
import threading
import tempfile

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    client = register(port, "singleplayer")
    errors = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport=dict(width=320, height=640), has_touch=True, is_mobile=True)
        page.set_default_timeout(7500)
        page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in client.cookies.items()])
        page.on("pageerror", lambda error: errors.append(str(error)))

        def shot(name):
            if os.environ.get("ARENA_SHOTS"):
                page.screenshot(path=str(Path(os.environ["ARENA_SHOTS"])/(name+".png")))

        page.goto(base+"/messages")
        page.wait_for_timeout(380)
        shot("empty")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator(".inbox-play").tap()
        expect(page.locator("[data-practice-hall] .pair-card")).to_have_count(14)
        page.wait_for_timeout(500)
        shot("hall")
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        for game in ("tennis", "hockey", "penalty", "tower", "puzzle", "pool", "four", "duel"):
            page.locator('[data-activity="'+game+'"]').tap()
            if game not in ("duel", "four"):
                expect(page.locator(".ob-start")).to_have_count(0)
                page.locator(".ob-solo").tap()
            expect(page.locator(".arena-room")).to_be_visible()
            if game in ("tennis", "hockey"):
                expect(page.locator(".arena-room")).to_have_attribute("data-connection", "live")
            if game == "tower":
                for turn in range(1, 13):
                    page.locator(".tw-drop").tap()
                    expect(page.locator(".arena-room")).to_have_attribute("data-revision", str(turn))
                expect(page.locator(".arena-again")).to_be_visible()
            page.wait_for_timeout(240)
            shot("hall-"+game)
            assert not errors,errors
            page.locator(".arena-back").tap()
            print("Solo", game, "OK", flush=True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
