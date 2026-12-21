"""Check rendered controls against viewport edges on disposable accounts."""
from pathlib import Path
from shutil import which
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_app import Client, social_app

BOUNDS = """() => {
  const problems = [];
  let count = 0;
  if (document.documentElement.scrollWidth > innerWidth + 1) problems.push("document");
  for (const el of document.querySelectorAll('a[href],button,summary,[role="button"],input:not([type=hidden]),select,textarea')) {
    const r = el.getBoundingClientRect();
    if (r.width <= 1 || r.height <= 1 || !el.checkVisibility({visibilityProperty:true})) continue;
    count++;
    if (el.matches(".bottom-nav a, .bottom-nav button") && !document.querySelector("dialog:modal") && (r.top < -1 || r.bottom > innerHeight + 1 ||
        !el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2))))
      problems.push(["unreachable", el.getAttribute("href")]);
    if (r.left >= -1 && r.right <= innerWidth + 1) continue;
    let rail = el.parentElement;
    while (rail && rail !== document.body && !/auto|scroll/.test(getComputedStyle(rail).overflowX))
      rail = rail.parentElement;
    if (rail && rail !== document.body && rail.scrollWidth > rail.clientWidth && r.width <= rail.clientWidth + 1) continue;
    problems.push([el.tagName, el.className, (el.textContent || el.name || '').trim().slice(0,24),
                   Math.round(r.left), Math.round(r.right)]);
  }
  return {count, problems};
}"""


def check(port):
    base = f"http://127.0.0.1:{port}"
    user = Client(port)
    assert user.request("POST", "/register", data={
        "username": "bounds_demo", "display_name": "Орися",
        "password": "temporary123", "date_of_birth": "1990-01-01",
        "rules_accepted": "1"})[0] == 303
    assert user.post_json("/posts", {"body": "Сьогодні обираю фіолетовий 💜"})[0] == 201
    assert user.post_json("/looks/save", {"name": "Вечірній образ"})[0] == 201
    problems, total = [], 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--disable-webgl"])
        page = browser.new_page(locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.add_init_script("Object.defineProperty(navigator,'connection',{value:{saveData:true}})")
        for signed, paths in [
            (False, ["/", "/?feed=all", "/login", "/register"]),
            (True, ["/", "/people", "/looks", "/tryon", "/studio", "/marketplace", "/live",
                    "/avatar", "/shop", "/settings", "/profile/bounds_demo", "/messages", "/trending", "/search", "/search?q=bounds", "/watch"]),
        ]:
            if signed:
                page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            for path in paths:
                response = page.goto(base + path)
                target = "/profile/bounds_demo#wardrobe" if path == "/avatar" else path.split("?")[0]
                assert response.ok and page.url.split("?")[0] == base + target, (path, page.url)
                if path in ("/watch", "/search?q=bounds"):
                    assert page.locator(".home-world, .home-links").count() == 0
                    assert page.locator(".feed-tabs a").first.is_visible()
                if path == "/avatar":
                    page.locator("dialog.profile-wardrobe:modal").wait_for(state="visible")
                for width, height in ((320, 640), (390, 844), (768, 960), (844, 390)):
                    page.set_viewport_size({"width": width, "height": height})
                    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
                    result = page.evaluate(BOUNDS)
                    total += result["count"]
                    if result["problems"]:
                        problems.append((path, width, result["problems"][:5]))
        browser.close()
    print("Controls measured:", total)
    assert not problems, problems


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
