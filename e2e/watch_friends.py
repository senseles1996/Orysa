"""Direct invitation from the video feed and a two-device shared clock."""
from pathlib import Path
from shutil import which
import json
import subprocess
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port, root):
    base = f"http://127.0.0.1:{port}"
    a, b = [register(port, name) for name in ("cliphost", "clipguest")]
    errors, sends = [], []
    for account, peer in ((a, "clipguest"), (b, "cliphost")):
        assert account.post_json(f"/users/{peer}/follow")[0] == 200
    file = root / "clip.webm"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=270x480:rate=12:duration=22", "-c:v", "libvpx",
                    "-threads", "1", str(file)], check=True)
    code, _, data = a.post_multipart("/posts", fields={"body":"Море й гори"}, file_field="image",
                                     filename=file.name, file_bytes=file.read_bytes(), file_type="video/webm")
    assert code == 201
    pid = json.loads(data)["id"]
    assert a.request("POST", f"/studio/edit/{pid}", {
        "csrf_token": a.csrf(), "trim_start":"1", "trim_end":"19"})[0] == 303

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def device(client, width):
            page = browser.new_page(viewport={"width":width,"height":640}, has_touch=True, is_mobile=True,
                                    reduced_motion="reduce", locale="uk-UA", service_workers="block")
            page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in client.cookies.items()])
            page.set_default_timeout(14000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda r: sends.append(r.post_data_json["action"])
                    if r.method == "POST" and r.url.endswith("/together") else None)
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base+"/") else r.abort())
            return page

        owner, guest = device(a, 320), device(b, 390)
        owner.goto(base + "/watch?studio=1")
        button = owner.locator(f"#slide-{pid} .watch-together")
        expect(button).to_be_visible()
        button.tap()
        friend = owner.locator(".wf-friend")
        expect(friend).to_have_count(1)
        expect(friend).to_contain_text("@clipguest")
        assert not sends
        assert owner.locator(".watch-friends").evaluate("d=>d.scrollWidth<=d.clientWidth")
        # A second tap while the first request is pending must not send twice.
        friend.evaluate("button=>{button.click();button.click()}")
        owner.wait_for_url(base+"/messages/clipguest")
        expect(owner.locator(".together-clip")).to_be_visible()
        media = []
        guest.on("request", lambda r: media.append(r.url) if r.resource_type == "media" else None)
        guest.goto(base+"/messages/cliphost")
        card = guest.locator(".pair-clip")
        expect(card).to_be_visible()
        expect(card).to_contain_text("cliphost")
        expect(card).to_contain_text("0:18")
        expect(card).to_contain_text("Дивитися разом")
        expect(guest.locator(".bubble:has(.pair-clip) > p")).to_be_hidden()
        assert card.evaluate("b=>b.scrollWidth<=b.clientWidth")
        assert not media and sends == ["invite"]
        expect(guest.locator(".together-clip")).to_have_count(0)
        guest.locator("#reply-box").fill("Моя чернетка")
        card.tap()
        expect(guest.locator(".together-clip")).to_be_visible()
        expect(card).to_contain_text("Керування")
        expect(guest.locator("#reply-box")).to_have_value("Моя чернетка")
        assert sends == ["invite", "join"]
        owner.locator(".together-play").tap()
        for page in (owner,guest):
            page.wait_for_function("()=>{const v=document.querySelector('.together-clip');return v&&!v.paused&&v.currentTime>1.2}")
        clock = lambda p: p.locator(".together-clip").evaluate("v=>v.currentTime")
        assert abs(clock(owner)-clock(guest)) < 1.3, sends
        guest.locator(".together-play").tap()
        for page in (owner,guest):
            page.wait_for_function("()=>document.querySelector('.together-clip').paused")
        guest.locator(".together-clip").evaluate("v=>v.currentTime=8")
        owner.wait_for_function("()=>Math.abs(document.querySelector('.together-clip').currentTime-8)<.4")
        assert sends == ["invite","join","play","pause","seek"], sends

        # A failed native seek on a paused clip used to leave the guest
        # stuck at the wrong frame forever (the version never advanced).
        guest.route("**/together", lambda r: r.abort("connectionfailed")
                    if r.request.method == "POST" else r.fallback(), times=1)
        with guest.expect_event("requestfailed", predicate=lambda r: r.url.endswith("/together")):
            guest.locator(".together-clip").evaluate("v=>v.currentTime=14")
        guest.wait_for_function("()=>Math.abs(document.querySelector('.together-clip').currentTime-8)<.4")
        assert abs(clock(guest)-clock(owner)) < .4
        assert sends == ["invite","join","play","pause","seek","seek"], sends
        owner.reload()
        expect(owner.locator(".together-clip")).to_have_count(0)
        expect(owner.locator(".together-join")).to_be_visible()
        expect(owner.locator(".pair-clip")).to_contain_text("Повернутися")
        guest.locator(".together-end").tap()
        guest.locator(".together-confirm").tap()
        expect(card).to_have_count(0)
        expect(guest.locator(".together-clip")).to_have_count(0)
        expect(guest.locator(".bubble > p").filter(has_text="Подивімося відео")).to_be_visible()
        expect(guest.locator("#reply-box")).to_have_value("Моя чернетка")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp+"/app.db", tmp+"/uploads")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port, Path(tmp))
            print("Invitation, consent, synchronized playback, pause, seek and refresh passed")
        finally:
            server.shutdown()
            server.server_close()
