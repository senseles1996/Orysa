"""Run from the repo root with python e2e/living_words.py after decoding assets."""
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
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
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
    page.locator(".chat-more").first.tap()
    page.locator(".moments-settings summary").tap()
    choices = page.locator(".moments-settings label select")
    choices.nth(2).select_option("bunny")
    choices.nth(3).select_option("owl")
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
    assert b.post_json("/messages/lilia_demo", {"body":"Гол!"})[0] == 201
    duo = page.locator(".moment-word[data-duet=pass]")
    expect(duo).to_have_count(2, timeout=15000)
    expect(duo.last).to_have_attribute("data-animal","owl")
    page.wait_for_function("""() => document.querySelector('.moment-word .lw-token')
        ?.getAnimations().some(a=>a.id==='lw-flight')""")
    for i in range(3):
        duo.nth(i%2).tap()
    expect(page.locator(".moment-word .lw-comet")).to_have_count(24)
    page.reload()
    expect(page.locator(".moment-word")).to_have_count(0)
    editor.fill("Сумую, обіймаю")
    send.tap()
    expect(page.locator(".moment-word [data-duet=comfort]")).to_have_count(2)
    page.emulate_media(reduced_motion="reduce")
    expect(page.locator(".moment-word")).to_have_count(0)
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
