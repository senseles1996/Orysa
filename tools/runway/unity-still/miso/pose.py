from pathlib import Path
import json, os, sys, threading, http.server
from functools import partial
from playwright.sync_api import sync_playwright

app=Path(sys.argv[1]).resolve()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with http.server.ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(app/'static'))) as httpd, sync_playwright() as pw:
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    origin=f'http://127.0.0.1:{httpd.server_port}'
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page=browser.new_page()
    def serve(route):
        u=route.request.url
        if u==origin+'/': route.fulfill(body='<html></html>', content_type='text/html')
        elif u==origin+'/miso-3d.js':route.fulfill(body=(app/'static/miso-3d.js').read_text()+'\nexport {whiskers, fitGear};', content_type='text/javascript')
        elif u.startswith(origin+'/'):route.continue_()
        else:route.abort()
    page.route('**/*',serve)
    page.goto(origin+'/')
    out=page.evaluate("""async ([clip,time,outfit,yaw])=>{
      const api=await import('/runway-3d.js')
      const {whiskers,fitGear}=await import('/miso-3d.js')
      const {scene:cat,animations}=await new api.GLTFLoader().parseAsync(await(await fetch('/models/miso-maine-coon.glb')).arrayBuffer(),'')
      const mixer=new api.AnimationMixer(cat)
      const gear=await fitGear(api,cat,x=>x.slice(7),new AbortController().signal)
      if(outfit) gear.get(outfit).piece.visible=true
      const head=cat.getObjectByName('head')
      whiskers(cat,head)
      mixer.clipAction(animations.find(a=>a.name===clip)).play()
      mixer.setTime(time)
      head.rotateY(yaw)
      head.rotateX(-.112)
      head.rotateZ(.07)
      cat.updateMatrixWorld(true)
      const out=[]
      cat.traverseVisible(o=>{
        if(!o.isMesh)return
        const p=head.position.clone(),position=[]
        for(let i=0;i<o.geometry.attributes.position.count;i++){
          o.getVertexPosition(i,p).applyMatrix4(o.matrixWorld)
          position.push(p.x,p.y,p.z)
        }
        out.push({name:o.name,position,index:Array.from(o.geometry.index.array)})
      })
      return out
    }""",[os.getenv('CLIP','idle'),float(os.getenv('TIME','0.32')),os.getenv('GEAR','moon'),float(os.getenv('HEAD','0.66'))])
    print([(o['name'],len(o['position'])//3) for o in out])
    Path('poses.json').write_text(json.dumps(out))
    browser.close()
    httpd.shutdown()
