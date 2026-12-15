"""Chromium Watch regression tests with local pages and a real, generated clip."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "https://orysa.test/watch"


def feed(first, next_page):
    slides = "".join(f"""
      <section class="slide" id="slide-{i}">
        <video class="post-image post-video" muted loop playsinline preload="none" data-autoplay-video
               src="/clip.mp4" data-speed="1.5" data-trim-start="2" data-trim-end="16"></video>
        <div class="slide-info">Відео {i}</div><div class="slide-rail"></div>
      </section>""" for i in range(first, first + 4))
    return f"""<!doctype html><html lang="uk"><meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <link href="/styles.css" rel="stylesheet"><script defer src="/app.js"></script>
      <body class="watch-page"><div class="watch-feed">{slides}</div>
      <nav class="pager"><a data-infinite-next href="/watch?page={next_page}">Далі</a></nav>
      </body></html>"""


def check(browser, clip, save_data=False):
    page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
    page.set_default_timeout(6000)
    if save_data:
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
    requests, errors = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def serve(route):
        name = route.request.url.split("/")[-1]
        if name in ("styles.css", "app.js"):
            route.fulfill(path=ROOT / "static" / name)
        elif name == "clip.mp4":
            data = clip.read_bytes()
            start = int(route.request.headers.get("range", "bytes=0-").split("=")[1].split("-")[0])
            route.fulfill(status=206, body=data[start:], content_type="video/mp4",
                          headers={"Accept-Ranges": "bytes",
                                   "Content-Range": f"bytes {start}-{len(data)-1}/{len(data)}"})
        elif name == "watch":
            route.fulfill(content_type="text/html", body=feed(1, 2))
        elif name.startswith("watch?page="):
            requests.append(name)
            if name.endswith("=2"):
                route.fulfill(content_type="text/html", body=feed(5, 3))
            else:
                route.fulfill(status=503, body="")
        else:
            route.abort()

    page.route("**/*", serve)
    page.goto(URL)
    rail = page.locator(".watch-feed")
    first = page.locator("#slide-1 video")
    assert first.evaluate("""v => {
        const r = v.getBoundingClientRect();
        return r.x === 0 && r.y === 0 && r.width === innerWidth && r.height === innerHeight &&
          getComputedStyle(v).borderRadius === '0px';
    }""")
    if not save_data:
        expect(first).to_have_js_property("paused", False)
    frame = page.locator("#slide-1 .watch-fit")
    frame.tap()
    expect(first).to_have_css("object-fit", "contain")
    expect(page.locator("#slide-1 .slide-info")).to_be_hidden()
    expect(first).to_have_js_property("paused", save_data)
    rail.evaluate("el=>el.scrollTo({top:el.clientHeight,behavior:'instant'})")
    page.wait_for_timeout(250)
    expect(frame).to_have_attribute("aria-pressed", "false")
    assert not requests, requests
    expect(first).to_have_js_property("paused", True)
    rail.evaluate("el=>el.scrollTo({top:el.scrollHeight,behavior:'instant'})")
    if save_data:
        page.wait_for_timeout(250)
        assert not requests
        expect(page.locator("#slide-4 video")).to_have_js_property("paused", True)
        expect(page.locator(".pager a")).to_be_visible()
    else:
        video = page.locator("#slide-5 video")
        expect(video).to_have_js_property("playbackRate", 1.5)
        assert requests == ["watch?page=2"]
        assert page.url == URL
        video.evaluate("v=>v.parentElement.scrollIntoView({behavior:'instant'})")
        expect(video).to_have_js_property("paused", False)
        expect(page.locator("#slide-5 .watch-fit")).to_have_count(1)
        expect(video).to_have_js_property("duration", 20)
        expect(video).to_have_js_property("seeking", False)
        video.evaluate("v=>v.pause()")
        expect(video).to_have_attribute("data-user-paused", "1")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert video.evaluate("v=>v.paused && v.currentTime >= 2"), video.evaluate(
            "v=>[v.paused,v.currentTime,v.duration,v.seekable.length,v.dataset]")
        video.evaluate("v=>v.currentTime=9")
        expect(page.locator("#slide-5 .watch-progress i")).to_have_css(
            "transform", "matrix(0.5, 0, 0, 1, 0, 0)")
        video.evaluate("v=>v.currentTime=5")
        video.dispatch_event("dblclick", {"clientX": 25})
        assert video.evaluate("v=>v.currentTime") == 2
        expect(page.locator(".watch-feedback")).to_have_text("-3 с")
        video.hover()
        page.mouse.down()
        expect(page.locator(".watch-feedback")).to_have_text("2×")
        page.mouse.up()
        expect(page.locator(".watch-feedback")).to_have_count(0)
        expect(video).to_have_js_property("playbackRate", 1.5)
        rail.evaluate("el=>el.scrollTo({top:el.scrollHeight,behavior:'instant'})")
        expect(page.locator(".pager")).not_to_have_class("pager watch-paging")
        assert requests == ["watch?page=2", "watch?page=3"]
        expect(page.locator(".pager a")).to_have_attribute("href", "/watch?page=3")
        expect(page.locator(".pager")).to_have_css("opacity", "1")
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        clip = Path(tmp) / "clip.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                        "color=c=0x342153:size=180x320:rate=8:duration=20",
                        "-c:v", "libx264", "-threads", "1", "-movflags", "+faststart",
                        str(clip)], check=True)
        browser = pw.chromium.launch(executable_path=which("chromium"))
        check(browser, clip)
        check(browser, clip, save_data=True)
        browser.close()
