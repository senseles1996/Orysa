"""Run from the repo root with python e2e/living_words.py after decoding assets."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, pw):
    base = f"http://127.0.0.1:{port}"
    a = register(port, "lilia_demo")
    b = register(port, "maks_demo")
    assert b.post_json("/messages/lilia_demo", {"body": "До зустрічі"})[0] == 201
    path = "/messages/maks_demo/living-cast"
    assert a.post_json(path, {"hero":"panda"},csrf=False)[0] == 403
    assert a.post_json(path, {"hero":"panda","peer_id":7})[0] == 400
    assert a.post_json(path, {"hero":"untrusted"})[0] == 400
    assert a.post_json(path, {"tap":False})[0] == 400
    assert a.post_json(path, {"tap":9999999})[0] == 404
    assert a.post_json("/messages/lilia_demo/living-cast", {"hero":"fox"})[0] == 403
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or which("chromium") or which("google-chrome"))
    page = browser.new_page(viewport={"width": 390, "height": 832}, is_mobile=True,
                            has_touch=True, locale="uk-UA", service_workers="block")
    page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(6000)

    # Expose private helpers in this disposable browser only.
    def instrument(route):
        response = route.fetch()
        script = response.text().replace("  let latest = Number(box.dataset.lastId)",
            "  window.auditWords = {match,catalog,index,combined,duets}; let latest = Number(box.dataset.lastId)")
        route.fulfill(response=response, body=script)

    page.route("**/chat-moments.js*", instrument)
    page.goto(base + "/messages/maks_demo")
    page.wait_for_function("!!window.auditWords")
    assert page.evaluate("""() => {
      const {match,catalog,index} = window.auditWords;
      return index.size === 512 && catalog.length === 32 &&
        catalog.every(s => s.words.every(w => match(w.toUpperCase()+'!') === s)) &&
        !match('кітель') && match('М’яч').id === 'ball' &&
        match('Вітаю з днем народження!').id === 'cake';
    }""")
    editor = page.locator("#reply-box")
    send = page.locator(".message-form button[type=submit]")
    editor.fill("Футбол!")
    send.tap()
    actor = page.locator(".moment-word[data-scene=ball]")
    expect(actor).to_be_visible()
    bubble = page.locator(".bubble").last
    rect = bubble.bounding_box()
    page.wait_for_timeout(700)  # measure after the entrance overshoot
    bounds = actor.bounding_box()
    assert bounds["x"] + bounds["width"] <= rect["x"], (bounds, rect)
    actor.tap()
    assert actor.locator("svg").evaluate("el=>el.getAnimations().some(a=>a.id==='encore')")
    expect(page.locator(".moment-word")).to_have_count(0)
    assert rect == bubble.bounding_box()
    page.locator(".chat-more").first.tap()
    page.locator(".moments-settings summary").tap()
    select = page.locator(".lw-studio select")
    expect(select.locator("option")).to_have_count(32)
    preview = page.locator(".lw-preview")
    for value in select.locator("option").evaluate_all("opts=>opts.map(o=>o.value)"):
        select.select_option(value)
        expect(preview).to_have_attribute("data-scene", value)
        assert preview.locator(".lw-head").count()
    for width in [320, 390, 430]:
        page.set_viewport_size({"width": width, "height": 750})
        assert page.locator(".lw-studio").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    search = page.locator(".lw-studio input")
    search.fill("обіймаю")
    preview.tap()
    expect(preview.locator(".lw-head")).to_have_count(2)
    search.fill("xyz987")
    expect(preview).to_be_hidden()
    search.fill("love")
    expect(preview).to_be_visible()
    show = page.locator(".moments-settings label select").first
    show.select_option("cats")
    assert page.evaluate("!!auditWords.match('cat') && !auditWords.match('football')")
    show.select_option("off")
    page.keyboard.press("Escape")
    page.reload()
    expect(show).to_have_value("off")
    page.evaluate("document.querySelector('dialog.chat-tools').showModal()")
    page.locator(".moments-settings summary").tap()
    show.select_option("all")
    page.keyboard.press("Escape")
    page.emulate_media(reduced_motion="reduce")
    editor.fill("Кіт")
    send.tap()
    expect(page.locator(".bubble").last).to_contain_text("Кіт")
    page.wait_for_timeout(800)
    expect(page.locator(".moment-word")).to_have_count(0)
    assert page.evaluate("""() => {
      const {duets,combined} = auditWords;
      return duets.length===16 && duets.every(d=>[d.uaCue,d.enCue].every(phrase=>
        combined(phrase)?.scene === d && combined(phrase.split(" + ").reverse().join(" "))?.scene === d))
        && !combined("love") && combined("Мессі та Роналду").scene.id==="pass";
    }""")
    page.emulate_media(reduced_motion="no-preference")
    page.reload()
    choices = page.locator(".moments-settings label select")
    peer = browser.new_page(viewport={"width": 430, "height": 900}, is_mobile=True,
                            has_touch=True, locale="uk-UA", service_workers="block")
    peer.context.add_cookies([{"name": k, "value": v, "url": base} for k,v in b.cookies.items()])
    peer.on("pageerror", lambda e: errors.append(str(e)))
    peer.goto(base + "/messages/lilia_demo")
    # First encounter. A conversation creates both characters with zero setup,
    # including several linked replies inside the regular single-word cooldown.
    writes=[]
    def check_writes(request):
        if request.method=="POST" and '/living-cast' in request.url:
            writes.append(request.url)
    for view in (page,peer):
        view.on("request",check_writes)
    for client,line,scene in [
        (page,"Після роботи може сходимо в кіно?",None),
        (peer,"О котрій тобі зручно?","life-time"),
        (page,"О 19:30","life-clock"),
        (peer,"Домовились","life-agree")
    ]:
        client.locator("#reply-box").fill(line)
        client.locator(".message-form button[type=submit]").tap()
        pairs=[]
        for view in (page,peer):
            expect(view.locator(".bubble").last).to_contain_text(line,timeout=15000)
            if scene:
                heroes=view.locator(f'[data-duet="{scene}"]')
                expect(heroes).to_have_count(2,timeout=10000)
                pairs.append(heroes.evaluate_all("ns=>ns.map(n=>n.dataset.animal)"))
        if scene:
            assert pairs[0]==pairs[1] and set(pairs[0])=={"cat","fox"},pairs
    for view in (page,peer):
        expect(view.locator('[data-acting="promise"]')).to_have_count(2,timeout=5000)
        assert view.locator('[data-acting="promise"]').evaluate_all("""ns=>ns.every(n=>
          n.getAnimations({subtree:true}).filter(a=>a.id==="lw-together").length>=4)""")
        expect(view.locator('.moment-word .lw-token')).to_have_count(0)
        expect(view.locator('#reply-box')).to_have_value('')
    assert not writes,writes
    page.reload()
    peer.reload()
    page.locator(".chat-more").first.tap()
    page.locator(".moments-settings summary").tap()
    peer.locator(".chat-more").first.tap()
    peer.locator(".moments-settings summary").tap()
    other = peer.locator(".moments-settings label select")
    expect(choices.nth(3)).to_be_disabled()
    expect(other.nth(3)).to_be_disabled()
    memory = page.locator(".lw-memory button")
    expect(memory).to_have_attribute("aria-pressed","false")
    memory.tap()
    expect(memory).to_have_attribute("aria-pressed","true")
    expect(peer.locator(".lw-memory button")).to_have_attribute("aria-pressed","false")
    page.locator(".lw8-tabs button").first.tap()
    page.locator(".lw8-gallery button[title]").first.tap()
    expect(other.nth(3)).to_have_value("cat",timeout=15000)
    page.locator(".lw8-shelf select").select_option("9")
    page.locator(".lw8-gallery button").nth(1).tap()
    expect(other.nth(3)).to_have_value("unicorn",timeout=15000)
    page.locator(".lw8-tabs button").first.tap()
    choices.nth(2).select_option("bunny")
    other.nth(2).select_option("owl")
    expect(choices.nth(3)).to_have_value("owl", timeout=15000)
    expect(other.nth(3)).to_have_value("bunny", timeout=15000)
    peer.keyboard.press("Escape")
    stage = page.locator(".lw-stage")
    expect(stage.locator("[data-animal=bunny]")).to_have_count(1)
    expect(stage.locator("[data-animal=owl]")).to_have_count(1)
    for width in [320,390,430]:
        page.set_viewport_size({"width":width,"height":800})
        assert page.locator(".lw-deck").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
    page.keyboard.press("Escape")
    page.reload()
    expect(choices.nth(2)).to_have_value("bunny")
    expect(choices.nth(3)).to_have_value("owl")
    editor.fill("Футбол")
    send.tap()
    expect(page.locator(".moment-word[data-animal=bunny]")).to_be_visible()
    expect(peer.locator(".bubble").last).to_contain_text("Футбол",timeout=15000)
    peer.locator("#reply-box").fill("Гол!")
    peer.locator(".message-form button[type=submit]").tap()
    duo = page.locator(".moment-word[data-duet=pass]")
    expect(duo).to_have_count(2, timeout=15000)
    expect(duo.last).to_have_attribute("data-animal","owl")
    opposite = peer.locator(".moment-word[data-duet=pass]")
    expect(opposite).to_have_count(2,timeout=10000)
    expect(opposite.first).to_have_attribute("data-animal","bunny")
    expect(opposite.last).to_have_attribute("data-animal","owl")
    page.wait_for_function("""() => document.querySelector('.moment-word .lw-token')
        ?.getAnimations().some(a=>a.id==='lw-flight')""")
    for i in range(3):
        duo.nth(i%2).tap()
    expect(page.locator(".moment-word .lw-comet")).to_have_count(24)
    expect(peer.locator(".moment-word .lw-token")).to_have_attribute("data-passes","3",timeout=6500)
    page.reload()
    peer.reload()
    expect(page.locator(".moment-word")).to_have_count(0)
    expect(other.nth(2)).to_have_value("owl")
    expect(other.nth(3)).to_have_value("bunny")
    expect(memory).to_have_attribute("aria-pressed","true")
    assert page.evaluate("""() => {
        const k=Object.keys(localStorage).find(k=>k.endsWith(':gestures:1'));
        const state=JSON.parse(localStorage[k]);
        return Object.keys(state).sort().join() === 'traits,until' && state.traits.reduce((a,b)=>a+b,0)===1;
    }""")
    # A delayed initial poll must not erase either choice.
    page.evaluate("""() => document.querySelector('.conversation').dispatchEvent(
        new CustomEvent('chatupdate',{detail:{living_cast:[['auto',0],['auto',0]],messages:[]}}))""")
    expect(choices.nth(2)).to_have_value("bunny")
    expect(choices.nth(3)).to_have_value("owl")
    editor.fill("Хочеш кави?")
    send.tap()
    expect(peer.locator(".bubble").last).to_contain_text("Хочеш кави?",timeout=15000)
    peer.locator("#reply-box").fill("Так!")
    peer.locator(".message-form button[type=submit]").tap()
    for client in (page, peer):
        expect(client.locator(".moment-word[data-duet=acceptCoffee]")).to_have_count(2,timeout=15000)
    editor.fill("Тримай")
    send.tap()
    for client in (page, peer):
        expect(client.locator(".moment-word[data-duet=serve]")).to_have_count(2,timeout=15000)
    for client, line, scene, feeling in [
        (page,"Я хвилююся",None,None),
        (page,"Завтра іспит",None,None),
        (peer,"Я поруч","listen","attentive"),
        (page,"Мені вже краще","ease","relieved"),
    ]:
        client.locator("#reply-box").fill(line)
        client.locator(".message-form button[type=submit]").tap()
        for view in (page,peer):
            expect(view.locator(".bubble").last).to_contain_text(line,timeout=15000)
            if scene:
                expect(view.locator(f'[data-duet="{scene}"][data-feeling="{feeling}"]')).to_have_count(1,timeout=15000)
    for client in (page,peer):
        expect(client.locator('[data-duet=ease][data-animal=owl][data-habit=tilt]')).to_have_count(1,timeout=6500)
        expect(client.locator('[data-duet=ease][data-animal=bunny][data-habit=paw-wave]')).to_have_count(1,timeout=6500)
    for client,line,scene in [(page,"Catch me",None),(peer,"Біжу","chase"),
                              (page,"I'm hiding","hideout"),(peer,"Знайшла","found")]:
        client.locator("#reply-box").fill(line)
        client.locator(".message-form button[type=submit]").tap()
        for view in (page,peer):
            expect(view.locator(".bubble").last).to_contain_text(line,timeout=15000)
            if scene:
                expect(view.locator(f'[data-duet="{scene}"]')).to_have_count(2,timeout=15000)
        if scene=="chase":
            for view in (page,peer):
                expect(view.locator('[data-travel="chase"]')).to_have_count(2,timeout=6500)
    # The same item and story branch must land on both phones, even across languages.
    for client,line,scene in [
        (page,"Para ti 🍉",None),(peer,"Дякую","gift-2-1-0"),
        (page,"Coffee in bed?",None),(peer,"Вгадай яку","tale-0-0-1"),
        (page,"Triple shot","tale-0-1-2"),(peer,"Я тепер ракета","tale-0-1-3")
    ]:
        if scene and scene.startswith("gift-"):
            client.locator(".chat-more").first.tap()
            client.locator(".moments-settings summary").tap()
            client.locator(".lw8-tabs button").nth(2).tap()
            client.locator(".lw8-locale").select_option("uk")
            expect(client.locator('.lw8-icons [aria-pressed="true"]')).to_have_text("🍉")
            client.locator(".lw8-shelf .lw8-draft").last.tap()
            expect(client.locator("#reply-box")).to_have_value(line)
        else:
            client.locator("#reply-box").fill(line)
        client.locator(".message-form button[type=submit]").tap()
        for view in (page,peer):
            expect(view.locator(".bubble").last).to_contain_text(line,timeout=15000)
            if scene:
                expect(view.locator(f'[data-duet="{scene}"]')).to_have_count(2,timeout=15000)
                if scene.startswith("gift-"):
                    expect(view.locator(".moment-word .lw-token text")).to_have_text("🍉")
    page.reload()
    editor.fill("Сумую, обіймаю")
    send.tap()
    expect(page.locator(".moment-word [data-duet=comfort]")).to_have_count(2)
    page.emulate_media(reduced_motion="reduce")
    expect(page.locator(".moment-word")).to_have_count(0)
    page.emulate_media(reduced_motion="no-preference")
    page.locator(".chat-more").first.tap()
    page.locator(".moments-settings summary").tap()
    memory.tap()
    expect(memory).to_have_attribute("aria-pressed","false")
    assert page.evaluate("!Object.keys(localStorage).some(k=>k.endsWith(':gestures:1'))")
    assert not errors, errors
    browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as driver:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, driver)
        finally:
            server.shutdown()
            server.server_close()
