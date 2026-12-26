"""Play actual H.264 fixtures with a temporary server. Nothing is published."""
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from chat_flow import social_app
from tools.runway.prepare_clip import encode


def test(folder):
    source = folder / "source.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=duration=1:size=360x720:rate=24", "-threads", "2", str(source)], check=True)
    original = social_app.STATIC_DIR
    assets = folder / "static"
    assets.mkdir()
    for path in original.iterdir():
        if path.suffix != ".mp4":
            (assets/path.name).symlink_to(path.resolve())
    encode("feed", source, assets)
    encode("show", source, assets)
    social_app.STATIC_DIR = assets
    server = social_app.make_server("127.0.0.1", 0, str(folder/"campaign.db"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--disable-webgl"])
            page = browser.new_page(viewport={"width":390,"height":844}, service_workers="block")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/?world=sofia")
            video = page.locator(".ow-feed.ow-filming video")
            expect(video).to_be_visible()
            expect(video).to_have_js_property("paused", False)
            expect(video).to_have_js_property("muted", True)
            page.locator(".ow-story").click()
            expect(video).to_have_js_property("paused", True)
            page.go_back()
            expect(video).to_have_js_property("paused", False)
            page.emulate_media(reduced_motion="reduce")
            expect(video).to_have_js_property("paused", True)
            page.locator(".ow-feed .ow-more").click()
            expect(page.locator('.ow-menu a[href*="ss27-motion"]')).to_be_visible()
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        social_app.STATIC_DIR = original


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
        print("Playback, silent loop, offscreen pause, reduced motion and film link passed")
