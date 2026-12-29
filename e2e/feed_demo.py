from pathlib import Path
from shutil import which
import tempfile, threading
from playwright.sync_api import sync_playwright
from chat_flow import register,social_app
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/'chat.db'),str(Path(tmp)/'media'))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    port=server.server_port
    base=f'http://127.0.0.1:{port}'
    a=register(port,'andrii_demo')
    browser=pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),args=['--disable-webgl'])
    p=browser.new_page(locale="uk-UA",viewport={"width":390,"height":844},device_scale_factor=3840/844,has_touch=True,is_mobile=True,service_workers='block',color_scheme='dark')
    p.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in a.cookies.items()])
    p.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+'/') else r.abort())
    p.goto(base+'/watch?studio=1')
    p.wait_for_timeout(1300)
    Path('review').mkdir(exist_ok=True)
    p.screenshot(path='review/base.png',scale='css')
    if Path('e2e/feed_overlay.js').exists():
        p.evaluate(Path('e2e/feed_overlay.js').read_text())
        for i,name in enumerate(['Infinity','Overlap','Side','Mini','Controls']):
            p.evaluate('i=>window.showView(i)',i)
            p.wait_for_timeout(500)
            p.screenshot(path='review/'+name+'.png',scale='css')
            p.screenshot(path='review/'+name+'4K.png',scale='device')
    else:
        p.evaluate("""async()=>{let sheet=document.createElement("div");sheet.style.cssText="position:fixed;inset:0;z-index:999999;background:black;display:grid;grid-template-columns:repeat(3,1fr);color:white";document.body.append(sheet);
        for(let n of [15,16,17,18,19,20,21,22,23,24,25,26,27,"sofia-feed","sofia-loft"]){
        let c=document.createElement("div");c.innerHTML='<img style="width:126px;height:130px;object-fit:cover" src="/static/'+(Number(n)?'portrait-'+n:n)+'.webp"><br>'+n;sheet.append(c)}
        }""")
        p.wait_for_timeout(500)
        p.screenshot(path='review/people.png',scale='css')
        p.evaluate("""async()=>{let sheet=document.body.lastElementChild;sheet.innerHTML="";
        for(const v of document.querySelectorAll('.slide video')){let c=document.createElement("div");let copy=v.cloneNode();copy.style.cssText="width:126px;height:213px;object-fit:cover";copy.className="";copy.muted=true;copy.currentTime=1;c.append(copy,v.closest('.slide').id.slice(12));sheet.append(c)}
        }""")
        p.wait_for_timeout(1600)
        p.screenshot(path='review/clips.png',scale='css')
    browser.close()
