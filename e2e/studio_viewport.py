"""Regression for the fullscreen studio, public profile, and panoramic room."""
from io import BytesIO
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread

from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app
import model_studio


def check(port):
    url=f"http://127.0.0.1:{port}"
    user=register(port,"iris_demo")
    settings=dict(model_studio.DEFAULT,active=1,model=8,frame=0)
    assert user.post_json("/model/save",{"settings":settings,"revision":0})[0]==200
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which('chromium'),args=['--disable-webgl'])
        page=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,
                              locale="uk-UA",service_workers="block",reduced_motion="reduce")
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in user.cookies.items()])
        page.goto(url+'/me?tab=studio&look=8')
        expect(page.locator('#portrait-editor .pm-figure.live canvas')).to_be_visible(timeout=30000)

        def edges(selector,whole):
            page.evaluate('()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))')
            if whole:
                page.wait_for_function('''s=>{
                  const box=document.querySelector(s).getBoundingClientRect();
                  return Math.abs(box.height-innerHeight)<1 && Math.abs(box.width-innerWidth)<1;
                }''',arg=selector,timeout=4500)
            w,h=page.viewport_size["width"],page.viewport_size["height"]
            box=page.locator(selector).bounding_box()
            assert abs(box["x"])<=1 and abs(box["width"]-w)<=1,box
            if whole:assert abs(box["y"])<=1 and abs(box["height"]-h)<=1,box
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            screen=Image.open(BytesIO(page.screenshot())).convert('L')
            # A letterbox or pillarbox touching any edge fails the test.
            for bounds in [(0,0,w,3),(0,h-3,w,h),(0,0,3,h),(w-3,0,w,h)]:
                assert ImageStat.Stat(screen.crop(bounds)).mean[0]>15,(w,h,bounds)

        stage='#portrait-editor .pm-set'
        focus=page.locator('.pm-expand')
        for w,h in [(320,568),(390,844),(844,390),(768,1024),(1440,900)]:
            page.set_viewport_size(dict(width=w,height=h))
            edges(stage,True)
            focus.click()
            expect(focus).to_have_attribute("aria-pressed","true")
            expect(page.locator('.pm-panel')).to_be_hidden()
            edges(stage,True)
            page.locator('#portrait-editor .pm-touch').press('ArrowRight')
            page.locator('[data-key=frame][data-value="2"]').click()
            edges(stage,True)
            page.keyboard.press('Escape')
            expect(page.locator('.pm-panel')).to_be_visible()
            page.locator('[data-key=frame][data-value="0"]').click()
            print("Viewport OK",w,h,flush=True)
        page.locator('#pm-profile-tab').click()
        expect(page.locator('#world-room .pm-figure.live canvas')).to_be_visible(timeout=30000)
        edges('#world-room .loft-hero',False)
        page.locator('.loft-actions [href="#world-room"]').click()
        expect(page.locator('body.in-loft #world-room.pm-active')).to_be_visible(timeout=10000)
        edges('#world-room .loft-hero',True)
        page.set_viewport_size(dict(width=390,height=844))
        edges('#world-room .loft-hero',True)
        assert not errors,errors
        browser.close()
        print("Profile and room OK")


if __name__=='__main__':
    with TemporaryDirectory() as folder:
        server=social_app.make_server("127.0.0.1",0,str(Path(folder)/"viewport.db"))
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
