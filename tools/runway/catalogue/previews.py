"""Make local WebP contact sheets using only the live Orysa studio characters."""
import base64
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import os
from pathlib import Path
import shutil
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

PREVIEW = """async ([id,which])=>{
  const engine=await import('/static/runway-3d.js');
  const {portraitPlayer}=await import('/static/portrait-player.js');
  window.requestAnimationFrame=()=>0;
  const player=portraitPlayer(engine,'local',{wide:true});
  const host=document.body.appendChild(document.createElement('div'));
  await player.select(host,id-1,which==='faces'?{}:undefined);
  const {actor,renderer,camera,scene}=window.preview;
  if(actor.id!==id)throw Error('wrong actor');
  const sheet=document.createElement('canvas'),ctx=sheet.getContext('2d');
  const face=which==='faces',cols=face?7:4,rows=face?3:5,side=face?120:176;
  sheet.width=cols*side;sheet.height=rows*side;
  renderer.setSize(side,side,false);
  const gears=['topStyle','bottomStyle','shoeStyle','hairStyle'];
  for(let k=0;k<rows*cols;k++){
    const row=Math.floor(k/cols),i=k%cols;
    if(!face&&i===3&&row!==3&&row!==1)continue;
    const state={motion:2,face:0,jaw:0,body:0,hairStyle:0,topStyle:0,bottomStyle:0,shoeStyle:0};
    if(face)state.emotion=k;
    else if(row===4)Object.assign(state,{topStyle:i,bottomStyle:i,shoeStyle:i});
    else state[gears[row]]=i;
    actor.portrait(state,null);
    const yaw=face?0:[.18,.24,.98,.42,.14][row];
    for(let f=0;f<(face?16:1);f++)actor.tick(1/30,yaw,0,0);
    actor.root.updateMatrixWorld(true);
    const hidden=[];
    if(!face&&row<3)actor.root.traverseVisible(n=>{
      if(!n.isMesh)return;
      const data=n.userData.orysaSlot?n.userData:n.parent.userData;
      if(data.orysaSlot!==['top','bottom','shoes'][row]||n.material.name==='AvatarBody'){
        hidden.push(n);n.visible=false;
      }
    });
    const [zoom,y]=face?[6.15,.887]:[[2.14,.68],[1.62,.307],[3.56,.052],[4.68,.884],[1.02,.50]][row];
    camera.position.set(0,y,3.19);camera.aspect=1;camera.zoom=zoom;camera.updateProjectionMatrix();
    renderer.render(scene,camera);
    ctx.drawImage(renderer.domElement,i*side,row*side);
    hidden.forEach(n=>n.visible=true);
  }
  player.dispose();
  return sheet.toDataURL('image/webp',.94).split(',')[1];
}"""


def main():
    target=Path(sys.argv[1])
    kind=sys.argv[2]
    assert kind in ('closet','faces')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),
                                   args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
        try:
            for actor in map(int,sys.argv[3:]):
                page=browser.new_page(viewport={'width':320,'height':320})
                source=(ROOT/'static/portrait-player.js').read_text().replace('scene.add(actor.root);','window.preview={renderer,scene,camera,actor};scene.add(actor.root);')
                page.route('**/static/portrait-player.js',lambda r:r.fulfill(body=source,content_type='text/javascript'))
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                data=base64.b64decode(page.evaluate(PREVIEW,[actor,kind]))
                assert data[8:12]==b'WEBP'
                (target/f'{kind}-{actor}.webp').write_bytes(data)
                print(actor,len(data),flush=True)
                page.close()
        finally:
            browser.close()
            server.shutdown()


if __name__=='__main__':
    main()
