"""Pass a GLB downloaded from tools/triposr/studio.py as the first argument."""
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


def check(base, model):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(locale="uk-UA", viewport={"width":320, "height":568},
                                service_workers="block", reduced_motion="reduce")
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append((r.method, r.url)))
        page.goto(base + "/marketplace?cat=items")
        launch = page.locator(".studio-open")
        launch.click()
        dialog = page.locator(".studio-viewer")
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


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(f"http://127.0.0.1:{server.server_port}", Path(sys.argv[1]).read_bytes())
        finally:
            server.shutdown()
            server.server_close()
