"""Local image review on a temporary Orysa instance with synthetic pixels."""
from pathlib import Path
from shutil import which
import os
import sys
import tempfile
import threading
from urllib.parse import parse_qs

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check_photo(port):
    owner = Client(port)
    assert owner.request("POST", "/register", data={
        "username": "photo_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
        errors, posts, outside, assets = [], [], [], []
        analyzing = False
        def audit(req):
            if not req.url.startswith((url + "/", "data:", "blob:")):
                outside.append(req.method)
            if analyzing and req.url.startswith(url + "/") and not (
                req.method == "GET" and (req.url.startswith(url + "/static/") or req.url == url + "/api/poll")
            ):
                outside.append(req.method)
            if "/static/vendor/mediapipe" in req.url or "/static/face_landmarker" in req.url:
                assets.append(req.method)
        page.context.on("request", audit)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: posts.append(r) if r.method == "POST" else None)
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/photo3d", wait_until="domcontentloaded")
        page.locator('#photo3d-preview[data-avatar3d-ready="1"]').wait_for(timeout=90000)
        form = page.locator("#photo3d-confirm")
        upload = page.locator("#photo3d-file")
        consent = page.locator("#photo3d-consent")
        submit = form.locator("[type=submit]")
        expect(form).to_be_hidden()
        expect(upload).to_be_disabled()
        choose = page.locator(".photo-choose")
        cancel = page.locator(".photo-cancel")
        manual = page.locator(".photo-manual")
        expect(manual).to_be_hidden()
        expect(choose).to_be_disabled()
        licenses = page.locator(".photo-licenses")
        summary = licenses.locator("summary")
        summary.press("Enter")
        for filename in ("face-LICENSE.txt", "face-NOTICE.txt"):
            with page.expect_download() as download:
                licenses.locator(f'[download="{filename}"]').click()
            assert download.value.suggested_filename == filename
            assert download.value.path().read_bytes() == (ROOT / "static" / filename).read_bytes()
        summary.press("Enter")
        expect(consent).not_to_be_checked()
        expect(choose).to_be_disabled()
        assert not posts and not outside and not assets
        consent.check()
        expect(choose).to_be_disabled()
        expect(upload).to_be_disabled()
        page.locator("#photo3d-own").check()
        pixels = page.evaluate("""async () => {
          const canvas = document.createElement('canvas');
          canvas.width=120; canvas.height=200;
          const c=canvas.getContext('2d');
          c.fillStyle='#222'; c.fillRect(0,0,120,200);
          c.fillStyle='#c68642'; c.fillRect(38,50,44,110);
          const blob=await new Promise(done=>canvas.toBlob(done));
          return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        photo = {"name": "private.png", "mimeType": "image/png", "buffer": bytes(pixels)}
        with page.expect_file_chooser() as picker:
            choose.click()
        analyzing = True
        assert not assets
        picker.value.set_files(photo)
        expect(manual).to_be_visible(timeout=16000)
        expect(form).to_be_hidden()
        expect(page.locator("#photo3d-status")).to_contain_text("не знайдено")
        manual.press("Enter")
        expect(form).to_be_visible()
        expect(page.locator("#photo3d-source")).to_have_value("manual")
        expect(choose).to_have_text("Змінити фото")
        assert not upload.input_value()
        # Run the pinned SDK with the real editor before exercising cancellation doubles.
        page.evaluate("window.synthetic = " + (ROOT / "e2e/synthetic_portrait.js").read_text())
        def portrait(count, shade=None):
            data = page.evaluate("""async ([n, shade]) => {
              const canvas = synthetic(n);
              if (shade) {
                const ctx = canvas.getContext("2d");
                ctx.fillStyle = "rgba(0,0,0,.65)";
                ctx.fillRect(shade === "right" ? 256 : 0, 0, shade === "both" ? 512 : 256, 512);
              }
              const blob = await new Promise(done => canvas.toBlob(done));
              return Array.from(new Uint8Array(await blob.arrayBuffer()));
            }""", [count, shade])
            return {"name":"synthetic.png", "mimeType":"image/png", "buffer":bytes(data)}

        single = portrait(1)
        # Capture dimensions only, never the decoded pixels or the file.
        page.evaluate("""() => {
          const decode = window.createImageBitmap.bind(window);
          window.decodeWidths = [];
          window.createImageBitmap = async (input, ...args) => {
            if (input instanceof File) decodeWidths.push(null);
            const bitmap = await decode(input, ...args);
            if (input instanceof File) decodeWidths[decodeWidths.length - 1] = bitmap.width;
            return bitmap;
          };
        }""")
        source = page.locator("#photo3d-source")
        status = page.locator("#photo3d-status")
        expect(status).to_contain_text("зі збереженого образу")
        # A 12,000 x 8,000 header must be refused before allocating a bitmap.
        giant = bytearray(single["buffer"])
        giant[16:24] = (12000).to_bytes(4, "big") + (8000).to_bytes(4, "big")
        upload.set_input_files({**single, "buffer": bytes(giant)})
        expect(status).to_contain_text("Не вдалося прочитати")
        assert page.evaluate("decodeWidths.length === 0")
        large = page.evaluate("""async () => {
          const c=document.createElement("canvas");
          c.width=c.height=2048;
          c.getContext("2d").drawImage(synthetic(1),0,0,2048,2048);
          const b=await new Promise(done=>c.toBlob(done,"image/jpeg",0.9));
          return Array.from(new Uint8Array(await b.arrayBuffer()));
        }""")
        upload.set_input_files({"name":"large.jpg","mimeType":"image/jpeg","buffer":bytes(large)})
        expect(source).to_have_value("mediapipe-on-device", timeout=12000)
        assert page.evaluate("decodeWidths") == [512]
        # Each rejection must replace an existing estimate. Uniform dimming
        # is a control for the contrast gate, not a color accuracy test.
        for side in ("left", "right"):
            upload.set_input_files(portrait(1, side))
            expect(status).to_contain_text("рівномірному освітленні", timeout=12000)
            expect(form).to_be_hidden()
            expect(upload).to_have_value("")
            assert not posts and not outside
            upload.set_input_files(portrait(1, "both"))
            expect(form).to_be_visible(timeout=12000)
            expect(source).to_have_value("mediapipe-on-device")
        # Simulate a mobile lifecycle transition with a real running worker.
        def background():
            page.evaluate("""() => {
              Object.defineProperty(document, "hidden", {configurable:true, value:true});
              document.dispatchEvent(new Event("visibilitychange"));
              document.dispatchEvent(new Event("freeze"));
              delete document.hidden;
              document.dispatchEvent(new Event("visibilitychange"));
            }""")

        with page.expect_worker() as pending:
            upload.set_input_files(single)
        with pending.value.expect_event("close"):
            background()
        expect(status).to_contain_text("зупинено у фоні")
        expect(form).to_be_hidden()
        expect(upload).to_have_value("")
        expect(choose).to_be_enabled()
        expect(consent).to_be_checked()
        expect(cancel).to_be_hidden()
        # Revoke while the real worker is loading. No stale worker may survive.
        with page.expect_worker() as pending:
            upload.set_input_files(single)
        with pending.value.expect_event("close"):
            consent.uncheck()
        expect(form).to_be_hidden()
        consent.check()
        upload.set_input_files(portrait(2))
        expect(status).to_contain_text("кілька облич", timeout=12000)
        expect(form).to_be_hidden()
        # A corrupt JS module must be rejected before its top-level code runs.
        for asset in ("face-wasm-1.4.0.js", "face-vision-1.4.0.js", "face-wasm-1.4.0.wasm",
                      "face_landmarker.task", None):
            model = "**/" + (asset or "face_landmarker.task") + "*"
            intercepted = []
            def break_asset(route):
                intercepted.append(True)
                if asset:
                    route.fulfill(body=b"throw Error('untrusted')",content_type="text/javascript")
                else:
                    route.abort()
            page.context.route(model, break_asset)
            upload.set_input_files(single)
            expect(manual).to_be_visible(timeout=16000)
            expect(status).to_contain_text("перевірити")
            expect(form).to_be_hidden()
            expect(submit).to_be_disabled()
            expect(source).to_have_value("")
            page.context.unroute(model)
            assert len(intercepted) == 1
        if os.getenv("ORYSA_PHOTO_SHOTS"):
            page.wait_for_timeout(1000)
            page.locator(".photo-stage").screenshot(path=str(Path(os.environ["ORYSA_PHOTO_SHOTS"])/"before.png"))
        upload.set_input_files(single)
        expect(source).to_have_value("mediapipe-on-device", timeout=12000)
        if os.getenv("ORYSA_PHOTO_SHOTS"):
            page.wait_for_timeout(1000)
            page.locator(".photo-stage").screenshot(path=str(Path(os.environ["ORYSA_PHOTO_SHOTS"])/"after.png"))
        analyzing = False
        assert not posts and not outside, "Unexpected network traffic"
        assert page.evaluate("""async () => {
          const keys = await caches.keys();
          return !keys.length && !(await indexedDB.databases()).length &&
            !Object.keys(localStorage).some(k=>/landmark|biometric|photo3d/i.test(k));
        }""")
        upload.set_input_files(photo)
        expect(status).to_contain_text("не знайдено", timeout=12000)
        expect(form).to_be_hidden()
        manual.click()
        expect(source).to_have_value("manual")
        undo = page.locator(".photo-history[data-action=undo]")
        redo = page.locator(".photo-history[data-action=redo]")
        expect(undo).to_be_disabled()
        expect(redo).to_be_disabled()
        colors = form.locator(".photo-colors")
        expect(colors).to_have_count(2)
        expect(page.locator("#photo3d-skin")).to_be_hidden()
        expect(page.locator("#photo3d-hair-color")).to_be_hidden()
        for group, field, count in [(colors.first, "#photo3d-skin", 8),
                                    (colors.last, "#photo3d-hair-color", 10)]:
            buttons = group.get_by_role("button")
            expect(buttons).to_have_count(count)
            original = page.locator(field).input_value()
            choice = buttons.last
            choice.focus()
            choice.press("Space")
            expect(choice).to_have_attribute("aria-pressed", "true")
            expect(group.locator(".photo-value")).to_have_text(choice.get_attribute("aria-label"))
            undo.click()
            expect(page.locator(field)).to_have_value(original)
            redo.click()
            expect(choice).to_have_attribute("aria-pressed", "true")
            undo.click()
        hair = page.locator("#photo3d-hair-style")
        profile = page.locator("#photo3d-root").evaluate("el => JSON.parse(el.dataset.config)")
        color = page.locator("#photo3d-hair-color")
        different = "long" if profile["hair_style"] != "long" else "short"
        hair.select_option(different)
        swatches = colors.last.locator("button")
        index = color.evaluate("(el, saved) => [...el.options].findIndex(o => o.value !== saved)",
                               profile["hair_color"])
        assert index >= 0
        swatches.nth(index).click()
        custom = color.input_value()
        width = page.locator("#photo3d-face-width")
        width.fill("1.115")
        restore_hair = form.locator(".photo-restore-hair")
        restore_hair.press("Enter")
        expect(hair).to_have_value(profile["hair_style"])
        expect(color).to_have_value(profile["hair_color"])
        expect(width).to_have_value("1.115")
        expect(restore_hair).to_be_disabled()
        undo.click()
        expect(color).to_have_value(custom)
        expect(hair).to_have_value(different)
        expect(width).to_have_value("1.115")
        redo.click()
        expect(restore_hair).to_be_disabled()
        hair.select_option("short")
        form.locator('[data-photo3d-variant="0.5"]').click()
        expect(hair).to_have_value("short")
        adjustments = form.locator(".photo-adjustment")
        expect(adjustments).to_have_count(5)
        width = page.locator("#photo3d-face-width")
        initial = width.input_value()
        width.evaluate("""el => {
            for (const value of [0.95, 1.05, 1.10]) {
                el.value = value;
                el.dispatchEvent(new Event('input', {bubbles:true}));
            }
            el.dispatchEvent(new Event('change', {bubbles:true}));
        }""")
        undo.click()
        expect(width).to_have_value(initial)
        width.fill("1.135")
        expect(width).to_have_attribute("aria-valuetext", "113,5%")
        background()
        expect(form).to_be_visible()
        expect(width).to_have_value("1.135")
        expect(undo).to_be_enabled()
        expect(form.locator('[data-photo3d-variant][aria-pressed=true]')).to_have_count(0)
        form.locator('[data-photo3d-variant="1.3"]').click()
        undo.click()
        expect(width).to_have_value("1.135")
        expect(width).to_have_attribute("aria-valuetext", "113,5%")
        expect(hair).to_have_value("short")
        expect(adjustments.first.locator("button")).to_be_enabled()
        redo.click()
        expect(form.locator('[data-photo3d-variant="1.3"]')).to_have_attribute("aria-pressed", "true")
        undo.click()
        build = page.locator("#photo3d-build")
        build.fill("1.08")
        expect(redo).to_be_disabled()
        adjustments.first.locator("button").click()
        undo.click()
        expect(width).to_have_value("1.135")
        redo.click()
        expect(width).to_have_value(initial)
        expect(build).to_have_value("1.08")
        expect(form.locator('[data-photo3d-variant="0.5"]')).to_have_attribute("aria-pressed", "true")
        adjustments.last.locator("button").click()
        expect(build).to_have_value("1")
        framing, compare = page.locator(".photo-stage button.btn").all()
        expect(framing).to_have_text("Обличчя")
        framing.click()
        expect(framing).to_have_text("На повний зріст")
        compare.scroll_into_view_if_needed()
        touch = page.context.new_cdp_session(page)
        touch.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
        for end in ("touchEnd", "touchCancel"):
            box = compare.bounding_box()
            point = {"x": box["x"] + box["width"]/2, "y": box["y"] + box["height"]/2}
            touch.send("Input.dispatchTouchEvent", {"type":"touchStart", "touchPoints":[point]})
            expect(submit).to_be_disabled()
            touch.send("Input.dispatchTouchEvent", {"type":end, "touchPoints":[]})
            expect(submit).to_be_enabled()
            expect(undo).to_be_enabled()
        touch.send("Emulation.setTouchEmulationEnabled", {"enabled": False})
        touch.detach()
        compare.hover()
        page.mouse.down()
        expect(submit).to_be_disabled()
        expect(undo).to_be_disabled()
        page.mouse.up()
        expect(submit).to_be_enabled()
        expect(undo).to_be_enabled()
        # Interrupted holds restore editing even without a normal release.
        compare.hover()
        page.mouse.down()
        expect(submit).to_be_disabled()
        background()
        expect(submit).to_be_enabled()
        page.mouse.up()
        expect(submit).to_be_enabled()
        compare.press("Enter")
        expect(submit).to_be_disabled()
        expect(undo).to_be_disabled()
        compare.click()
        expect(undo).to_be_enabled()
        expect(submit).to_be_enabled()
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert form.locator("[data-photo3d-variant]").evaluate_all("""buttons =>
                buttons.every(b => b.scrollWidth <= b.clientWidth && b.offsetHeight >= 44)""")
        consent.uncheck()
        expect(form).to_be_hidden()
        expect(submit).to_be_disabled()
        consent.check()
        page.evaluate("""window.OrysaFaceLandmarker = {
          detect: bitmap => { window.pendingPhoto = bitmap; return new Promise(resolve => window.finishDetection=resolve); }
        }""")
        upload.set_input_files(photo)
        for _ in range(100):
            if page.evaluate("Boolean(window.finishDetection)"):
                break
            page.wait_for_timeout(50)
        expect(cancel).to_be_visible()
        expect(page.locator(".photo-stage")).to_have_attribute("aria-busy","true")
        # Freeze without visibilitychange. A late reply cannot restore the form.
        page.evaluate("document.dispatchEvent(new Event('freeze'))")
        assert page.evaluate("window.pendingPhoto.width === 0")
        page.evaluate("window.finishDetection({state:'multiple'}); window.finishDetection=null")
        expect(status).to_contain_text("зупинено у фоні")
        expect(form).to_be_hidden()
        upload.set_input_files(photo)
        for _ in range(100):
            if page.evaluate("Boolean(window.finishDetection)"):
                break
            page.wait_for_timeout(50)
        # Replace the pending image before the first detector resolves.
        page.evaluate("window.oldDetection=window.finishDetection; window.finishDetection=null")
        upload.set_input_files(photo)
        for _ in range(100):
            if page.evaluate("Boolean(window.finishDetection)"):
                break
            page.wait_for_timeout(50)
        page.evaluate("window.oldDetection({state:'multiple'})")
        expect(page.locator(".photo-stage")).to_have_attribute("aria-busy","true")
        cancel.click()
        expect(choose).to_be_focused()
        expect(cancel).to_be_hidden()
        assert page.evaluate("window.pendingPhoto.width === 0")
        page.evaluate("window.finishDetection(null); window.finishDetection = null")
        expect(form).to_be_hidden()
        upload.set_input_files(photo)
        for _ in range(100):
            if page.evaluate("Boolean(window.finishDetection)"):
                break
            page.wait_for_timeout(50)
        consent.uncheck()
        assert page.evaluate("window.pendingPhoto.width === 0")
        page.evaluate("window.finishDetection(null)")
        expect(form).to_be_hidden()
        assert not posts, posts
        consent.check()
        # A stalled inference must not trigger estimation from an unchecked frame.
        page.evaluate("""() => { window.OrysaFaceLandmarker.detect = (bitmap, signal, palettes, ready) => {
          ready();
          window.pendingPhoto = bitmap;
          return new Promise(resolve => window.finishDetection = resolve);
        }; }""")
        upload.set_input_files(photo)
        expect(manual).to_be_visible(timeout=10000)
        expect(form).to_be_hidden()
        expect(source).to_have_value("")
        manual.click()
        page.evaluate("window.finishDetection({state:'multiple'})")
        expect(status).to_contain_text("зі збереженого образу")
        expect(cancel).to_be_hidden()
        expect(undo).to_be_disabled()
        expect(redo).to_be_disabled()
        expect(source).to_have_value("manual")
        assert page.evaluate("window.pendingPhoto.width === 0")
        with page.expect_file_chooser() as replacement:
            choose.click()
        replacement.value.set_files({"name":"bad.png", "mimeType":"image/png", "buffer":b"bad"})
        expect(page.locator("#photo3d-status")).to_contain_text("Не вдалося прочитати")
        expect(form).to_be_hidden()
        expect(choose).to_have_text("Вибрати фото")
        assert not posts
        page.evaluate("""() => {
          window.OrysaFaceLandmarker.detect=()=>null;
          window.FaceDetector=class { detect() {return [{},{}]} };
        }""")
        upload.set_input_files(photo)
        expect(page.locator("#photo3d-status")).to_contain_text("кілька облич")
        expect(form).to_be_hidden()
        offset = page.evaluate("""async () => {
          const canvas=document.createElement('canvas');
          canvas.width=400; canvas.height=200;
          const c=canvas.getContext('2d');
          c.fillStyle='#fff'; c.fillRect(0,0,400,200);
          c.fillStyle='#c68642'; c.fillRect(320,50,60,100);
          window.FaceDetector=class {
            detect() {return [{boundingBox:{x:320,y:50,width:60,height:100}}]}
          };
          const blob=await new Promise(done=>canvas.toBlob(done));
          return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        upload.set_input_files({**photo, "buffer": bytes(offset)})
        expect(form).to_be_visible()
        expect(page.locator("#photo3d-skin")).to_have_value("#c68642")
        expect(source).to_have_value("local-estimator-v2")
        assert not posts
        page.evaluate("() => {window.FaceDetector=class {detect(){throw Error('unavailable')}}}")
        upload.set_input_files(photo)
        expect(manual).to_be_visible()
        expect(form).to_be_hidden()
        manual.click()
        expect(form).to_be_visible()
        form.locator("button.btn-secondary").last.click()
        expect(form).to_be_hidden()
        upload.set_input_files(photo)
        manual.click()
        expect(form).to_be_visible()
        # Future changes to the editor must not silently expand the POST.
        form.evaluate("""f => {
          for (const name of ["landmarks", "exif", "face_width"]) {
            const field = document.createElement("input");
            field.type = "hidden";
            field.name = name;
            field.value = "unexpected";
            f.append(field);
          }
          const file = document.createElement("input");
          file.type = "file";
          file.name = "photo";
          f.append(file);
          f.requestSubmit();
          f.querySelector("[type=submit]").click();
        }""")
        expect(form).to_be_visible()
        assert not posts
        slider = page.locator("#photo3d-face-width")
        slider.fill("1.115")
        page.context.set_offline(True)
        try:
            submit.click()
            expect(status).to_contain_text("Немає зв’язку")
            expect(slider).to_have_value("1.115")
            assert not posts
        finally:
            page.context.set_offline(False)
        expect(status).to_contain_text("Зв’язок відновлено")
        expect(slider).to_have_value("1.115")
        assert not posts
        page.evaluate("""() => {
          const send = HTMLFormElement.prototype.submit;
          HTMLFormElement.prototype.submit = function() {
            if (!document.querySelector('#photo3d-confirm [type=submit]').disabled) {
              throw Error("Confirmation must lock before navigation");
            }
            return send.call(this);
          };
        }""")
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/photo3d")) as saved:
            submit.press("Enter")
        assert saved.value.status == 200
        expect(page.locator("h1")).to_contain_text("Образ оновлено")
        assert len(posts) == 1
        data = parse_qs(posts[0].post_data)
        assert data["face_width"] == ["1.115"]
        assert data["source"] == ["manual"]
        assert "unexpected" not in posts[0].post_data
        assert data["consent"] == data["own_photo"] == ["1"]
        assert set(data) == {"csrf_token", "consent", "own_photo", "source", "skin_tone",
                             "hair_color", "hair_style", "face_width", "face_length",
                             "jaw_width", "cheek_full", "build"}
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_photo(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
