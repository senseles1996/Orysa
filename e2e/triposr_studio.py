"""Usage: python e2e/triposr_studio.py http://127.0.0.1:PORT"""
import base64
from pathlib import Path
from shutil import which
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(__file__).resolve().parents[1]
url = sys.argv[1]
assert urlsplit(url).hostname == "127.0.0.1"
source = base64.b64decode((root / "assets-b64/static/source-jacket.png.b64").read_bytes())
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"), args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append((r.method, r.url)))
    page.emulate_media(color_scheme="dark")
    page.goto(url)
    start = page.locator("#start")
    upload = page.locator("#file")
    expect(start).to_be_disabled()
    upload.set_input_files({"name":"bad.png", "mimeType":"image/png", "buffer":b"bad"})
    expect(page.locator("#status")).to_contain_text("Не вдалося")
    expect(start).to_be_disabled()
    upload.set_input_files({"name":"item.png", "mimeType":"image/png", "buffer":source})
    expect(page.locator("img")).to_be_visible()
    expect(start).to_be_disabled()
    page.locator("#rights").check()
    page.locator("#solid").check()
    assert not any(method == "POST" for method, _ in requests)
    start.click()
    expect(page.locator("#choose")).to_be_disabled()
    expect(page.locator("#toggle")).to_be_visible(timeout=180000)
    expect(page.locator("canvas")).to_be_visible()
    left = page.get_by_role("button", name="Повернути ліворуч")
    left.click()
    left.press("Home")
    page.locator("#toggle").click()
    expect(left).to_be_hidden()
    expect(page.locator("img")).to_be_visible()
    page.locator("#toggle").click()
    expect(page.locator("canvas")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    with page.expect_download() as downloaded:
        page.locator("#save").click()
    data = downloaded.value.path().read_bytes()
    assert data[:4] == b"glTF" and int.from_bytes(data[8:12], "little") == len(data)
    page.locator("#clear").click()
    expect(page.locator("canvas")).to_have_count(0)
    expect(page.locator(".item-turn")).to_have_count(0)
    expect(page.locator("#rights")).not_to_be_checked()
    page.emulate_media(color_scheme="light")
    page.set_viewport_size({"width":320,"height":568})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(start).to_be_disabled()
    assert not page.locator("img").get_attribute("src")
    assert not page.locator("#save").get_attribute("href")
    assert [u for m, u in requests if m == "POST"] == [url + "/convert"]
    assert all(u.startswith((url + "/", "blob:" + url + "/")) for _, u in requests)
    assert not errors, errors
    print("studio-ok", len(data))
    browser.close()
