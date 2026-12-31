"""Keep one audio element and one request across real chat, feed and profile links."""
from pathlib import Path
from shutil import which
import subprocess
import tempfile
import threading
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from live_radio import playing, submit
from radio_stations import STATIONS


def observe(page):
    """Detect a paused or replaced decoder even when the new player restarts quickly."""
    playing(page)
    page.evaluate("""() => {
        const audio = document.querySelector('.radio-audio');
        const proof = window.playbackProof = {audio, time: audio.currentTime, interruptions: []};
        for (const type of ['pause', 'abort', 'emptied', 'waiting', 'seeking', 'loadstart', 'error']) {
            audio.addEventListener(type, () => proof.interruptions.push(type));
        }
    }""")


def uninterrupted(page, streams, expected):
    assert page.evaluate("""() => {
        const proof = window.playbackProof;
        return proof && document.querySelector('.radio-audio') === proof.audio &&
            !proof.audio.paused && !proof.audio.muted && proof.audio.currentTime >= proof.time;
    }"""), (page.url, streams)
    page.wait_for_function("() => playbackProof.audio.currentTime > playbackProof.time + 0.1", timeout=4000)
    expect(page.locator(".radio-audio")).to_have_count(1)
    assert page.evaluate("() => playbackProof.interruptions") == []
    assert streams == expected, (page.url, streams, expected)
    page.evaluate("() => playbackProof.time = playbackProof.audio.currentTime")


def run_community(port):
    """A named community is an eligible view, not a second player/session."""
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "nav_community")
    slug = "street-style-ua"
    assert owner.post_json("/groups", {"name": "Street style", "slug": slug, "privacy": "public"})[0] == 201
    group_url = base + "/groups/" + slug
    first = next(iter(STATIONS))
    source = STATIONS[first]["stream"]
    mp3 = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=frequency=330:duration=30", "-f", "mp3", "pipe:1"])
    streams, errors = [], []
    with sync_playwright() as pw, patch("radio_directory.now_playing", return_value={"title": "Local test"}):
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])
        page = browser.new_page(viewport={"width":390,"height":690}, has_touch=True,
                                is_mobile=True, locale="uk-UA", reduced_motion="reduce", service_workers="block")
        page.set_default_timeout(12000)
        page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in owner.cookies.items()])
        page.on("pageerror", lambda error: errors.append(str(error)))

        def intercept(route):
            req = route.request
            if req.url.startswith(base + "/"):
                return route.continue_()
            if req.url != source or "referer" in req.headers or "cookie" in req.headers:
                errors.append("Unexpected external request or identifying headers")
                return route.abort()
            streams.append(first)
            return route.fulfill(content_type="audio/mpeg", body=mp3)

        page.context.route("**/*", intercept)
        page.goto(base + "/groups")
        page.locator(".radio-launch").tap()
        page.locator(".radio-toggle").tap()
        page.locator(".radio-titlebar button").last.tap()
        observe(page)
        page.locator(f'a[href="/groups/{slug}"]').tap()
        page.wait_for_url(group_url)
        expect(page.locator("main h1")).to_have_text("Street style")
        uninterrupted(page, streams, [first])
        # Slugs still cannot open extra routes, external URLs or hidden views
        # through the in-document player router. Avoid actual navigation.
        assert page.evaluate("""() => {
            const disallowed = ['/groups/ab','/groups/upper_CASE','/groups/'+ 'a'.repeat(41),
              '/groups/street-style-ua/channels/12','/groups/street-style-ua?hidden=1',
              'https://example.invalid/groups/street-style-ua'];
            return disallowed.every(url => {
                const item = document.createElement('a');
                item.href = url;
                document.body.append(item);
                let intercepted;
                const stop = event => {intercepted = event.defaultPrevented; event.preventDefault();};
                window.addEventListener('click',stop,{once:true});
                item.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,button:0}));
                item.remove();
                return intercepted === false;
            });
        }""")
        page.go_back()
        page.wait_for_url(base + "/groups")
        expect(page.locator(f'a[href="/groups/{slug}"]')).to_be_visible()
        uninterrupted(page, streams, [first])
        assert not errors, errors
        browser.close()
        print("One decoder and stream across a named community and Back verified", flush=True)


def run(port):
    base = f"http://127.0.0.1:{port}"
    host, guest = [register(port, name) for name in ("nav_owner", "nav_guest")]
    for user, other in ((host, "nav_guest"), (guest, "nav_owner")):
        assert user.post_json("/users/" + other + "/follow")[0] == 200
    mp3 = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=frequency=330:duration=120", "-f", "mp3", "pipe:1"])
    sources = {info["stream"]: key for key, info in STATIONS.items()}
    first, second = list(STATIONS)[:2]
    errors = []
    with sync_playwright() as pw, patch("radio_directory.directory") as directory, \
            patch("radio_directory.now_playing", side_effect=lambda key: {"title": "On air " + key}):
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--disable-webgl"])

        def chat(user, other, width):
            page = browser.new_page(viewport={"width": width, "height": 690}, has_touch=True,
                                    is_mobile=True, locale="uk-UA", reduced_motion="reduce", service_workers="block")
            page.set_default_timeout(12000)
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in user.cookies.items()])
            page.on("pageerror", lambda error: errors.append(str(error)))
            streams = []

            def intercept(route):
                req = route.request
                if req.url.startswith(base + "/"):
                    return route.continue_()
                if req.url not in sources or "referer" in req.headers or "cookie" in req.headers:
                    errors.append("Unexpected external request or identifying headers")
                    return route.abort()
                streams.append(sources[req.url])
                return route.fulfill(content_type="audio/mpeg", body=mp3)

            page.context.route("**/*", intercept)
            page.goto(base + "/messages/" + other)
            return page, streams

        a, sent = chat(host, "nav_guest", 320)
        b, received = chat(guest, "nav_owner", 390)
        inbox, feed, profile, thread = "/messages", "/", "/profile/nav_owner", "/messages/nav_guest"

        def visit(dest, expected, back=False):
            if back:
                a.go_back()
            else:
                selector = ".chat-back" if dest == inbox else f'.bottom-nav a[href="{dest}"]'
                a.locator(selector).tap()
            a.wait_for_url(base + dest)
            if dest == feed:
                expect(a.locator('.home-filters [href="/?feed=all"]')).to_have_attribute("aria-current", "page")
            marker = "#reply-box" if dest == thread else f'.bottom-nav a[href="{dest}"][aria-current="page"]'
            expect(a.locator(marker)).to_be_visible()
            if dest == profile:
                # On a profile the player takes exactly one slot next to the menu.
                expect(a.locator(".radio-mini button:visible")).to_have_count(1)
                for selector in (".radio-launch", "#pm-studio-tab", "[data-account]", '.topbar a[href="/notifications"]'):
                    assert a.locator(selector).first.evaluate("""el=>{
                        const r=el.getBoundingClientRect();
                        return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
                          && r.bottom<=document.querySelector('header.topbar').getBoundingClientRect().bottom;
                    }"""), selector
            else:
                expect(a.locator(".radio-mini-toggle:visible, .together-play:visible")).to_have_count(1)
            uninterrupted(a, sent, expected)

        draft = "Зустрінемося ввечері?"
        a.locator("#reply-box").fill(draft)
        a.locator(".chat-more").tap()
        a.locator(".radio-shortcut").tap()
        a.locator(".radio-toggle").tap()
        close = a.locator(".radio-titlebar button").last
        close.tap()
        observe(a)
        sky=a.locator(".radio-sky")
        expect(sky).to_be_visible()
        assert sky.evaluate("""(s,id)=>{
            const paint=title=>{
                OrysaStations.visualize(id,true,title);
                return s.style.getPropertyValue("--radio-color");
            };
            const one=paint("Перший трек"),two=paint("Другий трек");
            const stable=paint("Перший трек")===one;
            const fallback=paint("")===OrysaStations.stations[id].color;
            paint("On air "+id);
            return stable && fallback && one!==two && getComputedStyle(s).pointerEvents==="none"
                && getComputedStyle(s,"::before").animationName==="none";
        }""",first)
        for destination in (inbox, feed):
            visit(destination, [first])
        edition = {"items": [dict(title="Земля з орбіти", source="NASA", date="2026-12-22T12:00:00Z",
                                  lang="uk", link="https://www.nasa.gov/article/earth/")], "retryAfter":1800}
        with patch("discovery.edition", return_value=edition):
            a.locator('.home-filters a[href="/?feed=news"]').tap()
            expect(a.locator("#news-feed .news-card .news-story h2")).to_have_text("Земля з орбіти")
            uninterrupted(a, sent, [first])
            visit(feed, [first], back=True)
        print("News with uninterrupted audio verified", flush=True)
        visit(profile, [first])
        a.locator(".radio-launch").tap()
        expect(a.locator(".radio-source")).to_have_text(STATIONS[first]["name"])
        expect(a.locator(".radio-toggle")).to_have_attribute("aria-pressed", "true")
        close.tap()
        for destination in (feed, inbox, thread):
            visit(destination, [first], back=True)
        expect(a.locator("#reply-box")).to_have_value(draft)
        assert not received
        a.locator(".radio-mini-toggle").tap()
        expect(a.locator(".radio-audio")).to_have_count(0)
        expect(sky).to_be_hidden()
        a.locator(".radio-mini-toggle").tap()
        observe(a)
        assert sent == [first, first]
        print("One private decoder across inbox, feed, profile and Back, with working controls verified", flush=True)

        # Sharing the currently playing stream does not restart it, including
        # when the host is on a different page and the guest controls playback.
        a.locator(".radio-launch").tap()
        assert submit(a, ".radio-invite", "invite")["station"] == first
        assert submit(b, ".together-join", "join")["station"] == first
        observe(b)
        for page in (a, b):
            expect(page.locator(".pair-info")).to_contain_text("Разом", timeout=12000)
        for destination in (inbox, feed, profile):
            visit(destination, [first, first])
        # Away from the thread, refresh listening without fetching messages
        # or marking them as read. Wait for a real heartbeat on this page.
        polls = []

        def offscreen(request):
            if request.url.startswith(base + thread + "/poll?"):
                polls.append(request.url)

        def listening(response):
            req = response.request
            if req.method != "POST" or req.url != base + thread + "/together":
                return False
            data = req.post_data_json
            return data["action"] == "listening" and data["active"] and data["station"] == first

        a.on("request", offscreen)
        assert a.wait_for_event("response", predicate=listening, timeout=16000).ok
        a.remove_listener("request", offscreen)
        assert not polls, polls
        uninterrupted(a, sent, [first, first])
        uninterrupted(b, received, [first])
        assert submit(b, ".pair-next-station", "tune")["station"] == second
        for page in (a, b):
            expect(page.locator(".radio-audio")).to_have_attribute("src", STATIONS[second]["stream"], timeout=12000)
            observe(page)
        visit(feed, [first, first, second], back=True)
        uninterrupted(b, received, [first, second])
        expect(b.locator(".pair-info")).to_contain_text("Разом", timeout=12000)
        a.locator(".radio-launch").tap()
        a.wait_for_url(base + thread)
        expect(a.locator(".pair-info strong")).to_have_text(STATIONS[second]["name"])
        expect(a.locator(".pair-info")).to_contain_text("Разом", timeout=12000)
        expect(a.locator(".together-play")).to_be_visible()
        uninterrupted(a, sent, [first, first, second])
        for destination in (inbox, feed):
            visit(destination, [first, first, second])
        b.locator(".together-end").tap()
        assert submit(b, ".together-confirm", "end") is None
        for page in (a, b):
            expect(page.locator(".radio-audio")).to_have_count(0, timeout=12000)
        assert sent == [first, first, second] and received == [first, second]
        # A listener can move away before the station has even replied.
        # Keep the initial play promise and never ask for a second stream.
        delayed = []
        a.route("**/*", lambda route: delayed.append(route) if route.request.url in sources else route.fallback())
        a.locator(".radio-launch").tap()
        with a.expect_request(lambda req: req.url in sources):
            a.locator(".radio-toggle").tap()
        close.tap()
        a.evaluate("window.pendingStream = document.querySelector('.radio-audio')")
        a.locator('.bottom-nav a[href="/search"]').tap()
        a.wait_for_url(base + "/search")
        expect(a.locator(".radio-mini")).to_have_attribute("data-state", "loading")
        assert len(delayed) == 1
        delayed[0].fulfill(content_type="audio/mpeg", body=mp3)
        observe(a)
        assert a.evaluate("playbackProof.audio === pendingStream")
        visit(feed, [first, first, second], back=True)
        assert len(delayed) == 1
        # Fire after departure and before incoming scripts can attach handlers.
        a.evaluate("""() => window.addEventListener('orysa:depart', () => {
          queueMicrotask(() => {
            window.ringDuringTransfer = !!window.OrysaPlayback;
            document.dispatchEvent(new Event('orysa:ring'));
          });
        }, {once:true})""")
        a.locator('.bottom-nav a[href="/search"]').tap()
        a.wait_for_url(base + "/search")
        expect(a.locator(".radio-mini")).to_have_attribute("data-state", "paused")
        expect(a.locator(".radio-audio")).to_have_count(0)
        assert a.evaluate("window.ringDuringTransfer") and len(delayed) == 1
        directory.assert_not_called()
        assert not errors, errors
        browser.close()
        print("Shared radio across navigation, remote tuning and remote stop verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "chat.db"), str(Path(tmp) / "media"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run_community(server.server_port)
            run(server.server_port)
        finally:
            server.shutdown()
            server.server_close()
