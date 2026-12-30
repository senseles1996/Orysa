"""Record the actual mobile companion UI with disposable local state only."""
import base64
import tempfile
import threading
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app

def run(port):
    base=f'http://127.0.0.1:{port}'
    user=register(port,'chalet_demo')
    output=Path('chalet-record')
    output.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which('google-chrome') or which('chromium'),
                                   args=['--disable-webgl','--hide-scrollbars'])
        p=browser.new_page(viewport={'width':414,'height':896},device_scale_factor=2,locale='uk-UA',
                           is_mobile=True,has_touch=True,service_workers='block')
        p.context.add_cookies([{'name':k,'value':v,'url':base} for k,v in user.cookies.items()])
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('response',lambda r:print(r.status,r.url,flush=True) if r.status>=400 and 'chalet' in r.url else None)
        dlg=p.locator('dialog.miso')
        room=dlg.locator('.ch-room')
        dock=room.locator('.ch-key')
        def ready():
            expect(dlg).not_to_have_attribute('aria-busy','true')
        def pick(key):
            ready()
            dlg.locator('.pet-picker').tap()
            ready()
            dlg.locator('[data-companion="'+key+'"].pet-friend').tap()
            expect(room).to_have_attribute('data-pet',key)
            ready()
            p.wait_for_timeout(480)
            if not (output/(key+'.png')).exists():p.screenshot(path=output/(key+'.png'))
        def toss(dx,dy):
            ready()
            ball=room.locator('.ch-toy')
            b=ball.bounding_box()
            x,y=b['x']+b['width']/2,b['y']+b['height']/2
            p.mouse.move(x,y)
            p.mouse.down()
            p.mouse.move(x+dx,y+dy,steps=9)
            p.mouse.up()
            expect(dlg.locator(".ch-room.ch-flight")).to_have_count(0,timeout=9000)
            ready()
            p.wait_for_timeout(350)
        try:
            p.goto(base+'/me?tab=world&pet=miso',wait_until='domcontentloaded')
            expect(room).to_be_visible(timeout=25000)
            ready()
            p.evaluate("""async()=>await Promise.all(['room','icons','dachshund','miso'].map(async k=>{
                let i=new Image();i.src='/static/chalet-'+k+'.webp';await i.decode()
            }))""")
            dlg.locator('.pet-picker').tap()
            ready()
            p.wait_for_timeout(700)
            p.screenshot(path=output/'picker.png')
            dlg.locator('.pet-picker').tap()
            pick('dachshund')
            session=p.context.new_cdp_session(p)
            stamps=[]
            def frame(e):
                session.send('Page.screencastFrameAck',{'sessionId':e['sessionId']})
                (output/f'{len(stamps):05}.jpg').write_bytes(base64.b64decode(e['data']))
                stamps.append(e['metadata']['timestamp'])
            session.on('Page.screencastFrame',frame)
            session.send('Page.startScreencast',{'format':'jpeg','quality':89,'maxWidth':828,'maxHeight':1792,'everyNthFrame':1})
            p.wait_for_timeout(1300)
            room.locator('.ch-actor').tap()
            p.wait_for_timeout(1000)
            for dx in (36,-55,10):
                toss(dx,-85)
            dock.first.tap()
            p.wait_for_timeout(600)
            toss(-24,-63)
            dock.nth(2).tap()
            ready()
            expect(room).to_have_attribute('data-pose','sleep')
            p.wait_for_timeout(1500)
            dock.nth(2).tap()
            ready()
            expect(room).to_have_attribute('data-pose','ready')
            p.wait_for_timeout(680)
            pick('miso')
            toss(-35,-78)
            dock.nth(2).tap()
            ready()
            expect(room).to_have_attribute('data-pose','sleep')
            p.wait_for_timeout(950)
            p.screenshot(path=output/'sleep.png')
            p.wait_for_timeout(1000)
            session.send('Page.stopScreencast')
            assert len(stamps)>50,len(stamps)
            with (output/'frames.txt').open('w') as f:
                for i,stamp in enumerate(stamps):
                    duration=stamps[i+1]-stamp if i+1<len(stamps) else .5
                    f.write(f"file '{i:05}.jpg'\nduration {max(.001,duration):.5f}\n")
            print('Captured',len(stamps),'frames',stamps[-1]-stamps[0],flush=True)
            pick('dachshund')
            pick('miso')
            expect(room).to_have_attribute('data-pose','sleep')
            expect(dock.first).to_be_disabled()
            dock.nth(2).tap()
            ready()
            expect(room).to_have_attribute('data-pose','ready')
            for width,height in [(320,568),(430,932),(915,412)]:
                p.set_viewport_size({'width':width,'height':height})
                for key in dock.all():
                    expect(key).to_be_in_viewport(ratio=.98)
                assert room.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
            room.locator('.ch-more').tap()
            expect(dlg.locator('.miso-field')).to_be_visible()
            assert not errors,errors
        finally:
            print(errors,flush=True)
            p.screenshot(path=output/'last.png')
            browser.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        server=social_app.make_server('127.0.0.1',0,tmp+'/test.db')
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
