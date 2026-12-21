"""Answer a video invitation without capturing video. Use fake camera/mic only.

Local SDP is real. In a loopback-only sandbox simulate the connection-state
and device channel events, not RTP. call_flow_local covers actual media in CI.
"""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from call_flow_local import CAPTURE, connect_ui_only, register, social_app


def run(port):
    base = f"http://127.0.0.1:{port}"
    a, b = register(port, "call_vera"), register(port, "call_oleg")
    for client, partner in [(a, "call_oleg"), (b, "call_vera")]:
        assert client.post_json(f"/users/{partner}/follow", {})[0] == 200
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])

        def participant(client, partner, width):
            page = browser.new_page(viewport={"width": width, "height": 690}, locale="uk-UA",
                                    has_touch=True, is_mobile=True, service_workers="block")
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/")
                       else route.abort())
            page.add_init_script(CAPTURE)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(14000)
            page.goto(base + "/messages/" + partner)
            return page

        assert a.post_json("/messages/call_oleg", {"body":"Лише для розмови"})[0] == 201
        caller = participant(a, "call_oleg", 390)
        peer = participant(b, "call_vera", 320)
        sender_id = int(peer.locator(".conversation").get_attribute("data-inbox-id"))
        caller.locator(".chat-video").tap()
        peer.locator(".incoming-call a").tap()
        answer = peer.locator(".call-voice-answer")
        expect(answer).to_be_visible()
        assert not peer.evaluate("captures.length")
        answer.tap()
        connect_ui_only(peer)
        assert peer.evaluate("captures.length === 1 && captures[0].kind === 'audio'")
        expect(peer.locator("#call-video")).to_be_hidden()
        expect(peer.locator(".call-upgrade")).to_be_visible()
        expect(peer.locator("#call-remote")).to_be_visible()
        peer.evaluate("""() => {
          window.sent = [];
          window.channel = {label:"orysa-devices-v1",readyState:"open",
            send:data=>sent.push(data),close:()=>channel.readyState="closed"};
          peers[0].dispatchEvent(Object.assign(new Event("datachannel"),{channel}));
          window.receive = data => channel.onmessage({data});
          receive("paused/paused");
        }""")
        expect(peer.locator(".call-peer-states")).to_contain_text("Мікрофон вимкнено")
        expect(peer.locator(".call-portrait")).to_be_visible()
        expect(peer.locator("#call-remote")).to_be_visible()
        assert peer.evaluate("!!document.getElementById('call-remote').srcObject")
        expect(peer.locator(".call-minimize")).to_be_hidden()
        peer.evaluate('receive("untrusted text")')
        expect(peer.locator(".call-peer-states")).not_to_contain_text("untrusted text")
        peer.locator("#call-audio").tap()
        assert peer.evaluate('sent.join(",") === "on/off,paused/off"')
        peer.evaluate('receive("on/on")')
        expect(peer.locator(".call-peer-states")).to_be_empty()
        expect(peer.locator(".call-portrait")).to_be_hidden()
        expect(peer.locator("#call-remote")).to_be_visible()
        assert peer.evaluate("document.documentElement.scrollWidth <= innerWidth")

        # Failed negotiation must release the fresh camera, without unmuting.
        peer.evaluate("""() => {
            const pc = peers[0], create = pc.createOffer;
            pc.createOffer = async () => {pc.createOffer=create; throw new Error("Interrupted");};
        }""")
        peer.locator(".call-upgrade").tap()
        expect(peer.locator(".call-notice")).to_contain_text("Камеру не ввімкнено")
        assert peer.evaluate("""!tx('audio').enabled && captures.filter(t => t.kind === 'video')
            .every(t => t.readyState === 'ended')""")
        expect(peer.locator(".call-upgrade")).to_be_enabled()
        peer.locator(".call-upgrade").tap()
        expect(peer.locator("#call-video")).to_be_visible()
        assert peer.evaluate('tx("video").enabled && !tx("audio").enabled && sent.at(-1)==="paused/on"')
        peer.evaluate('reportState("disconnected")')
        expect(peer.locator(".call-card")).to_have_attribute("data-connection", "reconnecting")
        expect(peer.locator("#call-status")).to_be_visible()
        peer.evaluate('reportState("connected")')
        # Locking a conversation removes the in-call copy and preserves the media session.
        peer.locator(".call-chat-open").tap()
        expect(peer.locator(".call-lines")).to_contain_text("Лише для розмови")
        assert b.post_json("/messages/inbox/organize", {"target": sender_id,
                           "kind":"direct", "action":"hide"})[0] == 200
        expect(peer.locator(".call-thread [role=status]")).to_contain_text("Чат замкнено",timeout=8500)
        expect(peer.locator(".call-lines")).to_be_empty()
        expect(peer.locator(".call-thread input")).to_be_disabled()
        assert peer.evaluate("tx('audio').readyState==='live'")
        peer.locator(".mini-expand").tap()
        peer.locator("#call-hangup").tap()
        expect(peer.locator(".call-peer-states")).to_have_count(0)
        assert peer.evaluate('channel.readyState==="closed" && captures.every(t => t.readyState==="ended")')
        expect(caller.locator("#call-hangup")).to_be_hidden(timeout=11000)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "call.db"), str(Path(tmp) / "uploads"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
