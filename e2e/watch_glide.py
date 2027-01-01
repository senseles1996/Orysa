"""Watch warming, first frame, weak links and recovery on a simulated mobile network."""
from pathlib import Path
from shutil import which
import subprocess

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "static"
BASE = "https://watch.test"
STILL = '<svg xmlns="http://www.w3.org/2000/svg" width="90" height="160"><rect width="90" height="160" fill="purple"/></svg>'


def deck(low=False):
    slides = []
    for n in range(5):
        attr = "poster" if n == 0 else "data-watch-poster"
        extra = 'data-hls="/media/master.m3u8" data-low-src="/media/low.webm"' if low and not n else ""
        slides.append(f"""<section class="slide" data-studio-film id="slide-{n}">
          <video class="post-image post-video" playsinline muted loop preload="none" data-autoplay-video
            src="/static/{n}.webm" {attr}="/still/{n}.svg" {extra}></video>
          <button class="watch-play"></button><button class="watch-sound"></button>
          <div class="slide-rail"><button class="watch-fit"></button></div></section>""")
    return f"""<!doctype html><html lang="en"><meta name="viewport" content="width=device-width, initial-scale=1">
      <link href="/styles.css" rel="stylesheet"><link href="/world-feed.css" rel="stylesheet">
      <script defer src="/app.js"></script><script defer src="/world-feed.js"></script>
      <body class="watch-page"><main class="container"><div class="watch-feed">{''.join(slides)}</div></main></body></html>"""


def check(browser, clip, mode):
    page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                            service_workers="block", reduced_motion="reduce" if mode == "reduce" else "no-preference")
    page.set_default_timeout(16000)
    page.add_init_script("""Object.defineProperty(navigator, 'connection', {value:Object.assign(new EventTarget(),
        {saveData:%s, effectiveType:'%s', downlink:9})})""" %
                         ("true" if mode == "save" else "false", "3g" if mode in ("slow", "fallback", "stall") else "4g"))
    videos, posters, errors, pending = [], [], [], []
    page.on("pageerror", lambda err: errors.append(str(err)))

    def handle(route):
        path = route.request.url.removeprefix(BASE)
        if path == "/watch":
            return route.fulfill(content_type="text/html", body=deck(mode in ("slow", "fallback")))
        if path.startswith("/still/"):
            posters.append(path)
            return route.fulfill(content_type="image/svg+xml", body=STILL)
        if path.endswith(".webm"):
            videos.append(path)
            if mode == "stall" and len(videos) == 1:
                pending.append(route)
                return
            if (mode == "retry" and len(videos) == 1) or (mode == "fallback" and path == "/media/low.webm"):
                return route.fulfill(status=503, body="")
            offset = int(route.request.headers.get("range", "bytes=0-").split("=")[1].split("-")[0])
            return route.fulfill(status=206, content_type="video/webm", body=clip[offset:], headers={
                "Accept-Ranges": "bytes", "Content-Range": f"bytes {offset}-{len(clip)-1}/{len(clip)}"})
        if path in ("/styles.css", "/world-feed.css", "/app.js", "/world-feed.js"):
            return route.fulfill(path=ROOT / path[1:])
        return route.abort()

    page.route("**/*", handle)
    page.goto(BASE + "/watch", wait_until="domcontentloaded")
    feed = page.locator(".watch-feed")
    first = feed.locator("video").first
    controls = page.locator("#slide-0 .watch-play")
    if mode in ("save", "reduce"):
        expect(page.locator("#slide-0 .media-curtain img")).to_be_visible()
        page.wait_for_timeout(750)
        assert not videos, videos
        assert set(posters) == {"/still/0.svg"}, posters
        controls.tap()
    elif mode == "stall":
        # A real request that never responds. Repeated notifications must
        # neither cause a background fetch nor postpone the original deadline.
        slide = page.locator("#slide-0")
        expect(slide).to_have_attribute("data-buffering", "")
        expect(page.locator("#slide-0 .media-curtain img")).to_be_visible()
        page.wait_for_timeout(3000)
        first.evaluate("v=>v.dispatchEvent(new Event('stalled'))")
        expect(controls).to_have_attribute("aria-label", "Retry", timeout=9000)
        expect(slide.locator(".watch-media-error")).to_have_text("Video is taking too long")
        for w,h in [(390,844),(568,320),(844,390)]:
            page.set_viewport_size({"width":w,"height":h})
            assert controls.evaluate("""b=>{
                const r=b.getBoundingClientRect();
                return r.height>=44 && b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }""")
        # A delayed action after backgrounding or swiping must not reload.
        assert controls.evaluate("""b=>{
            const slide=b.closest('.slide');
            Object.defineProperty(document,'hidden',{value:true,configurable:true});
            try { b.click(); } finally { delete document.hidden; }
            if (!b.hasAttribute('data-retry')) return false;
            const feed=slide.parentElement;
            feed.scrollTo({top:feed.clientHeight,behavior:'instant'});
            try {
                if (slide.getBoundingClientRect().bottom>1) return false;
                b.click();
                return b.hasAttribute('data-retry');
            } finally { feed.scrollTo({top:0,behavior:'instant'}); }
        }""")
        assert videos == ["/static/0.webm"] and len(pending)==1, videos
        page.set_viewport_size({"width":390,"height":844})
        controls.tap()
        pending.pop().abort("aborted")
        expect(slide.locator(".watch-media-error")).to_have_count(0)
    elif mode == "retry":
        expect(page.locator(".watch-media-error")).to_be_visible()
        expect(controls).to_have_attribute("aria-label", "Retry")
        controls.tap()
        expect(page.locator(".watch-media-error")).to_have_count(0)
    expect(first).to_have_js_property("paused", False, timeout=10000)
    expect(page.locator("#slide-0 .media-curtain")).to_have_count(0, timeout=10000)
    if mode == "stall":
        assert videos == ["/static/0.webm"] * 2, videos
        # Simulate a decoder error after a real seek. Preserve the original
        # element, source, mute setting and position across the next load.
        first.evaluate("""v=>{
            v.currentTime=3.25;
            v.muted=false;
            window.originalPlayer=v;
        }""")
        page.wait_for_function("() => !originalPlayer.seeking && originalPlayer.currentTime>=3.2")
        first.evaluate("""v=>{
            Object.defineProperty(v,'error',{value:{code:3},configurable:true});
            v.addEventListener('emptied',()=>delete v.error,{once:true});
            v.addEventListener('seeked',()=>window.resumedAt=v.currentTime,{once:true});
            v.dispatchEvent(new Event('error'));
        }""")
        controls.tap()
        page.wait_for_function("() => window.resumedAt>=3.2")
        assert first.evaluate("v=>v===originalPlayer && !v.muted && !v.paused")
        assert set(videos) == {"/static/0.webm"}, videos
        first.evaluate("v=>{v.pause();v.dispatchEvent(new Event('waiting'));}")
        page.wait_for_timeout(800)
        assert slide.evaluate("el=>!el.hasAttribute('data-buffering') && !el.querySelector('.watch-media-error')")
    elif mode == "fast":
        second = feed.locator("video").nth(1)
        expect(second).to_have_js_property("preload", "auto", timeout=10000)
        expect(second).to_have_js_property("paused", True)
        assert second.evaluate("v=>v.currentTime === 0 && v.played.length === 0")
        assert set(videos) == {"/static/0.webm", "/static/1.webm"}, videos
        assert set(posters) == {"/still/0.svg", "/still/1.svg"}, posters
        feed.evaluate("f=>f.scrollTo({top:f.clientHeight,behavior:'instant'})")
        expect(second).to_have_js_property("paused", False)
        expect(first).to_have_js_property("paused", True)
        expect(page.locator("#slide-1 .media-curtain")).to_have_count(0)
        second.evaluate("v=>v.pause()")
        expect(second).to_have_attribute("data-user-paused", "1")
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
        page.wait_for_timeout(780)
        assert second.evaluate("v=>v.paused") and "/static/3.webm" not in videos
        feed.evaluate("f=>f.scrollTo({top:0,behavior:'instant'})")
        expect(first).to_have_js_property("paused", False)
        assert not errors, errors
    else:
        page.wait_for_timeout(750)
        if mode == "slow":
            assert set(videos) == {"/media/low.webm"}, videos
        elif mode == "fallback":
            assert videos[0] == "/media/low.webm" and "/static/0.webm" in videos, videos
        elif mode == "retry":
            assert len(videos) >= 2
        else:
            assert set(videos) == {"/static/0.webm"}, videos
    assert not errors, errors
    print(mode, videos, posters, flush=True)
    page.close()


if __name__ == "__main__":
    clip = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                    "testsrc2=size=160x270:rate=10:duration=8", "-c:v", "libvpx",
                                    "-threads", "1", "-f", "webm", "pipe:1"])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        for case in ("fast", "save", "reduce", "slow", "fallback", "retry", "stall"):
            check(browser, clip, case)
        browser.close()
