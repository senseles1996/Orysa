"""Living Words 9 — disposable accounts, actual HTTP/DOM, no external messages."""
import json
import os
from pathlib import Path
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from shutil import which

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
import living_minilm


def check(server, driver):
    port = server.server_port
    base = f"http://127.0.0.1:{port}"
    a, b, c = [register(port, n) for n in ("marta_test", "denys_test", "vika_test")]
    # The first chat scrolls past a full screen. The other one stays short.
    history = 18
    for index in range(history):
        assert b.post_json("/messages/marta_test", {"body": f"Повідомлення для прокручування {index}"})[0] == 201
    b.post_json("/messages/marta_test", {"body": "Як ти там після зміни?"})
    c.post_json("/messages/marta_test", {"body": "Гарного вечора!"})
    browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or which("chromium") or which("google-chrome"))
    errors, requests = [], []

    def view(user, peer, width, height):
        page = browser.new_page(viewport={"width": width, "height": height}, locale="uk-UA",
                                has_touch=True, is_mobile=True, service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.post_data_json) if r.url.endswith("/living-intent") else None)
        page.goto(base + "/messages/" + peer)
        page.wait_for_function("!!window.OrysaDialogue9")
        expect(page.locator(".lw9-talk")).to_have_count(0)
        return page

    def send(page, text):
        page.locator("#reply-box").fill(text)
        page.locator(".message-form button[type=submit]").tap()
        expect(page.locator(".bubble").last).to_contain_text(text)

    def stage(page, topic):
        talk = page.locator(".lw9-talk")
        expect(talk).to_have_attribute("data-topic", topic, timeout=12000)
        expect(talk.locator(".lw9-face")).to_have_count(2)
        assert talk.evaluate("""el=>{
            const r=el.getBoundingClientRect(), b=document.querySelector('.message-form').getBoundingClientRect();
            const head=document.querySelector('.conversation-head').getBoundingClientRect();
            const last=[...document.querySelectorAll('.bubble-row')].at(-1).getBoundingClientRect();
            return r.top>=head.bottom && r.left>=0 && r.right<=innerWidth+1 && r.bottom<=b.top+2
              && (r.bottom<=last.top || r.top>=last.bottom) && el.scrollWidth<=el.clientWidth+1
              && !el.closest('.bubble-row,.conversation,.message-form');
        }""")
        return talk

    ab = view(a, "denys_test", 390, 844)
    ba = view(b, "marta_test", 393, 852)
    ac = view(a, "vika_test", 320, 640)
    send(ab, "Я сьогодні так замахався на роботі, ледве доповз додому.")
    talk = stage(ab, "tired")
    assert ab.evaluate("scrollY>0")
    original = ab.locator(".bubble").last.bounding_box()
    first = talk.locator(".lw9-balloon b").inner_text()
    other = stage(ba, "tired")
    assert talk.locator(".lw9-face").evaluate_all("els=>els.map(e=>e.dataset.animal)") == \
        other.locator(".lw9-face").evaluate_all("els=>els.map(e=>e.dataset.animal)")
    expect(ac.locator(".lw9-talk")).to_have_count(0)
    expect(talk).to_have_attribute("data-speaker", "1", timeout=5500)
    assert talk.locator(".lw9-balloon b").inner_text() != first
    assert ab.locator(".bubble").last.bounding_box() == original
    assert ab.locator(".bubble-row").count() == history + 2
    expect(ab.locator("#reply-box")).to_have_value("")
    expect(talk).to_have_count(0, timeout=7500)
    ab.reload()
    ba.reload()
    expect(ab.locator(".lw9-talk")).to_have_count(0)
    with social_app.connect(server.RequestHandlerClass.db_path) as conn:
        assert conn.execute("SELECT count(*) FROM messages").fetchone()[0] == history + 3

    if living_minilm.ready():
        # No exact match in the JS dictionary. MiniLM handles these two chats independently.
        send(ab, "Влаштуємо кіновечір?")
        send(ac, "Я вже приїхав додому")
        for page, topic in ((ab, "movie"), (ac, "home"), (ba, "movie")):
            panel = stage(page, topic)
            expect(panel).to_have_attribute("data-source", "minilm")
        assert len(requests) >= 3 and all(set(data) == {"id"} for data in requests)
        mid = int(ab.locator(".bubble-row").last.get_attribute("id").split("-")[1])
        ab.locator(".conversation").evaluate("""(el,id)=>el.dispatchEvent(
            new CustomEvent("messagechange",{detail:{id,deleted:true}}))""", mid)
        expect(ab.locator(".lw9-talk")).to_have_count(0)
        path = "/messages/denys_test/living-intent"
        assert a.post_json(path, {"id": mid}, csrf=False)[0] == 403
        assert a.post_json(path, {"id": True})[0] == 400
        assert a.post_json(path, {"id": mid, "text": "other"})[0] == 400
        assert c.post_json("/messages/marta_test/living-intent", {"id": mid})[0] == 404
        assert a.post_json("/messages/vika_test/living-intent", {"id": mid})[0] == 404
        def classify(item):
            client, peer = item
            status, _, raw = client.post_json("/messages/"+peer+"/living-intent", {"id": mid})
            assert status == 200 and json.loads(raw) == {"ok": True, "id": mid, "intent": "movie"}
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(classify, [(a, "denys_test"), (b, "marta_test")]))
        with social_app.connect(server.RequestHandlerClass.db_path) as conn:
            conn.execute("UPDATE messages SET edited_at=created_at WHERE id=?", (mid,))
        assert a.post_json(path, {"id": mid})[0] == 404
        # A delayed inference must not bring an old scene back after a stop.
        ab.reload()
        pending = []
        ab.route("**/living-intent", lambda r: pending.append(r))
        send(ab, "Влаштуємо кіновечір?")
        ab.wait_for_timeout(600)
        assert pending
        send(ab, "Стоп")
        pending[0].fulfill(json={"ok": True, "id": pending[0].request.post_data_json["id"], "intent": "movie"})
        ab.wait_for_timeout(500)
        expect(ab.locator(".lw9-talk")).to_have_count(0)
        ab.unroute("**/living-intent")

    # Per-conversation opt-out, independent of the other user's settings.
    ab.reload()
    ab.locator(".chat-more").first.tap()
    ab.locator(".moments-settings summary").tap()
    ab.locator(".lw9-switch input").uncheck()
    ab.keyboard.press("Escape")
    ab.reload()
    ac.reload()
    expect(ab.locator(".lw9-switch input")).not_to_be_checked()
    expect(ac.locator(".lw9-switch input")).to_be_checked()
    send(ab, "Може, сходимо в кіно?")
    ab.wait_for_timeout(800)
    expect(ab.locator(".lw9-talk")).to_have_count(0)
    ac.emulate_media(reduced_motion="reduce")
    send(ac, "Сьогодні я дуже втомилась")
    ac.wait_for_timeout(800)
    expect(ac.locator(".lw9-talk")).to_have_count(0)
    assert not errors, errors
    browser.close()
    print("Living Words 9.0: three accounts, two DMs, automatic turns, opt-out, motion and access checks passed.",
          "MiniLM enabled:", living_minilm.ready())


if __name__ == "__main__":
    if os.getenv("ORYSA_MINILM_DIR"):
        assert living_minilm.preload()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server, pw)
        finally:
            server.shutdown()
            server.server_close()
