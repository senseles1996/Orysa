"""Touch the care tools on an isolated server, including the no-WebGL poster."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def point(element, x=.5, y=.5):
    box = element.bounding_box()
    return box["x"] + box["width"] * x, box["y"] + box["height"] * y


def drag(session, *points, cancel=False):
    for i, (x, y) in enumerate(points):
        session.send("Input.dispatchTouchEvent", {
            "type": "touchMove" if i else "touchStart", "touchPoints": [{"x": x, "y": y}]})
    session.send("Input.dispatchTouchEvent", {"type": "touchCancel" if cancel else "touchEnd", "touchPoints": []})


def check(pw, server, gpu):
    url = f"http://127.0.0.1:{server.server_port}"
    owner = register(server.server_port, "miso_live" if gpu else "miso_fallback")
    flags = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] if gpu else ["--disable-webgl"]
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"), args=flags)
    device = {**pw.devices["Pixel 7" if gpu else "iPhone 13"], "device_scale_factor": 1}
    page = browser.new_page(**device, locale="uk-UA", reduced_motion="reduce" if gpu else "no-preference",
                            service_workers="block")
    page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
    session = page.context.new_cdp_session(page)
    errors, actions = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: actions.append(r.post_data_json["action"])
            if r.url.endswith("/world/daily") and r.method == "POST" else None)
    page.goto(url + "/me?tab=world&pet=miso")
    page.locator("dialog.miso:not([aria-busy=true]) .ch-more").tap()
    pet = page.locator("dialog.miso")
    expect(pet).to_be_visible()
    expect(pet).not_to_have_attribute("aria-busy", "true")
    assert page.url.endswith("#world-room") and "pet=miso" not in page.url
    cat = pet.locator(".miso-cat")
    expect(cat).to_be_enabled(timeout=18000)
    expect(cat.locator("canvas")).to_have_count(1 if gpu else 0)
    field = pet.locator(".miso-field")
    feed = pet.locator(".miso-feed")
    bath = pet.locator(".miso-bath")
    audio = pet.locator(".miso-audio")
    audio.tap()
    expect(audio).to_have_attribute("aria-pressed", "true")
    cat.tap()
    expect(pet.locator(".miso-routine b")).to_contain_text("0/3")
    drag(session, point(feed), point(cat), cancel=True)
    drag(session, point(feed), point(field, .02, .96))
    expect(feed).to_be_enabled()
    assert actions == ["state"], actions
    drag(session, point(feed), point(field, .3, .8), point(cat))
    expect(feed).to_be_disabled()
    expect(pet.locator("header strong")).to_have_text("5 OC")
    assert actions.count("feed") == 1, actions
    spa = pet.locator(".miso-spa")
    # A cancelled gesture or a swipe out and back must not open a care tool.
    x, y = point(bath)
    drag(session, (x, y), cancel=True)
    drag(session, (x, y), (x+48, y), (x, y))
    expect(spa).to_be_hidden()
    bath.tap()
    expect(spa).to_have_attribute("data-step", "soap")
    drag(session, point(spa, .34, .45), point(spa, .61, .5), cancel=True)
    expect(spa.locator("[data-foam]")).to_have_count(0)
    for phase in ("soap", "dry"):
        for y in (.45, .64):
            drag(session, point(spa, .23, y), point(spa, .55, y), point(spa, .77, y))
        if phase == "soap":
            expect(spa).to_have_attribute("data-step", "dry")
    expect(bath).to_contain_text("100%")
    expect(pet.locator(".miso-routine b")).to_contain_text("2/3")
    assert actions == ["state", "feed", "bath"], actions
    pet.locator(".miso-play").tap()
    ball = pet.locator(".miso-ball")
    for i in range(3):
        expect(ball).to_have_attribute("aria-label", f"М’ячик {i+1}/3")
        drag(session, point(ball), point(field, .44, .65), point(field, .5, .73))
    expect(pet.locator(".miso-routine b")).to_have_attribute("data-complete", "true")
    expect(pet.locator("header strong")).to_have_text("10 OC")
    pet.locator(".miso-play").tap()
    for i in range(3):
        expect(ball).to_have_attribute("aria-label", f"М’ячик {i+1}/3")
        ball.tap()
    expect(pet.locator(".miso-msg")).to_contain_text("зловив")
    assert actions == ["state", "feed", "bath", "play", "fetch"], actions
    nap = pet.locator(".miso-nap")
    x, y = point(nap)
    drag(session, (x, y), (x, y+60), (x, y+104))
    expect(nap).to_have_attribute("aria-pressed", "true")
    expect(bath).to_be_disabled()
    x, y = point(nap)
    drag(session, (x, y), (x, y-60), (x, y-104))
    expect(nap).to_have_attribute("aria-pressed", "false")
    assert actions[-2:] == ["sleep", "wake"], actions
    page.set_viewport_size({"width": 740, "height": 360})
    bath.tap()
    expect(spa).to_be_in_viewport()
    # Soap the whole coat with separate taps, even with a short viewport.
    for index in range(6):
        page.touchscreen.tap(*point(spa.locator(".miso-foam").nth(index)))
    expect(spa).to_have_attribute("data-step", "dry")
    pet.locator(".miso-stop").tap()
    expect(spa).to_be_hidden()
    # Both play and fetch cost 5 cleanliness points. Stopping during the
    # soap phase must not grant a second wash. Read the actual server value
    # to also cover a passive half-hour boundary during a slow browser run.
    assert actions.count("bath") == 1
    saved_clean = bath.locator("small").text_content()
    assert saved_clean in ("90%", "89%"), saved_clean
    pet.locator(".miso-x").tap()
    expect(audio).to_have_attribute("aria-pressed", "false")
    page.goto(url + "/me?tab=world&pet=miso")
    page.locator("dialog.miso:not([aria-busy=true]) .ch-more").tap()
    expect(bath).to_contain_text(saved_clean)
    expect(pet.locator(".miso-routine b")).to_have_attribute("data-complete", "true")
    expect(pet.locator("header strong")).to_have_text("10 OC")
    # Cleanliness lives on the server now: rewinding the device bath clock
    # must not grubby the coat, and another account gets its own clean pet.
    page.evaluate("""() => {
        const clock = Object.keys(localStorage).find(key => key.endsWith(':bathAt'));
        localStorage.setItem(clock, String(Date.now() - 12*3600*1000));
    }""")
    page.goto(url + "/me?tab=world&pet=miso")
    page.locator("dialog.miso:not([aria-busy=true]) .ch-more").tap()
    expect(bath).to_contain_text(saved_clean)
    expect(pet).not_to_have_attribute("aria-busy", "true")
    other = register(server.server_port, "other_live" if gpu else "other_poster")
    page.context.clear_cookies()
    page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in other.cookies.items()])
    page.goto(url + "/me?tab=world&pet=miso")
    page.locator("dialog.miso:not([aria-busy=true]) .ch-more").tap()
    expect(bath).to_contain_text("80%")
    expect(pet.locator(".miso-routine b")).to_contain_text("0/3")
    expect(pet.locator("header strong")).to_have_text("0 OC")
    expect(pet).not_to_have_attribute("aria-busy", "true")
    if gpu:
        view = pet.locator(".miso-view")
        expect(view).to_have_attribute("data-activity", field.get_attribute("data-activity"))
        expect(view.locator(".miso-contacts i")).to_have_count(4)
    expect(pet.locator(".miso-cuddle, .pet-stroke")).to_have_count(0)
    expect(pet.locator(".miso-care button")).to_have_count(4)
    expect(pet.locator(".miso-routine b")).to_contain_text("0/3")
    expect(pet.locator(".miso-feed")).to_have_attribute("data-wanted", "")
    assert not errors, errors
    browser.close()
    print("Miso care OK", "WebGL" if gpu else "poster", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "care.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                for gpu in (False, True):
                    check(pw, server, gpu)
        finally:
            server.shutdown()
            server.server_close()
