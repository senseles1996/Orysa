"""Real Chromium media elements and tracks with a deferred, offline LiveKit transport."""
from pathlib import Path
from shutil import which

from playwright.sync_api import expect, sync_playwright


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        page = browser.new_page(viewport={"width": 320, "height": 640})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_content('<section class="live-room"></section>')
        page.add_script_tag(path=str(Path(__file__).resolve().parents[1] / "static/live-sfu.js"))
        page.evaluate("""() => {
          const stage = document.querySelector(".live-room");
          const el = (tag, cls, text) => {
            const node = document.createElement(tag);
            node.className = cls;
            node.textContent = text || "";
            return node;
          };
          window.events = [];
          window.devices = [];
          const pause = name => new Promise(resolve => { window[name] = () => {
            delete window[name]; resolve();
          }; });
          function capture() {
            const canvas = document.createElement("canvas");
            const ctx = canvas.getContext("2d");
            const stream = canvas.captureStream(10);
            ctx.fillRect(0, 0, 120, 120);
            const native = stream.getVideoTracks()[0];
            devices.push(native);
            return {kind:"video", attach(v) { v.srcObject = stream; },
              detach(v) { v.srcObject = null; }, stop() { native.stop(); }};
          }
          window.remoteVideo = capture;
          window.LivekitClient = {
            RoomEvent:{TrackSubscribed:"track", TrackUnsubscribed:"gone", Disconnected:"closed"},
            Room: class {
              constructor() {
                this.remoteParticipants = new Map();
                this.localParticipant = {
                  async setCameraEnabled() { await pause("allowCamera"); return {track:capture()}; }
                };
                window.latest = this;
              }
              on(event, cb) { this[event] = cb; }
              async connect() { await pause("accept"); }
              disconnect() { this.closed(); }
            }
          };
          window.setup = publishing => orysaLiveSfu.setup({stage, publishing, liveId:1, el,
            button(cls,text,handler) {
              const node = el("button",cls,text); node.onclick = handler; return node;
            },
            tr:(_,en) => en, notify:text => events.push(text), cameraError:() => "Camera error",
            setStop:fn => { window.endLive = fn; },
            async postJson(_,body,signal) {
              window.pending = signal; await pause("admit");
              return {token:"local",url:"local",publish:publishing};
            }});
          return setup(true);
        }""")
        control = page.locator(".live-camera")
        video = page.locator(".live-video")

        def release(name):
            page.wait_for_function("name => typeof window[name] === 'function'", arg=name)
            page.evaluate("name => window[name]()", name)

        control.click()
        expect(control).to_have_text("Cancel")
        control.click()
        release("admit")
        assert page.evaluate("pending.aborted && !window.latest && devices.length === 0")
        control.click()
        release("admit")
        page.evaluate("window.dispatchEvent(new Event('pagehide'))")
        release("accept")
        assert page.evaluate("!window.allowCamera && devices.length === 0")

        control.click()
        release("admit")
        release("accept")
        page.evaluate("endLive()")
        release("allowCamera")
        page.wait_for_function("devices.length === 1 && devices[0].readyState === 'ended'")
        expect(video).to_be_hidden()
        expect(control).to_have_attribute("aria-pressed", "false")

        # Deny the first play attempt. The user's retry uses Chromium's real player.
        video.evaluate("""v => {
          v.autoplay = false;
          v.play = () => { delete v.play; return Promise.reject(new DOMException("blocked", "NotAllowedError")); };
        }""")
        control.click()
        release("admit")
        release("accept")
        release("allowCamera")
        replay = page.locator(".live-playback")
        expect(replay).to_be_visible()
        replay.click()
        expect(replay).to_be_hidden()
        expect(video).to_have_js_property("paused", False)
        page.evaluate("window.dispatchEvent(new Event('pagehide'))")
        expect(video).to_be_hidden()
        assert page.evaluate("devices.length === 2 && devices.every(t => t.readyState === 'ended') && !events.length")
        # A viewer does not capture. Late subscriptions from the previous
        # room must not replace or stop the current host's video.
        page.evaluate("document.querySelector('.live-room').replaceChildren(); setup(false)")
        control.click()
        release("admit")
        release("accept")
        expect(control).to_have_text("Close video")
        assert page.evaluate("devices.length === 2")
        page.evaluate("window.previous = latest; previous.track(remoteVideo())")
        expect(video).to_be_visible()
        control.click()
        expect(video).to_be_hidden()
        control.click()
        release("admit")
        release("accept")
        page.evaluate("window.current = remoteVideo(); latest.track(current); previous.track(remoteVideo()); previous.closed()")
        expect(video).to_be_visible()
        assert video.evaluate("v => v.srcObject.getVideoTracks()[0] === devices[3]")
        page.evaluate("latest.gone(current)")
        expect(video).to_be_hidden()
        control.click()
        page.evaluate("devices.forEach(t => t.stop())")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check()
