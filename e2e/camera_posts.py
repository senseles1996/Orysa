"""Exercise photo and short video attachments with a synthetic camera."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    user = register(port, "camera_demo")
    user.post_json("/groups", {"name":"Мода", "slug":"fashion"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"),
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = browser.new_page(locale="uk-UA", viewport={"width":320,"height":640}, service_workers="block")
        page.context.add_cookies([{"name":k,"value":v,"url":url} for k,v in user.cookies.items()])
        page.add_init_script("""Object.defineProperty(navigator,'connection',{value:{saveData:true}});
          window.tracks = [];
          const media = navigator.mediaDevices, get = media.getUserMedia.bind(media);
          media.getUserMedia = async opts => {
            // Chromium's fake camera has no facingMode. Simulate a second lens.
            if (opts.video.facingMode?.exact) {
              window.side = opts.video.facingMode.exact;
              delete opts.video.facingMode;
            }
            const stream = await get(opts);
            tracks.push(...stream.getTracks());
            return stream;
          };""")
        errors, posts = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url.endswith("/posts") else None)
        for path in ("/", "/groups/fashion"):
            page.goto(url+path)
            if path == "/":
                page.locator(".composer-open").click()
            form = page.locator(".composer-form")
            form.locator("[name=body]").fill("Тест")
            launch = form.locator(".composer-camera")
            launch.click()
            dialog = page.locator(".lens-dialog")
            expect(dialog.locator("canvas")).to_be_visible(timeout=15000)
            assert dialog.evaluate("d=>d.scrollWidth <= d.clientWidth")
            dialog.get_by_label("Змінити камеру").click()
            expect(dialog.get_by_label("Змінити камеру")).to_be_enabled()
            assert page.evaluate("side === 'environment' && tracks.length === 2 && tracks[0].readyState === 'ended'")
            dialog.get_by_text("Дзеркало").click()
            expect(dialog.get_by_text("Дзеркало")).to_have_attribute("aria-pressed","true")
            dialog.get_by_label("Повернути на 90°").click()
            dialog.locator("select").select_option(label="Чорно-білий")
            assert page.evaluate("""() => new Promise(resolve => {
              setTimeout(() => resolve(false), 5000);
              function check() {
              const c = document.querySelector('.lens-dialog canvas');
              const [r,g,b] = c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;
              if (c.width < c.height && r === g && g === b && r > 0) resolve(true);
              else requestAnimationFrame(check);
              }
              check();
            })""")
            dialog.get_by_text("Фото", exact=True).click()
            image = form.locator(".attachment-preview img")
            expect(image).to_be_visible()
            assert image.evaluate("async i=>{await i.decode();return i.naturalWidth < i.naturalHeight}")
            assert page.evaluate("tracks.every(t=>t.readyState==='ended')")
            launch.click()
            dialog.get_by_text("Відео без звуку").click()
            page.wait_for_timeout(800)
            dialog.get_by_text("Зупинити").click()
            expect(form.locator(".attachment-preview video")).to_be_visible()
            assert form.evaluate("f=>f.elements.image.files[0].size>0 && f.checkValidity()")
            expect(form.locator("[name=body]")).to_have_value("Тест")
            launch.click()
            expect(dialog.locator("canvas")).to_be_visible()
            page.keyboard.press("Escape")
            expect(dialog).to_have_count(0)
            assert page.evaluate("tracks.every(t=>t.readyState==='ended')")
        assert not errors and not posts, (errors, posts)
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
