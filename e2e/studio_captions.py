"""Exercise the real studio with a generated MP4 and an isolated test account."""
import os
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


def check_studio(tmp, port):
    clip = tmp / "sample.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=12:duration=4", "-c:v", "libx264", "-threads", "1",
                    str(clip)], check=True)
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "caption_test", "display_name": "Автор",
        "password": "test-only-123", "date_of_birth": "2000-01-01",
        "rules_accepted": "1"})[0] == 303
    assert user.post_multipart("/posts", fields={"body": "Тест"},
                               file_field="image", filename=clip.name,
                               file_bytes=clip.read_bytes(),
                               file_type="video/mp4")[0] in (200, 201, 303)
    url = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(locale="uk-UA", viewport={"width": 360, "height": 760})
        page.set_default_timeout(10000)
        page.context.add_cookies([{"name": k, "value": v, "url": url}
                                  for k, v in user.cookies.items()])
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        page.goto(url + "/studio")
        video = page.locator(".caption-panel video")
        expect(video).to_have_js_property("duration", 4)
        video.evaluate("v => v.currentTime = 1.5")
        expect(video).to_have_js_property("seeking", False)
        cover = page.locator(".studio-cover")
        cover.locator("summary").click()
        frame = cover.locator("[name=cover_at]")
        show = cover.get_by_role("button", name="Показати")
        png = cover.get_by_role("button", name="↓ PNG")
        cover.get_by_role("button", name="Вибрати кадр").click()
        expect(frame).to_have_value("1.5")
        expect(png).to_be_enabled()
        frame.fill("5")
        expect(show).to_be_disabled()
        expect(cover).to_contain_text("Введіть час")
        expect(png).to_be_disabled()
        frame.fill("1.5")
        video.evaluate("v => v.currentTime = 2.5")
        expect(png).to_be_disabled()
        show.click()
        expect(video).to_have_js_property("currentTime", 1.5)
        with page.expect_download() as picture:
            png.click()
        data = picture.value.path().read_bytes()
        assert data.startswith(bytes.fromhex("89504e470d0a1a0a"))
        assert int.from_bytes(data[16:20], "big") == 320
        assert int.from_bytes(data[20:24], "big") == 180
        cover.locator("summary").click()
        uk = page.locator("textarea[name=captions]")
        menu = page.locator(".studio-cues")
        rows = menu.locator("button")
        expect(menu).to_be_hidden()
        uk.fill("[00:00-00:03] Привіт")
        page.locator(".caption-bar button").nth(2).click()
        assert uk.input_value() == "[00:01-00:03] Привіт"
        assert video.evaluate("v => v.textTracks[0].activeCues[0]?.text") == "Привіт"
        en = page.locator("textarea[name=captions_en]")
        writes = []
        page.on("request", lambda r: writes.append(r.url) if r.method == "POST" else None)
        picker = page.locator(".caption-panel input[type=file]")
        review = page.locator(".caption-review")
        note = page.locator(".caption-panel > small[role=status]")

        def choose(name, data):
            picker.set_input_files({"name": name, "mimeType": "text/plain", "buffer": data})

        en.fill("Keep this draft")
        choose("bad.srt", b"1\n00:00:02,000 --> 00:00:01,000\nBad")
        expect(note).to_contain_text("UTF-8")
        expect(review).to_be_hidden()
        choose("big.vtt", b"x" * 262145)
        expect(note).to_contain_text("4000")
        expect(en).to_have_value("Keep this draft")
        source = (b"\xef\xbb\xbf1\r\n00:00:00,100 --> 00:00:01,800\r\nHello\r\nworld\r\n\r\n"
                  b"2\r\n00:00:02,100 --> 00:00:02,400\r\nWelcome")
        with page.expect_file_chooser() as chooser:
            page.get_by_role("button", name="Імпорт SRT / VTT").click()
        chooser.value.set_files({"name": "demo.srt", "mimeType": "text/plain", "buffer": source})
        expect(review).to_be_visible()
        expect(review.locator("strong")).to_contain_text("EN")
        expect(review).to_contain_text("округлено")
        page.keyboard.press("Escape")
        expect(en).to_have_value("Keep this draft")
        choose("demo.srt", source)
        review.locator(".btn-primary").click()
        expect(en).to_have_value("[00:00-00:02] Hello\nworld\n[00:02-00:03] Welcome")
        expect(uk).to_have_value("[00:01-00:03] Привіт")
        assert video.evaluate("v=>v.textTracks[0].cues.length") == 2
        menu.locator("summary").click()
        expect(rows).to_have_count(2)
        expect(rows.first).to_have_attribute("aria-current", "time")
        rows.last.press("Enter")
        expect(video).to_have_js_property("currentTime", 2)
        expect(video).to_have_js_property("paused", True)
        expect(video).to_have_js_property("seeking", False)
        assert video.evaluate("v => Array.from(v.textTracks[0].activeCues, c => c.text)") == ["Welcome"]
        expect(rows.last).to_have_attribute("aria-current", "time")
        expect(rows.first).not_to_have_attribute("aria-current", "time")
        page.locator(".caption-bar button").first.click()
        expect(rows).to_have_count(1)
        expect(rows.first).to_contain_text("Привіт")
        uk.fill("[00:04] " + "А" * 120)
        expect(rows.first).to_be_disabled()
        page.set_viewport_size({"width": 320, "height": 640})
        assert video.evaluate("el => Math.abs(el.getBoundingClientRect().left) < 1 && Math.abs(el.getBoundingClientRect().right - innerWidth) < 1")
        assert rows.first.evaluate("el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth")
        page.set_viewport_size({"width": 360, "height": 760})
        video.evaluate("v => v.currentTime = 1.5")
        uk.fill("")
        expect(menu).to_be_hidden()
        choose("uk.vtt", "WEBVTT\n\nNOTE test\n\ncue-a\n00:01.000 --> 00:03.000 align:start\nПривіт".encode())
        expect(review.locator("strong")).to_contain_text("UA")
        review.locator(".btn-primary").click()
        expect(uk).to_have_value("[00:01-00:03] Привіт")
        expect(rows.first).to_contain_text("Привіт")
        menu.locator("summary").click()
        assert not writes
        en.fill("[00:02] Next\nline --> 2\n[00:00] Start")
        assert video.evaluate("v => v.textTracks[0].cues[0].text") == "Start"
        for field, lang in [(en, "en"), (uk, "uk")]:
            field.focus()
            with page.expect_download() as saved:
                page.locator(".caption-bar button").last.click()
            assert saved.value.suggested_filename == f"orysa-{lang}.vtt"
            assert saved.value.path().read_text() == social_app.captions_to_vtt(field.input_value())
        assert video.evaluate("v => v.parentElement.getBoundingClientRect().right <= innerWidth")
        start, end = page.locator("[name=trim_start]"), page.locator("[name=trim_end]")
        mark = page.locator(".studio-trim button")
        clip_vtt = page.get_by_role("button", name="↓ VTT монтажу")
        expect(clip_vtt).to_be_hidden()
        mark.first.click()
        expect(clip_vtt).to_be_visible()
        assert float(start.input_value()) == 1.5
        end.fill("1")
        clip_vtt.click()
        expect(note).to_contain_text("межі")
        button = page.locator("[data-testid=studio-export]")
        button.click()
        expect(page.locator("[data-export-status]")).to_contain_text("межі")
        video.evaluate("v => v.currentTime = 3.5")
        expect(video).to_have_js_property("seeking", False)
        mark.last.click()
        assert float(end.input_value()) == 3.5
        button.click()
        page.locator(".studio-cancel").click()
        expect(video).to_have_js_property("controls", True)
        expect(video).to_have_js_property("currentTime", 3.5)
        expect(page.locator("[data-export-status]")).to_contain_text("скасовано")
        page.locator("select[name=speed]").select_option("1.5")
        with page.expect_download() as timed:
            clip_vtt.click()
        assert timed.value.suggested_filename == "orysa-uk-clip.vtt"
        assert timed.value.path().read_text() == "WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nПривіт\n"
        en.focus()
        with page.expect_download() as translated:
            clip_vtt.click()
        assert translated.value.path().read_text() == (
            "WEBVTT\n\n00:00:00.000 --> 00:00:00.333\nStart\n\n"
            "00:00:00.333 --> 00:00:01.333\nNext\nline -> 2\n")
        uk.focus()
        start.fill("3")
        clip_vtt.click()
        expect(note).to_contain_text("немає субтитрів")
        start.fill("1.5")
        with page.expect_download() as original:
            page.locator(".caption-bar button").last.click()
        assert original.value.path().read_text() == social_app.captions_to_vtt(uk.input_value())
        page.locator("select[name=filter]").select_option("mono")
        avatar = page.locator("[name=avatar_overlay]")
        position = page.locator("[name=overlay_pos]")
        expect(position).to_be_hidden()
        avatar.locator("..").click()
        expect(position).to_be_visible()
        position.select_option(index=1)
        chosen = position.input_value()
        avatar.press("Space")
        expect(position).to_be_hidden()
        avatar.press("Space")
        expect(position).to_have_value(chosen)
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 844})
            for name in ("text_overlay", "template_name", "speed", "filter", "overlay_pos"):
                assert page.locator(f"[name={name}]").evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    return r.height >= 44 && r.left >= 0 && r.right <= innerWidth;
                }""")
        avatar.uncheck()
        page.locator("[name=text_overlay]").fill("Orysa")
        with page.expect_download(timeout=20000) as export:
            page.locator("[data-testid=studio-export]").click()
        assert export.value.path().stat().st_size > 0
        assert video.evaluate("v => v.controls && v.playbackRate === 1 && v.currentTime === 3.5")
        def last_frame(download):
            times = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(download.path())], text=True)
            return max(float(t.split(",")[0]) for t in times.splitlines() if t)
        assert 0.5 < last_frame(export.value) < 2.2
        for width in (320, 390, 768):
            page.set_viewport_size({"width":width, "height":760})
            assert page.evaluate("document.querySelector('.studio-trim').getBoundingClientRect().right <= innerWidth")
        page.set_viewport_size({"width":390,"height":844})
        with page.expect_navigation():
            page.locator("[data-testid=studio-save]").click()
        expect(video).to_be_visible()
        assert uk.input_value() == "[00:01-00:03] Привіт"
        assert "Start" in en.input_value()
        assert float(frame.input_value()) == 1.5
        # Previous saved trim must not rewind an export using a new range.
        expect(video).to_have_js_property("duration", 4)
        start.fill("0")
        end.fill("0")
        page.locator("select[name=speed]").select_option("1.0")
        menu.locator("summary").click()
        expect(rows.first).to_be_enabled()
        # Simulate a delayed canvas callback while the source continues playing.
        partial = []
        page.on("download", lambda item: partial.append(item))
        button.click()
        expect(video).to_have_js_property("paused", False)
        video.evaluate("v => new Promise(resolve => v.addEventListener('timeupdate', () => resolve(), {once:true}))")
        expect(rows.first).to_be_disabled()
        expect(page.get_by_role("button", name="Імпорт SRT / VTT")).to_be_disabled()
        video.evaluate("v => v.pause()")
        expect(page.locator("[data-export-status]")).to_contain_text("Експорт перервано")
        expect(page.get_by_role("button", name="Імпорт SRT / VTT")).to_be_enabled()
        page.evaluate("""() => {
            const raf = window.requestAnimationFrame;
            window.requestAnimationFrame = function (cb) {
                const video = document.querySelector('.caption-panel video');
                if (cb.name === 'draw' && video.currentTime > 3.05) {
                    window.requestAnimationFrame = raf;
                    return raf(t => setTimeout(() => cb(t), 1150));
                }
                return raf(cb);
            };
        }""")
        button.click()
        expect(page.locator("[data-export-status]")).to_contain_text("Експорт перервано")
        expect(button).to_be_enabled()
        expect(video).to_have_js_property("controls", True)
        assert not partial
        assert uk.input_value() == "[00:01-00:03] Привіт"
        with page.expect_download(timeout=20000) as full:
            button.click()
        assert last_frame(full.value) > 3.5
        assert len(partial) == 1
        # Chromium may skip a cross-document animation on the POST redirect.
        for message in errors:
            assert message == "Transition was aborted because of invalid state. ViewTransition opt-in disabled", message
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ["UPLOAD_DIR"] = str(Path(folder) / "uploads")
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check_studio(Path(folder), server.server_port)
        finally:
            server.shutdown()
            server.server_close()
