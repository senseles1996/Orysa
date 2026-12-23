"""Direct call lifecycle in a disposable app with simulated signalling and devices."""
import os
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app

# Автостарт дзвінка при завантаженні сторінки не лишає часу встановити
# патчі після goto, тому створення дзвінка притримуємо гейтом: init-скрипт
# зависає на POST /calls, тест ставить патч і відпускає відповідь {id: 12}.
CREATE_GATE = """
  window.__holdCreate = true;
  const realFetch = window.fetch.bind(window);
  window.fetch = (url, opts) => {
    if (window.__holdCreate && url === '/calls' && opts?.method === 'POST')
      return new Promise(resolve => {
        window.__releaseCreate = () => resolve(Response.json({id: 12}));
      });
    return realFetch(url, opts);
  };
"""
RELEASE_CREATE = "() => { window.__holdCreate = false; window.__releaseCreate(); }"



def check_idle_video_controls(browser):
    """Real fullscreen styles: idle must not strand the hangup or sound retry."""
    root = Path(__file__).resolve().parents[1]
    for width, height in ((320, 568), (390, 844)):
        page = browser.new_page(viewport={"width": width, "height": height},
                                reduced_motion="reduce", locale="uk-UA")
        try:
            page.set_content("""<!doctype html>
            <html lang="uk"><body class="call-page"><main class="container">
            <section class="card call-card" data-call-target="peer"
                     data-mode="video" data-remote-video data-busy data-connection="connected">
              <h1 class="call-name">Абонент</h1>
              <div class="call-stage"><video id="call-remote"></video></div>
              <p id="call-status">На зв'язку</p>
              <div class="call-actions">
                <button class="btn btn-secondary call-device" id="call-audio">Мікрофон</button>
                <button class="btn btn-secondary call-playback" hidden>Увімкнути звук</button>
                <button class="btn btn-secondary" id="call-hangup">Завершити</button>
              </div>
            </section></main><nav class="bottom-nav"></nav></body></html>""")
            for name in ("styles.css", "clear-nav.css", "clear-chat.css",
                         "call-fullscreen.css"):
                page.add_style_tag(path=root / "static" / name)
            page.add_script_tag(path=root / "static" / "call-fullscreen.js")
            page.wait_for_function("""() => document.querySelector('.call-card')
                .classList.contains('controls-idle')""", timeout=6000)
            mic = page.locator("#call-audio")
            hangup = page.locator("#call-hangup")
            playback = page.locator(".call-playback")
            def assert_reachable(control):
                expect(control).to_be_in_viewport(ratio=.99)
                # Sample before mouse movement: merely clicking could wake
                # the layer and mask the regression.
                assert control.evaluate("""b => {
                    const r = b.getBoundingClientRect();
                    return getComputedStyle(b).opacity === '1'
                      && b.contains(document.elementFromPoint(
                        r.left + r.width / 2, r.top + r.height / 2));
                }"""), "Critical action is obscured"
            assert_reachable(hangup)
            assert mic.evaluate("""b => getComputedStyle(b).opacity === '0'
                && getComputedStyle(b).pointerEvents === 'none'""")
            # A sound retry is an interruption that must wake the entire UI.
            playback.evaluate("b => b.hidden = false")
            expect(mic).to_have_css("opacity", "1")
            assert_reachable(playback)
            assert_reachable(hangup)
            playback.evaluate("b => b.hidden = true")
            page.wait_for_function("""() => document.querySelector('.call-card')
                .classList.contains('controls-idle')""", timeout=6000)
            # Keyboard users can reveal and operate the secondary controls.
            page.keyboard.press("Tab")
            expect(mic).to_be_focused()
            assert mic.evaluate("""b => getComputedStyle(b).opacity === '1'
                && getComputedStyle(b).pointerEvents !== 'none'""")
            mic.evaluate("b => b.blur()")
            page.evaluate("""() => {
                window.hangupClicks = 0;
                document.querySelector('#call-hangup').addEventListener(
                    'click', () => window.hangupClicks++);
            }""")
            hangup.click(timeout=2000)
            assert page.evaluate("window.hangupClicks === 1")
            expect(mic).to_have_css("opacity", "1")
        finally:
            page.close()


def check_android_service(browser, base, client):
    """Simulate the native message port while ICE has no remote answer."""
    page = browser.new_page(user_agent="Mozilla/5.0 Android OrysaAndroid/1", locale="uk-UA",
                            viewport={"width": 360, "height": 780}, service_workers="block")
    page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in client.cookies.items()])
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_default_timeout(6000)
    page.route(base + "/calls", lambda r: r.fulfill(json={"id": 81}))
    status = {"id": 81, "caller": "friend_demo", "status": "ringing", "mode": "audio"}
    page.route(base + "/calls/81", lambda r: r.fulfill(json=status))
    page.route(base + "/calls/81/*", lambda r: r.fulfill(json={"ok": True, "id": 81, "status": "accepted"}))
    page.route(base + "/calls/signal", lambda r: r.fulfill(json={"signals": []}))
    page.add_init_script("""(() => {
      window.service = [];
      window.bindService = () => {
        const {port1, port2} = new MessageChannel();
        port1.onmessage = e => service.push(e.data);
        window.dispatchEvent(new MessageEvent('message',{data:'orysa-call-state', ports:[port2]}));
      };
      window.RTCPeerConnection = class extends RTCPeerConnection {
        constructor() { super({iceServers:[]}); }
      };
      const get = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      navigator.mediaDevices.getUserMedia = async opts => {
        if (location.search) await new Promise(resolve => window.grant = resolve);
        return window.media = await get(opts);
      };
    })()""")
    path = base + "/calls/friend_demo"
    mic = page.locator("#call-audio")
    hangup = page.locator("#call-hangup")
    page.goto(path)
    expect(mic).to_be_visible()
    page.evaluate("bindService()")
    page.wait_for_function("() => service.length === 1")
    assert page.evaluate("service[0] === 'ended' && media.active")
    hangup.click()
    assert page.evaluate("service.join() === 'ended' && !media.active")
    # A newly accepted outgoing call needs the service before the first answer.
    status["status"] = "accepted"
    page.locator("#call-start").click()
    page.wait_for_function("() => service.at(-1) === 'connected'")
    expect(page.locator(".call-card[data-connection], .call-elapsed")).to_have_count(0)
    hangup.click()
    page.wait_for_function("() => service.at(-1) === 'ended'")
    assert page.evaluate("service.join() === 'ended,connected,ended' && !media.active")
    # Incoming acceptance alone cannot start a microphone service. The local
    # capture must also be ready, even if the next status read hasn't arrived.
    status["status"] = "ringing"
    page.goto(path + "?incoming=81")
    page.evaluate("bindService()")
    page.locator('[data-answer="accept"]').click()
    page.wait_for_function("() => !!window.grant && service.length > 0")
    assert page.evaluate("service.join() === 'ended' && !window.media")
    page.evaluate("grant()")
    page.wait_for_function("() => service.at(-1) === 'connected'")
    expect(page.locator(".call-card[data-connection], .call-elapsed")).to_have_count(0)
    hangup.click()
    page.wait_for_function("() => service.at(-1) === 'ended'")
    assert page.evaluate("service.join() === 'ended,connected,ended' && !media.active")
    assert not errors, errors
    page.close()


def check(port):
    a, b = register(port, "caller_demo"), register(port, "friend_demo")
    for client, name in [(a, "friend_demo"), (b, "caller_demo")]:
        assert client.post_json(f"/users/{name}/follow", {})[0] == 200
    base = f"http://127.0.0.1:{port}"
    path = base + "/calls/friend_demo"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome" if os.getenv("GITHUB_ACTIONS") else "chromium"), args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        check_idle_video_controls(browser)
        check_android_service(browser, base, a)
        page = browser.new_page(locale="uk-UA", viewport={"width": 320, "height": 568},
                                reduced_motion="reduce", service_workers="block")
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in a.cookies.items()])
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.route(base + "/calls", lambda route: route.fulfill(json={"id": 12}))
        page.route(base + "/calls/12**", lambda route: route.fulfill(json={
            "status": "ringing", "signals": [], "caller": "friend_demo", "id": 12, "mode": "video"}))
        page.route(base + "/calls/12/accept", lambda r: r.fulfill(
            json={"status":"accepted", "id":12, "ok":True}))
        page.add_init_script("""
          Object.defineProperty(navigator, 'connection', {value:{saveData:true}});
          window.RTCPeerConnection = class extends RTCPeerConnection {
            constructor(...args) { super(...args); window.outgoingPeer = this; }
          };
          window.streams = [];
          const devices = navigator.mediaDevices;
          const get = devices.getUserMedia.bind(devices);
          devices.getUserMedia = async opts => {
            const s = await get(opts);
            streams.push(s);
            return s;
          };
        """)
        page.goto(path)
        start = page.locator("#call-start")
        hangup = page.locator("#call-hangup")
        local = page.locator("#call-local")
        # Проміжної сторінки немає: завантаження /calls/<user> одразу
        # починає дзвінок у режимі точки входу (тут — голосовий).
        expect(hangup).to_be_visible()
        expect(start).to_be_hidden()
        expect(local).to_be_hidden()
        expect(page.locator("#call-remote")).to_be_hidden()
        upgrade = page.locator(".call-upgrade")
        # Video upgrade becomes available only once the voice connection is up.
        expect(upgrade).to_be_hidden()
        page.wait_for_function("() => !!window.outgoingPeer?.onconnectionstatechange")
        page.evaluate("""() => {
          Object.defineProperty(outgoingPeer, 'connectionState', {value:'connected'});
          outgoingPeer.dispatchEvent(new Event('connectionstatechange'));
        }""")
        expect(upgrade).to_have_accessible_name("Увімкнути відео")
        # A cached page may resume without restarting the call or recapturing audio.
        page.evaluate("""() => {
          window.dispatchEvent(new PageTransitionEvent('pagehide', {persisted:true}));
          window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted:true}));
        }""")
        expect(hangup).to_be_visible()
        assert page.evaluate("streams.length === 1 && streams[0].getAudioTracks()[0].readyState === 'live'")
        for width in (320, 390, 768):
            page.set_viewport_size({"width": width, "height": 568})
            centers = []
            for action in (page.locator("#call-audio"), hangup, upgrade):
                icon = action.locator("svg")
                expect(icon).to_be_in_viewport(ratio=.99)
                rect = icon.bounding_box()
                assert min(rect["width"], rect["height"]) >= 44, rect
                centers.append(rect["y"] + rect["height"] / 2)
            assert max(centers) - min(centers) < 3, (width, centers)
        page.set_viewport_size({"width": 320, "height": 568})
        assert page.evaluate("streams.length === 1")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        hangup.click()
        expect(start).to_be_visible()
        # Втрата мережі до дзвінка не породжує виклик: завантаження без
        # мережі чекає (autoStartPending) і стартує, щойно вона
        # повернеться. Справжній офлайн не дав би завантажити й саму
        # сторінку, тому «немає мережі» моделюємо так: притримуємо
        # calls.js маршрутом, виставляємо navigator.onLine=false до
        # його ініціалізації й лише тоді відпускаємо скрипт.
        # Опитування застосунку глушимо, щоб воно не оголосило
        # досяжність раніше часу.
        starts = []
        page.on("request", lambda req: starts.append(req.url)
                if req.method == "POST" and req.url == base + "/calls" else None)
        note = page.locator(".call-offline")
        page.route(base + "/api/poll", lambda r: r.abort())
        held_scripts = []
        page.route("**/static/calls.js*",
                   lambda r: held_scripts.append(r))
        page.goto(path, wait_until="commit")
        page.wait_for_selector("#call-start", state="attached")
        page.evaluate("""() => {
          Object.defineProperty(navigator, 'onLine',
            {value:false, configurable:true});
        }""")
        held_scripts[0].fulfill(response=held_scripts[0].fetch())
        page.unroute("**/static/calls.js*")
        expect(note).to_be_visible()
        expect(start).to_be_disabled()
        assert not starts and page.evaluate("streams.length === 0")
        page.evaluate("""() => {
          delete navigator.onLine;
          window.dispatchEvent(new Event('online'));
        }""")
        expect(hangup).to_be_visible()
        expect(note).to_be_hidden()
        assert len(starts) == 1
        page.unroute(base + "/api/poll")
        hangup.click()
        expect(start).to_be_visible()
        # У простої втрата досяжності ховає дію старту, а опитування
        # застосунку (orysa:reachable) повертає її навіть тоді, коли
        # браузер досі каже «офлайн».
        page.evaluate("""() => {
          Object.defineProperty(navigator, 'onLine', {value:false, configurable:true});
          window.dispatchEvent(new Event('offline'));
        }""")
        expect(start).to_be_disabled()
        page.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        expect(start).to_be_enabled()
        expect(note).to_be_hidden()
        page.evaluate("delete navigator.onLine")
        ended_streams = page.evaluate("streams.length")
        # A successful create response can surface after an offline/online
        # cycle. Never reactivate the camera for that stale invitation.
        page.evaluate("""() => {
          const real = window.fetch;
          window.lateEnds = [];
          window.creates = 0;
          window.fetch = (url, opts) => {
            if (url === '/calls') return new Promise(resolve => {
              const id = 70 + ++window.creates;
              document.body.dataset.createCount = String(creates);
              window.releaseStart = () => resolve(Response.json({id}));
            });
            if (['/calls/71/end', '/calls/72/end', '/calls/73/end'].includes(url)) {
              lateEnds.push(url);
              document.body.dataset.endCount = String(lateEnds.length);
              return Promise.resolve(Response.json({ok:true}));
            }
            return real(url, opts);
          };
          window.restoreStart = () => { window.fetch = real; };
        }""")
        start.click()
        expect(page.locator("body")).to_have_attribute("data-create-count", "1")
        page.context.set_offline(True)
        expect(hangup).to_be_hidden()
        expect(page.locator("#call-status")).to_contain_text("скасовано")
        page.context.set_offline(False)
        expect(start).to_be_visible()
        page.evaluate("releaseStart()")
        expect(page.locator("body")).to_have_attribute("data-end-count", "1")
        page.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        assert page.evaluate(
            f"lateEnds.length === 1 && streams.length === {ended_streams}")
        # A stalled POST can outlive the UI deadline without any offline
        # event. Closing its late ID must not cancel a newer attempt.
        start.click()
        expect(page.locator("body")).to_have_attribute("data-create-count", "2")
        page.evaluate("() => { window.releaseOld = releaseStart; }")
        expect(start).to_be_visible(timeout=12500)
        expect(hangup).to_be_hidden()
        expect(page.locator("#call-status")).to_contain_text("Час очікування")
        assert page.evaluate(f"creates === 2 && streams.length === {ended_streams}")
        start.click()
        expect(page.locator("body")).to_have_attribute("data-create-count", "3")
        page.evaluate("releaseOld()")
        expect(page.locator("body")).to_have_attribute("data-end-count", "2")
        expect(hangup).to_be_visible()
        assert page.evaluate(
            f"lateEnds[1] === '/calls/72/end' && streams.length === {ended_streams}")
        hangup.click()
        page.evaluate("releaseStart()")
        expect(page.locator("body")).to_have_attribute("data-end-count", "3")
        assert page.evaluate(
            f"lateEnds[2] === '/calls/73/end' && streams.length === {ended_streams}")
        page.evaluate("restoreStart()")
        # A truncated success response is not permission to start media.
        page.route(base + "/calls", lambda r: r.fulfill(status=201, body="{"), times=1)
        start.click()
        expect(page.locator("#call-status")).to_contain_text("Помилка дзвінка")
        expect(start).to_be_visible()
        assert page.evaluate(f"streams.length === {ended_streams}")
        for width in (320, 390, 768):
            page.set_viewport_size({"width":width, "height":568})
            expect(start).to_be_in_viewport(ratio=.99)
            assert start.evaluate("""b => {
              const r = b.getBoundingClientRect();
              const nav = document.querySelector('.bottom-nav');
              const navR = nav ? nav.getBoundingClientRect()
                               : {top: innerHeight, bottom: innerHeight};
              return (r.bottom <= navR.top || r.top >= navR.bottom) &&
                     r.left >= 0 && r.right <= innerWidth;
            }""")
        page.set_viewport_size({"width":320, "height":568})
        page.goto(path + "?mode=video")
        expect(local).to_be_visible()
        expect(hangup).to_be_in_viewport()
        expect(start).to_be_hidden()
        mic = page.locator("#call-audio")
        camera = page.locator("#call-video")
        for btn in (mic, camera, hangup):
            expect(btn).to_be_in_viewport(ratio=.99)
        mic.click()
        camera.click()
        expect(local).to_be_hidden()
        assert page.evaluate("streams[0].getTracks().every(t => !t.enabled)")
        page.evaluate("""() => {
          window.disconnect = kind => {
            const t = streams[0].getTracks().find(t => t.kind === kind);
            t.stop();
            t.dispatchEvent(new Event("ended"));
          };
          disconnect("video");
        }""")
        expect(camera).to_have_accessible_name("Підключити камеру")
        assert page.evaluate("streams.length === 1")
        camera.click()
        expect(camera).to_have_accessible_name("Відновити відео")
        assert page.evaluate("streams[1].getAudioTracks().length === 0 && streams[0].getTracks().every(t => !t.enabled)")
        # Returning from the background must respect both manual pauses.
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(local).to_be_hidden()
        assert local.evaluate("el => !el.srcObject")
        camera.click()
        expect(local).to_be_visible()
        assert page.evaluate("streams[0].getVideoTracks()[0].enabled && !streams[0].getAudioTracks()[0].enabled")
        assert local.evaluate("""el => el.muted && el.srcObject.getTracks().length === 1 &&
            el.srcObject.getVideoTracks()[0] === streams[1].getVideoTracks()[0]""")
        visible_frame = """el => {
          return new Promise(resolve => {
            const timer = setTimeout(() => resolve(false), 4000);
            el.requestVideoFrameCallback(() => {
              clearTimeout(timer);
              const r = el.getBoundingClientRect();
              resolve(!el.paused && el.videoWidth > 0 &&
                document.elementFromPoint(r.x + r.width/2, r.y + r.height/2) === el);
            });
          });
        }"""
        assert local.evaluate(visible_frame), "No visible camera frame after camera replacement"
        # Simulate browser suspension, independently of the camera toggle.
        local.evaluate("""el => {
          el.pause();
          document.dispatchEvent(new Event('visibilitychange'));
        }""")
        assert page.evaluate("streams.length === 2 && !streams[0].getAudioTracks()[0].enabled")
        assert local.evaluate(visible_frame), "No visible camera frame after foreground recovery"
        local.evaluate("""el => {
          el.pause();
          el.srcObject.getVideoTracks()[0].dispatchEvent(new Event("unmute"));
        }""")
        assert local.evaluate(visible_frame), "No visible camera frame after track resumed"
        assert page.evaluate("streams.length === 2 && !streams[0].getAudioTracks()[0].enabled")
        # A stalled permission request must not lock the mic button or
        # replace the newer, muted track when the old permission arrives.
        page.evaluate("""() => {
          const devices = navigator.mediaDevices;
          const get = devices.getUserMedia.bind(devices);
          window.savedTimer = window.setTimeout;
          window.setTimeout = (fn, ms, ...args) =>
            savedTimer(fn, ms === 12000 ? 400 : ms, ...args);
          window.grants = [];
          devices.getUserMedia = opts => new Promise(resolve => {
            grants.push(async () => resolve(await get(opts)));
          });
          disconnect('audio');
        }""")
        mic.click()
        expect(mic).to_be_enabled(timeout=2500)
        expect(mic).to_have_accessible_name("Підключити мікрофон")
        page.evaluate("window.setTimeout = window.savedTimer")
        mic.click()
        page.evaluate("""() => {
          Object.defineProperty(document, 'hidden', {configurable:true, value:true});
          document.dispatchEvent(new Event('visibilitychange'));
          delete document.hidden;
          document.dispatchEvent(new Event('visibilitychange'));
        }""")
        expect(mic).to_be_enabled()
        mic.click()
        page.evaluate("grants[2]()")
        expect(mic).to_have_accessible_name("Увімкнути мікрофон")
        page.evaluate("Promise.all([grants[0](), grants[1]()])")
        assert page.evaluate("""streams.length === 5 &&
          streams.slice(3).every(s => s.getTracks().every(t => t.readyState === 'ended')) &&
          streams[0].getAudioTracks()[0] === streams[2].getAudioTracks()[0] &&
          !streams[0].getAudioTracks()[0].enabled && !streams[2].getVideoTracks().length""")
        mic.click()
        assert page.evaluate("streams[0].getAudioTracks()[0].enabled")
        page.evaluate("window.dispatchEvent(new Event('pagehide'))")
        assert page.evaluate("streams[0].getTracks().every(t => t.readyState === 'ended')")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        assert local.evaluate("el => !el.srcObject")
        expect(start).to_be_visible()
        expect(mic).to_be_hidden()
        expect(camera).to_be_hidden()
        page.goto(path + "?mode=avatar")
        expect(mic).to_be_visible()
        expect(camera).to_be_hidden()
        page.evaluate("""() => {
          const d = navigator.mediaDevices;
          const get = d.getUserMedia.bind(d);
          d.getUserMedia = opts => new Promise(resolve => {
            window.grant = async () => resolve(await get(opts));
          });
          const t = streams[0].getAudioTracks()[0];
          t.stop();
          t.dispatchEvent(new Event('ended'));
        }""")
        mic.click()
        expect(mic).to_be_disabled()
        hangup.click()
        page.evaluate("window.grant()")
        assert page.evaluate("streams.length === 2 && streams[1].getTracks().every(t => t.readyState === 'ended')")
        # A stale link must not associate someone else's active call with this profile.
        page.route(base + "/calls/13", lambda r: r.fulfill(json={
            "id":13, "caller":"different_demo", "mode":"audio", "status":"ringing"}))
        page.goto(path + "?incoming=13&mode=video")
        expect(page.locator("#call-status")).to_contain_text("завершено")
        expect(page.get_by_role("button", name="Прийняти")).to_have_count(0)
        assert page.evaluate("streams.length === 0")
        page.goto(path + "?incoming=12&mode=audio")
        expect(page.locator("#call-status")).to_contain_text("Відео")
        expect(start).to_be_hidden()
        # After a phone resumes, headers can arrive while the response body
        # stalls. Another device already answered. Only repeat the status GET.
        page.evaluate("""() => {
          window.dispatchEvent(new Event('pagehide'));
          const real = window.fetch;
          window.resumeReads = 0;
          window.callWrites = 0;
          window.fetch = (url, opts) => {
            if (typeof url === 'string' && url.startsWith('/calls/12') && opts?.method === 'POST')
              window.callWrites++;
            if (url !== '/calls/12') return real(url, opts);
            if (++window.resumeReads === 1) {
              window.stalledRead = opts.signal;
              return Promise.resolve({ok:true, status:200, json:() => new Promise((_, reject) =>
                opts.signal.addEventListener('abort', () => reject(opts.signal.reason), {once:true}))});
            }
            return Promise.resolve(new Response(JSON.stringify({
              id:12, caller:'friend_demo', mode:'video', status:'accepted'
            })));
          };
          window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted:true}));
        }""")
        expect(page.get_by_role("button", name="Прийняти")).to_be_disabled()
        expect(page.locator("#call-status")).to_contain_text("уже відповіли", timeout=6500)
        assert page.evaluate("stalledRead.aborted && resumeReads === 2 && !callWrites && !streams.length")
        expect(page.get_by_role("button", name="Відхилити")).to_have_count(0)
        page.goto(path + "?incoming=12&mode=audio")
        expect(page.locator("#call-status")).to_contain_text("Відео")
        # A body reader may settle late even after the request is aborted.
        # A stale "ringing" result must not resurrect an ended call.
        page.evaluate("""() => {
          const real = window.fetch;
          window.probes = 0;
          window.writes = 0;
          window.fetch = (url, opts) => {
            if (String(url).startsWith('/calls/') && opts?.method === 'POST') writes++;
            if (url !== '/calls/12') return real(url, opts);
            const reply = status => ({id:12, caller:'friend_demo', mode:'video', status});
            if (++window.probes === 1) {
              window.firstProbe = opts.signal;
              return Promise.resolve({ok:true, status:200, json:() => new Promise(resolve => {
                window.lateRing = () => resolve(reply('ringing'));
              })});
            }
            return Promise.resolve(Response.json(reply('ended')));
          };
          window.dispatchEvent(new Event('online'));
        }""")
        expect(page.get_by_role("button", name="Прийняти")).to_be_disabled()
        expect(page.locator("#call-status")).to_contain_text("завершено", timeout=6500)
        page.evaluate("lateRing()")
        assert page.evaluate("firstProbe.aborted && probes === 2 && !writes && !streams.length")
        expect(page.get_by_role("button", name="Прийняти")).to_have_count(0)
        expect(page.locator("#call-status")).to_contain_text("завершено")
        page.goto(path + "?incoming=12&mode=audio")
        expect(page.locator("#call-status")).to_contain_text("Відео")
        # An app poll may recover while the phone still reports offline. Hold
        # the fallback timer so only the reachability event can trigger a GET.
        page.evaluate("""() => {
          const schedule = window.setTimeout, real = window.fetch;
          window.reads = 0;
          window.setTimeout = (fn, ms, ...rest) =>
            fn.name === 'readIncoming' ? 0 : schedule(fn, ms, ...rest);
          window.fetch = (url, opts) => {
            if (url === '/calls/12') {
              window.reads++;
              return new Promise(resolve => window.releaseRead = () => resolve(new Response(
                JSON.stringify({id:12, caller:'friend_demo', mode:'video', status:'ringing'}))));
            }
            return real(url, opts);
          };
          Object.defineProperty(navigator, 'onLine', {value:false, configurable:true});
          window.dispatchEvent(new Event('offline'));
        }""")
        accept = page.get_by_role("button", name="Прийняти")
        decline = page.get_by_role("button", name="Відхилити")
        expect(accept).to_be_disabled()
        page.evaluate("""() => {
          for (let i=0; i<3; i++) window.dispatchEvent(new Event("orysa:reachable"));
        }""")
        assert page.evaluate("reads === 1 && !navigator.onLine")
        expect(accept).to_be_disabled()
        page.evaluate("releaseRead()")
        expect(accept).to_be_enabled()
        # While a foreground refresh is pending, discard the stale invitation.
        page.evaluate("""() => {
          delete navigator.onLine;
          document.dispatchEvent(new Event("visibilitychange"));
        }""")
        expect(accept).to_be_disabled()
        expect(decline).to_be_disabled()
        expect(page.locator("#call-status")).to_contain_text("Перевіряємо")
        page.evaluate("releaseRead()")
        expect(accept).to_be_enabled()
        expect(decline).to_be_enabled()
        assert page.evaluate("streams.length === 0")
        # A lost decline is still ringing. A lost acceptance has already been
        # committed. Neither action may be replayed or acquire local devices.
        page.evaluate("""() => {
          const schedule = window.setTimeout, real = window.fetch;
          window.actions = [];
          window.setTimeout = (fn, ms, ...rest) => schedule(fn, ms === 8000 ? 300 : ms, ...rest);
          window.fetch = (url, opts) => {
            if (url === '/calls/12/accept' || url === '/calls/12/decline') {
              actions.push(url);
              return new Promise((resolve, reject) => opts.signal.addEventListener('abort',
                () => reject(new DOMException('timeout', 'AbortError'))));
            }
            if (url === '/calls/12' && actions.length) {
              reads++;
              return Promise.resolve(new Response(JSON.stringify({id:12, caller:'friend_demo',
                mode:'video', status:actions.length === 1 ? 'ringing' : 'accepted'})));
            }
            return real(url, opts);
          };
        }""")
        decline.click()
        expect(accept).to_be_enabled()
        assert page.evaluate("reads === 3 && actions.length === 1")
        accept.click()
        expect(page.locator("#call-status")).to_contain_text("Не вдалося підтвердити")
        expect(accept).to_have_count(0)
        assert page.evaluate("reads === 4 && actions.join() === '/calls/12/decline,/calls/12/accept'")
        assert page.evaluate("streams.length === 0")
        page.goto(path + "?incoming=12&mode=audio")
        expect(page.locator("#call-status")).to_contain_text("Відео")
        # A successful accept may arrive after a full offline/online cycle.
        # End only this confirmed call without requesting camera or microphone.
        page.evaluate("""() => {
          const real = window.fetch;
          window.actions = [];
          window.asks = 0;
          navigator.mediaDevices.getUserMedia = () => {
            window.asks++;
            return Promise.reject(new DOMException('denied', 'NotAllowedError'));
          };
          window.fetch = (url, opts) => {
            if (url === '/calls/12/accept') {
              actions.push(url);
              return new Promise(resolve => window.releaseAccept = () =>
                resolve(Response.json({ok:true, id:12, status:'accepted'})));
            }
            if (url === '/calls/12/end') {
              actions.push(url);
              return Promise.resolve(Response.json({ok:true}));
            }
            return real(url, opts);
          };
        }""")
        accept.click()
        page.wait_for_function("() => !!window.releaseAccept")
        page.context.set_offline(True)
        page.wait_for_function("() => !navigator.onLine")
        page.context.set_offline(False)
        page.wait_for_function("() => navigator.onLine")
        assert page.evaluate("actions.length === 1 && !asks")
        page.evaluate("releaseAccept()")
        page.wait_for_function("() => actions.length === 2")
        assert page.evaluate("!asks && actions.join() === '/calls/12/accept,/calls/12/end'")
        expect(page.locator("#call-status")).to_contain_text("скасовано")
        expect(start).to_be_visible()
        page.goto(path + "?incoming=12&mode=audio")
        expect(page.locator("#call-status")).to_contain_text("Відео")
        page.evaluate("""() => {
          const d = navigator.mediaDevices;
          window.asks = 0;
          d.getUserMedia = () => new Promise((resolve, reject) => {
            window.asks++;
            window.fail = () => reject(new DOMException('constraints', 'OverconstrainedError'));
          });
        }""")
        page.get_by_role("button", name="Прийняти").click()
        expect(hangup).to_be_focused()
        with page.expect_request("**/calls/12/end"):
            hangup.click()
        page.evaluate("window.fail()")
        assert page.evaluate("asks === 1")
        expect(hangup).to_be_hidden()
        expect(start).to_be_visible()
        page.add_init_script(CREATE_GATE)
        page.goto(path)
        # The selected pair is authoritative even when another succeeded last.
        page.evaluate("""() => {
          window.RTCPeerConnection = class extends RTCPeerConnection {
            constructor() { super({iceServers:[]}); window.testPeer = this; }
            get connectionState() { return this.state || 'new'; }
            getStats() {
              if (this.fail) return Promise.reject(Error('Unavailable'));
              const report = new Map();
              const add = row => report.set(row.id, row);
              add({type:'transport',id:'t',selectedCandidatePairId:'selected'});
              add({type:'candidate-pair',id:'selected',state:'succeeded',currentRoundTripTime:.065,
                localCandidateId:'local',remoteCandidateId:'remote'});
              add({type:'local-candidate',id:'local',candidateType:this.localType || 'host',
                   protocol:'udp',relayProtocol:this.transport,address:'private.invalid'});
              add({type:'remote-candidate',id:'remote',candidateType:this.route || 'relay',relayProtocol:'tcp'});
              add({type:'candidate-pair',id:'other',state:'succeeded',currentRoundTripTime:.91});
              add({type:'inbound-rtp',kind:'audio',id:'in',packetsReceived:this.rx,packetsLost:this.lost});
              add({type:'outbound-rtp',kind:'audio',id:'out',packetsSent:this.tx});
              return Promise.resolve(report);
            }
          };
          const schedule = window.setTimeout;
          window.setTimeout = (fn, ms, ...rest) => {
            if (fn.name === 'tick' && ms === 3000) { window.nextStats = fn; return 0; }
            return schedule(fn, ms, ...rest);
          };
        }""")
        page.evaluate(RELEASE_CREATE)
        expect(mic).to_be_visible()
        page.evaluate("""() => {
          Object.assign(testPeer,{state:'connected',rx:120,tx:150,lost:30});
          testPeer.onconnectionstatechange();
        }""")
        stats = page.locator(".call-quality")
        expect(stats).to_be_visible()
        expect(stats.locator("summary")).to_have_text("TURN · 65 мс")
        stats.locator("summary").click()
        expect(stats).not_to_contain_text("0.0%")
        page.evaluate("() => { Object.assign(testPeer,{rx:218,tx:234,lost:32}); nextStats(); }")
        expect(stats).to_contain_text("Отримано 98 · надіслано 84")
        expect(stats).to_contain_text("2.0%")
        expect(stats).not_to_contain_text("private.invalid")
        expect(hangup).to_be_in_viewport(ratio=.99)
        # Межа низу: верх нижньої навігації, а на повноекранному екрані
        # дзвінка (навігація схована) — низ видимого вікна.
        assert stats.evaluate("""el => {
          const nav = document.querySelector(".bottom-nav").getBoundingClientRect();
          const limit = nav.height > 0 ? nav.top : window.innerHeight;
          return el.getBoundingClientRect().bottom <= limit + 1;
        }""")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for protocol in ("udp", "tcp", "tls", "private.invalid", None):
            page.evaluate("""protocol => {
              Object.assign(testPeer, {localType:'relay', transport:protocol, route:'host'});
              nextStats();
            }""", protocol)
            label = "TURN · " + protocol.upper() if protocol in ("udp", "tcp", "tls") else "TURN"
            expect(stats.locator("summary")).to_have_text(label + " · 65 мс")
            expect(stats).not_to_contain_text("private.invalid")
            assert stats.evaluate("el=>el.scrollWidth <= el.clientWidth")
        page.evaluate("() => { testPeer.localType='host'; testPeer.route='srflx'; nextStats(); }")
        expect(stats).to_contain_text("Напряму")
        expect(stats).to_contain_text("Отримано 0 · надіслано 0")
        expect(stats).not_to_contain_text("%")
        page.evaluate("() => { testPeer.fail=true; nextStats(); }")
        expect(stats).to_be_hidden()
        page.evaluate("""() => {
          testPeer.fail = false;
          testPeer.getStats = () => new Promise(resolve => window.lateStats = resolve);
          nextStats();
        }""")
        hangup.click()
        page.evaluate("""() => lateStats(new Map([
          ['late', {type:'candidate-pair',state:'succeeded',nominated:true,currentRoundTripTime:1}]
        ]))""")
        expect(stats).to_be_hidden()
        page.goto(path)
        # A persistent interruption has one deadline, even with repeated events.
        page.evaluate("""() => {
          const schedule = window.setTimeout;
          window.deadlines = 0;
          window.setTimeout = (fn, ms, ...rest) => {
            if (ms === 90000) { window.deadlines++; ms = 800; }
            return schedule(fn, ms, ...rest);
          };
          window.RTCPeerConnection = class extends RTCPeerConnection {
            constructor() { super({iceServers:[]}); window.testPeer = this; }
            get connectionState() { return this.state || 'new'; }
          };
        }""")
        page.evaluate(RELEASE_CREATE)
        expect(mic).to_be_visible()
        page.evaluate("""() => {
          for (const state of ['connected', 'disconnected', 'failed']) {
            testPeer.state = state;
            testPeer.onconnectionstatechange();
          }
        }""")
        expect(page.locator("#call-status")).to_contain_text("відновлюємо")
        expect(hangup).to_be_hidden()
        expect(page.locator("#call-status")).to_contain_text("Не вдалося")
        assert page.evaluate("deadlines === 1 && testPeer.signalingState === 'closed'")
        assert page.evaluate("streams.every(s => !s.active)")
        page.goto(path)
        page.route(base + "/calls/12", lambda r: r.fulfill(json={"status":"accepted"}))
        # Hold a retry callback as if the phone suspended the tab. A stale
        # callback must not send a description after hangup, even on a new call.
        page.evaluate("""() => {
          const schedule = window.setTimeout;
          window.setTimeout = (fn, ms, ...rest) => {
            if (ms === 500 && fn.name === 'send') { window.held = fn; return 0; }
            return schedule(fn, ms, ...rest);
          };
          window.RTCPeerConnection = class extends RTCPeerConnection {
            constructor() { super({iceServers:[]}); }
          };
        }""")
        offers = []
        def reject_signal(route):
            if route.request.post_data_json["kind"] == "offer":
                offers.append(route.request.url)
                return route.fulfill(status=503 if len(offers) == 1 else 403, json={})
            route.fulfill(json={"ok":True})
        page.route(base + "/calls/12/signal", reject_signal)
        page.evaluate(RELEASE_CREATE)
        for _ in range(100):
            if page.evaluate("!!window.held"):
                break
            page.wait_for_timeout(100)
        assert page.evaluate("!!window.held")
        hangup.click()
        expect(start).to_be_visible()
        start.click()
        expect(mic).to_be_visible()
        page.evaluate("() => { const late = held; window.held = null; late(); }")
        page.wait_for_timeout(2600)
        assert len(offers) == 2 and not page.evaluate("!!window.held")
        hangup.click()
        page.unroute(base + "/calls/12/signal", reject_signal)
        page.goto(path)
        # Negotiate with a real peer but withhold every ICE candidate. Only
        # one fresh offer is allowed, even after a second stalled answer.
        stalled_setup = """() => {
          const Peer = RTCPeerConnection;
          const partner = new Peer({iceServers: []});
          const fetch = window.fetch.bind(window);
          const pending = [];
          window.offers = [];
          window.answers = 0;
          window.RTCPeerConnection = class extends Peer {
            constructor() { super({iceServers: []}); window.stalledPeer = this; }
            async setRemoteDescription(answer) {
              await super.setRemoteDescription(answer);
              window.answers++;
            }
          };
          window.fetch = async (url, options) => {
            if (url === "/calls/signal") return Response.json({signals:pending.splice(0)});
            if (url !== "/calls/12/signal") return fetch(url, options);
            const {kind, payload} = JSON.parse(options.body);
            if (kind === "offer") {
              offers.push(payload.sdp.match(/^a=ice-ufrag:(.+)$/m)[1]);
              await partner.setRemoteDescription(payload);
              const answer = await partner.createAnswer();
              await partner.setLocalDescription(answer);
              pending.push({kind:"answer", call_id:12, payload:answer});
            }
            return Response.json({ok:true});
          };
          const now = Date.now;
          window.jump = 0;
          Date.now = () => now() + window.jump;
        }"""
        page.evaluate(stalled_setup)
        page.evaluate(RELEASE_CREATE)
        def wait_answer(expected):
            for _ in range(100):
                if page.evaluate("window.answers") == expected:
                    return
                page.wait_for_timeout(100)
            raise AssertionError(f"Missing answer {expected}")

        wait_answer(1)
        page.wait_for_timeout(3200)
        assert page.evaluate("offers.length === 1")
        page.evaluate("window.jump += 15000")
        wait_answer(2)
        page.wait_for_timeout(3200)
        page.evaluate("window.jump += 15000")
        page.wait_for_timeout(3200)
        assert page.evaluate("offers.length === 2 && offers[0] !== offers[1]")
        hangup.click()
        assert page.evaluate("stalledPeer.signalingState === 'closed'")
        page.goto(path)
        # Explicit initial ICE failure must not hang up before the one retry.
        page.evaluate(stalled_setup)
        page.evaluate(RELEASE_CREATE)
        wait_answer(1)
        page.evaluate("""() => {
          Object.defineProperty(stalledPeer, 'connectionState', {value:'failed'});
          stalledPeer.onconnectionstatechange();
        }""")
        expect(hangup).to_be_visible()
        wait_answer(2)
        assert page.evaluate("offers.length === 2 && offers[0] !== offers[1]")
        page.evaluate("stalledPeer.onconnectionstatechange(); window.jump += 15000")
        page.wait_for_timeout(3200)
        assert page.evaluate("offers.length === 2")
        hangup.click()
        assert page.evaluate("stalledPeer.signalingState === 'closed'")
        page.goto(path)
        # An established call may lose its network and microphone while a
        # phone is suspended. Use real negotiated SDP and fake capture devices.
        # Simulate only the OS transitions, permission answer and ICE state.
        page.evaluate(stalled_setup)
        page.evaluate("""() => {
          window.callAudio = Object.assign(new EventTarget(), {type:'auto', state:'active'});
          Object.defineProperty(navigator, 'audioSession', {value:callAudio});
          window.micPermission = 'granted';
          const query = navigator.permissions.query.bind(navigator.permissions);
          navigator.permissions.query = options => options.name === 'microphone' ?
              Promise.resolve({state:micPermission}) : query(options);
          window.park = hidden => {
            Object.defineProperty(document, 'hidden', {value:hidden, configurable:true});
            document.dispatchEvent(new Event('visibilitychange'));
          };
          window.currentMic = () => stalledPeer.getSenders().find(s=>s.track?.kind === 'audio').track;
          window.loseMic = () => {
            const track = currentMic();
            track.stop();
            track.dispatchEvent(new Event('ended'));
          };
          window.report = (value, notify=true) => {
            Object.defineProperty(stalledPeer, 'connectionState', {value, configurable:true});
            if (notify) stalledPeer.onconnectionstatechange();
          };
          window.sessionState = state => {
            callAudio.state = state;
            callAudio.dispatchEvent(new Event('statechange'));
          };
        }""")
        page.evaluate(RELEASE_CREATE)
        wait_answer(1)
        assert page.evaluate("callAudio.type === 'play-and-record' && streams.length === 1")
        page.evaluate("""() => {
          report('connected');
          const schedule = window.setTimeout;
          window.rearmed = 0;
          window.outages = 0;
          window.setTimeout = (fn, ms, ...args) => {
            if (ms === 35000) window.rearmed++;
            if (ms === 90000) window.outages++;
            return schedule(fn, ms, ...args);
          };
          park(true);
          report('failed', false);
          window.jump += 45000;
          park(false);
        }""")
        wait_answer(2)
        assert page.evaluate("rearmed === 0 && outages === 1 && offers[0] !== offers[1]")
        page.evaluate("""() => {
          report('connected', false);
          document.dispatchEvent(new Event('resume'));
        }""")
        expect(page.locator(".call-card")).to_have_attribute("data-connection", "connected")
        assert page.evaluate("streams.length === 1 && currentMic().enabled")
        # Some phones report 'ended' *after* the app returns to foreground.
        page.evaluate("park(true); park(false); loseMic()")
        expect(mic).to_have_attribute("data-state", "on", timeout=7000)
        assert page.evaluate("streams.length === 2 && currentMic().enabled")
        page.evaluate("sessionState('interrupted'); loseMic()")
        expect(mic).to_have_attribute("data-state", "lost")
        assert page.evaluate("streams.length === 2")
        page.evaluate("sessionState('active')")
        expect(mic).to_have_attribute("data-state", "on", timeout=7000)
        assert page.evaluate("streams.length === 3 && currentMic().enabled")
        # A new permission prompt must never be requested on return.
        page.evaluate("window.micPermission='prompt'; park(true); loseMic(); park(false)")
        page.wait_for_timeout(1800)
        expect(mic).to_have_attribute("data-state", "lost")
        assert page.evaluate("streams.length === 3")
        mic.click()
        expect(mic).to_have_attribute("data-state", "on")
        # The OS ended an active mic in the background. The first accepted
        # status arrives only after the phone's network handoff (>8 s).
        page.evaluate("""() => {
          window.micPermission = 'granted';
          park(true); loseMic(); park(false);
          window.jump += 12000;
        }""")
        expect(mic).to_have_attribute("data-state", "on", timeout=7000)
        assert page.evaluate("streams.length === 5 && currentMic().enabled")
        # A healthy mic that ends much later is an unrelated device loss.
        # The longer network recovery window must not authorize capture here.
        page.evaluate("park(true); park(false); window.jump += 12000; loseMic()")
        page.wait_for_timeout(1800)
        expect(mic).to_have_attribute("data-state", "lost")
        assert page.evaluate("streams.length === 5")
        mic.click()
        expect(mic).to_have_attribute("data-state", "on")
        mic.click()
        expect(mic).to_have_attribute("data-state", "paused")
        page.evaluate("window.micPermission='granted'; park(true); loseMic(); park(false)")
        page.wait_for_timeout(1800)
        assert page.evaluate("streams.length === 6 && !currentMic().enabled && rearmed === 0")
        hangup.click()
        assert page.evaluate("callAudio.type === 'auto' && streams.every(s => !s.active)")
        page.goto(path)
        # A permanent refusal must not be replayed after a connectivity event.
        end_requests = []
        def refuse_end(route):
            end_requests.append(route.request.url)
            route.fulfill(status=403, json={"ok":False})

        page.route(base + "/calls/12/end", refuse_end)
        # Exercise the accepted-but-no-media deadline without waiting 35s.
        page.evaluate("""() => {
          const schedule = window.setTimeout;
          window.setTimeout = (fn, ms, ...rest) => schedule(fn, ms === 35000 ? 300 : ms, ...rest);
          window.RTCPeerConnection = class extends RTCPeerConnection {
            constructor() { super({iceServers:[]}); }
          };
        }""")
        with page.expect_request("**/calls/12/end", timeout=10000):
            page.evaluate(RELEASE_CREATE)
        expect(page.locator("#call-status")).to_contain_text("Медіаз’єднання не встановлено")
        expect(hangup).to_be_hidden()
        assert page.evaluate("streams[0].getTracks().every(t => t.readyState === 'ended')")
        page.evaluate("window.dispatchEvent(new Event('orysa:reachable'))")
        page.wait_for_timeout(1500)
        assert len(end_requests) == 1
        # A continuing outage gets only one retry. Repeated network events
        # must not create a fresh retry budget.
        def unavailable(route):
            end_requests.append(route.request.url)
            route.fulfill(status=503, json={"ok":False})

        page.route(base + "/calls/12/end", unavailable)
        page.goto(path + "?mode=avatar")
        page.evaluate("() => { window.RTCPeerConnection = class { constructor() { throw Error('offline'); } }; }")
        with page.expect_request("**/calls/12/end"):
            page.evaluate(RELEASE_CREATE)
        expect(hangup).to_be_hidden()
        assert page.evaluate("streams[0].getVideoTracks().length === 0 && streams[0].getAudioTracks()[0].readyState === 'ended'")
        page.wait_for_timeout(1400)
        page.evaluate("""() => {
          for (let i = 0; i < 3; i++) window.dispatchEvent(new Event("orysa:reachable"));
        }""")
        page.wait_for_timeout(1200)
        assert end_requests == [base + "/calls/12/end"] * 3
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
