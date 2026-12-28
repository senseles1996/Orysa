"""Check Figma action roles on real authenticated Orysa screens.

Uses disposable accounts and Chromium touch viewports. Aura exercises the
still-image fallback; the GPU/scene rendering is covered by mobile_clients.
"""
import argparse
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app

WIDTHS = (320, 390, 430)
SECONDARY = {
    "dark": ("rgb(39, 42, 48)", "rgb(246, 247, 248)"),
    "light": ("rgb(235, 237, 240)", "rgb(23, 25, 29)"),
}
QUIET = {"dark": "rgb(223, 229, 240)", "light": "rgb(51, 71, 106)"}


def action(page, selector, role, theme, *, size=48, radius=16):
    node = page.locator(selector).first
    expect(node).to_be_visible()
    info = node.evaluate("""e => {
        const r=e.getBoundingClientRect(), s=getComputedStyle(e);
        return {width:r.width,height:r.height,radius:s.borderRadius,
          image:s.backgroundImage,bg:s.backgroundColor,text:s.color};
    }""")
    assert info["width"] >= 44 and info["height"] >= size - .5, (selector, info)
    assert info["radius"] == f"{radius}px", (selector, info)
    if role == "primary":
        assert "144.145deg" in info["image"], (selector, info)
        assert all(color in info["image"] for color in
                   ("rgb(171, 152, 255)", "rgb(223, 173, 250)", "rgb(255, 185, 191)")), info
        assert info["text"] == "rgb(38, 22, 50)", info
    elif role == "secondary":
        assert info["image"] == "none" and (info["bg"], info["text"]) == SECONDARY[theme], (selector, info)
    elif role == "quiet":
        assert info["image"] == "none" and info["bg"] == "rgba(0, 0, 0, 0)" and info["text"] == QUIET[theme], (selector, info)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), selector


def check(port, output=None):
    base = f"http://127.0.0.1:{port}"
    me, peer = (register(port, name) for name in ("figma_owner", "figma_peer"))
    assert peer.post_json("/messages/figma_owner", {"body": "Перевірка дизайну"})[0] == 201
    with sync_playwright() as pw:
        bundled = Path(pw.chromium.executable_path)
        browser = pw.chromium.launch(
            executable_path=str(bundled) if bundled.is_file() else which("google-chrome") or which("chromium"),
            args=["--disable-webgl"])
        for theme in ("dark", "light"):
            errors = []
            page = browser.new_page(locale="uk-UA", color_scheme=theme, is_mobile=True,
                has_touch=True, reduced_motion="reduce", service_workers="block",
                viewport={"width": 320, "height": 844})
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.set_default_timeout(10000)
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(base + "/") else route.abort())
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in me.cookies.items()] +
                                     [{"name": "orysa_theme", "value": theme, "url": base}])

            def go(path):
                response = page.goto(base + path)
                assert response.ok
                expect(page.locator("html")).to_have_attribute("data-theme", theme)

            def layouts(name, rules):
                for width in WIDTHS:
                    page.set_viewport_size({"width": width, "height": 844})
                    for selector, role, mode, size, radius in rules:
                        action(page, selector, role, mode, size=size, radius=radius)
                    if output and width == 390:
                        page.screenshot(path=output / f"{name}-{theme}.png",
                                        animations="disabled", caret="hide", scale="css")

            go("/messages")
            layouts("inbox", [(".screen-head .chat-start", "primary", theme, 44, 22)])
            go("/messages/figma_peer")
            page.locator(".message-form textarea[name=body]").fill("Привіт!")
            layouts("chat", [(".message-form button[type=submit]", "primary", theme, 44, 22)])
            go("/")
            page.locator(".fluid-plus").click()
            page.locator("[data-create=post]").click()
            layouts("feed", [(".composer-actions button[type=submit]", "primary", theme, 48, 16)])
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 844})
                assert page.locator(".feed-actions .composer-media").evaluate("""media => {
                    const boxes = [...media.querySelectorAll(':scope > .btn')]
                      .filter(b => b.getClientRects().length).map(b => b.getBoundingClientRect());
                    return boxes.length === 4 && new Set(boxes.map(r => r.x)).size === 2 &&
                      boxes.every(r => r.height >= 48 && Math.abs(r.width - boxes[0].width) <= 1);
                }"""), width
            go("/profile/figma_peer")
            layouts("profile", [
                ('.loft-visitor [data-following="0"]', "primary", theme, 48, 16),
                ('.loft-visitor a[href^="/messages/"]', "secondary", theme, 48, 16),
            ])
            go("/profile/figma_owner")
            page.locator(".loft-story-add").click()
            layouts("profile-create", [
                (".loft-create button:first-child", "primary", theme, 48, 16),
                (".loft-create button:last-child", "quiet", theme, 48, 16),
            ])
            page.locator(".loft-create button:last-child").click()
            expect(page.locator(".loft-create")).to_be_hidden()
            go("/video-editor")
            layouts("video", [
                (".studio-ready .file-btn", "secondary", theme, 48, 16),
                (".studio-ready .studio-start", "secondary", theme, 48, 16),
                (".composer-actions button[type=submit]", "primary", theme, 48, 16),
            ])
            page.locator(".studio-ready .cut-open").click()
            modal = 'dialog[data-testid="video-editor"]'
            layouts("video-tools", [
                (modal + " > .quick-pick", "primary", theme, 48, 16),
                (modal + " .cut-actions > .btn-secondary", "quiet", theme, 48, 16),
            ])
            expect(page.locator(modal + " .cut-actions > .btn-primary")).to_be_hidden()
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 844})
                assert page.locator(modal).evaluate("""e => {
                    const widths = [...e.querySelectorAll('.oc-pro,.oc-open')].map(b => b.getBoundingClientRect().width);
                    const actions = e.querySelector('.cut-actions');
                    const cancel = actions.querySelector('.btn-secondary');
                    return (widths.length !== 2 || Math.abs(widths[0]-widths[1]) <= 1) &&
                        Math.abs(actions.clientWidth-cancel.offsetWidth) <= 1;
                }"""), width
            pick = page.locator(modal + " > .quick-pick")
            page.keyboard.press("Tab")
            pick.focus()
            expect(pick).to_be_focused()
            ring = pick.evaluate("""e => [e.matches(':focus-visible'),
                getComputedStyle(e).outlineWidth, getComputedStyle(e).outlineColor]""")
            assert ring == [True, "2px", "rgb(178, 203, 250)" if theme == "dark" else "rgb(51, 91, 150)"], ring
            page.keyboard.press("Escape")
            expect(page.locator(modal)).to_be_hidden()
            go("/me?tab=world&room=aura")
            layouts("aura", [
                (".aura-choice", "secondary", "dark", 44, 16),
                (".aura-inspect", "primary", "dark", 44, 16),
                (".aura-power", "", "dark", 44, 22),
            ])
            page.locator(".aura-inspect").click()
            layouts("aura-detail", [
                (".aura-detail .aura-lamp", "", "dark", 48, 16),
                (".aura-detail .aura-close", "secondary", "dark", 44, 22),
            ])
            lamp = page.locator(".aura-detail .aura-lamp")
            was = lamp.get_attribute("aria-pressed")
            lamp.click()
            expect(lamp).to_have_attribute("aria-pressed", "false" if was == "true" else "true")
            page.locator(".aura-detail .aura-close").click()
            expect(page.locator(".aura-detail")).to_be_hidden()
            go("/looks")
            layouts("looks", [('form[action="/looks/save"] .btn-primary', "primary", theme, 48, 16)])
            go("/live")
            layouts("live", [(".live-open", "primary", theme, 48, 16)])
            page.locator(".live-open").click()
            expect(page.locator("#new-live")).to_be_visible()
            layouts("live-setup", [('form[action="/live/start"] .btn-primary', "primary", theme, 48, 16)])
            page.locator(".live-collapse").click()
            expect(page.locator("#new-live")).to_be_hidden()
            go("/settings")
            search = page.locator(".settings-search")
            search.fill("Правила")
            expect(page.locator('#about-orysa a[href="/rules"]')).to_be_visible()
            expect(page.locator(".settings-group:visible")).to_have_count(0)
            search.fill("")
            expect(page.locator(".settings-group:visible")).to_have_count(5)
            assert not errors, errors
            page.close()
        browser.close()
    print("Figma actions passed: chat, feed, profile, video, Aura, looks and live × 3 widths × 2 themes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="Optional local screenshot directory")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        server = social_app.make_server("127.0.0.1", 0, str(Path(directory) / "design.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, args.output)
        finally:
            server.shutdown()
            server.server_close()
