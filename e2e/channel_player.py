"""Mobile channel playback and live broadcasts, with all third-party requests mocked."""
from shutil import which
import tempfile
import threading
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
import discovery


SIZES = [(320, 568), (390, 844), (568, 320), (680, 320)]


def clip(index, topic="music", lang="en"):
    return {"source": "Музика та природа · YouTube", "lang": lang, "topic": topic,
            "title": f"Краєвиди та звуки Карпат · {index}",
            "date": "2026-12-22T07:00:00Z", "video": True,
            "link": f"https://www.youtube.com/watch?v=Ab_{index:08d}"}


def check_layout(page, selector):
    """Ensure each control fits its viewport and can actually receive a tap."""
    for width, height in SIZES:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function("w => innerWidth === w", arg=width)
        problems = page.locator(selector).evaluate_all("""controls => {
            const errors = [];
            if (document.documentElement.scrollWidth > innerWidth) errors.push("page overflow");
            for (const el of controls) {
                const r = el.getBoundingClientRect();
                const hit = document.elementFromPoint(r.x + r.width/2, r.y + r.height/2);
                if (r.x < -1 || r.top < -1 || r.right > innerWidth + 1 ||
                    (!el.matches(".channel-card") && r.bottom > innerHeight + 1) ||
                    r.width < 40 || r.height < 40 || !el.contains(hit)) {
                    errors.push([el.className, r.toJSON(), hit?.className]);
                }
            }
            return errors;
        }""")
        assert not problems, (width, selector, problems)


def check_live_cards(page, base, embeds, count):
    dialog = page.locator(".channel-dialog")
    frame = page.locator(".channel-screen iframe")
    source = dialog.locator(".channel-link")
    advance = dialog.locator(".channel-next")
    tiles = page.locator('.broadcast-list a.broadcast[target="_blank"][href]')
    expect(tiles).to_have_count(6)
    expect(frame).to_have_count(0)
    assert len(embeds) == count
    for w, h in SIZES:
        page.set_viewport_size({"width": w, "height": h})
        assert tiles.evaluate_all("""buttons => document.documentElement.scrollWidth <= innerWidth &&
            buttons.every(button => {
              const r = button.getBoundingClientRect();
              return r.x >= 0 && r.right <= innerWidth && r.width >= 44 && r.height >= 44;
            })""")
    page.set_viewport_size({"width": 320, "height": 568})
    expect(page.locator(".live-public a")).to_have_count(2)
    with page.expect_response("https://www.youtube-nocookie.com/embed/live_stream?*"):
        tiles.first.tap()
    assert parse_qs(urlparse(embeds[-1]).query)["channel"] == ["UCPY6gj8G7dqwPxg9KwHrj5Q"]
    expect(source).to_have_attribute("href", "https://www.youtube.com/@SuspilneNews/live")
    advance.tap()
    expect(source).to_have_attribute("href", "https://www.youtube.com/@NASA/live")
    assert urlparse(frame.get_attribute("src")).path == "/embed/-7rurBIgjgw"
    dialog.locator(".channel-close").tap()
    expect(frame).to_have_count(0)

    # A webview can lack modal support, throw on showModal or open a
    # hidden sheet. Let the same tap follow a genuine broadcaster link.
    target = "https://www.youtube.com/@SuspilneNews/live"
    page.context.route(target, lambda r: r.fulfill(content_type="text/html", body="Channel"))
    count = len(embeds)
    for mode in ("missing", "error", "hidden"):
        dialog.evaluate("""(el, mode) => {
          delete el.showModal;
          if (mode === "missing") el.showModal = undefined;
          if (mode === "error") el.showModal = () => { throw Error("Unsupported"); };
          if (mode === "hidden") el.style.visibility = "hidden";
        }""", mode)
        with page.context.expect_page(timeout=5000) as opened:
            tiles.first.tap()
        expect(opened.value).to_have_url(target)
        opened.value.close()
        expect(page).to_have_url(base + "/live")
        expect(dialog).to_have_js_property("open", False)
        expect(frame).to_have_count(0)
        assert len(embeds) == count


def check(port):
    base = f"http://127.0.0.1:{port}"
    member = register(port, "channel_test")
    clips = [clip(1, "nature", "uk"), clip(2, "nature"), clip(3, "culture", "uk")]
    clips.extend(clip(i) for i in range(4, 16))
    # Ignore duplicate IDs, wrong origins and malformed video IDs.
    edition = {"items": [*clips, clips[0], dict(clip(0), link="https://invalid.test/watch?v=Ab_00000001"),
                         dict(clip(0), link="https://www.youtube.com/watch?v=short")],
               "retryAfter": 1800, "pending": False}
    errors, embeds, thumbs = [], [], []

    def network(route):
        request = route.request
        if request.url.startswith(base + "/"):
            route.continue_()
        elif request.url.startswith("https://www.youtube-nocookie.com/embed/"):
            embeds.append(request.url)
            route.fulfill(content_type="text/html", body="<p>Video</p>")
        elif request.url.startswith("https://i.ytimg.com/vi/"):
            thumbs.append(request.headers.get("referer"))
            route.fulfill(content_type="image/svg+xml",
                          body='<svg xmlns="http://www.w3.org/2000/svg" width="160" height="90"/>')
        else:
            errors.append(request.url)
            route.abort()

    with patch.object(discovery, "video_edition", return_value=edition) as videos, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(has_touch=True, is_mobile=True, locale="uk-UA", service_workers="block",
                                viewport={"width": 320, "height": 568}, reduced_motion="reduce")
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.context.route("**/*", network)
        cards = page.locator(".channel-card")
        dialog = page.locator(".channel-dialog")
        frame = page.locator("iframe")
        source = dialog.locator(".channel-link")
        advance = dialog.locator(".channel-next")
        retry = page.locator(".channel-retry")
        fresh = page.locator(".channel-fresh")
        api = base + "/api/discovery?videos=1"

        # Guests enter from the studio reel. Ordinary Watch does not fetch any channel content.
        page.goto(base + "/watch")
        expect(page.locator(".watch-tabs a")).to_have_count(5)
        check_layout(page, ".watch-tabs a")
        assert not videos.called and not embeds and not thumbs
        page.set_viewport_size({"width": 320, "height": 568})
        expect(page.locator(".film-more")).to_have_count(0)
        page.locator('.watch-tabs a[href*="mode=channels"]').tap()
        page.wait_for_url(base + "/watch?mode=channels")
        expect(cards).to_have_count(len(clips))
        expect(frame).to_have_count(0)
        check_layout(page, ".watch-tabs a, .channel-card:first-child")
        assert not embeds and thumbs and not any(thumbs)
        with page.expect_request("https://www.youtube-nocookie.com/embed/**"):
            cards.first.tap()
        expect(source).to_have_attribute("href", clips[0]["link"])
        page.touchscreen.tap(2, 2)
        expect(frame).to_have_count(0)
        initial_plays = len(embeds)

        # Signed-in readers have an additional Following tab.
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in member.cookies.items()])
        page.goto(base + "/watch")
        expect(page.locator(".watch-tabs a")).to_have_count(6)
        check_layout(page, ".watch-tabs a")
        page.locator('.watch-tabs a[href="/watch?mode=channels"]').tap()
        expect(cards).to_have_count(len(clips))
        check_layout(page, ".watch-tabs a, .channel-card:first-child")
        expect(frame).to_have_count(0)
        page.set_viewport_size({"width": 320, "height": 568})

        # A temporary empty cache should not reset a populated page.
        edition.update(items=[], pending=True)
        with page.expect_response(api) as refresh:
            page.evaluate("dispatchEvent(new Event('online'))")
        assert refresh.value.json()["pending"]
        page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        expect(cards).to_have_count(len(clips))
        expect(fresh).to_be_hidden()
        channels = page.locator("[data-channel-list]")
        channels.evaluate("list => list.scrollTop = 390")
        assert channels.evaluate("list => list.scrollTop > 0")
        y = cards.nth(2).bounding_box()["y"]
        edition.update(items=[clip(40), *clips], pending=False)
        with page.expect_response(api):
            page.evaluate("dispatchEvent(new Event('online'))")
        expect(fresh).to_be_visible()
        expect(cards).to_have_count(len(clips))
        assert abs(cards.nth(2).bounding_box()["y"] - y) < 2
        page.locator('.channel-chip[data-topic="uk"]').tap()
        expect(channels).to_have_js_property("scrollTop", 0)
        expect(fresh).to_be_hidden()
        expect(cards.locator("strong")).to_have_text([clips[i]["title"] for i in (0, 2)])
        page.locator('.channel-chip[data-topic="science"]').tap()
        expect(cards).to_have_count(0)
        expect(page.locator(".channel-status")).not_to_be_empty()
        page.locator('.channel-chip[data-topic="nature"]').tap()
        expect(cards).to_have_count(2)
        assert len(embeds) == initial_plays
        with page.expect_request("https://www.youtube-nocookie.com/embed/**"):
            cards.first.tap()
        expect(dialog).to_be_visible()
        expect(frame).to_have_count(1)
        assert urlparse(embeds[-1]).path == "/embed/Ab_00000001"
        assert parse_qs(urlparse(embeds[-1]).query)["playsinline"] == ["1"]
        expect(source).to_have_attribute("href", clips[0]["link"])
        check_layout(page, ".channel-close, .channel-screen iframe, .channel-link, .channel-next")

        # A refresh while watching cannot change the player or its next-video order.
        addition = clip(30, "nature", "uk")
        edition["items"] = [addition, *clips]
        with page.expect_response(api):
            page.evaluate("dispatchEvent(new Event('online'))")
        expect(fresh).to_be_visible()
        expect(cards).to_have_count(2)
        expect(source).to_have_attribute("href", clips[0]["link"])
        advance.tap()
        expect(source).to_have_attribute("href", clips[1]["link"])
        expect(frame).to_have_count(1)
        page.keyboard.press("Escape")
        expect(frame).to_have_count(0)
        expect(dialog).to_be_hidden()
        fresh.tap()
        expect(cards).to_have_count(3)
        expect(cards.first).to_contain_text(addition["title"])
        cards.first.tap()
        dialog.locator(".channel-close").tap()
        expect(frame).to_have_count(0)

        # Recover from a transient HTTP failure without throwing away existing cards.
        page.route(api, lambda route: route.fulfill(status=503), times=1)
        page.evaluate("dispatchEvent(new Event('online'))")
        expect(retry).to_be_visible()
        expect(cards).to_have_count(3)
        with page.expect_response(api):
            retry.tap()
        expect(retry).to_be_hidden()
        expect(page.locator(".channel-status")).to_be_empty()
        expect(cards).to_have_count(3)

        count = len(embeds)
        page.set_viewport_size({"width": 320, "height": 568})
        page.locator(".watch-live").tap()
        page.wait_for_url(base + "/live")
        check_live_cards(page, base, embeds, count)
        assert not any(thumbs)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, folder + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
