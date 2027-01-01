"""An infinite-scroll preload must not change the reader's return point."""
from pathlib import Path
from shutil import which
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, database):
    base = f"http://127.0.0.1:{port}"
    reader = register(port, "storyreader")
    register(port, "storywriter")
    assert reader.post_json("/users/storywriter/follow")[0] == 200
    with social_app.connect(database) as conn:
        uid = conn.execute("SELECT id FROM users WHERE username='storywriter'").fetchone()[0]
        conn.executemany("INSERT INTO posts(author_id,body,created_at) VALUES(?,?,?)",
                         [(uid, f"Нарис {n} " + "літо " * 35, social_app.now_iso()) for n in range(38)])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl", "--disable-back-forward-cache"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 640},
                                is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(6000)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in reader.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        feed = base + "/?feed=following"
        posts = page.locator("main article.post")
        home = page.locator('.bottom-nav a[href="/"]')
        page.goto(feed)
        expect(posts).to_have_count(20)
        # A real scroll gesture interrupts the previous automatic restoration.
        page.mouse.wheel(0, 400)
        page.locator("[data-infinite-next]").scroll_into_view_if_needed()
        expect(posts).to_have_count(38)
        # Go back up into the earlier page before following the author's link.
        def position(index):
            post = posts.nth(index)
            # Keep the author link below both the topbar and the sticky filters.
            post.evaluate("""async p=>{
              // Layout of newly visible cards settles over several frames.
              let stable = 0;
              for(let i=0;i<100 && stable<5;i++){
                const delta = p.getBoundingClientRect().top-130;
                stable = Math.abs(delta)<2 ? stable+1 : 0;
                if (!stable) scrollBy({top:delta,behavior:'instant'});
                await new Promise(requestAnimationFrame);
              }
              if (stable<5) throw Error("Unstable post before navigation");
            }""")
            return post.get_attribute("id")

        def restored(ident, offset=130):
            page.wait_for_function("""({id,offset}) => {
              const post = document.getElementById(id);
              return post && Math.abs(post.getBoundingClientRect().top - offset) < 4;
            }""",arg={"id":ident, "offset":offset})
            expect(page.locator('.home-filters [aria-current]')).to_have_attribute("href", "/?feed=following")

        first = position(5)
        page.locator(f"#{first} .post-head .author-name").tap()
        page.wait_for_url(base+"/profile/storywriter")
        home.tap()
        restored(first)
        # A cold browser Back must also recover an appended post. The old
        # document's pixel offset includes page one, which no longer exists.
        # A real scroll gesture interrupts the previous automatic restoration.
        page.mouse.wheel(0, 400)
        page.locator("[data-infinite-next]").scroll_into_view_if_needed()
        expect(posts).to_have_count(38)
        later = position(24)
        page.locator(f"#{later} .post-head .author-name").tap()
        page.wait_for_url(base+"/profile/storywriter")
        page.go_back()
        restored(later)
        # An ordinary comment sheet never leaves or resets the feed.
        comment = page.locator(f"#{later} .post-actions a[href$='/comments']")
        comment.tap()
        expect(page.locator(".fluid-thread .thread-entry")).to_be_visible()
        page.locator(".thread-exit").tap()
        expect(page.locator(".fluid-thread")).to_have_count(0)
        restored(later)
        # Native dialog close events are queued. Force the previous sheet's
        # cleanup to run after a quick reopen, instead of depending on its
        # task scheduling relative to the next tap.
        comment.tap()
        expect(page.locator(".fluid-thread[open] .thread-entry")).to_be_visible()
        page.evaluate("""()=>{
          const old = document.querySelector('.fluid-thread[open]');
          const close = old.onclose;
          old.onclose = null;
          window.finishPreviousThread = () => { close.call(old); delete window.finishPreviousThread; };
        }""")
        page.locator(".fluid-thread[open] .thread-exit").tap()
        restored(later)
        # A failed modal fetch offers the standalone page. Its explicit link
        # should preserve both the selected filter and the loaded page, even
        # if the old close callback runs while this new sheet is open.
        path = comment.get_attribute("href")
        page.route("**"+path, lambda route: route.abort(), times=1)
        # Locator.tap may scroll its target just before dispatching input.
        # Measure the actual, settled reading position of a hittable link,
        # then tap the screen coordinates without another automatic scroll.
        comment.scroll_into_view_if_needed()
        point = comment.evaluate("""async link => {
          let previous, stable = 0;
          for(let i=0;i<120;i++){
            const r = link.getBoundingClientRect();
            const next = {x:r.x+r.width/2, y:r.y+r.height/2,
              top:link.closest('article.post').getBoundingClientRect().top};
            const hit = document.elementFromPoint(next.x,next.y);
            if (!hit || !link.contains(hit)) {
              stable = 0;
              link.scrollIntoView({block:'center',behavior:'instant'});
            } else if (previous && ['x','y','top'].every(k=>Math.abs(previous[k]-next[k])<1)) {
              if (++stable>=5) return next;
            } else stable = 0;
            previous = next;
            await new Promise(requestAnimationFrame);
          }
          throw Error("Comment link did not settle at a hittable position");
        }""")
        expected_offset = point["top"]
        page.touchscreen.tap(point["x"], point["y"])
        fallback = page.locator(".fluid-thread[open] a")
        expect(fallback).to_be_visible()
        page.evaluate("()=>window.finishPreviousThread()")
        expect(page.locator(f"#{later}.thread-host")).to_have_count(1)
        assert page.evaluate("()=>document.body.style.getPropertyValue('--thread-height')") == "65dvh"
        fallback.tap()
        page.wait_for_url(base+path)
        reading = page.evaluate("()=>JSON.parse(sessionStorage.getItem('orysa:reading'))")
        assert reading["post"] == later and reading["page"] == 2, reading
        assert abs(reading["offset"] - expected_offset) < 4, (reading, point)
        # Simulate a preceding card getting its final height after the old
        # 650 ms restore window. Disable native scroll anchoring so this
        # actually exercises Orysa's correction rather than the browser's.
        # Python Playwright accepts a script string here, not a callable.
        # Invoke the initializer explicitly before the page consumes reading.
        page.add_init_script("""(() => {
          if (location.pathname !== '/') return;
          const reading = JSON.parse(sessionStorage.getItem('orysa:reading') || 'null');
          if (!reading || reading.pending !== location.pathname + location.search) return;
          window.addEventListener('DOMContentLoaded', () => {
            setTimeout(() => {
              const post = document.getElementById(reading.post);
              if (!post) throw Error('Missing delayed-layout test post');
              document.documentElement.style.overflowAnchor = 'none';
              document.body.style.overflowAnchor = 'none';
              // An independent in-flow box has no Orysa card transitions or
              // logical margin overrides. It models delayed content above.
              const top = post.getBoundingClientRect().top + scrollY;
              const spacer = document.createElement('div');
              spacer.id = 'feed-return-test-spacer';
              spacer.setAttribute('aria-hidden','true');
              spacer.style.cssText = 'all:initial;display:block;position:static;'+
                'height:96px;min-height:96px;flex:0 0 96px;grid-column:1/-1;visibility:hidden';
              post.before(spacer);
              window.lateFeedShift = post.getBoundingClientRect().top + scrollY - top;
            }, 900);
          }, {once:true});
        })();""")
        page.locator('main .thread-card + p > a[href="/"]').tap()
        restored(later, expected_offset)
        page.wait_for_function("()=>Number.isFinite(window.lateFeedShift)")
        displacement = page.evaluate("()=>window.lateFeedShift")
        assert displacement >= 90, ("The delayed layout fixture did not shift the post", displacement)
        restored(later, expected_offset)
        # Once the reader interacts again, layout must not pull them back.
        page.mouse.wheel(0, 190)
        page.wait_for_function("""({id,offset}) => Math.abs(
            document.getElementById(id).getBoundingClientRect().top - offset) > 30""",
            arg={"id":later,"offset":expected_offset})
        before = page.evaluate("""async () => {
          let last = scrollY, stable = 0;
          for (let i=0;i<60 && stable<5;i++) {
            await new Promise(requestAnimationFrame);
            stable = Math.abs(scrollY-last) < 1 ? stable+1 : 0;
            last = scrollY;
          }
          return last;
        }""")
        shifted = page.locator(f"#{later}").evaluate("""post => {
          const before = post.getBoundingClientRect().top + scrollY;
          // Insert a second independent block so that no pending transition
          // or stale intrinsic sizing of the first box can absorb the change.
          const next = document.getElementById('feed-return-test-spacer').cloneNode(false);
          next.removeAttribute('id');
          post.before(next);
          return post.getBoundingClientRect().top + scrollY - before;
        }""")
        assert shifted >= 90, ("Second layout shift did not occur", shifted)
        page.evaluate("()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))")
        assert abs(page.evaluate("()=>scrollY") - before) < 4

        # Reproduce a late focus scroll between closing and reopening, even
        # when Chromium happens to restore the link without moving the page.
        comment.tap()
        expect(page.locator(".fluid-thread[open] .thread-entry")).to_be_visible()
        def reopen_after_shift(user_scroll):
            before, shifted, saved = comment.evaluate("""(link,userScroll)=>{
              const post=link.closest('article.post');
              const top=()=>post.getBoundingClientRect().top;
              const before=top();
              document.querySelector('.fluid-thread[open] .thread-exit').click();
              if(userScroll)link.dispatchEvent(new WheelEvent('wheel',{bubbles:true,deltaY:-155}));
              scrollBy({top:-155,behavior:'instant'});
              const shifted=top();
              link.click();
              const panel=document.querySelector('.fluid-thread[open]');
              return [before,shifted,Number(panel.dataset.threadOffset)];
            }""", user_scroll)
            assert abs(shifted - before - 155) < 2, (before, shifted)
            assert abs(saved - (shifted if user_scroll else before)) < 2, (before, shifted, saved)
            expect(page.locator(".fluid-thread[open] .thread-entry")).to_be_visible()
            return saved

        reopen_after_shift(False)
        expected = reopen_after_shift(True)
        page.locator(".fluid-thread[open] .thread-exit").tap()
        expect(page.locator(".fluid-thread")).to_have_count(0)
        page.wait_for_function("""([id,top])=>Math.abs(
            document.getElementById(id).getBoundingClientRect().top-top)<4""",arg=[later,expected])
        page.goto(base+"/")
        page.wait_for_function("()=>scrollY===0")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        database = str(Path(tmp) / "test.db")
        server = social_app.make_server("127.0.0.1", 0, database)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, database)
        finally:
            server.shutdown()
            server.server_close()
