"""Offline browser smoke test for the channel mood mixer."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
html = """<html lang="uk"><meta name="viewport" content="width=device-width,initial-scale=1"><body class="watch-page">
<nav class="watch-tabs"><a aria-current="page" href="/watch?mode=channels"></a></nav>
<section data-channel-list><div class="channel-topics"></div>
<div class="channel-cards"></div><div class="channel-status"></div>
<button class="channel-retry"></button></section></body></html>"""
items = [dict(title=str(i), topic=topic, source="Test", date="2026-01-01",
              link=f"https://www.youtube.com/watch?v={i:011d}", lang="uk")
         for i, topic in enumerate(["world","nature","nature","science","science","music"])]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    for width in (320,390,768):
        page = browser.new_page(viewport=dict(width=width, height=760), has_touch=True)
        requests = []
        def route(r):
            if r.request.resource_type == "document":
                return r.fulfill(content_type="text/html", body=html)
            if "/api/discovery" in r.request.url:
                requests.append(r.request.url)
                return r.fulfill(json=dict(items=items))
            r.abort()
        page.route("**/*", route)
        page.goto("https://test.invalid/watch?mode=channels")
        page.set_default_timeout(4000)
        page.add_style_tag(path=root/"static"/"world-feed.css")
        # The fixture omits the full site header and shared layout stylesheet.
        page.add_style_tag(content="""
            .watch-tabs {position:static!important}
            .channel-topics {display:flex;overflow:auto}
            .channel-card {display:block}
        """)
        for script in ["world-feed.js","channel-player.js"]:
            page.add_script_tag(path=root/"static"/script)
        cards = page.locator(".channel-card strong")
        mix = page.locator(".channel-mix")
        def choose(key):
            page.locator(".mood-open").tap()
            page.locator(f'.mood-choice[data-mood="{key}"]').tap()
        expect(cards).to_have_text(list("012345"))
        choose("calm")
        expect(cards).to_have_text(list("120345"))
        mix.select_option("curious")
        expect(cards).to_have_text(list("132405"))
        page.locator('[data-topic="nature"]').tap()
        expect(cards).to_have_text(list("12"))
        page.locator('[data-topic="all"]').tap()
        mix.select_option("")
        expect(cards).to_have_text(list("120345"))
        mix.select_option("curious")
        choose("energy")
        expect(mix).to_have_value("")
        expect(cards).to_have_text(list("501234"))
        choose("")
        expect(mix).to_have_count(0)
        expect(cards).to_have_text(list("012345"))
        assert len(requests) == 1
        page.close()
    browser.close()
