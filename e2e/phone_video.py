"""Exercise the on-device encoder in Chromium against disposable Orysa data."""
import os
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, tmp):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "phone_clips")
    source, mov, long = tmp / "sample.mp4", tmp / "camera.mov", tmp / "long.mov"
    ffmpeg = ["ffmpeg", "-nostdin", "-loglevel", "error"]
    subprocess.run(ffmpeg + [
        "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=24:duration=8",
        "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=44100:duration=8",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-threads", "2",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", str(source)
    ], check=True)
    assert source.stat().st_size > 4 * 1024**2
    subprocess.run(ffmpeg + ["-stream_loop", "4", "-i", str(source), "-c", "copy", str(mov)], check=True)
    assert mov.stat().st_size > 25 * 1024**2
    subprocess.run(ffmpeg + ["-f", "lavfi", "-i", "color=black:size=144x256:rate=3:duration=181",
                              "-c:v", "libx264", "-threads", "1", str(long)], check=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or which("chromium"),
                                     args=["--disable-dev-shm-usage"])
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844},
                                is_mobile=True, has_touch=True, service_workers="block", reduced_motion="reduce")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        errors, writes, workers = [], [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: writes.append(req.url) if req.method == "POST" else None)
        page.on("worker", lambda w: workers.append(w.url) if "local-video-worker.js" in w.url else None)
        page.goto(base + "/")
        form = page.locator(".composer-form")
        upload = form.locator('input[name="image"]')
        status = form.get_by_test_id("video-compression")
        action = form.get_by_test_id("video-compression-action")
        expect(upload).to_have_attribute("data-local-mov", "1")
        draft = form.locator("textarea[name=body]")
        page.locator(".fluid-plus").click()
        expect(page.locator("#fluid-create [data-create]")).to_have_count(3)
        page.locator('#fluid-create [data-create="post"]').click()
        with page.expect_file_chooser() as picker:
            form.locator(".file-btn").click()
        picker.value.set_files(source)
        draft.fill("Готово до публікації")
        expect(status).to_contain_text("540 × 960", timeout=60000)
        assert upload.evaluate("f => f.files[0].size") < source.stat().st_size
        assert form.evaluate("f => f.checkValidity()")
        assert len(workers) == 1
        action.click()
        assert upload.evaluate("f => f.files[0].size") == source.stat().st_size
        assert len(workers) == 1, "Restoring an original should not re-encode it"

        upload.set_input_files(long)
        expect(status).to_contain_text("180", timeout=15000)
        assert upload.evaluate("f => !f.checkValidity() && f.files[0].name === 'long.mov'")
        upload.set_input_files(mov)
        expect(form.locator(".attachment-preview video")).to_be_visible()
        expect(status).to_contain_text("540 × 960", timeout=60000)
        assert upload.evaluate(r"f => f.checkValidity() && /^video\/(mp4|webm)$/.test(f.files[0].type)")
        assert len(workers) == 3
        expect(draft).to_have_value("Готово до публікації")
        assert not errors and not writes, (errors, writes)

        # Validate actual playback and server compatibility, not just the displayed estimate.
        page.wait_for_function("document.querySelector('.attachment-preview video')?.readyState >= 1")
        video = form.locator(".attachment-preview video")
        assert abs(video.evaluate("v => v.duration") - 40) < .15
        expected = upload.evaluate("f => f.files[0].size")
        assert 0 < expected <= 25 * 1024**2
        with page.expect_response(lambda r: r.url == base + "/posts" and r.request.method == "POST") as response:
            form.locator('.composer-actions button[type="submit"]').click()
        assert response.value.status == 303, response.value.status
        assert writes.count(base + "/posts") == 1

        # A manual export over 4 MiB must not trigger the automatic encoder a second time.
        page.goto(base + "/")
        page.locator(".fluid-plus").click()
        page.locator('#fluid-create [data-create="post"]').click()
        form.get_by_test_id("video-edit").click()
        dialog = page.get_by_test_id("video-editor")
        expect(dialog.locator(".quick-pick")).to_have_text("Вибрати відео")
        assert dialog.evaluate("""d => [...d.querySelectorAll(':scope > button')]
                              .find(b => b.getClientRects().length)?.classList.contains('quick-pick')""")
        expect(dialog.locator("button.btn-primary")).to_be_hidden()
        dialog.locator('input[type="file"]').set_input_files(mov)
        expect(dialog.locator(".quick-pick")).to_have_text("Замінити відео")
        expect(dialog.locator(".cut-stage video")).to_be_visible()
        assert dialog.evaluate("""d => {const stage=d.querySelector('.cut-stage');
           return [...d.querySelectorAll('.oc-pro,.oc-open')].every(b =>
             stage.getBoundingClientRect().bottom <= b.getBoundingClientRect().top);
        }""")
        dialog.locator("button.btn-primary").click()
        expect(dialog.get_by_role("status")).to_contain_text("540 × 960", timeout=60000)
        dialog.locator("button.btn-primary").click()
        expect(dialog).to_have_count(0)
        assert upload.evaluate("f => f.checkValidity() && f.files[0].size > 4 * 1024**2")
        expect(status).to_have_count(0)
        assert len(workers) == 4

        # A delayed encoder may finish after replacing a selection. It must never overwrite it.
        page.add_init_script("""{
          const RealWorker = window.Worker;
          window.Worker = class extends RealWorker {
            postMessage(...args) {
              if (args[0].auto) {
                window.lastCompression = this;
                return;
              }
              super.postMessage(...args);
            }
          };
        }""")
        page.goto(base + "/")
        upload.set_input_files(source)
        assert not form.evaluate("f => f.checkValidity()")
        action.evaluate("b => b.click()")
        assert upload.evaluate("f => f.checkValidity() && f.files[0].name === 'sample.mp4'")
        upload.set_input_files(mov)
        action.evaluate("b => b.click()")
        assert not form.evaluate("f => f.checkValidity()")
        page.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
        assert not form.evaluate("f => f.checkValidity()")
        upload.set_input_files({"name": "new.png", "mimeType": "image/png",
                                "buffer": page.screenshot()})
        page.evaluate("""() => window.lastCompression.onmessage({data: {
          blob: new Blob(['stale'], {type:'video/mp4'}), metrics: {width: 10, height: 20}}})""")
        assert upload.evaluate("f => f.files[0].name === 'new.png' && f.checkValidity()")
        page.add_init_script("Object.defineProperty(window, 'VideoEncoder', {value: undefined})")
        page.goto(base + "/")
        upload.set_input_files(source)
        assert upload.evaluate("f => f.checkValidity() && f.files[0].name === 'sample.mp4'")
        upload.set_input_files(mov)
        assert not form.evaluate("f => f.checkValidity()")
        assert writes.count(base + "/posts") == 1
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(tmp / "phone.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, tmp)
        finally:
            server.shutdown()
            server.server_close()
