"""Exercise shared outfits on the real 390px mobile studio with a local account."""
import os
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    url = f"http://127.0.0.1:{port}"
    owner = register(port, "shared_wardrobe")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or which("chromium"),
                                     args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                                is_mobile=True, locale="uk-UA", service_workers="block",
                                reduced_motion="reduce")
        try:
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.context.add_cookies([{"name": k, "value": v, "url": url} for k, v in owner.cookies.items()])
            page.goto(url + "/me?tab=studio")
            editor = page.locator("#portrait-editor")
            model = editor.locator(".pm-figure.live canvas")
            expect(model).to_have_attribute("data-model", "15", timeout=45000)
            editor.locator("[data-tab=style]").tap()
            editor.locator("[data-rack=topStyle]").tap()
            for category in ("topStyle", "set"):
                editor.locator(f"[data-rack={category}]").tap()
                rail = editor.locator(f".pm-tiles[data-section={category}]")
                expect(rail.locator("button")).to_have_count(8)
                assert rail.evaluate("r => r.scrollWidth > r.clientWidth")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                for style in range(3, 8):
                    selector = f'[data-set="{style}"]' if category == "set" else f'[data-key=topStyle][data-value="{style}"]'
                    card = rail.locator(selector)
                    card.tap()
                    expect(card).to_have_attribute("aria-pressed", "true")
                    expect(card).to_be_in_viewport()
                print("Catalogue rail", category, "passed", flush=True)
            # Keep a shared look on this device, then restore it unchanged.
            editor.locator("[data-outfit=store]").tap()
            editor.locator('[data-set="0"]').tap()
            editor.locator("[data-outfit=use]").tap()
            expect(editor.locator('[data-set="7"]')).to_have_attribute("aria-pressed", "true")
            editor.locator("[data-outfit=clear]").tap()
            expect(editor.locator("[data-outfit=use]")).to_have_count(0)
            editor.locator('[data-set="5"]').tap()
            editor.locator("[data-rack=hairStyle]").tap()
            editor.locator('[data-key=hairStyle][data-value="2"]').tap()
            for actor in (17, 25, 16, 15):
                editor.locator("[data-tab=cast]").tap()
                editor.locator(f'[data-key=model][data-value="{actor}"]').tap()
                expect(model).to_have_attribute("data-model", str(actor), timeout=45000)
                editor.locator("[data-tab=style]").tap()
                editor.locator("[data-rack=set]").tap()
                expect(editor.locator('[data-set="5"]')).to_have_attribute("aria-pressed", "true")
                editor.locator("[data-rack=topStyle]").tap()
                expect(editor.locator('[data-key=topStyle][data-value="5"]')).to_have_attribute("aria-pressed", "true")
                editor.locator("[data-rack=shoeStyle]").tap()
                sport_shoe = 1 if actor in (15, 16) else 0
                expect(editor.locator(f'[data-key=shoeStyle][data-value="{sport_shoe}"]')).to_have_attribute("aria-pressed", "true")
                editor.locator("[data-rack=hairStyle]").tap()
                haircut = 2 if actor == 15 else 0
                expect(editor.locator(f'[data-key=hairStyle][data-value="{haircut}"]')).to_have_attribute("aria-pressed", "true")
                print("Sport preset transferred to", actor, flush=True)
            # A single shared top and its custom dye transfer independently.
            editor.locator("[data-rack=topStyle]").tap()
            editor.locator('[data-key=topStyle][data-value="7"]').tap()
            editor.locator('[data-key=tone][data-value="3"]').tap()
            editor.locator("[data-tab=cast]").tap()
            editor.locator('[data-key=model][data-value="17"]').tap()
            expect(model).to_have_attribute("data-model", "17", timeout=45000)
            editor.locator("[data-tab=style]").tap()
            expect(editor.locator('[data-key=topStyle][data-value="7"]')).to_have_attribute("aria-pressed", "true")
            expect(editor.locator('[data-key=tone][data-value="3"]')).to_have_attribute("aria-pressed", "true")
            with page.expect_response("**/model/save") as write:
                editor.locator(".pm-save").tap()
            assert write.value.ok
            config = write.value.request.post_data_json["settings"]
            assert (config["model"], config["topStyle"], config["tone"]) == (17, 7, 3)
            page.wait_for_url("**/profile/shared_wardrobe")
            page.goto(url + "/me?tab=studio")
            expect(model).to_have_attribute("data-model", "17", timeout=45000)
            editor.locator("[data-tab=style]").tap()
            editor.locator("[data-rack=topStyle]").tap()
            expect(editor.locator('[data-key=topStyle][data-value="7"]')).to_have_attribute("aria-pressed", "true")
            expect(editor.locator('[data-key=tone][data-value="3"]')).to_have_attribute("aria-pressed", "true")
            assert not errors, errors
            print("Shared wardrobe transfer, local outfit and saved reload passed.", flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        server = social_app.make_server("127.0.0.1", 0, str(Path(folder) / "test.db"))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
