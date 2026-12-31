"""Verify the creator's 1v1 guide and scoring using disposable local accounts."""
import json
import os
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(port):
    origin = f"http://127.0.0.1:{port}"
    host, guest, viewer = [register(port, u) for u in ("battle_host", "battle_guest", "battle_fan")]
    code, _, body = host.post_json("/live/start", {"title": "Duet"})
    assert code == 201
    gifts = f"/live/{json.loads(body)['id']}/gifts"
    assert host.post_json(gifts, {"kind": "battle"})[0] == 409
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or which("chromium") or which("google-chrome"),
            args=["--disable-webgl", "--allow-loopback-in-peer-connection", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        errors = []

        def enter(client):
            page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 640},
                                    has_touch=True, is_mobile=True, service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name": k, "value": v, "url": origin} for k, v in client.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(origin + "/live/battle_host")
            page.set_default_timeout(12000)
            # Keep both synthetic WebRTC peers on this machine.
            page.evaluate("window.orysaCallPeer = () => window.guestPeer = new RTCPeerConnection({iceServers: []})")
            return page

        h, g = enter(host), enter(guest)
        expect(h.locator(".guest-battle-label")).to_be_visible()
        expect(g.locator(".guest-battle-label")).to_be_hidden()
        h.locator(".guest-open").tap()
        guide = h.locator(".guest-battle")
        expect(guide).to_contain_text("Попроситися в ефір")
        expect(guide).to_contain_text("20 с")
        assert guide.evaluate("el => el.scrollWidth <= el.clientWidth")
        expect(h.locator(".live-video")).to_be_hidden()
        expect(h.locator(".duel-board")).to_be_hidden()
        g.locator(".guest-open").tap()
        g.locator(".guest-request").tap()
        h.locator(".guest-invite").tap()
        expect(guide).to_contain_text("Чекаємо")
        expect(g.locator(".guest-actions")).to_contain_text("батл")
        expect(g.locator(".guest-tile")).to_be_hidden()
        g.locator(".guest-video").tap()
        expect(guide).to_contain_text("Підключися")
        h.locator(".guest-watch").tap()
        expect(h.locator(".guest-screen")).to_be_visible()
        if os.getenv("ORYSA_TEST_FAKE_ICE") == "1":
            # Network-isolated Chromium can negotiate SDP but has no ICE candidates.
            for _ in range(80):
                if all(p.evaluate("!!window.guestPeer?.remoteDescription") for p in (h,g)):
                    break
                h.wait_for_timeout(150)
            else:
                raise AssertionError("Offer and answer were not exchanged")
            h.evaluate("""() => {
                Object.defineProperty(guestPeer, "connectionState", {value: "connected"});
                guestPeer.dispatchEvent(new Event("connectionstatechange"));
            }""")
        else:
            expect(h.locator(".guest-screen")).not_to_have_js_property("videoWidth", 0, timeout=18000)
        expect(h.locator(".guest-waiting")).to_be_hidden(timeout=18000)
        h.locator(".guest-open").tap()
        expect(guide).to_contain_text("увімкни свою камеру")
        h.locator(".guest-sheet .broadcast-icon").tap()
        h.locator(".live-camera").tap()
        h.locator("dialog[open] .btn-primary").tap()
        board = h.locator(".duel-board")
        expect(board).to_be_visible(timeout=12000)
        expect(board).to_be_enabled()
        assert board.evaluate("el => el.offsetWidth <= innerWidth / 2 && el.offsetHeight >= 44")
        assert guest.post_json(gifts, {"kind": "battle"})[0] == 409
        board.tap()
        expect(board.locator(".duel-bar")).to_be_visible(timeout=9000)
        expect(board).to_be_disabled()
        assert host.post_json(gifts, {"kind": "battle"})[0] == 409
        response = viewer.request("GET", gifts, headers={"Accept": "application/json"})
        duel = json.loads(response[2])["battle"]
        assert duel["spectator"] and 0 < duel["left"] <= 120000
        assert viewer.post_json(gifts, {"kind": "wave", "nonce": "guest_score_test",
                                        "side": 1, "round": duel["round"]})[0] == 201
        expect(board.locator(".duel-bar b")).to_have_text(["0", "1"], timeout=9000)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, tmp + "/battle.db")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            check(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
