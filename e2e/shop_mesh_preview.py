"""Standalone mobile catalogue preview smoke test with real shipped GLB meshes."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from io import BytesIO
from os import environ
from PIL import Image, ImageChops
from shutil import which
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"tshirt": "Футболка", "hoodie": "Худі", "shirt": "Сорочка",
         "jeans": "Джинси", "shorts": "Шорти", "skirt": "Спідниця", "blazer": "Піджак", "cargo": "Карго", "sneakers": "Кросівки", "boots": "Черевики",
         "platform": "Платформа", "sandals": "Сандалі"}
PIECES = (
    ("top", "tshirt", "top-tshirt", "#ffffff"),
    ("top", "hoodie", "top-hoodie", "#d2b89c"),
    ("top", "shirt", "top-shirt", "#7894b9"),
    ("bottoms", "jeans", "bottoms-jeans", "#2e4a7a"),
    ("bottoms", "shorts", "bottoms-shorts", "#c2a878"),
    ("bottoms", "skirt", "bottoms-skirt", "#cd958d"),
    ("shoes", "sneakers", "shoes", "#ffffff"),
    ("shoes", "boots", "shoes-boots", "#8a5a2b"),
)
HTML = """<!doctype html><html lang="uk"><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/static/styles.css">
<link rel="stylesheet" href="/static/clear-shop.css"></head><body>
<main><div class="screen-head"><h1>Магазин</h1><span class="balance-pill" data-balance="20" data-purchase="0">20</span></div>
<p class="screen-sub">Shop</p><h2>Товари</h2><div class="item-rail">
""" + "".join(f"""<div class="item-card" data-slot="{slot}" data-piece="{piece}" data-looks="1" data-colors="#123456" data-price="0" data-owned="1">
<div class="item-stage"></div><strong>{NAMES[piece]}</strong><span class="owned-tag">Owned</span>
<div class="item-actions"><a class="btn-try" href="/me">Try</a></div></div>"""
for slot, piece in [(slot,piece) for slot,piece,*_ in PIECES] + [("top","blazer"), ("bottoms","cargo"), ("shoes","platform"), ("shoes","sandals")]) + """
</div><details class="rules-card"><summary>Rules</summary></details></main>
<script src="/static/avatar3d.js"></script>
<script>const stylePieces=[],studioCoats=[];const versioned=x=>x;
const loadAvatarChunks=()=>Promise.resolve();
window.previewEvents=[];
const real=OrysaAvatar3D.mountItem3D;
window.OrysaAvatar3D={mountItem3D:async (canvas, config)=>{
  previewEvents.push([config.src, config.color, config.garment]);
  const view=await real(canvas,config);
  return {stop(){previewEvents.push("stop");view.stop();}};
}};
</script><script src="/static/clear-shop.js"></script></body></html>"""

class Fixture(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        if self.path.split("?")[0] == "/shop":
            data = HTML.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=environ.get("CHROME_PATH") or which("chromium") or which("google-chrome"),
                args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
            page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            render_errors = []
            page.on("pageerror", lambda error: render_errors.append(str(error)))
            page.on("console", lambda msg: render_errors.append(msg.text)
                    if msg.type == "error" and ("THREE." in msg.text or "GLSL" in msg.text) else None)
            page.goto(f"http://127.0.0.1:{server.server_port}/shop")
            buttons = page.locator(".shop-mesh-preview")
            expect(buttons).to_have_count(len(PIECES))
            assert page.locator('[data-piece="blazer"] .shop-mesh-preview').count() == 0
            assert page.locator('[data-piece="cargo"] .shop-mesh-preview').count() == 0
            assert page.locator('[data-piece="platform"] .shop-mesh-preview').count() == 0
            assert page.locator('[data-piece="sandals"] .shop-mesh-preview').count() == 0
            for slot, piece, asset, color in PIECES:
                page.locator(f'[data-piece="{piece}"] .shop-mesh-preview').click()
                dialog = page.locator(".shop-mesh-dialog")
                expect(dialog).to_be_visible()
                canvas = dialog.locator("canvas")
                expect(canvas).to_have_attribute("data-item3d-ready", "1", timeout=20000)
                expect(dialog.locator('[role="status"]')).to_contain_text("з усіх боків")
                expect(dialog.locator(".item-turn button")).to_have_count(3)
                canvas.focus()
                page.wait_for_timeout(150)
                before = Image.open(BytesIO(canvas.screenshot())).convert("RGB")
                page.keyboard.press("ArrowRight")
                page.wait_for_timeout(200)
                after = Image.open(BytesIO(canvas.screenshot())).convert("RGB")
                assert ImageChops.difference(before, after).getbbox(), f"No rotation: {piece}"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if environ.get("ORYSA_SCREENSHOTS"):
                    path = Path(environ["ORYSA_SCREENSHOTS"])
                    path.mkdir(parents=True, exist_ok=True)
                    dialog.screenshot(path=str(path / f"{piece}.png"))
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                expect(page.locator(f'[data-piece="{piece}"] .shop-mesh-preview')).to_be_focused()
            assert page.evaluate("previewEvents") == [
                event for _, piece, asset, color in PIECES
                for event in ([f"/static/models/{asset}.glb", color, piece], "stop")]
            page.goto(f"http://127.0.0.1:{server.server_port}/shop?piece=tshirt&look=1")
            page.locator('[data-piece="tshirt"] .shop-mesh-preview').click()
            expect(page.locator(".shop-mesh-dialog canvas")).to_have_attribute("data-item3d-ready", "1", timeout=20000)
            assert page.evaluate("previewEvents[0]") == ["/static/models/top-tshirt.glb", "#123456", "tshirt"]
            page.keyboard.press("Escape")
            expect(page.locator(".shop-mesh-dialog")).to_have_count(0)
            # A failed asset request must leave a closeable dialog and permit a retry.
            asset = "**/static/models/top-tshirt.glb"
            page.route(asset, lambda route: route.fulfill(status=404, body="Not found"))
            page.locator('[data-piece="tshirt"] .shop-mesh-preview').click()
            expect(page.locator(".shop-mesh-dialog [role=status]")).to_contain_text("3D недоступне")
            page.keyboard.press("Escape")
            expect(page.locator(".shop-mesh-dialog")).to_have_count(0)
            page.unroute(asset)
            page.locator('[data-piece="tshirt"] .shop-mesh-preview').click()
            expect(page.locator(".shop-mesh-dialog canvas")).to_have_attribute("data-item3d-ready", "1", timeout=20000)
            assert not render_errors, render_errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
