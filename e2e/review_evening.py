from pathlib import Path
from shutil import which
import tempfile, threading
from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app

def check(port):
    base=f'http://127.0.0.1:{port}'
    a=register(port,'andrii')
    for who,body in [('olena','До зустрічі!'),('taras','Уже в дорозі'),('marta','Як твій день? 💜')]:
        b=register(port,who)
        assert b.post_json('/messages/andrii',{'body':body})[0]==201
    photo=Path('static/riviera.webp')
    assert a.post_multipart('/posts',fields={'body':'Вечір на узбережжі 💜','audience':'public'},file_field='image',filename='sea.webp',file_bytes=photo.read_bytes())[0]==201
    Path('review').mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which('google-chrome') or which('chromium'))
        page=browser.new_page(locale='uk-UA',viewport={'width':390,'height':844},device_scale_factor=3840/844,has_touch=True,is_mobile=True,service_workers='block',color_scheme='dark')
        page.set_default_timeout(30000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.context.add_cookies([{'name':k,'value':v,'url':base} for k,v in a.cookies.items()])
        def shot(name):
            page.evaluate('document.fonts.ready.then(()=>true)')
            page.screenshot(path='review/'+name+'.png',animations='disabled',timeout=15000)
        for route,name in [('/','Feed'),('/messages','Chats'),('/profile/andrii','Profile')]:
            page.goto(base+route)
            page.locator('.fluid-plus').wait_for()
            shot(name)
        page.locator('.fluid-plus').click()
        expect(page.locator('#fluid-create a[href="/studio"]')).to_be_visible()
        shot('Create')
        page.locator('[data-create=post]').click()
        panel=page.locator('#profile-publish')
        panel.locator('textarea[name=body]').fill('Вечір на узбережжі 💜')
        panel.locator('[name=image]').set_input_files(str(photo))
        panel.locator('.attachment-preview img').wait_for()
        panel.locator('header strong').focus()
        shot('Post')
        for width in [320,390,430]:
            page.set_viewport_size({'width':width,'height':740})
            assert panel.evaluate('d=>d.scrollWidth<=d.clientWidth+1')
        panel.locator('header button').click()
        page.set_viewport_size({'width':390,'height':844})
        page.goto(base+'/profile/andrii?room=aura#world-room')
        expect(page.locator('.aura-choice')).to_have_attribute('aria-pressed','true')
        page.locator('.aura-furniture img').evaluate('img=>img.decode()')
        page.wait_for_function("document.querySelector('.aura-active') !== null")
        page.get_by_text('Завантаження 3D…',exact=True).first.wait_for(state='hidden',timeout=45000)
        shot('Aura')
        page.locator('.aura-inspect').click(timeout=40000)
        lamp=page.locator('.aura-detail .aura-lamp')
        lamp.click()
        expect(lamp).to_have_attribute('aria-pressed','false')
        lamp.click()
        expect(lamp).to_have_attribute('aria-pressed','true')
        print('Captured six mobile views',errors)
        assert not errors
        browser.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        server=social_app.make_server('127.0.0.1',0,str(Path(tmp)/'test.db'))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
