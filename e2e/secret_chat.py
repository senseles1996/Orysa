"""Functional, multi-device text round trip using the browser's Web Crypto API."""
import os
from pathlib import Path
from shutil import which
import sqlite3
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, db):
    base = f"http://127.0.0.1:{port}"
    anna, leo = register(port, "anna"), register(port, "leo")
    anna.post_json("/users/leo/follow")
    leo.post_json("/users/anna/follow")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        errors, writes = [], []

        def session(user, width):
            page = browser.new_page(locale="uk-UA", viewport={"width": width, "height": 800},
                                    reduced_motion="reduce", service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k,v in user.cookies.items()])
            page.set_default_timeout(11000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: writes.append(r.post_data or "") if r.method=="POST" else None)
            return page

        def shot(page, name):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if os.getenv("ORYSA_CHAT_SHOTS"):
                page.screenshot(path=Path(os.environ["ORYSA_CHAT_SHOTS"]) / (name+".png"))

        a, b = session(anna, 390), session(leo, 320)
        a.goto(base + "/messages/leo")
        a.locator(".chat-more").click()
        a.locator(".secret-launch").click()
        expect(a.locator(".join")).to_be_visible()
        shot(a, "invite")
        a.locator(".join").click()
        expect(a.locator("#finish")).to_be_visible()
        b.goto(base + "/messages")
        b.locator(".sealed-link").click()
        b.locator(".join").click()
        code = b.locator("code").inner_text()
        expect(a.locator("code")).to_have_text(code,timeout=12000)
        shot(a, "verify")
        for page in [a,b]:
            expect(page.locator("#send")).to_be_hidden()
            page.locator(".verify").click()
            expect(page.locator("textarea")).to_be_visible()
        for sender,receiver,body in [(a,b,"Зустрінемось у кав’ярні біля театру? ☕"),
                                     (b,a,"Так, буду о шостій. Займу столик!")]:
            sender.locator("textarea").fill(body)
            sender.locator("textarea").press("Enter")
            expect(receiver.locator("article").last).to_contain_text(body,timeout=14000)
            assert all(body not in data for data in writes)
            assert body not in anna.request("GET","/messages/leo/secret/state")[2]
        for page in (a, b):
            page.wait_for_function("""async () => {
                const state = await (await fetch(location.pathname + '/state')).json();
                const received = state.messages.filter(m => m.sender_id === state.peer);
                return state.seen === received.at(-1)?.id;
            }""", timeout=12000, polling=300)
        a.reload()
        expect(a.locator("article")).to_have_count(2)
        shot(a, "secret")
        with sqlite3.connect(db) as conn:
            assert conn.execute("SELECT count(*) FROM sealed_packets").fetchone()[0] == 2
            assert not conn.execute("SELECT 1 FROM messages").fetchall()
        third = session(anna,390)
        third.goto(base + "/messages/leo/secret")
        expect(third.locator("h1")).to_contain_text("іншому пристрої")
        expect(third.locator("article")).to_have_count(0)
        expect(third.locator("#send")).to_be_hidden()
        a.goto(base + "/messages")
        b.locator("textarea").fill("Лише для першого пристрою")
        b.locator("textarea").press("Enter")
        expect(a.locator(".sealed-link .badge")).to_have_text("1", timeout=12000)
        third.reload()
        expect(third.locator("h1")).to_contain_text("іншому пристрої")
        with sqlite3.connect(db) as conn:
            last = conn.execute("SELECT max(id) FROM sealed_packets").fetchone()[0]
            assert conn.execute("SELECT max(seen) FROM sealed_reads").fetchone()[0] < last
        a.locator(".sealed-link").click()
        expect(a.locator("article")).to_have_count(3)
        a.on("dialog",lambda d:d.accept())
        a.locator("#finish").click()
        expect(a.locator(".join")).to_be_visible()
        expect(b.locator(".join")).to_be_visible(timeout=11000)
        with sqlite3.connect(db) as conn:
            assert not conn.execute("SELECT 1 FROM sealed_packets").fetchall()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = tmp + "/secret.db"
        server = social_app.make_server("127.0.0.1", 0, path)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, path)
        finally:
            server.shutdown()
            server.server_close()
