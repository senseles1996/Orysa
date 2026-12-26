"""Personal model and profile integration via local accounts only."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from shutil import which
from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app

def run(port):
    url=f'http://127.0.0.1:{port}'
    user=register(port,'sofia_model')
    folder=os.environ.get('MODEL_SHOTS')
    errors=[]
    def capture(name):
        if folder:
            page.wait_for_timeout(600)
            page.screenshot(path=str(Path(folder) / (name+'.png')))
    with sync_playwright() as pw:
        args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or which('chromium'),args=args)
        page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,
                              locale='uk-UA',service_workers='block',reduced_motion='reduce')
        page.context.add_cookies([{'name':k,'value':v,'url':url} for k,v in user.cookies.items()])
        page.on('pageerror',lambda err: errors.append(str(err)))
        page.on('console',lambda msg: print(msg.text[:280]) if msg.type=='error' else None)
        page.set_default_timeout(30000)
        page.goto(url+'/me')
        capture('owner')
        page.locator("[data-account]").click()
        page.locator('[data-edit-profile]').click()
        page.locator('form[action="/profile/edit"] [name=display_name]').fill('Софія Марчук')
        page.locator('form[action="/profile/edit"] textarea').fill('Створюю власний стиль.')
        page.locator('form[action="/profile/edit"] button[type=submit]').click()
        expect(page.locator('#world-room h1')).to_contain_text('Софія Марчук')
        expect(page.locator('.profile-bio')).to_have_text('Створюю власний стиль.')
        page.get_by_role('tab',name='3D-студія').click()
        expect(page).to_have_url(url+'/profile/sofia_model#studio')
        expect(page.locator('#portrait-editor')).to_be_visible()
        model=page.locator('.pm-figure.live canvas:visible')
        expect(model).to_be_visible(timeout=30000)
        capture('start')
        expect(page.locator('.pm-roster button')).to_have_text([
            'Марта', 'Денис', 'Соломія', 'Максим'])
        expect(page.locator('.pm-scan')).to_be_visible()
        for actor in [15, 17, 16, 25]:
            page.locator(f'.pm-roster [data-value="{actor}"]').tap()
            expect(model).to_have_attribute("data-model", str(actor), timeout=45000)
            page.locator('[data-tab=style]').tap()
            for field, value in [('topStyle',1), ('bottomStyle',3), ('shoeStyle',1), ('hairStyle',3)]:
                page.locator(f'[data-rack="{field}"]').tap()
                option = page.locator(f'[data-key="{field}"][data-value="{value}"]')
                option.tap()
                expect(option).to_have_attribute("aria-pressed","true")
            if actor==16:
                page.locator('[data-rack=set]').tap()
                page.locator('[data-outfit=store]').tap()
                page.locator('[data-set="0"]').tap()
                expect(page.locator('[data-set="0"]')).to_have_attribute('aria-pressed','true')
                page.locator('[data-outfit=use]').tap()
                expect(page.locator('[data-set][aria-pressed=true]')).to_have_count(0)
                page.locator('[data-outfit=clear]').tap()
                expect(page.locator('[data-outfit=use]')).to_have_count(0)
            page.locator('[data-tab=shape]').tap()
            for group, value in enumerate((1,7,11,15,20)):
                page.locator(f'.pm-dots [data-faces="{group}"]').tap()
                expect(page.locator('[data-section=emotions] button')).to_have_count(4)
                option = page.locator(f'[data-key=emotion][data-value="{value}"]')
                option.tap()
                expect(option).to_have_attribute("aria-pressed","true")
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.locator('[data-tab=cast]').tap()
        page.locator('[data-key=model][data-value="16"]').tap()
        expect(model).to_be_visible(timeout=30000)
        page.locator('[data-tab=shape]').tap()
        page.locator('[data-subface=features]').tap()
        page.locator('[data-range=face]').press('End')
        page.locator('[data-range=body]').press('ArrowLeft')
        page.locator('#portrait-editor .pm-touch').press('ArrowLeft')
        page.locator('[data-key=frame][data-value="2"]').tap()
        capture('face')
        page.locator('[data-tab=style]').tap()
        page.locator('[data-rack=topStyle]').tap()
        page.locator('[data-key=tone][data-value="3"]').tap()
        page.locator('[data-key=frame][data-value="1"]').tap()
        capture('style')
        page.get_by_role('tab',name='Профіль',exact=True).click()
        expect(page.locator('#portrait-editor')).to_be_hidden()
        page.get_by_role('tab',name='3D-студія').click()
        expect(page.locator('[data-key=tone][data-value="3"]')).to_have_attribute('aria-pressed','true')
        page.locator('[data-tab=cast]').tap()
        with page.expect_download() as file:
            page.locator('.pm-glb').click()
        download=file.value
        assert download.suggested_filename=='solomiia.glb'
        if folder: download.save_as(Path(folder)/download.suggested_filename)
        import struct, json
        raw=download.path().read_bytes()
        assert raw[:4]==b'glTF' and struct.unpack_from('<I',raw,8)[0]==len(raw)
        data=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
        assert len(data['skins'])==1 and len(data['meshes'])>1
        assert [anim['name'] for anim in data['animations']]==['SolomiiaGreeting']
        page.locator('[data-tab=motion]').tap()
        marker=page.locator('.pm-joints')
        layer=page.locator('.pm-joint-layer')
        expect(marker).to_have_attribute('aria-pressed','false')
        expect(layer).to_have_count(0)
        marker.tap()
        expect(marker).to_have_attribute('aria-pressed','true')
        expect(layer).to_be_in_viewport()
        page.wait_for_function("""() => {
            const c=document.querySelector('.pm-joint-layer');
            return c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(x=>x!==0);
        }""")
        for motion in (14,15,16,18,19,17):
            page.locator('[data-movegroup=dance]' if motion==19 else '[data-movegroup=gestures]').tap()
            button=page.locator(f'[data-key=motion][data-value="{motion}"]')
            button.tap()
            expect(button).to_be_in_viewport()
            expect(button).to_have_attribute('aria-pressed','true')
            expect(marker).to_have_attribute('aria-pressed','true')
            expect(layer).to_be_in_viewport()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        capture('movement')
        page.locator('[data-tab=scene]').tap()
        expect(layer).to_have_count(0)
        page.locator('[data-key=light][data-value="2"]').tap()
        capture('scene')
        for w,h in ((320,568),(1280,820),(390,844)):
            page.set_viewport_size({'width':w,'height':h})
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            capture('size'+str(w))
        with page.expect_response('**/model/save') as write:
            page.locator('.pm-save').click()
        assert write.value.ok
        config = write.value.request.post_data_json["settings"]
        assert (config['model'],config['tone'],config['motion']) == (16,3,17)
        assert config["emotion"] == 20
        assert [config[k] for k in ("hairStyle","topStyle","bottomStyle","shoeStyle")] == [3,1,3,1]
        assert not ({"joints", "showJoints", "markers"} & config.keys())
        page.wait_for_url('**/profile/sofia_model')
        expect(model).to_be_visible(timeout=30000)
        expect(page.locator('.pm-touch')).to_have_attribute('aria-valuenow','-10')
        capture('profile')
        page.locator('.loft-actions a[href="#world-room"]').click()
        expect(page.locator('.pm-set')).to_have_attribute('data-frame','0')
        capture('room')
        page.locator('[data-loft-back]').click()
        visitor=browser.new_page(service_workers='block',reduced_motion='reduce')
        visitor.goto(url+'/profile/sofia_model')
        expect(visitor.locator('.pm-figure.live canvas')).to_be_visible(timeout=20000)
        expect(visitor.locator('.pm-entry,.pm-scan,.pm-audience')).to_have_count(0)
        visitor.close()
        page.get_by_role('tab',name='3D-студія').click()
        expect(page).to_have_url(url+'/profile/sofia_model#studio')
        expect(page.locator('#portrait-editor')).to_be_visible()
        expect(page.locator('[data-key=model][data-value="16"]')).to_have_attribute('aria-pressed','true')
        page.locator('[data-tab=motion]').click()
        expect(marker).to_have_attribute('aria-pressed','false')
        expect(page.locator('[data-key=motion][data-value="17"]')).to_have_attribute('aria-pressed','true')
        page.locator('[data-tab=shape]').click()
        page.locator('[data-subface=features]').click()
        expect(page.locator('[data-range=face]')).to_have_value('10')
        page.locator('.pm-remove').click()
        page.wait_for_url('**/profile/sofia_model')
        expect(page.locator('.pm-figure')).to_have_count(0)
        # A guest draft may come from a tab with the old, longer catalogue.
        page.evaluate("""() => {
          const draft=JSON.parse(document.querySelector('#world-room').dataset.studio);
          draft.model=27;
          draft.angle=40;
          sessionStorage.setItem('orysa:pending-portrait',JSON.stringify(draft));
        }""")
        page.goto(url+'/model#draft')
        expect(page.locator('.pm-roster [aria-pressed=true]')).to_have_text('Денис')
        expect(page.locator('.pm-touch')).to_have_attribute('aria-valuenow','40')
        assert not errors,errors
        browser.close()
        print('Profile, personalization, guest view and restore passed.')

if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        server=social_app.make_server('127.0.0.1',0,str(Path(tmp)/'test.db'))
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
