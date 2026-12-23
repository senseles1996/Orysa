"""Run independent mobile browser sessions against the isolated QA process."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_qa_server import pair, running_lab


def check(browser, device, directory, base, clients):
    errors, pages = [], []
    for client in clients:
        context = browser.new_context(**device, locale="uk-UA", service_workers="block")
        context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base + "/")
                      else r.abort())
        context.add_cookies([dict(name=k, value=v, url=base, httpOnly=True, sameSite="Lax")
                             for k, v in client.cookies.items()])
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on("pageerror", lambda err: errors.append(err.name))
        pages.append(page)

    a, b = pages
    text = "QA · Партія о сьомій"
    assert clients[0].post_json("/messages/lab_b", {"body": text})[0] == 201
    b.goto(base + "/messages/lab_a", wait_until="domcontentloaded")
    expect(b.locator(".chat-back")).to_be_visible()
    expect(b.get_by_text(text, exact=True).first).to_be_visible()
    b.screenshot(path=directory / "chat.png")
    b.locator(".chat-back").tap()
    b.wait_for_url(base + "/messages")
    expect(b.locator('a.dialog[href="/messages/lab_a"]')).to_be_visible()
    b.close()

    a.goto(base + "/play", wait_until="domcontentloaded")
    expect(a.locator(".ob-goal")).to_have_count(16)
    a.screenshot(path=directory / "games.png")
    a.locator('[data-activity="pool"]').tap()
    expect(a.locator(".pool-mode")).to_have_count(5)
    a.locator(".pc-tabs button").last.tap()
    a.locator(".pc-level").first.tap()
    a.locator(".ob-solo").tap()
    room = a.locator('.arena-room[open][data-game="pool"]')
    canvas = room.locator(".pool-canvas")
    expect(canvas).to_be_visible()
    expect(room.locator(".pool-shoot")).to_be_enabled()
    for orientation in ("portrait", "landscape", "portrait"):
        dims = sorted(device["viewport"].values(), reverse=orientation == "landscape")
        a.set_viewport_size(dict(zip(("width", "height"), dims)))
        a.wait_for_function("""landscape => {
            const c = document.querySelector(".pool-canvas"), r = c.getBoundingClientRect();
            return (innerWidth > innerHeight) === landscape &&
              (c.width > c.height) === landscape && (r.width > r.height) === landscape &&
              c.width > 100 && c.height > 100 && r.width>100 && r.height>100 &&
              r.left >= -1 && r.right <= innerWidth+1 && r.top >= -1 && r.bottom <= innerHeight+1;
        }""", arg=orientation == "landscape")
        a.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done())))")
        a.screenshot(path=directory / (orientation + ".png"))
    with a.expect_response(lambda r: r.url == base + "/play" and r.request.method == "POST"
                           and r.request.post_data_json["action"] == "solo-move") as reply:
        room.locator(".pool-shoot").tap()
    assert reply.value.ok
    board = reply.value.json()["board"]
    assert board["status"] == "complete" and board["board"]["drill"]["stars"] == 3
    expect(room.locator(".pc-stars")).to_have_text("★★★")
    expect(room.locator(".pc-next")).to_be_visible()
    a.screenshot(path=directory / "award.png")
    assert not errors, errors
    return {"chat": "A to B", "activities": 16, "modes": 5, "stars": 3, "page_errors": len(errors)}


def main(engine):
    profile = {"webkit": "iPhone 13", "chromium": "Pixel 5"}[engine]
    output = ROOT / "build" / "qa-web" / engine
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp, running_lab(Path(tmp)) as info, sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        try:
            report = check(browser, pw.devices[profile], output, info["base_url"], pair(info))
            report.update(profile=profile, engine=engine, version=browser.version)
            print(json.dumps(report))
            (output / "result.json").write_text(json.dumps(report, indent=2) + "\n")
        finally:
            browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
