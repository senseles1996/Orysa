"""Isolated CPU benchmark on generated pixels. Requires Playwright, Chromium and psutil."""
import json
from math import ceil
from pathlib import Path
from shutil import which
import tempfile
import threading

import psutil
from playwright.sync_api import sync_playwright
from chat_flow import social_app

ROOT = Path(__file__).resolve().parents[1]


def rss():
    total = 0
    for child in psutil.Process().children(recursive=True):
        try:
            if child.name() in ("chrome", "chromium"):
                total += child.memory_info().rss
        except psutil.NoSuchProcess:
            pass
    return total


def measure(port):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        cold, warm, memory, gaps = [], [], [], []
        for run in range(5):
            page = browser.new_page()
            base = f"http://127.0.0.1:{port}"
            page.goto(base + "/login")
            page.evaluate("async () => {await navigator.serviceWorker.ready}")
            page.evaluate("window.synthetic = " + (ROOT / "e2e/synthetic_portrait.js").read_text())
            page.add_script_tag(url=base + "/static/vendor/mediapipe-face.js")
            page.evaluate("""() => {
              const palettes = {skin_tone:['#c68642'],hair_color:['#231810']};
              window.bench = async width => {
                const c=synthetic(1,width);
                const start = performance.now();
                let last=start, gap=0;
                const timer=setInterval(() => {
                  const t=performance.now();gap=Math.max(gap,t-last);last=t;
                },16);
                const result = await OrysaFaceLandmarker.detect(c,new AbortController().signal,palettes);
                clearInterval(timer);
                c.width=c.height=0;
                return [result?.state, performance.now()-start, gap, result?.estimate?.face_width];
              };
            }""")
            baseline = rss()
            samples = [baseline]
            done = threading.Event()

            def sample():
                while not done.wait(.05):
                    samples.append(rss())

            reader = threading.Thread(target=sample, daemon=True)
            reader.start()
            try:
                for i in range(5):
                    state, elapsed, gap, _ = page.evaluate("bench(1)")
                    print(run, i, state, round(elapsed), flush=True)
                    assert state == "single"
                    (warm if i else cold).append(round(elapsed))
                    gaps.append(round(gap))
                memory.append(round((max(samples)-baseline)/2**20, 1))
                if run == 0:
                    page.context.set_offline(True)
                    for width in (.9, 1, 1.1):
                        state, _, _, shape = page.evaluate("width=>bench(width)", width)
                        print("offline", width, state, flush=True)
                        assert state == "single"
                        if width > .9:
                            assert shape > previous, "Width did not increase"
                        previous = shape
                    page.context.set_offline(False)
            finally:
                done.set()
                reader.join()
                page.context.close()

        def stats(values):
            return {p:sorted(values)[ceil(len(values)*p/100)-1] for p in (50,95)}
        print(json.dumps(dict(chromium=browser.version,cold_ms=stats(cold),warm_ms=stats(warm),
                              rss_delta_mib=stats(memory),max_timer_gap_ms=stats(gaps))))
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            measure(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
