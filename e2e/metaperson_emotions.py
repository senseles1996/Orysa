"""Exercise the face controller on the actual WebGL rigs, without recording."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async id=>{
  await player.select(document.body,id-1);
  const {root,bones}=actor;
  const parts={};
  root.traverse(o=>{if(o.morphTargetInfluences)parts[o.material.name]=o;});
  const face=parts.AvatarHead,lashes=parts.AvatarEyelashes,teeth=parts.AvatarTeethLower;
  const check=(ok,what)=>{if(!ok)throw Error(id+' '+what);};
  const set=(motion,emotion)=>actor.portrait({motion,emotion});
  const step=(dt=1/60,frozen=false)=>actor.tick(dt,0,0,0,frozen);
  const read=(name,mesh=face)=>mesh.morphTargetInfluences[mesh.morphTargetDictionary[name]];
  const pose=()=>face.morphTargetInfluences.slice();
  const gap=(p,q)=>Math.max(...p.map((x,i)=>Math.abs(x-q[i])));
  const blink=()=>[read('eyeBlinkLeft'),read('eyeBlinkRight')];
  const signatures=[];
  for(let n=0;n<=20;n++){
    set(2,n);step(0);
    const p=pose();
    check(p.every(v=>v>=0&&v<=1),'range '+n);
    signatures.forEach((prev,j)=>check(gap(prev,p)>.18,'duplicate '+n+' and '+j));
    signatures.push(p);
    step(0);
    check(gap(p,pose())<1e-6,'static drift '+n);
    if(n===7)check(Math.max(...blink())>.96&&Math.min(...blink())<.04,'static wink');
    if(n===3)check(read('eyeWideLeft')>.53&&read('jawOpen')>.23,'surprise');
    if(n===5)check(read('browDownLeft')>.78&&read('mouthSmileLeft')<.01,'anger');
    if(n===11)check(read('mouthSmileLeft')>.74&&read('eyeWideRight')>.28,'delight');
    if(n===12)check(read('eyeLookDownLeft')>.25&&read('browInnerUp')>.77,'sadness');
    if(n===13)check(read('eyeWideRight')>.77&&read('jawOpen')>.17&&read('jawOpen')<.26,'fear');
    if(n===14)check(Math.abs(read('browOuterUpLeft')-read('browOuterUpRight'))>.5,'curiosity');
    if(n===15)check(read('mouthDimpleRight')>.45&&read('mouthSmileLeft')>.31,'pride');
    if(n===16)check(read('mouthSmileLeft')>.31&&read('eyeLookDownRight')>.25,'shyness');
    if(n===17)check(Math.min(...blink())>.72,'relief');
    if(n===18)check(read('eyeLookUpLeft')>.21&&read('eyeLookOutLeft')+read('eyeLookInLeft')>.35,'thought');
    if(n===19)check(Math.min(...blink())>.37&&read('jawOpen')>.13&&read('jawOpen')<.21,'fatigue');
    if(n===20)check(read('mouthSmileLeft')>.4&&read('browInnerUp')>.47,'tenderness');
  }
  set(19,0);step(0);
  const hips=bones.Hips.quaternion.clone();
  let maxGap=0,travel=0,blinks=0,wink=0,opened=0;
  for(let n=1;n<=20;n++){
    const before=pose();
    set(19,n);step(0);
    maxGap=Math.max(maxGap,gap(before,pose()));
    const living=[];
    for(let i=0;i<54;i++){
      step();
      const p=pose(),lids=blink();
      check(p.every(v=>v>=0&&v<=1),'animated range '+n);
      check(Math.abs(read('jawOpen')-read('jawOpen',teeth))<.001,'teeth');
      for(const side of ['Left','Right']){
        const k='eyeBlink'+side;
        check(Math.abs(read(k)-read(k,lashes))<.001,'lash '+side);
        for(const key of ['eyeLookDown','eyeLookUp','eyeLookIn','eyeLookOut']){
          check(Math.abs(read(key+side)-read(key+side,lashes))<.001,key+' lash '+side);
        }
      }
      if(Math.min(...lids)>.9)blinks++;
      if(n===7){
        if(Math.max(...lids)>.93&&Math.min(...lids)<.07)wink++;
        if(i>48&&Math.max(...lids)<.1)opened++;
      }
      travel=Math.max(travel,hips.angleTo(bones.Hips.quaternion));
      if(i>=30)living.push(p);
    }
    check(living.some(p=>gap(p,living[0])>.004),'motionless '+n);
  }
  check(maxGap<.002,'switch '+maxGap);
  check(travel>.18,'body motion stopped');
  check(wink>4&&opened>0&&blinks>=2,'blink '+[wink,opened,blinks]);
  set(18,5);
  const jaw=[];
  for(let i=0;i<172;i++){
    step();
    if(i<36)continue;
    check(read('browDownLeft')>.72,'expression lost while talking');
    jaw.push(read('jawOpen'));
  }
  const speech=Math.max(...jaw)-Math.min(...jaw);
  check(speech>.1,'speech '+speech);
  set(18,7);step(0,true);
  check(Math.max(...blink())>.96&&Math.min(...blink())<.04,'reduced motion');
  set(18,0);step(0,true);
  check(read('browDownLeft')<.25&&Math.max(...blink())<.1,'auto did not recover');
  return {id,poses:signatures.length-1,maxGap,blinks,wink,speech};
}"""


def main():
    ids = list(map(int, sys.argv[1:])) or (15, 16, 17, 18, 19, 22, 23, 24, 25, 26, 27)
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page()
            source = (ROOT / "static/portrait-player.js").read_text().replace(
                "scene.add(actor.root);", "window.actor=actor;scene.add(actor.root);")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(
                body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for character in ids:
                print(page.evaluate(CHECK, character), flush=True)
            page.evaluate("player.dispose()")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
