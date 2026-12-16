"""Usage: python e2e/triposr_studio.py http://127.0.0.1:PORT"""
import base64
import json
from pathlib import Path
from shutil import which
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
url = sys.argv[1]
assert urlsplit(url).hostname == "127.0.0.1"
source = base64.b64decode((root / "assets-b64/static/source-jacket.png.b64").read_bytes())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append((r.method, r.url)))
    page.emulate_media(color_scheme="dark")
    page.goto(url)
    start = page.locator("#start")
    transfer = page.locator("#transfer")
    private = page.locator("html").get_attribute("data-private")
    if private:
        expect(page.locator("#transfer-label")).to_contain_text(private)
        expect(transfer).not_to_be_checked()
    else:
        expect(transfer).to_be_hidden()
    sample = page.locator("#sample")
    expect(sample).to_be_visible()
    with page.expect_request("**/sample") as sent:
        sample.click()
    assert not sent.value.post_data_buffer
    assert sent.value.headers["x-orysa-transfer"] == "sample"
    expect(page.locator("#choose")).to_be_disabled()
    expect(page.locator("#status")).to_contain_text("Куртка Orysa готова", timeout=260000)
    expect(page.locator("#preview canvas")).to_be_visible()
    expect(page.locator("#toggle")).to_be_hidden()
    expect(page.locator("#save")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    picker = page.locator("#avatar-file")
    avatar = page.locator("#fitting canvas[data-jacket-fit=skinned][data-avatar3d-ready='1']")
    export = {"name":"orysa-avatar.gltf", "mimeType":"model/gltf+json", "buffer":b"{}"}
    picker.set_input_files(export)
    expect(page.locator("#avatar-info")).to_contain_text("експортований")
    expect(page.locator("#preview canvas")).to_be_visible()
    export["buffer"] = json.dumps({
        "asset":{"generator":"Orysa avatar exporter","version":"2.0"},
        "extras":{"orysaAvatarConfig":{"body":"female","hair_style":"long","build":1.04,
                                      "base":"https://example.invalid/", "face_width":1.06}},
        "buffers":[{"uri":"https://example.invalid/never"}]
    }).encode()
    picker.set_input_files(export)
    expect(avatar).to_be_visible(timeout=30000)
    config = json.loads(avatar.get_attribute("data-avatar-config"))
    assert config["body"] == "female" and config["top"] == "jacket" and "base" not in config
    page.locator("#switch-view").click()
    expect(page.locator("#preview canvas")).to_be_visible()
    page.locator("#switch-view").click()
    expect(avatar).to_be_visible()
    page.locator("#clear").click()
    expect(page.locator("#rights")).not_to_be_checked()
    expect(transfer).not_to_be_checked()
    expect(start).to_be_disabled()
    expect(sample).to_be_visible()
    upload = page.locator("#file")
    expect(start).to_be_disabled()
    upload.set_input_files({"name":"bad.png", "mimeType":"image/png", "buffer":b"bad"})
    expect(page.locator("#status")).to_contain_text("Не вдалося")
    expect(start).to_be_disabled()
    upload.set_input_files({"name":"item.png", "mimeType":"image/png", "buffer":source})
    expect(page.locator("img")).to_be_visible()
    expect(sample).to_be_hidden()
    expect(start).to_be_disabled()
    if private:
        # Stop this synthetic metadata probe in the browser, before transport.
        page.evaluate("""() => {
          const send = window.fetch;
          window.fetch = async (url, opts) => {
            window.fetch = send;
            const bytes = new Uint8Array(await opts.body.arrayBuffer());
            window.stripped = opts.body.type === "image/png" &&
              !new TextDecoder().decode(bytes).includes("PRIVATE_MARKER") &&
              opts.headers["X-Orysa-Transfer"] === "private";
            return new Response("", {status:502});
          };
        }""")
        upload.set_input_files({"name":"item.png", "mimeType":"image/png",
                                "buffer":source + b"PRIVATE_MARKER"})
        expect(page.locator("#background")).to_be_visible()
        page.locator("#rights").check()
        transfer.check()
        start.click()
        expect(page.locator("#status")).to_contain_text("не повернув модель")
        assert page.evaluate("window.stripped === true")
    def on_white(kind):
        png = page.evaluate("""kind => {
          const c = document.createElement('canvas');
          c.width = c.height = 512;
          const ctx = c.getContext('2d');
          ctx.fillStyle = 'white';
          ctx.fillRect(0, 0, 512, 512);
          if (kind === 'ring') {
            ctx.fillStyle = '#222';
            ctx.fillRect(100, 100, 312, 312);
            ctx.fillStyle = 'white';
            ctx.fillRect(200, 200, 112, 112);
          }
          if (kind === 'jacket') ctx.drawImage(document.querySelector('#photo'), 0, 0, 512, 512);
          return c.toDataURL().split(',')[1];
        }""", kind)
        return {"name":kind + ".png", "mimeType":"image/png", "buffer":base64.b64decode(png)}

    jacket = on_white("jacket")
    bg = page.locator("#remove-bg")
    for kind in ("blank", "ring"):
        upload.set_input_files(on_white(kind))
        expect(bg).to_be_visible()
        page.locator("#rights").check()
        bg.check()
        if kind == "blank":
            expect(start).to_be_disabled()
            expect(page.locator("#cutout")).to_have_count(0)
        else:
            assert page.locator("#cutout").evaluate("""c => {
              const alpha = x => c.getContext('2d').getImageData(x, x, 1, 1).data[3];
              return alpha(0) === 0 && alpha(150) === 255 && alpha(256) === 255;
            }""")
            bg.uncheck()
            expect(page.locator("#photo")).to_be_visible()
            expect(page.locator("#cutout")).to_have_count(0)
    upload.set_input_files(jacket)
    expect(bg).to_be_visible()
    expect(bg).not_to_be_checked()
    expect(start).to_be_disabled()
    bg.check()
    page.locator("#tolerance").press("ArrowRight")
    expect(page.locator("#cutout")).to_be_visible()
    page.set_viewport_size({"width":320,"height":568})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#rights").check()
    if private:
        expect(start).to_be_disabled()
        transfer.check()
        expect(start).to_be_enabled()
        upload.set_input_files(jacket)
        expect(transfer).not_to_be_checked()
        expect(bg).to_be_visible()
        page.locator("#rights").check()
        expect(start).to_be_disabled()
        transfer.check()
        bg.check()
    page.locator("#solid").check()
    assert [u for m, u in requests if m == "POST"] == [url + "/sample"]
    # Chromium may omit Blob bodies from Playwright request metadata.
    page.evaluate("""() => {
      const send = window.fetch;
      window.fetch = async (url, opts) => {
        window.fetch = send;
        const bitmap = await createImageBitmap(opts.body);
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        ctx.drawImage(bitmap, 0, 0);
        window.sentCutout = opts.body.type === 'image/png' &&
          ctx.getImageData(0, 0, 1, 1).data[3] === 0;
        bitmap.close();
        return send(url, opts);
      };
    }""")
    picker.set_input_files(export)
    expect(page.locator("#avatar-remove")).to_be_visible()
    with page.expect_request("**/convert"):
        start.click()
    assert page.evaluate("window.sentCutout === true")
    expect(page.locator("#choose")).to_be_disabled()
    expect(avatar).to_be_visible(timeout=260000)
    expect(page.locator("#preview")).to_be_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#avatar-remove").click()
    expect(avatar).to_have_count(0)
    expect(page.locator("#toggle")).to_be_visible()
    expect(page.locator("#cutout")).to_have_count(0)
    expect(page.locator("canvas")).to_be_visible()
    left = page.get_by_role("button", name="Повернути ліворуч")
    left.click()
    left.press("Home")
    page.locator("#toggle").click()
    expect(left).to_be_hidden()
    expect(page.locator("img")).to_be_visible()
    page.locator("#toggle").click()
    expect(page.locator("canvas")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    with page.expect_download() as downloaded:
        page.locator("#save").click()
    data = downloaded.value.path().read_bytes()
    assert data[:4] == b"glTF" and int.from_bytes(data[8:12], "little") == len(data)
    page.locator("#clear").click()
    expect(page.locator("canvas")).to_have_count(0)
    expect(page.locator(".item-turn")).to_have_count(0)
    expect(page.locator("#rights")).not_to_be_checked()
    expect(transfer).not_to_be_checked()
    page.emulate_media(color_scheme="light")
    page.set_viewport_size({"width":320,"height":568})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(start).to_be_disabled()
    assert not page.locator("img").get_attribute("src")
    assert not page.locator("#save").get_attribute("href")
    assert [u for m, u in requests if m == "POST"] == [url + "/sample", url + "/convert"]
    assert all(u.startswith((url + "/", "blob:" + url + "/")) for _, u in requests)
    assert not errors, errors
    print("studio-ok", len(data))
    browser.close()
