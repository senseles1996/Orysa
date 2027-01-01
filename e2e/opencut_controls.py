"""Exercise the standalone editor's actual CSS with representative markup.

Run with: python e2e/opencut_controls.py
This does not require the pinned OpenCut bundle or exercise the editor's
React logic; it guards the adapted action selectors, sizes and focus styles.
"""

from pathlib import Path
import re
from shutil import which

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
EDITOR_CSS = ROOT / "opencut/mobile.css"
TOKENS = (
    "orysa-button-height", "orysa-button-radius", "orysa-button-pad",
    "orysa-button-gap", "orysa-focus-width", "orysa-icon-hit",
    "orysa-on-orbit", "orysa-lavender", "orysa-lilac", "orysa-blush",
    "fluid-orbit",
)


def check_tokens():
    # The isolated editor build mirrors these tokens, not the main layout CSS.
    editor = EDITOR_CSS.read_text()
    # Shared dimensions now live in styles.css. Colours are in orysa-ui.css.
    main = "\n".join((ROOT / "static" / name).read_text()
                     for name in ("styles.css", "orysa-ui.css"))
    for name in TOKENS:
        pattern = rf"--{name}\s*:\s*([^;]+);"
        local, shared = re.search(pattern, editor), re.search(pattern, main)
        assert local and shared, f"Missing editor or app token: --{name}"
        assert local.group(1).strip() == shared.group(1).strip(), name


FIXTURE = """<!doctype html><html lang="uk" class="dark"><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}
html,body{height:100%}
button{font:inherit;border:0;background:transparent;color:inherit}
header{display:flex;align-items:center;justify-content:space-between;height:54.4px;padding:0 12px}
header>div,header nav{display:flex;align-items:center;gap:4px;min-width:0}
.project-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0}
[data-orysa-export]{height:38px;display:flex;align-items:center;padding:2px}
[data-orysa-import]{height:28px}
[data-orysa-export-confirm]{height:36px;width:100%}
.phone-cut{height:calc(100% - 54.4px)!important}
.media-bar{display:flex;align-items:center;justify-content:space-between;height:44px}
.export-menu{position:fixed;inset:64px 12px auto;margin:auto;width:min(300px,calc(100% - 24px));background:#17161d;padding:12px}
</style></head><body>
<header>
  <div><button class="back-orysa">‹ Назад</button><span class="project-name">Мій довгий проєкт</span></div>
  <nav><button data-orysa-export><div><span>Експорт</span></div></button></nav>
</header>
<div class="phone-cut">
  <nav><button aria-pressed="false">Медіа</button><button aria-pressed="true">Перегляд</button><button aria-pressed="false">Властивості</button></nav>
  <div class="workspace">
    <section class="cut-intro">
      <strong>З чого почнемо?</strong>
      <p>Виберіть відео або фото.</p>
      <label>＋ Додати з галереї<input type="file" accept="video/*,image/*"></label>
    </section>
    <section class="media-bar" hidden><span>Файли</span><button data-orysa-import>＋ Додати</button></section>
  </div>
  <div class="cut-guide" role="status">Тут буде монтажна шкала</div>
  <div class="sequence"><button data-cut-action="Розділити" aria-label="Розділити">✂</button></div>
</div>
<section hidden class="export-menu" role="dialog">
  <p class="export-note">До 25 МБ. Перевірте відео в Orysa.</p>
  <button data-orysa-export-confirm>Повернути в Orysa</button>
</section>
</body></html>"""


def check_target(element, height=44, primary=False):
    result = element.evaluate("""el => {
        const rect = el.getBoundingClientRect(), css = getComputedStyle(el);
        return {width:rect.width,height:rect.height,
            hit:el.contains(document.elementFromPoint(rect.x+rect.width/2, rect.y+rect.height/2)),
            background:css.backgroundImage,color:css.color}
    }""")
    assert result["width"] >= 44 and result["height"] >= height, result
    assert result["hit"], result
    if primary:
        assert "linear-gradient" in result["background"], result
        assert result["color"] == "rgb(38, 22, 50)", result


def check_focus(element):
    focus = element.evaluate("el => { const s=getComputedStyle(el);return [s.outlineStyle,s.outlineWidth] }")
    assert focus == ["solid", "2px"], focus


def check(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height},
                            reduced_motion="reduce")
    page.set_content(FIXTURE)
    page.add_style_tag(path=EDITOR_CSS)
    page.add_style_tag(content="[hidden]{display:none!important}")
    back = page.locator(".back-orysa")
    export = page.locator("header [data-orysa-export]")
    active = page.locator(".phone-cut nav [aria-pressed=true]")
    label = page.locator(".cut-intro label")
    check_target(back)
    check_target(export, primary=True)
    check_target(active, primary=True)
    check_target(label, height=48, primary=True)
    for tab in page.locator(".phone-cut nav button").all():
        check_target(tab)
    page.keyboard.press("Tab")
    assert back.evaluate("el => el === document.activeElement")
    check_focus(back)
    page.keyboard.press("Tab")
    assert export.evaluate("el => el === document.activeElement")
    check_focus(export)
    label.locator("input").focus()
    check_focus(label)
    # Preserve the existing compact editing control geometry.
    assert page.locator("[data-cut-action]").bounding_box()["height"] == 43
    page.locator(".cut-intro").evaluate("el => el.hidden=true")
    page.locator(".media-bar").evaluate("el => el.hidden=false")
    importer = page.locator("[data-orysa-import]")
    check_target(importer, primary=True)
    importer.focus()
    check_focus(importer)
    page.locator(".export-menu").evaluate("el => el.hidden=false")
    confirm = page.locator("[data-orysa-export-confirm]")
    check_target(confirm, height=48, primary=True)
    confirm.focus()
    check_focus(confirm)
    for button in (importer, export, confirm):
        button.evaluate("el => el.disabled=true")
        assert button.is_disabled()
        assert button.evaluate("el => getComputedStyle(el).backgroundImage") == "none"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.close()


if __name__ == "__main__":
    check_tokens()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        for viewport in ((320, 568), (390, 844), (844, 390), (1280, 800)):
            check(browser, *viewport)
            print(f"OpenCut control CSS: {viewport[0]} × {viewport[1]} passed")
        browser.close()
