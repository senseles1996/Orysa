"""Two isolated, consenting browsers. No outside user or real device."""
import json
from pathlib import Path
from shutil import which
import tempfile, threading
from playwright.sync_api import sync_playwright, expect
from chat_flow import register,social_app

def wait(page,expr,timeout=10000):
    for _ in range(timeout//100):
        if page.evaluate(expr):
            return
        page.wait_for_timeout(100)
    raise AssertionError((page.url,expr,page.locator(".duo-note").all_text_contents()))

def test(port):
    base=f"http://127.0.0.1:{port}"
    a,b,c=[register(port,n) for n in ("andrii","marta","other")]
    for user,peer in ((a,"marta"),(b,"andrii")):
        assert user.post_json("/users/"+peer+"/follow")[0]==200
    assert b.post_json("/posts",{"body":"Північне сяйво"})[0]==201
    invite=a.post_json("/messages/marta/together",dict(kind="clip",clip="northern-lights",action="invite",client_id="duo-1"))
    assert invite[0]==201,invite
    state=json.loads(invite[2])["together"]
    pair={k:state[k] for k in ("session","version","id")}
    url="/watch?duo=marta&pair="+str(state["id"])
    assert a.request("GET",url)[0]==403
    assert b.post_json("/messages/andrii/together",dict(pair,action="join"))[0]==200
    assert c.request("GET",url)[0]==403
    assert a.post_json("/messages/marta/together",dict(pair,action="swipe",clip="solar-pulse"))[0]==409
    assert a.post_json("/messages/marta/together",dict(pair,version=2,action="swipe",clip="post:99999999"))[0]==409
    assert a.request("GET",url)[0]==200
    print("Pair access, stale actions and missing clip verified",flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
            args=["--disable-webgl","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        errors=[]
        def make(user,w):
            p=browser.new_page(viewport={"width":w,"height":844},has_touch=True,is_mobile=True,locale="uk-UA",service_workers="block")
            p.set_default_timeout(10000)
            p.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
            p.on("pageerror",lambda e: (errors.append(str(e)),print("PAGE",e,flush=True)))
            return p
        x,y=make(a,390),make(b,360)
        Path("review").mkdir(exist_ok=True)
        try:
            x.goto(base+"/")
            heart=x.locator("[data-like]").first
            expect(heart).to_have_attribute("aria-pressed","false")
            style="e=>getComputedStyle(e.querySelector('[data-like-icon]')).filter"
            assert "grayscale" in heart.evaluate(style)
            heart.evaluate("b=>b.click()")
            expect(heart).to_have_attribute("aria-pressed","true")
            x.wait_for_timeout(700)
            assert "grayscale" not in heart.evaluate(style)
            x.reload()
            expect(heart).to_have_attribute("aria-pressed","true")
            heart.evaluate("b=>b.click()")
            expect(heart).to_have_attribute("aria-pressed","false")
            print("Heart like, unlike and persistence verified",flush=True)
            upload=b.post_multipart("/posts",fields={"body":"Сяйво","image_alt":"Нічне небо"},
                file_field="image",filename="sky.mp4",file_type="video/mp4",
                file_bytes=Path("static/northern-lights.mp4").read_bytes())
            assert upload[0]==201,upload[2][:180]
            for p,peer in ((x,"marta"),(y,"andrii")):
                p.goto(base+"/messages/"+peer)
                p.locator(".together-join").tap()
                p.locator(".view-feed").tap()
                p.wait_for_url("**/watch?duo=*")
            print("Entered through chat on both devices",flush=True)
            for p in (x,y):
                expect(p.locator("#slide-orysa-northern-lights")).to_be_in_viewport(ratio=.8)
                assert p.locator(".duo-bar video").evaluate_all("els=>els.every(x=>!x.srcObject)")
            x.locator(".duo-play").tap()
            for p in (x,y):
                wait(p,"!document.querySelector('#slide-orysa-northern-lights video').paused")
            y.locator(".duo-play").tap()
            wait(x,"document.querySelector('#slide-orysa-northern-lights video').paused")
            for p,other,name in ((x,y,"lunar-passage"),(y,x,"northern-lights")):
                p.locator("#slide-orysa-"+name).evaluate("s=>s.scrollIntoView({behavior:'instant'})")
                expect(other.locator("#slide-orysa-"+name)).to_be_in_viewport(ratio=.8)
                p.wait_for_timeout(500)
            print("Bidirectional shared scroll and play/pause verified",flush=True)
            post=x.locator(".slide:has([data-like])").first
            post.evaluate("s=>s.scrollIntoView({behavior:'instant'})")
            expect(y.locator(".slide:has([data-like])").first).to_be_in_viewport(ratio=.8)
            for p in (x,y):
                wait(p,"Array.from(document.querySelectorAll('.slide:has([data-like]) video')).some(v=>v.videoWidth>0&&!v.paused&&v.currentTime>.2)")
            print("MP4 decoding on both devices verified",flush=True)
            post.locator("[data-like]").tap()
            expect(post.locator("[data-like]")).to_have_attribute("aria-pressed","true")
            x.wait_for_timeout(700)
            x.screenshot(path="review/post.png")
            video=post.locator("video")
            x.locator(".duo-sound").tap()
            assert video.evaluate("v=>!v.muted && v.volume===1")
            x.evaluate("document.dispatchEvent(new Event('orysa:radio-play'))")
            assert video.evaluate("v=>v.muted")
            x.locator(".duo-sound").tap()
            x.locator(".duo-cam").tap()
            expect(y.locator(".duo-note")).to_contain_text("Запрошення",timeout=18000)
            assert y.locator(".duo-self").evaluate("v=>!v.srcObject")
            y.locator(".duo-cam").tap()
            for p in (x,y):
                wait(p,"document.querySelector('.duo-remote').videoWidth>0",timeout=22000)
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert video.evaluate("v=>v.muted")
            x.locator(".duo-sound").tap()
            assert video.evaluate("v=>!v.muted && v.volume<.25")
            assert y.locator(".slide:has([data-like]) video").first.evaluate("v=>v.muted")
            x.screenshot(path="review/pair.png")
            x.locator(".duo-mic").tap()
            assert x.locator(".duo-self").evaluate("v=>!v.srcObject.getAudioTracks()[0].enabled")
            x.locator(".duo-cam").tap()
            for p in (x,y):
                wait(p,"!document.querySelector('.duo-self').srcObject")
            assert video.evaluate("v=>v.muted")
            print("Local sound priority verified",flush=True)
            print("Opt-in WebRTC with fake cameras, microphone and hangup verified",flush=True)
            x.locator(".duo-exit").tap()
            y.wait_for_url("**/messages/andrii")
            assert a.request("GET",url)[0]==403
            b.post_json("/live/start",{"title":"Test"})
            x.goto(base+"/live/marta")
            x.locator(".live-react-bar .pulse-live").evaluate("b=>b.click()")
            expect(x.locator(".live-floater.pulse-live")).to_be_visible()
            expect(x.locator(".live-floater.pulse-live")).to_have_count(0)
            print("Live heart and cleanup verified",flush=True)
            assert not errors,errors
        finally:
            for name,p in (("a",x),("b",y)):
                print(name,p.url,flush=True)
                p.screenshot(path="review/"+name+".png")
            browser.close()

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/"db"),str(Path(tmp)/"media"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:test(server.server_port)
        finally:server.shutdown();server.server_close()
