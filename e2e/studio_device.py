"""Pass a GLB downloaded from tools/triposr/studio.py as the first argument."""
import base64
import json
from pathlib import Path
from shutil import which
import struct
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import social_app


def external_buffer(data):
    end = 20 + int.from_bytes(data[12:16], "little")
    doc = json.loads(data[20:end])
    doc["buffers"][0]["uri"] = "https://example.invalid/unwanted.bin"
    header = json.dumps(doc).encode()
    header += b" " * (-len(header) % 4)
    size = 20 + len(header) + len(data) - end
    return struct.pack("<4sIII4s", b"glTF", 2, size, len(header), b"JSON") + header + data[end:]


def check_market_focus(browser, base):
    page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                            is_mobile=True, has_touch=True, service_workers="block",
                            reduced_motion="no-preference")
    page.goto(base + "/marketplace?cat=items", wait_until="domcontentloaded")
    launch = page.locator(".studio-open")
    launch.tap(timeout=5000)
    expect(page.locator(".studio-viewer")).to_be_visible()
    page.keyboard.press("Escape")
    expect(launch).to_be_focused()
    # Simulate a return from lower in the catalogue. No extra tap or waiting
    # for a scroll animation should be needed to reach the control.
    assert launch.evaluate("""button => {
      window.scrollTo({top:document.body.scrollHeight, behavior:'instant'});
      button.scrollIntoView({block:'start'});
      const r = button.getBoundingClientRect();
      const bar = document.querySelector('.market-tabs').getBoundingClientRect();
      return r.top >= bar.bottom && r.bottom <= innerHeight &&
        document.elementFromPoint(r.left+r.width/2, r.top+r.height/2) === button;
    }""")
    launch.press("Enter")
    expect(page.locator(".studio-viewer")).to_be_visible()
    page.close()


def check(base, model):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        check_market_focus(browser, base)
        page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                                service_workers="block", reduced_motion="reduce")
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append((r.method, r.url)))
        page.goto(base + "/marketplace?cat=items")
        launch = page.locator(".studio-open")
        launch.click()
        dialog = page.locator(".studio-viewer")
        prepare = dialog.locator(".item-prepare")
        prepare.click()
        panel = page.locator(".item-cutout")
        upload = panel.locator("input[type=file]")
        save = panel.locator("a")
        share = panel.get_by_role("button", name="Поділитися", include_hidden=True)
        page.evaluate("""() => {
          Object.defineProperty(navigator, 'canShare', {value: data =>
            !!window.allowFiles && data.files?.length === 1 && data.files[0].type === 'image/png'});
          Object.defineProperty(navigator, 'share', {value: async data => {
            window.shared = data;
            if (window.fail) throw new DOMException("test", window.fail);
          }});
        }""")
        photo = page.evaluate("""() => {
          const c = document.createElement("canvas");
          c.width = 1600; c.height = 1200;
          const ctx = c.getContext("2d");
          ctx.fillStyle = "white"; ctx.fillRect(0,0,1600,1200);
          ctx.fillStyle = "#7946ca"; ctx.fillRect(450,200,700,800);
          ctx.fillRect(250,200,1100,300);
          return c.toDataURL().split(",")[1];
        }""")
        upload.set_input_files({"name":"shirt.png","mimeType":"image/png","buffer":base64.b64decode(photo)})
        expect(save).to_be_visible()
        expect(share).to_be_hidden()
        page.evaluate("window.allowFiles = true")
        panel.get_by_role("slider", name="Чутливість").press("ArrowRight")
        expect(share).to_be_in_viewport(ratio=.99)
        assert not page.evaluate("!!window.shared")
        page.evaluate("window.fail = 'AbortError'")
        share.click()
        expect(panel.locator("[role=status]")).to_contain_text("TripoSR")
        page.evaluate("window.fail = 'NotAllowedError'")
        share.click()
        expect(panel.locator("[role=status]")).to_contain_text("Збережіть PNG")
        page.evaluate("window.fail = null; window.shared = null")
        share.click()
        expect(share).to_be_enabled()
        expect(save).to_be_in_viewport(ratio=.99)
        assert panel.evaluate("d => d.scrollWidth <= d.clientWidth")
        with page.expect_download() as event:
            save.click()
        png = event.value.path().read_bytes()
        assert page.evaluate("""async expected => {
          const data = window.shared;
          const [file] = data.files;
          const bytes = new Uint8Array(await file.arrayBuffer());
          const original = atob(expected);
          return Object.keys(data).length === 1 && data.files.length === 1 &&
            file.name === 'orysa-item.png' && file.type === 'image/png' &&
            original.length === bytes.length && bytes.every((x,i) => x === original.charCodeAt(i));
        }""", base64.b64encode(png).decode())
        assert png.startswith(b"\x89PNG") and int.from_bytes(png[16:20],"big") == 1024
        assert page.evaluate("""async b => {
          const im = new Image();
          im.src = "data:image/png;base64," + b;
          await im.decode();
          const c = document.createElement("canvas");
          const ctx = c.getContext("2d");
          ctx.drawImage(im,0,0,100,100);
          return ctx.getImageData(0,0,1,1).data[3] === 0 && ctx.getImageData(50,50,1,1).data[3] === 255;
        }""", base64.b64encode(png).decode())
        # Two dark borders prevent the corner sampler finding a plain background.
        bordered = page.evaluate("""() => {
          const c = document.createElement('canvas');
          c.width = 800; c.height = 600;
          const ctx = c.getContext('2d');
          ctx.fillStyle = 'white'; ctx.fillRect(0,0,800,600);
          ctx.fillStyle = 'red'; ctx.fillRect(0,0,80,600);
          ctx.fillStyle = 'blue'; ctx.fillRect(720,0,80,600);
          ctx.fillStyle = 'black'; ctx.fillRect(310,225,180,150);
          return c.toDataURL().split(',')[1];
        }""")
        upload.set_input_files({"name":"edges.png","mimeType":"image/png","buffer":base64.b64decode(bordered)})
        expect(save).to_be_hidden()
        edit = panel.get_by_role("button", name="Кадрувати")
        edit.click()
        zoom = panel.get_by_role("slider", name="Масштаб")
        expect(zoom).to_have_value("100")
        zoom.press("PageUp")
        page.keyboard.press("Escape")
        expect(edit).to_be_focused()
        expect(save).to_be_hidden()
        edit.click()
        expect(zoom).to_have_value("100")
        zoom.evaluate("z => { z.value = 200; z.dispatchEvent(new Event('input')) }")
        preview = panel.locator(".crop-preview")
        before = preview.evaluate("c => c.toDataURL()")
        preview.press("ArrowLeft")
        assert preview.evaluate("c => c.toDataURL()") != before
        preview.press("ArrowRight")
        assert preview.evaluate("c => c.toDataURL()") == before
        box = preview.bounding_box()
        x,y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
        page.mouse.move(x,y)
        page.mouse.down()
        page.mouse.move(x+15,y)
        page.mouse.up()
        assert preview.evaluate("c => c.toDataURL()") != before
        done = panel.get_by_role("button", name="Готово")
        expect(done).to_be_in_viewport(ratio=.99)
        done.click()
        expect(save).to_be_visible()
        assert panel.locator("#cutout").evaluate("""c => {
          const p = c.getContext('2d');
          return c.width === 400 && c.height === 300 &&
            p.getImageData(0,0,1,1).data[3] === 0 &&
            p.getImageData(200,150,1,1).data[3] === 255;
        }""")
        with page.expect_download() as event:
            save.click()
        assert struct.unpack(">II",event.value.path().read_bytes()[16:24]) == (400,300)
        edit.click()
        expect(zoom).to_have_value("200")
        zoom.press("Home")
        panel.get_by_role("button", name="Скасувати").click()
        expect(save).to_be_visible()
        edit.click()
        expect(zoom).to_have_value("200")
        panel.get_by_role("button", name="Скинути").click()
        expect(zoom).to_have_value("100")
        done.click()
        expect(save).to_be_hidden()
        upload.set_input_files({"name":"bad.png","mimeType":"image/png","buffer":b"bad"})
        expect(save).to_be_hidden()
        expect(share).to_be_hidden()
        expect(panel.locator("canvas")).to_have_count(0)
        page.keyboard.press("Escape")
        expect(prepare).to_be_focused()
        file = dialog.locator("input")
        canvas = dialog.locator('canvas[data-item3d-ready="1"]')
        status = dialog.locator("[role=status]")
        def select(data):
            file.set_input_files({"name":"private.glb", "mimeType":"model/gltf-binary", "buffer":data})
        select(b"broken")
        expect(status).to_contain_text("Потрібен GLB")
        expect(canvas).to_have_count(0)
        select(model)
        expect(canvas).to_be_visible(timeout=30000)
        expect(status).to_be_empty()
        expect(dialog.locator(".item-tryon")).to_be_hidden()
        right = dialog.get_by_role("button", name="Повернути праворуч")
        expect(right).to_be_in_viewport(ratio=.99)
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth && d.scrollHeight <= d.clientHeight")
        before = canvas.screenshot()
        right.click()
        assert canvas.screenshot() != before
        select(external_buffer(model))
        expect(status).to_contain_text("Потрібен GLB")
        expect(canvas).to_be_visible()
        page.emulate_media(color_scheme="light")
        page.set_viewport_size({"width":390,"height":844})
        select(model)
        expect(status).to_be_empty()
        expect(canvas).to_have_count(1)
        expect(dialog.locator(".item-turn")).to_have_count(1)
        page.keyboard.press("Escape")
        expect(launch).to_be_focused()
        launch.click()
        expect(canvas).to_have_count(0)
        dialog.get_by_role("button", name="Закрити").click()
        assert not any(method != "GET" or "example.invalid" in url or "private.glb" in url
                       for method, url in requests), requests
        assert not errors, errors
        browser.close()



def fitting(port, model):
    from chat_flow import register
    base = f"http://127.0.0.1:{port}"
    user = register(port, "studio_fit")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width":390,"height":844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name":k, "value":v, "url":base} for k,v in user.cookies.items()])
        errors, unexpected = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.context.on("request", lambda r: unexpected.append(r.url)
                if r.method != "GET" or not r.url.startswith((base + "/", "blob:" + base + "/")) else None)
        page.add_init_script("""Object.defineProperty(navigator,'connection',{value:{saveData:true}});
            navigator.mediaDevices.getUserMedia = () => {window.asked = true; throw Error('camera');};""")
        page.goto(base + "/marketplace?cat=items")
        page.locator(".studio-open").click()
        dialog = page.locator(".studio-viewer")
        fit = dialog.locator(".item-tryon")
        expect(fit).to_be_hidden()
        dialog.locator("input[type=file]").set_input_files(
            {"name":"sample.glb","mimeType":"model/gltf-binary","buffer":model})
        expect(fit).to_be_visible(timeout=30000)
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth && d.scrollHeight <= d.clientHeight")
        fit.click()
        preview = page.locator(".jacket-preview")
        avatar = preview.locator("canvas[data-avatar3d-ready='1']")
        expect(avatar).to_be_visible(timeout=30000)
        expect(avatar).to_have_attribute("data-jacket-fit", "skinned")
        assert json.loads(avatar.get_attribute("data-avatar-config"))["top"] == "jacket"
        assert not page.evaluate("!!window.asked")
        assert len(page.context.pages) == 1
        assert page.url == base + "/marketplace?cat=items"
        page.keyboard.press("Escape")
        expect(fit).to_be_focused()
        expect(dialog.locator("canvas")).to_be_visible()
        # Try on immediately with an unsaved body change in the wardrobe.
        page.goto(base + "/avatar")
        page.set_viewport_size({"width":320, "height":568})
        choose = page.locator("#wardrobe-jacket")
        file = page.locator("#wardrobe-jacket-file")
        expect(choose).to_be_visible(timeout=20000)
        page.locator("#avatar-build").evaluate("""el => {
          el.value = "1.07";
          el.dispatchEvent(new Event("input", {bubbles:true}));
        }""")
        status = page.locator("#avatar-status").inner_text()
        page.on("request", lambda r: unexpected.append(r.url) if "/api/avatar/" in r.url else None)
        file.set_input_files({"name":"bad.txt","mimeType":"text/plain","buffer":b"bad"})
        expect(page.locator(".wardrobe-exports [role=status]")).to_contain_text("GLB")
        file.set_input_files({"name":"bad.glb","mimeType":"model/gltf-binary","buffer":b"bad"})
        expect(preview.locator("[role=status]")).to_contain_text("GLB", timeout=30000)
        with page.expect_file_chooser() as picker:
            preview.get_by_role("button", name="Інший GLB").click()
        # A missing avatar asset should not discard the corrected local file.
        page.route("**/static/models/top-jacket.glb", lambda route: route.abort("internetdisconnected"), times=1)
        picker.value.set_files({"name":"sample.glb","mimeType":"model/gltf-binary","buffer":model})
        retry = preview.get_by_role("button", name="Повторити")
        expect(retry).to_be_visible(timeout=30000)
        expect(preview.locator("[role=status]")).to_contain_text("з’єднання")
        assert preview.evaluate("d => d.scrollWidth <= d.clientWidth && d.scrollHeight <= d.clientHeight")
        retry.click()
        expect(avatar).to_be_visible(timeout=30000)
        expect(avatar).to_have_attribute("data-jacket-fit", "skinned")
        draft = json.loads(avatar.get_attribute("data-avatar-config"))
        assert draft["top"] == "jacket" and draft["build"] == 1.07
        photo = preview.get_by_role("button", name="Завантажити фото образу PNG")
        def capture():
            size = avatar.evaluate("el => [el.width, el.height]")
            with page.expect_download(timeout=30000) as saved:
                photo.click()
            assert saved.value.suggested_filename == "orysa-look.png"
            png = saved.value.path().read_bytes()
            assert png[:8] == b"\x89PNG\r\n\x1a\n"
            width, height = struct.unpack(">II", png[16:24])
            assert width == 1080 and height <= 1920
            assert abs(width / height - size[0] / size[1]) < .01
            assert avatar.evaluate("el => [el.width, el.height]") == size
            return png

        expect(photo).to_be_in_viewport(ratio=.99)
        # Recover after the browser fails to encode the first frame.
        page.evaluate("""() => {
          const encode = HTMLCanvasElement.prototype.toBlob;
          HTMLCanvasElement.prototype.toBlob = function(callback, ...args) {
            HTMLCanvasElement.prototype.toBlob = encode;
            callback(null);
          };
        }""")
        photo.click()
        expect(preview.locator("[role=status]")).to_contain_text("Не вдалося зберегти")
        expect(photo).to_be_enabled()
        jacket_photo = capture()
        expect(preview.locator("[role=status]")).to_contain_text("Образ не змінено")
        compare = preview.locator(".jacket-compare button")
        compare.first.click()
        expect(avatar).to_have_attribute("data-jacket-fit", "original")
        original_draft = json.loads(avatar.get_attribute("data-avatar-config"))
        assert original_draft["top"] == "tshirt" and original_draft["build"] == 1.07
        assert capture() != jacket_photo
        compare.last.click()
        expect(avatar).to_have_attribute("data-jacket-fit", "skinned")
        assert json.loads(avatar.get_attribute("data-avatar-config")) == draft
        assert preview.evaluate("d => d.scrollWidth <= d.clientWidth && d.scrollHeight <= d.clientHeight")
        page.keyboard.press("Escape")
        expect(choose).to_be_focused()
        expect(page.locator("#avatar-build")).to_have_value("1.07")
        assert page.locator("#avatar-status").inner_text() == status
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not unexpected, unexpected
        page.set_viewport_size({"width":390,"height":844})
        page.goto(base + "/tryon#item=jacket")
        original = page.evaluate("""async () => {
            const c = document.createElement('canvas');
            c.width=180; c.height=240;
            const ctx=c.getContext('2d');
            ctx.fillStyle='#e9dfef'; ctx.fillRect(0,0,180,240);
            const blob=await new Promise(done=>c.toBlob(done));
            return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        page.locator("#tryon-file").set_input_files(
            {"name":"backdrop.png","mimeType":"image/png","buffer":bytes(original)})
        expect(page.locator("#tryon-clear")).to_be_visible()
        glb = page.locator("#tryon-glb")
        item = page.locator("#tryon-item")
        def load(data):
            glb.set_input_files({"name":"sample.glb","mimeType":"model/gltf-binary","buffer":data})
        def pixels():
            return page.locator("#tryon-overlay").evaluate("""async c => {
              await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
              return c.toDataURL();
            }""")
        preset = pixels()
        load(model)
        expect(item).to_have_value("studio", timeout=20000)
        expect(page.locator(".tryon-mode")).to_be_hidden()
        front = pixels()
        assert front != preset
        brush = page.locator("#tryon-brush")
        palette = page.locator(".tryon-palette")
        undo = palette.get_by_role("button", name="Скасувати мазок")
        done = palette.get_by_role("button", name="Готово")
        overlay = page.locator("#tryon-overlay")
        brush.click()
        expect(undo).to_be_disabled()
        expect(page.locator("#tryon-compare")).to_be_hidden()
        palette.locator("input").fill("68")
        rect = overlay.bounding_box()
        x = rect["x"] + rect["width"]/2
        y = rect["y"] + rect["height"]/2
        loupe = page.locator(".tryon-loupe")
        expect(loupe).to_be_hidden()
        page.mouse.move(x-12, y)
        page.mouse.down()
        expect(loupe).to_be_visible()
        assert loupe.evaluate("c => [...c.getContext('2d').getImageData(120,120,1,1).data]") == [233,223,239,255]
        page.mouse.move(x+12, y, steps=6)
        page.mouse.up()
        expect(loupe).to_be_hidden()
        assert loupe.evaluate("c => c.getContext('2d').getImageData(120,120,1,1).data[3]") == 0
        corrected = pixels()
        assert corrected != front
        assert overlay.evaluate("c => [...c.getContext('2d').getImageData(360,480,1,1).data]") == [233,223,239,255]
        expect(page.locator("#tryon-x")).to_have_value("0")
        done.click()
        assert pixels() == corrected
        with page.expect_download() as edited:
            page.locator("#tryon-photo").click()
        assert edited.value.path().read_bytes() == base64.b64decode(corrected.split(",")[1])
        brush.click()
        undo.click()
        expect(undo).to_be_disabled()
        done.click()
        assert pixels() == front
        estimate = page.locator("#tryon-estimate")
        feedback = page.locator(".tryon-estimate-status")
        pose = page.locator("#tryon-pose")
        workers = []
        page.on("worker", lambda worker: workers.append(worker.url))
        pose.click()
        page.keyboard.press("Escape")
        assert not workers
        def run_pose():
            pose.click()
            page.locator(".confirm-sheet .btn-primary").click()
        run_pose()
        expect(feedback).to_contain_text("Плечі не видно", timeout=35000)
        assert workers and pixels() == front
        # Hold the worker response so cancellation is deterministic on fast CPUs.
        page.evaluate("""() => {
            window.NativeWorker = Worker;
            window.Worker = class extends NativeWorker {
                postMessage() {}
            };
        }""")
        run_pose()
        expect(pose).to_have_text("Скасувати")
        pose.click()
        page.evaluate("() => { window.Worker = NativeWorker; }")
        expect(feedback).to_be_empty()
        assert pixels() == front
        estimate.click()
        expect(feedback).to_contain_text("однотонний")
        assert pixels() == front
        align = page.locator("#tryon-align")
        tilt = page.locator("#tryon-roll")
        expect(align).to_have_text("За плечима")
        align.click()
        expect(page.locator("#tryon-photo")).to_be_disabled()
        overlay.click(position={"x":160, "y":120})
        overlay.click(position={"x":161, "y":121})
        expect(page.locator(".tryon-guide")).to_contain_text("Уточніть")
        overlay.click(position={"x":60, "y":100})
        expect(tilt).to_have_value("11")
        expect(page.locator("#tryon-photo")).to_be_enabled()
        adjusted = pixels()
        assert adjusted != front
        page.locator('.tryon-choices button[value="glasses"]').click()
        expect(align).to_have_text("За очима")
        expect(estimate).to_be_hidden()
        expect(pose).to_be_hidden()
        expect(tilt).to_have_value("0")
        page.get_by_role("button", name="Повернути мою річ").click()
        expect(item).to_have_value("studio")
        expect(tilt).to_have_value("11")
        assert pixels() == adjusted
        page.locator("#tryon-reset").click()
        expect(tilt).to_have_value("0")
        assert pixels() == front
        load(external_buffer(model))
        expect(page.locator(".tryon-studio [role=status]")).to_contain_text("Потрібен GLB")
        assert pixels() == front
        page.locator(".tryon-adjust summary").click()
        page.fill("#tryon-yaw", "30")
        rotated = pixels()
        assert rotated != front
        page.fill("#tryon-scale", "80")
        fitted = pixels()
        assert fitted != rotated
        page.locator("#tryon-compare").fill("0")
        assert pixels() != fitted
        with page.expect_download() as download:
            page.locator("#tryon-photo").click()
        assert download.value.path().read_bytes() == base64.b64decode(fitted.split(",")[1])
        page.set_viewport_size({"width":320, "height":568})
        page.evaluate("document.documentElement.dataset.theme = 'light'")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("button", name="Прибрати", exact=True).click()
        expect(item).to_have_value("glasses")
        expect(page.locator(".tryon-mode")).to_have_text("2D")
        def placement():
            return [page.input_value("#tryon-" + k) for k in ("x", "y", "yaw", "scale")]
        default = ["0", "0", "0", "100"]
        assert placement() == default
        load(model)
        expect(item).to_have_value("studio")
        assert placement() == default
        page.fill("#tryon-yaw", "30")
        page.fill("#tryon-scale", "80")
        page.fill("#tryon-x", "40")
        page.fill("#tryon-y", "-20")
        fitted = pixels()
        page.locator('.tryon-choices button[value="cap"]').click()
        expect(item).to_have_value("cap")
        expect(item.locator('[value="studio"]')).to_have_count(0)
        assert placement() == default
        page.fill("#tryon-scale", "120")
        page.fill("#tryon-x", "-30")
        cap = pixels()
        restore = page.get_by_role("button", name="Повернути мою річ")
        remove = page.locator(".tryon-studio").get_by_role("button", name="Прибрати")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        restore.click()
        expect(item).to_have_value("studio")
        assert placement() == ["40", "-20", "30", "80"]
        assert pixels() == fitted
        remove.click()
        expect(item).to_have_value("cap")
        assert pixels() == cap
        page.locator('.tryon-choices button[value="jacket"]').click()
        assert placement() == default
        page.fill("#tryon-scale", "90")
        page.locator('.tryon-choices button[value="cap"]').click()
        assert pixels() == cap
        page.locator("#tryon-file").set_input_files(
            {"name":"next.png","mimeType":"image/png","buffer":bytes(original)})
        expect(page.locator("#tryon-scale")).to_have_value("100")
        assert placement() == default
        page.locator('.tryon-choices button[value="jacket"]').click()
        assert placement() == default
        expect(restore).to_have_count(0)
        expect(remove).to_be_hidden()
        load(model)
        expect(item).to_have_value("studio")
        page.locator('.tryon-choices button[value="jacket"]').click()
        remove.click()
        expect(item).to_have_value("jacket")
        expect(restore).to_have_count(0)
        load(model)
        expect(item).to_have_value("studio")
        # Landscape source with a centred 180x240 crop. A single off-centre
        # silhouette with a sloping shoulder line and high-contrast backdrop.
        sample = page.evaluate("""async () => {
            const c = document.createElement("canvas");
            c.width=320; c.height=240;
            const ctx=c.getContext("2d");
            ctx.fillStyle="#eee"; ctx.fillRect(0,0,320,240);
            ctx.translate(70,0);
            ctx.fillStyle="#443955";
            ctx.beginPath(); ctx.ellipse(78,43,17,23,0,0,7); ctx.fill();
            ctx.fillRect(70,58,16,25);
            ctx.beginPath(); ctx.moveTo(70,70); ctx.lineTo(37,77);
            ctx.lineTo(31,230); ctx.lineTo(123,230); ctx.lineTo(119,85);
            ctx.lineTo(86,71); ctx.closePath(); ctx.fill();
            const blob=await new Promise(done=>c.toBlob(done));
            return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        page.fill("#tryon-scale", "130")
        page.locator("#tryon-file").set_input_files(
            {"name":"shape.png","mimeType":"image/png","buffer":bytes(sample)})
        expect(page.locator("#tryon-scale")).to_have_value("100")
        before_fit = pixels()
        expect(feedback).to_be_empty()
        expect(tilt).to_have_value("0")
        estimate.click()
        expect(feedback).to_contain_text("Приблизна посадка")
        assert 2 <= int(tilt.input_value()) <= 12, tilt.input_value()
        assert pixels() != before_fit
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#tryon-reset").click()
        assert pixels() == before_fit
        # Pale fabric on a near-white backdrop. The shoulders slope down
        # gradually, so their upper edge must not count as part of the head.
        for cropped in (False, True):
            pale = page.evaluate("""cropped => {
                const c = document.createElement("canvas");
                c.width=180; c.height=240;
                const ctx=c.getContext("2d");
                ctx.fillStyle="#fafafa"; ctx.fillRect(0,0,180,240);
                ctx.fillStyle="#61453b";
                ctx.beginPath(); ctx.ellipse(94,34,22,30,0,0,7); ctx.fill();
                ctx.fillRect(78,50,26,24);
                ctx.fillStyle="#e0dedc";
                ctx.beginPath(); ctx.moveTo(78,60); ctx.lineTo(cropped ? -8 : 30,86);
                ctx.lineTo(cropped ? -8 : 22,210); ctx.lineTo(cropped ? 188 : 156,210);
                ctx.lineTo(cropped ? 188 : 148,86); ctx.lineTo(104,60); ctx.closePath(); ctx.fill();
                return c.toDataURL().split(",")[1];
            }""", cropped)
            page.fill("#tryon-scale", "130")
            page.locator("#tryon-file").set_input_files(
                {"name":"pale.png","mimeType":"image/png","buffer":base64.b64decode(pale)})
            expect(page.locator("#tryon-scale")).to_have_value("100")
            unadjusted = pixels()
            estimate.click()
            if cropped:
                expect(feedback).to_contain_text("однотонний")
                assert pixels() == unadjusted
            else:
                expect(feedback).to_contain_text("Приблизна посадка")
                assert abs(int(tilt.input_value())) <= 3
                assert pixels() != unadjusted
        if len(sys.argv) > 2:
            page.fill("#tryon-scale", "130")
            page.locator("#tryon-file").set_input_files(sys.argv[2])
            expect(page.locator("#tryon-scale")).to_have_value("100")
            initial = pixels()
            run_pose()
            expect(feedback).to_contain_text("Перевірте посадку", timeout=35000)
            assert pixels() != initial
            page.locator('.tryon-choices button[value="hoodie"]').click()
            mode = page.locator(".tryon-mode")
            mode.click()
            expect(mode).to_have_text("3D", timeout=30000)
            neutral = pixels()
            pose.click()
            sheet = page.locator(".confirm-sheet")
            expect(sheet).to_contain_text("руки для рукавів")
            sheet.locator(".btn-primary").click()
            expect(feedback).to_contain_text("Перевірте посадку", timeout=35000)
            posed = pixels()
            assert posed != neutral
            brush.click()
            expect(done).to_be_in_viewport(ratio=.99)
            palette.locator("input").fill("38")
            r = overlay.bounding_box()
            page.mouse.move(r["x"]+r["width"]*.46, r["y"]+r["height"]*.74)
            page.mouse.down()
            expect(loupe).to_be_in_viewport(ratio=.99)
            page.mouse.up()
            expect(loupe).to_be_hidden()
            assert pixels() != posed
            done.click()
            page.locator("#tryon-reset").click()
            assert pixels() == neutral
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
        expect(restore).to_have_count(0)
        expect(remove).to_be_hidden()
        assert not page.evaluate("!!window.asked")
        assert not errors and not unexpected, (errors, unexpected)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            model = Path(sys.argv[1]).read_bytes()
            fitting(server.server_port, model)
            check(f"http://127.0.0.1:{server.server_port}", model)
        finally:
            server.shutdown()
            server.server_close()
