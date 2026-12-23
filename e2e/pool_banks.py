"""Tap to aim in the Academy, sample the guide, then play the same shot."""
import math
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
import chat_pool_drills


def rail_marks(level, angle, power):
    board = chat_pool_drills.new(level)
    chat_pool_drills.move(board, {"angle": angle, "power": power})
    # The server samples the centre at the instant it bounces. The indicator
    # sits seven units farther out, just inside the face of the cushion.
    marks = []
    for frame in board["last"]["frames"][1:]:
        for i in range(1, len(frame), 3):
            number, x, z = frame[i:i+3]
            if x in (80, 2320):
                marks.append([x/10 + (7 if x == 2320 else -7), z/10, number])
            elif z in (80, 4120):
                marks.append([x/10, z/10 + (7 if z == 4120 else -7), number])
    return marks


def play(page, base, level, angle, power, elevation, stars):
    def action(response, name):
        req = response.request
        return req.method == "POST" and req.url == base + "/play" and req.post_data_json["action"] == name

    page.goto(base + "/play")
    page.locator('[data-activity="pool"]').tap()
    page.locator(".pc-tabs button").last.tap()
    for _ in range((level-1)//5):
        page.locator(".pc-chapter button").last.tap()
    page.locator(".pc-level").nth((level-1) % 5).tap()
    with page.expect_response(lambda r: action(r, "solo")) as start:
        page.locator(".ob-solo").tap()
    board = start.value.json()["board"]["board"]
    assert board["drill"]["level"] == level
    canvas = page.locator(".pool-canvas")
    expect(canvas).to_be_visible()
    if elevation == 46:
        page.locator(".pc-camera").tap()
    expect(page.locator(".pc-camera")).to_have_text(f"{elevation}°")
    rect = canvas.bounding_box()
    width, height = canvas.evaluate("c=>[c.width/2,c.height/2]")
    tilt = math.radians(elevation)

    def project(x, z):
        x, z = x-120, z-210
        if width > height:
            x, z = -z, x
        return width/2+x, height/2+z*math.sin(tilt)-9.4*math.cos(tilt)

    cx, cz = board["balls"][0]
    direction = math.radians(angle/10)
    x, y = project(cx+36*math.sin(direction), cz-36*math.cos(direction))
    canvas.tap(position=dict(x=x*rect["width"]/width, y=y*rect["height"]/height))
    # A tap has limited resolution on narrow screens. Fine-tune in 0.1° steps.
    for _ in range(20):
        current = round(float(page.locator(".pool-angle").inner_text().rstrip("°"))*10)
        if current == angle:
            break
        page.locator(".pool-nudge").nth(int(current < angle)).tap()
    expect(page.locator(".pool-angle")).to_have_text(f"{angle/10:.1f}°")
    slider = page.locator(".pool-power")
    slider.tap(position=dict(x=10+(power-1)*(slider.bounding_box()["width"]-20)/99, y=18))
    current = int(slider.input_value())
    if current != power:
        page.locator(".pc-force-step").nth(int(current < power)).tap()
    expect(slider).to_have_value(str(power))

    marks = rail_marks(level, angle, power)
    assert marks
    for x, z, number in marks:
        u, v = project(x, z)
        rgb = canvas.evaluate("""(c,[x,y])=>Array.from(c.getContext('2d')
            .getImageData(x,y,1,1).data).slice(0,3)""", [int(2*u), int(2*v)])
        expected = [255, 219, 121] if number else [255, 249, 230]
        assert max(abs(a-b) for a, b in zip(rgb, expected)) <= 4, (level, x, z, number, rgb)
    with page.expect_response(lambda r: action(r, "solo-move")) as shot:
        page.locator(".pool-shoot").tap()
    assert shot.value.json()["board"]["board"]["drill"]["stars"] == stars
    print("Academy", level, angle/10, power, "rail markers", len(marks), "stars", stars, flush=True)


def run(port):
    base = f"http://127.0.0.1:{port}"
    client = register(port, "bankpractice")
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        for width, height, level, angle, power, elevation, stars in (
                (390, 844, 19, 1453, 75, 70, 1), (320, 568, 16, 2934, 70, 70, 3),
                (844, 390, 21, 1205, 78, 46, 3), (390, 844, 21, 302, 100, 70, 1)):
            page = browser.new_page(viewport=dict(width=width, height=height), is_mobile=True,
                                    has_touch=True, reduced_motion="reduce", service_workers="block")
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.context.add_cookies([dict(name=k, value=v, url=base) for k, v in client.cookies.items()])
            page.set_default_timeout(10000)
            play(page, base, level, angle, power, elevation, stars)
            page.context.close()
        browser.close()
    assert not errors, errors


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"), str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
