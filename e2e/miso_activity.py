"""Run the real Maine Coon rig on a test clock with and without idle activity."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import LocalFiles, ROOT


SETUP = """async () => {
  const {mountMiso}=await import('/static/miso-3d.js');
  window.requestAnimationFrame=()=>0;
  document.body.innerHTML='<dialog open><section><button style="width:184px;height:148px"></button></section></dialog>';
  const el=tag=>document.createElement(tag);
  const dialog=document.querySelector('dialog'),home=dialog.firstElementChild;
  window.cat=mountMiso({dialog,home,portrait:home.firstElementChild,nap:el('button'),
    room:el('div'),hero:el('div'),tip:el('small'),reply:el('span'),url:x=>x,t:x=>x});
  cat.setActivity('window');
}"""


CHECK = """() => {
  const ok=(test,name)=>{if(!test)throw Error(name);};
  const {live,draw,accent}=probe;
  const {renderer,parts}=live;
  let paw=0,delta=0;
  const paint=renderer.render.bind(renderer);
  // Sample the animated shoulder before render restores all the joints.
  renderer.render=(scene,camera)=>{
    delta=parts[6].bone.quaternion.angleTo(parts[6].rest);
    paint(scene,camera);
  };
  let now;
  const zero=()=>Object.values(accent).every(v=>v===0);
  for(const kind of ['window','stroll','daydream','bowl','welcome','morning_groom',
    'groom','play_ball','sun_nap','dozing','night_sleep']){
    cat.setActivity(kind);now=performance.now();
    draw(now+1090);
    ok(!zero()&&Object.values(accent).every(Number.isFinite),kind);
    if(kind==='play_ball'||kind.endsWith('groom'))ok(delta>.03,'paw '+kind);
    if(kind==='night_sleep')ok(accent.lids>.15,'rest');
    ok(parts.every(({bone,rest})=>bone.quaternion.equals(rest)),'restored '+kind);
    draw(now+1190);
    probe.resetTime();
  }
  cat.setActivity('sleeping');cat.setSleep(true);
  ok(zero()&&document.querySelector('canvas').dataset.motion==='sleep','sleep overrides');
  cat.setSleep(false);cat.setActivity('play_ball');cat.fitting(true);
  ok(zero(),'fitting overrides');
  cat.fitting(false);cat.express('firefly');
  draw(performance.now()+800);paw=delta;
  ok(zero()&&paw>.25,'firefly reaches');
  cat.play(true);
  ok(zero(),'game overrides');
  cat.play(false);
  ok(renderer.getContext().getError()===0,'WebGL');
  cat.dispose();
  return {paw,states:12};
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page(reduced_motion="no-preference")
            src = (ROOT / "static/miso-3d.js").read_text().replace(
                "view.classList.add('live');", """view.classList.add('live');
                window.probe={live,accent,draw(s){last=s-60;render(s);},
                  resetTime(){for(const k of Object.keys(accent))accent[k]=0;}};""")
            page.route("**/static/miso-3d.js", lambda r: r.fulfill(body=src, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            page.wait_for_selector(".miso-view.live", state="attached", timeout=30000)
            print(page.evaluate(CHECK))
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
