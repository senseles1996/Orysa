"""Offline Dev panel regression search. Propose a tested patch, never execute generated code."""
import argparse
import difflib
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "static/owner-console.js"
METRICS = {"innerWidth": "document.documentElement.clientWidth",
           "innerHeight": "document.documentElement.clientHeight"}
HTML = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta name="csrf-token" content="fixture"><script defer src="/static/owner-console.js"></script>
<main><img src="/sample.svg"></main>"""


def inspect(browser, source):
    failures = set()
    for width in (320, 390, 430):
        page = browser.new_page(viewport={"width": width, "height": 844}, is_mobile=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def serve(route):
            url = urlsplit(route.request.url)
            if url.netloc != "fixture.invalid":
                return route.abort()
            if url.path == "/static/owner-console.js":
                return route.fulfill(body=source, content_type="application/javascript")
            if url.path == "/static/owner-console.css":
                return route.fulfill(path=ROOT / "static/owner-console.css")
            if url.path == "/sample.svg":
                return route.fulfill(content_type="image/svg+xml",
                                     body='<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"/>')
            if url.path == "/":
                return route.fulfill(content_type="text/html", body=HTML)
            return route.abort()

        page.route("**/*", serve)
        page.set_default_timeout(5000)
        page.add_init_script("""const attach = Element.prototype.attachShadow;
            Element.prototype.attachShadow = function(options) {
              return attach.call(this, this.id === 'orysa-dev' ? {mode:'open'} : options);
            }""")
        page.goto("https://fixture.invalid/")
        page.click("#open")
        for size in (24, 990):
            page.locator("img").evaluate("(el, w) => el.width = w", size)
            page.click("#here")
            report = page.inner_text("pre")
            actual = page.evaluate("""() => {
              const d = document.documentElement;
              return [d.clientWidth, d.clientHeight, d.scrollWidth - d.clientWidth];
            }""")
            match = re.search(r"(\d+)×(\d+) · вихід за межі (\d+)px", report)
            if errors or not match or (size == 990) != (actual[2] > 0):
                raise RuntimeError("Inconclusive mobile fixture")
            for key, seen, expected in zip(("width", "height", "overflow"), map(int, match.groups()), actual):
                if seen != expected:
                    failures.add(key)
                    print(f"{width}px {key}: reported {seen}, expected {expected}")
        page.close()
    return failures


def candidate(source, failures):
    start = source.index("  function measure() {")
    end = source.index("\n  }", start)
    body = source[start:end]
    for token, replacement in METRICS.items():
        if failures.intersection({"width", "overflow"} if token == "innerWidth" else {"height"}):
            body = re.sub(r"(?<![.\w])" + token + r"\b", replacement, body)
    return source[:start] + body + source[end:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--patch", type=Path)
    args = parser.parse_args()
    source = TARGET.read_text(encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        failures = inspect(browser, source)
        if not failures:
            print("All six layout probes passed")
            return
        if not args.patch:
            raise SystemExit("Dev metric regression")
        proposed = candidate(source, failures)
        subprocess.run(["node", "--check", "-"], input=proposed, text=True, check=True)
        if proposed == source or inspect(browser, proposed) or TARGET.read_text(encoding="utf-8") != source:
            raise SystemExit("No verified repair")
        diff = difflib.unified_diff(source.splitlines(True), proposed.splitlines(True),
                                    "a/static/owner-console.js", "b/static/owner-console.js")
        with args.patch.open("x", encoding="utf-8") as output:
            output.writelines(diff)
        print("Verified patch ready for review")


if __name__ == "__main__":
    main()
