"""Rotate a phone with a private GLB open. No personal files or GPU required."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from studio_scan import check_scan
from test_personal_format import AVATAR_JS
from scripts.railway_release import client_bytes


def check_surfaces(pw, port):
    """Inspect and draw the real skinned meshes on an isolated test page."""
    # Keep the production verifier in lockstep with Docker's asset decoder.
    # An old base GLB must not be accepted when the wardrobe is reconstructed.
    for actor in ("marta", "solomiia", "denys", "maksym"):
        path = f"static/models/{actor}-closet.glb"
        assert client_bytes(path) == Path(path).read_bytes(), path
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                 args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    try:
        page = browser.new_page(viewport={"width": 390, "height": 740}, reduced_motion="reduce",
                                service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda msg: errors.append(msg.text) if "Shader Error" in msg.text else None)
        source = (Path(__file__).resolve().parents[1] / "static/portrait-player.js").read_text()
        source = source.replace("scene.add(actor.root);", """scene.add(actor.root);
            window.inspectOutfit=style=>{
                draw();
                if(context.getError()!==context.NO_ERROR) throw Error('WebGL draw failed');
                const top=[], visible=[], surface=[], authored=[];
                actor.root.traverseVisible(n=>{
                    const m=n.material, tag=n.userData.orysaSlot?n.userData:n.parent?.userData;
                    if(!n.isMesh || !m) return;
                    if(tag?.orysaSlot==='top'){
                        if(tag.orysaLook!==style) throw Error('Wrong visible top '+n.name);
                        if(!n.isSkinnedMesh || !n.skeleton.bones.length || !n.geometry.attributes.uv)
                            throw Error('Lost garment rig or UVs');
                        visible.push(n.name);
                        if(!m.name.startsWith('AvatarBody')) {
                            top.push(n.name);
                            if(m.normalMap && m.roughnessMap) authored.push(n.name);
                        }
                    }
                    if(m.roughnessMap) surface.push(m.roughnessMap.name || 'authored');
                });
                if(!top.length || !visible.some(n=>n.startsWith('AvatarBody')))
                    throw Error('Missing top or body cut for style '+style);
                return {top, surface, visible, authored};
            };""")
        page.route("**/static/portrait-player.js?*", lambda route: route.fulfill(
            body=source, content_type="text/javascript"))
        page.route("**/surface-test", lambda route: route.fulfill(
            body="<!doctype html><body></body>", content_type="text/html"))
        page.goto(f"http://127.0.0.1:{port}/surface-test")
        for actor in (15, 16, 17, 25):
            result = page.evaluate("""async id=>{
                const {viewer}=await import('/static/runway-3d.js');
                const player=viewer('surface-test',{wide:true});
                const node=document.createElement('div');
                document.body.append(node);
                try {
                    const look={topStyle:0,bottomStyle:1,shoeStyle:1,hairStyle:0,motion:2};
                    await player.select(node,id-1,look);
                    const seen=[];
                    for (const style of [0,2,3,4,5,6,7,3,0]){
                        player.portrait({...look,topStyle:style});
                        player.light(style%3);
                        seen.push(window.inspectOutfit(style));
                    }
                    return seen;
                } finally {player.dispose();node.remove();}
            }""", actor)
            print("Shared wardrobe WebGL", actor, [row["top"] for row in result], flush=True)
            assert len(result) == 9 and all(row["top"] for row in result)
            assert result[2]["top"] == result[-2]["top"]
            assert result[0]["top"] == result[-1]["top"]
            # Old slots and new collections must have actual material maps.
            if actor in (15,17):
                assert all({"orysa-knit","orysa-twill","orysa-canvas"} <= set(row["surface"])
                           for row in (result[0],result[1]))
                if actor == 15:
                    assert "orysa-grain" in result[0]["surface"] and "orysa-grain" not in result[1]["surface"]
            assert all(row["authored"] for row in result[2:7]), result
        assert not errors, errors
    finally:
        browser.close()


def check(port):
    url = f"http://127.0.0.1:{port}"
    owner = register(port, "studio_rotation")
    settings = dict(social_app.model_studio.DEFAULT, active=1, model=14, scene=2, frame=0)
    assert owner.post_json("/model/save", {"settings": settings, "revision": 0})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                is_mobile=True, has_touch=True, reduced_motion="reduce",
                                service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "/profile/studio_rotation")
        poster = page.locator("#world-room .pm-poster .pm-figure img")
        expect(poster).to_be_visible(timeout=20000)
        assert "/static/portrait-17.webp" in poster.get_attribute("src")
        expect(page.locator("#world-room .pm-play")).to_be_hidden()
        expect(page.locator("#world-room .pm-touch")).to_be_hidden()
        expect(page.locator(".pm-credit")).to_have_count(0)
        page.evaluate("async () => {" + AVATAR_JS + """
            const owner = document.querySelector('#world-room').dataset.scan;
            const api = await import('/static/personal-store.js');
            const [id] = await api.addAvatars(owner, [{name:'Test', buffer:avatar('Test')}]);
            await api.setActive(owner, {id, frame:0, angle:0, scene:2, light:1, motion:0});
        }""")
        # Resume a local selection even if the account is slower than the
        # public catalogue fallback. No external account or files needed.
        account = Path(__file__).resolve().parents[1] / "static/personal-account.js"
        page.route("**/static/personal-account.js?*", lambda route: route.fulfill(
            content_type="text/javascript",
            body="await new Promise(resolve=>setTimeout(resolve,5800));\n" + account.read_text()))
        page.goto(url + "/me?tab=studio")
        studio = page.locator("#portrait-editor")
        stage = studio.locator(".pm-set")
        canvas = studio.locator(".pm-person .pm-figure.live canvas")
        expect(canvas).to_be_visible(timeout=20000)
        cdp = page.context.new_cdp_session(page)

        def swipe(dx, dy):
            box = canvas.bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            for i in range(5):
                cdp.send("Input.dispatchTouchEvent", {
                    "type": "touchMove" if i else "touchStart",
                    "touchPoints": [{"x": x + dx * i / 4, "y": y + dy * i / 4}],
                })
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

        for width, height in [(844, 390), (568, 320), (390, 844)]:
            insets = {"left": 53, "right": 53, "bottom": 21} if width == 844 else {}
            cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": insets})
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function("""([w,h]) => {
                const stage = document.querySelector('#portrait-editor .pm-set');
                const canvas = stage.querySelector('canvas');
                return stage.clientWidth === w && stage.clientHeight === h &&
                    Math.abs(canvas.width / canvas.height - canvas.clientWidth / canvas.clientHeight) < .01;
            }""", arg=[width, height])
            expect(stage).to_have_attribute("data-scene", "2")
            image = stage.locator(".pm-land").evaluate("el => getComputedStyle(el).backgroundImage")
            if width > height:
                assert "penthouse-wide.webp" in image
                actor = canvas.bounding_box()
                panel = studio.locator(".pm-panel").bounding_box()
                camera = studio.locator(".pm-camera").bounding_box()
                assert actor["height"] >= .75 * height, actor
                assert actor["x"] >= insets.get("left", 0)
                assert actor["y"] + actor["height"] <= camera["y"] + 1
                assert camera["x"] + camera["width"] <= panel["x"] + 1
                assert abs(actor["x"] + (actor["width"] - camera["width"]) / 2 - camera["x"]) < 1
                expect(studio.locator(".pm-pin")).to_be_in_viewport(ratio=.98)
                # Check the actual rendered rig as well as the CSS dimensions.
                top, bottom = canvas.evaluate("""c => {
                    const col = c.getContext('2d').getImageData(c.width / 2, 0, 1, c.height).data;
                    const rows = Array.from({length:c.height}, (_,y) => y).filter(y => col[y*4 + 3]);
                    return [rows[0] / c.height, rows.at(-1) / c.height];
                }""")
                assert 0 < top < .12 and .90 < bottom < 1, (top, bottom)
                if width == 844:
                    studio.locator(".pm-expand").tap()
                    assert canvas.bounding_box()["height"] >= actor["height"]
                    studio.locator(".pm-expand").tap()
            else:
                assert "world-loft.webp" in image
            swipe(4, -75)
            expect(stage).to_have_attribute("data-frame", "1")
            expect(stage.locator(".pm-touch")).to_have_attribute("aria-valuenow", "0")
            swipe(0, 75)
            expect(stage).to_have_attribute("data-frame", "0")
        swipe(60, 3)
        expect(stage.locator(".pm-touch")).not_to_have_attribute("aria-valuenow", "0")
        expect(stage).to_have_attribute("data-frame", "0")
        # With transitions enabled, the first painted frame after rotation must
        # already use the new layout instead of animating from a zero-height box.
        page.emulate_media(reduced_motion="no-preference")
        for width, height in [(844, 390), (390, 844)]:
            page.evaluate("""() => {
                window.firstStudioFrame = null;
                addEventListener('resize', () => requestAnimationFrame(() => {
                    const p = document.querySelector('#portrait-editor .pm-plane');
                    window.firstStudioFrame = [p.clientWidth, p.clientHeight];
                }), {once:true});
            }""")
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function("() => window.firstStudioFrame")
            w, h = page.evaluate("window.firstStudioFrame")
            assert w > .4 * width and h > .4 * height, (width, height, w, h)
        assert not errors, errors
        browser.close()
        check_scan(pw, port)
        check_surfaces(pw, port)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
