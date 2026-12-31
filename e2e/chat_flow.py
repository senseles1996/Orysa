"""Exercise chat with two temporary accounts, a real server and Chromium."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def register(port, username):
    user = Client(port)
    status, _, _ = user.request("POST", "/register", data={
        "username": username, "display_name": username, "password": "temporary123",
        "date_of_birth": "1990-01-01", "rules_accepted": "1"})
    assert status == 303
    return user


def test_chat(port):
    base = f"http://127.0.0.1:{port}"
    a = register(port, "lilia_demo")
    b = register(port, "maks_demo")
    for i in range(24):
        assert b.post_json("/messages/lilia_demo", {"body": f"Кадр {i+1}"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"), args=["--disable-webgl",
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = browser.new_page(viewport={"width": 390, "height": 780}, locale="uk-UA",
                                has_touch=True, reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(15000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        path = base + "/messages/maks_demo"
        page.set_viewport_size({"width":320, "height":640})
        page.goto(base + "/messages")
        expect(page.locator(".screen-head .chat-icon")).to_have_attribute("href", "/calls")
        star = page.locator('a[href="/messages/maks_demo"] + .inbox-star')
        star.click()
        expect(star).to_have_attribute("aria-pressed", "true")
        page.reload()
        page.locator('.inbox-filters [data-filter="favorites"]').click()
        expect(page.locator('a.dialog:visible')).to_have_count(1)
        expect(page.locator('a.dialog:visible')).to_have_attribute("href", "/messages/maks_demo")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        star.click()
        expect(page.locator('.inbox-filters [data-filter="favorites"]')).to_have_count(0)
        expect(star).to_have_attribute("aria-pressed", "false")
        page.locator('.inbox-filters [data-filter="unread"]').click()
        page.locator('a.dialog[href="/messages/maks_demo"]').click()
        page.locator(".chat-back").click()
        page.wait_for_url(base + "/messages")
        expect(page.locator('.inbox-filters [data-filter="unread"]')).to_have_attribute("aria-pressed","true")
        page.locator('.inbox-filters [data-filter="all"]').click()
        page.locator(".chat-start").click()
        page.locator(".chat-picker .chat-modes button").last.click()
        group = page.locator(".new-chat-form")
        expect(group).to_be_visible()
        group.locator("input[name=title]").click()
        assert group.evaluate("el => el.getBoundingClientRect().left >= 0 && el.getBoundingClientRect().right <= innerWidth")
        page.locator(".chat-picker .broadcast-icon").click()
        expect(page.locator('a.dialog[href="/messages/orysa_assistant"]')).to_have_count(0)
        page.goto(base + "/messages/orysa_assistant")
        expect(page.locator(".chat-call")).to_have_count(0)
        page.goto(base + "/profile/maks_demo")
        expect(page.locator('.profile-actions a[href^="/calls/"]')).to_have_count(0)
        page.locator('.profile-actions a[href="/messages/maks_demo"]').click()
        phone = page.locator(".chat-call")
        expect(phone).to_have_attribute("href", "/calls/maks_demo")
        phone.click()
        page.wait_for_url(base + "/calls/maks_demo")
        expect(page.locator(".call-card")).to_have_count(0)
        for client, name in [(a,"maks_demo"), (b,"lilia_demo")]:
            assert client.post_json(f"/users/{name}/follow", {})[0] == 200
        page.goto(path)
        phone.click()
        expect(page.locator(".call-card")).to_have_attribute("data-call-target", "maks_demo")
        page.set_viewport_size({"width":390, "height":780})
        page.goto(path)
        text = page.locator("#reply-box")
        send = page.locator(".message-form button[type=submit]")
        jump = page.locator(".chat-jump")
        expect(page.locator(".bottom-nav")).to_be_hidden()
        expect(page.locator(".quick-lines")).to_have_count(0)
        radio = page.locator(".conversation-head .chat-radio")
        expect(radio).to_be_visible()
        assert radio.evaluate("""el => {
            const r = el.getBoundingClientRect(), icon = el.querySelector('svg').getBoundingClientRect();
            return getComputedStyle(el,'::before').content === 'none' &&
                Math.abs(icon.y+icon.height/2-r.y-r.height/2)<1 &&
                Math.abs(icon.x+icon.width/2-r.x-r.width/2)<1;
        }""")
        radio.tap()
        expect(page.locator("dialog.radio-sheet")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("dialog.radio-sheet")).to_be_hidden()
        expect(page.locator(".chat-back")).to_be_visible()
        expect(page.locator(".chat-call")).to_be_visible()
        assert page.locator(".bubble").first.bounding_box()["height"] <= 56
        assert page.evaluate("""() => {
          const form = document.querySelector('.message-form').getBoundingClientRect();
          return innerHeight >= form.bottom && innerHeight - form.bottom <= 16;
        }""")
        # Simulate a keyboard overlay without resizing the layout viewport.
        text.focus()
        page.evaluate("""() => {
          Object.defineProperty(visualViewport, 'height', {value:480, configurable:true});
          visualViewport.dispatchEvent(new Event('resize'));
        }""")
        page.wait_for_function("document.querySelector('.message-form').getBoundingClientRect().bottom <= 480", timeout=1500)
        send.focus()
        assert page.evaluate("document.querySelector('.message-form').getBoundingClientRect().bottom <= 480")
        page.evaluate("""() => {
          delete visualViewport.height;
          visualViewport.dispatchEvent(new Event('resize'));
          document.activeElement.blur();
          window.scrollTo(0,0);
        }""")
        expect(jump).to_contain_text("До останніх")
        assert b.post_json("/messages/lilia_demo", {"body": "Сукня чи худі?"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(jump).to_contain_text("· 1")
        assert page.evaluate("scrollY") < 5
        jump.click()
        expect(jump).to_be_hidden()
        expect(page.get_by_text("Сукня чи худі?", exact=True)).to_be_in_viewport()
        text.fill("Моя чернетка")
        assert page.evaluate("Object.values(sessionStorage).includes('Моя чернетка')")
        posts = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url == path else None)
        # A successful connectivity probe should bypass a long retry delay once.
        # Hold back automatic reachability events until the new message exists.
        page.route(base + "/api/poll", lambda r: r.fulfill(status=503, json={}), times=1)
        page.route(path + "/poll?*", lambda r: r.fulfill(status=503, json={}), times=1)
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(page.locator(".chat-status")).to_contain_text("Відновлюємо")
        assert b.post_json("/messages/lilia_demo", {"body": "Знову на зв’язку"})[0] == 201
        page.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        expect(page.get_by_text("Знову на зв’язку", exact=True)).to_be_visible(timeout=3000)
        expect(text).to_have_value("Моя чернетка")
        assert not posts
        page.reload()
        expect(text).to_have_value("Моя чернетка")
        page.route(path, lambda r: r.fulfill(status=503, json={"ok": False}), times=1)
        send.click()
        expect(page.locator(".chat-status")).not_to_be_empty()
        expect(text).to_have_value("Моя чернетка")
        # An unknown outcome survives reload. Cancelling or hitting Enter
        # again on the focused Cancel action cannot replay the POST.
        page.set_viewport_size({"width":320, "height":568})
        page.reload()
        expect(page.locator(".chat-status")).to_contain_text("не підтверджено")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(send).to_be_in_viewport(ratio=.99)
        page.wait_for_function("""() => Array.from(document.querySelectorAll('.bubble-row')).at(-1)
          .getBoundingClientRect().bottom <= document.querySelector('.message-form').getBoundingClientRect().top""",
          timeout=4000)
        text.press("Enter")
        confirm = page.locator(".confirm-sheet[open]")
        expect(confirm).to_be_visible()
        expect(confirm.locator(".btn-secondary")).to_be_focused()
        expect(confirm.locator(".btn-primary")).to_be_in_viewport(ratio=.99)
        assert confirm.evaluate("el => el.scrollWidth <= el.clientWidth")
        page.keyboard.press("Enter")
        expect(confirm).to_have_count(0)
        expect(text).to_have_value("Моя чернетка")
        assert len(posts) == 1
        text.press("Enter")
        confirm.locator(".btn-primary").click()
        expect(text).to_have_value("")
        expect(page.locator(".mine p", has_text="Моя чернетка")).to_have_count(1)
        page.reload()
        expect(page.locator(".chat-status")).to_be_empty()
        expect(text).to_have_value("")
        # A new message must never inherit the previous retry prompt.
        page.route(path, lambda r: r.fulfill(status=503, json={"ok": False}), times=1)
        text.fill("Інший текст")
        send.click()
        expect(page.locator(".chat-status")).not_to_be_empty()
        page.evaluate("window.originalDocument = true")
        text.fill("Приміряймо худі ✨")
        send.click()
        expect(text).to_have_value("")
        expect(page.locator(".mine p", has_text="Приміряймо худі")).to_have_count(1)
        assert page.evaluate("window.originalDocument")
        assert len(posts) == 4, posts
        page.reload()
        expect(text).to_have_value("")
        expect(page.locator(".mine p", has_text="Приміряймо худі")).to_have_count(1)
        for width in (320, 390):
            page.set_viewport_size({"width": width, "height": 780})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        original = page.locator(".bubble > p", has_text="Сукня чи худі?")
        original.scroll_into_view_if_needed()
        text.fill("Обираю худі")
        preview = page.locator(".chat-reply")
        touch = page.context.new_cdp_session(page)
        for distance in (30, 96):
            rect = original.bounding_box()
            for kind, dx in (("touchStart", 0), ("touchMove", distance), ("touchEnd", None)):
                points = [] if dx is None else [{"x":rect["x"]+25+dx, "y":rect["y"]+8}]
                touch.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":points})
            if distance == 30:
                expect(preview).to_be_hidden()
        for width in (320, 390):
            page.set_viewport_size({"width":width, "height":780})
            expect(preview).to_contain_text("Сукня чи худі?")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        preview.get_by_role("link").click()
        expect(original.locator("xpath=../..")).to_be_focused()
        expect(text).to_have_value("Обираю худі")
        preview.locator("button").click()
        expect(preview).to_be_hidden()
        expect(text).to_have_value("Обираю худі")
        row = original.locator("xpath=../..")
        row.locator("summary").click()
        row.locator("a[href^='?reply=']").click()
        page.reload()
        expect(preview).to_contain_text("Сукня чи худі?")
        expect(text).to_have_value("Обираю худі")
        page.evaluate("window.originalDocument = true")
        send.click()
        expect(preview).to_be_hidden()
        expect(page.locator(".mine .bubble-quote")).to_have_text("Сукня чи худі?")
        assert page.evaluate("window.originalDocument")
        page.locator(".mine .bubble-quote a").press("Enter")
        expect(row).to_be_focused()
        expect(original).to_be_in_viewport()
        expect(page.locator(".quote-return")).to_be_visible()
        page.locator(".quote-return").click()
        expect(page.locator(".bubble-row.mine").filter(has=page.locator(".bubble-quote"))).to_be_focused()
        expect(page.locator(".quote-return")).to_be_hidden()
        assert "reply=" not in page.url
        page.reload()
        expect(page.locator(".mine .bubble-quote")).to_have_text("Сукня чи худі?")
        original_id = row.get_attribute("id").split("-")[1]
        expect(page.locator(".mine .bubble-quote")).to_have_attribute("data-reply-to", original_id)
        page.locator(".mine .bubble-quote a").click()
        expect(row).to_be_focused()
        # A reply from the other participant should resolve via the real poll.
        assert b.post_json("/messages/lilia_demo", {
            "body": "Бачу відповідь", "reply_to": int(original_id)})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        incoming = page.locator(".bubble-row", has_text="Бачу відповідь")
        incoming.locator(".bubble-quote a").click(timeout=12000)
        expect(row).to_be_focused()
        # Also exercise invalid and repeated IDs from a simulated batch.
        last = int(page.locator(".conversation").get_attribute("data-last-id"))
        batch = [
            {"id": last+1, "body": "Повтор"},
            {"id": last+2, "body": "Повтор"},
            {"id": last+3, "body": "Другий", "reply_to_id": last+2},
            {"id": last+4, "body": "Відсутній", "reply_to_id": 0},
            {"id": last+5, "body": "Попередній", "reply_to_id": last},
            {"id": last+6, "body": "Некоректний", "reply_to_id": "1"},
        ]
        page.route(path + "/poll?*", lambda r: r.fulfill(json={"messages": batch}), times=1)
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.locator(f"#msg-{last+3} .bubble-quote a").click()
        expect(page.locator(f"#msg-{last+2}")).to_be_focused()
        expect(page.locator(f"#msg-{last+5} .bubble-quote")).to_have_text("Бачу відповідь")
        for offset in (4, 6):
            expect(page.locator(f"#msg-{last+offset} .bubble-quote")).to_have_count(0)
        page.goto(path + "?q=худі")
        count = page.locator(".bubble-row").count()
        assert b.post_json("/messages/lilia_demo", {"body": "Інша тема"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_timeout(300)
        expect(page.locator(".bubble-row")).to_have_count(count)
        assert b.post_json("/messages/lilia_demo", {"body": "Л" * 600})[0] == 201
        page.goto(path)
        for width in (320, 390, 768):
            page.set_viewport_size({"width":width, "height":760})
            assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
                [...document.querySelectorAll('.chat-call,.conversation-head,.message-form,.bubble,.bubble p,.voice-form button')]
                    .every(el => {
                      const r = el.getBoundingClientRect();
                      return r.left >= 0 && r.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1;
                    })"""), width
            expect(phone).to_be_in_viewport(ratio=.99)
        page.locator(".chat-more").click()
        expect(page.locator(".chat-search")).to_be_visible()
        expect(page.locator('.chat-sheet a[href$="#block"]')).to_be_visible()
        page.keyboard.press("Escape")
        page.set_viewport_size({"width":320, "height":640})
        page.evaluate("""() => {
            const d = navigator.mediaDevices, get = d.getUserMedia.bind(d);
            window.captures = [];
            d.getUserMedia = async opts => {
                const stream = await get(opts);
                captures.push(stream);
                return stream;
            };
        }""")
        audio = page.locator(".chat-audio")
        sheet = page.locator(".chat-sheet:has(.voice-form)")
        record = sheet.locator("#voice-record")
        submit = sheet.locator('[type="submit"]')
        audio.click()
        expect(submit).to_be_hidden()
        record.click()
        expect(record).to_contain_text("Зупинити")
        sheet.locator(".sheet-head button").click()
        page.wait_for_function("captures[0].getTracks().every(t => t.readyState === 'ended')")
        audio.click()
        expect(submit).to_be_hidden()
        record.click()
        expect(record).to_contain_text("Зупинити")
        page.wait_for_timeout(1300)
        record.click()
        expect(sheet.locator("audio")).to_be_visible()
        expect(submit).to_be_visible()
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/voice"), timeout=6000) as sent:
            submit.click()
        assert sent.value.status == 201, sent.value.status
        # The custom player owns the controls, with a real lazy audio element.
        media = page.locator(".mine audio")
        expect(media).to_have_attribute("preload", "none")
        play = page.locator(".mine .note-play")
        expect(play).to_have_accessible_name("Відтворити голосове")
        assert media.evaluate("a => a.readyState === 0")
        page.locator(".mine .voice-speed").click()
        assert media.evaluate("a => a.playbackRate === 1.25")
        play.click()
        assert media.evaluate("""a => a.currentTime > 0 || new Promise(resolve => {
            const timer = setTimeout(() => resolve(false), 4000);
            a.addEventListener("timeupdate", () => {
              if (a.currentTime > 0) { clearTimeout(timer); resolve(true); }
            });
        })""")
        expect(play).to_have_accessible_name("Призупинити")
        play.click()
        assert media.evaluate("a => a.paused")
        expect(page.locator(".mine .note-track input")).to_be_enabled()
        # With more than a screen of new messages, never skip the start of the batch.
        page.evaluate("window.scrollTo(0, 0)")
        expect(jump).to_contain_text("До останніх")
        for i in range(18):
            assert b.post_json("/messages/lilia_demo", {"body": f"Серія {i + 1}"})[0] == 201
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(jump).to_contain_text("· 18", timeout=8000)
        jump.click()
        first = page.get_by_text("Серія 1", exact=True)
        expect(first).to_be_in_viewport()
        assert first.bounding_box()["y"] > page.locator(".conversation-head").bounding_box()["height"]
        expect(jump).to_contain_text("До останніх")
        jump.click()
        expect(page.get_by_text("Серія 18", exact=True)).to_be_in_viewport()
        expect(jump).to_be_hidden()
        assert not errors, errors
        page.emulate_media(reduced_motion="no-preference")
        page.goto(path)
        peek = page.locator(".moment-peek")
        expect(peek).to_be_in_viewport(timeout=12000)
        assert peek.evaluate("""n => getComputedStyle(n).pointerEvents==='none' &&
            getComputedStyle(n,'::before').backgroundImage.includes('miso.webp')""")
        page.emulate_media(reduced_motion="reduce")
        expect(peek).to_have_count(0)
        for path in ("/watch", "/", "/?feed=foryou", "/search", "/messages", "/profile/lilia_demo"):
            print("Checking mobile navigation", path, flush=True)
            page.goto(base + path)
            expect(page.locator(".bottom-nav .fluid-plus")).to_be_visible()
            for width in (320, 390, 430):
                page.set_viewport_size({"width": width, "height": 844})
                if path.startswith("/?feed="):
                    assert page.evaluate("""() => {
                        const row = document.querySelector('.home-filters');
                        const chip = row.querySelector('[aria-current]');
                        const hint = document.querySelector('.tab-meaning');
                        return (!hint || hint.offsetHeight <= 1) && parseFloat(getComputedStyle(chip).borderRadius) >= 18 &&
                            row.scrollWidth <= row.clientWidth + 1;
                    }"""), (width, page.evaluate("""() => {
                      const row = document.querySelector('.home-filters');
                      return [row.scrollWidth, row.clientWidth, document.querySelector('.tab-meaning')?.offsetHeight,
                        ...Array.from(row.children, el=>[el.className,el.clientWidth,el.scrollWidth,getComputedStyle(el).borderRadius])];
                    }"""))
                page.wait_for_function("""() => {
                  const bar = document.querySelector("nav.bottom-nav");
                  const b = bar.getBoundingClientRect();
                  return Math.abs(b.bottom - innerHeight) < 1 && b.left === 0 &&
                    b.width === innerWidth && b.height === 58 &&
                    [...bar.querySelectorAll(":scope > a")].every(a => {
                      const r = a.getBoundingClientRect();
                      const label = a.lastElementChild.getBoundingClientRect();
                      return r.height >= 44 && r.width >= 44 && label.height > 0 &&
                        label.bottom <= b.bottom && label.top >= b.top &&
                        a.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                    });
                }""", timeout=3500)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            test_chat(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
