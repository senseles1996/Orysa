"""Standalone mobile catalogue preview smoke test with real shipped GLB meshes."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
HTML = """<!doctype html><html lang="uk"><head>
<link rel="stylesheet" href="/static/clear-shop.css">
<style>.item-viewer[open]{display:grid;width:90vw;grid-template-columns:1fr auto}
.item-viewer-frame{grid-column:1/-1;width:100%;aspect-ratio:1}
.item-viewer-frame[hidden]{display:none}</style></head><body>
<main><div class="screen-head"><h1>Магазин</h1><span class="balance-pill" data-balance="20" data-purchase="1">20</span></div>
<p class="screen-sub">Shop</p><h2>Товари</h2><div class="item-rail">
""" + "".join(f"""<div class="item-card" data-slot="top" data-piece="{piece}" data-price="0" data-owned="1">
<div class="item-stage"></div><strong>{piece}</strong><span class="owned-tag">Owned</span>
<div class="item-actions"><a class="btn-try" href="/me">Try</a></div></div>"""
for piece in ("tshirt", "hoodie", "blazer")) + """
</div><details class="rules-card"><summary>Rules</summary></details></main>
<script src="/static/avatar3d.js"></script>
<script>const stylePieces=[],studioCoats=[];const versioned=x=>x;
const loadAvatarChunks=()=>Promise.resolve();
window.previewEvents=[];
const real=OrysaAvatar3D.mountItem3D;
window.OrysaAvatar3D={mountItem3D:async (canvas, config)=>{
  previewEvents.push(config.src);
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
            browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(f"http://127.0.0.1:{server.server_port}/shop")
            buttons = page.locator(".shop-mesh-preview")
            expect(buttons).to_have_count(2)
            assert page.locator('[data-piece="blazer"] .shop-mesh-preview').count() == 0
            for piece in ("tshirt", "hoodie"):
                page.locator(f'[data-piece="{piece}"] .shop-mesh-preview').click()
                dialog = page.locator(".shop-mesh-dialog")
                expect(dialog).to_be_visible()
                canvas=dialog.locator("canvas")
                expect(canvas).to_have_attribute("data-item3d-ready", "1", timeout=20000)
                expect(dialog.locator('[role="status"]')).to_contain_text("з усіх боків")
                canvas.focus()
                page.keyboard.press("ArrowRight")
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                expect(page.locator(f'[data-piece="{piece}"] .shop-mesh-preview')).to_be_focused()
            assert page.evaluate("previewEvents") == [
                "/static/models/top-tshirt.glb","stop","/static/models/top-hoodie.glb","stop"]
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
