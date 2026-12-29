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
        tone=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=220:duration=50','-f','mp3','pipe:1'])
        img=base64.b64encode(Path('static/riviera.webp').read_bytes()).decode()
        player=PLAYER.replace('<script>',f'<style>body{{margin:0;background:#111 url(data:image/webp;base64,{img}) center 56%/cover no-repeat}}</style><script>')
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
        capture('Menu')
        page.locator('.radio-shortcut:visible').first.tap()
        page.locator('.radio-toggle').tap()
        page.locator('.radio-titlebar button').last.tap()
        capture('Radio')
        print("radio",page.evaluate("window.OrysaRadio.liveState"))
        page.locator('.chat-more').tap()
        page.locator('.together-open:visible').first.tap()
        capture('Together')
        card=page.locator('.together-hub [data-activity=youtube]')
        card.tap()
        capture('YouTube')
        page.locator('.pair-top button').first.tap()
        expect(card).to_be_visible()
        card.evaluate("""e=>{
          e.querySelector('strong').textContent='Відео разом';
          e.querySelector('small').textContent='YouTube або посилання';
        }""")
        capture('ProposedTogether')
        card.tap()
        print(page.locator('.together-hub').inner_text())
        page.locator('.together-hub').evaluate("""d=>{
          for(const t of d.querySelectorAll('.pair-top *')) if(t.textContent==='YouTube удвох'&&!t.children.length)t.textContent='Відео разом';
          const i=d.querySelector('.together-url');
          i.placeholder='YouTube або https://…';
          d.querySelector('.pair-help').textContent='Встав посилання на YouTube або пряме посилання на відео. Після приєднання Марти натисни ▶ для спільного старту.';
        }""")
        capture('ProposedForm')
        page.locator('.together-url').fill('https://youtu.be/OrysaTest01')
        page.locator('.together-invite').tap()
        other.locator('.together-join:visible').first.tap(timeout=14000)
        expect(page.locator('iframe.together-youtube')).to_be_visible()
        capture('Joined')
        page.locator('.together-play:visible').first.tap()
        page.wait_for_timeout(4200)
        capture('Playback')
        print('playback',page.evaluate('window.OrysaRadio.liveState'), errors)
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
