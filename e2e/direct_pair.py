"""Local WebRTC signalling and hangup. Set ORYSA_REQUIRE_RTP=1 to require audio and video."""
import json
from pathlib import Path
from shutil import which
import os
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from relay_peer import install_peer, assert_relay, block_remote_playback, check_playback


def check_video(base, caller, receiver, relay, mobile=None):
    """Use synthetic devices and real media. Only the handoff event is simulated."""
    receiver.goto(base + "/messages/alice_test")
    # Кнопка відео в чаті веде сюди з ?mode=video — дзвінок стартує
    # одразу при завантаженні, без проміжної сторінки.
    caller.goto(base + "/calls/bob_test?mode=video")
    receiver.locator(".incoming-call a").click(timeout=15000)
    receiver.get_by_role("button", name="Прийняти").click()

    def check_media(page):
        expect(page.locator("#call-remote")).to_be_visible(timeout=15000)
        assert page.evaluate("""async () => {
          const pc = peerUnderTest, video = document.querySelector('#call-remote');
          const sample = async () => {
            const inbound = [...(await pc.getStats()).values()].filter(s => s.type === 'inbound-rtp');
            return ['bytesReceived', 'framesDecoded'].map((key, i) => inbound
              .filter(s => s.kind === (i ? 'video' : 'audio'))
              .reduce((sum, s) => sum + (s[key] || 0), 0));
          };
          const before = await sample();
          for (let i = 0; i < 80; i++) {
            await new Promise(resolve => setTimeout(resolve, 150));
            if (video.videoWidth && !video.paused && ['connected','completed'].includes(pc.iceConnectionState)
                && (await sample()).every((n, index) => n > before[index])) return true;
          }
          return false;
        }"""), "Expected both audio and decoded video on " + page.url
        if relay:
            assert_relay(page, 1, relay)

    for page in (caller, receiver):
        expect(page.locator("#call-status")).to_contain_text("На зв'язку", timeout=20000)
        check_media(page)
        page.evaluate("""() => {
          window.originalStream = localMedia;
          window.iceId = () => peerUnderTest.localDescription.sdp.match(/^a=ice-ufrag:(.+)$/m)[1];
          window.beforeRestart = iceId();
        }""")
    if mobile is not None:
        capped = """() => peerUnderTest.getSenders().find(s => s.track?.kind === 'video')
                     .getParameters().encodings[0].maxBitrate === 300000"""
        mobile.set()
        try:
            for page in (caller, receiver):
                page.wait_for_function(capped, timeout=30000)
                expect(page.locator(".call-quality")).to_contain_text("Пріоритет голосу")
                check_media(page)
                print("Impaired", page.locator(".call-quality summary").inner_text(), flush=True)
        finally:
            mobile.clear()
        for page in (caller, receiver):
            page.wait_for_function("() => !(" + capped + ")()", timeout=40000)
            check_media(page)
            print("Recovered", page.locator(".call-quality summary").inner_text(), flush=True)
    caller.evaluate("""() => {
      const pc = peerUnderTest;
      Object.defineProperty(pc, 'connectionState', {configurable:true, value:'disconnected'});
      pc.onconnectionstatechange();
    }""")
    for page in (caller, receiver):
        page.wait_for_function("""() => peerUnderTest.signalingState === 'stable' &&
            iceId() !== beforeRestart""", timeout=15000)
    caller.evaluate("""() => {
      delete peerUnderTest.connectionState;
      peerUnderTest.onconnectionstatechange();
    }""")
    for page in (caller, receiver):
        assert page.evaluate("localMedia === originalStream && allPeers.length === 1")
        check_media(page)
    caller.locator("#call-hangup").click()
    for page in (caller, receiver):
        expect(page.locator("#call-hangup")).to_be_hidden(timeout=10000)
        assert page.evaluate("originalStream.getTracks().every(t => t.readyState === 'ended')")


def check(port, expect_turn=False, *, relay=False, mobile=None):
    base = f"http://127.0.0.1:{port}"
    alice, bob = register(port, "alice_test"), register(port, "bob_test")
    for user, name in [(alice, "bob_test"), (bob, "alice_test")]:
        assert user.post_json(f"/users/{name}/follow", {})[0] == 200

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") if os.getenv("GITHUB_ACTIONS") else which("chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            "--autoplay-policy=no-user-gesture-required"])
        errors = []

        def session(user):
            page = browser.new_page(viewport={"width": 390, "height": 844}, locale="uk-UA",
                                    service_workers="block", reduced_motion="reduce")
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in user.cookies.items()])
            page.on("pageerror", lambda err: errors.append(str(err)))
            install_peer(page, relay)
            page.add_init_script("""
              Object.defineProperty(navigator, "connection", {value:{saveData:true}});
              const devices = navigator.mediaDevices;
              const get = devices.getUserMedia.bind(devices);
              devices.getUserMedia = async opts => window.localMedia = await get(opts);
            """)
            return page

        caller, receiver = session(alice), session(bob)
        if mobile is not None:
            check_video(base, caller, receiver, relay, mobile)
            assert not errors, errors
            browser.close()
            return
        block_remote_playback(receiver)
        # Lose an offer before delivery and an answer before the POST reaches
        # the server. Simulate an ambiguous acknowledgement by delivering the
        # second offer twice. Only a single answer should be negotiated.
        attempts = {"offer": [], "answer": []}
        def interrupt_signalling(route):
            data = route.request.post_data_json
            kind = data["kind"]
            if kind not in attempts:
                return route.continue_()
            attempts[kind].append(data["payload"]["sdp"])
            if len(attempts[kind]) == 1:
                if kind == "offer":
                    return route.fulfill(status=503, json={})
                return route.abort()
            if kind == "offer" and len(attempts[kind]) == 2:
                assert route.fetch().ok
            route.continue_()
        pattern = base + "/calls/*/signal"
        for page in (caller, receiver):
            page.route(pattern, interrupt_signalling)
        # Two phone-sized sessions using the real inbox and chat routes.
        caller.goto(base + "/messages/bob_test")
        receiver.goto(base + "/messages/alice_test")
        drafts = receiver.locator("#reply-box")
        drafts.fill("Після відновлення")
        receiver.context.set_offline(True)
        expect(receiver.locator(".chat-status")).to_contain_text("Немає мережі")
        drafts.press("Enter")
        expect(drafts).to_have_value("Після відновлення")
        outgoing = caller.locator("#reply-box")
        outgoing.fill("Поки ти офлайн")
        outgoing.press("Enter")
        expect(caller.locator(".bubble-row.mine")).to_have_count(1)
        receiver.context.set_offline(False)
        expect(receiver.locator(".bubble-row")).to_have_count(1, timeout=3500)
        expect(receiver.locator(".bubble-row")).to_contain_text("Поки ти офлайн")
        expect(drafts).to_have_value("Після відновлення")
        drafts.press("Enter")
        expect(caller.locator(".bubble-row")).to_have_count(2, timeout=9000)
        expect(caller.locator(".bubble-row").last).to_contain_text("Після відновлення")
        # A response can disappear after commit. Never silently replay a send.
        writes = []
        def drop_confirmation(route):
            writes.append(route.request.url)
            assert route.fetch().ok
            route.abort()
        # Simulate loss of both the original response and the follow-up
        # receipt. With a working receipt, the draft clears automatically.
        receipt_path = base + "/messages/alice_test/receipt"
        receiver.route(receipt_path, lambda route: route.abort("failed"))
        receiver.route(base + "/messages/alice_test", drop_confirmation)
        drafts.fill("Загублене підтвердження")
        drafts.press("Enter")
        expect(receiver.locator(".chat-status")).to_contain_text("не підтверджено")
        # Refresh after the dropped response, without an online event.
        expect(receiver.locator(".bubble-row")).to_have_count(3)
        drafts.press("Enter")
        modal = receiver.locator(".confirm-sheet[open]")
        expect(modal).to_be_visible()
        expect(modal.locator(".btn-secondary")).to_be_focused()
        receiver.keyboard.press("Escape")
        expect(modal).to_have_count(0)
        receiver.evaluate("window.dispatchEvent(new Event('online'))")
        expect(drafts).to_have_value("Загублене підтвердження")
        assert len(writes) == 1
        receiver.unroute(base + "/messages/alice_test")
        receiver.unroute(receipt_path)
        # Simulate a network switch while both background requests are stuck.
        receiver.evaluate("""() => {
          const real = window.fetch;
          window.stalled = [];
          window.fetch = (url, options) => {
            if (typeof url === "string" && (url === "/api/poll" || url.includes("/poll?after="))
                && !stalled.includes(url) && stalled.length < 2) {
              stalled.push(url);
              return new Promise((_, reject) => options.signal.addEventListener("abort",
                () => reject(new DOMException("network", "AbortError"))));
            }
            return real(url, options);
          };
          window.dispatchEvent(new Event("online"));
        }""")
        for _ in range(50):
            if receiver.evaluate("stalled.length === 2"):
                break
            receiver.wait_for_timeout(100)
        assert receiver.evaluate("stalled.length === 2")
        # Кнопка дзвінка в чаті веде на сторінку дзвінка; перехід робимо
        # goto, щоб не плодити зайвий автостарт голосового по дорозі.
        expect(caller.locator(".chat-call")).to_have_attribute(
            "href", "/calls/bob_test")
        # The browser can briefly fail before there is any SDP to resend.
        # Автостарт не лишає часу на evaluate після goto, тому патч
        # першої спроби createOffer ставимо init-скриптом до переходу
        # на сторінку аватар-дзвінка.
        caller.add_init_script("""
          const prototype = RTCPeerConnection.prototype;
          const create = prototype.createOffer;
          window.startAttempts = 0;
          prototype.createOffer = function (options) {
            if (++window.startAttempts === 1) {
              window.startMedia = localMedia;
              return Promise.reject(new DOMException('Network changing', 'OperationError'));
            }
            prototype.createOffer = create;
            return create.call(this, options);
          };
        """)
        caller.goto(base + "/calls/bob_test?mode=avatar")
        expect(caller.locator("#call-status")).to_contain_text("Дзвонимо")
        receiver.evaluate("window.dispatchEvent(new Event('online'))")
        expect(receiver.locator(".incoming-call a")).to_be_visible(timeout=3500)
        expect(receiver.locator(".bubble-row")).to_have_count(3)
        receiver.locator(".incoming-call a").click()
        # Fail locally after accepting the remote SDP. A duplicate offer
        # must not reapply the description or create another connection.
        receiver.evaluate("""() => {
          const proto = RTCPeerConnection.prototype;
          const apply = proto.setRemoteDescription, answer = proto.createAnswer;
          window.remoteOffers = window.answerAttempts = 0;
          proto.setRemoteDescription = function (desc) {
            if (desc.type === 'offer') window.remoteOffers++;
            return apply.call(this, desc);
          };
          proto.createAnswer = function (...args) {
            if (++window.answerAttempts === 1) {
              window.answerMedia = localMedia;
              return Promise.reject(new DOMException('Network changing', 'OperationError'));
            }
            return answer.apply(this, args);
          };
        }""")
        receiver.get_by_role("button", name="Прийняти").click()
        expect(receiver.locator(".incoming-call")).to_have_count(0)
        for page in (caller, receiver):
            # The remote track can exist before ICE succeeds. Never claim
            # connectivity based on the track event alone.
            for _ in range(100):
                if page.evaluate("window.peerUnderTest?.remoteDescription != null"):
                    break
                page.wait_for_timeout(150)
            assert page.evaluate("peerUnderTest.remoteDescription !== null")
            assert page.evaluate("suppliedIce.length") == (2 if expect_turn or relay else 1)
            if expect_turn:
                assert page.evaluate("""suppliedIce[1].urls[0] === 'turn:relay.invalid:3478' &&
                    !!suppliedIce[1].credential && !!suppliedIce[1].username""")
            assert page.evaluate("localMedia.getVideoTracks().length === 0")
            assert page.evaluate("""() => peerUnderTest.connectionState === 'connected' ||
                !document.querySelector('#call-status').textContent.includes("На зв'язку")""")
            # Managed Chromium may disable direct UDP. Require packet delivery
            # explicitly on a media-capable runner, without changing policy.
            if not relay and os.getenv("ORYSA_REQUIRE_RTP") != "1":
                continue
            expect(page.locator("#call-status")).to_contain_text("На зв'язку", timeout=20000)
            assert page.evaluate("""async () => {
              for (let i = 0; i < 50; i++) {
                const stats = await peerUnderTest.getStats();
                for (const s of stats.values()) {
                  if (s.type === 'inbound-rtp' && s.kind === 'audio' && s.bytesReceived > 0) return true;
                }
                await new Promise(done => setTimeout(done, 100));
              }
              return false;
            }"""), "No inbound audio"
            if relay:
                assert_relay(page, 1, relay)
        assert caller.evaluate("""startAttempts === 2 && allPeers.length === 1 &&
            localMedia === startMedia && localMedia.active"""), "Expected retry on the same call"
        assert receiver.evaluate("""remoteOffers === 1 && answerAttempts === 2 &&
            allPeers.length === 1 && localMedia === answerMedia && localMedia.active"""), (
            "Retry the answer once without applying duplicate offers or reopening the microphone")
        check_playback(receiver, 1, relay or os.getenv("ORYSA_REQUIRE_RTP") == "1")
        expect(caller.locator(".call-playback")).to_be_hidden()
        for sent in attempts.values():
            assert len(sent) == 2 and sent[0] == sent[1], "Unexpected negotiation retries"
        for page in (caller, receiver):
            page.unroute(pattern, interrupt_signalling)
        if not expect_turn:
            # Keep the actual peer connections, descriptions and signalling server.
            # Simulate only the browser's connection-state events (no physical handoff).
            for page in (caller, receiver):
                page.evaluate("""() => {
                  const pc = peerUnderTest;
                  window.firstMedia = localMedia;
                  window.oldSDP = pc.localDescription.sdp;
                  window.testState = value => {
                    Object.defineProperty(pc, "connectionState", {configurable:true,
                      get: () => pc.signalingState === "closed" ? "closed" : value});
                    pc.onconnectionstatechange();
                  };
                  testState("connected");
                }""")
            caller.evaluate('testState("disconnected"); testState("connected")')
            caller.wait_for_timeout(3200)
            assert caller.evaluate("peerUnderTest.localDescription.sdp === oldSDP")
            # After a handoff the browser can reject the first local ICE
            # restart even though the signalling server is reachable again.
            caller.evaluate("""() => {
              const pc = peerUnderTest, create = pc.createOffer.bind(pc);
              window.restartAttempts = 0;
              pc.createOffer = options => {
                if (options?.iceRestart && ++window.restartAttempts === 1)
                  return Promise.reject(new DOMException('Network changing', 'OperationError'));
                return create(options);
              };
            }""")
            caller.context.set_offline(True)
            caller.evaluate('testState("disconnected")')
            caller.wait_for_timeout(3200)
            assert caller.evaluate("restartAttempts === 0 && peerUnderTest.localDescription.sdp === oldSDP")
            caller.context.set_offline(False)
            def check_restart():
                for page in (caller, receiver):
                    page.wait_for_function("""() => {
                      const ice = sdp => sdp.match(/a=ice-ufrag:([^\\r\\n]+)/)?.[1];
                      return peerUnderTest.signalingState === 'stable' &&
                        ice(peerUnderTest.localDescription.sdp) !== ice(oldSDP);
                    }""", timeout=13000)
                    assert page.evaluate("firstMedia === localMedia && localMedia.active")
                    page.evaluate('testState("connected")')
                    expect(page.locator("#call-status")).to_contain_text("На зв'язку")
                if relay or os.getenv("ORYSA_REQUIRE_RTP") == "1":
                    for page in (caller, receiver):
                        assert page.evaluate("""async () => {
                          const pc = peerUnderTest;
                          const inbound = async () => Array.from((await pc.getStats()).values())
                            .filter(s => s.type === 'inbound-rtp' && s.kind === 'audio')
                            .reduce((sum, s) => sum + s.bytesReceived, 0);
                          const before = await inbound();
                          for (let i = 0; i < 60; i++) {
                            await new Promise(done => setTimeout(done, 150));
                            if (['connected', 'completed'].includes(pc.iceConnectionState) &&
                                await inbound() > before) return true;
                          }
                          return false;
                        }"""), "No inbound audio after ICE restart"
                        if relay:
                            assert_relay(page, 1, relay)
            check_restart()
            assert caller.evaluate("restartAttempts === 2")
            # Only the recipient switches networks. The caller still reports connected.
            for page in (caller, receiver):
                page.evaluate("window.oldSDP = peerUnderTest.localDescription.sdp")
            receiver.evaluate('testState("failed")')
            check_restart()
            # A separate outage gets its own retry, but persistent failure
            # must not keep creating offers on every healthy status poll.
            caller.evaluate("""() => {
              window.restartAttempts = 0;
              peerUnderTest.createOffer = async () => {
                window.restartAttempts++;
                throw new DOMException('Network still changing', 'OperationError');
              };
              testState('disconnected');
            }""")
            caller.wait_for_function("() => restartAttempts >= 2", timeout=9000)
            caller.wait_for_timeout(3200)
            assert caller.evaluate("restartAttempts === 2 && firstMedia === localMedia && firstMedia.active")
            caller.evaluate("testState('connected')")
        # A stale status read on the old network must not hold the microphone
        # open for the full read timeout after returning to the foreground.
        caller.evaluate("""() => {
          const original = window.fetch;
          window.fetch = (url, options) => {
            if (/^[/]calls[/][0-9]+$/.test(url) && !window.stalledStatus) {
              window.stalledStatus = options.signal;
              return new Promise((_, reject) => options.signal.addEventListener("abort",
                () => reject(new DOMException("handoff", "AbortError"))));
            }
            return original(url, options);
          };
        }""")
        for _ in range(60):
            if caller.evaluate("!!window.stalledStatus"):
                break
            caller.wait_for_timeout(100)
        assert caller.evaluate("!!window.stalledStatus"), "No active call status read"
        with receiver.expect_response(lambda r: r.url.endswith("/end") and r.ok):
            receiver.locator("#call-hangup").click()
        caller.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert caller.evaluate("stalledStatus.aborted")
        expect(caller.locator("#call-hangup")).to_be_hidden(timeout=4000)
        for page in (receiver, caller):
            expect(page.locator("#call-hangup")).to_be_hidden(timeout=6000)
            assert page.evaluate("localMedia.getTracks().every(t => t.readyState === 'ended')")
            assert page.evaluate("peerUnderTest.connectionState === 'closed'")
            expect(page.locator(".call-playback")).to_be_hidden()
        # The other participant can also hang up before permission is granted.
        caller.evaluate("""() => {
          const devices = navigator.mediaDevices;
          const get = devices.getUserMedia;
          devices.getUserMedia = opts => new Promise(resolve => {
            window.grantLater = async () => resolve(await get(opts));
          });
        }""")
        with caller.expect_response(lambda r: r.url == base + "/calls" and r.ok):
            caller.locator("#call-start").click()
        receiver.goto(base + "/messages")
        receiver.locator(".incoming-call a").click(timeout=12000)
        with receiver.expect_response(lambda r: r.url.endswith("/decline") and r.ok):
            receiver.get_by_role("button", name="Відхилити").click()
        expect(caller.locator("#call-status")).to_contain_text("відхилив", timeout=6000)
        caller.evaluate("window.grantLater()")
        assert caller.evaluate("localMedia.getTracks().every(t => t.readyState === 'ended')")
        expect(caller.locator("#call-hangup")).to_be_hidden()
        # A network handoff while the permission dialog is still open must
        # close only this call, even if the microphone is granted after resume.
        caller.evaluate("() => { window.grantLater = null; window.localMedia = null; }")
        with caller.expect_response(lambda r: r.url == base + "/calls" and r.ok) as created:
            caller.locator("#call-start").click()
        pending_url = base + "/calls/" + str(created.value.json()["id"])
        caller.wait_for_function("!!window.grantLater")
        ends = []
        caller.on("request", lambda r: ends.append(r.url)
                  if r.url == pending_url + "/end" else None)
        caller.context.set_offline(True)
        expect(caller.locator("#call-hangup")).to_be_hidden()
        expect(caller.locator("#call-status")).to_contain_text("скасовано")
        assert not ends
        # A phone can report online before the first POST can reach the server.
        caller.route(pending_url + "/end", lambda route: route.abort(), times=1)
        with caller.expect_response(lambda r: r.url == pending_url + "/end" and r.ok, timeout=6500):
            caller.context.set_offline(False)
        caller.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        caller.evaluate("window.grantLater()")
        caller.wait_for_function("localMedia && localMedia.getTracks().every(t => t.readyState === 'ended')")
        expect(caller.locator("#call-start")).to_be_visible()
        assert ends == [pending_url + "/end"] * 2
        assert json.loads(bob.request("GET", pending_url[len(base):])[2])["status"] == "ended"

        # A second tab must not end a call accepted on another device.
        def ring():
            status, _, body = bob.post_json("/calls", {"to":"alice_test", "mode":"audio"})
            assert status == 201
            number = json.loads(body)["id"]
            caller.goto(base + f"/calls/bob_test?incoming={number}&mode=video")
            expect(caller.locator("#call-status")).to_contain_text("Голос")
            expect(caller.get_by_role("button", name="Прийняти")).to_be_enabled()
            assert caller.evaluate("!window.localMedia")
            return f"/calls/{number}"

        # Chromium can discard the body of a superseded poll on resume.
        # Verify the browser got a GET, the UI responded and the server agrees.
        def current_status(path):
            code, _, body = alice.request("GET", path)
            assert code == 200
            return json.loads(body)["status"]

        pending = ring()
        caller.context.set_offline(True)
        expect(caller.get_by_role("button", name="Прийняти")).to_be_disabled()
        assert bob.post_json(pending + "/end", {})[0] == 200
        with caller.expect_response(lambda r: r.url == base + pending and r.ok
                                    and r.request.method == "GET", timeout=15000):
            caller.context.set_offline(False)
        assert current_status(pending) == "ended"
        expect(caller.locator("#call-status")).to_contain_text("завершено", timeout=6500)
        expect(caller.get_by_role("button", name="Прийняти")).to_have_count(0)

        # The network can recover even if the browser never signals online.
        pending = ring()
        caller.evaluate("""() => {
            Object.defineProperty(navigator, "onLine", {value:false, configurable:true});
            window.addEventListener("online", e => e.stopImmediatePropagation(), true);
        }""")
        caller.context.set_offline(True)
        expect(caller.get_by_role("button", name="Прийняти")).to_be_disabled()
        assert bob.post_json(pending + "/end", {})[0] == 200
        with caller.expect_response(lambda r: r.url == base + pending and r.ok
                                    and r.request.method == "GET", timeout=15000):
            caller.context.set_offline(False)
        assert current_status(pending) == "ended"
        assert not caller.evaluate("navigator.onLine")
        expect(caller.locator("#call-status")).to_contain_text("завершено", timeout=6500)
        expect(caller.get_by_role("button", name="Прийняти")).to_have_count(0)
        expect(caller.locator("#call-start")).to_be_visible()
        assert caller.evaluate("!window.localMedia")

        pending = ring()
        assert alice.post_json(pending + "/accept", {})[0] == 200
        caller.evaluate("window.dispatchEvent(new Event('pagehide'))")
        # Check the resume read separately from the UI. A loaded runner can
        # take longer than the UI assertion to deliver the first response.
        with caller.expect_response(lambda r: r.url == base + pending and r.ok
                                    and r.request.method == "GET", timeout=15000):
            caller.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted:true}))")
        assert current_status(pending) == "accepted"
        expect(caller.locator("#call-status")).to_contain_text("уже відповіли", timeout=6500)
        expect(caller.get_by_role("button", name="Відхилити")).to_have_count(0)
        caller.goto(base + "/messages")
        assert json.loads(bob.request("GET", pending)[2])["status"] == "accepted"
        assert bob.post_json(pending + "/end", {})[0] == 200
        # Decline from a small chat without navigation, media or draft loss.
        chat = base + "/messages/bob_test"
        caller.set_viewport_size({"width":320, "height":568})
        caller.goto(chat)
        draft = caller.locator("#reply-box")
        draft.fill("Залишити в чаті")
        # Simulate a phone that regains connectivity without an online event.
        submitted = []
        caller.on("request", lambda r: submitted.append(r.url)
                  if r.url == chat and r.method == "POST" else None)
        caller.evaluate("""() => {
            Object.defineProperty(navigator, "onLine", {value:false, configurable:true});
            window.addEventListener("online", e => e.stopImmediatePropagation(), true);
        }""")
        caller.context.set_offline(True)
        expect(caller.locator(".chat-status")).to_contain_text("Немає мережі")
        draft.press("Enter")
        assert bob.post_json("/messages/alice_test", {"body":"Знову тут"})[0] == 201
        status, _, body = bob.post_json("/calls", {"to":"alice_test", "mode":"video"})
        assert status == 201
        pending = "/calls/" + str(json.loads(body)["id"])
        caller.context.set_offline(False)
        expect(caller.locator(".bubble-row").last).to_contain_text("Знову тут", timeout=15000)
        expect(caller.locator(".chat-status")).to_be_empty()
        assert not caller.evaluate("navigator.onLine")
        banner = caller.locator(".incoming-call")
        decline = banner.get_by_role("button", name="Відхилити")
        expect(banner).to_contain_text("Відеодзвінок", timeout=15000)
        expect(draft).to_be_focused()
        expect(decline).to_be_in_viewport(ratio=.99)
        assert banner.bounding_box()["y"] + banner.bounding_box()["height"] < draft.bounding_box()["y"]
        caller.route(base + pending + "/decline", lambda r: r.fulfill(status=503, json={}), times=1)
        decline.click()
        expect(banner.locator("[role=status]")).to_contain_text("Спробуйте ще раз")
        expect(decline).to_be_enabled()
        caller.evaluate("""() => {
            document.documentElement.dataset.theme = "light";
            document.querySelector(".incoming-call strong").textContent = "А".repeat(100);
        }""")
        assert banner.evaluate("""el => el.scrollWidth <= el.clientWidth &&
            getComputedStyle(el.querySelector('strong')).color === getComputedStyle(el).color""")
        expect(decline).to_be_in_viewport(ratio=.99)
        with caller.expect_response(lambda r: r.url == base + pending + "/decline" and r.ok):
            decline.click()
        expect(banner).to_have_count(0)
        expect(draft).to_have_value("Залишити в чаті")
        assert caller.url == chat and caller.evaluate("!window.localMedia")
        assert json.loads(bob.request("GET", pending)[2])["status"] == "declined"
        assert not submitted
        draft.press("Enter")
        expect(caller.locator(".bubble-row.mine").last).to_contain_text("Залишити в чаті", timeout=9000)
        assert submitted == [chat]
        if relay or os.getenv("ORYSA_REQUIRE_RTP") == "1":
            caller.context.close()
            receiver.context.close()
            check_video(base, session(alice), session(bob), relay)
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
