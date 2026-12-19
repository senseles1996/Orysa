"""Check rest-space jacket cuts and body-fitting morph endpoints on real GLBs."""
from os import environ
from pathlib import Path
from shutil import which
from threading import Thread
from playwright.sync_api import sync_playwright
import wardrobe_body_fit as fit

def main():
    server=fit.ThreadingHTTPServer(("127.0.0.1",0),fit.Fixture)
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=environ.get("CHROME_PATH") or which("chromium"),
                args=["--no-sandbox"]+ (["--enable-unsafe-swiftshader","--use-angle=swiftshader"]
                if environ.get("ORYSA_WEBGL") else ["--disable-webgl"]))
            page=browser.new_page(viewport={"width":390,"height":650},reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/fit")
            page.evaluate("async () => {await mount()}")
            page.evaluate("""() => {
              window.jacketMesh=()=>view.group.children.find(p=>p.userData.file==='top-jacket')
                .getObjectByProperty('isSkinnedMesh',true);
              window.jacketSnapshot=()=>{
                const g=jacketMesh().geometry, p=g.attributes.position;
                const decoded=a=>Array.from({length:a.count},(_,i)=>[a.getX(i),a.getY(i),a.getZ(i)]);
                return {points:decoded(p),normals:Array.from(g.attributes.normal.array),
                  morphs:g.morphAttributes.position.map(decoded),
                  influences:jacketMesh().morphTargetInfluences.slice()};
              };
              window.checkCuffs=()=>{
                const mesh=jacketMesh(), g=mesh.geometry, original=g.userData.originalJacket.position;
                const p=g.attributes.position, skin=g.attributes.skinIndex, weights=g.attributes.skinWeight;
                const report={changed:0, outside:0, radialError:0, maxShift:0, left:0, right:0};
                for(const side of ['l','r']){
                  const elbow=mesh.skeleton.bones.findIndex(b=>b.name==='lowerarm_'+side);
                  const wrist=mesh.skeleton.bones.findIndex(b=>b.name==='hand_'+side);
                  const inverse=mesh.bindMatrix.clone().invert(), vec=view.group.position.clone();
                  const joint=i=>vec.clone().setFromMatrixPosition(mesh.skeleton.boneInverses[i].clone().invert()).applyMatrix4(inverse);
                  const at=joint(wrist), axis=at.clone().sub(joint(elbow)).normalize();
                  let oldEnd=-Infinity,newEnd=-Infinity;
                  for(let i=0;i<p.count;i++){
                    if((side==='l')!==(original[i*3]>0))continue;
                    let influence=0;
                    for(let k=0;k<4;k++)if([elbow,wrist].includes(skin.getComponent(i,k)))influence+=weights.getComponent(i,k);
                    const before=vec.clone().fromArray(original,i*3);
                    const after=vec.clone().fromBufferAttribute(p,i);
                    const delta=after.clone().sub(before), shift=-delta.dot(axis);
                    if(influence>0.5){
                      oldEnd=Math.max(oldEnd,before.clone().sub(at).dot(axis));
                      newEnd=Math.max(newEnd,after.clone().sub(at).dot(axis));
                    }
                    if(delta.length()>1e-6){
                      report.changed++;
                      if(influence<=0) report.outside++;
                      report.radialError=Math.max(report.radialError,
                        delta.clone().addScaledVector(axis,shift).length());
                      report.maxShift=Math.max(report.maxShift,shift);
                    }
                  }
                  report[side==='l'?'left':'right']=oldEnd-newEnd;
                }
                return report;
              };
              window.checkCut=style=>{
                const smooth=(v,a,b)=>{const t=Math.max(0,Math.min(1,(v-a)/(b-a)));return t*t*(3-2*t)};
                const cut=([x,y,z])=>{
                  if(style==='jacket')return [x,y,z];
                  const hem=(1-smooth(y,.81,1.11))*(1-smooth(Math.abs(x),.2,.31));
                  const trench=style==='sofia_trench';
                  const flare=1+hem*(trench?.175:.045);
                  return [x*flare,y+hem*(trench?-.13:.086),z*flare];
                };
                const cur=jacketSnapshot();
                let pointError=0,morphError=0,changed=0;
                for(let i=0;i<baseJacket.points.length;i++){
                  const p=baseJacket.points[i], fit=cut(p), actual=cur.points[i];
                  for(let k=0;k<3;k++)pointError=Math.max(pointError,Math.abs(fit[k]-actual[k]));
                  for(let m=0;m<baseJacket.morphs.length;m++){
                    const old=baseJacket.morphs[m][i], now=cur.morphs[m][i];
                    const endpoint=cut(p.map((v,k)=>v+old[k]));
                    for(let k=0;k<3;k++){
                      morphError=Math.max(morphError,Math.abs(endpoint[k]-actual[k]-now[k]));
                      if(old[k]!==now[k])changed++;
                    }
                  }
                }
                return {pointError,morphError,changed, sameInfluences:
                  JSON.stringify(cur.influences)===JSON.stringify(baseJacket.influences)};
              };
            }""")
            for body in ("male","female"):
                page.evaluate("async c=>await view.setConfig(c)",{"body":body,"top":"jacket","build":1,"top_color":"#374151"})
                page.evaluate("window.baseJacket=jacketSnapshot()")
                cuffs=page.evaluate("checkCuffs()")
                assert cuffs["changed"]>0 and cuffs["outside"]==0 and cuffs["radialError"]<.000003, (body,cuffs)
                assert .018<cuffs["maxShift"]<.02501 and cuffs["left"]>.015 and cuffs["right"]>.015, (body,cuffs)
                print(body,"cuff clearance",cuffs,flush=True)
                assert page.evaluate("Object.keys(fitSnapshot()).length") == 4, (body,"missing inner layer")
                for style in ("jacket","sofia_trench","sofia_bomber"):
                    page.evaluate("async top=>await view.setConfig({top,build:1})",style)
                    result=page.evaluate("checkCut",style)
                    assert result["pointError"]<.000003 and result["morphError"]<.00005 and result["sameInfluences"], (body,style,result)
                    if style!="jacket":
                        assert result["changed"]>0,(body,style,"unchanged morph endpoints")
                    page.evaluate("window.cutBase=jacketSnapshot(); window.layersBase=fitSnapshot()")
                    previous=None
                    for build in (.9,1.1):
                        page.evaluate("async build=>await view.setConfig({build})",build)
                        assert page.evaluate("fitBounds()"), (body,style,build)
                        assert page.evaluate("Object.keys(fitSnapshot()).length") == 4
                        page.wait_for_timeout(180)
                        frame=page.locator("canvas").screenshot()
                        if previous is not None:
                            assert previous!=frame,(body,style,"unchanged rendered frame")
                        previous=frame
                        if environ.get("ORYSA_SCREENSHOTS"):
                            path=Path(environ["ORYSA_SCREENSHOTS"]);path.mkdir(parents=True,exist_ok=True)
                            (path/f"{body}-{style}-{build}.png").write_bytes(frame)
                        print(body,style,build,"PASS",flush=True)
                    page.evaluate("async ()=>await view.setConfig({build:1})")
                    assert page.evaluate("JSON.stringify(jacketSnapshot())===JSON.stringify(cutBase) && JSON.stringify(fitSnapshot())===JSON.stringify(layersBase)"), (body,style,"build reset failed")
                    page.evaluate("async ()=>{await view.setConfig({top:'tshirt'});await view.setConfig({top:'jacket'});}")
                    assert page.evaluate("JSON.stringify(jacketSnapshot())===JSON.stringify(baseJacket)"), (body,style,"cut roundtrip failed")
                print(body,"all cuts and inner-layer roundtrip PASS",flush=True)
            page.evaluate("view.stop()")
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=="__main__":
    main()
