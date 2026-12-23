"""Real touch input, half speed playback, resize and isolated local review."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app


def check(page, base):
    errors, posts, commands = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: posts.append(r.post_data_json.get("action"))
            if r.url.endswith("/play") and r.method == "POST" else None)
    page.on("websocket", lambda ws: ws.on("framesent", lambda message: commands.append(message))
            if ws.url.endswith("/api/arena") else None)
    page.set_default_timeout(8000)
    page.goto(base + "/play")
    node = page.locator
    node('[data-activity="pool"]').tap()
    node(".ob-solo").tap()
    expect(node(".pool-shoot")).to_be_enabled()
    # Keep this test offline. The dock changes the shape of the table even
    # with the phone upright. Controls stay below it and aim follows rotation.
    page.route("https://www.youtube-nocookie.com/**",
               lambda route: route.fulfill(content_type="text/html", body="<body>Offline test</body>"))
    node(".arena-video").tap()
    node(".arena-link").fill("https://youtu.be/abcdefghijk")
    node(".arena-load").tap()
    expect(node(".arena-film iframe")).to_be_visible()
    canvas = node(".pool-canvas")
    expect(canvas).to_have_attribute("width", "928")
    rect = canvas.bounding_box()
    assert rect["width"] > 240 and rect["width"] > rect["height"]
    expect(node(".pool-shoot")).to_be_in_viewport(ratio=.98)
    page.touchscreen.tap(rect["x"]+.7*rect["width"], rect["y"]+.48*rect["height"])
    angle = float(node(".pool-angle").inner_text().rstrip("°"))
    assert min(angle, 360-angle) < 3
    node(".arena-video").tap()
    expect(canvas).to_have_attribute("width", "568")
    touch = page.context.new_cdp_session(page)

    def finger(selector, index):
        box = node(selector).bounding_box()
        return dict(x=box["x"]+box["width"]/2, y=box["y"]+box["height"]/2, id=index)

    first, second = finger(".pool-canvas", 3), finger(".pool-shoot", 4)
    before = len(posts)
    for action, points in [("touchStart", [first]), ("touchStart", [first, second]),
                           ("touchEnd", [first]), ("touchCancel", [])]:
        touch.send("Input.dispatchTouchEvent", dict(type=action, touchPoints=points))
    page.wait_for_timeout(160)
    assert len(posts) == before
    node(".pool-shoot").tap()
    rate = node(".sport-rate")
    expect(rate).to_be_visible()
    rate.tap()
    expect(rate).to_have_attribute("aria-pressed", "true")
    # Track whether the auto-reply interrupts a half-speed break.
    page.evaluate("""() => {
      const send=window.fetch;
      window.earlyBot=false;
      window.fetch=function(url, options) {
        if(typeof options?.body==="string" && options.body.includes("solo-bot")
           && document.querySelector(".arena-strip>.sport-rate:not([hidden])")) window.earlyBot=true;
        return send.apply(this, arguments);
      };
    }""")
    expect(rate).to_be_hidden(timeout=12000)
    assert not page.evaluate("window.earlyBot")
    assert posts[before:].count("solo-move") == 1, posts
    node(".arena-back").tap()
    expect(rate).to_have_count(0)

    page.set_viewport_size(dict(width=390, height=844))
    node('[data-activity="tennis"]').tap()
    node(".ob-solo").tap()
    expect(node(".arena-room")).to_have_attribute("data-connection", "live")
    review = node(".sport-review")
    expect(review).to_be_visible(timeout=60000)
    final = node(".arena-score").inner_text()
    sent = len(commands), len(posts)
    review.tap()
    timeline = node(".sport-timeline")
    expect(rate).to_have_attribute("aria-pressed", "true")
    node(".sport-pause").tap()
    pos = timeline.input_value()
    page.wait_for_timeout(140)
    assert pos == timeline.input_value()
    for w, h in [(844, 390), (320, 600)]:
        page.set_viewport_size(dict(width=w, height=h))
        for sel in [".sport-pause", ".sport-rate", ".sport-close", ".sport-timeline"]:
            expect(node(sel)).to_be_in_viewport(ratio=.99)
        expect(node(".sport-film canvas")).to_be_visible()
    track = timeline.bounding_box()
    page.touchscreen.tap(track["x"] + track["width"] * .68, track["y"] + track["height"]/2)
    assert .5 < float(timeline.input_value())/float(timeline.get_attribute("max")) < .83
    rate.tap()
    expect(rate).to_have_attribute("aria-pressed", "false")
    node(".sport-pause").tap()
    page.wait_for_timeout(170)
    node(".sport-close").tap()
    expect(review).to_be_visible()
    expect(node(".arena-score")).to_have_text(final)
    assert sent == (len(commands), len(posts))
    node(".arena-back").tap()
    expect(node(".sport-film")).to_have_count(0)
    assert not errors, errors
    print("No second-finger shot, replay seeks locally, score and transport unchanged", final)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder)/"games.db"), str(Path(folder)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            client = register(server.server_port, "sportsclient")
            browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
            page = browser.new_page(viewport={"width":320, "height":600}, locale="uk-UA",
                                    is_mobile=True, has_touch=True, service_workers="block")
            page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in client.cookies.items()])
            check(page, base)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()
