"""On-device scan, owner-only texture, animation export and erasure."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from shutil import which
import json
from io import BytesIO
from PIL import Image
import os
import struct
import subprocess

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app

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
        def export(name,index=3,suffix=''):
            page.locator('.pm-tabs [data-tab=style]').click()
            with page.expect_download() as dl:
                page.locator('.pm-glb').click()
            raw=dl.value.path().read_bytes()
            length=struct.unpack_from('<I',raw,12)[0]
            model=json.loads(raw[20:20+length])
            assert len(model["skins"][0]["joints"])==60
            assert len([n for n in model["nodes"] if any(k in n['name'] for k in ('Thumb','Index','Middle','Ring','Pinky'))])==30
            assert model['animations'][-1]['name']==name+str(index)
            if index>7:assert 'CC BY 4.0' in model['asset']['copyright']
            if folder:dl.value.save_as(Path(folder)/(name+str(index)+suffix+'.glb'))
            view=model['bufferViews'][model['images'][0]['bufferView']]
            start=28+length+view.get('byteOffset',0)
            return raw[start:start+view['byteLength']]
        def scan(file):
            page.locator('.pm-scan').click()
            modal=page.locator('dialog.pm-scanner')
            if modal.locator('.pm-replace').count():
                modal.locator('.pm-replace').click()
            expect(modal.locator('.scan-remember')).not_to_be_checked()
            expect(modal.locator('.pm-pick')).to_be_disabled()
            modal.locator('.scan-own').check()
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
        check_storage(page)
        assert not page.locator('.loft-actions a[href="/avatar"]').count()
        page.locator('.pm-tabs [data-tab=motion]').click()
        page.locator('[data-key=motion][data-value="6"]').click()
        page.wait_for_timeout(1450)
        shot('wave')
        original=export('Wave')
        expect(page.locator('.pm-audience')).to_be_hidden()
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
        scan(dict(name='sample.png',mimeType='image/png',buffer=buf.getvalue()))
        assert not writes
        print('Photo OK',flush=True)
        # Reset while refitting to the saved look. Its model number already
        # matches the draft, but the in-flight portrait must still be retired.
        saved=page.eval_on_selector('#portrait-editor','e=>JSON.parse(e.dataset.settings).model')
        if saved!=3:
            page.evaluate("""()=>{
                const copy=window.createImageBitmap;
                window.createImageBitmap=async function(source,...args){
                    const bitmap=await copy.call(window,source,...args);
                    if(source instanceof HTMLCanvasElement){
                        window.createImageBitmap=copy;
                        await new Promise(done=>{window.finishRefit=done});
                    }
                    return bitmap;
                };
            }""")
            page.locator('.pm-tabs [data-tab=cast]').click()
            page.locator(f'.pm-roster [data-value="{saved}"]').click()
            page.wait_for_function('()=>!!window.finishRefit')
            page.locator('.pm-reset').click()
            page.evaluate('()=>{window.finishRefit();delete window.finishRefit}')
            ready()
            expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','false')
            expect(page.locator('.pm-audience')).to_be_hidden()
            page.locator('.pm-roster [data-value="3"]').click()
            ready()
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
        mine=page.locator('.pm-audience [data-view="local"]')
        guest_view=page.locator('.pm-audience [data-view="guest"]')
        expect(mine).to_have_attribute('aria-pressed','true')
        private_texture=export('Gesture')
        assert private_texture!=original
        guest_view.click()
        expect(guest_view).to_have_attribute('aria-pressed','true')
        expect(page.locator('.pm-glb')).to_have_text('GLB без фото')
        public_texture=export('Gesture',suffix='-visitor')
        assert public_texture==original
        assert not writes
        page.locator(f'.pm-outfits [data-value="{target}"]').click()
        ready()
        expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','true')
        expect(guest_view).to_have_attribute('aria-pressed','true')
        public_texture=export('Gesture',target,suffix='-visitor')
        mine.click()
        expect(page.locator('.pm-glb')).to_have_text('GLB з фото')
        private_texture=export('Gesture',target)
        assert private_texture!=public_texture
        shot('wardrobe')
        page.locator('[data-key=frame][data-value="2"]').click()
        page.wait_for_timeout(1000)
        shot('retarget')
        guest_view.click()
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
        assert not guest.locator('[data-scan],.pm-scan,[data-studio],.pm-audience').count()
        # Bring a guest outfit back to an account with both features and emotes.
        guest.goto(url+'/model?look=7')
        guest.locator('.pm-tabs [data-tab=style]').click()
        guest.locator('[data-key=tone][data-value="3"]').click()
        guest.locator('.pm-save').click()
        guest.wait_for_url(url+'/login#model')
        guest.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in owner.cookies.items()])
        guest.goto(url+'/model#draft')
        expect(guest.locator('[data-key=model][data-value="7"]')).to_have_attribute('aria-pressed','true')
        guest.locator('.pm-tabs [data-tab=style]').click()
        expect(guest.locator('[data-key=tone][data-value="3"]')).to_have_attribute('aria-pressed','true')
        assert guest.evaluate("sessionStorage.getItem('orysa:pending-portrait')") is None
        guest.close()
        expect(mine).to_have_attribute('aria-pressed','true')
        page.locator('.pm-scan').click()
        keep=page.locator('.scan-keep')
        expect(keep).to_be_checked()
        keep.uncheck()
        page.locator('.pm-done').click()
        page.locator('.pm-scan').click()
        expect(keep).not_to_be_checked()
        page.locator('.pm-replace').click()
        expect(page.locator('.scan-remember')).not_to_be_checked()
        page.locator('.scan-remember').check()
        page.locator('.scan-close button').click()
        page.locator('.pm-scan').click()
        expect(keep).not_to_be_checked()
        page.locator('.pm-done').click()
        # Removing only the local image must leave the public animation intact.
        with page.expect_response('**/model/save') as saved_profile:
            page.locator('.pm-save').click()
        assert saved_profile.value.ok
        page.wait_for_url(url+'/profile/atelier')
        expect(page.locator('#world-room')).to_have_attribute('data-revision','2')
        assert json.loads(page.locator('#world-room').get_attribute('data-portrait'))==cfg
        page.locator('#pm-studio-tab').click()
        ready()
        expect(page.locator('.pm-audience')).to_be_hidden()
        expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','false')
        page.locator('.pm-scan').click()
        page.locator('.pm-forget').click()
        expect(page.locator('#portrait-editor')).to_have_attribute('data-local-face','false')
        expect(page.locator('.pm-audience')).to_be_hidden()
        with page.expect_response('**/model/save') as saved_profile:
            page.locator('.pm-save').click()
        assert saved_profile.value.ok
        page.wait_for_url(url+'/profile/atelier')
        expect(page.locator('#world-room')).to_have_attribute('data-revision','3')
        assert not json.loads(page.locator('#world-room').get_attribute('data-portrait')).get('features')
        assert page.evaluate("""()=>new Promise((resolve,reject)=>{
           const req=indexedDB.open('orysa-portraits');
           req.onerror=()=>reject(req.error);
           req.onsuccess=()=>{
             const count=req.result.transaction('faces').objectStore('faces').count();
             count.onsuccess=()=>{req.result.close();resolve(count.result);};
           };
        })""")==0
        assert not errors,errors
        browser.close()
        print('Consent, local texture, photo/video, 60-joint GLB, profile privacy and erasure OK')


def check_storage(page):
    """Synthetic legacy record in this isolated browser context, before its first scan."""
    result=page.evaluate("""async()=>{
        const owner='migration-test';
        const old={blob:new Blob(['old'])}, fresh={blob:new Blob(['new'])};
        const db=await new Promise((resolve,reject)=>{
            const req=indexedDB.open('orysa-portraits',1);
            req.onupgradeneeded=()=>req.result.createObjectStore('faces');
            req.onsuccess=()=>resolve(req.result);
            req.onerror=()=>reject(req.error);
        });
        await new Promise((resolve,reject)=>{
            const tx=db.transaction('faces','readwrite');
            tx.objectStore('faces').put({revision:3,patch:old},owner);
            tx.oncomplete=resolve;
            tx.onabort=()=>reject(tx.error);
        });
        db.close();
        const {loadFace,saveFace}=await import(versioned('/static/portrait-scan.js'));
        const read=async n=>(await loadFace(owner,n))?.blob.text()??null;
        const migrated=await read(3);
        await saveFace(owner,4,null,{preserve:true});
        const carried=await read(4);
        await saveFace(owner,6,fresh);
        await saveFace(owner,5,null);
        const newer=await read(6);
        const other=await loadFace('different-owner',6);
        await saveFace(owner,8,null);
        await saveFace(owner,7,old);
        const late=await read(7);
        await saveFace(owner,9,fresh);
        await saveFace(owner,11,null,{preserve:true});
        return [migrated,carried,newer,other,late,await read(11)];
    }""")
    assert result==['old','old','new',None,None,None],result


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"))
        Thread(target=server.serve_forever,daemon=True).start()
        try:check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
