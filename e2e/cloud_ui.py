"""Orysa mobile checks. Run from repository root with Python 3.12+.

    python -m pip install playwright==1.55.0
    python -m playwright install chromium  # if Chrome/Chromium isn't installed
    python e2e/cloud_ui.py local --output /tmp/orysa-review

Only after checking quotas, set secrets in your environment and explicitly opt in.
For BrowserStack Automate use BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY.
For Percy use a write-only PERCY_TOKEN from a web project. No saved credentials.

    python -m pip install selenium==4.32.0
    python e2e/cloud_ui.py ios --allow-cloud
    python e2e/cloud_ui.py android --allow-cloud
    npm install --no-save --no-package-lock --ignore-scripts @percy/cli@1.33.1
    python e2e/cloud_ui.py percy --allow-cloud

BrowserStack checks the deployed guest forms only. Percy receives PNGs of the
checkout on local Chromium, with no production cookies, account data or DOM.
Review and approve an initial baseline and subsequent diffs in Percy.
"""
import argparse
import json
import os
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading
from urllib.parse import urlsplit

SITE = "https://orysa-production.up.railway.app"
DEVICES = {"ios": ("iPhone 15", "17"), "android": ("Samsung Galaxy S23", "13")}
PAGES = {
    "login": "[data-testid=auth-submit]",
    "threads": ".rt-compose button",
    "meet": ".meet-like",
    "messages": ".chat-start",
}
WIDTHS = (320, 390, 430)


def require(*names):
    missing = [key for key in names if not os.getenv(key, "").strip()]
    if missing:
        raise SystemExit("Missing secrets: " + ", ".join(missing))


def mobile(target):
    require("BROWSERSTACK_USERNAME", "BROWSERSTACK_ACCESS_KEY")
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    device, version = DEVICES[target]
    options = webdriver.SafariOptions() if target == "ios" else webdriver.ChromeOptions()
    options.set_capability("bstack:options", {
        "userName": os.environ["BROWSERSTACK_USERNAME"],
        "accessKey": os.environ["BROWSERSTACK_ACCESS_KEY"],
        "deviceName": device, "osVersion": version, "realMobile": True,
        "projectName": "Orysa", "sessionName": f"Guest navigation / {target}",
        "buildName": "Orysa " + os.getenv("GITHUB_RUN_ID", "manual"),
        "video": False, "networkLogs": False, "debug": False,
    })
    driver = webdriver.Remote("https://hub-cloud.browserstack.com/wd/hub", options=options)
    status = "failed"
    try:
        driver.set_page_load_timeout(40)
        driver.get(SITE + "/login")
        for path in ("/login", "/forgot-password"):
            selector = f'form[action="{path}"] button[type=submit]'
            button = WebDriverWait(driver, 15).until(
                lambda d: d.find_element(By.CSS_SELECTOR, selector))
            if urlsplit(driver.current_url).path != path or not button.is_displayed():
                raise AssertionError(f"{path} guest form unavailable")
            if not driver.execute_script("""
                const b = arguments[0].getBoundingClientRect();
                return b.width >= 44 && b.height >= 44 && b.left >= -1 &&
                    b.right <= innerWidth + 1 && document.documentElement.scrollWidth <= innerWidth + 1;
            """, button):
                raise AssertionError(f"{path} button too small or horizontal overflow")
            if path == "/login":
                driver.find_element(By.CSS_SELECTOR, 'a[href="/forgot-password"]').click()
        status = "passed"
    finally:
        try:
            driver.execute_script("browserstack_executor: " + json.dumps({
                "action": "setSessionStatus", "arguments": {"status": status}}))
        finally:
            driver.quit()
    print(device, "guest login and recovery screens passed")


def check_settings_search(page, base):
    """Static settings choices are searchable regardless of active theme or language."""
    from playwright.sync_api import expect

    page.set_viewport_size({"width": 320, "height": 640})
    page.goto(base + "/settings")
    search = page.locator(".settings-search")
    visible = page.locator("details.setting:not([hidden])")
    empty = page.locator("main.clear-settings > p[role=status]")
    total = page.locator("details.setting").count()
    assert total > 0
    expect(page.locator("html")).to_have_attribute("lang", "uk")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")

    def find(term, key):
        search.fill(term)
        expect(page.locator(f"details#{key}")).to_be_visible()
        expect(visible).to_have_count(1)
        expect(page.locator("details#delete")).to_be_hidden()
        expect(empty).to_be_hidden()

    def reset():
        search.fill("a-setting-that-does-not-exist-000")
        expect(visible).to_have_count(0)
        expect(empty).to_be_visible()
        search.fill("")
        expect(visible).to_have_count(total)
        expect(page.locator("#about-orysa")).to_be_visible()
        expect(empty).to_be_hidden()

    for term in ("Face ID", "Face I", "відбитком", "відб", "PIN"):
        find(term, "passkeys")
    find("світла", "appearance")
    page.locator("#appearance > summary").tap()
    page.locator('#appearance a[href^="/theme/light"]').tap()
    expect(page).to_have_url(base + "/settings#appearance")
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    find("темна", "appearance")
    reset()
    find("English", "language")
    find("Eng", "language")
    page.locator("#language > summary").tap()
    page.locator('#language select[name="language"]').select_option("en")
    page.locator('#language button[type="submit"]').tap()
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(search).to_have_attribute("placeholder", "Find a setting")
    for term in ("Touch ID", "fingerprint", "PIN"):
        find(term, "passkeys")
    find("Dark", "appearance")
    find("Українська", "language")
    reset()


def capture(output):
    # Keep fixtures isolated even if a developer's shell exports production settings.
    for name in ("REGISTRATION_MODE", "COOKIE_SECURE", "RESEND_API_KEY", "SENTRY_DSN",
                 "BROWSERSTACK_USERNAME", "BROWSERSTACK_ACCESS_KEY", "PERCY_TOKEN"):
        os.environ.pop(name, None)
    from chat_flow import register, social_app
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "demo.db"),
                                        upload_dir=str(Path(tmp) / "uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            user, peer = (register(server.server_port, name) for name in ("demo_ira", "demo_oleh"))
            for account in (user, peer):
                if account.post_json("/meet", {"choice": "open", "intent": "friends"})[0] != 200:
                    raise RuntimeError("Cannot prepare dating fixture")
            if peer.post_json("/meet", {"choice":"like", "username":"demo_ira"})[0] != 200:
                raise RuntimeError("Cannot prepare mutual choice")
            if peer.post_json("/threads", {"action": "publish", "region": "2",
                                            "body": "Де у Вінниці найкраще зустрічати світанок?"})[0] != 200:
                raise RuntimeError("Cannot prepare thread fixture")
            bundled = Path(pw.chromium.executable_path)
            binary = str(bundled) if bundled.is_file() else which("google-chrome") or which("chromium")
            browser = pw.chromium.launch(executable_path=binary)
            page = browser.new_page(locale="uk-UA", color_scheme="dark", is_mobile=True,
                                    has_touch=True, reduced_motion="reduce", service_workers="block")
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base + "/") else r.abort())
            page.set_default_timeout(12000)
            for name, selector in PAGES.items():
                if name != "login":
                    page.context.add_cookies([{"name": k, "value": v, "url": base}
                                              for k, v in user.cookies.items()])
                for width in WIDTHS:
                    if name == "login":
                        page.context.clear_cookies()
                    page.set_viewport_size({"width": width, "height": 844})
                    result = page.goto(base + "/" + name, wait_until="domcontentloaded")
                    if not result.ok or page.url != base + "/" + name:
                        raise RuntimeError(f"{name} did not load")
                    if name == "threads":
                        page.locator(".rt-draft summary").click()
                    page.locator(selector).first.wait_for()
                    page.evaluate("document.fonts.ready.then(() => true)")
                    if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                        raise AssertionError(f"Horizontal overflow on {name} at {width}px")
                    box = page.locator(selector).first.bounding_box()
                    if not box or box["width"] < 44 or box["height"] < 44:
                        raise AssertionError(f"Touch target on {name} at {width}px: {box}")
                    if name in ("login", "threads"):
                        radius = page.locator(selector).first.evaluate("el => getComputedStyle(el).borderRadius")
                        if radius != "16px" or box["height"] < 48:
                            raise AssertionError(f"Design token mismatch {name} {width}px {radius} {box}")
                    page.screenshot(path=output / f"{name}-{width}.png", animations="disabled",
                                    caret="hide", scale="css")
                if name == "meet":
                    from playwright.sync_api import expect
                    expect(page.locator(".meet-undo")).to_be_disabled()
                    expect(page.locator(".meet-initials").first).to_be_visible()
                    card = page.locator(".meet-card").first
                    # A system interruption after a long drag must not submit a choice.
                    count = []
                    page.on("request", lambda req: count.append(1) if req.url == base + "/meet" and req.method == "POST" else None)
                    card.evaluate("""el => {
                        el.setPointerCapture = () => {};
                        for (const [type, clientX] of [["pointerdown",20],["pointermove",190],["pointercancel",190]]) {
                          el.dispatchEvent(new PointerEvent(type,{bubbles:true, isPrimary:true, pointerId:31, clientX}));
                        }
                        delete el.setPointerCapture;
                    }""")
                    expect(page.locator(".meet-like")).to_be_enabled()
                    assert not count, "Cancelled gesture submitted"

                    page.locator(".meet-like").tap()
                    expect(page.locator("dialog.meet-match")).to_be_visible()
                    page.locator(".meet-next").tap()
                    expect(page.locator(".meet-pair")).to_have_count(1)
                    page.locator(".meet-undo").tap()
                    expect(page.locator(".meet-card").first).to_be_visible()
                    expect(page.locator(".meet-pair")).to_have_count(0)
                    page.locator(".meet-hide button").tap()
                    expect(page.locator(".meet-gate")).to_be_visible()
            check_settings_search(page, base)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", choices=("local", "percy", *DEVICES))
    parser.add_argument("--output", type=Path, help="New directory for local review only")
    parser.add_argument("--allow-cloud", action="store_true", help="May consume provider quota")
    args = parser.parse_args()
    if args.target == "local":
        if args.output is None:
            parser.error("local requires --output")
        args.output.mkdir(parents=True, exist_ok=False)
        capture(args.output)
        print("Local-only PNGs:", args.output)
        return
    if not args.allow_cloud or args.output:
        parser.error("Remote runs require --allow-cloud and never accept external files")
    if args.target in DEVICES:
        return mobile(args.target)
    require("PERCY_TOKEN")
    cli = Path("node_modules/.bin/percy").resolve()
    if not cli.is_file():
        parser.error("Install @percy/cli first")
    token = os.environ.pop("PERCY_TOKEN")
    with tempfile.TemporaryDirectory() as folder:
        capture(Path(folder))
        subprocess.run([str(cli), "upload", folder], check=True, timeout=240,
                       env={**os.environ, "PERCY_TOKEN": token})


if __name__ == "__main__":
    main()
