"""Check local editing and the OpenCut host bridge without downloading the Docker bundle."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


# The real editor is a separate build. Exercise both sides of the frame
# boundary with an actual video File, including a failed export and retry.
FRAME = """<!doctype html><button id="bad">Invalid</button><button id="good">Export</button>
<script>
addEventListener('message', e => {
  if(e.source !== parent || e.origin !== location.origin || e.data?.type !== 'oc-file') return;
  const clip = e.data.file;
  if(!(clip instanceof File) || !clip.size) return;
  const send = file => parent.postMessage({type:'oc-export',file}, location.origin);
  bad.onclick = () => send(new File([], 'empty.webm', {type:'video/webm'}));
  good.onclick = () => send(new File([clip], 'OpenCut.webm', {type:'video/webm;codecs=vp9'}));
  document.body.dataset.ready = clip.name;
});
parent.postMessage({type:'oc-ready',id:'editor-test'}, location.origin);
</script>"""


def check(port, clip):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "clip_draft")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=24:duration=2", "-c:v", "libvpx-vp9",
                    "-threads", "1", "-speed", "8", str(clip)], check=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        page = browser.new_page(locale="uk-UA", viewport={"width": 390, "height": 844}, has_touch=True,
                                is_mobile=True, reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
        workers, posts, errors = [], [], []
        page.route("**/opencut/", lambda r: r.fulfill(content_type="text/html", body=FRAME))
        page.on("worker", lambda w: workers.append(w.url) if "local-video-worker.js" in w.url else None)
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url == base + "/posts" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/")
        page.locator(".fluid-plus").tap()
        page.locator('#fluid-create [data-create="post"]').tap()
        form = page.locator(".composer-form")
        field = form.locator("input[name=image]")
        caption = form.locator("textarea[name=body]")
        edit = form.get_by_test_id("video-edit")
        quick = page.get_by_test_id("video-editor")
        apply = quick.locator(".cut-actions .btn-primary")
        field.set_input_files(clip)
        caption.fill("Підпис до відео")
        edit.tap()
        expect(quick.locator("select")).to_have_value("original")
        quick.locator(".video-filter").nth(4).tap()
        apply.tap()
        expect(form.locator(".composer-preview.filter-mono")).to_be_visible()
        assert field.evaluate("el => el.files[0].size") == clip.stat().st_size
        assert not workers

        edit.tap()
        quick.locator(".oc-full").tap()
        frame = page.frame_locator("dialog.classic-host iframe")
        expect(frame.locator("body")).to_have_attribute("data-ready", clip.name)
        frame.locator("#bad").tap()
        expect(page.locator("dialog.classic-host [role=status]")).to_contain_text("25")
        assert field.evaluate("el => el.files[0].name") == clip.name
        frame.locator("#good").tap()
        expect(quick).to_have_count(0)
        expect(form.locator("input[name=video_filter]")).to_have_count(0)
        assert field.evaluate("el => el.files[0].name === 'OpenCut.webm' && el.files[0].type === 'video/webm'")
        assert not workers

        edit.tap()
        quick.locator(".cut-times input").last.fill("1")
        expect(quick.locator("select")).to_have_value("webm")
        apply.tap()
        expect(quick.get_by_role("status")).to_contain_text("320 × 180", timeout=30000)
        apply.tap()
        expect(quick).to_have_count(0)
        edit.tap()
        quick.locator(".oc-open").tap()
        timeline = page.locator("dialog.ory-cut")
        expect(timeline.locator(".oc-track button")).to_have_count(1, timeout=12000)
        timeline.locator("[data-tool='4']").tap()
        timeline.get_by_role("button", name="1:1", exact=True).tap()
        timeline.locator(".oc-accent").tap()
        expect(timeline).to_have_count(0, timeout=20000)
        page.wait_for_function("""() => {
          const v = document.querySelector('.composer-form video.composer-preview');
          return v?.videoWidth > 0 && v.videoHeight === v.videoWidth;
        }""", timeout=15000)
        expect(caption).to_have_value("Підпис до відео")
        assert len(workers) == 1 and not posts and not errors, (workers, posts, errors)
        browser.close()
        print("Filter-only edit, OpenCut bridge retry, trim and square export returned to an unpublished draft")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(root / "draft.db"), str(root / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, root / "gallery.webm")
        finally:
            server.shutdown()
            server.server_close()
