"""Keep separate owner photo/create targets and readable profile identity."""
import argparse
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import Client, social_app


def check(port, output=None):
    base = f"http://127.0.0.1:{port}"
    owner = Client(port)
    username = "maximilian_piddubnyi"
    assert owner.request("POST", "/register", data={
        "username": username, "display_name": "Олександр Максиміліан Піддубний",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1", "starter_look": "ocean"})[0] == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--disable-webgl"])
        for theme in ("dark", "light"):
            errors = []
            page = browser.new_page(locale="uk-UA", color_scheme=theme, viewport={"width":320, "height":844},
                                    has_touch=True, is_mobile=True, reduced_motion="reduce",
                                    service_workers="block")
            page.set_default_timeout(10000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                       else route.abort())
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()] +
                                     [{"name": "orysa_theme", "value": theme, "url": base}])
            # Leave the avatar request pending. The account menu, 3D button
            # and Saved tab must be usable before the collection is ready.
            delayed = []
            page.route("**/api/personal-avatar", lambda route: delayed.append(route), times=1)
            with page.expect_request("**/api/personal-avatar"):
                assert page.goto(base + "/profile/" + username, wait_until="domcontentloaded").ok
            expect(page.locator("#pm-studio-tab")).to_be_visible()
            expect(page.locator(".loft-menu [data-edit-profile]")).to_have_count(1)
            expect(page.locator(".profile-edit > summary")).to_be_hidden()
            expect(page.locator('.loft-filters a[href="/saved"]')).to_be_visible()
            delayed[0].continue_()
            expect(page.locator("html")).to_have_attribute("data-theme", theme)
            expect(page.locator(".loft-story-add")).to_be_visible()
            page.evaluate("document.fonts.ready")
            for width, height in ((320, 844), (390, 844), (430, 844), (844, 390)):
                page.set_viewport_size({"width": width, "height": height})
                page.locator(".loft-idbar").scroll_into_view_if_needed()
                page.wait_for_function("""() => {
                  const r = document.querySelector('.loft-idbar').getBoundingClientRect();
                  return r.top >= 0 && r.bottom <= innerHeight;
                }""")
                info = page.locator(".loft-idbar").evaluate("""row => {
                    const portrait = row.querySelector('.profile-picture');
                    const camera = portrait.querySelector('svg');
                    const create = row.querySelector('.loft-story-add');
                    const shortcut = row.querySelector('.loft-actions a');
                    // Compact covers use the portrait itself as the photo action (#396).
                    const badge = camera.getBoundingClientRect();
                    const r = badge.width ? badge : portrait.getBoundingClientRect();
                    const c = create.getBoundingClientRect();
                    const center = rect => [rect.x + rect.width / 2, rect.y + rect.height / 2];
                    const hit = (node, x, y) => node.contains(document.elementFromPoint(x, y));
                    const width = textNode => {
                      const range = document.createRange();
                      range.selectNodeContents(textNode);
                      return range.getBoundingClientRect().width;
                    };
                    return {
                      camera: center(r), create: center(c), cameraHit: hit(portrait, ...center(r)),
                      createHit: hit(create, ...center(c)),
                      separate: badge.width ? r.right < c.left || c.right < r.left : center(r)[0] < c.left - 7,
                      expandedCreateHit: [-19, 19].every(dx => hit(create, center(c)[0] + dx, center(c)[1])),
                      plusGlyph: width(create),
                      shortcutLabel: width([...shortcut.childNodes].find(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim())),
                      sameFont: [getComputedStyle(portrait, '::before'), getComputedStyle(create),
                        getComputedStyle(shortcut)].every(style => style.fontFamily === getComputedStyle(row).fontFamily),
                      noOverflow: document.documentElement.scrollWidth <= innerWidth + 1
                    };
                }""")
                assert all(info[key] for key in ("cameraHit", "createHit", "separate", "expandedCreateHit",
                                                 "sameFont", "noOverflow")), (theme, width, info)
                assert info["plusGlyph"] > 0 and info["shortcutLabel"] > 0, (theme, width, info)
                if output:
                    page.screenshot(path=output / f"profile-identity-{theme}-{width}.png", animations="disabled", scale="css")
                # Tap the visible photo action on each layout and check that
                # a transparent create hit area cannot steal photo activation.
                with page.expect_file_chooser() as chooser:
                    page.touchscreen.tap(*info["camera"])
                chooser.value.set_files([])
                expect(page.locator("dialog.picture-dialog")).to_be_visible()
                page.locator(".picture-close").tap()
                expect(page.locator("dialog.picture-dialog")).to_be_hidden()
                expect(page.locator(".loft-create")).to_be_hidden()
                page.touchscreen.tap(*info["create"])
                expect(page.locator(".loft-create")).to_be_visible()
                page.locator(".loft-create button:last-child").tap()
                expect(page.locator(".loft-create")).to_be_hidden()
                print(theme, width, info, flush=True)
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="Optional local screenshot directory")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        server = social_app.make_server("127.0.0.1", 0, str(Path(directory) / "profile.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, args.output)
        finally:
            server.shutdown()
            server.server_close()
