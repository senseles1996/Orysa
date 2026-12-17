"""Measure pose sensitivity using only synthetic artwork and editable outputs."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import sync_playwright
from chat_flow import social_app


def check(port):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(service_workers="block")
        base = f"http://127.0.0.1:{port}"
        page.goto(base + "/login")
        page.evaluate("window.synthetic = " + Path(__file__).with_name("synthetic_portrait.js").read_text())
        page.add_script_tag(url=base + "/static/vendor/mediapipe-face.js")
        results = page.evaluate("""async () => {
          const palette = ['#181210','#342420','#74402c','#c68642','#e8ac85','#ffe3bf','#d7cfd5','#f6f6f6'];
          const fields = ['face_width','face_length','jaw_width','cheek_full'];
          const poses = [[0,1,0],[-12,1,0],[12,1,0],[-20,1,0],[20,1,0],
                         [0,.75,-54],[0,.75,54],[0,1.12,0],[40,1,0],[0,1,0,2],[12,.75,36,2],[0,1,0,7],[0,1,0,5]];
          let reference;
          const rows = [];
          for (const mirror of [false,true]) for (const [degrees,scale,offset,color=1] of poses) {
            const c = document.createElement("canvas");
            c.width = c.height = 512;
            const ctx = c.getContext("2d");
            ctx.fillStyle = "#d7cfd5";
            ctx.fillRect(0,0,512,512);
            if (mirror) { ctx.translate(512,0); ctx.scale(-1,1); }
            ctx.translate(256+offset,256);
            ctx.rotate(degrees*Math.PI/180);
            ctx.scale(scale,scale);
            ctx.drawImage(synthetic(1,1,palette[color]),-256,-256);
            const result = await OrysaFaceLandmarker.detect(c,new AbortController().signal,
              {skin_tone:palette,hair_color:palette});
            c.width = c.height = 0;
            const e = result?.estimate;
            if (!rows.length) reference=e;
            rows.push([degrees,scale,offset,mirror,result?.state,e?.hair_style,
              e && Math.max(...fields.map(f=>Math.abs(e[f]-reference[f]))),
              e && e.hair_color===palette[color], e && e.skin_tone===reference.skin_tone]);
          }
          return rows;
        }""")
        browser.close()
        for angle, scale, offset, mirror, state, style, deviation, hair, skin in results:
            if angle == 40:
                assert state == "quality", state
                continue
            assert state == "single", (angle, scale, offset, state)
            assert hair and skin and style == "short", (angle, scale, offset, mirror, hair, skin, style)
            assert deviation < .015, (angle, scale, offset, deviation)
        print("Accepted", sum(row[4] == "single" for row in results), "maximum morph deviation",
              round(max(row[6] or 0 for row in results), 5))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
