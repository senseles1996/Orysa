"""Real touch gestures on the local arena assets. No accounts, server or database."""
from math import pi, sin
import os
from pathlib import Path
from shutil import which
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import chat_penalty


def exercise(browser, width, height, video=0):
    page = browser.new_page(viewport=dict(width=width, height=height + video),
                            is_mobile=True, has_touch=True,
                            reduced_motion="reduce" if video else "no-preference")
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_content(f"""<meta name="viewport" content="width=device-width,initial-scale=1">
      <body style="margin:0;background:#0a1223" class="direct-chat">
      <dialog open class="arena-room {'arena-with-video' if video else ''}"
        style="padding:0;display:block"><div style="height:{video}px"></div></dialog>""")
    for asset in ("chat-arena", "chat-penalty"):
        page.add_style_tag(path=ROOT/"static"/f"{asset}.css")
    page.evaluate("window.OrysaBoards={}")
    for asset in ("chat-table", "chat-penalty"):
        page.add_script_tag(path=ROOT/"static"/f"{asset}.js")
    touch = page.context.new_cdp_session(page)
    pitch = page.locator(".op-pitch")
    confirm = page.locator(".op-confirm")

    def render(player=0, state=None):
        data = chat_penalty.view("penalty", state or chat_penalty.new("penalty"), player)
        page.evaluate("""s=>{
          const host=document.querySelector('dialog');
          host.querySelector('.arena-stage')?.remove();
          const stage=document.createElement('div');
          stage.className='arena-stage';stage.style.height=s.height+'px';
          host.append(stage);
          window.moves=[];window.phases=[];window.effects=[];
          stage.setFlight=flag=>phases.push(flag);
          stage.sound=(name,volume)=>effects.push([name,volume]);
          s.id=window.gameId=(window.gameId||0)+1;
          OrysaBoards.penalty(stage,s,choice=>moves.push(choice),uk=>uk);
        }""", dict(me=player, board=data, game="penalty", height=height))
        assert page.locator(".arena-stage").evaluate("""s=>s.scrollWidth<=s.clientWidth+1 &&
          s.scrollHeight<=s.clientHeight+1 && [...s.querySelectorAll('button:not([hidden])')].every(b=>
          b.getBoundingClientRect().bottom<=innerHeight+1)""")
        assert pitch.bounding_box()["height"] > 160

    def capture(tag):
        if os.environ.get("PENALTY_SHOTS"):
            page.locator(".arena-stage").screenshot(
                path=Path(os.environ["PENALTY_SHOTS"])/f"penalty-{tag}-{width}.png")

    def swipe(bend=0, duration=.25, target=(.69,.37), start=(.50,.80), cancel=False):
        rect = pitch.bounding_box()
        now = time.time()
        for i in range(11):
            t = i/10
            x = rect["x"] + rect["width"]*(start[0]+(target[0]-start[0])*t+bend*sin(pi*t))
            y = rect["y"] + rect["height"]*(start[1]+(target[1]-start[1])*t)
            touch.send("Input.dispatchTouchEvent", dict(type="touchMove" if i else "touchStart",
                       touchPoints=[dict(x=x, y=y, id=1)], timestamp=now+t*duration))
        # End on the real timeline. A synthetic release in the future can
        # suppress the following native confirmation tap in Chromium.
        time.sleep(max(0,now+duration-time.time()))
        touch.send("Input.dispatchTouchEvent", dict(type="touchCancel" if cancel else "touchEnd",
                   touchPoints=[], timestamp=now+duration))
        return page.evaluate("moves")

    render()
    capture("strike")
    assert not swipe(target=(.50,.75))
    assert not swipe(cancel=True)
    fast, = swipe(duration=.15)
    assert fast.get("spin", 0) == 0
    render()
    slow, = swipe(duration=.85)
    assert fast["power"] > slow["power"], (fast, slow)
    render()
    short, = swipe(duration=.85, target=(.51,.52))
    assert short["power"] < slow["power"], (short, slow)
    render()
    right, = swipe(bend=-.12)
    render()
    left, = swipe(bend=.12)
    assert right["spin"] > 0 > left["spin"], (right, left)

    # A tap remains an unsubmitted draft. Committing without spin is compatible
    # with the original protocol, and keyboard users can also apply curl.
    render()
    pitch.tap(position=dict(x=55,y=78))
    assert not page.evaluate("moves")
    confirm.tap()
    assert set(page.evaluate("moves[0]")) == {"x","y","power"}
    # Touch-only spin can be adjusted independently from power and aim.
    for sign, side in ((1,"right"),(-1,"left")):
        render()
        page.locator(".op-curl-"+side).tap()
        page.locator(".op-curl-reset").tap()
        page.locator(".op-curl-"+side).tap()
        page.locator(".op-curl-"+side).tap()
        slider=page.locator(".op-slider")
        slider.tap(position=dict(x=slider.bounding_box()["width"]*.66,y=20))
        rect=pitch.bounding_box()
        pitch.tap(position=dict(x=rect["width"]*.68,y=rect["height"]*.41))
        assert not page.evaluate("moves")
        confirm.tap()
        choice, = page.evaluate("moves")
        assert choice["spin"]==sign*40 and choice["power"]>55 and choice["x"]>65,choice
    render()
    pitch.press("PageUp")
    pitch.press("Enter")
    assert page.evaluate("moves[0].spin")==10

    state = chat_penalty.new("penalty")
    chat_penalty.move("penalty", state, 0, right)
    render(0, state)
    assert confirm.is_hidden()
    assert not swipe()
    render(1, state)
    assert not swipe(start=(.5,.42), target=(.72,.31))
    capture("keeper")
    confirm.tap()
    page.wait_for_function("moves.length > 0", timeout=1500)
    page.wait_for_timeout(350)  # The synthetic click must not send another dive.
    dive, = page.evaluate("moves")
    assert set(dive)=={"x","y"} and dive["x"]>65
    render(1, state)
    assert not swipe(start=(.5,.43), target=(.77,.3), duration=.13, cancel=True)
    flick, = swipe(start=(.5,.43), target=(.77,.3), duration=.13)
    assert set(flick)=={"x","y"} and flick["x"]>65
    chat_penalty.move("penalty", state, 1, dive)
    render(0, state)
    if video:
        assert not page.evaluate("phases.length")
    else:
        assert page.evaluate("phases[0]")
        assert not page.locator(".op-in,.op-out").count()
    page.wait_for_timeout(850)
    capture("flight")
    if not video:
        page.wait_for_function("phases.length === 2")
        assert page.evaluate("phases")==[True,False]
        assert page.locator(".op-in,.op-out").count()==1
        expected=state["last"]["result"]
        sounds=page.evaluate("effects")
        assert [s[0] for s in sounds]==["strike","bump" if expected=="save" else expected],sounds
        assert all(0 < s[1] <= 1 for s in sounds)
    # Old saved replays have no spin or acceleration.
    del state["last"]["ax"], state["last"]["spin"]
    render(1, state)
    capture("manual")
    page.locator(".op-replay").tap()
    page.wait_for_timeout(120)
    assert not errors, errors
    page.close()
    print(width, height, "power", slow["power"], fast["power"], "spin", left["spin"], right["spin"])


if __name__ == "__main__":
    with sync_playwright() as pw:
        chromium = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                      args=["--disable-webgl"])
        for size in ((320,300,125),(390,700,0),(690,230,0)):
            exercise(chromium,*size)
        chromium.close()
