"""A synthetic camera image is edited offline and sent only on confirmation."""
import base64
import os
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "sticker_a"), register(port, "sticker_b")
    assert b.post_json("/messages/sticker_a", {"body": "Hello!"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or which("chromium") or which("google-chrome"),
            args=["--disable-webgl"])
        p = browser.new_page(viewport={"width": 320, "height": 640}, locale="uk-UA",
                             is_mobile=True, has_touch=True, reduced_motion="reduce", service_workers="block")
        p.set_default_timeout(6000)
        errors, uploads = [], []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("request", lambda req: uploads.append(req.url)
             if req.method == "POST" and "multipart/form-data" in req.headers.get("content-type","") else None)

        def login(client, peer):
            p.context.clear_cookies()
            p.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            p.goto(base + "/messages/" + peer)

        def stickers():
            p.locator(".message-form .attach-plus").tap()
            p.locator(".sticker-option").tap()
            expect(p.locator(".sticker-sheet")).to_be_visible()

        login(a, "sticker_b")
        expect(p.locator(".sticker-sheet")).to_have_count(0)
        synthetic = p.evaluate("""() => {
          const c=document.createElement('canvas'); c.width=c.height=300;
          const ctx=c.getContext('2d');ctx.fillStyle='#77cccc';ctx.fillRect(0,0,300,300);
          ctx.fillStyle='#d4285f';ctx.beginPath();ctx.arc(150,150,75,0,7);ctx.fill();
          return c.toDataURL().split(',')[1];
        }""")
        p.context.set_offline(True)
        stickers()
        p.locator(".sticker-source").set_input_files({
            "name":"portrait.png","mimeType":"image/png","buffer":base64.b64decode(synthetic)})
        stage = p.locator(".sticker-stage")
        expect(stage).to_be_visible()
        assert p.locator(".sticker-sheet").evaluate("s=>s.scrollWidth<=s.clientWidth")
        stage.tap(position={"x":26,"y":26})
        sample = "c=>[30,160].map(x=>c.getContext('2d').getImageData(x,x,1,1).data[3])"
        assert stage.evaluate(sample)==[0,255]
        p.locator(".sticker-undo").tap()
        assert stage.evaluate(sample)==[255,255]
        p.locator(".sticker-lasso").tap()
        r = stage.bounding_box()
        for i,(x,y) in enumerate(((.25,.25),(.75,.25),(.75,.75),(.25,.75),(.25,.25))):
            p.mouse.move(r["x"]+x*r["width"],r["y"]+y*r["height"],steps=4)
            if i==0:
                p.mouse.down()
        p.mouse.up()
        assert stage.evaluate(sample)==[0,255]
        p.locator(".sticker-reset").tap()
        p.locator(".sticker-remove").tap()
        stage.tap(position={"x":26,"y":26})
        p.locator(".sticker-save").tap()
        expect(p.locator(".sticker-use img")).to_be_visible()
        p.locator(".sticker-use").tap()
        review=p.locator(".attachment-review")
        expect(review.locator("img")).to_be_visible()
        expect(review.locator("button").last).to_be_disabled()
        assert review.locator("img").evaluate("""async img=>{
            await img.decode();
            const c=document.createElement('canvas');
            c.width=img.naturalWidth;c.height=img.naturalHeight;
            const ctx=c.getContext('2d');ctx.drawImage(img,0,0);
            return c.width<200 && c.width>150 && !ctx.getImageData(0,0,1,1).data[3] &&
              ctx.getImageData(3,c.height/2,1,1).data[1]===255;
        }""")
        review.locator("button").first.tap()
        p.context.set_offline(False)
        login(b, "sticker_a")
        stickers()
        expect(p.locator(".sticker-grid")).to_have_count(1)
        expect(p.locator(".sticker-use")).to_have_count(0)
        login(a, "sticker_b")
        stickers()
        p.locator(".sticker-use").tap()
        expect(review.locator("button").last).to_be_enabled()
        assert not uploads, uploads
        with p.expect_response(lambda response: response.url.endswith("/attach") and response.request.method=="POST") as event:
            review.locator("button").last.tap()
        assert event.value.status==201, event.value.text()
        assert len(uploads)==1
        expect(review).to_be_hidden()
        stickers()
        p.once("dialog",lambda d:d.accept())
        p.locator(".sticker-delete").tap()
        expect(p.locator(".sticker-use")).to_have_count(0)
        p.evaluate("document.dispatchEvent(new Event('orysa:chat-locked'))")
        expect(p.locator(".sticker-sheet,.sticker-option")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/stickers.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
