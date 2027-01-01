"""Local mobile-browser checks of sound preference, motion gate and SW cache."""
from pathlib import Path
from shutil import which
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from chat_flow import register, social_app


def check(browser, port):
    base = f"http://127.0.0.1:{port}"
    user = register(port, "foundations_owner")
    context = browser.new_context(locale="uk-UA", viewport={"width":390,"height":844}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    context.add_cookies([{"name": k, "value": v, "url": base} for k,v in user.cookies.items()])
    page.add_init_script("""(() => {
      window.playedCues=0;
      const OriginalAudio=window.Audio;
      window.Audio=function(url) {
        const el=new OriginalAudio(url);
        if (['/static/orysa-message.mp3','/static/orysa-send.mp3','/static/orysa-confirm.mp3'].includes(url)) {
          el.play=()=>{window.playedCues++;return Promise.resolve()};
        }
        return el;
      };
      window.haptics=0;
      Object.defineProperty(navigator,'vibrate',{value:()=>{window.haptics++;return true},configurable:true});
    })();""")
    page.goto(base+"/settings")
    page.locator("#sound-identity > summary").click()
    opt=page.locator("[data-orysa-message-sound]")
    expect(opt).not_to_be_checked()
    page.evaluate("orysaSound.message()")
    assert page.evaluate("playedCues")==0
    opt.check()
    page.locator('[data-orysa-sound-preview="message"]').click()
    assert page.evaluate("playedCues")==1
    page.evaluate("orysaSound.stop()")
    page.evaluate("orysaSound.message()")
    assert page.evaluate("playedCues")==1 # coalesces recent cue
    page.reload()
    if page.locator("#sound-identity").get_attribute("open") is None:
        page.locator("#sound-identity > summary").click()
    expect(opt).to_be_checked()
    page.evaluate("orysaSound.message()")
    assert page.evaluate("playedCues")==1
    page.evaluate("""() => {
      orysaSound.stop(); window.savedRingtone=window.orysaRingtone; window.orysaRingtone={active:true};
      orysaSound.message(true);
    }""")
    assert page.evaluate("playedCues")==1
    opt.uncheck()
    assert page.evaluate("localStorage.getItem('orysa-message-sound')")== "0"
    send = page.locator("[data-orysa-send-sound]")
    confirm = page.locator("[data-orysa-system-sound]")
    expect(send).not_to_be_checked()
    expect(confirm).not_to_be_checked()
    page.evaluate("window.orysaRingtone=window.savedRingtone; orysaSound.sent(); orysaSound.confirm()")
    assert page.evaluate("playedCues")==1
    send.check()
    page.locator('[data-orysa-sound-preview="send"]').click()
    assert page.evaluate("playedCues")==2
    confirm.check()
    page.locator('[data-orysa-sound-preview="system"]').click()
    assert page.evaluate("playedCues")==3
    page.evaluate("orysaSound.stop()")
    page.evaluate("document.documentElement.dataset.fluid='lively'")
    assert page.evaluate("orysaFluidStill() && orysaCueTime(150)===0")
    assert page.evaluate("orysaHaptic('reaction')===false && haptics===0")
    page.emulate_media(reduced_motion="no-preference")
    page.evaluate("document.documentElement.dataset.fluid='fluid'")
    assert page.evaluate("orysaMotion.duration.tab===240 && orysaHaptic('reaction') && haptics===1 && orysaHaptic('hold')===false && haptics===1")
    page.goto(base+"/static/manifest.json")
    page.evaluate("""async () => {
      await navigator.serviceWorker.register('/sw.js');
      await navigator.serviceWorker.ready;
      if (!navigator.serviceWorker.controller) await new Promise(resolve =>
        navigator.serviceWorker.addEventListener('controllerchange', resolve, {once:true}));
    }""")
    version=social_app.static_version()
    asset="/static/orysa-infinity.svg?v="+version
    page.evaluate("async path => { const res=await fetch(path); if(!res.ok)throw Error(res.status); await res.text(); }",asset)
    page.wait_for_function("async path => !!(await caches.match(path))",arg=asset)
    page.evaluate("""async path => {
      for(const url of ['/settings','/static/orysa-message.mp3','/static/orysa-infinity.svg?personal=1',path+'x'])
         await (await fetch(url)).arrayBuffer();
    }""",asset)
    assert page.evaluate("""async path => {
      for(const url of ['/settings','/static/orysa-message.mp3','/static/orysa-infinity.svg?personal=1',path+'x'])
         if(await caches.match(url))return false;
      return true;
    }""",asset)
    assert not errors, errors
    context.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = social_app.make_server("127.0.0.1", 0, str(Path(tmp)/"test.db"))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            browser=pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
            check(browser,server.server_port)
            browser.close()
        finally:
            server.shutdown()
            server.server_close()
