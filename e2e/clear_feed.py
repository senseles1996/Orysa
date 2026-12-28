"""Check the signed-in home filters, composer disclosure and native payloads."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from shutil import which
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app


def check(port, tmp):
    base = f"http://127.0.0.1:{port}"
    me = Client(port)
    me.cookies.update(lang="uk")
    assert me.request("POST", "/register", data={
        "username": "sun_demo", "display_name": "Соня", "date_of_birth": "1994-07-15",
        "password": "temporary123", "rules_accepted": "1"})[0] == 303
    clip = tmp / "clip.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "color=c=black:size=64x64:duration=1", "-threads", "1", str(clip)], check=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", timezone_id="America/Chicago",
                                service_workers="block", reduced_motion="reduce",
                                viewport={"width": 390, "height": 844})
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/")
        expect(page.locator(".arrival-create")).to_be_visible()
        expect(page.locator('script[src*="clear-feed"]')).to_have_count(0)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in me.cookies.items()])
        page.goto(base + "/")
        editor = page.locator("details.composer")
        summary = editor.locator(".composer-open")
        body = editor.locator("textarea[name=body]")
        upload = editor.locator("input[name=image]")
        privacy = editor.locator("select[name=audience]")
        form = editor.locator("form")
        def data():
            return form.evaluate("""f => Object.fromEntries([...new FormData(f)]
                                    .filter(([name]) => ['audience','status','duets_allowed',
                                                         'image_alt','captions','publish_at'].includes(name)))""")
        def open_editor():
            page.locator(".fluid-plus").click()
            page.locator('[data-create="post"]').click()
        open_editor()
        expect(privacy).to_be_visible()
        expect(editor.locator("input[name=image_alt]")).to_be_hidden()
        expect(editor.locator(".post-video-tools")).to_be_hidden()
        expect(editor.locator("input[name=publish_at]")).to_be_hidden()
        # All supported media actions use a balanced, equal-size grid with Figma targets.
        for width, columns in ((320, 2), (390, 2), (768, 4), (1280, 4)):
            page.set_viewport_size({"width": width, "height": 844})
            layout = editor.locator(".composer-media").evaluate("""media => {
              const cells = [...media.querySelectorAll(':scope > .btn')]
                .filter(el => el.getClientRects().length).map(el => el.getBoundingClientRect());
              return {count: cells.length, columns: new Set(cells.map(r => r.x)).size,
                      widths: cells.map(r => r.width), heights: cells.map(r => r.height),
                      fits: media.scrollWidth <= media.clientWidth};
            }""")
            assert layout["count"] == 4 and layout["columns"] == columns, (width, layout)
            assert max(layout["widths"]) - min(layout["widths"]) < 2, (width, layout)
            assert min(layout["heights"]) >= 48 and layout["fits"], (width, layout)
            assert privacy.bounding_box()["height"] >= 48
        page.set_viewport_size({"width": 390, "height": 844})
        privacy.select_option("close")
        # A settings-only draft must still protect user changes on navigation.
        body.press("Escape")
        expect(summary).to_contain_text("Продовжити")
        open_editor()
        expect(privacy).to_have_value("close")
        body.fill("Прогулянка біля моря")
        body.press("Escape")
        expect(summary).to_contain_text("Продовжити")
        open_editor()
        expect(body).to_have_value("Прогулянка біля моря")
        expect(privacy).to_have_value("close")
        editor.locator(".composer-more summary").click()
        mode = editor.locator("select[name=status]")
        for width in (320, 390, 768, 1280):
            page.set_viewport_size({"width": width, "height": 700})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        mode.select_option("scheduled")
        calendar = editor.locator("input[name=publish_at]")
        expect(calendar).to_be_visible()
        target = datetime.now(timezone.utc).replace(second=0, microsecond=0) + timedelta(days=1)
        local = page.evaluate("""iso => {const d = new Date(iso);
           return new Date(d.getTime() - d.getTimezoneOffset()*60000).toISOString().slice(0,16)}""",
                              target.isoformat())
        calendar.fill(local)
        expect(editor.locator("button[type=submit]")).to_have_text("Запланувати")
        assert datetime.fromisoformat(data()["publish_at"].replace("Z", "+00:00")) == target
        mode.select_option("draft")
        expect(calendar).to_be_hidden()
        assert "publish_at" not in data()
        expect(editor.locator("button[type=submit]")).to_have_text("Зберегти")
        upload.set_input_files(clip)
        editor.locator(".post-video-tools summary").click()
        editor.locator("[name=duets_allowed]").uncheck()
        editor.locator("[name=captions]").fill("Лише для відео")
        assert data()["duets_allowed"] == "0" and "image_alt" not in data()
        upload.set_input_files(ROOT / "static/icon-192.png")
        expect(editor.locator(".post-video-tools")).to_be_hidden()
        expect(editor.locator("[name=image_alt]")).to_be_visible()
        assert "captions" not in data() and data()["audience"] == "close"
        # Confirm the real multipart body received by the test server.
        upload.set_input_files(clip)
        mode.select_option("scheduled")
        with page.expect_navigation():
            editor.locator("button[type=submit]").click()
        with social_app.connect(str(tmp / "test.db")) as conn:
            post = conn.execute("SELECT * FROM posts WHERE body = ?", ("Прогулянка біля моря",)).fetchone()
            assert post is not None, page.url
            assert post["duets_allowed"] == 0 and post["audience"] == "close"
            assert post["status"] == "scheduled" and post["media_kind"] == "video"
            assert datetime.fromisoformat(post["publish_at"]) == target
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        server = social_app.make_server("127.0.0.1", 0, str(tmp / "test.db"), str(tmp / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, tmp)
        finally:
            server.shutdown()
            server.server_close()
