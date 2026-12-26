"""Exercise the authenticated practice hall, touch controls and drill results."""
import math
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def pull(page, canvas, cue, elevation, landscape, cancel=False):
    # Project the cue centre in table coordinates, then pull along +X to
    # send the white ball towards the left side pocket in the opening drill.
    rect = canvas.bounding_box()
    width, height = canvas.evaluate("c=>[c.width/2,c.height/2]")
    assert (width > height) == landscape
    theta = math.radians(elevation)
    x, z = cue[0]-120, cue[1]-210
    touch = page.context.new_cdp_session(page)
    try:
        for distance in (0, 15, 30, 44):
            u, v = (-z, x+distance) if landscape else (x+distance, z)
            v = v*math.sin(theta) - 9.4*math.cos(theta)
            point = dict(id=7, x=rect["x"]+rect["width"]*(.5+u/width),
                         y=rect["y"]+rect["height"]*(.5+v/height))
            touch.send("Input.dispatchTouchEvent", dict(
                type="touchMove" if distance else "touchStart", touchPoints=[point]))
        touch.send("Input.dispatchTouchEvent", dict(
            type="touchCancel" if cancel else "touchEnd", touchPoints=[]))
    finally:
        touch.detach()


def exercise(page, base, width, height):
    moves, errors = [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.set_default_timeout(12000)

    def is_action(request, action):
        return (request.method == "POST" and request.url == base+"/play"
                and request.post_data_json["action"] == action)

    page.on("request", lambda req: moves.append(req.post_data_json["move"])
            if is_action(req, "solo-move") else None)

    def start(button, level):
        with page.expect_response(lambda r: is_action(r.request, "solo")) as response:
            button.tap()
        assert response.value.ok, response.value.status
        session = response.value.json()["board"]
        assert session["board"]["mode"] == "drill"
        assert session["board"]["drill"]["level"] == level
        assert session["solo"] and not session["bot"]
        expect(room).to_have_attribute("data-mid", str(session["id"]))
        expect(room).to_have_attribute("data-status", "active")
        expect(room.locator(".arena-score")).to_have_text(f"{level} / 30")
        expect(room.locator(".pool-shoot")).to_be_enabled()
        return session

    page.goto(base+"/play")
    page.locator('[data-activity="pool"]').tap()
    expect(page.locator(".pool-mode")).to_have_count(5)
    page.locator(".pc-tabs button").last.tap()
    expect(page.locator(".pc-training")).to_be_visible()
    expect(page.locator(".pool-modes")).to_be_hidden()
    expect(page.locator(".pc-cue:disabled")).to_have_count(3)
    page.locator(".pc-chapter button").last.tap()
    expect(page.locator(".pc-chapter strong")).to_contain_text("2 / 6")
    page.locator(".pc-chapter button").first.tap()
    page.locator(".pc-level").first.tap()
    room = page.locator('.arena-room[open][data-game="pool"]')
    session = start(page.locator(".ob-solo"), 1)
    cue = session["board"]["balls"][0]
    canvas = room.locator(".pool-canvas")
    expect(canvas).to_be_visible()
    elevation = 46 if width > height else 70
    if elevation == 46:
        room.locator(".pc-camera").tap()
    expect(room.locator(".pc-camera")).to_have_text(f"{elevation}°")
    assert canvas.evaluate("""c=>{
      const r=c.getBoundingClientRect();
      return r.width>100 && r.height>100 && r.left>=-1 && r.right<=innerWidth+1 &&
             r.top>=-1 && r.bottom<=innerHeight+1;
    }"""), (width, height)

    # Change the tip contact, restore the centre, then fine-tune the aim.
    room.locator(".pool-tip").tap()
    pad = room.locator(".pc-pad")
    expect(pad).to_be_visible()
    centre = room.locator(".pc-vector").inner_text()
    pad.tap(position=dict(x=35, y=25))
    expect(room.locator(".pc-vector")).not_to_have_text(centre)
    room.locator(".pc-center").tap()
    expect(room.locator(".pc-vector")).to_have_text(centre)
    room.locator(".pc-accept").tap()
    expect(pad).to_be_hidden()
    room.locator(".pool-nudge").first.tap()
    expect(room.locator(".pool-angle")).to_have_text("269.9°")
    room.locator(".pool-nudge").last.tap()
    expect(room.locator(".pool-angle")).to_have_text("270.0°")
    pull(page, canvas, cue, elevation, width > height, cancel=True)
    expect(room.locator(".pool-power")).to_have_value("60")
    assert not moves, moves

    with page.expect_response(lambda r: is_action(r.request, "solo-move")) as response:
        pull(page, canvas, cue, elevation, width > height)
    assert response.value.ok, response.value.status
    result = response.value.json()["board"]
    assert result["status"] == "complete" and result["board"]["drill"]["stars"] == 3
    assert len(moves) == 1 and abs(moves[0]["angle"]-2700) < 14, moves
    assert 49 <= moves[0]["power"] <= 55, moves
    expect(room.locator(".pc-end")).to_be_visible()
    expect(room.locator(".pc-stars")).to_have_text("★★★")
    if os.environ.get("ARENA_SHOTS"):
        page.screenshot(path=str(Path(os.environ["ARENA_SHOTS"])/f"pool-academy-{width}.png"))

    retry = start(room.locator(".pc-retry"), 1)
    assert retry["id"] != session["id"]
    expect(room.locator(".pc-end")).to_have_count(0)
    # Compare the previous server replay, tweak power and repeat using taps only.
    review = room.locator(".pc-review")
    expect(review).to_have_attribute("aria-pressed", "true")
    review.tap()
    expect(review).to_have_attribute("aria-pressed", "false")
    review.tap()
    power = room.locator(".pool-power")
    power.tap(position=dict(x=power.bounding_box()["width"]*.52, y=20))
    force = int(power.input_value())
    assert 50 <= force <= 55, force
    room.locator(".pc-force-step").first.tap()
    expect(power).to_have_value(str(force - 1))
    room.locator(".pc-force-step").last.tap()
    expect(power).to_have_value(str(force))
    assert len(moves) == 1
    if os.environ.get("ARENA_SHOTS"):
        page.screenshot(path=str(Path(os.environ["ARENA_SHOTS"])/f"pool-retry-{width}.png"))
    room.locator(".pool-shoot").tap()
    assert moves[1] == dict(angle=moves[0]["angle"], power=force), moves
    expect(room.locator(".pc-next")).to_be_visible()
    # The optional upward flick on the gauge should work through a native
    # range control on touch screens and preserve the same locked aim.
    start(room.locator(".pc-retry"), 1)
    bar = power.bounding_box()
    touch = page.context.new_cdp_session(page)
    try:
        for dy in (0, 24, 60):
            touch.send("Input.dispatchTouchEvent", dict(
                type="touchMove" if dy else "touchStart",
                touchPoints=[dict(id=7, x=bar["x"] + bar["width"]*.25, y=bar["y"] + 20 - dy)]))
        assert len(moves) == 2
        with page.expect_response(lambda r: is_action(r.request, "solo-move")):
            touch.send("Input.dispatchTouchEvent", dict(type="touchEnd", touchPoints=[]))
    finally:
        touch.detach()
    assert moves[2] == dict(angle=moves[0]["angle"], power=53), moves
    expect(room.locator(".pc-next")).to_be_visible()
    start(room.locator(".pc-next"), 2)
    room.locator(".arena-back").tap()
    expect(room).to_have_count(0)
    page.locator('[data-activity="pool"]').tap()
    page.locator(".pc-tabs button").last.tap()
    expect(page.locator(".pc-progress:visible strong").first).to_have_text("1 / 30")
    expect(page.locator(".pc-progress:visible strong").last).to_have_text("3 / 90 ★")
    assert len(moves) == 3, moves
    assert not errors, errors
    print(f"Pool Academy {width}×{height} passed", flush=True)


def run(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "poollearner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for width, height, motion in [(390, 844, "no-preference"), (844, 390, "reduce")]:
            page = browser.new_page(viewport=dict(width=width, height=height), has_touch=True,
                                    is_mobile=True, reduced_motion=motion, service_workers="block")
            page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in user.cookies.items()])
            exercise(page, base, width, height)
            page.context.close()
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
