from pathlib import Path
from shutil import which
import tempfile, threading
from playwright.sync_api import sync_playwright, expect
from chat_flow import register, social_app

def check(port):
    base=f'http://127.0.0.1:{port}'
    a=register(port,'andrii')
    b=register(port,'marta')
    assert b.post_json('/profile/edit',{'display_name':'Марта','bio':''})[0]==200
    for who, name, msg in [('roman','Роман','Вже в дорозі'),('iryna','Ірина','Скинь фото, будь ласка 💜'),('danylo','Данило','Зіграємо в більярд?'),('sofia','Софія','О котрій зустрічаємось?')]:
        user=register(port,who)
        user.post_json('/profile/edit',{'display_name':name,'bio':''})
        user.post_json('/messages/andrii',{'body':msg})
    def send(user,msg):
        assert user.post_json('/messages/'+('andrii' if user==b else 'marta'),{'body':msg})[0]==201
    send(b,'Ти вже вдома?')
    send(a,'Щойно повернувся. А ти?')
    send(b,'Дивись, який тут вид на море')
    print('Photo status',b.post_multipart('/messages/andrii/attach',fields={'kind':'photo'},file_field='file',filename='sea.webp',file_bytes=Path('static/riviera.webp').read_bytes())[0])
    send(a,'Оце так! Де це?')
    send(b,'У кафе біля старого порту')
    send(b,'Підеш завтра зі мною?')
    send(a,'Так, зустрінемось о сьомій 💜')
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
            page.screenshot(path='review/'+name+'.png',animations='disabled',scale='css')
            if name in ['Chat','React']:
                page.screenshot(path='review/'+name+'4K.png',animations='disabled',scale='device')
        other=browser.new_page(locale='uk-UA',viewport={'width':390,'height':844},has_touch=True,service_workers='block')
        other.context.add_cookies([{'name':k,'value':v,'url':base} for k,v in b.cookies.items()])
        other.goto(base+'/profile/marta')
        with other.expect_file_chooser() as chooser:
            other.locator('.profile-picture').tap()
        chooser.value.set_files(Path('static/sofia-feed.webp').resolve())
        other.locator('.picture-save').tap()
        expect(other.locator('.picture-dialog')).to_be_hidden()
        other.goto(base+'/messages/andrii')
        page.goto(base+'/messages')
        shot('Inbox')
        page.locator('a.dialog[href="/messages/marta"]').tap()
        page.wait_for_timeout(550)
        shot("Unread")
        if page.locator(".chat-jump:visible").count():
            page.locator(".chat-jump:visible").first.tap()
        else:
            page.locator(".bubble").last.scroll_into_view_if_needed()
        expect(page.locator('.bubble').last).to_be_in_viewport()
        page.wait_for_timeout(600)
        shot('Chat')
        msg=page.locator('.bubble > p',has_text='У кафе').first
        print("Conversation ready",page.locator(".chat-photo").count(),flush=True)
        pos=msg.bounding_box()
        session=page.context.new_cdp_session(page)
        session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':pos['x']+25,'y':pos['y']+9}]})
        page.wait_for_timeout(650)
        session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        expect(page.locator('.dm-popover[open]')).to_be_visible()
        page.wait_for_timeout(400)
        shot('React')
        page.keyboard.press('Escape')
        for w,h in [(320,568),(430,932),(844,390)]:
            page.set_viewport_size({'width':w,'height':h})
            page.wait_for_timeout(350)
            shot(str(w))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        other.locator('#reply-box').fill('До зустрічі')
        other.locator('#reply-box').press('Enter')
        expect(page.locator('.bubble > p',has_text='До зустрічі')).to_be_visible()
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
