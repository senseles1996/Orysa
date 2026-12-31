"""Exercise both feed densities and opt-in refreshing with two signed-in accounts."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    reader, author = register(port, "reader_demo"), register(port, "writer_demo")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 320, "height": 640}, is_mobile=True,
                                has_touch=True, reduced_motion="reduce", service_workers="block", locale="uk-UA")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in reader.cookies.items()])
        page.route("https://**/*", lambda route: route.abort())
        page.set_default_timeout(8000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/")
        expect(page.locator('.feed-start a[href="/search"]')).to_be_visible()
        assert page.locator(".feed-start").bounding_box()["height"] < 160
        expect(page.locator(".feed-end")).to_be_hidden()
        expect(page.locator("main > .orysa-editions, .hero-people")).to_have_count(0)
        page.locator(".fluid-plus").tap()
        page.locator('[data-create="post"]').tap()
        page.locator(".post-idea > summary").tap()
        tiles = page.locator(".orysa-editions > article")
        expect(tiles).to_have_count(2)
        assert tiles.first.bounding_box()["y"] == tiles.last.bounding_box()["y"]
        expect(tiles.last.locator("video")).to_have_attribute("preload", "none")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert author.post_json("/posts", {"body": "Ранок в Одесі"})[0] == 201
        assert author.post_multipart("/posts", fields={"body": "Сьогодні у місті дуже тихо. " * 9},
                                     file_field="image", filename="sofia.webp", file_type="image/webp",
                                     file_bytes=(Path(__file__).resolve().parents[1] /
                                                 "static/sofia-0.webp").read_bytes())[0] == 201
        page.goto(url + "/")
        expect(page.locator(".feed-start, .hero-people")).to_have_count(0)
        post = page.locator("main > article.post").first
        photo = post.locator("img.post-image")
        expect(photo).to_be_visible()
        natural = photo.bounding_box()["height"]
        density = page.locator(".feed-density")
        density.tap()
        expect(density).to_have_attribute("aria-pressed", "true")
        assert photo.bounding_box()["height"] < natural
        page.reload()
        expect(density).to_have_attribute("aria-pressed", "true")
        photo.tap()
        expect(page.locator(".post-viewer")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator(".post-viewer")).not_to_be_visible()
        read = post.locator(".feed-read")
        expect(read).to_be_visible()
        caption = post.locator(".feed-caption")
        h = caption.bounding_box()["height"]
        read.tap()
        expect(read).to_have_attribute("aria-expanded", "true")
        assert caption.bounding_box()["height"] > h
        read.tap()
        expect(read).to_have_attribute("aria-expanded", "false")
        saved = post.locator(".post-actions > .bookmark-btn")
        saved.evaluate("el => el.scrollIntoView({block:'center'})")
        for active in ("true", "false"):
            saved.tap()
            expect(saved).to_have_attribute("aria-pressed", active)
        density.tap()
        expect(density).to_have_attribute("aria-pressed", "false")
        reply = post.locator(".comment-form input[name=body]")
        reply.evaluate("el => el.scrollIntoView({block:'center'})")
        reply.fill("дописую коментар")
        reply.blur()
        page.wait_for_timeout(300)
        before = post.bounding_box()["y"]
        assert author.post_json("/posts", {"body": "Новий допис автора"})[0] == 201
        page.evaluate("window.dispatchEvent(new Event('online'))")
        fresh = page.locator(".feed-fresh")
        expect(fresh).to_be_in_viewport(timeout=6500)
        assert abs(before - post.bounding_box()["y"]) < 2
        expect(post.locator(".feed-caption")).to_be_visible()
        fresh.tap()
        expect(reply).to_have_value("дописую коментар")
        reply.fill("")
        reply.blur()
        fresh.tap()
        expect(post.locator(".post-body")).to_have_text("Новий допис автора")
        expect(fresh).to_have_count(0)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth && scrollY < 5")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/test.db", tmp + "/uploads")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
