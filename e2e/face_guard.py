"""Exercise delayed WASM and a missed deadline on two synthetic faces."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(server):
    base = f"http://127.0.0.1:{server.server_port}"
    owner = register(server.server_port, "guard_demo")
    blocked, release = threading.Event(), threading.Event()
    delays = [6.2, 26]

    class DelayedWasm(server.RequestHandlerClass):
        def serve_static(self, name):
            if name.endswith(".wasm") and delays:
                wait = delays.pop(0)
                if not delays:
                    blocked.set()
                if release.wait(wait):
                    # The client already terminated this worker.
                    self.close_connection = True
                    return
            return super().serve_static(name)

    server.RequestHandlerClass = DelayedWasm
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", reduced_motion="reduce", service_workers="block",
                                viewport={"width": 390, "height": 844})
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.add_init_script("Object.defineProperty(window, 'FaceDetector', {value: undefined})")
        errors, writes = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.context.on("request", lambda r: writes.append(r.method)
                        if r.method != "GET" or not r.url.startswith((base + "/", "data:", "blob:")) else None)
        # Enable routing so that the second request cannot use the browser's HTTP cache.
        page.context.route("**/*.wasm*", lambda route: route.continue_())
        page.goto(base + "/photo3d")
        page.evaluate("window.synthetic = " + Path(__file__).with_name("synthetic_portrait.js").read_text())
        pixels = page.evaluate("""async () => {
          const blob = await new Promise(done => synthetic(2).toBlob(done));
          return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        photo = {"name": "pair.png", "mimeType": "image/png", "buffer": bytes(pixels)}
        file = page.locator("#photo3d-file")
        consent = page.locator("#photo3d-consent")
        manual = page.locator(".photo-manual")
        form = page.locator("#photo3d-confirm")
        source = page.locator("#photo3d-source")
        status = page.locator("#photo3d-status")
        consent.check()
        page.locator("#photo3d-own").check()
        try:
            # This delay exceeded the former combined five-second timeout.
            file.set_input_files(photo)
            expect(status).to_contain_text("кілька облич", timeout=19000)
            assert delays == [26]
            expect(form).to_be_hidden()
            expect(manual).to_be_hidden()
            expect(source).to_have_value("")

            # A truly unavailable detector must not cause whole-image estimation.
            file.set_input_files(photo)
            expect(status).to_contain_text("перевірити", timeout=21000)
            assert blocked.is_set()
            expect(source).to_have_value("")
            expect(form).to_be_hidden()
            expect(file).to_have_value("")
            expect(page.locator(".photo-choose")).to_be_enabled()
            expect(form.locator("[type=submit]")).to_be_disabled()
            manual.press("Enter")
            expect(source).to_have_value("manual")
            expect(form).to_be_visible()
            assert form.evaluate("""form => {
              const saved = JSON.parse(document.querySelector('#photo3d-root').dataset.config);
              return ['skin_tone','hair_color','hair_style','face_width','face_length','jaw_width','cheek_full','build']
                .every(name => form.elements[name].value === String(saved[name]));
            }""")
            consent.uncheck()
            expect(form).to_be_hidden()
            expect(source).to_have_value("")
            expect(manual).to_be_hidden()
            expect(file).to_be_disabled()
            assert not errors and not writes, (errors, writes)
        finally:
            release.set()
            browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server)
        finally:
            server.shutdown()
            server.server_close()
