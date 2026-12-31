"""Check header hit areas, create sheet and the feed on a disposable profile."""
from shutil import which
import tempfile
import threading
from unittest.mock import patch
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app
import discovery


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "profile_test")
    stories = [{"title": f"Космічні телескопи та далекі галактики · {i}",
                "source":"Межа", "lang":"uk", "link":f"https://mezha.ua/news/example-{i}/",
                "date":"2026-12-22T09:11:00+00:00", "video":False} for i in range(12)]
    stories[1] = dict(stories[1], title="Earth & Moon", lang="en", source="NASA",
                      link="https://www.nasa.gov/article/earth/", image="/static/world-loft.webp")
    stories[2] = dict(stories[2], title="Earth from space", lang="en", source="NASA · YouTube",
                      link="https://www.youtube.com/watch?v=VsuJ_HCfFUQ", video=True)
    edition = {"items":stories, "retryAfter":1800}
    with patch.object(discovery, "edition", return_value=edition) as news, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":390, "height":844}, has_touch=True,
                                is_mobile=True, locale="uk-UA", service_workers="block")
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6000)
        page.goto(base + "/profile/profile_test")
        expect(page.locator(".loft-post-add")).to_have_count(0)
        expect(page.locator(".radio-launch")).to_be_visible()
        for w in [320, 360, 375, 390, 414, 430, 768]:
            page.set_viewport_size({"width":w, "height":844})
            page.wait_for_timeout(180)
            tabs, radio, logo = [page.locator(x).first.bounding_box() for x in
                                 [".pm-switch", ".radio-launch", ".topbar .logo"]]
            print(w, tabs, radio, logo, flush=True)
            assert tabs["x"]+tabs["width"] <= radio["x"]+1
            assert logo["x"]+logo["width"] <= tabs["x"]+1
            assert page.locator(".profile-picture").bounding_box()["width"] >= 52
        for index in [0, 1]:
            page.locator(".loft-story-add").tap()
            with page.expect_file_chooser() as chooser:
                page.locator(".loft-create button").nth(index).tap()
            assert chooser.value.element.evaluate("e=>e.form.action").endswith(["/posts","/stories"][index])
            chooser.value.set_files([])
            page.keyboard.press("Escape")
        requests = []
        page.on("request", lambda r: requests.append(r.url))
        for mode in ("all","foryou","following"):
            page.goto(base + "/?feed=" + mode)
            expect(page.locator("#news-feed, .edition-news")).to_have_count(0)
            expect(page.locator('[src*="miso-"],[poster*="miso-"]')).to_have_count(0)
            expect(page.locator('.feed-start a[href="/search"]')).to_be_visible()
            expect(page.locator("main > .hero-people, main > .h-rail-wrap, main > .orysa-editions")).to_have_count(0)
            if mode == "following":
                expect(page.locator(".orysa-editions")).to_have_count(0)
            else:
                expect(page.locator(".edition-film video")).to_have_attribute("preload", "none")
        assert not any("/api/discovery" in url or "miso-" in url for url in requests)
        assert not news.called
        page.locator('.home-filters a[href="/?feed=news"]').tap()
        expect(page.locator(".home-filters [aria-current]")).to_have_text("Новини")
        expect(page.locator(".stories-row,.hero-people,article.post,.orysa-editions,.feed-actions,.home-links")).to_have_count(0)
        articles = page.locator("#news-feed article")
        expect(articles).to_have_count(len(stories))
        expect(articles.nth(1).locator("h2")).to_have_text("Earth & Moon")
        expect(articles.nth(1).locator("a")).to_have_attribute("href", stories[1]["link"])
        expect(articles.nth(2).locator(".news-meta span")).to_contain_text("Відео")
        expect(articles.nth(2).locator("a")).to_have_attribute("href", stories[2]["link"])
        assert not any("youtube.com" in url for url in requests)
        for w in (320,360,375,390,414,430,768):
            page.set_viewport_size({"width":w,"height":740})
            page.wait_for_function("""width => {
              const nav = document.querySelector(".home-filters");
              if (innerWidth !== width || !nav) return false;
              const links = [...nav.querySelectorAll('a')];
              return nav.scrollWidth <= nav.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth &&
                links.length === 5 && links.every(link => {
                  const r = link.getBoundingClientRect();
                  return r.width>=44 && r.height>=44 && r.x>=0 && r.right<=innerWidth &&
                         link.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                });
            }""", arg=w, timeout=1800)
            assert articles.evaluate_all("""rows=>rows.every((row,i)=>!i ||
                row.getBoundingClientRect().top>=rows[i-1].getBoundingClientRect().bottom-1)""")
        page.set_viewport_size({"width":390, "height":740})
        page.evaluate("scrollTo({top:550,behavior:'instant'})")
        y = page.evaluate("scrollY")
        assert y > 100
        edition["items"] = [dict(stories[0], title="Свіже оновлення", link="https://mezha.ua/news/new/"), *stories]
        page.evaluate("dispatchEvent(new Event('online'))")
        update = page.locator(".news-update")
        expect(update).to_be_visible()
        expect(articles).to_have_count(12)
        assert abs(page.evaluate("scrollY") - y) <= 2
        update.tap()
        expect(articles.first).to_contain_text("Свіже оновлення")
        expect(articles).to_have_count(13)
        page.evaluate("scrollTo({top:510,behavior:'instant'})")
        anchor = articles.nth(5).locator("a")
        before = anchor.bounding_box()["y"]
        page.locator('.bottom-nav a[href="/search"]').tap()
        page.wait_for_url(base + "/search")
        edition["items"] = [dict(stories[0], title="Ще один заголовок", link="https://mezha.ua/news/later/"),
                            *edition["items"]]
        page.locator('.bottom-nav a[href="/"]').tap()
        page.wait_for_url(base + "/?feed=news")
        expect(articles).to_have_count(14)
        page.wait_for_function("""before => Math.abs(
            document.querySelectorAll('#news-feed article a')[6].getBoundingClientRect().y - before
        ) < 3""", arg=before)
        page.evaluate("scrollBy({top:-90,behavior:'instant'})")
        expect(page.locator(".home-filters")).to_have_css("opacity", "1")
        page.locator('.home-filters a[href="/?feed=following"]').tap()
        expect(page.locator("#news-feed")).to_have_count(0)
        # A cold visit should fill automatically, including for signed-out visitors.
        guest = browser.new_page(viewport={"width":320, "height":568}, has_touch=True, is_mobile=True,
                                 locale="uk-UA", service_workers="block")
        guest.on("pageerror", lambda e: errors.append(str(e)))
        edition.update(items=[], pending=True, retryAfter=3)
        guest.goto(base + "/?feed=news")
        expect(guest.locator(".news-state")).to_be_visible()
        edition.update(items=stories, pending=False, retryAfter=1800)
        expect(guest.locator("#news-feed article")).to_have_count(12, timeout=7500)
        expect(guest.locator(".news-state")).to_be_hidden()
        expect(guest.locator(".home-filters a")).to_have_count(3)
        # A browser without Web Share copies only the publisher's URL.
        guest.add_init_script("""
            Object.defineProperty(navigator, "share", {value:undefined});
            Object.defineProperty(navigator, "clipboard", {value:{
                writeText: async url => {window.copied = url;}
            }});
        """)
        guest.reload()
        expect(guest.locator(".news-share")).to_have_count(12)
        assert guest.locator(".news-share").first.evaluate("""b => {
            const r = b.getBoundingClientRect();
            return r.width >= 44 && r.height >= 44 && r.right <= innerWidth &&
                b.contains(document.elementFromPoint(r.x + 22,r.y + 22));
        }""")
        guest.locator(".news-share").first.tap()
        assert guest.evaluate("window.copied") == stories[0]["link"]
        expect(guest.locator(".app-toast")).to_contain_text("Посилання скопійовано")
        guest.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error('denied'); }; }")
        prompts = []
        def fallback(dialog):
            prompts.append(dialog.default_value)
            dialog.dismiss()
        guest.once("dialog", fallback)
        guest.locator(".news-share").first.press("Enter")
        assert prompts == [stories[0]["link"]]
        # A reader can view a whole release without navigating away, filter
        # the timeline, and decide whether to activate the YouTube player.
        page.add_init_script("""
            window.shares = [];
            Object.defineProperty(navigator, "share", {value:async data => {
                shares.push(data);
                if (shares.length === 1) throw new DOMException("cancelled", "AbortError");
            }});
            Object.defineProperty(navigator, "clipboard", {value:{
                writeText: async () => {window.unexpectedCopy = true;}
            }});
        """)
        edition["items"] = [
            dict(stories[0], title="Нова виставка", source="Мінкультури України",
                 author="Пресслужба", license="CC BY 4.0",
                 link="https://mincult.gov.ua/news/art/",
                 body=["Відкриття в суботу. " * 80, "Вхід вільний. <img src=x>"]),
            dict(stories[1], summary="Коротко про дослідження"),
            stories[2],
        ]
        page.goto(base + "/?feed=news")
        expect(articles).to_have_count(3)
        expect(articles.first.locator("details[open] p").last).to_be_visible()
        expect(articles.first.locator("details p").last).to_have_text("Вхід вільний. <img src=x>")
        expect(articles.first.locator("img")).to_have_count(0)
        expect(articles.first.locator("small")).to_contain_text("Пресслужба")
        expect(articles.first.locator("summary")).to_contain_text("2 хв читання")
        expect(articles.first.locator("small a")).to_have_attribute("href", "https://creativecommons.org/licenses/by/4.0/")
        expect(articles.nth(1).locator(".news-original")).to_have_attribute("href", stories[1]["link"])
        page.locator('[data-topic="full"]').tap()
        expect(page.locator("#news-feed article:visible")).to_have_count(1)
        articles.first.locator("summary").tap()
        expect(articles.first.locator("p").first).to_be_hidden()
        page.locator('[data-topic="video"]').tap()
        expect(page.locator("#news-feed article:visible")).to_have_count(1)
        share = page.locator("#news-feed article:visible .news-share")
        expect(share).to_have_attribute("title", "Поділитися новиною")
        share.tap()
        share.press("Enter")
        assert page.evaluate("window.shares") == [{"title":stories[2]["title"],"url":stories[2]["link"]}] * 2
        assert not page.evaluate("!!window.unexpectedCopy")
        expect(page.locator("#news-feed iframe")).to_have_count(0)
        assert not any("youtube-nocookie.com" in url for url in requests)
        page.route("https://www.youtube-nocookie.com/**", lambda r: r.fulfill(body="",content_type="text/html"))
        with page.expect_request("https://www.youtube-nocookie.com/embed/**"):
            page.locator(".news-play").tap()
        expect(page.locator("#news-feed iframe")).to_be_visible()
        page.locator('[data-topic="all"]').tap()
        expect(page.locator("#news-feed iframe")).to_have_count(0)
        expect(page.locator("#news-feed article:visible")).to_have_count(3)
        page.locator('.news-modes a[href="/live"]').tap()
        expect(page.locator(".live-grid")).to_be_visible()
        expect(page.locator(".live-public a")).to_have_count(2)
        # Duplicate links and out-of-order items should yield a single dated timeline.
        lead = edition["items"][0]
        older = dict(lead, link="https://mincult.gov.ua/news/open/", title="Відкриття",
                     date="2026-12-20T08:15:00+00:00")
        edition["items"] = [older, lead, stories[2], lead]
        page.goto(base + "/?feed=news")
        expect(articles).to_have_count(3)
        expect(articles.locator("h2")).to_have_text([lead["title"], stories[2]["title"], older["title"]])
        expect(page.locator(".news-day:visible")).to_have_count(2)
        expect(articles.first.locator(".news-mark")).to_have_text("МУ")
        favorite = articles.first.locator(".news-follow")
        channels = page.locator('[data-topic="channels"]')
        for w in (320, 390):
            page.set_viewport_size({"width":w, "height":740})
            assert page.locator(".news-modes").evaluate("bar => bar.scrollWidth <= bar.clientWidth + 1")
            assert favorite.evaluate("""b => {
                const r = b.getBoundingClientRect();
                return r.width >= 44 && r.height >= 44 && r.right <= innerWidth &&
                    b.contains(document.elementFromPoint(r.x + 22,r.y + 22));
            }""")
        channels.tap()
        expect(page.locator("#news-feed article:visible")).to_have_count(3)
        favorite.tap()
        expect(articles.last.locator(".news-follow")).to_have_attribute("aria-pressed", "true")
        channels.tap()
        expect(page.locator("#news-feed article:visible")).to_have_count(2)
        expect(page.locator("#news-feed details[open]:visible")).to_have_count(2)
        page.reload()
        expect(channels).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#news-feed article:visible")).to_have_count(2)
        page.evaluate("scrollTo({top:410,behavior:'instant'})")
        position = articles.first.locator(".news-story").bounding_box()["y"]
        page.locator('.bottom-nav a[href="/search"]').tap()
        page.wait_for_url(base + "/search")
        page.locator('.bottom-nav a[href="/"]').tap()
        page.wait_for_url(base + "/?feed=news&topic=channels")
        expect(page.locator("#news-feed article:visible")).to_have_count(2)
        page.wait_for_function("""y => Math.abs(
            document.querySelector('.news-story').getBoundingClientRect().y - y
        ) < 3""", arg=position)
        page.evaluate("scrollTo({top:0,behavior:'instant'})")
        guest.context.add_cookies([{"name":"lang","value":"en","url":base}])
        guest.goto(base + "/?feed=news&topic=channels")
        expect(guest.locator('[data-topic="channels"]')).to_have_attribute("aria-label","Favorite channels")
        assert guest.locator(".news-modes").evaluate("bar => bar.scrollWidth <= bar.clientWidth + 1")
        expect(guest.locator("#news-feed article:visible")).to_have_count(3)
        # A partial refresh cannot replace articles with a blank favorites screen.
        edition.update(items=[stories[2]], pending=True)
        with page.expect_response(base + "/api/discovery"):
            page.evaluate("dispatchEvent(new Event('online'))")
        expect(page.locator("#news-feed details[open]:visible")).to_have_count(2)
        expect(update).to_be_hidden()
        articles.first.locator("summary").tap()
        edition.update(items=[stories[0], lead, stories[2], older], pending=False)
        page.evaluate("dispatchEvent(new Event('online'))")
        expect(update).to_be_visible()
        update.tap()
        expect(articles).to_have_count(4)
        expect(articles.nth(1).locator("details p").first).to_be_hidden()
        expect(articles.last.locator("details p").first).to_be_visible()
        articles.nth(1).locator(".news-follow").tap()
        expect(page.locator("#news-feed article:visible")).to_have_count(4)
        expect(page.locator('[data-topic="all"]')).to_have_attribute("aria-pressed","true")
        expect(articles.last.locator(".news-follow")).to_have_attribute("aria-pressed","false")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/test.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
