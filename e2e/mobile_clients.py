"""Two isolated mobile user agents, one local server. Never sign in to production."""
from pathlib import Path
from shutil import which
import json
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

from chat_flow import register, social_app
from call_flow_local import verify_call
from face_capture import run as verify_capture
from e2e.chat_lock import test_lock_with_worker
from circle_delivery import run as verify_notes
from chat_gallery import test_video_gallery


def verify(server):
    base = f"http://127.0.0.1:{server.server_port}"
    apple, android = [register(server.server_port, name) for name in ("mobile_apple", "mobile_android")]
    clients = [(apple, "mobile_android", "iPhone OrysaIOS/1"), (android, "mobile_apple", "Android OrysaAndroid/1")]
    for account, peer, _ in clients:
        assert account.post_json(f"/users/{peer}/follow", {})[0] == 200
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
            args=["--disable-webgl"])
        pages = []
        for account, peer, ua in clients:
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True,
                locale="uk-UA", is_mobile=True, user_agent="Mozilla/5.0 Mobile " + ua)
            pages.append(page)
            audio = []
            page.on("request", lambda req, seen=audio: seen.append(req.url)
                    if "arrival.mp3" in req.url else None)
            page.goto(base + "/")
            expect(page.locator("#arrival-title")).to_contain_text("Твій світ.")
            expect(page.locator(".bottom-nav, .collection-preview, .starter-looks, .topbar, .footer")).to_have_count(0)
            assert page.evaluate("document.documentElement.scrollHeight === innerHeight")
            if account is apple:
                page.wait_for_function("""() => document.querySelector("#arrival canvas")?.width > 300""")
            else:
                page.emulate_media(reduced_motion="reduce")
                expect(page.locator("#arrival-title")).to_have_css("animation-name", "none")
            expect(page.locator(".arrival-browse")).to_be_in_viewport(ratio=1)
            assert page.locator("#arrival picture img").evaluate(
                "img => img.naturalWidth > 0 && img.currentSrc.includes('/arrival.webp')")
            assert not audio
            if account is apple:
                toggle = page.locator(".arrival-tools .sound")
                toggle.tap()
                expect(toggle).to_have_attribute("aria-pressed", "true")
                assert audio
                toggle.tap()
                expect(toggle).to_have_attribute("aria-pressed", "false")
            else:
                menu = page.locator(".languages summary")
                menu.tap()
                page.keyboard.press("Escape")
                expect(page.locator(".language-list")).to_be_hidden()
                menu.tap()
                page.locator('a[href="/language/ar"]').tap()
                expect(page.locator("html")).to_have_attribute("dir", "rtl")
                menu.tap()
                page.locator('a[href="/language/auto"]').tap()
                expect(page.locator("html")).to_have_attribute("lang", "uk")
            path = "/login" if account is apple else "/register"
            page.locator(f'#arrival a[href="{path}"]').tap()
            expect(page).to_have_url(base + path)
            expect(page.locator('input[name=password]')).to_be_visible()
            expect(page.locator(".bottom-nav, .collection-preview")).to_have_count(0)
            page.wait_for_function("() => document.querySelector('.entry-scene canvas')?.width > 300")
            if account is apple:
                code = page.locator("input[name=totp_code]")
                expect(code).to_be_hidden()
                page.locator(".entry-help summary").tap()
                expect(code).to_be_visible()
                page.get_by_role("button", name="Резервний код").tap()
                expect(code).to_have_attribute("inputmode", "text")
                page.locator('a[href="/forgot-password"]').tap()
                expect(page.locator('.entry-head a')).to_have_attribute("href", "/login")
            else:
                expect(page.locator("#main")).to_have_css("animation-name", "none")
                page.locator('input[name="rules_accepted"]').tap()
                expect(page.locator('input[name="rules_accepted"]')).to_be_checked()
            page.goto(base + "/messages")
            expect(page.locator('input[name=password]')).to_be_visible()
            page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in account.cookies.items()])
            for path in ["/", "/me", "/search", "/studio", "/messages", "/messages/" + peer]:
                response = page.goto(base + path)
                assert response.ok and "/login" not in page.url, path
                expect(page.locator("#arrival")).to_have_count(0)
                assert page.evaluate("orysaNativeShell") is True
            assert not page.evaluate("navigator.serviceWorker.getRegistrations().then(r => r.length)")
        for sender, receiver, body in [(pages[0], pages[1], "Вітаю з iOS"), (pages[1], pages[0], "Привіт з Android")]:
            sender.locator("#reply-box").fill(body)
            sender.locator(".message-form button[type=submit]").tap()
            expect(receiver.get_by_text(body, exact=True).first).to_be_visible(timeout=10000)
        browser.close()


def verify_aura_lighting(page):
    """Room camera filters must compose with all scene lighting presets."""
    art = page.locator('.aura-active .pm-set:not([hidden]) .aura-art').first
    samples = art.evaluate("""art => {
      const actor = art.closest('.pm-set');
      const previous = Object.fromEntries(['light','frame'].map(key=>[key,actor.getAttribute('data-'+key)]));
      try {
        return ['0','1','2'].map(light => {
          actor.dataset.light = light;
          return ['0','1','2'].map(frame => {
            actor.dataset.frame = frame;
            return getComputedStyle(art).filter;
          });
        });
      } finally {
        // Restore synchronously; the observer and persisted settings do not change.
        for (const [key,value] of Object.entries(previous)) {
          if (value === null) actor.removeAttribute('data-'+key);
          else actor.setAttribute('data-'+key,value);
        }
      }
    }""")
    assert len({row[0] for row in samples}) == 3, samples
    for full, medium, close in samples:
        assert full.endswith('blur(0px)'), samples
        assert medium == close == full.removesuffix('blur(0px)') + 'blur(4px)', samples


def verify_aura(browser, server, account, name, device, gpu):
    """Owner's view, portrait and landscape. No production data or hardware FPS claims."""
    base = f"http://127.0.0.1:{server.server_port}"
    page = browser.new_page(**device, locale="uk-UA", reduced_motion="reduce", service_workers="block")
    if name.startswith("WebKit"):
        # Check the fallback deterministically even on WebKit runners with WebGL.
        page.add_init_script("""const original = HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext = function(type,...args) {
              return type.startsWith("webgl") ? null : original.call(this,type,...args)
            };""")
    page.set_default_timeout(10000)
    page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in account.cookies.items()])
    errors, writes, models = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    def watch(req):
        if req.method == "POST" and req.url.endswith(("/model/save", "/avatar/save", "/shop/buy")):
            writes.append(req.url)
        if "orysa-aura.glb" in req.url:
            models.append(req.url)
    page.on("request", watch)
    page.goto(base + "/me")
    expect(page.locator(".loft-actions")).to_be_visible()
    profile_cat = page.locator(".miso-floor")
    expect(profile_cat).to_be_visible()
    size = min(device["viewport"]["width"] * .58, 300)
    assert abs(profile_cat.bounding_box()["width"] - size) < 1
    profile_cat.tap()
    expect(page.locator("dialog.miso")).to_be_visible()
    page.locator(".ch-more").tap()
    # The floor pet scales with the room. The new care portrait fills its
    # own scene, with a height cap to keep care and game controls reachable.
    frame = page.locator(".miso-field").bounding_box()
    portrait = page.locator(".miso-cat").bounding_box()
    height = device["viewport"]["height"]
    expected = max(size, min(frame["width"] * .97, height * .38, 344))
    assert abs(portrait["width"] - expected) < 1, (portrait, frame)
    assert portrait["width"] < frame["width"] and portrait["y"] >= frame["y"] - 1
    assert abs(portrait["x"] + portrait["width"]/2 - frame["x"] - frame["width"]/2) < 1
    assert portrait["y"] + portrait["height"] <= frame["y"] + frame["height"] + 1
    expect(page.locator(".miso-nap")).to_be_in_viewport(ratio=1)
    # A bigger portrait must leave the daily tools visible at first open.
    tools = page.locator(".miso-care button")
    expect(tools).to_have_count(4)
    for button in tools.all():
        expect(button).to_be_in_viewport(ratio=1)
        box = button.bounding_box()
        assert box["width"] >= 44 and box["height"] >= 44, box
    page.locator(".miso-x").tap()
    assert not models
    if name.startswith("WebKit"):
        response = page.request.get(base + "/static/orysa-aura.usdz")
        assert response.ok and response.headers["content-type"] == "model/vnd.usdz+zip"
    page.goto(base + "/me?tab=world")
    choice = page.locator(".aura-choice")
    lamp = page.locator(".aura-power")
    inspect = page.locator(".aura-inspect")
    dialog = page.locator(".aura-detail")
    expect(choice).to_have_attribute("aria-pressed", "false")
    expect(page.locator(".aura-art")).to_have_count(0)
    expect(inspect).to_be_hidden()
    print("Aura:", name, "saved room by default", flush=True)
    page.goto(base + "/me?tab=world&room=aura")
    expect(choice).to_have_attribute("aria-pressed", "true")
    expect(lamp).to_be_visible()
    page.wait_for_function("() => document.querySelector('.aura-furniture img')?.naturalWidth > 0")
    assert not models
    verify_aura_lighting(page)
    miso = page.locator(".aura-wide .miso-floor")
    expect(miso).to_be_visible()
    print("Aura:", name, "room and furniture ready (ms)", page.evaluate("Math.round(performance.now())"),
          "WebGL test", gpu, flush=True)
    dimensions = [(320,568), (360,740), (568,320), (844,390), (430,932),
                  (device["viewport"]["width"],device["viewport"]["height"])]
    for w,h in dimensions:
        page.set_viewport_size({"width":w, "height":h})
        # WebKit changes the layout and visual viewport on separate frames.
        # Wait for both to match the requested orientation before hit testing.
        page.wait_for_function("""([w,h]) => innerWidth===w && innerHeight===h &&
          Math.round(visualViewport.width)===w && Math.round(visualViewport.height)===h""",arg=[w,h])
        page.evaluate("""() => new Promise(resolve=>{
          let prev,stable=0,frames=0;
          function check() {
            const box=document.querySelector('.aura-pins').getBoundingClientRect();
            const next=[box.x,box.y,box.width,box.height].join(',');
            stable=prev===next ? stable+1 : 0;
            prev=next;
            if(stable>=3||++frames>60)resolve();else requestAnimationFrame(check);
          }
          requestAnimationFrame(check);
        })""")
        issues = page.evaluate("""() => {
          const keys = '.miso-floor,.aura-power,.aura-inspect,.aura-choice,.pm-room-guides button,.loft-room-closet,.loft-store';
          return [...document.querySelectorAll(keys)].flatMap(b=>{
            const r=b.getBoundingClientRect(),hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
            return r.width>=44 && r.height>=44 && r.left>=0 && r.right<=innerWidth+.5 &&
              r.top>=0 && r.bottom<=innerHeight+.5 && b.contains(hit) ? [] :
              [[b.className,r.x,r.y,r.width,r.height,hit?.className]];
          });
        }""")
        print("Aura:", name, w, h, issues or "tap targets OK", flush=True)
        assert not issues, (w,h,issues)
        cat = miso.locator(".miso-view").bounding_box()
        if w < h:
            assert abs(cat["width"] - min(w * .58, 300)) < 1, cat
            assert abs(cat["x"] + cat["width"] / 2 - w * .82) < 1, cat
        elif h < 540:
            assert abs(cat["width"] - min(h * .58, 300)) < 1, cat
            assert abs(cat["x"] + cat["width"] / 2 - w * .71) < 1, cat
    miso.tap()
    expect(page.locator("dialog.miso")).to_be_visible()
    expect(page.locator("dialog.miso")).not_to_have_attribute("aria-busy","true")
    page.locator(".ch-more").tap()
    page.locator(".miso-invite").tap()
    expect(miso).to_have_attribute("data-greeting","miso")
    expect(miso.locator(".miso-view")).to_be_visible()
    if not name.startswith("WebKit"):
        page.emulate_media(reduced_motion="no-preference")
        miso.tap()
        expect(page.locator("dialog.miso")).not_to_have_attribute("aria-busy","true")
        page.locator(".ch-more").tap()
        page.locator(".miso-invite").tap()
        expect(miso).to_have_attribute("data-greeting", "together" if gpu else "miso")
        page.emulate_media(reduced_motion="reduce")
        expect(page.locator(".miso-floor[data-greeting]")).to_have_count(0)
        expect(page.locator(".pm-set.pm-static")).to_be_visible()
    lamp.tap()
    expect(lamp).to_have_attribute("aria-pressed","false")
    inspect.tap()
    expect(dialog).to_be_visible()
    expect(dialog.locator(".aura-lamp")).to_have_attribute("aria-pressed","false")
    if gpu:
        canvas = dialog.locator("canvas")
        expect(canvas).to_be_visible(timeout=18000)
        page.wait_for_function("() => document.querySelector('.aura-orbit canvas')?.width > 300")
        first = canvas.screenshot()
        # Exercise the eased button rotation at normal motion, then verify
        # that the full-resolution frame returns when the transition settles.
        page.emulate_media(reduced_motion="no-preference")
        dialog.locator(".aura-rotate").last.tap()
        start = page.evaluate("performance.now()")
        page.wait_for_function("""start => {
          const c=document.querySelector('.aura-orbit canvas'), parent=c?.parentElement;
          return c && performance.now()-start>=220 && c.width===
            Math.min(1440,Math.ceil(parent.clientWidth*Math.min(3,devicePixelRatio||1)));
        }""",arg=start)
        assert first != canvas.screenshot(), "Rotation did not repaint the model"
        page.emulate_media(reduced_motion="reduce")
        # A real touch sequence in the Chromium device emulator exercises pointer
        # capture, rather than dispatching artificial DOM mouse events.
        session = page.context.new_cdp_session(page)
        box = canvas.bounding_box()
        before = canvas.screenshot()
        for kind, frac in [("touchStart", .25), ("touchMove", .45), ("touchMove", .70), ("touchEnd", None)]:
            pts = [] if frac is None else [{"x":box["x"] + box["width"]*frac,
                                            "y":box["y"] + box["height"]*.55}]
            session.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":pts})
        assert before != canvas.screenshot(), "Finger swipe did not repaint the model"
        session.detach()
        print("Aura:", name, "GLB visible, finger rotation verified", canvas.evaluate("c=>[c.width,c.height]"), flush=True)
    else:
        expect(dialog.locator('[role=status]')).to_contain_text("зображення",timeout=18000)
        expect(dialog.locator(".aura-orbit img")).to_be_visible()
    assert models
    toggle = dialog.locator(".aura-lamp")
    for state in ("true", "false", "true"):
        toggle.tap()
        expect(toggle).to_have_attribute("aria-pressed", state)
        expect(lamp).to_have_attribute("aria-pressed", state)
        assert page.evaluate("localStorage.getItem('orysa:aura:v1:' + location.pathname + ':light')") == ("1" if state == "true" else "0")
    if gpu:
        lit_frame = canvas.screenshot()
        toggle.tap()
        expect(lamp).to_have_attribute("aria-pressed","false")
        assert lit_frame != canvas.screenshot(), "Switching the lamp off did not repaint the model"
        toggle.tap()
        expect(toggle).to_have_attribute("aria-pressed","true")
    dialog.locator(".aura-close").tap()
    expect(dialog.locator("canvas")).to_have_count(0)
    expect(lamp).to_have_attribute("aria-pressed","true")
    choice.tap()
    expect(inspect).to_be_hidden()
    assert "room=aura" not in page.url
    page.reload()
    expect(choice).to_have_attribute("aria-pressed", "false")
    expect(page.locator(".aura-art")).to_have_count(0)
    choice.tap()
    expect(inspect).to_be_visible()
    page.locator(".loft-room-closet").tap()
    expect(page.locator(".profile-wardrobe")).to_be_visible()
    expect(choice).to_be_hidden()
    page.locator(".wc-close").tap()
    expect(inspect).to_be_visible()
    page.locator("[data-loft-back]").tap()
    expect(choice).to_be_hidden()
    assert not errors and not writes, (errors, writes)
    print("Aura:",name,"toggle, detail, close, wardrobe return, profile OK",flush=True)
    page.close()


def verify_daily(page, base, name, writes, errors):
    before = len(writes)
    pet = page.locator("dialog.miso")
    floor = page.locator(".miso-floor")
    expect(floor).to_be_visible(timeout=8000)
    floor.locator("img").evaluate("img => img.decode()")
    if name == "Pixel 7":
        expect(floor.locator("canvas[data-motion=idle]")).to_be_visible(timeout=18000)
    elif name == "iPhone 13":
        expect(floor.locator("img")).to_be_visible()
        assert not page.evaluate("performance.getEntriesByType('resource').some(r=>r.name.includes('miso-maine-coon.glb'))")
    floor.tap(timeout=8000)
    expect(pet).to_be_visible()
    def ready():
        expect(pet).not_to_have_attribute("aria-busy", "true")
    ready()
    pet.locator(".ch-more").tap()
    pet.locator(".pet-open").tap()
    expect(pet.locator(".pet-option:visible")).to_have_count(4)
    pet.locator('.pet-option[data-look="aurora"]').tap()
    expect(pet.locator(".pet-action")).to_contain_text("1800 OC")
    expect(pet.locator("header strong")).to_have_text("500 OC")
    if name == "Pixel 7":
        pet.locator(".pet-mode").tap()
        expect(pet.locator('.pet-stage .miso-view')).to_have_attribute("data-gear","aurora",timeout=12000)
    pet.locator(".pet-open").tap()
    expect(pet.locator(".miso-cat .miso-view")).to_have_attribute("data-outfit","natural")
    if name == "Pixel 7":
        portrait = pet.locator(".miso-cat")
        cat = portrait.locator("canvas")
        expect(floor.locator("canvas")).to_have_count(0)
        expect(cat).to_be_visible()
        zoom = pet.locator(".miso-zoom")
        zoom.tap()
        expect(zoom).to_have_attribute("aria-pressed", "true")
        zoom.tap()
        expect(portrait).to_have_attribute("aria-keyshortcuts", "ArrowLeft ArrowRight")
        portrait.press("ArrowRight")
        portrait.tap()
        expect(cat).to_have_attribute("data-motion", "idle")
        expect(pet.locator(".pet-stroke, .miso-cuddle, [data-pet-with]")).to_have_count(0)
        pet.locator(".miso-nap").tap()
        expect(cat).to_have_attribute("data-motion", "sleep")
        pet.locator(".miso-nap").tap()
        expect(cat).to_have_attribute("data-motion", "idle")
    game = pet.locator(".night")
    expect(pet.locator(".pet-games button")).to_have_count(3)
    expect(pet.locator(".miso-express")).to_have_attribute("aria-current","step")
    pet.locator(".miso-express").tap()
    expect(game).to_have_attribute("data-game","express")
    game.locator(".night-go").tap()
    expect(game.locator(".night-target")).to_contain_text("/ 8")
    expect(game.locator(".night-tally strong")).not_to_have_text("0",timeout=14000)
    expect(game.locator(".night-action")).to_have_text("Стрибок")
    expect(game.locator(".night-action")).to_be_in_viewport(ratio=1)
    game.locator(".night-action").tap()
    game.locator(".night-pause").tap()
    expect(game).to_have_attribute("data-state","pause")
    game.locator(".night-back").tap()
    expect(pet.locator(".miso-express")).to_have_attribute("aria-current","step")
    print("Miso:", name, "route, express and pause OK", flush=True)
    pet.locator(".miso-hunt").tap()
    expect(game).to_have_attribute("data-state","ready")
    expect(game.locator(".miso-view")).to_be_visible()
    game.locator(".night-go").tap()
    expect(game).to_have_attribute("data-state","run")
    expect(game.locator(".night-tally strong")).not_to_have_text("0",timeout=14000)
    expect(game.locator(".night-action")).to_have_text("Стрибок")
    expect(game.locator(".night-action")).to_be_in_viewport(ratio=1)
    game.locator(".night-action").tap()
    game.locator(".night-pause").tap()
    expect(game).to_have_attribute("data-state","pause")
    game.locator(".night-go").tap()
    expect(game).to_have_attribute("data-state","run")
    game.locator(".night-back").tap()
    expect(game).to_have_count(0)
    expect(pet.locator(".miso-cat .miso-view")).to_be_visible()
    expect(pet.locator("header strong")).to_have_text("500 OC")
    print("Miso:", name, "room, portrait, fireflies, pause and return OK", flush=True)
    for key in ("feed", "play"):
        button = pet.locator(".miso-" + key)
        button.tap(timeout=6000)
        if key=="play":
            if name == "Pixel 7":
                expect(cat).to_have_attribute("data-motion", "act-cute")
            for _ in range(3):
                pet.locator(".miso-ball").tap(timeout=5000)
        if key=="feed":
            expect(button).to_be_disabled()
        else:
            expect(button).to_have_text("Ще раз")
        ready()
    expect(pet.locator(".miso-bond progress")).to_have_attribute("value","1")
    pet.locator(".miso-play").tap()
    for _ in range(3):
        pet.locator(".miso-ball").tap()
    expect(pet.locator(".miso-msg")).to_contain_text("зловив")
    expect(pet.locator("header strong")).to_have_text("510 OC")
    stats = pet.locator(".miso-stats label")
    expect(stats).to_have_count(5)
    expect(pet.locator(".miso-stats progress")).to_have_count(5)
    for need in ("Ситість", "Енергія", "Настрій", "Здоров’я", "Любов"):
        expect(stats.filter(has_text=need)).to_have_count(1)
    expect(pet.locator(".miso-tracks,.miso-puzzle")).to_have_count(0)
    pet.locator(".miso-bay").tap()
    expect(game).to_have_attribute("data-game","bay")
    expect(game.locator('.pet-player[data-pet="miso"] .miso-view')).to_be_visible()
    game.locator(".night-go").tap()
    field = game.locator(".night-field")
    # Center shot passes through the pearl (+50) and breaks a bumper (+5).
    field.tap()
    expect(game.locator(".night-action")).to_have_text("Постріл")
    game.locator(".night-action").tap()
    expect(game.locator(".night-tally strong")).to_have_text("55",timeout=12000)
    game.locator(".night-pause").tap()
    expect(game).to_have_attribute("data-state","pause")
    game.locator(".night-back").tap()
    expect(game).to_have_count(0)
    expect(pet.locator(".miso-cat .miso-view")).to_be_visible()
    expect(pet.locator("header strong")).to_have_text("510 OC")
    # Replay identical shots and orientation changes in an isolated game.
    # A one-tick difference can change a shell catch without affecting score.
    replays = page.evaluate("""async () => {
        const {create} = await import('/static/pet-bay.js')
        const sky = document.createElement('canvas').getContext('2d')
        return [30,60,120,144].map(fps => {
            let score, shots, pearls = 0
            const game = create({
                t:ua=>ua, size:156, rank:1, sky, reduced:false,
                status(value,lives,ammo){score=value; shots=ammo},
                collect(count){pearls=count}, save(){}, announce(){}
            })
            game.layout(390,844)
            game.reset()
            const scale=364/360, top=108+(844-108-156*.69-55-433*scale)/2
            for(const a of [-1.07,-1,-.1,.14,.67,.33,-.61,1,.2,1.14,-.45,-1.04,0]){
                const p={x:(195+Math.sin(a)*142*scale)/390, y:(top+(32+Math.cos(a)*142)*scale)/844}
                game.down(p)
                game.up(p)
                game.keyDown({key:'Enter'})
                for(let i=0;i<fps*7;i++){
                    if(i===fps/2)game.layout(844,390)
                    if(i===fps)game.layout(390,844)
                    game.step(1/fps)
                }
                if(pearls>=11)break
            }
            return [pearls,score,shots]
        })
    }""")
    assert replays[0][0] >= 11 and all(r == replays[0] for r in replays), replays
    print("Miso:", name, "ricochet, score and return OK", flush=True)
    pet.locator(".pet-open").tap()
    pet.locator(".pet-collections button").last.tap()
    expect(pet.locator(".pet-option:visible")).to_have_count(7)
    pet.locator('.pet-option[data-look="silver"]').tap()
    expect(pet.locator(".pet-action")).to_contain_text("250 OC")
    pet.locator('.pet-option[data-look="nebula"]').tap()
    expect(pet.locator(".pet-condition")).to_contain_text("0 / 30")
    pet.locator(".pet-wish").tap()
    expect(pet.locator(".pet-wish")).to_have_attribute("aria-pressed", "true")
    ready()
    pet.locator(".pet-action").tap()
    expect(pet.locator(".pet-goal")).to_contain_text("690 OC · 30 кіл")
    pet.locator(".pet-goal").tap()
    expect(pet.locator(".pet-stage")).to_have_attribute("data-look", "nebula")
    pet.locator(".pet-wish").tap()
    expect(pet.locator(".pet-wish")).to_have_attribute("aria-pressed", "false")
    ready()
    pet.locator(".pet-open").tap()
    expect(pet.locator(".pet-goal")).to_be_hidden()
    expect(pet.locator(".miso-view")).to_have_attribute("data-coat","0")
    expect(pet.locator("header strong")).to_have_text("510 OC")
    pet.locator(".miso-case").tap()
    owned = pet.locator(".miso-vase[data-owned]")
    expect(owned).to_have_count(1)
    owned.tap()
    expect(owned).to_have_attribute("aria-pressed","true")
    ready()
    locked = pet.locator(".miso-vase:not([data-owned])").first
    confirm = page.locator("dialog.confirm-sheet")
    locked.tap()
    confirm.locator(".btn-secondary").tap(timeout=4500)
    ready()
    assert len(writes)==before
    locked.tap()
    confirm.locator(".btn-primary").tap(timeout=4500)
    expect(owned).to_have_count(2)
    ready()
    assert len(writes)==before+1 and writes[-1].post_data_json["field"]=="decor"
    total = writes[-1].post_data_json["total"]
    pet.locator(".miso-tabs button").nth(1).tap()
    pet.locator(".miso-spin").tap()
    expect(pet.locator(".miso-spin")).to_be_disabled()
    ready()
    amount = int(pet.locator("header strong").inner_text().split()[0])
    assert amount - (510-total) in (5,10,15,20)
    pet.locator(".miso-x").tap()
    expect(page.locator(".miso-placed canvas")).to_be_visible()
    for w,h in [(568,320),(390,844)]:
        page.set_viewport_size({"width":w,"height":h})
        page.wait_for_function("""([w,h])=>{
            if(innerWidth!==w||innerHeight!==h)return false;
            const rect=s=>document.querySelector(s)?.getBoundingClientRect();
            const art=rect('.miso-placed canvas');
            const button=document.querySelector('.miso-open'),r=button.getBoundingClientRect();
            return art.width>0 && art.bottom<=h && button.contains(document.elementFromPoint(
                r.x+r.width/2,r.y+r.height/2)) && !document.querySelector('#world-room .pm-credit');
        }""",arg=[w,h],timeout=5000)
    page.goto(base + "/me?tab=world")
    expect(page.locator(".miso-placed canvas")).to_be_visible()
    page.locator(".miso-open").tap()
    ready()
    pet.locator(".ch-more").tap()
    expect(pet.locator(".miso-feed")).to_be_disabled()
    expect(pet.locator(".miso-play")).to_have_text("Ще раз")
    expect(pet.locator(".miso-view")).to_have_attribute("data-coat","0")
    expect(pet.locator(".miso-bond progress")).to_have_attribute("value","1")
    expect(pet.locator(".miso-spin")).to_be_disabled()
    pet.locator(".miso-bay").tap()
    expect(pet.locator(".night-tally small")).to_have_text("Рекорд 55")
    pet.locator(".night-back").tap()
    expect(pet.locator("header strong")).to_have_text(f"{amount} OC")
    pet.locator(".miso-x").tap()
    assert not errors,errors
    print("Scenes:",name,"care, case, decor placement, checkout, spin and reload OK",flush=True)


def room_portrait(page):
    # Legacy model 14 now resolves to Denys. Software-only phones keep the
    # full-length poster when moving the actor between the room and wardrobe.
    if page.evaluate("!!document.createElement('canvas').getContext('webgl2')"):
        return '.pm-figure.live canvas[data-model="17"]'
    return '.pm-figure:not(.live):not([aria-busy]) img[src^="/static/portrait-17.webp"]'


def verify_premium(page,base,name,writes):
    before=len(writes)
    page.goto(base + "/me?tab=world&room=penthouse")
    expect(page.locator("#world-room " + room_portrait(page))).to_be_visible(timeout=20000)
    page.locator(".ph-enter").tap()
    expect(page.locator(".ph-save")).to_contain_text("300 OC")
    page.locator(".ph-save").tap()
    closet=page.locator("dialog.profile-wardrobe")
    badge=closet.locator('[data-piece="penthouse"] .wc-scene-price')
    expect(badge).to_be_visible(timeout=12000)
    expect(badge).to_have_text("300 OC")
    confirm=page.locator("dialog.confirm-sheet")
    closet.locator(".wc-buy").tap()
    confirm.locator(".btn-secondary").tap(timeout=5000)
    assert len(writes)==before
    closet.locator(".wc-buy").tap()
    confirm.locator(".btn-primary").tap(timeout=5000)
    expect(badge).to_have_text("У колекції")
    expect(closet.locator(".wc-save")).to_be_enabled()
    expect(closet.locator(".wc-buy")).to_be_hidden()
    assert len(writes)==before+1
    body=writes[-1].post_data_json
    assert body["field"]=="scene" and body["value"]=="penthouse" and body["total"]==300
    print("Penthouse:",name,"preview, price, cancel, single purchase OK",flush=True)


def verify_penthouse(page, base, name, writes, errors):
    page.goto(base + "/me?tab=world&room=penthouse")
    stage = page.locator("#world-room .world-room")
    expect(stage).to_have_attribute("data-preview","penthouse")
    expect(page.locator(".pm-place[data-scene=penthouse]")).to_be_visible()
    enter = page.locator(".ph-enter")
    dialog = page.locator(".ph-editor")
    expect(enter).to_be_visible(timeout=10000)
    expect(page.locator(".aura-choice")).to_be_hidden()
    expect(page.locator("#world-room " + room_portrait(page))).to_be_visible(timeout=20000)
    before = len(writes)
    def tap(target):
        if not name.startswith("WebKit"):
            target.tap(timeout=7000)
            return
        expect(target).to_be_visible()
        expect(target).to_be_enabled()
        x,y=target.evaluate("""b=>{
          const r=b.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
          if(!b.contains(document.elementFromPoint(x,y)))throw Error('Obscured '+b.className);
          return [x,y];
        }""")
        page.touchscreen.tap(x,y)

    tap(enter)
    expect(dialog).to_be_visible()
    tap(dialog.locator(".ph-tabs button").last)
    tap(dialog.locator(".ph-toggle"))
    expect(dialog.locator(".ph-toggle")).to_have_attribute("aria-pressed","false")
    ottoman = dialog.locator('[data-object="0"]')
    box=ottoman.bounding_box()
    x,y=box["x"]+box["width"]/2,box["y"]+box["height"]/2
    if name.startswith("WebKit"):
        # Exercise touch selection and precise keyboard nudges on WebKit.
        tap(ottoman)
        for _ in range(7):
            ottoman.press("ArrowRight")
    else:
        # Use actual touch events including implicit pointer capture in Chromium.
        session=page.context.new_cdp_session(page)
        try:
            for i in range(7):
                session.send("Input.dispatchTouchEvent",{
                    "type":"touchMove" if i else "touchStart",
                    "touchPoints":[{"x":x+11*i,"y":y-2*i}]})
            session.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
        finally:
            session.detach()
    page.wait_for_function("""start=>document.querySelector('.ph-editor [data-object="0"]')
      .getBoundingClientRect().x>start+45""",arg=box["x"],timeout=6000,polling=100)
    expect(ottoman).to_have_attribute("aria-pressed","true")
    print("Penthouse:",name,"movement",ottoman.bounding_box()["x"] - box["x"],flush=True)
    assert ottoman.bounding_box()["x"] > box["x"]+45
    tap(dialog.locator(".ph-swatch").last)
    expect(dialog.locator(".ph-swatch").last).to_have_attribute("aria-pressed","true")
    tap(dialog.locator(".ph-visibility"))
    expect(ottoman).to_be_hidden()
    tap(dialog.locator(".ph-visibility"))
    expect(ottoman).to_be_visible()
    expect(dialog.locator(".ph-swatch").last).to_have_attribute("aria-pressed","true")
    tap(dialog.locator(".ph-save"))
    expect(dialog).to_be_hidden()
    page.goto(base + "/me?tab=world&room=penthouse")
    expect(page.locator("#world-room " + room_portrait(page))).to_be_visible(timeout=20000)
    tap(enter)
    expect(dialog).to_be_visible()
    expect(dialog.locator(".ph-swatch").last).to_have_attribute("aria-pressed","true")
    print("Penthouse:",name,"movement",ottoman.bounding_box()["x"] - box["x"],flush=True)
    assert ottoman.bounding_box()["x"] > box["x"]+45
    tap(dialog.locator(".ph-reset"))
    expect(dialog.locator(".ph-swatch").nth(1)).to_have_attribute("aria-pressed","true")
    tap(dialog.locator(".ph-cancel"))
    expect(dialog).to_be_hidden()
    tap(enter)
    expect(dialog).to_be_visible()
    expect(dialog.locator(".ph-swatch").last).to_have_attribute("aria-pressed","true")
    tap(dialog.locator(".ph-cancel"))
    expect(dialog).to_be_hidden()
    expect(stage).to_have_attribute("data-scene","riviera")
    tap(enter)
    expect(dialog).to_be_visible()
    for w,h in [(320,568),(568,320),(844,390),(1364,936),(390,844)]:
        page.set_viewport_size({"width":w,"height":h})
        dialog.locator(".ph-tabs button").last.tap()
        page.wait_for_function("""([w,h])=>{
          if(innerWidth!==w||innerHeight!==h)return false;
          const dlg=document.querySelector('dialog.ph-editor');
          return [...dlg.querySelectorAll('button:not([hidden])')].every(b=>{
            const r=b.getBoundingClientRect();
            return r.width>=32&&r.height>=32&&r.left>=0&&r.right<=w+1&&r.top>=0&&r.bottom<=h+1&&
              b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
          });
        }""",arg=[w,h],timeout=5000)
        print("Penthouse:",name,w,h,"all controls reachable",flush=True)
    tap(dialog.locator(".ph-cancel"))
    expect(dialog).to_be_hidden()
    assert len(writes)==before and not errors,errors
    print("Penthouse:",name,"position, lamp, material, hide, persistence and rollback OK",flush=True)


def verify_riviera(browser, server, device, name):
    base = f"http://127.0.0.1:{server.server_port}"
    username = "riviera_" + name.split()[0].lower()
    owner = register(server.server_port, username)
    with social_app.connect(server.RequestHandlerClass.db_path) as conn:
        uid = conn.execute("SELECT id FROM users WHERE username=?",(username,)).fetchone()[0]
        conn.execute("INSERT INTO wallets(user_id,balance) VALUES(?,500)"
                     " ON CONFLICT(user_id) DO UPDATE SET balance=500",(uid,))
    cfg = dict(social_app.model_studio.DEFAULT, active=1, model=14, motion=2, light=1)
    assert owner.post_json("/model/save", {"settings":cfg,"revision":0})[0] == 200
    page = browser.new_page(**device, locale="uk-UA", reduced_motion="reduce", service_workers="block")
    page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in owner.cookies.items()])
    errors, writes, images = [], [], []
    page.on("pageerror",lambda e: errors.append(str(e)))
    def watch(req):
        if req.method == "POST" and req.url.endswith(("/avatar/save","/model/save","/shop/buy")):
            writes.append(req)
    page.on("request",watch)
    page.on("response",lambda r: images.append(r.url) if "/static/riviera" in r.url and r.ok else None)
    page.goto(base + "/me?tab=world&room=riviera")
    stage = page.locator("#world-room .world-room")
    room = page.locator("#world-room .pm-set.pm-riviera:not([hidden])")
    expect(stage).to_have_attribute("data-scene","studio")
    expect(room.locator(".pm-place")).to_have_attribute("data-scene","riviera")
    expect(room.locator(room_portrait(page))).to_be_visible(timeout=20000)
    expect(page.locator(".aura-choice")).to_be_hidden()
    expect(page.locator(".aura-art")).to_have_count(0)
    assert any("/riviera.webp" in url for url in images), images
    assert not any("riviera-wide" in url for url in images)
    print("Riviera:",name,"portrait, actor, isolated preview OK",flush=True)
    for w,h in [(844,390),(320,568),(390,844)]:
        page.set_viewport_size({"width":w,"height":h})
        page.wait_for_function("""([w,h,url])=>{
          const el=document.querySelector('#world-room .pm-riviera .pm-place');
          const actor=document.querySelector('#world-room .pm-riviera .pm-figure');
          if(!el||!actor||innerWidth!==w||innerHeight!==h)return false;
          const box=actor.getBoundingClientRect();
          return getComputedStyle(el,'::before').backgroundImage.includes(url) &&
            box.height>96 && box.top>=0 && box.bottom<=h &&
            [...document.querySelectorAll('.pm-room-guides button')].every(b=>{
              const r=b.getBoundingClientRect();
              return b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            });
        }""",arg=[w,h,"riviera-wide.webp" if w>h else "riviera.webp"],timeout=10000)
        if w>h:
            page.wait_for_function("() => performance.getEntriesByType('resource').some(r=>r.name.includes('riviera-wide.webp'))")
    assert any("/riviera-wide.webp" in url for url in images)
    print("Riviera:",name,"landscape and narrow screen OK",flush=True)
    for guide,attr,steps in [("frame","data-frame",[1,2,0]),("light","data-light",[2,0,1])]:
        for target in steps:
            room.locator(f'[data-guide="{guide}"]').tap()
            expect(room).to_have_attribute(attr,str(target))
    room.locator('[data-guide="scene"]').tap()
    rack = page.locator(".profile-wardrobe")
    expect(rack.locator('[data-piece="riviera"]')).to_have_attribute("aria-pressed","true",timeout=12000)
    expect(rack.locator('.wc-location[data-scene="riviera"]')).to_be_visible()
    expect(rack.locator(".wc-buy")).to_be_hidden()
    panel = rack.locator('.wc-bottom')
    compare = rack.locator('.wc-compare')
    full = rack.locator('.wc-focus-scene')
    live = rack.locator('.wc-studio-host ' + room_portrait(page))
    expect(live).to_be_visible()
    live.evaluate("c=>window.fittingActor=c")
    expect(rack.locator('#wc-tabs')).to_be_hidden()
    for w,h in [(320,568),(568,320),(844,390),(1364,936),(390,844)]:
        page.set_viewport_size({"width":w,"height":h})
        page.wait_for_function("""([w,h])=>{
            const dlg=document.querySelector('.wc-scenery');
            if(!dlg || w!==innerWidth || h!==innerHeight)return false;
            const rect=k=>dlg.querySelector(k).getBoundingClientRect();
            const art=rect('.wc-location'), tray=rect('.wc-bottom'), actor=rect('.pm-figure');
            const inFrame=actor.height>100 && actor.top>=0 && actor.bottom<=h &&
              (actor.bottom<=tray.top+1 || (actor.left+actor.right)/2<tray.left);
            return art.width>=w-1 && art.height>=h-1 && inFrame &&
              ['.wc-compare','.wc-save','.wc-shop','.wc-focus-scene','.wc-close','.wc-inventory'].every(k=>{
                const b=dlg.querySelector(k),r=rect(k);
                return r.width>=43.9 && r.height>=43.9 && r.left>=0 && r.right<=w+.5 && r.bottom<=h+.5 &&
                  b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
              });
        }""",arg=[w,h],timeout=5500)
        print("Scenes:", name, w,h,"edge-to-edge, actor and controls OK",flush=True)
        if h in (320,844):
            prev = live.bounding_box()["height"]
            full.tap()
            expect(panel).to_be_hidden()
            expect(full).to_have_attribute('aria-pressed','true')
            height = live.bounding_box()["height"]
            print("Scenes:",name,"actor height before and after full view",prev,height,flush=True)
            assert height >= prev
            expect(full).to_be_in_viewport(ratio=0.95)
            if h==320:
                page.keyboard.press("Escape")
            else:
                full.tap()
            expect(panel).to_be_visible()
    compare.tap()
    expect(compare).to_have_attribute("aria-pressed","true")
    expect(rack.locator('.wc-location').last).to_have_attribute("data-scene","studio")
    expect(rack.locator('.wc-save')).to_be_hidden()
    expect(rack.locator('.wc-buy')).to_be_hidden()
    expect(rack.locator('.wc-shop')).to_be_hidden()
    expect(rack.locator('[data-piece="riviera"]')).to_have_attribute("aria-pressed","true")
    compare.tap()
    expect(rack.locator('.wc-location').last).to_have_attribute("data-scene","riviera")
    expect(rack.locator('.wc-save')).to_be_enabled()
    expect(rack.locator('[data-piece="forest"], [data-piece="space"], [data-piece="space_station"]')).to_have_count(0)
    rack.locator('[data-piece="balcony"]').tap()
    expect(rack.locator('.wc-save')).to_be_disabled()
    expect(rack.locator('.wc-location').last).to_have_attribute("data-scene","balcony")
    compare.tap()
    expect(rack.locator('.wc-buy')).to_be_hidden()
    rack.locator('[data-piece="riviera"]').tap()
    expect(compare).to_have_attribute("aria-pressed","false")
    assert live.evaluate('c=>c===window.fittingActor')
    assert not writes
    print("Scenes:",name,"full view, comparison, locked scene, same actor, no writes OK",flush=True)
    rack.locator(".wc-save").tap()
    expect(stage).to_have_attribute("data-scene","riviera")
    expect(compare).to_be_disabled()
    expect(rack.locator('[data-piece="riviera"][data-saved]')).to_have_count(1)
    assert len(writes)==1 and writes[0].url.endswith('/avatar/save')
    payload=writes[0].post_data_json
    assert {k for k in payload['avatar'] if payload['avatar'][k]!=payload['previous'].get(k)}=={'scene'}
    rack.locator(".wc-close").tap()
    expect(room).to_be_visible()
    page.goto(base + "/me?tab=world")
    expect(stage).to_have_attribute("data-scene","riviera")
    expect(room.locator(".pm-place")).to_have_attribute("data-scene","riviera")
    assert not errors, errors
    print("Riviera:",name,"camera, light, wardrobe, isolated save and reopen OK",flush=True)
    verify_daily(page,base,name,writes,errors)
    verify_premium(page,base,name,writes)
    verify_penthouse(page,base,name,writes,errors)
    page.close()


def verify_detector(browser, server, account):
    """Use shipped WASM, a bundled avatar and the real page CSP. No camera or uploads."""
    base = f"http://127.0.0.1:{server.server_port}"
    page = browser.new_page(viewport={"width": 390, "height": 844}, service_workers="block")
    page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in account.cookies.items()])
    try:
        page.goto(base + "/messages")
        result = page.evaluate("""async () => {
            await import('/static/mediapipe-face.js');
            const detector = window.OrysaFaceLandmarker.createSession();
            const face = new Image();
            face.src = '/static/runway-8.webp';
            await face.decode();
            const c = document.createElement('canvas');
            c.width=400; c.height=500;
            const ctx=c.getContext('2d');
            try {
                ctx.fillStyle='#9989b4';
                ctx.fillRect(0,0,c.width,c.height);
                try { await detector.measure(c); throw Error('Unexpected face'); }
                catch (error) { if (error.message !== 'missing') throw error; }
                ctx.drawImage(face,94,20,124,155,0,0,400,500);
                const {points,channels}=await detector.measure(c);
                return [points.length,Number.isFinite(channels.eyeBlinkLeft)];
            } finally {detector.close();}
        }""")
        assert result == [478, True], result
        print("MediaPipe WASM verified 478 landmarks and expression channels on the built-in avatar")
    finally:
        page.context.close()


def mobile_aura(server):
    owner = register(server.server_port, "aura_room")
    cfg = dict(social_app.model_studio.DEFAULT, active=1, model=14, tone=3, motion=2, angle=10)
    assert owner.post_json("/model/save", {"settings":cfg,"revision":0})[0] == 200
    with sync_playwright() as pw:
        if Path(pw.webkit.executable_path).is_file():
            browser = pw.webkit.launch()
            try:
                verify_riviera(browser,server,pw.devices["iPhone 13"],"WebKit iPhone 13")
                verify_aura(browser,server,owner,"WebKit iPhone 13",pw.devices["iPhone 13"],False)
            finally:
                browser.close()
        for name, gpu in [("iPhone 13",False), ("Pixel 7",True)]:
            flags = ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] if gpu else ["--disable-webgl"]
            browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),args=flags)
            try:
                if gpu:
                    verify_detector(browser, server, owner)
                verify_riviera(browser,server,pw.devices[name],name)
                verify_aura(browser,server,owner,name,pw.devices[name],gpu)
            finally:
                browser.close()


def verify_page_routes(port):
    """Probe all fixed HTML routes with disposable guest and member sessions."""
    import ast
    import inspect
    from textwrap import dedent
    from urllib.parse import urlsplit

    tree = ast.parse(dedent(inspect.getsource(social_app.SocialHandler._route)))
    routes = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "routes_get" for t in node.targets))
    paths = [key.value for key, handler in zip(routes.keys, routes.values)
             if isinstance(handler, ast.Attribute) and handler.attr.startswith("page_")
             and handler.attr != "page_rss"]
    paths.extend(["/calls", "/messages/saved/all", "/profile/route_owner", "/stories/route_owner",
                  "/?feed=news", "/?feed=all", "/watch?mode=channels", "/watch?mode=foryou",
                  "/search?q=route_owner", "/watch?mode=following", "/me?tab=world", "/me?tab=wardrobe"])
    owner = register(port, "route_owner")
    base = f"http://127.0.0.1:{port}"
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        for member in (False, True):
            page = browser.new_page(viewport={"width": 360, "height": 780}, has_touch=True,
                                    is_mobile=True, reduced_motion="reduce", service_workers="block")
            if member:
                page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
            statuses = {}
            for path in paths:
                response = page.request.get(base + path, max_redirects=0)
                statuses.setdefault(response.status, []).append(path)
                expected_denial = (response.status == 400 and path in {"/reset-password", "/verify-email"}
                                   or response.status == 403 and path in {"/moderation", "/brand",
                                       "/owner/metrics", "/owner/finance", "/owner/experiments",
                                       "/stories/route_owner"})
                if response.status not in (200, 303) and not expected_denial:
                    errors.append((member, path, response.status))
                if 300 <= response.status < 400:
                    target = urlsplit(response.headers.get("location", ""))
                    if not target.path or target.netloc or target.scheme or target.path == path and not target.query:
                        errors.append((member, path, "unexpected redirect"))
                response.dispose()
            print("Route audit", "member" if member else "guest", statuses, flush=True)
            js_errors = []
            overflow = []
            page.on("pageerror", lambda exc: js_errors.append((urlsplit(page.url).path, str(exc)[:160])))
            for path in statuses.get(200, []):
                page.goto(base + path, wait_until="domcontentloaded")
                width = page.evaluate("""async () => {
                    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
                    const visible = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
                    const groups = new Map();
                    for (const el of document.querySelectorAll('header.topbar a[href], nav a[href], main a[href]')) {
                        if (!visible(el) || el.origin !== location.origin || el.closest('article,.comment,.chat,.message,dialog')) continue;
                        const key=el.pathname+el.search+el.hash;
                        if(!groups.has(key))groups.set(key,[]);
                        groups.get(key).push(el);
                    }
                    return [document.documentElement.scrollWidth - document.documentElement.clientWidth,
                        [...groups].filter(([,sites])=>sites.length>1).map(([key,sites])=>[
                            key,sites.map(el=>el.parentElement.className||el.parentElement.tagName),
                            sites.some(el=>sites.some(other=>other!==el && el.closest('nav') && el.closest('nav')===other.closest('nav')))
                        ]),
                        [...document.querySelectorAll('header.topbar a,nav a,nav button,.screen-head a,.feed-tabs a,.activity-filters button')]
                        .filter(el=>visible(el) && !el.closest('details:not([open]) .more-grid,[inert]')).flatMap(el=>{
                            const {width:w,height:h}=el.getBoundingClientRect();
                            const clipped=el.clientWidth && el.scrollWidth>el.clientWidth+2;
                            return Math.min(w,h)<43 || clipped ? [[el.parentElement.className,el.className,el.innerText.slice(0,18),Math.round(w),Math.round(h),!!clipped]] : [];
                        })];
                }""")
                width, duplicates, targets = width
                if targets:
                    print("Touch audit", member, path, targets[:8], flush=True)
                    for row, _, label, w, h, clipped in targets:
                        if "mobile-tab-row" in row and clipped:
                            errors.append((member, path, "clipped tab", label, w, h))
                for target, locations, same_nav in duplicates:
                    print("Repeated route", member, path, target, locations[:4], flush=True)
                    if same_nav or (path, target) in {
                        ("/?feed=all","/people"), ("/calls","/messages"), ("/saved","/"), ("/stories/route_owner","/"),
                        ("/looks","/me?tab=wardrobe"), ("/settings","/pricing"), ("/studio","/drafts"), ("/live","/watch"),
                        ("/marketplace","/shop"), ("/watch","/watch?mode=channels"),
                        ("/watch?mode=following","/watch?mode=foryou"),
                        ("/video-editor","/studio"), ("/sounds","/studio"),
                        ("/profile/route_owner","/profile/route_owner#wardrobe"),
                    }:
                        errors.append((member, path, target, locations))
                if width > 2:
                    overflow.append((path, width))
            print("Browser audit", "member" if member else "guest", "errors", js_errors, "overflow", overflow, flush=True)
            errors.extend(js_errors)
            errors.extend((member, path, "horizontal overflow", width) for path, width in overflow)
            if member:
                # Live search replaces the bar. Rotate with the last tab active.
                original_size = page.viewport_size
                page.set_viewport_size({"width":740,"height":360})
                page.goto(base + "/connections?tab=requests")
                page.locator(".cx-directory input[type=search]").fill("route_owner")
                expect(page).to_have_url(base + "/connections?tab=requests&q=route_owner")
                page.locator(".cx-tabs a[aria-current=page]").evaluate("""a => {
                    const badge = a.querySelector('.cx-count') || a.appendChild(document.createElement('span'));
                    badge.className = 'cx-count';
                    badge.textContent = '99+';
                }""")
                for width in (430,390,370,360,320):
                    page.set_viewport_size({"width":width,"height":780})
                    page.wait_for_function("""() => {
                        const bar = document.querySelector('.cx-tabs');
                        const current = bar.querySelector('[aria-current=page]');
                        const r = bar.getBoundingClientRect(), a = current.getBoundingClientRect();
                        const c = current.querySelector('.cx-count').getBoundingClientRect();
                        return a.left >= r.left - 1 && a.right <= r.right + 1 && a.height >= 44 &&
                            c.width > 0 && c.top >= a.top && c.right <= a.right &&
                            document.documentElement.scrollWidth <= innerWidth;
                    }""", timeout=3000)
                page.set_viewport_size(original_size)
                # Switch before the 260ms search debounce has fired.
                page.goto(base + "/connections?tab=followers")
                with page.expect_navigation():
                    page.evaluate("""() => {
                        const field = document.querySelector('.cx-directory input[type=search]');
                        field.value = 'route_owner';
                        field.dispatchEvent(new Event('input', {bubbles:true}));
                        document.querySelector('.cx-tabs a[href*="tab=following"]').click();
                    }""")
                expect(page).to_have_url(base + "/connections?tab=following&q=route_owner")
                page.go_back()
                expect(page).to_have_url(base + "/connections?tab=followers&q=route_owner")
                expect(page.locator(".cx-directory input[type=search]")).to_have_value("route_owner")
                expect(page.locator('.cx-tabs a[aria-current=page][href*="tab=followers"]')).to_be_visible()
                page.goto(base + "/?feed=news")
                page.goto(base + "/watch")
                page.locator(".watch-exit").tap()
                expect(page).to_have_url(base + "/?feed=news")
                page.goto(base + "/people")
                expect(page.locator('.screen-head > a[href="/search"]')).to_be_hidden()
                expect(page.locator('nav.bottom-nav a[href="/search"]')).to_be_visible()
                page.goto(base + "/search?q=route_owner")
                page.goto(base + "/people")
                page.locator('.screen-head a[href="/search"]').tap()
                expect(page).to_have_url(base + "/search?q=route_owner")
                # Older Safari has no Navigation API. A real browser still
                # returns to the correct feed/search URL using the referrer.
                fallback = browser.new_page(viewport={"width":360,"height":780},
                    has_touch=True, is_mobile=True, reduced_motion="reduce", service_workers="block")
                fallback.context.add_cookies([{"name":k,"value":v,"url":base}
                                              for k,v in owner.cookies.items()])
                fallback.add_init_script("Object.defineProperty(window,'navigation',{value:undefined,configurable:true})")
                fallback.add_init_script("Object.defineProperty(AbortSignal,'timeout',{value:undefined,configurable:true})")
                for source, target, selector in [
                    ("/?feed=news", "/watch", ".watch-exit"),
                    ("/search?q=route_owner", "/people", '.screen-head a[href="/search"]'),
                ]:
                    fallback.goto(base + source)
                    fallback.goto(base + target, referer=base + source)
                    assert fallback.evaluate("document.referrer") == base + source
                    fallback.locator(selector).tap()
                    expect(fallback).to_have_url(base + source)
                assert fallback.evaluate("""async () => {
                    const slow = AbortSignal.timeout(5000);
                    const fast = AbortSignal.timeout(10);
                    const expired = new Promise(resolve => fast.addEventListener('abort', () => resolve(true)));
                    const limit = new Promise(resolve => setTimeout(() => resolve(false), 1500));
                    return await Promise.race([expired, limit]) && fast.aborted &&
                        fast.reason.name === 'TimeoutError' && !slow.aborted &&
                        (await fetch('/health', {signal:slow})).ok;
                }""")
                fallback.context.close()
                # A direct archive visit already has Chats in the dock; a
                # return from the actual inbox still preserves that context.
                page.goto(base + "/settings")
                page.goto(base + "/messages/saved/all")
                archive_back = page.locator('.saved-index > a[href="/messages"]')
                expect(archive_back).to_be_hidden()
                page.goto(base + "/messages")
                page.goto(base + "/messages/saved/all")
                expect(archive_back).to_be_visible()
                archive_back.tap()
                expect(page).to_have_url(base + "/messages")
                failures = []
                page.on("pageerror", lambda exc: failures.append(str(exc)))
                assert owner.post_json("/posts", {"body":"Profile reader check"})[0] == 201
                page.goto(base + "/profile/route_owner")
                page.locator('.loft-tile[data-kind=post]').first.tap(timeout=6000)
                reader = page.locator('dialog.loft-reader[open]')
                expect(reader).to_be_visible()
                expect(reader.locator("article.post:visible")).to_have_count(1)
                assert reader.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                reader.locator(".loft-close").tap()
                expect(reader).to_have_count(0)
                page.locator(".fluid-plus").tap(timeout=5000)
                menu = page.locator("#fluid-create")
                expect(menu.locator("[data-create]")).to_have_count(4)
                expect(menu.locator("[data-create=studio]")).to_have_count(0)
                menu.locator("[data-create=post]").tap()
                publish = page.locator("#profile-publish")
                expect(publish).to_be_visible()
                expect(publish.locator("[data-record-video],a[href='/studio'],[data-testid=video-edit]:visible")).to_have_count(0)
                expect(publish.locator("[name=image_alt]")).to_be_hidden()
                publish.locator("textarea[name=body]").fill("Keep this draft")
                publish.locator(".poll-composer summary").tap()
                for width in [320,390,430]:
                    page.set_viewport_size({"width":width,"height":740})
                    assert publish.evaluate("d=>d.scrollWidth<=d.clientWidth+1")
                publish.locator("header button").tap()
                page.locator(".loft-story-add").tap(timeout=5000)
                expect(page.locator(".loft-create button")).to_have_count(3)
                page.locator(".loft-create button").first.tap(timeout=5000)
                expect(publish.locator("textarea[name=body]")).to_have_value("Keep this draft")
                publish.locator("header button").tap()
                page.locator(".fluid-plus").tap()
                menu.locator("[data-create=video]").tap()
                expect(page).to_have_url(base + "/video-editor")
                expect(page.locator(".studio-start")).to_be_visible()
                page.set_viewport_size({"width":360,"height":780})
                page.goto(base + "/studio")
                for path in ["/series", "/sounds", "/highlights", "/video-editor"]:
                    page.locator(f'main nav a[href="{path}"]').first.tap()
                    expect(page).to_have_url(base + path)
                    expect(page.locator("main h1").first).to_be_visible()
                    if path == "/video-editor":
                        expect(page.locator("main .composer-form input[name=image]")).to_have_count(1)
                        expect(page.locator("main [data-record-video]")).to_be_visible()
                        expect(page.locator("iframe[src*=opencut]")).to_have_count(0)
                        expect(page.locator(".studio-start")).to_be_visible()
                        expect(page.locator(".studio-resume")).to_be_hidden()
                        expect(page.locator(".studio-ready .file-btn")).to_be_visible()
                        assert page.locator(".studio-ready .file-btn").bounding_box()["y"] < page.locator(".studio-start").bounding_box()["y"]
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        assert page.locator(".studio-launch").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                        page.locator('[data-testid="video-edit"]').tap()
                        dialog = page.locator('[data-testid="video-editor"]')
                        expect(dialog).to_be_visible()
                        expect(dialog.locator(".video-filters > button")).to_have_count(9)
                        expect(dialog.locator(".video-filters")).to_be_hidden()
                        if which("ffmpeg") and page.evaluate("!!window.VideoEncoder && !!window.VideoDecoder"):
                            import subprocess
                            clip = subprocess.check_output([
                                "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                                "testsrc2=size=320x240:rate=24", "-t", "2", "-c:v", "libvpx-vp9",
                                "-deadline", "realtime", "-f", "webm", "pipe:1"])
                            dialog.locator("input[type=file]").set_input_files(
                                {"name":"sample.webm","mimeType":"video/webm","buffer":clip})
                            expect(dialog.locator(".cut-times")).to_be_visible()
                            dialog.locator("select").select_option("webm")
                            dialog.locator("input[type=number]").first.fill("0.25")
                            dialog.locator("input[type=number]").last.fill("1.5")
                            dialog.locator(".cut-preview").tap()
                            page.wait_for_function("() => document.querySelector('.cut-stage video').currentTime > .35")
                            submit = dialog.locator(".cut-actions button").last
                            submit.tap()
                            expect(submit).to_be_enabled(timeout=30000)
                            expect(dialog.locator("small[role=status]")).to_contain_text("320 × 240")
                            submit.tap()
                            assert page.locator(".composer-form input[name=image]").evaluate(
                                "el=>el.files[0].name==='orysa.webm' && el.files[0].size>0")
                        else:
                            dialog.locator(".cut-actions button").first.tap()
                        expect(dialog).to_have_count(0)
                    page.go_back()
                    expect(page).to_have_url(base + "/studio")
                peer = register(port,"region_peer")
                page.goto(base + "/search")
                page.locator('.local-links a[href="/threads"]').first.tap()
                expect(page.locator(".rt-filter")).to_be_visible()
                page.locator(".rt-filter select").select_option("2")
                page.wait_for_url(base + "/threads?region=2")
                page.locator(".rt-draft summary").tap()
                page.locator(".rt-compose textarea").fill("Вінниця <script>test</script>")
                page.locator(".rt-compose button").tap()
                expect(page.locator(".rt-card p").first).to_contain_text("<script>test</script>")
                topic = page.url.split("topic=")[1]
                path = "/threads?topic=" + topic
                visitor = peer.request("GET",path)[2]
                assert "route_owner" not in visitor and "Вінниця" in visitor
                assert "Вінниця &lt;script" not in peer.request("GET","/threads?region=3")[2]
                assert peer.post_json("/threads",{"action":"remove","message":topic})[0]==403
                assert peer.post_json("/threads",{"action":"publish","message":topic,"body":"Привіт!"})[0]==200
                page.reload()
                expect(page.locator(".rt-card")).to_have_count(2)
                assert "region_peer" not in page.locator(".rt").inner_html()
                assert peer.post_json("/threads",{"action":"flag","message":topic})[0]==200
                assert owner.post_json("/meet",{"choice":"open","intent":"friends"})[0]==200
                assert peer.post_json("/meet",{"choice":"open","intent":"dating"})[0]==200
                assert 'data-user="region_peer"' not in owner.request("GET","/meet")[2]
                assert owner.post_json("/meet",{"choice":"like","username":"region_peer"})[0]==404
                assert peer.post_json("/meet",{"choice":"open","intent":"friends"})[0]==200
                for route in (path,"/meet"):
                    page.goto(base + route)
                    for width in (320,390,430):
                        page.set_viewport_size({"width":width,"height":740})
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),(route,width)
                expect(page.locator('.meet-card[data-user="region_peer"]')).to_have_count(1)
                assert peer.post_json("/meet",{"choice":"like","username":"route_owner"})[0]==200
                page.locator(".meet-like").tap()
                expect(page.locator("dialog.meet-match")).to_be_visible()
                page.locator("dialog.meet-match .meet-together").tap()
                expect(page.locator("dialog.together-hub")).to_be_visible()
                expect(page.locator('.together-hub [data-activity="four"]')).to_be_visible()
                page.keyboard.press("Escape")
                page.goto(base+"/threads?region=2&sort=active")
                expect(page.locator(".rt-card")).to_have_count(1)
                assert owner.request("POST","/users/region_peer/block",data={"csrf_token":owner.csrf()})[0] in (200,303)
                assert peer.request("GET",path)[0]==404
                assert "Привіт!" not in owner.request("GET",path)[2].split('<section class="rt">')[-1]
                assert owner.post_json("/threads",{"action":"remove","message":topic})[0]==200
                assert owner.request("GET",path)[0]==404
                print("Regional isolation, reports, consent, blocking and dating filters verified",flush=True)
                code, _, result = owner.post_json("/posts", {"body": "Thread navigation check"})
                assert code == 201
                thread = "/posts/" + str(json.loads(result)["id"]) + "/comments"
                page.goto(base + thread)
                entry = page.locator("form.thread-entry input[name=body]")
                entry.fill("First comment")
                entry.press("Enter")
                root = page.locator(".thread-card .comment").first
                root.locator("summary").first.tap()
                nested = root.locator(".reply-box input[name=body]")
                nested.fill("Second comment")
                nested.press("Enter")
                expect(page.locator('.comment[data-depth="1"]')).to_have_count(1)
                target = root.get_attribute("id")
                page.goto(base + "/studio")
                page.goto(base + thread + "#" + target)
                expect(page.locator("#" + target + " details.reply-box")).to_have_attribute("open", "")
                assert not failures, failures
            page.context.close()
        browser.close()
    assert not errors, errors


def verify_composer_recording(port):
    """Closing the composer must finish a real clip without submitting the draft."""
    base = f"http://127.0.0.1:{port}"
    owner = register(port, "clip_owner")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
        page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        page.context.add_cookies([{"name": k, "value": v, "url": base} for k, v in owner.cookies.items()])
        page.add_init_script("""navigator.mediaDevices.getUserMedia = async () => {
          const c = document.createElement('canvas');
          c.width = 320; c.height = 240;
          const ctx = c.getContext('2d');
          const stream = window.testClipStream = c.captureStream(20);
          function draw() {
            ctx.fillStyle = 'hsl(' + performance.now()%360 + ',65%,55%)';
            ctx.fillRect(0,0,320,240);
            if (stream.active) requestAnimationFrame(draw);
          }
          draw();
          return stream;
        };""")
        posts = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url == base + "/posts" else None)
        page.goto(base + "/#compose")
        record = page.locator("[data-record-video]").first
        record.evaluate("b => b.closest('details').open = true")
        record.evaluate("b => b.click()")
        expect(record).to_have_attribute("data-recording", "1")
        expect(record).to_be_enabled()
        page.wait_for_function("() => document.querySelector('.composer-form video')?.currentTime > 0.4")
        record.evaluate("b => b.closest('details').open = false")
        page.wait_for_function("() => !testClipStream.active && !document.querySelector('[data-record-video][data-recording]')")
        assert record.evaluate("""b => {
          const f = b.form.querySelector('input[name="image"]').files[0];
          return f?.size > 0 && ['video/webm','video/mp4'].includes(f.type);
        }""")
        record.evaluate("b => b.closest('details').open = true")
        page.evaluate("Object.defineProperty(window, 'VideoEncoder', {value: undefined, configurable:true})")
        page.locator('[data-testid="video-edit"]').first.tap()
        dialog = page.locator('[data-testid="video-editor"]')
        expect(dialog.locator("video")).to_be_visible()
        expect(dialog.locator(".cut-times")).to_be_hidden()
        for width in [320,390,430]:
            page.set_viewport_size({"width":width,"height":740})
            assert dialog.evaluate("d=>d.scrollWidth<=d.clientWidth+1")
        dialog.locator(".video-filter").nth(4).tap()
        dialog.locator(".cut-actions button").last.tap()
        expect(dialog).to_have_count(0)
        expect(page.locator('.composer-form input[name=video_filter]').first).to_have_value("mono")
        assert not posts
        sample = page.locator('.composer-form input[name=image]').first.evaluate(
            "async el=>Array.from(new Uint8Array(await el.files[0].arrayBuffer()))")
        code, _, result = owner.post_json("/posts", {"body":"Video answer test"})
        assert code == 201
        thread = "/posts/" + str(json.loads(result)["id"]) + "/comments"
        code, _, result = owner.post_json(thread, {"body":"Original"})
        assert code == 201
        root_id = json.loads(result)["id"]
        code, _, result = owner.post_json(thread, {"body":"Nested", "parent_id":str(root_id)})
        assert code == 201
        target_id = json.loads(result)["id"]
        page.goto(base + thread)
        page.locator(f'#comment-{target_id} .video-answer').tap()
        expect(page.locator("main blockquote")).to_contain_text("Nested")
        expect(page.locator(".video-reply-form .studio-start")).to_be_visible()
        record.tap()
        expect(record).to_have_attribute("data-recording", "1")
        page.wait_for_function("() => document.querySelector('.video-reply-form video')?.currentTime > 0.4")
        record.tap()
        field = page.locator('.video-reply-form input[name=image]')
        page.wait_for_function("() => document.querySelector('.video-reply-form input[name=image]').files.length===1")
        field.set_input_files({"name":"gallery.webm","mimeType":"video/webm","buffer":bytes(sample)})
        page.evaluate("Object.defineProperty(window, 'VideoEncoder', {value: undefined, configurable:true})")
        page.locator('[data-testid="video-edit"]').tap()
        dialog.locator(".video-filter").nth(4).tap()
        dialog.locator(".cut-actions button").last.tap()
        page.locator(".video-reply-form textarea").fill("My clip")
        page.locator('.video-reply-form button[type=submit]').tap()
        page.wait_for_url(base + thread + "#video-*")
        player = page.locator(".thread-card video.filter-mono")
        expect(player).to_be_visible()
        expect(player.locator("..").locator(f'a[href="#comment-{target_id}"]')).to_have_count(1)
        url = base + player.get_attribute("src")
        part = page.request.get(url, headers={"Range":"bytes=0-15"})
        assert part.status == 206 and part.body() == bytes(sample[:16])
        guest = pw.request.new_context()
        try:
            assert guest.get(url).status == 404
        finally:
            guest.dispose()
        assert page.request.get(url, headers={"Range":"bytes=999999999-"}).status == 416
        page.goto(base + "/")
        page.set_default_timeout(7000)
        watch = page.locator(f'article.post .comment-watch[href="{thread}#video-{url.split("/")[-2]}"]')
        watch.tap()
        panel = page.locator("dialog.fluid-thread[open]")
        shown = panel.locator("video.filter-mono")
        expect(shown).to_be_focused()
        expect(panel.locator("details.reply-box[open]")).to_have_count(0)
        shown.evaluate("v=>{window.testReply=v;return v.play()}")
        panel.locator(".thread-exit").tap()
        expect(panel).to_have_count(0)
        page.wait_for_function("() => window.testReply.paused")
        page.goto(base + "/video-editor")
        page.locator(".composer-form input[name=image]").set_input_files(
            {"name":"first.webm","mimeType":"video/webm","buffer":bytes(sample)})
        page.locator('[data-testid="video-edit"]').tap()
        page.locator(".oc-open").tap()
        studio = page.locator("dialog.ory-cut")
        expect(studio.locator(".oc-track button")).to_have_count(1)
        studio.locator("input[type=file]").set_input_files(
            {"name":"second.webm","mimeType":"video/webm","buffer":bytes(sample)})
        expect(studio.locator(".oc-track button")).to_have_count(2)
        studio.locator("nav button").nth(1).tap()
        studio.locator("input[placeholder]").fill("Orysa")
        for width in (320,390,430):
            page.set_viewport_size({"width":width,"height":740})
            assert studio.evaluate("d=>d.scrollWidth<=d.clientWidth+1")
        studio.locator(".oc-accent").tap()
        expect(studio).to_have_count(0, timeout=15000)
        assert page.locator(".composer-form input[name=image]").evaluate(
            "el=>el.files[0].name.startsWith('orysa-cut.') && el.files[0].size>0")
        expect(page.locator("video.composer-preview")).to_be_visible()
        # OpenCut Classic modules run in the same reply flow as the fallback.
        page.goto(base + "/video-editor?reply=" + str(target_id))
        page.locator(".video-reply-form input[name=image]").set_input_files(
            {"name":"source.webm","mimeType":"video/webm","buffer":bytes(sample)})
        page.locator('[data-testid="video-edit"]').tap()
        page.locator(".oc-pro").tap()
        expect(studio.locator(".oc-track button")).to_have_count(1)
        studio.locator('[data-motion="in"]').tap()
        expect(studio.locator('[data-motion="in"]')).to_have_class("oc-active")
        studio.locator('[data-tool="6"]').tap()
        studio.locator("input[data-captions]").set_input_files(
            {"name":"sample.srt","mimeType":"text/plain",
             "buffer":"1\n00:00:00,000 --> 00:00:09,000\nВітаю".encode()})
        expect(studio.locator(".oc-captions button")).to_have_text("Вітаю")
        for width in (320,390,430):
            page.set_viewport_size({"width":width,"height":740})
            assert studio.evaluate("d=>d.scrollWidth<=d.clientWidth+1")
        studio.locator("header .oc-accent").tap()
        expect(studio).to_have_count(0, timeout=15000)
        expect(page.locator(".video-reply-form input[name=parent_id]")).to_have_value(str(target_id))
        assert page.locator(".video-reply-form input[name=image]").evaluate(
            "el=>el.files[0].name.startsWith('orysa-cut.') && el.files[0].size>0")
        assert not posts
        browser.close()


if __name__ == "__main__":
    # Use a separate temporary database and two local synthetic devices.
    # Require real media flow before checking the other mobile surfaces.
    verify_call()
    with tempfile.TemporaryDirectory() as tmp:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp) / "test.db"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            test_lock_with_worker(server.server_port)
            if which("ffmpeg") and which("ffprobe"):
                verify_notes(server.server_port)
                test_video_gallery(server.server_port)
                print("Round video gallery: play, restore, jump and deletion verified")
            else:
                print("Round video media checks skipped: FFmpeg and ffprobe required")
            verify_page_routes(server.server_port)
            verify_composer_recording(server.server_port)
            verify_capture(server.server_port)
            mobile_aura(server)
            verify(server)
        finally:
            server.shutdown()
            server.server_close()
