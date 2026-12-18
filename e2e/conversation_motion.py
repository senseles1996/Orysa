"""Exercise chat motion against a disposable server and a fake microphone."""
import json
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


# Observe the actual short transitions without racing the test runner.
PROBE = """
window.bubbleEntries = [];
addEventListener("transitionend", e => {
  const ms = Math.round(e.elapsedTime * 1000);
  if (e.target.matches(".bubble") && e.propertyName === "transform") {
    bubbleEntries.push([e.target.closest(".bubble-row").id, ms]);
    document.documentElement.dataset.entries = bubbleEntries.length;
  } else if (e.target.matches(".chat-status") && e.propertyName === "opacity") {
    document.documentElement.dataset.notice = ms;
  } else if (e.target.id === "call-audio" && e.pseudoElement === "::after" && e.propertyName === "transform") {
    document.documentElement.dataset.stroke = ms;
  }
});
"""


def check(port):
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "iris_demo")
    friend = register(port, "noah_demo")
    for client, name in [(owner, "noah_demo"), (friend, "iris_demo")]:
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200
    assert friend.post_json("/messages/iris_demo", {"body": "Початок"})[0] == 201
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=[
            "--disable-webgl", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = browser.new_page(viewport={"width": 390, "height": 780}, locale="uk-UA",
                                service_workers="block", reduced_motion="no-preference")
        page.set_default_timeout(6000)
        page.add_init_script(PROBE)
        page.context.add_cookies([{"name": k, "value": v, "url": base}
                                  for k, v in owner.cookies.items()])
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/messages/noah_demo")
        rows = page.locator(".conversation > .bubble-row")
        expect(rows).to_have_count(1)
        expect(rows.first).to_have_css("animation-name", "none")
        expect(rows.first.locator(".bubble")).to_have_css("transition-property", "translate")

        # Reconnect with an entire batch. The older rows should never fly in.
        page.context.set_offline(True)
        root = page.locator("html")
        expect(root).to_have_attribute("data-notice", "120")
        for i in range(3):
            assert friend.post_json("/messages/iris_demo", {"body": f"Привіт {i}"})[0] == 201
        assert friend.post_json("/messages/iris_demo/typing")[0] == 200
        page.context.set_offline(False)
        expect(rows).to_have_count(4)
        expect(page.locator(".typing-dots i").first).to_have_css("animation-iteration-count", "3")
        expect(page.locator(".chat-status")).to_be_hidden()
        expect(root).to_have_attribute("data-entries", "1")
        expect(rows.last).to_have_css("animation-name", "none")
        assert page.evaluate("bubbleEntries") == [[rows.last.get_attribute("id"), 160]]

        field = page.locator("#reply-box")
        field.fill("Одна відповідь")
        field.press("Enter")
        expect(rows).to_have_count(5)
        expect(root).to_have_attribute("data-entries", "2")
        assert rows.last.evaluate("el => el.matches('.bubble-new.mine')")
        expect(field).to_have_value("")
        page.emulate_media(reduced_motion="reduce")
        expect(page.locator(".typing-dots i").first).to_have_css("animation-name", "none")
        field.fill("Без руху")
        field.press("Enter")
        expect(rows).to_have_count(6)
        assert rows.evaluate_all("""rows => rows.every(row =>
            !row.getAnimations().length && !row.querySelector('.bubble').getAnimations().length)""")
        page.emulate_media(reduced_motion="no-preference")
        assert rows.last.evaluate("row => !row.getAnimations({subtree:true}).length")
        page.reload()
        expect(rows).to_have_count(6)
        expect(page.locator(".bubble-new")).to_have_count(0)

        # Follow the real pause state, including a static slash with reduced motion.
        page.locator(".chat-call").click()
        page.locator('[data-call-mode="audio"]').click()
        mic = page.locator("#call-audio")
        expect(mic).to_have_attribute("data-state", "on")
        mic.click()
        expect(mic).to_have_attribute("data-state", "paused")
        expect(root).to_have_attribute("data-stroke", "90")
        page.emulate_media(reduced_motion="reduce")
        mic.click()
        expect(mic).to_have_attribute("data-state", "on")
        mic.click()
        expect(mic).to_have_attribute("data-state", "paused")
        assert mic.evaluate("btn => getComputedStyle(btn, '::after').transform !== 'none' && "
                            "!btn.getAnimations({subtree:true}).some(a => a.effect.pseudoElement)")
        page.locator("#call-hangup").click()
        expect(mic).to_be_hidden()

        # Group refreshes rebuild rows without stable IDs. Older and newly
        # rendered rows must both stay still, including in a narrow RTL layout.
        code, _, body = owner.post_json("/chats", {"title": "Робота", "usernames": "noah_demo"})
        assert code == 201
        group = "/chats/" + str(json.loads(body)["id"])
        assert friend.post_json(group + "/messages", {"body": "Перша"})[0] == 201
        page.set_viewport_size({"width": 320, "height": 640})
        page.emulate_media(reduced_motion="no-preference")
        page.context.add_cookies([{"name": "lang", "value": "ar", "url": base},
                                  {"name": "orysa_theme", "value": "light", "url": base}])
        page.goto(base + group)
        expect(root).to_have_attribute("dir", "rtl")
        expect(root).to_have_attribute("data-theme", "light")
        expect(rows).to_have_count(1)
        assert friend.post_json(group + "/messages", {"body": "Друга"})[0] == 201
        page.locator(".chat-refresh").click()
        expect(rows).to_have_count(2)
        expect(page.locator(".bubble-new")).to_have_count(0)
        assert rows.evaluate_all("rows => rows.every(row => !row.getAnimations({subtree:true}).length)")
        assert page.evaluate("!bubbleEntries.length && document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
