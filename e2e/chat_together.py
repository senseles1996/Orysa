"""Two local users play a match and share audio and video. All external requests are intercepted."""
from pathlib import Path
from shutil import which
import tempfile
import threading
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app


# Keep the real cross-origin frame boundary. Only the external player is a
# fixture; this checks its handshake and delivery of controls, not streaming.
PLAYER = """<!doctype html><body data-state="waiting"><script>
const originURL = new URLSearchParams(location.search).get("origin");
const video = location.pathname.split("/").pop();
const emit = data => parent.postMessage(JSON.stringify(data), originURL);
let state = 2, time = Number(new URLSearchParams(location.search).get("start") || 0);
addEventListener("message", event => {
  if (event.source !== parent || event.origin !== originURL) return;
  const msg = typeof event.data === "string" ? JSON.parse(event.data) : event.data;
  if (msg.event === "listening") {
    document.body.dataset.ready = "yes";
    emit({event:"onReady"});
  }
  if (msg.event !== "command") return;
  if (msg.func === "playVideo") {
    if (document.body.dataset.block === "yes") {
      delete document.body.dataset.block;
      emit({event:"onAutoplayBlocked"});
      return;
    }
    document.body.dataset.started = Date.now();
    document.body.dataset.from = time;
    state = 1;
  }
  else if (msg.func === "pauseVideo") state = 2;
  else if (msg.func === "seekTo") {
    time = msg.args[0];
    document.body.dataset.seekTo = time;
  }
  else return;
  document.body.dataset.state = state === 1 ? "playing" : "paused";
  emit({event:"infoDelivery",info:{videoData:{video_id:video},playerState:state,currentTime:time}});
});
</script>"""


def run(port):
    base = f"http://127.0.0.1:{port}"
    owner, peer = (register(port, name) for name in ("pair_owner", "pair_guest"))
    for client, other in ((owner, "pair_guest"), (peer, "pair_owner")):
        assert client.post_json(f"/users/{other}/follow")[0] == 200
    errors, requests = [], {"pair_owner": [], "pair_guest": []}
    draft = "Це моя чернетка 🎧"
    video_id = "OrysaTest01"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def chat(user, other, width):
            page = browser.new_page(viewport={"width": width, "height": 680}, has_touch=True,
                                    locale="uk-UA", is_mobile=True, reduced_motion="reduce", service_workers="block")
            page.set_default_timeout(15000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])

            def intercept(route):
                url = route.request.url
                if url.startswith(base + "/"):
                    return route.continue_()
                if url.startswith("https://www.youtube-nocookie.com/embed/"):
                    requests[other].append((url, route.request.headers.get("referer")))
                    return route.fulfill(content_type="text/html", body=PLAYER)
                errors.append(f"Unexpected external request to {urlsplit(url).netloc}")
                route.abort()

            page.context.route("**/*", intercept)
            page.goto(base + "/messages/" + other)
            return page

        def choose(page, activity, trigger=".chat-more"):
            page.locator(trigger).tap()
            page.locator(".together-open:visible").tap()
            hub = page.locator("dialog.together-hub")
            expect(hub).to_be_visible()
            assert hub.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            hub.locator(f'[data-activity="{activity}"]').tap()

        def submit(page, selector, action, key="together"):
            def matches(response):
                req = response.request
                return (req.method == "POST" and response.url.endswith("/" + key)
                        and req.post_data_json.get("action") == action)

            with page.expect_response(matches) as event:
                page.locator(selector + ":visible").tap()
            res = event.value
            assert res.ok, (action, res.status, res.text())
            return res.json()[key]

        a = chat(owner, "pair_guest", 320)
        b = chat(peer, "pair_owner", 390)
        text = a.locator("#reply-box")
        text.fill(draft)
        choose(a, "four")
        start = submit(a, ".four-primary", "invite", "four")
        assert not start["moves"] and not start["turn"]
        b.locator(".four-card").tap()
        for index, col in enumerate((0, 1, 0, 1, 0, 1, 0)):
            page = b if index % 2 == 0 else a
            column = f'.four-column[data-column="{col}"]'
            expect(page.locator(column)).to_be_enabled(timeout=12000)
            state = submit(page, column, "move", "four")
            assert state["id"] == start["id"] and state["moves"] == "0101010"[:index + 1]
            if index == 1:
                a.locator(".four-dismiss").tap()
                a.reload()
                expect(text).to_have_value(draft)
                a.locator(".four-card").tap()
        assert state["status"] == "complete" and state["result"] == "won"
        for page in (a, b):
            expect(page.locator(".four-panel")).to_have_attribute("data-status", "complete", timeout=12000)
            expect(page.locator(".four-slot.winner")).to_have_count(4)
            page.locator(".four-dismiss").tap()
            expect(page.locator(".four-card")).to_have_count(1)
        print("Seven alternating moves, reload and four-in-a-row win verified", flush=True)

        choose(a, "radio", ".attach-plus")
        a.locator(".radio-send-link").tap()
        expect(a.locator(".together-hub [data-station]")).to_have_count(3)
        expect(a.locator(".together-hub .pair-links a[rel~='noreferrer']")).to_have_count(3)
        a.locator('[data-station="dusk"]').tap()
        room = submit(a, ".together-invite", "invite")
        assert room["station"] == "dusk" and not room["playing"] and not room["peerJoined"]
        expect(a.locator(".together-play")).to_be_hidden()
        assert not any(requests.values())
        both = submit(b, ".together-join", "join")
        assert both["joined"] and both["peerJoined"] and not both["playing"]
        play = submit(a, ".together-play", "play")
        assert play["playing"]
        expect(b.locator(".together-play:visible")).to_have_accessible_name("Пауза", timeout=12000)
        reply = "Чую мелодію"
        b.locator("#reply-box").fill(reply)
        b.locator(".message-form button[type=submit]").tap()
        expect(a.locator(".bubble > p", has_text=reply)).to_have_count(1, timeout=12000)
        expect(text).to_have_value(draft)
        paused = submit(b, ".together-play", "pause")
        assert not paused["playing"] and paused["position"] > 0
        stale = {k: play[k] for k in ("id", "session", "version")}
        assert owner.post_json("/messages/pair_guest/together", dict(stale, action="play"))[0] == 409
        b.locator(".together-end:visible").tap()
        assert submit(b, ".together-confirm", "end") is None
        expect(a.locator(".together-play")).to_be_hidden(timeout=12000)
        expect(text).to_have_value(draft)
        assert not any(requests.values())
        choose(a,"radio")
        a.locator(".radio-send-link").tap()
        a.locator(".pair-share").last.tap()
        expect(b.locator(".pair-station-link")).to_have_count(0)
        a.locator(".pair-send-station").tap()
        expect(b.locator(".pair-station-link")).to_have_attribute("href","https://radio.garden/",timeout=12000)
        expect(text).to_have_value(draft)
        assert not any(requests.values())
        print("Radio consent, shared clock, stale action and draft verified", flush=True)

        # Only one side has a hidden conversation. A local lock must cut off
        # the embedded player and deny further controls for that account.
        a.goto(base + "/messages")
        row = a.locator('a.dialog[href="/messages/pair_guest"]')
        row.locator("+ .inbox-star + .inbox-more").tap()
        a.locator('.inbox-choice[data-action="hide"]').tap()
        expect(row).to_have_count(0)
        a.locator(".inbox-folder").tap()
        a.locator("#hidden-password").fill("temporary123")
        a.locator("#hidden-open").tap()
        row.tap()
        choose(a, "youtube")
        a.locator(".together-url").fill(f"https://youtube.com.invalid/watch?v={video_id}")
        a.locator(".together-invite").tap()
        expect(a.locator(".pair-warning")).not_to_be_empty()
        a.locator(".together-url").fill(f"https://youtu.be/{video_id}?t=43&si=remove-me")
        assert not any(requests.values())
        video = submit(a, ".together-invite", "invite")
        assert video["video"] == video_id and video["position"] == 43000
        expect(b.locator(".together-join:visible")).to_be_visible(timeout=12000)
        assert not requests["pair_owner"]
        assert submit(b, ".together-join", "join")["peerJoined"]
        for page, other in ((a, "pair_guest"), (b, "pair_owner")):
            frame = page.locator("iframe.together-youtube")
            expect(frame).to_be_visible()
            expect(frame.content_frame.locator("body")).to_have_attribute("data-ready", "yes")
            assert frame.evaluate("el=>el.clientHeight>=200 && el.clientWidth>=200")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            [(url, referer)] = requests[other]
            assert referer == base + "/" and "remove-me" not in url
            assert urlsplit(url).path == "/embed/" + video_id
            params = parse_qs(urlsplit(url).query)
            assert params["origin"] == [base] and params["autoplay"] == ["0"] and params["start"] == ["43"]
        players = [page.frame_locator("iframe.together-youtube").locator("body") for page in (a, b)]
        pending_start = submit(a, ".together-play", "play")
        assert pending_start["startsAt"] > pending_start["now"]
        expect(b.locator(".pair-countdown")).to_be_visible()
        assert not submit(b, ".together-play", "pause")["playing"]
        for page in (a, b):
            expect(page.locator(".pair-countdown")).to_have_count(0)
        a.wait_for_function("target => Date.now() > target + 150", arg=pending_start["startsAt"])
        assert all(player.get_attribute("data-started") is None for player in players)

        live = submit(a, ".together-play", "play")
        for player in players:
            expect(player).to_have_attribute("data-state", "playing", timeout=12000)
        timestamps = [int(player.get_attribute("data-started")) for player in players]
        skew = abs(timestamps[0] - timestamps[1])
        assert skew < 300 and all(abs(t - live["startsAt"]) < 400 for t in timestamps), (timestamps, live)
        assert all(float(player.get_attribute("data-from")) == 43 for player in players)
        print(f"YouTube countdown cancellation and synchronized fixture start ({skew} ms apart)", flush=True)

        # The running iframe is adopted by the arena and never duplicated.
        # Native controls and the same room clock remain available in-game.
        choose(a, "hockey")
        submit(a, ".ob-start", "invite", "board")
        b.locator('.ob-panel[data-game="hockey"] .ob-open').tap()
        for page, player in zip((a,b),players):
            arena = page.locator(".arena-room[open]")
            expect(arena).to_have_attribute("data-connection","live")
            expect(arena.locator(".arena-sync")).to_be_visible()
            frame = arena.locator(".together-youtube")
            expect(frame).to_be_visible()
            assert frame.evaluate("el=>el.clientHeight>=200 && el.clientWidth>=200")
            expect(player).to_have_attribute("data-state","playing")
            assert player.get_attribute("data-started") is not None
        for page in (a,b):
            page.locator(".arena-back").tap()
            expect(page.locator(".conversation-head .together-youtube")).to_be_visible()
        if a.evaluate("Boolean(Element.prototype.moveBefore)"):
            assert all(len(hits)==1 for hits in requests.values()),requests
            assert timestamps == [int(player.get_attribute("data-started")) for player in players]
        print("Two connected courts sharing the original video frames",flush=True)

        # A browser can require a second gesture. Its recovery must seek to
        # the current clock without restarting the other device or the room.
        paused = submit(a, ".together-play", "pause")
        for player in players:
            expect(player).to_have_attribute("data-state", "paused")
        players[1].evaluate("el => el.dataset.block = 'yes'")
        live = submit(b, ".together-play", "play")
        expect(players[0]).to_have_attribute("data-state", "playing")
        expect(b.locator(".pair-resume")).to_be_visible()
        a.wait_for_function("target => Date.now() > target + 1000", arg=live["startsAt"])
        first_started = players[0].get_attribute("data-started")
        b.locator(".pair-resume").tap()
        expect(players[1]).to_have_attribute("data-state", "playing")
        expect(b.locator(".pair-resume")).to_have_count(0)
        assert float(players[1].get_attribute("data-from")) * 1000 > paused["position"] + 700
        assert players[0].get_attribute("data-started") == first_started

        # A stalled player delivers an old position after a gap. Only this
        # device should seek forward, leaving the shared room version intact.
        a.wait_for_function("target => Date.now() > target + 2500", arg=int(first_started))
        players[0].evaluate("""el => {
          el.dataset.seekTo = 'pending';
          emit({event:'infoDelivery', info:{playerState:1,currentTime:time}});
        }""")
        expect(players[0]).not_to_have_attribute("data-seek-to", "pending", timeout=4500)
        assert float(players[0].get_attribute("data-seek-to")) * 1000 > live["position"] + 2000
        paused = submit(a, ".together-play", "pause")
        assert paused["version"] == live["version"] + 1
        for player in players:
            expect(player).to_have_attribute("data-state", "paused")
        # A modal obscures the player on one phone when the countdown ends.
        a.locator(".pair-about").tap()
        live = submit(b, ".together-play", "play")
        expect(players[1]).to_have_attribute("data-state", "playing")
        expect(a.locator(".pair-resume")).to_have_count(1)
        expect(players[0]).to_have_attribute("data-state", "paused")
        a.locator(".together-hub .pair-top button").last.tap()
        a.locator(".pair-resume").tap()
        expect(players[0]).to_have_attribute("data-state", "playing")
        print("Local autoplay recovery, drift correction and visibility guard verified", flush=True)
        # Membership survives a reload, but permission to load an external
        # frame belongs to the page on which that participant tapped Join.
        b.reload()
        expect(b.locator(".together-join")).to_be_visible()
        expect(b.locator("iframe.together-youtube")).to_have_count(0)
        assert len(requests["pair_owner"]) == 1
        assert submit(b, ".together-join", "join")["playing"]
        expect(b.frame_locator("iframe.together-youtube").locator("body")).to_have_attribute(
            "data-state", "playing", timeout=12000)
        with a.expect_response("**/messages/lock/close") as locked:
            a.evaluate("""() => {
              Object.defineProperty(document,'hidden',{configurable:true,value:true});
              document.dispatchEvent(new Event('visibilitychange'));
              delete document.hidden;
            }""")
        assert locked.value.ok
        expect(a.locator("#hidden-gate")).to_be_visible()
        expect(a.locator("iframe.together-youtube")).to_have_count(0)
        pending = {k: live[k] for k in ("id", "session", "version")}
        assert owner.post_json("/messages/pair_guest/together", dict(pending, action="pause"))[0] == 423
        assert owner.post_json("/messages/pair_guest/four", {"action": "open"})[0] == 423
        assert peer.post_json("/users/pair_owner/block")[0] == 200
        expect(b.locator("iframe.together-youtube")).to_have_count(0, timeout=12000)
        assert peer.post_json("/messages/pair_owner/together", dict(pending, action="play"))[0] == 403
        assert peer.post_json("/messages/pair_owner/four", {"action": "open"})[0] == 403
        assert not errors, errors
        browser.close()
        print("YouTube fixture, individual consent, chat lock and block verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
