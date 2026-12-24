"""Check all 144 outfit and hair combinations on each of the four starters using local WebGL."""
from functools import partial
from http.server import ThreadingHTTPServer
import os
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

from metaperson_hands import ROOT, SETUP, LocalFiles


CHECK = """async id=>{
  const check=(ok,msg)=>{if(!ok)throw Error(id+' '+msg);};
  const step=(dt=1/30)=>{
    actor.tick(dt,0,0,0);
    actor.root.updateMatrixWorld(true);
  };
  async function select(display,variant){
    const model=({15:'marta',16:'solomiia',17:'denys',25:'maksym'})[id];
    const paths=[],fetch=window.fetch;
    window.fetch=(url,options)=>{
      const path=new URL(url,location.href).pathname;
      if(path.endsWith('.glb'))paths.push(path);
      return fetch(url,options);
    };
    try{await player.select(document.body,id-1,display);}
    finally{window.fetch=fetch;}
    const required=['/static/models/'+model+(variant&1?'-closet':'')+'.glb'];
    if(variant&2)required.push('/static/models/'+model+'-hair.glb');
    check(paths.sort().join()===required.sort().join(),'unexpected GLB requests '+paths);
    check(actor.id===id&&actor.variant===variant,'load variant '+variant);
    check(document.querySelectorAll('canvas[data-renderer=rigged]').length===1,'duplicate canvas');
  }
  const roles={top:'topStyle',bottom:'bottomStyle',shoes:'shoeStyle'};
  const hair=n=>n.userData.style!=null||/^(haircut|Honey|Biscuit|Brown|Braids)/i.test(n.material.name);
  const layers={
    15:['haircut','haircut','Biscuit,Braids,Brown,Honey','haircut'],
    16:['Biscuit,Brown,Honey','haircut','Biscuit,Braids,Brown,Honey','haircut'],
    17:['haircut','haircut','Braids','haircut'],
    25:['haircut','haircut','haircut','haircut']
  };
  function inspect(draft){
    const {root,bones,variant}=actor;
    const visible=new Set(),active=[];
    root.traverseVisible(o=>{if(o.isMesh)visible.add(o);});
    root.traverse(o=>{
      if(!o.isMesh)return;
      const data=o.userData.orysaSlot?o.userData:o.parent.userData;
      const role=roles[data.orysaSlot];
      const style=hair(o);
      if(!role&&!style)return;
      const expected=style?draft.hairStyle:draft[role];
      const value=style?o.userData.style:data.orysaLook;
      const looks=style||role==='bottomStyle'?[0,1,2,3]:[0,1,2];
      if((variant&(style?2:1))!==0)check(looks.includes(value),'missing look on '+o.name);
      check(visible.has(o)===((value??0)===(expected??0)),'visibility '+o.name+' '+JSON.stringify(draft));
      if(visible.has(o)){
        check(o.material.visible&&o.geometry.attributes.position.count>0,'empty '+o.name);
        check(o.isSkinnedMesh&&o.skeleton.bones.every(b=>b===bones[b.name]),'wrong skeleton '+o.name);
        if(style)active.push(o);
      }
    });
    const names=active.map(o=>o.material.name).sort().join(',');
    check(names===layers[id][draft.hairStyle??0],'hair layers '+names);
    if(draft.hairStyle===3){
      const {geometry,material}=active[0];
      check(geometry.attributes.position.count===(id===16?37099:48345),'wrong fourth cut');
      check(material.map&&material.alphaTest>0&&material.side===2,'missing masked hair cards');
    }
    const parts={};
    for(const name of ['AvatarHead','AvatarBody','outfit_top','outfit_bottom','outfit_shoes']){
      const matches=[...visible].filter(o=>o.material.name===name);
      check(matches.length===1,'expected one '+name+', found '+matches.length);
      const o=matches[0];
      if(name!=='AvatarHead'&&(variant&1)){
        const slot=({outfit_bottom:'bottom',outfit_shoes:'shoes'})[name]||'top';
        const tag=o.userData.orysaSlot?o.userData:o.parent.userData;
        check(tag.orysaSlot===slot&&tag.orysaLook===(draft[roles[slot]]??0),'wrong '+name);
      }
      if(name==='outfit_bottom'&&draft.bottomStyle===3){
        check(o.geometry.attributes.position.count===10328,'wrong jeans');
        check(o.material.map&&o.material.normalMap,'missing denim texture');
      }
      parts[name]=o;
    }
    return {shoe:parts.outfit_shoes,head:parts.AvatarHead,active};
  }
  await select(undefined,3);
  inspect({});
  const {bones:b,root}=actor,unit=1000/root.scale.y,p=b.Hips.position.clone();
  const ids=new Set(),floors=[0,0,0],styles=[0,0,0,0],shoes=new Set();
  // Inspect every combination and move in the same Samba take while
  // swapping shoes. Sample skinned soles independently of the planner.
  for(let shoeStyle=0;shoeStyle<3;shoeStyle++){
    for(let topStyle=0;topStyle<3;topStyle++)for(let bottomStyle=0;bottomStyle<4;bottomStyle++)
      for(let hairStyle=0;hairStyle<4;hairStyle++){
        const draft={topStyle,bottomStyle,shoeStyle,hairStyle,motion:19,emotion:1};
        player.portrait(draft);
        const {shoe,head,active}=inspect(draft);
        styles[hairStyle]=active.length;
        shoes.add(shoe);
        const parts=[topStyle,bottomStyle,shoeStyle,hairStyle];
        ids.add(parts.join(''));
        for(let i=0;i<(ids.size===1?20:3);i++)step();
        check(head.morphTargetInfluences[head.morphTargetDictionary.mouthSmileLeft]>.54,'lost smile');
        let low=Infinity;
        const pos=shoe.geometry.attributes.position;
        for(let i=0;i<pos.count;i+=4){
          if(pos.getY(i)>.08)continue;
          shoe.getVertexPosition(i,p).applyMatrix4(shoe.matrixWorld);
          low=Math.min(low,p.y);
        }
        const gap=unit*Math.abs(low-root.position.y);
        check(gap<12,'sole '+shoeStyle+' at '+gap+' mm');
        floors[shoeStyle]=Math.max(gap,floors[shoeStyle]);
        if(parts.every(x=>x===shoeStyle)||(topStyle===2&&bottomStyle===3&&hairStyle===3))renderStarter();
      }
  }
  check(ids.size===144&&shoes.size===3,'incomplete permutations');
  // Switch gestures without disturbing the selected wardrobe or restarting
  // the rig. Exercise fingers, eyes and brows on the actively dressed body.
  const draft={topStyle:2,bottomStyle:3,shoeStyle:2,hairStyle:3};
  const signs=[],wrist=p.clone();
  for(const motion of [14,15,17,18]){
    b.RightHand.getWorldPosition(wrist);
    player.portrait({...draft,motion,emotion:5});
    step(0);
    check(wrist.distanceTo(b.RightHand.getWorldPosition(p))*unit<.5,'wrist jump '+motion);
    for(let i=0;i<43;i++)step();
    const {head}=inspect(draft);
    check(head.morphTargetInfluences[head.morphTargetDictionary.browDownLeft]>.72,'lost anger');
    signs.push(b.RightHandIndex1.quaternion.clone());
  }
  check(signs[0].angleTo(signs[1])>.45,'identical hand signs');
  player.portrait({});
  step(0);
  inspect({});
  // Visitor paths fetch only the packs needed for the stored selection.
  const visitors=[
    [{hairStyle:2},2],[{topStyle:2,bottomStyle:1,shoeStyle:2},1],
    [{hairStyle:3},2],[{bottomStyle:3},1],[draft,3],[{},0]
  ];
  for(const [display,variant] of visitors){
    await select(display,variant);
    player.portrait(display);step();
    inspect(display);
  }
  return {id,combinations:ids.size,hairMeshes:styles,maxSoleGapMm:floors};
}"""


def main():
    handler = partial(LocalFiles, directory=ROOT)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            source = (ROOT / "static/portrait-player.js").read_text().replace(
                "scene.add(actor.root);", """window.actor=actor;scene.add(actor.root);
                window.renderStarter=()=>{
                  renderer.render(scene,camera);
                  if(context.getError()!==context.NO_ERROR)throw Error('WebGL draw failed');
                };""")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(
                body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            for character in (15, 16, 17, 25):
                print(page.evaluate(CHECK, character), flush=True)
            page.evaluate("player.dispose()")
            assert not errors, errors
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
