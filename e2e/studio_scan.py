"""Touch-screen scan regression with an artificial camera and the real 3D renderer."""
from shutil import which

from playwright.sync_api import expect

from chat_flow import register


# Use a two-tone pattern in place of any personal image. Keep the last drawn
# WebGL frame readable for the test even when the animation is paused.
SETUP = """
const getContext = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function(type, options) {
  return getContext.call(this, type, type === 'webgl2' ?
    {...options, preserveDrawingBuffer:true} : options);
};
navigator.mediaDevices.getUserMedia = async () => {
  const canvas=document.createElement('canvas');
  canvas.width=400; canvas.height=500;
  const ctx=canvas.getContext('2d');
  const stream=window.scanStream=canvas.captureStream(20);
  function draw() {
    ctx.fillStyle='#a76653'; ctx.fillRect(0,0,400,500);
    ctx.fillStyle='#edb498';
    for(let y=0;y<500;y+=12)
      for(let x=y%24;x<400;x+=24) ctx.fillRect(x,y,12,12);
    if(stream.active) requestAnimationFrame(draw);
  }
  draw();
  return stream;
};
"""

# Use a public avatar's landmarks and vary the nose position in response to
# direction prompts. Camera guidance, measurement and UV projection stay real.
DETECTOR = """
const layout=(await (await fetch('/static/face-atlas.json')).json()).refs[14];
window.OrysaFaceLandmarker={
  close(){},
  async measure(){
    const points=layout.map(([x,y,z])=>({x:.5+(x-4000)/5300,y:.5+(y-4170)/6600,z:z/5300}));
    const step=Number(document.querySelector('.scan-live').dataset.step);
    points[1].x+=[0,.09,-.09][step];
    return {points};
  }
};
"""

SAMPLE = """async canvas=>{
  await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
  const out=document.createElement('canvas');
  out.width=out.height=64;
  const ctx=out.getContext('2d');
  ctx.drawImage(canvas,0,0,64,64);
  return Array.from(ctx.getImageData(0,0,64,64).data);
}"""


def check_scan(pw, port):
    url = f"http://127.0.0.1:{port}"
    owner = register(port, "studio_scan")
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                  args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
    try:
        page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                is_mobile=True, has_touch=True, reduced_motion="reduce",
                                service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        page.add_init_script(SETUP)
        page.route("**/static/mediapipe-face.js*", lambda route: route.fulfill(
            body=DETECTOR, content_type="text/javascript"))
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text[:600]) if "Shader Error" in m.text else None)
        page.on("request", lambda r: writes.append(r) if r.method == "POST" else None)
        page.goto(url + "/model?look=15")
        editor = page.locator("#portrait-editor")
        canvas = editor.locator('.pm-figure.live canvas[data-model="15"]')
        expect(canvas).to_be_visible(timeout=45000)
        assert sorted(editor.locator('[data-key="model"]').evaluate_all(
            "items => items.map(b=>Number(b.dataset.value))")) == [15, 16, 17, 25]
        editor.locator(".pm-scan").tap()
        scan = page.locator("dialog.pm-scanner")
        expect(scan.locator(".scan-start")).to_be_disabled()
        expect(scan.locator(".scan-remember")).not_to_be_checked()
        scan.locator(".scan-own").check()
        scan.locator(".scan-remember").check()
        scan.locator(".scan-start").tap()
        expect(scan.locator(".scan-review")).to_be_visible(timeout=25000)
        assert page.evaluate("!window.scanStream.active")
        expect(editor).to_have_attribute("data-local-face", "false")
        scan.locator(".scan-apply").tap()
        expect(scan).to_have_count(0)
        expect(editor).to_have_attribute("data-local-face", "true")
        expect(editor.locator(".pm-set")).to_have_attribute("data-frame", "2")
        local = canvas.evaluate(SAMPLE)
        editor.locator('[data-view="guest"]').tap()
        visitor = canvas.evaluate(SAMPLE)
        # Only the locally fitted material changes between these views.
        assert not errors, errors
        assert sum(abs(a-b) > 8 for a, b in zip(local, visitor)) > 100, "No visible face transfer"
        editor.locator('[data-view="local"]').tap()
        assert not [r for r in writes if "/model/save" in r.url or "/upload" in r.url]
        with page.expect_response(url + "/model/save") as saved:
            editor.locator(".pm-save").tap()
        assert saved.value.ok
        settings = saved.value.request.post_data_json["settings"]
        assert len(settings["features"]) == 8 and len(settings["contour"]) == 6
        assert all(isinstance(v, (int, list)) for v in settings.values())
        page.wait_for_url(url + "/profile/studio_scan")
        page.goto(url + "/model")
        expect(editor).to_have_attribute("data-local-face", "true", timeout=45000)
        assert not errors, errors
    finally:
        browser.close()
