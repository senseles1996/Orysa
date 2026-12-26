"""Check actual compression, delivery, cancellation and fallback on a disposable chat."""
import random
import struct
import tempfile
import threading
import zlib
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def png(width, height, alpha=False, compress=0):
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload +
                struct.pack(">I", zlib.crc32(tag + payload)))

    header = struct.pack(">IIBBBBB", width, height, 8, 6 if alpha else 2, 0, 0, 0)
    rng = random.Random(45)
    if compress:
        data = (b"\0" + b"\x20\x18\x9a" * width) * height
    else:
        data = b"".join(b"\0" + rng.randbytes(width * (4 if alpha else 3)) for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(data, compress)) + chunk(b"IEND", b""))


def check(folder, port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "photo_owner")
    peer = register(port, "photo_friend")
    for user, name in [(owner,"photo_friend"), (peer,"photo_owner")]:
        assert user.post_json("/users/" + name + "/follow", {})[0] == 200
    big = folder / "camera.png"
    big.write_bytes(png(1290,1975))
    assert round(big.stat().st_size/1048576,2) == 7.29
    transparent = folder / "alpha.png"
    transparent.write_bytes(png(1280,1200,alpha=True))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        def open_thread(user, name):
            page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True,
                                    locale="uk-UA", service_workers="block", reduced_motion="reduce")
            page.set_default_timeout(15000)
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in user.cookies.items()])
            page.goto(base+"/messages/"+name)
            return page

        page = open_thread(owner,"photo_friend")
        receiver = open_thread(peer,"photo_owner")
        errors, uploads = [], []
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("request",lambda r: uploads.append(r.url) if r.method=="POST" and r.url.endswith("/attach") else None)
        picker = page.locator(".attach-input").first
        review = page.locator(".attachment-review")
        image = review.locator("img")
        send = review.locator("button").last
        cancel = review.locator("button").first
        field = page.locator("#reply-box")
        field.fill("Чернетка")
        picker.set_input_files(str(big))
        expect(send).to_be_enabled(timeout=20000)
        expect(review.locator("small")).to_contain_text("7,29")
        expect(review.locator("small")).to_contain_text("1290 × 1975")
        expect(review.locator("small")).to_contain_text("→")
        expect(image).to_have_js_property("naturalWidth",1290)
        assert not uploads
        print("preview",review.locator("small").inner_text(),flush=True)
        with page.expect_response(lambda r:r.url.endswith("/attach")) as result:
            send.tap()
        assert result.value.status == 201
        received = receiver.locator(".chat-photo")
        expect(received).to_have_count(1,timeout=15000)
        received.scroll_into_view_if_needed()
        expect(received).to_have_js_property("naturalWidth",1290)
        expect(received).to_have_js_property("naturalHeight",1975)
        download = receiver.request.get(base+received.get_attribute("src"))
        data = download.body()
        info = social_app.inspect_image(data)
        assert download.ok and info and info[2:] == (1290,1975)
        assert 0 < len(data) <= social_app.MAX_IMAGE_BYTES
        print("received",info,len(data),flush=True)
        expect(field).to_have_value("Чернетка")

        # An encoder finishing after cancellation must not replace the next file.
        page.evaluate("""() => {
          const encode = HTMLCanvasElement.prototype.toBlob;
          window.originalEncode = encode;
          HTMLCanvasElement.prototype.toBlob = function(cb,...args) {
            document.body.dataset.encoding = "true";
            window.finishPhoto = () => encode.call(this,blob => {
              cb(blob);
              document.body.dataset.encoding = "false";
            },...args);
          };
        }""")
        picker.set_input_files(str(big))
        expect(page.locator("body")).to_have_attribute("data-encoding","true")
        expect(send).to_be_disabled()
        expect(cancel).to_be_enabled()
        cancel.tap()
        expect(review).to_be_hidden()
        picker.set_input_files({"name":"small.png","mimeType":"image/png","buffer":png(80,90)})
        page.evaluate("finishPhoto()")
        expect(page.locator("body")).to_have_attribute("data-encoding","false",timeout=20000)
        expect(send).to_be_enabled()
        expect(image).to_have_js_property("naturalWidth",80)
        expect(review.locator("strong")).to_have_text("small.png")
        assert "→" not in review.locator("small").inner_text()
        cancel.tap()

        # Emulate a canvas without WebP export. Opaque PNG becomes JPEG.
        page.evaluate("""() => {
          HTMLCanvasElement.prototype.toBlob = function(cb,type,q) {
            return window.originalEncode.call(this,cb,type==='image/webp'?'image/png':type,q);
          };
        }""")
        picker.set_input_files(str(big))
        expect(send).to_be_enabled(timeout=20000)
        expect(review.locator("strong")).to_have_text("camera.jpg")
        print("fallback",review.locator("small").inner_text(),flush=True)
        cancel.tap()
        picker.set_input_files(str(transparent))
        expect(send).to_be_enabled(timeout=20000)
        expect(review.locator("strong")).to_have_text("alpha.png")
        expect(image).to_be_visible()
        assert image.evaluate("""async img => {
            await img.decode();
            const c = document.createElement('canvas').getContext('2d');
            c.drawImage(img,0,0);
            const bytes = c.getImageData(0,0,100,1).data;
            return Array.from(bytes).some((n,i) => i%4===3 && n<240);
        }""")
        cancel.tap()
        # Byte size alone does not catch long panoramas.
        picker.set_input_files({"name":"long.png","mimeType":"image/png","buffer":png(8100,60,compress=6)})
        expect(send).to_be_enabled()
        expect(image).to_have_js_property("naturalWidth",4096)
        cancel.tap()
        picker.set_input_files({"name":"bad.png","mimeType":"image/png","buffer":b"broken"})
        expect(review.locator("[role=status]")).to_contain_text("Не вдалося")
        expect(send).to_be_disabled()
        cancel.tap()
        assert len(uploads)==1 and not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        server = social_app.make_server("127.0.0.1",0,str(folder/"photos.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(folder,server.server_port)
        finally:
            server.shutdown()
            server.server_close()
