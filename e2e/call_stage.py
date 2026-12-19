"""Two live WebRTC peers, an active studio cover and an unavailable 3D asset."""
import os
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright

from chat_flow import register
from relay_peer import wait_for_media, assert_relay, install_peer
import model_studio


def check(port, *, relay):
    base = f"http://127.0.0.1:{port}"
    alice, bob = register(port, "alice_test"), register(port, "bob_test")
    for user, name, model in [(alice, "bob_test", 4), (bob, "alice_test", 1)]:
        assert user.post_json(f"/users/{name}/follow", {})[0] == 200
        settings = dict(model_studio.DEFAULT, model=model, active=1)
        assert user.post_json("/model/save", {"revision": 0, "settings": settings})[0] == 200

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which(
            "google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required"])
        errors = []

        def session(user):
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                    service_workers="block")
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in user.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            install_peer(page, relay)
            return page

        caller, receiver = session(alice), session(bob)
        receiver.route("**/models/runway-*.glb*", lambda route: route.abort())
        receiver.goto(base + "/messages/alice_test")
        caller.goto(base + "/calls/bob_test")
        expect(caller.locator(".call-photo")).to_be_visible()
        public = caller.locator(".call-portrait").evaluate("e => JSON.parse(e.dataset.cover)")
        assert set(public) == {"model", "face", "jaw", "body", "tone", "hair", "light"}
        assert public["model"] == 1
        caller.locator('[data-call-mode="avatar"]').click()
        receiver.locator(".incoming-call a").click(timeout=15000)
        for page in (caller, receiver):
            expect(page.locator(".call-duration")).to_be_hidden()
            assert not page.evaluate("""performance.getEntriesByType('resource').some(
                e => /avatar3d|runway-3d|[.]glb/.test(e.name))""")
        receiver.get_by_role("button", name="Прийняти").click()
        for page in (caller, receiver):
            expect(page.locator(".call-duration")).to_be_visible(timeout=20000)
            assert_relay(page, 1, relay)
            assert page.evaluate("""peerUnderTest.getSenders().map(s => s.track?.kind)
                .filter(Boolean).join(',') === 'audio'""")
        expect(caller.locator(".call-bust.live canvas")).to_be_visible(timeout=16000)
        expect(receiver.locator(".call-fallback")).to_be_visible()
        expect(receiver.locator(".call-photo")).to_be_visible()
        for page in (caller, receiver):
            wait_for_media(page, """async () => {
                const card = document.querySelector('.call-portrait');
                const stats = [...(await peerUnderTest.getStats()).values()];
                return stats.some(s => s.type === 'inbound-rtp' && s.bytesReceived > 0)
                    && Number(card.style.getPropertyValue('--voice')) > 0;
            }""", timeout=10000)
            expect(page.locator(".call-duration")).not_to_have_text("00:00")
        expect(caller.locator(".call-runway-toggle")).to_be_visible()
        for width, height in [(320, 568), (390, 844)]:
            caller.set_viewport_size({"width": width, "height": height})
            assert caller.evaluate("""() => {
                const mic = document.querySelector('.call-device:not([hidden])').getBoundingClientRect();
                const end = document.querySelector('#call-hangup').getBoundingClientRect();
                const shared = document.querySelector('.call-runway-toggle').getBoundingClientRect();
                return mic.width >= 100 && end.width >= 100 && shared.y >= end.bottom
                    && document.documentElement.scrollWidth <= innerWidth;
            }""")
        if os.getenv("CALL_SHOTS"):
            caller.screenshot(path=Path(os.environ["CALL_SHOTS"]) / "connected.png")
        caller.locator("#call-hangup").click()
        for page in (caller, receiver):
            expect(page.locator(".call-duration")).to_be_hidden(timeout=10000)
            expect(page.locator(".call-bust canvas")).to_have_count(0)
            expect(page.locator(".call-fallback")).to_be_hidden()
            expect(page.locator(".call-photo")).to_be_visible()
        assert not errors, errors
        browser.close()
        print("Avatar audio, delayed render, failed model, timer and teardown OK")
