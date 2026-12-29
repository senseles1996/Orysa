import subprocess, base64
from chat_together import PLAYER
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
    a.post_json("/users/marta/follow")
    b.post_json("/users/andrii/follow")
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
            if True:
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
        page.locator('a.dialog[href="/messages/marta"]').tap()
        page.wait_for_timeout(550)
        if page.locator(".chat-jump:visible").count():
            page.locator(".chat-jump:visible").first.tap()
        else:
            page.locator(".bubble").last.scroll_into_view_if_needed()
        expect(page.locator('.bubble').last).to_be_in_viewport()
        page.wait_for_timeout(600)
        tone=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=220:duration=50','-f','mp3','pipe:1'])
        img=base64.b64encode(Path('static/riviera.webp').read_bytes()).decode()
        player=PLAYER.replace('<script>',f'<style>body{{margin:0;background:#111 url(data:image/webp;base64,{img}) center 22%/cover no-repeat}}</style><script>')
        def intercept(r):
            url=r.request.url
            if url.startswith(base+'/'): return r.continue_()
            if url.startswith('https://www.youtube-nocookie.com/embed/'):
                return r.fulfill(content_type="text/html",body=player)
            if r.request.resource_type=='media':return r.fulfill(content_type='audio/mpeg',body=tone)
            return r.abort()
        for tab in [other,page]:tab.context.route('**/*',intercept)
        def capture(n):
            page.wait_for_timeout(550)
            shot(n)
        page.locator('.chat-more').tap()
        page.locator('.radio-shortcut:visible').first.tap()
        page.locator('.radio-toggle').tap()
        page.locator('.radio-titlebar button').last.tap()
        # Display-only comparison, restricted to the isolated disposable page.
        page.evaluate("""()=>{
          const h=document.querySelector('.conversation-head');
          const contact=h.querySelector('div:not([class])');
          contact.style.setProperty('flex','1 1 0px','important');
          contact.style.minWidth='0';
          h.style.backgroundColor='#14132a';
          h.style.rowGap='0';
          const jump=document.querySelector('.unread-top');
          if(jump)jump.style.setProperty('display','none','important');
        }""")
        page.evaluate(Path('e2e/duo_demo.js').read_text())
        cdp=page.context.new_cdp_session(page)
        def touch(kind,x,y):
            cdp.send("Input.dispatchTouchEvent", {"type":"touch"+kind,"touchPoints":[] if kind=="End" else [{"x":x,"y":y}]})
            page.wait_for_timeout(38)
        def pos(sel):
            b=page.locator(sel).bounding_box()
            return b["x"]+b["width"]/2,b["y"]+b["height"]/2
        def details(name):
            page.evaluate("""()=>{const c=document.querySelector(".conversation"),r=c.getBoundingClientRect();const y=document.querySelector(".message-form").getBoundingClientRect().top-r.top; c.style.maskImage="linear-gradient(black 0,black "+(y-14)+"px,transparent "+(y+15)+"px)";}""")
            print(name,page.locator('.conversation-head').bounding_box(),page.locator('.message-form').bounding_box(),errors)
            shot(name)
        page.wait_for_timeout(600)
        details('Mini')
        x,y=pos('#slide')
        touch("Start",x,y)
        for i in range(1,6): touch("Move",x,y+i*8)
        details('Pull')
        for i in range(6,12): touch("Move",x,y+i*8)
        touch("End",x,y+88)
        page.wait_for_timeout(500)
        details('Open')
        x,y=pos('#fm')
        touch('Start',x,y)
        page.wait_for_timeout(450)
        for i in range(1,9): touch('Move',x-i*14,y)
        details('Drag')
        for i in range(9,14): touch('Move',x-i*14,y)
        touch('End',x-182,y)
        page.wait_for_timeout(550)
        details('Swap')
        x,y=pos('#slide')
        touch("Start",x,y)
        for i in range(1,12):touch("Move",x,y-i*8)
        touch("End",x,y-88)
        page.wait_for_timeout(500)
        details("Fold")
        assert pos('#fm')[0]<pos('#film')[0]
        assert page.locator('#duo').bounding_box()['height']<70
        assert page.evaluate('window.OrysaRadio.liveState')=='playing'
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
