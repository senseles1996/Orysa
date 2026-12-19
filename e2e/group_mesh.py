"""Three audio participants, a departure and a deliberately delayed signal."""
import json
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from relay_peer import wait_for_media, install_peer, assert_relay, block_remote_playback, check_playback


def check(port, *, relay=False):
    base = f"http://127.0.0.1:{port}"
    users = [register(port, "mesh_" + name) for name in ("one", "two", "three")]
    owner = users[0]
    owner.post_json("/groups", {"name": "Музика", "slug": "music"})
    for user in users[1:]:
        user.post_json("/groups/music/join", {})
    status, _, body = owner.post_json("/groups/music/channels", {"name": "Зустріч", "kind": "chat"})
    assert status == 201
    path = base + "/groups/music/channels/" + str(json.loads(body)["id"]) + "/call"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=which("google-chrome") if os.getenv("GITHUB_ACTIONS") else which("chromium"),
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                  "--autoplay-policy=no-user-gesture-required"])
        errors, pages = [], []
        for user in users:
            page = browser.new_page(locale="uk-UA", viewport={"width": 360, "height": 760},
                                    service_workers="block", reduced_motion="reduce")
            pages.append(page)
            page.context.add_cookies([{"name": k, "value": v, "url": base}
                                      for k, v in user.cookies.items()])
            page.on("pageerror", lambda e: errors.append(str(e)))
            install_peer(page, relay)
            if user is owner:
                block_remote_playback(page)
                # One pair fails before sending any SDP. The other pair
                # must negotiate normally, using the original microphone.
                page.add_init_script("""
                  const create = RTCPeerConnection.prototype.createOffer;
                  window.localOffers = new Map();
                  RTCPeerConnection.prototype.createOffer = function(options) {
                    if (!options?.iceRestart) {
                      const count = 1 + (localOffers.get(this) || 0);
                      localOffers.set(this, count);
                      if (localOffers.size === 1 && count === 1) {
                        window.firstMic = this.getSenders()[0].track;
                        return Promise.reject(new DOMException('Network changing', 'OperationError'));
                      }
                    }
                    return create.call(this, options);
                  };
                """)
            if user is users[2]:
                # Lose the first local answer on one link. Even a redelivered
                # offer must not cause the remote description to be reapplied.
                page.add_init_script("""
                  const proto = RTCPeerConnection.prototype;
                  const apply = proto.setRemoteDescription, answer = proto.createAnswer;
                  window.remoteOffers = 0;
                  window.answers = new Map();
                  proto.setRemoteDescription = function(desc) {
                    if (desc.type === 'offer') window.remoteOffers++;
                    return apply.call(this, desc);
                  };
                  proto.createAnswer = function(...args) {
                    const count = 1 + (answers.get(this) || 0);
                    answers.set(this, count);
                    if (answers.size === 1 && count === 1) {
                      window.answerMic = this.getSenders()[0].track;
                      return Promise.reject(new DOMException('Network changing', 'OperationError'));
                    }
                    return answer.apply(this, args);
                  };
                """)
            page.add_init_script("""
              window.current = () => allPeers.filter(pc => pc.signalingState !== 'closed');
              window.received = async pc => Array.from((await pc.getStats()).values())
                .filter(s => s.type === 'inbound-rtp' && s.kind === 'audio')
                .reduce((sum,s) => sum + s.bytesReceived, 0);
              window.attempts = new Map();
              window.negotiating = true;
              const realFetch = window.fetch;
              window.fetch = async (url, opts) => {
                if (window.negotiating && opts?.method === 'POST' && url.endsWith('/signal')) {
                  const {to_id, kind, payload} = JSON.parse(opts.body);
                  if (kind === 'offer' || kind === 'answer') {
                    const key = to_id + ':' + kind;
                    const sent = attempts.get(key) || [];
                    attempts.set(key, sent);
                    sent.push(payload.sdp);
                    // Each of the three links loses both directions independently.
                    if (sent.length === 1) {
                      if (kind === 'answer') throw new TypeError('offline');
                      return new Response('{}', {status:503});
                    }
                    // A repeated offer should not trigger another answer.
                    if (kind === 'offer' && sent.length === 2) await realFetch(url, opts);
                  }
                }
                const response = await realFetch(url, opts);
                if (typeof url !== 'string' || opts?.method === 'POST') return response;
                if (url.endsWith('/signal') && window.late) {
                  const data = await response.json();
                  data.signals.push(late);
                  window.late = null;
                  return new Response(JSON.stringify(data));
                }
                if (/^\\/group-calls\\/\\d+$/.test(url)) {
                  const room = await response.clone().json();
                  window.polls = (window.polls || 0) + 1;
                  const departing = room.participants?.find(p => p.username === 'mesh_three');
                  if (departing) window.stale = {group_call_id:room.id, from:departing.username,
                    from_id:departing.id, kind:'ice', payload:{candidate:''}};
                }
                return response;
              };
            """)
            page.goto(path)
            page.locator('[data-group-call-mode="audio"]').click()
            expect(page.locator("#group-call-leave")).to_be_visible(timeout=15000)

        strict = relay or os.getenv("ORYSA_REQUIRE_RTP") == "1"
        for page in pages:
            page.wait_for_function("""() => current().length === 2 && current().every(pc =>
                pc.currentRemoteDescription && pc.currentLocalDescription)""", timeout=25000)
            expect(page.locator(".group-call-tile")).to_have_count(3)
            if strict:
                wait_for_media(page, """async () => current().length === 2 && (await Promise.all(current().map(received)))
                    .every(n => n > 0)""", timeout=20000)
            if relay:
                assert_relay(page, 2, relay)
        for page in pages:
            assert page.evaluate("""() => {
              window.negotiating = false;
              return attempts.size === 2 && Array.from(attempts.values()).every(sent =>
                sent.length === 2 && sent[0] === sent[1]);
            }"""), "Expected one retry per peer and no duplicated answers"
        first, second, third = pages
        assert first.evaluate("""() => {
          const [failed, healthy] = localOffers.keys();
          return localOffers.size === 2 && localOffers.get(failed) === 2 &&
            localOffers.get(healthy) === 1 && firstMic.readyState === 'live' &&
            current().every(pc => pc.getSenders()[0].track === firstMic);
        }"""), "Retry only the failed pair, without reopening the microphone"
        assert third.evaluate("""() => {
          const [failed, healthy] = answers.keys();
          return remoteOffers === 2 && answers.size === 2 && answers.get(failed) === 2 &&
            answers.get(healthy) === 1 && answerMic.readyState === 'live' &&
            current().every(pc => pc.getSenders()[0].track === answerMic);
        }"""), "Retry only the failed answer without reapplying an offer or reopening the microphone"
        check_playback(first, 2, strict)
        # Only the last participant reports one failed link. Keep the other
        # link and both remote browsers' connection state untouched.
        for page in pages:
            page.evaluate("""() => {
              window.ufrag = pc => pc.currentLocalDescription.sdp.match(/a=ice-ufrag:([^\\r\\n]+)/)[1];
              window.initial = current().map(ufrag);
              window.microphones = current().map(pc => pc.getSenders()[0].track);
              window.simulate = (pc, state) => {
                Object.defineProperty(pc, 'connectionState', {configurable:true, value:state});
                pc.onconnectionstatechange();
              };
            }""")
        # A burst of reconnect notifications must wake both timers exactly
        # once. Hold the resulting reads so a duplicate cannot go unnoticed.
        third.evaluate(r"""() => {
          const fetch = window.fetch;
          let gate = new Promise(resolve => window.resumeReads = resolve);
          window.reads = {room:0, signals:0};
          window.pendingReads = 0;
          window.lastRead = performance.now();
          window.fetch = async (url, opts) => {
            if (opts?.method === 'POST' || !/^\/group-calls\/\d+(\/signal)?$/.test(url))
              return fetch(url, opts);
            pendingReads++;
            try {
              if (window.failRoster && !url.endsWith('/signal')) {
                window.failRoster = false;
                throw new TypeError('roster unavailable');
              }
              if (window.trackReads) {
                reads[url.endsWith('/signal') ? 'signals' : 'room']++;
                await gate;
              }
              return await fetch(url, opts);
            } finally { pendingReads--; window.lastRead = performance.now(); }
          };
          window.foregroundBurst = () => {
            gate = new Promise(resolve => window.resumeReads = resolve);
            window.trackReads = true;
            const wake = () => document.dispatchEvent(new Event("visibilitychange"));
            try {
              Object.defineProperty(document, "visibilityState", {value:"hidden", configurable:true});
              wake();
              const hidden = {...reads};
              Object.defineProperty(document, "visibilityState", {value:"visible", configurable:true});
              wake();
              const visible = {...reads};
              wake();
              window.dispatchEvent(new Event("online"));
              return [hidden, visible, {...reads}];
            } finally { delete document.visibilityState; }
          };
          window.resumeBurst = () => {
            window.trackReads = true;
            for (let i=0; i<3; i++) window.dispatchEvent(new Event('online'));
            return {...reads};
          };
        }""")
        third.context.set_offline(True)
        try:
            third.evaluate("simulate(current()[0], 'failed')")
            expect(third.locator(".group-call-recovery:visible")).to_have_count(1)
            third.wait_for_timeout(3400)
            assert third.evaluate("current().every((pc,i) => ufrag(pc) === initial[i])")
        finally:
            third.context.set_offline(False)
        third.wait_for_function("() => !pendingReads && navigator.onLine && performance.now() - lastRead > 150")
        counts = third.evaluate("resumeBurst()")
        third.evaluate("window.trackReads = false; resumeReads()")
        assert counts == {"room":1, "signals":1}, counts
        third.wait_for_function("""() => current()[0].signalingState === 'stable' &&
            ufrag(current()[0]) !== initial[0]""", timeout=22000)
        third.evaluate("simulate(current()[0], 'connected')")
        expect(third.locator(".group-call-recovery:visible")).to_have_count(0)
        # Returning to the foreground without an online event must refresh
        # both sleeping polls. Neither hiding nor another wake duplicates them.
        third.wait_for_function("() => !pendingReads && performance.now() - lastRead > 150")
        hidden, visible, repeated = third.evaluate("foregroundBurst()")
        third.evaluate("window.trackReads = false; resumeReads()")
        assert hidden == counts and visible == repeated == {"room":2, "signals":2}
        third.wait_for_function("() => !pendingReads && performance.now() - lastRead > 150")
        # A normal app poll must not wake healthy reads. Then fail the roster
        # alone and require exactly one roster retry without an online event.
        assert third.evaluate("""() => {
          window.trackReads = true;
          window.dispatchEvent(new Event('orysa:reachable'));
          const healthy = {...reads};
          window.failRoster = true;
          // The app may deliver its own reachability event before the test.
          // Count from the outage itself, including the normal signal read.
          window.dispatchEvent(new Event('online'));
          return healthy;
        }""") == repeated
        third.wait_for_function("() => !failRoster && !pendingReads && performance.now() - lastRead > 150")
        counts = third.evaluate("""() => {
          for (let i=0; i<3; i++) window.dispatchEvent(new Event('orysa:reachable'));
          window.trackReads = false;
          return {...reads};
        }""")
        # The failed roster read isn't counted. One successful retry plus
        # one signal read from "online", no extra signal read on reachability.
        assert counts == {"room":3, "signals":3}, counts
        changed = []
        for page in pages:
            assert page.evaluate("""allPeers.length === 2 && current().length === 2 &&
                current().every((pc,i) => pc.getSenders()[0].track === microphones[i] &&
                  microphones[i].readyState === 'live')""")
            changed.append(page.evaluate("current().filter((pc,i) => ufrag(pc) !== initial[i]).length"))
            expect(page.locator(".group-call-tile")).to_have_count(3)
            if strict:
                before = page.evaluate("Promise.all(current().map(received))")
                wait_for_media(page, """async old => current().length === 2 && (await Promise.all(current().map(received)))
                    .every((n,i) => n > old[i])""", arg=before, timeout=15000)
            if relay:
                assert_relay(page, 2, relay)
        assert changed[2] == 1 and sorted(changed[:2]) == [0, 1], changed
        first.wait_for_function("() => !!window.stale")
        leaves = []
        third.on("request", lambda req: leaves.append(req.url)
                 if req.method == "POST" and req.url.endswith("/leave") else None)
        retry = third.locator("#group-call-retry-leave")
        third.context.set_offline(True)
        try:
            third.wait_for_function("!navigator.onLine")
            third.locator("#group-call-leave").click()
            expect(retry).to_be_visible()
            expect(retry).to_be_disabled()
            assert third.evaluate("microphones.every(t => t.readyState === 'ended')")
        finally:
            third.context.set_offline(False)
        expect(retry).to_be_enabled()
        assert not leaves
        assert third.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with third.expect_response(lambda r: r.url.endswith("/leave") and r.ok):
            retry.evaluate("button => { button.click(); button.click(); }")
        expect(third.locator("#group-call-status")).to_contain_text("Ви вийшли")
        expect(retry).to_be_hidden()
        assert len(leaves) == 1
        third.wait_for_function("() => current().length === 0")
        assert third.evaluate("resumeBurst()") == counts
        assert third.evaluate("foregroundBurst()") == [counts] * 3
        for page in (first, second):
            expect(page.locator(".group-call-tile")).to_have_count(2, timeout=10000)
            assert page.evaluate("current().length === 1")
            page.evaluate("window.survivor = current()[0]")
        first.evaluate("window.late = stale")
        first.wait_for_function("() => late === null")
        first.wait_for_function("n => polls > n", arg=first.evaluate("polls"))
        for page in (first, second):
            assert page.evaluate("allPeers.length === 2 && current()[0] === survivor")
            if strict:
                before = page.evaluate("received(survivor)")
                page.wait_for_function("async n => await received(survivor) > n", arg=before)
            if relay:
                assert_relay(page, 1, relay)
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
