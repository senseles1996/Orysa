"""Exercise guided camera consent, cancellation and multi-angle fitting on test inputs only."""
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
window.urls = new Set();
const create = URL.createObjectURL.bind(URL), revoke = URL.revokeObjectURL.bind(URL);
URL.createObjectURL = b => {const u=create(b);urls.add(u);return u;};
URL.revokeObjectURL = u => {urls.delete(u);revoke(u);};
navigator.mediaDevices.getUserMedia = async options => {
  if (options.audio !== false || options.video.facingMode !== 'user') throw Error("Unexpected capture");
  if (mode === 'deny') throw new DOMException('No','NotAllowedError');
  if (mode === 'wait') await new Promise(done=>window.allow=done);
  const c = document.createElement("canvas");
  c.width=400;c.height=500;
  const ctx=c.getContext('2d');
  const avatar=new Image();
  avatar.src='/static/runway-8.webp';
  await avatar.decode();
  const stream=c.captureStream(20);
  cameras.push(stream);
  function paint(){
    ctx.fillStyle=mode==='dark'?'black':mode==='bright'?'white':'#9989b4';
    ctx.fillRect(0,0,400,500);
    if(mode==='uneven'){
      ctx.fillStyle='#242329';ctx.fillRect(0,0,200,500);
      ctx.fillStyle='#efeded';ctx.fillRect(200,0,200,500);
    }else if(!['dark','bright','blur'].includes(mode)){
      ctx.drawImage(avatar,94-angle*5,20,124,155,0,0,400,500);
    }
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
    if(mode==='many'||mode==='missing')throw Error(mode);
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
    if(mode==='invalid')points[33].x=NaN;
    return {points,channels:{eyeBlinkLeft:mode==='eyes'?1:0}};
  }
};
"""

VIEWER = """
export function viewer(){
  // Match the interactive viewer's readiness marker for the preview controls.
  return {async select(fig){fig.classList.add("live");},pose(){},frame(){},light(){},gaze(){},turn(){},dispose(){},suspend(){},
    portrait(config,patch){window.shape=structuredClone(config);window.hasPatch=!!patch?.image;}};
}
"""


def run(port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "camera_owner")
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
        expect(start).to_be_enabled()
        start.tap()
        try:
            expect(scan.locator("output")).to_contain_text("Доступ до камери")
        except AssertionError:
            print("Camera permission diagnostics", errors, scan.evaluate("""el=>({
                open: el.open, visible: !document.hidden, mode: window.mode,
                checked: el.querySelector('.scan-own').checked,
                disabled: el.querySelector('.scan-start').disabled,
                active: document.activeElement.className,
                phase: el.querySelector('.scan-live').dataset.step,
                streams: window.cameras.length
            })"""))
            raise
        p.evaluate("mode='wait'")
        start.tap()
        scan.locator('.scan-stop').tap()
        p.evaluate('allow()')
        assert p.evaluate("""async () => {
          for(let i=0;i<150;i++){
            if(cameras.length===1 && !cameras[0].active)return true;
            await new Promise(done=>setTimeout(done,30));
          }
          return false;
        }""")
        p.evaluate("mode='many'")
        start.tap()
        expect(scan.locator("output")).to_contain_text("кілька людей")
        assert not p.evaluate("cameras.at(-1).active")
        p.evaluate("mode='dark'")
        start.tap()
        expect(scan.locator(".scan-note")).to_contain_text("більше світла")
        for mode, tip in [('bright', 'прямого світла'), ('blur', 'фокус'), ('uneven', 'обличчям до світла'),
                          ('eyes', 'Відкрийте очі'), ('invalid', 'повністю в кадрі')]:
            p.evaluate('m=>window.mode=m', mode)
            expect(scan.locator('.scan-note')).to_contain_text(tip)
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
        p.evaluate("mode='missing'")
        expect(live).to_have_attribute('data-step', '0')
        p.evaluate("mode='ok'")
        review = scan.locator(".scan-review")
        angles = review.locator(".scan-angle")

        def dots():
            return live.locator('.scan-points').evaluate("""c => c.getContext('2d')
                .getImageData(0,0,c.width,c.height).data.some(channel=>channel>0)""")

        def capture():
            expect(live).to_have_attribute('data-step', '1')
            assert dots()
            p.evaluate("angle=1")
            expect(live).to_have_attribute('data-step', '2')
            p.evaluate("angle=-1")
            expect(review).to_be_visible(timeout=12000)
            expect(angles).to_have_count(3)
            assert not dots()
            expect(review.locator("#scan-review-note")).to_contain_text("478")
            assert p.evaluate("cameras.every(c=>!c.active) && urls.size===3")
            assert scan.evaluate("el=>el.scrollWidth<=el.clientWidth+1")

        capture()
        assert p.evaluate("!window.hasPatch")
        angles.nth(1).tap()
        expect(angles.nth(1)).to_have_attribute("aria-pressed", "true")
        p.evaluate("angle=0")
        review.locator(".scan-retake").tap()
        capture()
        assert p.evaluate("!window.hasPatch")
        review.locator(".scan-apply").tap()
        expect(scan).to_have_count(0)
        assert p.evaluate("urls.size===0 && hasPatch && shape.features.length===8 && shape.features[1]===3")
        assert p.evaluate("shape.contour.length===6 && shape.contour.every(n=>Number.isInteger(n)&&Math.abs(n)<=10)")
        keep = p.locator(".pm-keep-scan")
        expect(keep).to_be_visible()
        expect(keep).not_to_be_checked()
        keep.check()
        p.locator('.pm-audience [data-view="guest"]').tap()
        assert p.evaluate("!hasPatch")
        p.locator('.pm-audience [data-view="local"]').tap()
        assert p.evaluate("hasPatch")
        expect(keep).to_be_checked()
        keep.uncheck()
        previous = p.evaluate("JSON.stringify(shape)")
        p.locator(".pm-scan").tap()
        scan.locator(".pm-replace").tap()
        p.evaluate("angle=0")
        scan.locator(".scan-own").check()
        start.tap()
        capture()
        review.locator(".scan-cancel").tap()
        expect(scan).to_have_count(0)
        assert p.evaluate("urls.size===0 && hasPatch && JSON.stringify(shape)") == previous
        assert not any('/model/save' in url or '/upload' in url for url in writes), writes
        p.locator(".pm-scan").tap()
        scan.locator(".pm-forget").tap()
        assert p.evaluate("!hasPatch && !shape.features && !shape.contour")
        # With a single imported flat frame no camera opens, and no temporary
        # source URL survives rejection.
        assert p.evaluate("""async () => {
          const {scan}=await import('/static/portrait-scan.js');
          const c=document.createElement('canvas');c.width=400;c.height=500;
          const ctx=c.getContext('2d');ctx.fillStyle='#a49d88';ctx.fillRect(0,0,400,500);
          const file=new File([await new Promise(done=>c.toBlob(done))],'flat.png',{type:'image/png'});
          angle=0;
          try{await scan(file,8,x=>x,new AbortController().signal,()=>{});}
          catch(e){return e.message==='blur' && urls.size===0;}
        }""")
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
