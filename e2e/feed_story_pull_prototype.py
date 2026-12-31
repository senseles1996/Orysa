"""Opt-in walkthrough 08. Run manually with python e2e/feed_story_pull_prototype.py.

Only the disposable local browser page receives the adapter. No application
route, user preference, local storage flag or production asset is changed.
"""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    reader = register(port, "feed_reader")
    author = register(port, "feed_photos")
    assert author.post_multipart("/stories", fields={"body": "Вечір біля моря"},
                                 file_field="image", filename="scene.webp", file_type="image/webp",
                                 file_bytes=(Path(__file__).resolve().parents[1] /
                                             "static/riviera.webp").read_bytes())[0] == 201
    for i in range(8):
        assert author.post_json("/posts", {"body": f"Фото подорожі {i + 1}"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                                has_touch=True, reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in reader.cookies.items()])
        page.context.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(base + "/") else route.abort())
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "/?feed=all")
        expect(page.locator("main .stories-row a.story-ring")).to_have_count(1)
        # Get the real inbox controls and apply only their layout to this
        # feed. The links, authored stories and permissions stay the feed's.
        markup = page.request.get(base + "/messages").text()
        page.add_style_tag(url=base + "/static/chat-inbox.css")
        page.evaluate("""html => {
            const source = new DOMParser().parseFromString(html, 'text/html');
            const row = document.querySelector("main .stories-row");
            const head = document.createElement("div");
            head.className = "screen-head";
            const heading = document.createElement("strong");
            heading.textContent = row.getAttribute("aria-label");
            const toggle = source.querySelector(".moment-stack");
            const shelf = source.querySelector("#moments");
            const strip = shelf.querySelector(".moments-strip");
            strip.querySelectorAll("a").forEach(a=>a.remove());
            for (const link of row.querySelectorAll("a.story-ring")) {
                link.classList.remove("story-ring");
                strip.append(link);
            }
            head.append(heading,toggle);
            row.replaceWith(head,shelf);
            initPosters(head);
            initPosters(shelf);
            bindStoryDraft(shelf.querySelector("input[type=file]"));
        }""", markup)
        # This is the actual recognizer used by the inbox, loaded unchanged.
        page.add_script_tag(url=base + "/static/story-studio.js")
        cdp = page.context.new_cdp_session(page)

        def drag(dy):
            for i in range(7):
                cdp.send("Input.dispatchTouchEvent", {
                    "type": "touchMove" if i else "touchStart",
                    "touchPoints": [{"x": 185, "y": 410 + dy * i / 6}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

        toggle = page.locator(".moment-stack")
        dock = page.locator(".bottom-nav").bounding_box()
        drag(23)
        expect(toggle).to_have_attribute("aria-expanded", "false")
        page.evaluate("scrollTo({top:320,behavior:'instant'})")
        page.wait_for_function("scrollY > 180")
        drag(94)
        expect(toggle).to_have_attribute("aria-expanded", "false")
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        page.wait_for_function("scrollY === 0")
        drag(112)
        expect(toggle).to_have_attribute("aria-expanded", "true")
        assert page.locator(".bottom-nav").bounding_box() == dock
        page.locator('#moments a[href="/stories/feed_photos"]').tap()
        expect(page.locator("main.story-ready")).to_be_visible(timeout=20000)
        expect(page.locator(".story-card")).to_contain_text("Вечір біля моря")
        page.locator(".story-exit a").tap()
        expect(page).to_have_url(base + "/?feed=all", timeout=20000)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "feed.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
