from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright
import subprocess
ROOT = Path(__file__).resolve().parent.parent/'static'
app=(ROOT/'app.js').read_text()
autoplay=app[app.index('/* Відео: автоплей лише'):app.index('// Web Push: керування')]
media=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','color=c=purple:s=200x130:d=10:r=8','-c:v','libvpx','-f','webm','pipe:1'])
def card(i, watch=False):
    if watch:
        return f'<section id="slide-{i}" class="slide"><video playsinline preload="none" muted loop data-autoplay-video src="/video/{i}.webm"></video><button class="watch-fit"></button><button class="watch-sound"></button><button class="watch-play"></button><div class="slide-body">Caption {i}</div></section>'
    return f'<article id="post-{i}" data-feed-view="{i:032x}" class="card post"><video class="post-video" muted controls preload="none" src="/video/{i}.webm"></video></article>'
base='https://example.com'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=which('chromium'),args=['--disable-webgl','--host-resolver-rules=MAP * ~NOTFOUND'])
    for watch in [False,True]:
        page=browser.new_page(viewport={"width":390,"height":620},reduced_motion='no-preference')
        page.set_default_timeout(5000)
        errors=[];media_requests=[];views=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        content='<html lang="uk"><head><meta name="csrf-token" content="demo"><style>html,body{margin:0}article,section{height:620px}video{display:block;width:100%;height:490px}.watch-feed{height:620px;overflow:auto}</style></head>'
        content+=('<body class="watch-page"><main class="watch-feed">' if watch else '<body><main><div class="home-filters"></div>')
        content+=''.join(card(i,watch) for i in range(1,6))+'</main></body></html>'
        def intercept(route):
            url=route.request.url
            if url.startswith(base+'/video/'):
                media_requests.append(url)
                return route.fulfill(content_type='video/webm',body=media)
            elif url.endswith('/feed/views'):
                views.extend(route.request.post_data_json['views'])
                return route.fulfill(status=204)
            elif url in (base+'/',base+'/watch'):
                return route.fulfill(content_type='text/html',body=content)
            else: errors.append('Unexpected '+url);return route.abort()
        page.route('**/*',intercept)
        page.goto(base+('/watch' if watch else '/'))
        page.evaluate('''() => {window._obs={};for(const key of ['MutationObserver','ResizeObserver','IntersectionObserver']){_obs[key]=0;window[key]=class extends window[key]{constructor(cb,opt){super(cb,opt);_obs[key]++}}}}''')
        if watch:
            page.add_script_tag(content=autoplay)
        else: page.add_style_tag(path=ROOT/'feed-video.css')
        for i in range(2):
            page.add_script_tag(path=ROOT/('world-feed.js' if watch else 'feed-video.js'))
            page.add_script_tag(path=ROOT/'feed-views.js')
            if not i: observers=page.evaluate('window._obs')
            else: assert observers==page.evaluate('window._obs')
        print('Watch' if watch else 'Home',observers,flush=True)
        if not watch:
            assert page.locator('.clip-play').count()==5
            page.wait_for_timeout(1550)
            assert not media_requests and len(views)==1, (views,media_requests)
            page.evaluate('document.querySelector("video").dataset.coverDuration="12.2"')
            assert page.locator('.clip-duration').first.text_content()=='0:13'
            page.locator('.clip-play').first.click()
            page.wait_for_function('!document.querySelector("video").paused')
            page.evaluate('window.scrollTo(0,650)')
            page.wait_for_function('document.querySelector("video").paused')
            page.locator('.clip-play').nth(1).click()
            page.wait_for_function('!document.querySelectorAll("video")[1].paused')
            page.evaluate('''() => { Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event("visibilitychange")); }''')
            page.wait_for_function('document.querySelectorAll("video")[1].paused')
            page.evaluate('delete document.hidden')
            page.evaluate('(node) => document.querySelector("main").insertAdjacentHTML("beforeend",node)',card(6))
            assert page.locator('.clip-play').count()==6
            page.evaluate('window.dispatchEvent(new Event("orysa:depart"))')
            page.evaluate('(node) => document.querySelector("main").insertAdjacentHTML("beforeend",node)',card(7))
            assert page.locator('.clip-play').count()==6
            assert set(media_requests)=={base+'/video/1.webm',base+'/video/2.webm'}, media_requests
        else:
            assert page.locator('.watch-more-caption').count()==5 and page.locator('.watch-seek').count()==5
            assert observers['ResizeObserver']==2
            page.wait_for_function('document.querySelector("video").currentTime>0')
            page.evaluate('document.querySelector("main").scrollTo(0,620)')
            page.wait_for_function('document.querySelector("video").paused && document.querySelectorAll("video")[1].currentTime>0')
            page.evaluate('''() => {const f=document.querySelector("main"),v=f.querySelectorAll('video')[1];v.dispatchEvent(new PointerEvent("pointerdown"));v.click();f.dispatchEvent(new Event('scroll'))}''')
            page.wait_for_timeout(500)
            assert page.evaluate('!document.querySelectorAll("video")[1].paused')
            page.evaluate('window.dispatchEvent(new PageTransitionEvent("pagehide",{persisted:true}))')
            page.wait_for_function('document.querySelectorAll("video")[1].paused')
            page.evaluate('window.dispatchEvent(new PageTransitionEvent("pageshow",{persisted:true}))')
            page.wait_for_function('!document.querySelectorAll("video")[1].paused')
            assert set(media_requests)=={base+'/video/1.webm',base+'/video/2.webm'}, media_requests
        assert not errors,errors
        print("Requests",media_requests,flush=True)
        page.close()
    browser.close()
print('Feed and Watch lifecycle passed')
