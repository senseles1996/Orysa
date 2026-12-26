"""Exercise local motion capture from the public synthetic campaign clip."""
import json
import os
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "gesture_owner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                is_mobile=True, locale="uk-UA", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors, writes = [], []
        page.on("response",lambda r: print("WASM",r.status,r.url.split("/")[-1]) if ".wasm" in r.url else None)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda r: writes.append(r.url) if r.method != "GET" else None)
        page.set_default_timeout(12000)
        page.goto(base+"/search")
        expect(page.locator('a[href*="world=sofia"],.story-portal,.collection-links')).to_have_count(0)
        page.goto(base+"/saved")
        expect(page.locator('.story-portal')).to_have_count(0)
        assert user.post_json("/world/choice", {"item":"bookmark","value":1})[0]==200
        page.reload()
        expect(page.locator('.story-portal')).to_have_count(1)
        page.goto(base+"/me?tab=studio")
        page.wait_for_url(base+"/profile/gesture_owner#studio")
        editor=page.locator("#portrait-editor")
        expect(editor.locator(".pm-figure.live canvas")).to_be_visible(timeout=25000)
        editor.locator('[data-tab="motion"]').tap()
        for n in (3,4):
            btn=editor.locator(f'[data-key="motion"][data-value="{n}"]')
            btn.tap()
            expect(btn).to_have_attribute("aria-pressed","true")
        source=Path(__file__).resolve().parents[1]/"static"/"sofia-feed.mp4"
        file_input=editor.locator('.pm-capture input')
        writes.clear()
        file_input.set_input_files(str(source))
        expect(editor.locator('.pm-save')).to_be_disabled()
        page.get_by_role('tab', name="Профіль", exact=True).click()
        page.get_by_role('tab', name="3D-студія").click()
        expect(editor.locator('.pm-save')).to_be_enabled()
        file_input.set_input_files(str(source))
        expect(editor.locator('.pm-save')).to_be_disabled()
        expect(editor.locator('.pm-save')).to_be_enabled(timeout=100000)
        print(editor.locator('.pm-capture output').text_content(),flush=True)
        expect(editor.locator('[data-key="motion"][data-value="5"]')).to_have_attribute("aria-pressed","true")
        editor.locator('[data-tab="style"]').tap()
        with page.expect_download() as saved:
            editor.locator('.pm-glb').click()
        glb=saved.value.path().read_bytes()
        length=struct.unpack_from('<I',glb,12)[0]
        model=json.loads(glb[20:20+length])
        idle,walk,gesture=model['animations']
        assert gesture['name'].startswith('Gesture')
        assert gesture['channels']==idle['channels']
        changed=set()
        for channel in gesture['channels']:
            idx=channel['sampler']
            sampler=gesture['samplers'][idx]
            if sampler==idle['samplers'][idx]:
                continue
            changed.add(model['nodes'][channel['target']['node']]['name'].split('_')[-1])
            accessor=model['accessors'][sampler['output']]
            assert accessor['type']=='VEC4' and accessor['count']==361
            offset=28+length+model['bufferViews'][accessor['bufferView']]['byteOffset']
            quats=list(struct.iter_unpack('<4f',glb[offset:offset+361*16]))
            assert all(abs(sum(v*v for v in q)-1)<.00001 for q in quats)
            assert max(abs(a-b) for a,b in zip(quats[0],quats[-1]))<.00001
            assert any(abs(a-b)>.0001 for q in quats for a,b in zip(q,quats[0]))
        assert changed=={'Chest','Neck','Head'}
        if folder:=os.environ.get('MODEL_SHOTS'):
            saved.value.save_as(Path(folder)/'Gesture.glb')
        assert not writes,writes
        with page.expect_response("**/model/save") as res:
            editor.locator(".pm-save").click()
        assert res.value.ok
        payload=res.value.request.post_data_json["settings"]
        assert payload["motion"]==5 and len(payload["gesture"])==96
        assert all(type(n) is int and abs(n)<=100 for n in payload["gesture"])
        assert max(map(abs,payload["gesture"]))>7
        assert len(res.value.request.post_data)<1024
        page.wait_for_url(base+"/profile/gesture_owner")
        expect(page.locator('.pm-figure.live canvas:visible')).to_be_visible(timeout=25000)
        assert json.loads(page.locator("#world-room").get_attribute("data-portrait"))==payload
        assert not errors,errors
        browser.close()
        print("Guest links, bookmarks, private processing, cancel, playback and save passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
