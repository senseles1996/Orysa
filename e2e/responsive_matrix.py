"""Disposable Orysa mobile screenshots and layout measurements."""
from pathlib import Path
from shutil import which
import argparse
import tempfile, threading, json, sqlite3
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from chat_flow import Client, social_app
from mobile_bounds import BOUNDS

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("output",type=Path)
parser.add_argument("--engine",choices=("chromium","webkit"),default="chromium")
args=parser.parse_args()
OUT=args.output.resolve()
OUT.mkdir(parents=True, exist_ok=True)
ENGINE=args.engine
DEVICES=(
    [("iPhone13",390,844),("iPhone16",393,852),("iPhoneCompact",375,667),("iPhoneLarge",440,956),("Compact320",320,640),("Landscape",844,390)]
    if ENGINE=="webkit" else
    [("iPhone13",390,844),("iPhone16",393,852),("Android360",360,800),("Android412",412,915),("Compact320",320,640),("Landscape",844,390)]
)
LABELS={"iPhone13":"iPhone 13","iPhone16":"iPhone 16","iPhoneCompact":"iPhone compact","iPhoneLarge":"iPhone large","Android360":"Android compact","Android412":"Android large"}
SCREENS=[("Feed","/"),("Inbox","/messages"),("Chat","/messages/lilia_demo"),("Calls","/calls"),("Profile","/profile/orysa_demo"),("Editor","/video-editor"),("Room","/me?tab=world&room=aura")]
def register(port, username, name):
    c=Client(port)
    assert c.request("POST","/register",data={"username":username,"display_name":name,"password":"temporary123","date_of_birth":"1990-01-01","rules_accepted":"1","starter_look":"ocean"})[0]==303
    return c

def test():
    results=[]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        server=social_app.make_server("127.0.0.1",0,str(Path(tmp)/"demo.db"),upload_dir=str(Path(tmp)/"uploads"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            base=f"http://127.0.0.1:{server.server_port}"
            me=register(server.server_port,"orysa_demo","Андрій")
            peer=register(server.server_port,"lilia_demo","Лілія")
            # Exercise the same public catalogue portrait used by chats and calls.
            with sqlite3.connect(str(Path(tmp)/"demo.db")) as db:
                for username, model in (("lilia_demo",15),("orysa_demo",16)):
                    settings=dict(social_app.model_studio.DEFAULT, active=1, model=model)
                    db.execute("INSERT INTO profile_models(user_id,settings,revision) "
                               "SELECT id,?,1 FROM users WHERE username=? "
                               "ON CONFLICT(user_id) DO UPDATE SET settings=excluded.settings,"
                               "revision=profile_models.revision+1",(json.dumps(settings),username))
            for c,path,msg in ((peer,"/messages/orysa_demo","Привіт! Як твій день?"),(me,"/messages/lilia_demo","Чудово! Давай сьогодні разом подивимося відео."),(peer,"/messages/orysa_demo","З радістю 💜")):
                status,_,raw=c.post_json(path,{"body":msg})
                assert status==201, raw
                if c is me:
                    message_id=json.loads(raw)["id"]
            assert peer.post_json(f"/messages/orysa_demo/{message_id}/react", {"emoji":"❤️"})[0]==200
            for client, target in ((me,"lilia_demo"),(peer,"orysa_demo")):
                assert client.post_json(f"/users/{target}/follow",{})[0]==200
            status,_,raw=peer.post_json("/calls",{"to":"orysa_demo","mode":"audio"})
            assert status==201,raw
            assert me.post_json(f'/calls/{json.loads(raw)["id"]}/decline',{})[0]==200
            assert peer.post_json("/posts",{"body":"Маленькі моменти, які роблять день особливим 💜"})[0]==201
            assert me.post_json("/posts",{"body":"Відкриваю новий світ Orysa."})[0]==201
            photo=Path("static/sofia-feed.webp")
            if photo.is_file():
                status,_,b=peer.post_multipart("/posts",{"body":"Натхнення сьогодні"},file_field="image",filename="sofia.webp",file_bytes=photo.read_bytes(),file_type="image/webp")
                assert status == 201, b
            # All screenshots must start with the same read state.
            assert me.request("GET","/messages/lilia_demo")[0] == 200
            browser=(p.webkit.launch() if ENGINE=="webkit" else
                p.chromium.launch(executable_path=which("google-chrome") or which("chromium"),args=["--no-sandbox","--disable-webgl"]))
            for dev,w,h in DEVICES:
                options={"locale":"uk-UA","color_scheme":"dark","is_mobile":True,"has_touch":True,
                         "viewport":{"width":w,"height":h},"device_scale_factor":3,
                         "reduced_motion":"reduce","service_workers":"block"}
                if ENGINE=="webkit":
                    options["user_agent"]=p.devices["iPhone 13"]["user_agent"]
                page=browser.new_page(**options)
                page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
                page.context.add_cookies([{"name":k,"value":v,"url":base} for k,v in me.cookies.items()]+[{"name":"orysa_theme","value":"dark","url":base}])
                page.set_default_timeout(6000)
                page.set_default_navigation_timeout(30000)
                for screen,path in SCREENS:
                    response=page.goto(base+path,wait_until="domcontentloaded")
                    page.evaluate("document.fonts.ready")
                    page.wait_for_timeout(250)
                    if screen=="Calls":
                        # WebKit can take a frame to relayout the hydrated history.
                        page.wait_for_function("""() => {
                            const el = document.querySelector('.call-person-link .chat-face');
                            const r = el?.getBoundingClientRect();
                            return el?.classList.contains('face-ready') && r.width>=44 && r.height>=44
                                && Math.abs(r.width-r.height)<=1;
                        }""",timeout=10000)
                    if screen=="Room":
                        page.locator(".miso-floor").wait_for(state="visible")
                        assert "room=aura" not in page.url
                        assert not page.locator(".aura-choice,.aura-inspect,.aura-detail").count()
                    if screen=="Profile":
                        page.locator("#world-room.pm-active .pm-set").wait_for(state="visible",timeout=15000)
                    if screen=="Chat":
                        page.locator(".message-form textarea[name=body]").fill("Зустрінемось увечері?")
                        page.locator(".message-form textarea[name=body]").blur()
                    result=page.evaluate(BOUNDS)
                    if screen=="Profile" and h>w:
                        handle=page.locator(".loft-idbar .loft-idcopy .muted").first
                        if not handle.count() or handle.evaluate("e=>getComputedStyle(e).whiteSpace!=='nowrap'"):
                            result["problems"].append("profile handle is allowed to wrap")
                    if screen=="Editor":
                        heights=page.locator(".studio-ready .composer-media :is(.file-btn,[data-record-video]), .studio-ready .studio-launch > .btn:not(.studio-resume,[hidden])").evaluate_all(
                            "els => els.filter(e => e.getClientRects().length).map(e => Math.round(e.getBoundingClientRect().height))")
                        if len(heights)!=4 or max(heights)-min(heights)>2:
                            result["problems"].append(["uneven editor tool heights",heights])
                    result.update(engine=ENGINE,device=dev,screen=screen,status=response.status,width=w,height=h,actual_path=page.url.removeprefix(base),layout=page.evaluate("({innerWidth,innerHeight,scrollWidth:document.documentElement.scrollWidth,visualWidth:visualViewport.width})"))
                    if response.status != 200 or "/login" in page.url:
                        result["problems"].append("route unavailable")
                    if result["layout"]["innerWidth"] != w:
                        result["problems"].append("viewport does not match device width")
                    results.append(result)
                    if dev not in ("Compact320","Landscape") and screen not in ("Calls","Chat"):
                        page.screenshot(path=OUT/f"{screen}-{dev}.png",animations="disabled",caret="hide",timeout=30000)
                    if screen=="Calls":
                        face=page.locator(".call-person-link .chat-face").first
                        if not face.count() or face.evaluate("""e=>{
                            const row=e.closest('.call-history-row');
                            const r=e.getBoundingClientRect();
                            return !row || getComputedStyle(row).contentVisibility==='auto' ||
                                Math.abs(r.width-r.height)>1 || r.width<44 || r.height<44;
                        }"""):
                            result["problems"].append("deferred, missing or non-circular call portrait")
                        else:
                            page.wait_for_function("e => e.classList.contains('face-ready') && e.querySelector('img')?.naturalWidth>0",
                                                   arg=face.element_handle(),timeout=10000)
                            if not face.evaluate("e=>getComputedStyle(e.querySelector('img')).opacity==='1'"):
                                result["problems"].append("call portrait image is hidden")
                        if dev not in ("Compact320","Landscape"):
                            page.screenshot(path=OUT/f"Calls-{dev}.png",animations="disabled",caret="hide",timeout=30000)
                    if screen=="Chat":
                        row=page.locator(f"#msg-{message_id}")
                        face=row.locator(".reaction-chip .chat-face[data-side=peer]")
                        if not face.count():
                            result["problems"].append("missing reaction portrait")
                        else:
                            page.wait_for_function("e => e.classList.contains('face-ready') && e.querySelector('img')?.naturalWidth>0",
                                                   arg=face.element_handle(),timeout=10000)
                        if dev not in ("Compact320","Landscape"):
                            page.screenshot(path=OUT/f"Chat-{dev}.png",animations="disabled",caret="hide",timeout=30000)
                        row.locator(".bubble > p").tap()
                        page.locator("dialog.dm-popover[open]").wait_for(state="visible")
                        locked=row.evaluate("""r=>{
                            const e=new Event('touchmove',{bubbles:true,cancelable:true});
                            Object.defineProperty(e,'touches',{value:[{},{}]});
                            r.dispatchEvent(e);return e.defaultPrevented;
                        }""")
                        if not locked:
                            result["problems"].append("second touch moves behind reaction menu")
                        if dev not in ("Compact320","Landscape"):
                            page.screenshot(path=OUT/f"ChatMenu-{dev}.png",animations="disabled",caret="hide",timeout=30000)
                        page.keyboard.press("Escape")
                        page.locator("dialog.dm-popover[open]").wait_for(state="hidden")
                    if screen=="Feed":
                        media=page.locator("main > article.post > img.post-image").first
                        if media.count():
                            fit=media.evaluate("e => getComputedStyle(e).objectFit")
                            if fit!="cover":
                                result["problems"].append(["feed photo can show letterboxing",fit])
                        actions=page.locator("main article.post .post-actions").first
                        for cls in ("reaction-menu","share-menu"):
                            actions.scroll_into_view_if_needed()
                            actions.locator(f"> .{cls} > summary").tap()
                            panel=actions.locator(f"> .{cls} > div")
                            panel.wait_for(state="visible")
                            page.wait_for_function("el => el.style.top !== '' && el.style.maxHeight !== ''",
                                                   arg=panel.element_handle())
                            measure="""e => {
                                const r=e.getBoundingClientRect(), v=visualViewport;
                                const bar=document.querySelector('.topbar').getBoundingClientRect();
                                const dock=document.querySelector('.bottom-nav').getBoundingClientRect();
                                const top=Math.max(v?.offsetTop||0,bar.bottom);
                                const end=v?v.offsetTop+v.height:innerHeight;
                                const bottom=dock.height && dock.top>=top && dock.top<end?dock.top:end;
                                return {x:r.left,y:r.top,w:r.width,h:r.height,top,bottom,
                                    fits:r.width>0 && r.height>0 && r.left>=-1 && r.right<=innerWidth+1
                                        && r.top>=top-1 && r.bottom<=bottom+1};
                            }"""
                            # Menus reposition on the next animation frame after scroll/resize.
                            # Poll the same strict bounds rather than weakening the pixel tolerance.
                            try:
                                page.wait_for_function(f"e => ({measure})(e).fits",
                                                       arg=panel.element_handle(),timeout=1500)
                            except PlaywrightTimeout:
                                pass
                            bounds=panel.evaluate(measure)
                            if not bounds["fits"]:
                                result["problems"].append([f"{cls} outside viewport",bounds])
                            if cls=="share-menu" and dev not in ("Compact320","Landscape"):
                                page.screenshot(path=OUT/f"FeedMenu-{dev}.png",animations="disabled",caret="hide",timeout=30000)
                            page.keyboard.press("Escape")
                            panel.wait_for(state="hidden")
                    print(dev,screen,"status",response.status,"problems",result["problems"][:5],flush=True)
                page.goto(base+"/messages/lilia_demo",wait_until="domcontentloaded")
                field=page.locator(".message-form textarea[name=body]")
                field.fill("Перевірка клавіатури")
                page.set_viewport_size({"width":w,"height":max(300,h-300)})
                page.wait_for_timeout(250)
                bb=field.bounding_box()
                short_problems=page.evaluate(BOUNDS)["problems"]
                if not bb or bb["y"] < -1 or bb["y"] + bb["height"] > max(300,h-300)+1:
                    short_problems.append("composer outside shortened viewport")
                print(dev,"short chat field",bb,flush=True)
                results.append({"engine":ENGINE,"device":dev,"screen":"Chat-short-viewport","width":w,"height":max(300,h-300),"field":bb,"problems":short_problems})
                page.close()
            browser.close()
        finally:
            server.shutdown(); server.server_close()
    (OUT/"measurements.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    fontdir=Path("/usr/share/fonts/truetype/dejavu")
    bold=ImageFont.truetype(str(fontdir/"DejaVuSans-Bold.ttf"),52)
    regular=ImageFont.truetype(str(fontdir/"DejaVuSans.ttf"),32)
    for screen in [screen for screen,_ in SCREENS]+["FeedMenu","ChatMenu"]:
        sheet=Image.new("RGB",(3840,2160),"#11131a")
        draw=ImageDraw.Draw(sheet)
        title={"Feed":"Feed","Inbox":"Messages","Chat":"Conversation","Profile":"Profile","Editor":"Video editor","Room":"My World","FeedMenu":"Post sharing","Calls":"Call history","ChatMenu":"Message actions"}[screen]
        draw.text((100,45),f"Orysa  /  {title}",font=bold,fill="#f5f6fa")
        draw.text((100,111),f"Local fixture accounts • {ENGINE.capitalize()} viewport emulation • same application code",font=regular,fill="#a9b1c1")
        for i,(dev,w,h) in enumerate(DEVICES[:4]):
            image=Image.open(OUT/f"{screen}-{dev}.png").convert("RGB")
            image.thumbnail((840,1810),Image.Resampling.LANCZOS)
            cx=480+960*i
            name=LABELS[dev]
            draw.text((cx,185),f"{name}  ·  {w} × {h}",font=regular,anchor="mt",fill="#e1e4ec")
            sheet.paste(image,(cx-image.width//2,240))
        sheet.save(OUT/f"Orysa-{screen}-4K.png",optimize=True)
    failed=[r for r in results if r["problems"]]
    print(f"{len(results)} layout checks; {len(failed)} with flagged problems.")
    if failed:
        raise SystemExit(1)
if __name__=="__main__": test()
