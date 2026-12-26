"""Inspect the rigged catalogue puppy, including reduced motion and rotation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from shutil import which
import os

from playwright.sync_api import expect, sync_playwright
from chat_flow import social_app


def check(port):
    url=f"http://127.0.0.1:{port}/marketplace?cat=pets"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=which("chromium"),
            args=["--enable-unsafe-swiftshader","--use-angle=swiftshader"])
        page=browser.new_page(viewport={"width":390,"height":844},service_workers="block")
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.on("console",lambda msg: errors.append(msg.text[:160]) if msg.type=="error" else None)
        page.goto(url)
        puppy=page.locator('.basic3d-canvas[data-item-3d*="item-puppy"]')
        puppy.scroll_into_view_if_needed()
        expect(puppy).to_have_attribute("data-companion","ready",timeout=30000)
        puppy.hover()
        page.wait_for_timeout(500)
        first=puppy.screenshot()
        page.wait_for_timeout(650)
        second=puppy.screenshot()
        assert first!=second and len(first)>3000
        if os.getenv("MODEL_SHOTS"):
            page.screenshot(path=str(Path(os.environ["MODEL_SHOTS"])/"puppy.png"))
        page.emulate_media(reduced_motion="reduce")
        page.reload()
        puppy.scroll_into_view_if_needed()
        expect(puppy).to_have_attribute("data-item3d-ready","1",timeout=30000)
        assert not puppy.get_attribute("data-companion")
        assert not errors,errors
        browser.close()
        print("Puppy rig and static accessibility mode passed.")


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/"test.db"))
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
