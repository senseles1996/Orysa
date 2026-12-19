"""On-device scan, owner-only texture, animation export and erasure."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest.mock import patch
from shutil import which
import json
from io import BytesIO
from PIL import Image
import os
import struct
import subprocess

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app

def scan_recovery(page, sample, folder):
    """Cancel a stalled model download, time out a second, then allow a real scan."""
    blocked = []
    failures = []
    modal = page.locator("dialog.pm-scanner")
    pattern = "**/face_landmarker.task*"

    release = Event()
    serve = social_app.SocialHandler.serve_static

    def hold(handler, name):
        if name.endswith("face_landmarker.task"):
            blocked.append(name)
            release.wait(60)
            handler.close_connection = True
            return
        return serve(handler, name)

    def rejected(request):
        if "face_landmarker.task" in request.url:
            failures.append(request.url)

    def capture(name):
        if folder:
            page.screenshot(path=str(Path(folder) / (name + ".png")))

    def start():
        page.locator(".pm-scan").click()
        modal.locator(".scan-own").check()
        with page.expect_request(pattern):
            modal.locator(".scan-file").set_input_files(sample)
        expect(modal.locator(".pm-pick")).to_have_text("Скасувати")

    page.on("requestfailed", rejected)
    try:
        with patch.object(social_app.SocialHandler, "serve_static", hold):
            start()
            modal.locator(".pm-pick").click()
            expect(modal).to_have_count(0)
            start()
            expect(modal.locator(".scan-own")).to_be_enabled(timeout=40000)
            expect(modal.locator("output")).to_contain_text("Спробуйте")
            expect(modal.locator(".pm-pick")).to_be_enabled()
            assert len(blocked) == 2 and len(failures) == 2, (len(blocked), failures)
            assert not page.locator('[data-local-face=true]').count()
            capture("scan-recovery")
    finally:
        release.set()
        page.remove_listener("requestfailed", rejected)
    modal.locator(".scan-close button").click()
    expect(modal).to_have_count(0)
    print("Cancelled and timed-out scans released model downloads", flush=True)


def check(port):
    url=f'http://127.0.0.1:{port}'
    owner=register(port,'atelier')
    folder=os.getenv('MODEL_SHOTS')
    root=Path(__file__).resolve().parents[1]
    with sync_playwright() as pw:
        args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'] if os.getenv('MODEL_GPU') else ['--disable-webgl']
        browser=pw.chromium.launch(executable_path=which("chromium"),args=args)
        page=browser.new_page(viewport={"width":390,"height":844},locale="uk-UA",has_touch=True,
                              is_mobile=True,service_workers="block")
        page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in owner.cookies.items()])
        errors,writes,external=[],[],[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda msg:print('LOG',msg.text[:166],flush=True) if msg.type=='error' else None)
        page.on('request',lambda req: writes.append(req) if req.method!='GET' else None)
        page.on('request',lambda req:external.append(req.url) if req.url.startswith("http") and not req.url.startswith(url+"/") else None)
        page.set_default_timeout(24000)
        def shot(name):
            if folder:page.screenshot(path=str(Path(folder)/(name+'.png')))
        def ready():
            expect(page.locator('#portrait-editor .pm-figure.live canvas:visible')).to_be_visible(timeout=30000)
        target=int(os.getenv("SCAN_LOOK","11"))
        def export(name,index=3):
            page.locator('.pm-tabs [data-tab=style]').click()
            with page.expect_download() as dl:
                page.locator('.pm-glb').click()
            raw=dl.value.path().read_bytes()
            model=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
            assert len(model["skins"][0]["joints"])==60
            assert len([n for n in model["nodes"] if any(k in n['name'] for k in ('Thumb','Index','Middle','Ring','Pinky'))])==30
            assert model['animations'][-1]['name']==name+str(index)
            if index>7:assert 'CC BY 4.0' in model['asset']['copyright']
            if folder:dl.value.save_as(Path(folder)/(name+str(index)+'.glb'))
        def scan(file):
            page.locator('.pm-scan').click()
            modal=page.locator('dialog.pm-scanner')
            expect(modal.locator('.pm-pick')).to_be_disabled()
            modal.locator('.scan-own').check()
            if not modal.locator('.scan-remember').is_checked():
                modal.locator('.scan-remember').check()
            shot('scan-dialog')
            modal.locator('.scan-file').set_input_files(file if isinstance(file,dict) else str(root/'static'/file))
            page.wait_for_function("""()=>!document.querySelector('.pm-scanner[open]')||
                !document.querySelector('.scan-own').disabled""",timeout=85000)
            if modal.count() and modal.is_visible():
                raise AssertionError(modal.locator('output').text_content())
            expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','true')
            page.wait_for_timeout(800)
            shot('scan-'+('photo' if file['mimeType'].startswith('image') else 'video'))
        page.goto(url+'/me?tab=studio&look=3')
        ready()
        assert not page.locator('.loft-actions a[href="/avatar"]').count()
        page.locator('.pm-tabs [data-tab=motion]').click()
        page.locator('[data-key=motion][data-value="6"]').click()
        page.wait_for_timeout(1450)
        shot('wave')
        export('Wave')
        page.locator('.pm-tabs [data-tab=cast]').click()
        print('Wave export OK',flush=True)
        writes.clear()
        # A straight-on, synthetic portrait from the existing Mila atlas.
        data=(root/'static/models/runway-0.glb').read_bytes()
        length=struct.unpack_from('<I',data,12)[0]
        glb=json.loads(data[20:20+length])
        mesh=next(n['mesh'] for n in glb['nodes'] if n['name']=='Look1')
        mat=glb['meshes'][mesh]['primitives'][0]['material']
        index=glb['materials'][mat]['pbrMetallicRoughness']['baseColorTexture']['index']
        image=glb['images'][glb['textures'][index]['source']]
        view=glb['bufferViews'][image['bufferView']]
        start=28+length+view.get('byteOffset',0)
        portrait=Image.open(BytesIO(data[start:start+view['byteLength']]))
        buf=BytesIO()
        portrait.crop((5,1650,515,2160)).save(buf,format='PNG')
        sample_png = dict(name='sample.png', mimeType='image/png', buffer=buf.getvalue())
        scan_recovery(page, sample_png, folder)
        scan(sample_png)
        assert not writes
        print('Photo OK',flush=True)
        # Exercise real demuxing and tracking on a front-facing test clip.
        with TemporaryDirectory() as folder_video:
            path=Path(folder_video)/'test.webm'
            sample=path.with_suffix('.png')
            sample.write_bytes(buf.getvalue())
            subprocess.run(['ffmpeg','-loglevel','error','-loop','1','-framerate','12',
                '-i',str(sample),'-t','2','-vf','rotate=0.14*sin(3*t)','-threads','2',
                '-c:v','libvpx-vp9','-pix_fmt','yuv420p',str(path)],check=True)
            scan(dict(name=path.name,mimeType='video/webm',buffer=path.read_bytes()))
        print('Video OK',flush=True)
        assert not writes
        export('Gesture')
        assert not writes
        page.locator(f'.pm-outfits [data-value="{target}"]').click()
        ready()
        expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','true')
        export('Gesture',target)
        shot('wardrobe')
        page.locator('[data-key=frame][data-value="2"]').click()
        page.wait_for_timeout(1000)
        shot('retarget')
        page.locator('.pm-save').click()
        page.wait_for_url(url+'/profile/atelier')
        expect(page.locator('.pm-figure.live canvas:visible')).to_be_visible(timeout=35000)
        assert len(writes)==1 and writes[0].url==url+'/model/save'
        cfg=writes[0].post_data_json['settings']
        assert cfg['model']==target and max(cfg['gesture'])>10
        assert len(cfg['features'])==8 and len(cfg['gesture'])==96 and len(cfg['emotes'])==144
        assert max(cfg['emotes'])>10 and len(writes[0].post_data)<2300
        assert not external,external
        shot('personal')
        page.locator('#pm-studio-tab').click()
        ready()
        expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','true')
        guest=browser.new_page(locale='uk-UA',service_workers='block')
        guest.goto(url+'/profile/atelier')
        expect(guest.locator('.pm-figure.live canvas')).to_be_visible(timeout=35000)
        assert not guest.locator('[data-scan],.pm-scan,[data-studio]').count()
        guest.close()
        page.locator('.pm-scan').click()
        page.locator('.pm-forget').click()
        expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','false')
        page.locator('.pm-save').click()
        page.wait_for_url(url+'/profile/atelier')
        assert not json.loads(page.locator('#world-room').get_attribute('data-portrait')).get('features')
        assert page.evaluate("""()=>new Promise(resolve=>{
           const req=indexedDB.open('orysa-portraits',1);
           req.onsuccess=()=>{const count=req.result.transaction('faces').objectStore('faces').count();
            count.onsuccess=()=>resolve(count.result);};
        })""")==0
        assert not errors,errors
        browser.close()
        print('Consent, local texture, photo/video, 60-joint GLB, profile privacy and erasure OK')

if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"))
        Thread(target=server.serve_forever,daemon=True).start()
        try:check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
