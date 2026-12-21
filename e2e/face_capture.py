"""Exercise guided camera consent, cancellation and multi-angle fitting on test inputs only."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app

# The browser's camera and detector are replaced, including on CI with no camera.
# The actual studio, camera pipeline, model fitter and texture projection run.
CAMERA = """
window.cameras = [];
window.mode = "deny";
window.angle = 0;
navigator.mediaDevices.getUserMedia = async options => {
  if (options.audio !== false || options.video.facingMode !== 'user') throw Error("Unexpected capture");
  if (mode === 'deny') throw new DOMException('No','NotAllowedError');
  if (mode === 'wait') await new Promise(done=>window.allow=done);
  const c = document.createElement("canvas");
  c.width=400;c.height=500;
  const ctx=c.getContext('2d');
  const stream=c.captureStream(20);
  cameras.push(stream);
  function paint(){
    ctx.fillStyle=mode==='dark'?'black':'#9989b4';
    ctx.fillRect(0,0,400,500);
    ctx.fillStyle='#87c6e8';
    ctx.fillRect((Date.now()/5)%350,220,45,45);
    if(stream.active)requestAnimationFrame(paint);
  }
  paint();
  return stream;
};
"""

DETECTOR = """
window.OrysaFaceLandmarker = {
  close(){},
  async measure(){
    if(mode==='many')throw Error('many');
    const points=Array.from({length:478},()=>({x:.5,y:.5,z:0}));
    const set=(i,x,y,z=0)=>points[i]={x,y,z};
    set(10,.5,.2);set(152,.5,.8);
    set(234,.20,.5);set(454,.80,.5);
    set(33,.3,.4);set(263,.7,.4);
    set(1,.5+angle*.08,.52,-.25);
    set(172,.254,.68);set(397,.746,.68);
    set(133,.43,.4);set(362,.57,.4);
    set(61,.39,.65);set(291,.61,.65);
    set(98,.43,.52);set(327,.57,.52);
    set(17,.5,.665);
    // Only profile views alter cheek spacing, here by exactly six units.
    set(93,.212,.5);set(323,.788+(angle ? .0288 : 0),.5);
    return {points,channels:{}};
  }
};
"""

VIEWER = """
export function viewer(){
  return {async select(){},pose(){},frame(){},light(){},gaze(){},turn(){},dispose(){},suspend(){},
    portrait(config,patch){window.shape=structuredClone(config);window.hasPatch=!!patch?.image;}};
}
"""


def run(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "camera_owner")
    ref = [[240, 270, 1] for _ in range(468)]
    ref[10], ref[234], ref[454], ref[152] = [240, 20, 1], [25, 270, 1], [460, 270, 1], [240, 490, 1]
    atlas = json.dumps({"refs": [ref] * 14, "triangles": [[10, 234, 454], [152, 234, 454]]})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        p = browser.new_page(viewport={"width": 320, "height": 640}, locale="uk-UA", has_touch=True,
                             is_mobile=True, reduced_motion="reduce", service_workers="block")
        errors, writes = [], []
        p.on("pageerror", lambda error: errors.append(str(error)))
        p.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
        p.route("**/static/runway-3d.js*", lambda r: r.fulfill(body=VIEWER, content_type="text/javascript"))
        p.route("**/static/mediapipe-face.js*", lambda r: r.fulfill(body=DETECTOR, content_type="text/javascript"))
        p.route("**/static/face-atlas.json*", lambda r: r.fulfill(body=atlas, content_type="application/json"))
        p.add_init_script(CAMERA)
        p.set_default_timeout(8000)
        p.goto(base + '/model#scan')
        expect(p.locator('.pm-scan')).to_have_count(0)
        p.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        p.goto(base + "/welcome?preview=1")
        expect(p.locator(".tour-face")).to_be_visible()
        assert not p.evaluate("cameras.length")
        p.locator(".tour-face").tap()
        p.wait_for_url(base + "/model#scan")
        scan = p.locator("dialog.pm-scanner")
        start = scan.locator(".scan-start")
        expect(scan).to_be_visible()
        expect(start).to_be_disabled()
        assert not p.evaluate("cameras.length")
        scan.locator(".scan-own").check()
        start.tap()
        expect(scan.locator("output")).to_contain_text("Доступ до камери")
        p.evaluate("mode='wait'")
        start.tap()
        scan.locator('.scan-stop').tap()
        p.evaluate('allow()')
        p.wait_for_function("cameras.length===1 && !cameras[0].active")
        p.evaluate("mode='many'")
        start.tap()
        expect(scan.locator("output")).to_contain_text("кілька людей")
        assert not p.evaluate("cameras.at(-1).active")
        p.evaluate("mode='dark'")
        start.tap()
        expect(scan.locator(".scan-note")).to_contain_text("більше світла")
        p.evaluate("""() => {
          Object.defineProperty(document,'hidden',{value:true,configurable:true});
          document.dispatchEvent(new Event('visibilitychange'));
          delete document.hidden;
        }""")
        expect(scan).to_have_count(0)
        assert not p.evaluate("cameras.at(-1).active")
        p.locator(".pm-scan").tap()
        scan.locator(".scan-own").check()
        p.evaluate("mode='ok'")
        start.tap()
        live = scan.locator('.scan-live')
        expect(live).to_have_attribute('data-step', '1')
        assert scan.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        p.wait_for_timeout(700)
        expect(live).to_have_attribute('data-step', '1')
        p.evaluate("angle=1")
        expect(live).to_have_attribute('data-step', '2')
        p.evaluate("angle=-1")
        expect(scan).to_have_count(0)
        assert p.evaluate("cameras.every(c=>!c.active)")
        assert p.evaluate("hasPatch && shape.features.length===8 && shape.features[1]===3")
        assert not any('/model/save' in url or '/upload' in url for url in writes), writes
        p.locator(".pm-scan").tap()
        scan.locator(".pm-forget").tap()
        assert p.evaluate("!hasPatch && !shape.features")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "studio.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
