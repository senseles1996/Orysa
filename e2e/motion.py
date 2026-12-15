"""Playwright regression checks for Orysa touch, mouse and history navigation."""
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = """<!doctype html><html lang="uk"><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link href="/styles.css" rel="stylesheet"><script src="/app.js" defer></script>
<style>
.person-card {width:260px;margin:30px}
.person-photo {display:block;height:100px}
.stories-list {display:flex;overflow-x:auto;width:280px;height:70px}
.stories-list a {flex:none;width:184px}
.watch-feed {height:120px;min-height:0}
.slide video {width:180px;height:90px}
</style></head><body>
<article class="person-card"><a class="person-photo" href="/profile/test">Людина</a>
<button id="follow">Підписатися</button></article>
<div class="stories-list"><a href="/1">1</a><a href="/2">2</a><a href="/3">3</a></div>
<div class="watch-feed"><div class="slide"><video></video></div></div>
<script>
window.photos=0;window.follows=0;
document.querySelector('.person-photo').onclick=e=>{e.preventDefault();photos++};
document.querySelector('#follow').onclick=()=>follows++;
</script></body></html>"""


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))

        def serve(route):
            name = route.request.url.split("/")[-1]
            if name in ("styles.css", "app.js"):
                route.fulfill(path=ROOT / "static" / name)
            elif route.request.resource_type == "document":
                route.fulfill(content_type="text/html", body=HTML)
            else:
                route.abort()

        page.route("**/*", serve)
        page.goto("https://orysa.test/")
        page.locator("#follow").tap()
        assert page.evaluate("follows === 1")
        photo = page.locator(".person-photo")
        photo.tap()
        assert page.evaluate("photos === 1")
        box = photo.bounding_box()
        x, y = box["x"] + 35, box["y"] + 42
        mouse = page.mouse

        def drag(dx, dy=0, cancel=False):
            mouse.move(x, y)
            mouse.down()
            mouse.move(x + dx, y + dy, steps=4)
            if cancel:
                page.evaluate("""() => {
                  const card=document.querySelector('.person-card');
                  card.dispatchEvent(new PointerEvent('pointercancel',{pointerId:1,bubbles:true}));
                }""")
            mouse.up()

        drag(135, cancel=True)
        drag(25)
        drag(1, 21)
        assert page.evaluate("photos === 1")
        drag(135)
        assert page.evaluate("photos === 2")
        page.emulate_media(reduced_motion="reduce")
        drag(140)
        assert page.evaluate("photos === 3")
        assert photo.evaluate("a=>getComputedStyle(a.parentElement).transform") == "none"
        rail = page.locator(".stories-list")
        assert rail.evaluate("""r=>r.dispatchEvent(new WheelEvent('wheel',
            {deltaY:100,cancelable:true,bubbles:true}))""")
        box = rail.bounding_box()
        y = box["y"] + 26
        mouse.move(225, y)
        mouse.down()
        mouse.move(75, y, steps=6)
        mouse.up()
        assert rail.evaluate("r=>r.scrollLeft") > 50
        assert page.url == "https://orysa.test/"
        video = page.locator("video")
        video.evaluate("v=>v.playbackRate=1.5")
        video.hover()
        mouse.down()
        expect(video).to_have_js_property("playbackRate", 2)
        mouse.move(370, 600)
        mouse.up()
        expect(video).to_have_js_property("playbackRate", 1.5)
        page.evaluate("""() => {
          window.edges=0;history.pushState({},'', '/test');
          history.back=()=>edges++;
          window.edge=(target, type, x, y) => {
            const t=new Touch({identifier:7,target,clientX:x,clientY:y});
            target.dispatchEvent(new TouchEvent(type,{bubbles:true,
              touches:type==='touchend'?[]:[t],changedTouches:[t]}));
          };
          window.swipe=(el,dy=0)=> {
            edge(el,'touchstart',4,100);edge(el,'touchmove',40,100+dy);
            edge(el,'touchend',110,103);
          };
          swipe(document.querySelector('.stories-list'));
          swipe(document.body,70);
          edge(document.body,'touchstart',4,100);edge(document.body,'touchcancel',10,100);
          edge(document.body,'touchend',120,100);
        }""")
        assert page.evaluate("edges === 0")
        page.evaluate("swipe(document.body)")
        assert page.evaluate("edges === 1")
        page.emulate_media(reduced_motion="no-preference")
        directions = page.evaluate("""() => {
          const dirs=[];
          for(const [from,to] of [[4,3],[3,4]]) {
            const e=new Event('pageswap');
            e.activation={navigationType:"traverse",from:{index:from},entry:{index:to}};
            e.viewTransition={types:{add:dir=>dirs.push(dir)}};
            window.dispatchEvent(e);
          }
          return dirs;
        }""")
        assert directions == ["back", "forward"]
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    run()
