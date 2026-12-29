"""Real inbox and story upload, with isolated test accounts."""
import base64
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    a = register(port, "andrii_demo")
    from test_profile_photo import ProfilePhotoTest
    import subprocess
    def portrait(client, name):
        raw=subprocess.check_output(["ffmpeg","-v","error","-i","static/"+name+".webp",
            "-vf","scale=512:512:force_original_aspect_ratio=increase,crop=512:512:0:0","-frames:v","1","-threads","1","-f","mjpeg","pipe:1"])
        ProfilePhotoTest().request(client,"/settings/profile-photo",raw)
    portrait(a,"riviera")
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
    for i, (name, msg) in enumerate([
            ("artem", "Як пройшла поїздка?"), ("anna", "Чудово, до зустрічі!"),
            ("maxim", "Ще кілька фото з Карпат"), ("iryna", "Дякую за вчора ✨"),
            ("oleh", "Маєш хвилинку?"), ("sofia", "Дивись, яке небо!"),
            ("denys", "Давай о сьомій"), ("marta", "Послухаємо разом?")]):
        b = register(port, name)
        portrait(b,["riviera","portrait-15","penthouse","portrait-16","miso","portrait-17","dressing","portrait-18"][i])
        assert b.post_json("/messages/andrii_demo", {"body": msg})[0] == 201
        assert b.post_multipart("/stories", fields={"audience":"close" if not i else "public"},
                                file_field="image", filename="s.png", file_bytes=png)[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl","--use-fake-device-for-media-stream",
                                           "--use-fake-ui-for-media-stream"])
        p = browser.new_page(viewport={"width":390,"height":844}, has_touch=True,
                             device_scale_factor=3, color_scheme="dark", is_mobile=True,
                             locale="uk-UA", service_workers="block")
        p.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in a.cookies.items()])
        p.context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base+"/") else r.abort())
        errors = []
        p.on("pageerror",lambda e: errors.append(str(e)))
        p.set_default_timeout(5000)
        cdp = p.context.new_cdp_session(p)

        def snap(name):
            p.wait_for_timeout(480)
            Path("review").mkdir(exist_ok=True)
            p.screenshot(path=f"review/{name}.png")

        def swipe(x,y,dx,dy):
            for i in range(11):
                cdp.send("Input.dispatchTouchEvent", {"type":"touchMove" if i else "touchStart",
                         "touchPoints":[{"x":x+dx*i/10,"y":y+dy*i/10}]})
                p.wait_for_timeout(24)
            cdp.send("Input.dispatchTouchEvent", {"type":"touchEnd","touchPoints":[]})
            p.wait_for_timeout(350)

        p.goto(base + "/messages")
        snap("Stack")
        print(errors,p.locator(".screen-head").inner_text())
        expect(p.locator('#moments a')).to_have_count(7)
        expect(p.locator('#moments a[href="/stories/artem"]')).to_have_count(0)
        swipe(164,361,0,132)
        snap("Stories")
        expect(p.locator(".moment-stack")).to_have_attribute("aria-expanded","true")
        y = p.locator('.moments-strip').bounding_box()['y']+40
        swipe(300,y,-211,0)
        assert p.locator('.moments-strip').evaluate("e=>e.scrollLeft")>0
        swipe(121,410,0,-134)
        expect(p.locator(".moment-stack")).to_have_attribute("aria-expanded","false")
        for w in [320,430,390]:
            p.set_viewport_size({"width":w,"height":844})
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            if w==320:
                snap("Small")
        p.locator('.moment-stack').tap()
        p.wait_for_timeout(350)
        def action(key):
            return p.locator(f'.moment-studio [data-a="{key}"]')

        p.locator('.moment-create').tap()
        expect(action('shoot')).to_be_enabled()
        action('exit').tap()
        # Simulate two independent cameras with local Orysa artwork.
        p.evaluate("""async () => {
            const real=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
            window.tracks=[];
            const images=await Promise.all(['riviera','miso-journey'].map(async name=>{
                const image=new Image();image.src='/static/'+name+'.webp';
                await image.decode();return image;
            }));
            navigator.mediaDevices.getUserMedia=async opts=>{
                if(!opts.video) return real(opts);
                const side=opts.video.facingMode.exact || opts.video.facingMode;
                if(window.denySecond && side==='environment') throw Error();
                const source=document.createElement('canvas');
                source.width=720;source.height=1280;
                const ctx=source.getContext('2d');
                const image=images[side==='user'?0:1];
                const k=Math.max(720/image.width,1280/image.height);
                function paint(){
                    if(side==='user') ctx.drawImage(image,360-image.width*k/2,640-image.height*k/2,image.width*k,image.height*k);
                    else ctx.drawImage(image,0,image.height/2,image.width/2,image.height/2,360-image.width*k/2,640-image.height*k/2,image.width*k,image.height*k);
                }
                paint();
                const stream=source.captureStream(20);
                const track=stream.getVideoTracks()[0];
                tracks.push(track);
                const id=setInterval(()=>track.readyState==='ended'?clearInterval(id):paint(),100);
                return stream;
            };
        }""")
        p.locator('.moment-create').tap()
        expect(action('shoot')).to_be_enabled()
        p.evaluate("window.denySecond=true")
        action('dual').tap()
        expect(p.locator('.moment-studio output')).to_contain_text('недоступні')
        p.evaluate("window.denySecond=false")
        action('dual').tap()
        expect(action('dual')).to_have_attribute("aria-pressed","true")
        snap("Dual")
        box=p.locator('.moment-studio canvas').bounding_box()
        x,y=box['x']+box['width']*.76,box['y']+box['height']*.244
        p.touchscreen.tap(x,y)
        snap("Swap")
        action("flip").tap()
        swipe(x,y,-185,96)
        snap("Move")
        p.mouse.move(x-185,y+96)
        p.mouse.down()
        p.wait_for_timeout(550)
        snap("Shapes")
        p.mouse.up()
        p.locator('[data-shape="3"]').tap()
        action('shoot').tap()
        expect(action('next')).to_be_visible()
        assert p.evaluate("tracks.every(t=>t.readyState==='ended')")
        assert p.locator('.moment-studio canvas').evaluate(
            "c=>c.getContext('2d').getImageData(300,200,1,1).data[0]!==16")
        p.locator('.moment-type input').fill("На краю літа")
        action("star").tap()
        p.locator('[data-style="2"]').last.tap()
        snap("Edit")
        action("next").tap()
        expect(p.locator('.moment-form .story-review img')).to_be_visible()
        p.locator('.moment-form .story-review select').select_option('close')
        snap("Publish")
        p.locator('.moment-form .story-review .btn-primary').tap()
        p.wait_for_url("**/stories/andrii_demo")
        expect(p.locator('article.story-card')).to_have_count(1)
        p.goto(base+"/messages")
        p.evaluate("""async () => {
            const real=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
            window.tracks=[];
            const images=await Promise.all(['riviera','miso-journey'].map(async name=>{
                const image=new Image();image.src='/static/'+name+'.webp';
                await image.decode();return image;
            }));
            navigator.mediaDevices.getUserMedia=async opts=>{
                if(!opts.video) return real(opts);
                const side=opts.video.facingMode.exact || opts.video.facingMode;
                if(window.denySecond && side==='environment') throw Error();
                const source=document.createElement('canvas');
                source.width=720;source.height=1280;
                const ctx=source.getContext('2d');
                const image=images[side==='user'?0:1];
                const k=Math.max(720/image.width,1280/image.height);
                function paint(){
                    if(side==='user') ctx.drawImage(image,360-image.width*k/2,640-image.height*k/2,image.width*k,image.height*k);
                    else ctx.drawImage(image,0,image.height/2,image.width/2,image.height/2,360-image.width*k/2,640-image.height*k/2,image.width*k,image.height*k);
                }
                paint();
                const stream=source.captureStream(20);
                const track=stream.getVideoTracks()[0];
                tracks.push(track);
                const id=setInterval(()=>track.readyState==='ended'?clearInterval(id):paint(),100);
                return stream;
            };
        }""")
        p.locator('.moment-stack').tap()
        p.wait_for_timeout(400)
        p.locator('.moment-create').tap()
        expect(action("shoot")).to_be_enabled()
        action("dual").tap()
        expect(action("dual")).to_have_attribute("aria-pressed","true")
        action("mode").tap()
        action("shoot").tap()
        expect(p.locator('.moment-studio.recording')).to_be_visible()
        action("flip").tap()
        action("dual").tap()
        expect(action("dual")).to_have_attribute("aria-pressed","false")
        p.wait_for_timeout(1300)
        action("shoot").tap()
        expect(p.locator('.moment-form .story-review video')).to_be_visible()
        assert p.evaluate("tracks.every(t=>t.readyState==='ended')")
        p.locator('.moment-cut').tap()
        expect(p.locator('[data-testid="video-editor"]')).to_be_visible()
        snap('Cut')
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"))
        for bucket in server.rate_limits:
            server.rate_limits[bucket] = (100000, 3600)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
