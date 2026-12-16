"""Check profile anchors, collection filters and category restoration in Chromium."""
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = """<!doctype html><html lang="uk"><meta charset="utf-8">
<link rel="stylesheet" href="/styles.css"><script defer src="/app.js"></script>
<header class="topbar">Orysa</header><main class="container">
<div class="world-head">Мій світ</div><nav class="world-tabs">
<a class="chip chip-active" href="#world-room">Кімната</a>
<a class="chip" href="#world-wardrobe">Гардероб</a>
<a class="chip" href="#world-posts">Дописи</a></nav>
<section class="profile-head" id="world-room" style="min-height:800px;align-content:start">
<div class="profile-avatar world-room"><p><a class="btn world-customize" href="/avatar">Налаштувати кімнату</a></p></div>
<div class="profile-meta"><h1>Орися</h1><p class="muted">@orysa_test</p>
<p class="profile-stats"><span>Дописи</span><span>Підписники</span><span>Підписки</span></p></div>
<div class="profile-actions"></div></section>
<section id="world-wardrobe" style="min-height:800px">
<h2>Речі</h2><div class="item-grid">
<div class="item-card"><strong>Куртка</strong><span class="muted">Верхній одяг · starter</span></div>
<div class="item-card"><strong>Шорти</strong><span class="muted">Низ · starter</span></div>
<div class="item-card"><strong>Інше</strong><span class="muted">1/12</span></div>
</div></section><h2 id="world-posts">Дописи</h2><h2>Інші</h2>
<div class="wardrobe" style="min-height:800px"><div class="wardrobe-stage"></div>
<div class="wardrobe-controls">
<fieldset class="wardrobe-group"><legend>Верх</legend><button data-avatar-field="top"></button></fieldset>
<fieldset class="wardrobe-group"><legend>Низ</legend><button data-avatar-field="bottoms"></button></fieldset>
</div></div></main></html>"""


def serve(route):
    name = route.request.url.split("/")[-1]
    if name in ("app.js", "styles.css"):
        route.fulfill(path=ROOT / "static" / name)
    elif route.request.resource_type == "document":
        route.fulfill(content_type="text/html", body=HTML)
    else:
        route.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page(viewport={"width": 320, "height": 680}, reduced_motion="reduce")
    page.route("**/*", serve)
    page.goto("https://orysa.test/profile/test")
    expect(page.locator(".toc-rail")).to_have_count(0)
    for width in (768, 390, 320):
        page.set_viewport_size({"width": width, "height": 680})
        # Read all bounds in one frame after crossing the layout breakpoint.
        page.wait_for_function("""() => {
          const rect = selector => document.querySelector(selector).getBoundingClientRect();
          const room = rect('.world-room'), meta = rect('.profile-meta');
          const button = rect('.world-customize');
          const centered = Math.abs(room.left + room.width/2 - button.left - button.width/2) < 1;
          const ordered = innerWidth < 680 ? meta.bottom <= room.top : room.right <= meta.left;
          return centered && ordered && document.documentElement.scrollWidth <= innerWidth;
        }""", timeout=3000)
    for tab in ("world-wardrobe", "world-posts", "world-room"):
        link = page.locator(f'a[href="#{tab}"]')
        link.click()
        expect(link).to_have_attribute("aria-current", "location")
        assert page.evaluate("""id => document.getElementById(id).getBoundingClientRect().top >=
            document.querySelector('.world-tabs').getBoundingClientRect().bottom""", tab)
    page.locator(".collection-filter button").last.click()
    expect(page.locator(".item-card:visible strong")).to_have_text("Шорти")
    page.locator(".collection-filter button").first.click()
    expect(page.locator(".item-card:visible")).to_have_count(3)
    setup = "setupWardrobe(document.querySelector('.wardrobe'))"
    page.evaluate(setup)
    page.locator(".wardrobe-picker button").last.click()
    page.reload()
    page.evaluate(setup)
    expect(page.locator(".wardrobe-picker button").last).to_have_attribute("aria-pressed", "true")
    expect(page.locator("[data-avatar-field=bottoms]")).to_be_visible()
    browser.close()
