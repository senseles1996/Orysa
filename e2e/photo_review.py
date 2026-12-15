"""Local image review on a temporary Orysa instance with synthetic pixels."""
from pathlib import Path
from shutil import which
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
        errors, posts = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: posts.append(r) if r.method == "POST" else None)
        page.goto(url + "/photo3d")
        page.locator('#photo3d-preview[data-avatar3d-ready="1"]').wait_for(timeout=90000)
        form = page.locator("#photo3d-confirm")
        upload = page.locator("#photo3d-file")
        consent = page.locator("#photo3d-consent")
        submit = form.locator("[type=submit]")
        expect(form).to_be_hidden()
        expect(upload).to_be_disabled()
        consent.check()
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
        upload.set_input_files(photo)
        expect(form).to_be_visible(timeout=12000)
        assert not upload.input_value()
        hair = page.locator("#photo3d-hair-style")
        hair.select_option("short")
        form.locator('[data-photo3d-variant="0.5"]').click()
        expect(hair).to_have_value("short")
        framing, compare = page.locator(".photo-stage button").all()
        framing.click()
        expect(framing).to_have_text("Обличчя")
        framing.click()
        compare.click()
        expect(submit).to_be_disabled()
        compare.click()
        expect(submit).to_be_enabled()
        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        consent.uncheck()
        expect(form).to_be_hidden()
        expect(submit).to_be_disabled()
        consent.check()
        page.evaluate("""window.OrysaFaceLandmarker = {
          detect: () => new Promise(resolve => window.finishDetection=resolve)
        }""")
        upload.set_input_files(photo)
        for _ in range(100):
            if page.evaluate("Boolean(window.finishDetection)"):
                break
            page.wait_for_timeout(50)
        consent.uncheck()
        page.evaluate("window.finishDetection(null)")
        expect(form).to_be_hidden()
        assert not posts, posts
        consent.check()
        page.evaluate("window.OrysaFaceLandmarker.detect=()=>null")
        upload.set_input_files(photo)
        expect(form).to_be_visible()
        form.locator("button.btn-secondary").last.click()
        expect(form).to_be_hidden()
        upload.set_input_files(photo)
        expect(form).to_be_visible()
        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/photo3d")) as saved:
            submit.click()
        assert saved.value.status == 200
        expect(page.locator("h1")).to_contain_text("Образ оновлено")
        assert len(posts) == 1
        data = parse_qs(posts[0].post_data)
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
