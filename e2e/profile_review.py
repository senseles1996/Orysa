from pathlib import Path
from shutil import which
import tempfile, threading
from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app

def check(port):
    base=f'http://127.0.0.1:{port}'
    a=register(port,'andrii')
    assert a.post_json('/profile/edit',{'display_name':'Andrii','bio':'Міста, подорожі й трохи 3D'})[0]==200
    for name in ['sofia-feed','dressing','penthouse','world-loft','miso','riviera']:
        photo=Path('static/'+name+'.webp')
        if photo.is_file():
            print(name,a.post_multipart('/posts',fields={'body':name,'audience':'public'},file_field='image',filename='photo.webp',file_bytes=photo.read_bytes())[0])
    Path('review').mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which('google-chrome') or which('chromium'),args=['--disable-webgl'])
        page=browser.new_page(locale='uk-UA',viewport={'width':390,'height':844},device_scale_factor=3840/844,has_touch=True,is_mobile=True,service_workers='block',color_scheme='dark')
        page.set_default_timeout(8000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.context.add_cookies([{'name':k,'value':v,'url':base} for k,v in a.cookies.items()])
        def shot(name):
            page.evaluate('document.fonts.ready.then(()=>true)')
            page.screenshot(path='review/'+name+'.png',animations='disabled',timeout=15000,scale='device' if name=='Profile' else 'css')
        page.goto(base+'/profile/andrii')
        shot('EmptyAvatar')
        with page.expect_file_chooser() as chooser:
            page.locator('.profile-picture').tap()
        chooser.value.set_files(Path('static/sofia-feed.webp').resolve())
        page.locator('.picture-save').tap()
        page.wait_for_function("!document.querySelector('.picture-dialog').open || !document.querySelector('.picture-save').disabled")
        print(page.locator(".picture-status").text_content())
        expect(page.locator('.picture-dialog')).to_be_hidden()
        page.reload()
        page.locator('.loft-world-portrait').evaluate('img=>img.decode()')
        shot('Profile')
        for width,height in [(320,568),(430,932),(844,390)]:
            page.set_viewport_size({'width':width,'height':height})
            shot(str(width))
            print(width,page.evaluate("""() => [".loft-hero",".loft-idbar",".loft-filters",".bottom-nav"].map(s=>[s,document.querySelector(s).getBoundingClientRect().bottom])"""))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert page.evaluate("""() => {
              const rect=s=>document.querySelector(s).getBoundingClientRect()
              return rect('.profile-picture').right<=rect('.loft-idcopy').left &&
              rect('.loft-idcopy').right<=rect('.loft-actions').left+1 &&
              rect('.loft-filters').bottom<=rect('.bottom-nav').top+1
            }""")
        page.set_viewport_size({'width':390,'height':844})
        page.locator('#pm-studio-tab').click()
        expect(page.locator('#portrait-editor')).to_be_visible()
        page.locator('#pm-profile-tab').click()
        page.locator('.loft-choose').click()
        expect(page.locator('.profile-wardrobe')).to_be_visible()
        assert not errors,errors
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
